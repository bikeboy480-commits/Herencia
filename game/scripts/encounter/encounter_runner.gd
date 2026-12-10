## Runs one encounter (content-authoring-spec.md section 7.3). Same pull interface as
## DialogueRunner (start, advance, choose, submit, abort, view), so DialoguePanel shows both.
##
## Views:
##   line    intro, an observation, a reply, a neutral notice or the outcome text
##   choice  the turn menu: one option per authored command (index = position in `commands`)
##   input   typed Spanish after choosing `hablar` (mixed and spoken encounters only)
##   end     finished; `outcome` holds the outcome id ("" when aborted or woken)
## Every view carries `status`: the meters shown to the player.
##
## A turn is one command or one spoken line:
## - observar / escuchar: the first authored observation for that command, not yet made and
##   whose conditions hold, is made (text, deltas, effects). Then command responses.
## - other commands: the first response triggered by that command whose conditions hold.
## - hablar: opens input. The spoken line is matched against intent-triggered responses whose
##   conditions hold. Match: that response. Unclear: on_unclear reply, never any cost.
##   No match: on_unmatched reply and its deltas.
## - retirarse with no authored response resolves to the first outcome with safety `withdrew`.
## - anything that has no effect shows a neutral notice and costs nothing.
## After the turn: a response `resolve` ends the encounter with that outcome; otherwise the
## outcome with the highest priority among those whose `when` holds (ties: first listed).
## Ending applies outcome effects, evidence (unlock_guide) and relationship deltas (once per
## encounter outcome, through a synthetic grant) and records the outcome in GameState.
## Meters start and clamp per tuning profile (game/config/tuning.json `encounter_profiles`).
## A `dream` profile ends the encounter by waking when lucidity reaches 0. In a dream
## (state.world, D-029) its lucidity starts at the dream's Lucidity and is handed back when the
## encounter ends, aborted or not; 0 wakes the player.
## An `ally_hint` (D-033) whose conditions hold is shown once at the start, before the intro,
## spoken by the ally. It changes no meter.
## Authored lines and hints carry `text_en`, their English meaning (D-052, "" when none);
## engine notices and the turn menu are UI text in the menu language and carry none.
## Engine notices are stand-in UI text until a UI strings table exists (D-018).
class_name EncounterRunner
extends RefCounted

const METERS := ["tension", "mutual_understanding", "lucidity"]
const COMMAND_LABELS := {
	"observar": "Observar", "escuchar": "Escuchar", "preguntar": "Preguntar", "hablar": "Hablar",
	"persuadir": "Persuadir", "calmar": "Calmar", "aclarar": "Aclarar", "defender": "Defender",
	"objeto": "Usar objeto", "retirarse": "Retirarse",
}
const METER_LABELS := {"tension": "Tensión", "mutual_understanding": "Entendimiento", "lucidity": "Lucidez"}
const TXT_TURN := "¿Qué haces?"
const TXT_SPEAK := "Di algo en español."
const TXT_NOTHING_NEW := "No notas nada nuevo."
const TXT_NO_EFFECT := "No pasa nada."
const TXT_WITHDREW := "Te alejas con calma."
const TXT_ESCALATED := "La tensión es demasiada. Te alejas."
const TXT_DONE := "El encuentro termina."
const TXT_WOKE := "Despiertas."

var registry: ContentRegistry
var state: GameState
var matcher: IntentMatcher
var profiles: Dictionary

var view: Dictionary = {}
var enc: Dictionary = {}
var meters: Dictionary = {}
var observed: Dictionary = {}
var outcome := ""
var turns := 0
## Turns that changed nothing or were not understood; steps hints up.
var misses := 0
var last_match: Dictionary = {}
## Set by the owner before submit(): a hint is on screen (reported to `state.learner`).
var hint_visible := false
## Turn log for tests and the debug overlay: IDs and codes only.
var trace: PackedStringArray = []
var warnings: PackedStringArray = []

var _profile: Dictionary = {}
var _queue: Array = []  # lines still to show before the next menu or the end
var _ending := false


func _init(reg: ContentRegistry, st: GameState, m: IntentMatcher = null, tuning: Dictionary = {}) -> void:
	registry = reg
	state = st
	matcher = m if m != null else IntentMatcher.new(reg)
	profiles = tuning if not tuning.is_empty() else Tuning.load_section("encounter_profiles")


func is_active() -> bool:
	return not view.is_empty() and view["kind"] != "end"


func can_start(encounter_id: String) -> bool:
	return registry.encounters.has(encounter_id)


func start(encounter_id: String) -> Dictionary:
	trace.clear()
	warnings.clear()
	_queue.clear()
	observed.clear()
	outcome = ""
	turns = 0
	misses = 0
	last_match = {}
	_ending = false
	enc = registry.encounters.get(encounter_id, {})
	if enc.is_empty():
		warnings.append("W_ENCOUNTER_MISSING %s" % encounter_id)
		return _finish()
	var pname := str(enc.get("tuning_profile", "default"))
	_profile = profiles.get(pname, profiles.get("default", {}))
	if not profiles.has(pname):
		warnings.append("W_TUNING_PROFILE %s" % pname)
	meters = {}
	for m in METERS:
		meters[m] = int(_profile.get("start", {}).get(m, 0))
	if _is_dream() and state.world and state.world.lucidity_for_encounter() >= 0:
		meters["lucidity"] = clampi(state.world.lucidity_for_encounter(), 0, int(_profile.get("max", 5)))
	state.encounter = {"meters": meters, "observed": observed}
	trace.append("start %s" % encounter_id)
	var ally: Dictionary = enc.get("ally_hint", {})
	if not ally.is_empty() and state.check(ally.get("conditions")):
		trace.append("ally_hint %s" % ally.get("character", ""))
		var line := _c(str(ally.get("text", "")))
		line["speaker"] = str(ally.get("character", ""))
		_queue.append(line)
	if enc.has("intro"):
		_queue.append(_c(str(enc["intro"])))
	return _next()


func can_speak() -> bool:
	return str(enc.get("mode", "")) != "nonverbal" and "hablar" in enc.get("commands", [])


func advance() -> Dictionary:
	if view.get("kind") != "line":
		return view
	return _next()


## Pick a command by its position in the encounter's `commands`.
func choose(index: int) -> Dictionary:
	if view.get("kind") != "choice":
		return view
	var cmds: Array = enc.get("commands", [])
	if index < 0 or index >= cmds.size():
		return view
	var cmd := str(cmds[index])
	if cmd == "hablar" and can_speak():
		return _show_input()
	return _turn_command(cmd)


## Speak (after `hablar`). Empty input is ignored. `uncertain`: low-confidence recognition.
func submit(text: String, uncertain: bool = false) -> Dictionary:
	if view.get("kind") != "input" or text.strip_edges() == "":
		return view
	turns += 1
	var candidates: Array = []
	for r in _responses():
		if r.get("trigger", {}).has("intent"):
			candidates.append(str(r["trigger"]["intent"]))
	last_match = {"result": "unclear", "intent": ""} if uncertain else matcher.match_text(text, candidates)
	if state.learner:
		state.learner.observe_typed(last_match, candidates, str(enc.get("id", "")), hint_visible)
	if last_match["result"] == "intent":
		for r in _responses():
			if r.get("trigger", {}).get("intent") == last_match["intent"]:
				trace.append("say %s -> %s" % [last_match["intent"], r.get("id")])
				return _respond(r)
	misses += 1
	if last_match["result"] == "unclear":
		trace.append("say unclear")
		# Uncertain recognition is never penalized: reply only, no deltas, no outcome check.
		_queue.append(_c(str(enc.get("on_unclear", {}).get("reply", ""))) if enc.has("on_unclear") else TesterLanguage.ui(TXT_NO_EFFECT))
		return _next()
	trace.append("say no_match")
	var um: Dictionary = enc.get("on_unmatched", {})
	_queue.append(_c(str(um["reply"])) if um.has("reply") else TesterLanguage.ui(TXT_NO_EFFECT))
	_apply_deltas(um.get("deltas", {}))
	_check_outcomes()
	return _next()


## Leave without an outcome (the player closed the panel). Effects so far are kept.
func abort() -> Dictionary:
	trace.append("abort")
	return _finish()


# --- Turn logic --------------------------------------------------------------------------

func _turn_command(cmd: String) -> Dictionary:
	turns += 1
	if cmd in ["observar", "escuchar"]:
		for o in enc.get("observations", []):
			if str(o.get("command", "observar")) != cmd or observed.has(o.get("id")):
				continue
			if not state.check(o.get("conditions")):
				continue
			observed[str(o["id"])] = true
			trace.append("%s -> %s" % [cmd, o["id"]])
			_queue.append(_c(str(o.get("text", ""))))
			_apply_deltas(o.get("deltas", {}))
			state.apply(o.get("effects", []))
			_check_outcomes()
			return _next()
	for r in _responses():
		if r.get("trigger", {}).get("command") == cmd:
			trace.append("%s -> %s" % [cmd, r.get("id")])
			return _respond(r)
	if cmd == "retirarse":
		for oc in enc.get("outcomes", []):
			if oc.get("result", {}).get("safety") == "withdrew":
				trace.append("retirarse -> %s" % oc["id"])
				_end_with(oc)
				return _next()
	misses += 1
	trace.append("%s -> none" % cmd)
	_queue.append(TesterLanguage.ui(TXT_NOTHING_NEW if cmd in ["observar", "escuchar"] else TXT_NO_EFFECT))
	return _next()


## Responses whose conditions hold now, in authored order.
func _responses() -> Array:
	var out: Array = []
	for r in enc.get("responses", []):
		if state.check(r.get("conditions")):
			out.append(r)
	return out


func _respond(r: Dictionary) -> Dictionary:
	if r.has("reply"):
		_queue.append(_c(str(r["reply"])))
	_apply_deltas(r.get("deltas", {}))
	state.apply(r.get("effects", []))
	if r.has("resolve"):
		for oc in enc.get("outcomes", []):
			if oc.get("id") == r["resolve"]:
				_end_with(oc)
				return _next()
		warnings.append("E_RESOLVE %s" % r["resolve"])
	if not r.has("reply") and r.get("deltas", {}).is_empty() and r.get("effects", []).is_empty():
		_queue.append(TesterLanguage.ui(TXT_NO_EFFECT))
	_check_outcomes()
	return _next()


func _is_dream() -> bool:
	return bool(_profile.get("dream", false))


func _apply_deltas(d: Dictionary) -> void:
	var cap := int(_profile.get("max", 5))
	for m in METERS:
		if d.has(m):
			meters[m] = clampi(int(meters[m]) + int(d[m]), 0, cap)


func _check_outcomes() -> void:
	if _ending:
		return
	if bool(_profile.get("dream", false)) and int(meters["lucidity"]) <= 0:
		trace.append("woke")
		_ending = true
		_queue.append(TesterLanguage.ui(TXT_WOKE))
		return
	var best: Dictionary = {}
	for oc in enc.get("outcomes", []):
		if not oc.has("when") or not state.check(oc["when"]):
			continue
		if best.is_empty() or int(oc.get("priority", 0)) > int(best.get("priority", 0)):
			best = oc
	if not best.is_empty():
		_end_with(best)


func _end_with(oc: Dictionary) -> void:
	if _ending:
		return
	_ending = true
	outcome = str(oc.get("id", ""))
	trace.append("outcome %s" % outcome)
	var eid := str(enc.get("id", ""))
	state.encounter_outcomes[eid] = outcome
	var res: Dictionary = oc.get("result", {})
	var effects: Array = oc.get("effects", []).duplicate()
	for ev in res.get("evidence", []):
		effects.append({"op": "unlock_guide", "entry": ev.get("entry"), "part": ev.get("part")})
	for rel in res.get("relationship", []):
		effects.append({"op": "adjust_relationship", "character": rel.get("character"),
			"amount": int(rel.get("delta", 0)), "grant": "%s#%s#rel:%s" % [eid, outcome, rel.get("character")]})
	state.apply(effects)
	if oc.has("text"):
		_queue.append(_c(str(oc["text"])))
	else:
		match str(res.get("safety", "")):
			"withdrew": _queue.append(TesterLanguage.ui(TXT_WITHDREW))
			"escalated": _queue.append(TesterLanguage.ui(TXT_ESCALATED))
			_: _queue.append(TesterLanguage.ui(TXT_DONE))


# --- Views -------------------------------------------------------------------------------

func _next() -> Dictionary:
	if not _queue.is_empty():
		view = _base("line")
		var item = _queue.pop_front()
		if item is Dictionary:  # authored content, maybe from someone other than the participant
			view["text"] = item["text"]
			view["text_en"] = item["text_en"]
			if item.has("speaker"):  # ally hint
				view["speaker"] = item["speaker"]
				view["speaker_name"] = registry.character_name(item["speaker"])
		else:  # engine notice (UI text, already in the menu language)
			view["text"] = item
		return view
	if _ending:
		return _finish()
	view = _base("choice")
	view["text"] = TesterLanguage.ui(TXT_TURN)
	var opts: Array = []
	var cmds: Array = enc.get("commands", [])
	for i in cmds.size():
		if cmds[i] == "hablar" and not can_speak():
			continue
		opts.append({"index": i, "text": TesterLanguage.ui(COMMAND_LABELS.get(cmds[i], str(cmds[i])))})
	view["options"] = opts
	return view


func _show_input() -> Dictionary:
	view = _base("input")
	view["text"] = TesterLanguage.ui(TXT_SPEAK)
	var hints: Array = []
	for h in enc.get("hints", []):
		if state.check(h.get("conditions")):
			var k := str(h.get("text", ""))
			hints.append({"id": h.get("id"), "tier": int(h.get("tier", 1)), "text": registry.text(k), "text_en": registry.gloss(k)})
	hints.sort_custom(func(a, b): return a["tier"] < b["tier"])
	view["hints"] = hints
	view["attempts"] = misses
	return view


## An authored line for the queue: display text and its English meaning (D-052).
func _c(key: String) -> Dictionary:
	return {"text": registry.text(key), "text_en": registry.gloss(key)}


func _base(kind: String) -> Dictionary:
	var speaker := str(enc.get("participants", [""])[0]) if not enc.get("participants", []).is_empty() else ""
	return {"kind": kind, "node": "%s#turn%d" % [enc.get("id", ""), turns], "speaker": speaker,
		"speaker_name": registry.character_name(speaker) if speaker != "" else "", "status": status_text()}


## Meter readout for the panel. Nonverbal encounters show no speech meters.
func status_text() -> String:
	if enc.is_empty():
		return ""
	var shown: Array = []
	if str(enc.get("mode", "")) != "nonverbal":
		shown = ["tension", "mutual_understanding"]
	if bool(_profile.get("dream", false)):
		shown.append("lucidity")
	var parts := PackedStringArray()
	for m in shown:
		parts.append("%s %d" % [TesterLanguage.ui(METER_LABELS[m]), int(meters.get(m, 0))])
	return "  ".join(parts)


func _finish() -> Dictionary:
	_queue.clear()
	if not enc.is_empty() and not state.encounter.is_empty() and _is_dream() and state.world:
		state.world.lucidity_from_encounter(int(meters.get("lucidity", 0)))
	state.encounter = {}
	view = {"kind": "end", "node": "%s#end" % enc.get("id", ""), "speaker": "", "speaker_name": "", "text": "", "outcome": outcome}
	return view
