## LearnerModel (T-11b, D-024): persistent learner mastery, separate from Understanding,
## encounter meters, Lucidity and reentry.
##
## Targets are formulation, intent and lexical unit IDs. Each target keeps a score from 0 to 1
## per skill (common.schema.json mastery_skill) and a few counts. The `mastery` condition
## reads score(target, skill).
##
## Evidence comes from typed Spanish (DialogueRunner and EncounterRunner call observe_typed):
## - Exact match: the formulation, its intent and its lexicon units gain `supported_recall`;
##   without a visible hint they also gain `independent_recall`.
## - `transfer` grows when the intent succeeds in a context (dialogue or encounter ID) where it
##   had not succeeded before, once it has succeeded somewhere else.
## - `retention` grows when the intent succeeds again after at least `retention_gap_s` of play
##   time. Real-world time never counts.
## - No match where only one intent was possible: that intent loses a little of the recall
##   skill being tested. With several possible intents nobody can tell which was attempted, so
##   nothing changes.
## - Unclear (near miss or uncertain recognition) never lowers anything (handoff rule).
## - `recognition` and `listening` have no evidence source yet: reply menus do not name an
##   intent and there is no voiced audio. Their scores stay 0.
## Scores move by `gain` toward 1 and `loss` toward 0 (tuning.json `learner`). IDs only.
class_name LearnerModel
extends RefCounted

const SYSTEM_ID := "learner"
const SKILLS := ["recognition", "listening", "supported_recall", "independent_recall", "transfer", "retention"]

var registry: ContentRegistry
var tuning: Dictionary
## Seconds of play, for retention. The owner points this at its play clock.
var clock: Callable = func() -> float: return 0.0
## target id -> {scores: {skill: float}, seen: int, ok: int, last_ok_s: float, contexts: [id]}
var items: Dictionary = {}
## formulation id -> intent id, and formulation id -> lexicon unit ids
var _intent_of: Dictionary = {}
var _units_of: Dictionary = {}


func _init(reg: ContentRegistry = null, tuning_section: Dictionary = {}) -> void:
	registry = reg
	tuning = Tuning.DEFAULTS["learner"].duplicate()
	tuning.merge(tuning_section, true)
	if reg == null:
		return
	for iid in reg.intents:
		for fm in reg.intents[iid].get("formulations", []):
			var fid := str(fm.get("id", ""))
			_intent_of[fid] = iid
			_units_of[fid] = fm.get("lexicon", []).duplicate()


func reset() -> void:
	items.clear()


func score(target: String, skill: String) -> float:
	return float(items.get(target, {}).get("scores", {}).get(skill, 0.0))


## Targets with any evidence. For the debug overlay and tests.
func count() -> int:
	return items.size()


## Records one typed answer. `result` is the matcher result; `candidates` the intents the
## node or encounter accepted; `context` the dialogue or encounter ID; `supported` whether a
## hint was on screen when the player answered.
func observe_typed(result: Dictionary, candidates: Array, context: String, supported: bool) -> void:
	match str(result.get("result", "")):
		"intent":
			_success(str(result.get("intent", "")), str(result.get("formulation", "")), context, supported)
		"no_match":
			if candidates.size() == 1:
				var t := _item(str(candidates[0]))
				t["seen"] = int(t["seen"]) + 1
				_lower(t, "supported_recall" if supported else "independent_recall")
		# "unclear" never changes anything.


func _success(intent: String, formulation: String, context: String, supported: bool) -> void:
	if intent == "":
		return
	var now := float(clock.call())
	var targets: Array = [intent]
	if formulation != "":
		targets.append(formulation)
		for u in _units_of.get(formulation, []):
			if not u in targets:
				targets.append(u)
	for id in targets:
		var t := _item(id)
		var first := int(t["ok"]) == 0
		var contexts: Array = t["contexts"]
		if not first and context != "" and not context in contexts:
			_raise(t, "transfer")
		if not first and now - float(t["last_ok_s"]) >= float(tuning["retention_gap_s"]):
			_raise(t, "retention")
		_raise(t, "supported_recall")
		if not supported:
			_raise(t, "independent_recall")
		t["seen"] = int(t["seen"]) + 1
		t["ok"] = int(t["ok"]) + 1
		t["last_ok_s"] = now
		if context != "" and not context in contexts:
			contexts.append(context)
			while contexts.size() > int(tuning["max_contexts"]):
				contexts.pop_front()


func _item(id: String) -> Dictionary:
	return items.get_or_add(id, {"scores": {}, "seen": 0, "ok": 0, "last_ok_s": 0.0, "contexts": []})


func _raise(t: Dictionary, skill: String) -> void:
	var s := float(t["scores"].get(skill, 0.0))
	t["scores"][skill] = snappedf(s + (1.0 - s) * float(tuning["gain"]), 0.0001)


func _lower(t: Dictionary, skill: String) -> void:
	var s := float(t["scores"].get(skill, 0.0))
	t["scores"][skill] = snappedf(s - s * float(tuning["loss"]), 0.0001)


# --- Saves (SaveSystem section "learner") -----------------------------------------------

func to_dict() -> Dictionary:
	return {"items": items.duplicate(true)}


## Restores a saved section, mapping IDs through content migrations. Targets and contexts a
## loaded pack no longer defines are dropped; those from packs not loaded are kept.
func load_dict(d: Dictionary, saves: SaveSystem) -> void:
	items.clear()
	var targets := {}
	var contexts := {}
	if registry != null:
		targets.merge(registry.intents)
		targets.merge(registry.units)
		for fid in _intent_of:
			targets[fid] = true
		contexts.merge(registry.dialogues)
		contexts.merge(registry.encounters)
	var src: Dictionary = d.get("items", {})
	for id in src:
		var nid := saves.keep_id(str(id), targets if registry != null else null) if saves else str(id)
		if nid == "" or not src[id] is Dictionary:
			continue
		var t: Dictionary = src[id].duplicate(true)
		var scores := {}
		for skill in t.get("scores", {}):
			if skill in SKILLS:
				scores[skill] = clampf(float(t["scores"][skill]), 0.0, 1.0)
		var ctx: Array = []
		for c in t.get("contexts", []):
			var nc := saves.keep_id(str(c), contexts if registry != null else null) if saves else str(c)
			if nc != "" and not nc in ctx:
				ctx.append(nc)
		items[nid] = {"scores": scores, "seen": int(t.get("seen", 0)), "ok": int(t.get("ok", 0)),
			"last_ok_s": float(t.get("last_ok_s", 0.0)), "contexts": ctx}
