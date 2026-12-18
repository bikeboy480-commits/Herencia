## Runs one conversation through a dialogue graph (content-authoring-spec.md section 7.2).
## UI-agnostic and deterministic, so headless tests drive it exactly like the panel does.
##
## Pull model: start(), then read `view` and answer it with advance() (line), choose()
## (choice) or submit() (input). Each returns the next view. Nodes that show nothing
## (branch, effects, call, jump, end inside a fragment) run automatically.
##
## view = {
##   kind: "line" | "choice" | "input" | "encounter" | "stage" | "view" | "end",
##   node: "<dialogue id>#<node id>",
##   speaker: character id or "", speaker_name: display name or "",
##   text: display text (line text, choice or input prompt),
##   options: [{index, text}]            choice only; options whose conditions fail are hidden
##   hints: [{id, tier, text}]           input only; sorted by tier, the panel decides display
##   attempts: int                       input only; failed tries at this node this conversation
##   text_en: English meaning of `text` (D-052), options[].text_en, hints[].text_en
## }
## English meaning (D-052): line, choice and input views of Spanish-locale dialogues carry the
## pack's `en` text beside the Spanish (the selected variant; an inherited prompt keeps the
## English of the line it repeats). "" when the dialogue is in the home language, the tester
## switch is on, or there is no English. Showing it is the panel's choice and records nothing.
## An input node without its own `prompt` repeats the last line shown, so the question stays
## on screen while the player types.
##
## Rules: node `effects` apply on entering the node; option and accept `effects` apply when
## chosen. `on_unclear` never costs anything (no effects of its own are added by the engine).
## An `encounter` node returns view {kind: "encounter", encounter: id}: the owner runs it with
## EncounterRunner and then calls resume(), which continues at the node's `next`.
## A `stage` node (D-039) returns view {kind: "stage", actions}: the owner plays the staging
## actions on the current map and then calls resume(). A `view` node returns view
## {kind: "view", image (absolute path or ""), title, text, text_en}: a full-screen illustration
## or readable; advance() continues. An input answer with `slots` (D-040) is taken only when
## the matched surface used those slot values.
class_name DialogueRunner
extends RefCounted

const AUTO_STEP_LIMIT := 256

var registry: ContentRegistry
var state: GameState
var matcher: IntentMatcher
var rng := RandomNumberGenerator.new()

var view: Dictionary = {}
## Node keys entered, in order, for tests and the debug overlay. IDs only.
var trace: PackedStringArray = []
var last_match: Dictionary = {}
## Set by the owner before submit(): a hint is on screen. Typed answers are reported to
## `state.learner` (D-024) as supported when true.
var hint_visible := false
var warnings: PackedStringArray = []

var _dialogue: Dictionary = {}
var _node: Dictionary = {}
## Return stack for `call`: [{dialogue: Dictionary, next: String}]
var _stack: Array = []
var _attempts: Dictionary = {}
var _last_line := {"speaker": "", "text": "", "text_en": ""}


func _init(reg: ContentRegistry, st: GameState, m: IntentMatcher = null) -> void:
	registry = reg
	state = st
	matcher = m if m != null else IntentMatcher.new(reg)


func is_active() -> bool:
	return not view.is_empty() and view["kind"] != "end"


## True when the dialogue exists and its start `conditions` hold.
func can_start(dialogue_id: String) -> bool:
	var d: Dictionary = registry.dialogues.get(dialogue_id, {})
	return not d.is_empty() and not d.get("fragment", false) and state.check(d.get("conditions"))


func start(dialogue_id: String) -> Dictionary:
	trace.clear()
	warnings.clear()
	_stack.clear()
	_attempts.clear()
	_last_line = {"speaker": "", "text": "", "text_en": ""}
	last_match = {}
	_node = {}
	if not can_start(dialogue_id):
		warnings.append("W_DIALOGUE_UNAVAILABLE %s" % dialogue_id)
		return _finish()
	_dialogue = registry.dialogues[dialogue_id]
	return _goto(str(_dialogue["start"]))


## Continue past a line or a view.
func advance() -> Dictionary:
	if view.get("kind") != "line" and view.get("kind") != "view":
		return view
	return _goto(str(_node.get("next", "")))


## The raw node a line continues to (its `next`), or {}. Read-only peek, nothing is applied.
func peek_next() -> Dictionary:
	if view.get("kind") != "line":
		return {}
	return _dialogue.get("_nodes", {}).get(str(_node.get("next", "")), {})


## The raw node a choice option leads to, or {}. Read-only peek.
func peek_option(index: int) -> Dictionary:
	if view.get("kind") != "choice":
		return {}
	var opts: Array = _node.get("options", [])
	if index < 0 or index >= opts.size():
		return {}
	return _dialogue.get("_nodes", {}).get(str(opts[index].get("next", "")), {})


## Pick a visible option by its `index` (as listed in view.options).
func choose(index: int) -> Dictionary:
	if view.get("kind") != "choice":
		return view
	var opts: Array = _node.get("options", [])
	if index < 0 or index >= opts.size() or not state.check(opts[index].get("conditions")):
		return view
	var opt: Dictionary = opts[index]
	state.apply(opt.get("effects", []))
	return _goto(str(opt.get("next", "")))


## Answer an input node with typed (or recognized) Spanish. Empty input is ignored.
## `uncertain` marks a low-confidence recognition result: it always routes to on_unclear.
func submit(text: String, uncertain: bool = false) -> Dictionary:
	if view.get("kind") != "input" or text.strip_edges() == "":
		return view
	var accepted: Array = []
	for a in _node.get("accept", []):
		if state.check(a.get("conditions")):
			accepted.append(a)
	var candidates: Array = []
	for a in accepted:
		candidates.append(str(a.get("intent", "")))
	last_match = {"result": "unclear", "intent": ""} if uncertain else matcher.match_text(text, candidates)
	if state.learner:
		state.learner.observe_typed(last_match, candidates, str(_dialogue.get("id", "")), hint_visible)
	var key := _key()
	if last_match["result"] == "intent":
		for a in accepted:
			if a.get("intent") == last_match["intent"] and _slots_fit(a.get("slots", {}), last_match.get("slots", {})):
				state.apply(a.get("effects", []))
				return _goto(str(a.get("next", "")))
	_attempts[key] = int(_attempts.get(key, 0)) + 1
	var target := str(_node.get("on_unclear" if last_match["result"] == "unclear" else "on_unmatched", ""))
	return _goto(target)


## Leave typing for the input's `menu` choice node (D-045, "Elegir"). Records nothing: no
## evidence, no attempt. Returns the current view unchanged when the input has no menu.
func choose_instead() -> Dictionary:
	if view.get("kind") != "input" or not _node.has("menu"):
		return view
	return _goto(str(_node["menu"]))


## Continue after an `encounter` or `stage` view, once the owner has run it.
func resume() -> Dictionary:
	if view.get("kind") != "encounter" and view.get("kind") != "stage":
		return view
	return _goto(str(_node.get("next", "")))


## Leave the conversation now (the player walked away). State changes so far are kept.
func abort() -> Dictionary:
	return _finish()


static func _slots_fit(wanted: Dictionary, got: Dictionary) -> bool:
	for name in wanted:
		if str(got.get(name, "")) != str(wanted[name]):
			return false
	return true


func _key() -> String:
	return "%s#%s" % [_dialogue.get("id", ""), _node.get("id", "")]


func _goto(node_id: String) -> Dictionary:
	for _i in AUTO_STEP_LIMIT:
		var n: Dictionary = _dialogue.get("_nodes", {}).get(node_id, {})
		if n.is_empty():
			warnings.append("E_NODE %s#%s" % [_dialogue.get("id", ""), node_id])
			return _finish()
		_node = n
		trace.append(_key())
		state.apply(n.get("effects", []))
		match str(n.get("type", "")):
			"line":
				return _show_line()
			"choice":
				return _show_choice()
			"input":
				return _show_input()
			"branch":
				node_id = str(n.get("else", ""))
				for b in n.get("branches", []):
					if state.check(b.get("if")):
						node_id = str(b.get("next", ""))
						break
			"effects":
				# Node effects were applied on entry above.
				node_id = str(n.get("next", ""))
			"call":
				var frag: Dictionary = registry.dialogues.get(str(n.get("dialogue", "")), {})
				if frag.is_empty():
					warnings.append("E_CALL %s" % n.get("dialogue", ""))
					node_id = str(n.get("next", ""))
					continue
				_stack.append({"dialogue": _dialogue, "next": str(n.get("next", ""))})
				_dialogue = frag
				node_id = str(frag.get("start", ""))
			"jump":
				var target: Dictionary = registry.dialogues.get(str(n.get("dialogue", "")), {})
				if target.is_empty():
					warnings.append("E_JUMP %s" % n.get("dialogue", ""))
					return _finish()
				_dialogue = target
				node_id = str(target.get("start", ""))
			"stage":
				# The owner plays the actions on the map, then calls resume().
				view = _base_view("stage", "")
				view["actions"] = n.get("actions", []).duplicate(true)
				return view
			"view":
				return _show_view()
			"encounter":
				# The owner runs the encounter (EncounterRunner), then calls resume().
				view = _base_view("encounter", "")
				view["encounter"] = str(n.get("encounter", ""))
				return view
			"end":
				if _stack.is_empty():
					return _finish()
				var frame: Dictionary = _stack.pop_back()
				_dialogue = frame["dialogue"]
				node_id = frame["next"]
			_:
				warnings.append("E_NODE_TYPE %s" % _key())
				return _finish()
	warnings.append("E_AUTO_LOOP %s" % _key())
	return _finish()


## Display text in the dialogue's `locale` (D-047): Spanish by default, `en` for scenes in the
## player's home language. Fragments use their own dialogue's locale.
func _t(key: String) -> String:
	return registry.text(key, str(_dialogue.get("locale", ContentRegistry.LOCALE)))


## English meaning of a key shown in this dialogue's locale (D-052), or "".
func _g(key: String) -> String:
	return registry.gloss(key, str(_dialogue.get("locale", ContentRegistry.LOCALE)))


func _base_view(kind: String, speaker: String) -> Dictionary:
	return {"kind": kind, "node": _key(), "speaker": speaker, "speaker_name": registry.character_name(speaker, str(_dialogue.get("locale", ContentRegistry.LOCALE))) if speaker != "" else ""}


func _show_line() -> Dictionary:
	var keys: Array = [str(_node.get("text", ""))]
	keys.append_array(_node.get("variants", []))
	var idx := 0
	if keys.size() > 1:
		var k := _key()
		var last := int(state.variants.get(k, -1))
		if str(_node.get("variant_mode", "cycle")) == "random_no_repeat":
			idx = rng.randi_range(0, keys.size() - 2)
			if last >= 0 and idx >= last:
				idx += 1
		else:
			idx = (last + 1) % keys.size()
		state.variants[k] = idx
	var speaker := str(_node.get("speaker", ""))
	view = _base_view("line", speaker)
	view["text"] = _t(str(keys[idx]))
	view["text_en"] = _g(str(keys[idx]))
	view["text_key"] = str(keys[idx])
	view["variant"] = idx
	_last_line = {"speaker": speaker, "text": view["text"], "text_en": view["text_en"], "text_key": view["text_key"]}
	return view


func _show_view() -> Dictionary:
	view = _base_view("view", "")
	var img := str(_node.get("image", ""))
	view["image"] = ""
	if img != "":
		var pack: Dictionary = registry.packs.get(str(_dialogue.get("_pack", "")), {})
		view["image"] = str(pack.get("dir", "")).path_join(img) if not pack.is_empty() else ""
	view["title"] = _t(str(_node["title"])) if _node.has("title") else ""
	view["text"] = _t(str(_node["text"])) if _node.has("text") else ""
	view["text_en"] = registry.text(str(_node["text"]), "en") if _node.has("text") else ""
	return view


func _show_choice() -> Dictionary:
	view = _base_view("choice", _last_line["speaker"])
	_prompt()
	var opts: Array = []
	var all: Array = _node.get("options", [])
	for i in all.size():
		if state.check(all[i].get("conditions")):
			var k := str(all[i].get("text", ""))
			opts.append({"index": i, "text": _t(k), "text_en": _g(k)})
	view["options"] = opts
	return view


func _show_input() -> Dictionary:
	var speaker := str(_node.get("speaker", _last_line["speaker"]))
	view = _base_view("input", speaker)
	_prompt()
	var hints: Array = []
	for h in _node.get("hints", []):
		var k := str(h.get("text", ""))
		hints.append({"id": h.get("id"), "tier": int(h.get("tier", 1)), "text": _t(k), "text_en": _g(k)})
	hints.sort_custom(func(a, b): return a["tier"] < b["tier"])
	view["hints"] = hints
	view["attempts"] = int(_attempts.get(_key(), 0))
	view["menu"] = _node.has("menu")
	return view


## Choice and input prompt: the node's own `prompt`, else the last line shown (and its English).
func _prompt() -> void:
	if _node.has("prompt"):
		view["text"] = _t(str(_node["prompt"]))
		view["text_en"] = _g(str(_node["prompt"]))
		view["text_key"] = str(_node["prompt"])
	else:
		view["text"] = _last_line["text"]
		view["text_en"] = _last_line["text_en"]
		view["text_key"] = str(_last_line.get("text_key", ""))


func _finish() -> Dictionary:
	_stack.clear()
	view = {"kind": "end", "node": _key() if not _node.is_empty() else "", "speaker": "", "speaker_name": "", "text": ""}
	return view
