## Runtime game state: flags, counters, quests, Field Guide unlocks, grants and the other
## progression values that content conditions read and effects write
## (content-authoring-spec.md sections 5 and 6).
##
## - `save_namespace` keeps sandbox and canonical progress apart: "sandbox" when every loaded
##   pack that defines state is noncanonical or test_only, "canonical" otherwise.
## - Effects are idempotent: `set_*` and `unlock_guide` by nature, the rest through grants
##   recorded in `grants` the first time they apply and never applied again.
## - Quests advance in update_quests(), run after every batch of effects.
## - Encounter-only conditions (`meter`, `observed`) read `encounter`, a context the
##   EncounterRunner will fill; outside an encounter they are false.
## - `mastery` reads `learner` (a LearnerModel, D-024); without one every score is 0.
## Logs and errors carry IDs only, never content text.
class_name GameState
extends RefCounted

const QUEST_STEP_LIMIT := 32

var registry: ContentRegistry
var save_namespace := "sandbox"
var flags: Dictionary = {}
var counters: Dictionary = {}
## quest id -> {status: String, stage: String}
var quests: Dictionary = {}
## entry id -> {discovered: bool, parts: {part id: true}}
var guide: Dictionary = {}
var grants: Dictionary = {}
var understanding: Dictionary = {}
var relationships: Dictionary = {}
var reentry := 0
## encounter id -> outcome id (most recent)
var encounter_outcomes: Dictionary = {}
## Dialogue line variation memory: "<dialogue>#<node>" -> last variant index.
var variants: Dictionary = {}
## LearnerModel for `mastery` conditions. Owned and saved separately (its own save section).
var learner: LearnerModel
## WorldCycle (D-029) for dream encounters' Lucidity. Owned and saved separately.
var world: WorldCycle
## True once a `complete_story` effect ran: the ending was reached and play continues as
## post-ending free play (D-034). Saved with the state.
var story_complete := false
## A map change content asked for ({map, spawn}): `travel`, `sleep`, `wake`, `complete_story`
## effects and WorldCycle wakes. The scene takes it (take_travel) when the conversation ends.
var pending_travel: Dictionary = {}
## Set by the EncounterRunner during an encounter: {meters: {}, observed: {}}.
var encounter: Dictionary = {}
var errors: PackedStringArray = []


func _init(reg: ContentRegistry = null) -> void:
	registry = reg
	reset()


## Back to declared defaults. The sandbox uses this for "reset the village".
func reset() -> void:
	flags.clear()
	counters.clear()
	quests.clear()
	guide.clear()
	grants.clear()
	understanding.clear()
	relationships.clear()
	encounter_outcomes.clear()
	variants.clear()
	encounter.clear()
	errors.clear()
	reentry = 0
	story_complete = false
	pending_travel = {}
	if registry == null:
		return
	var canonical := false
	for id in registry.flags:
		flags[id] = bool(registry.flags[id].get("default", false))
	for id in registry.counters:
		counters[id] = int(registry.counters[id].get("default", 0))
	for pid in registry.packs:
		if registry.classification_of_pack(pid) == "canonical":
			canonical = true
	save_namespace = "canonical" if canonical else "sandbox"
	update_quests()


# --- Conditions -------------------------------------------------------------------------

func check(cond) -> bool:
	if cond == null:
		return true
	if not cond is Dictionary:
		return false
	match str(cond.get("op", "")):
		"all":
			for c in cond.get("of", []):
				if not check(c):
					return false
			return true
		"any":
			for c in cond.get("of", []):
				if check(c):
					return true
			return false
		"not":
			return not check(cond.get("condition"))
		"flag":
			return bool(flags.get(cond.get("flag"), false)) == bool(cond.get("value", true))
		"counter":
			return compare(int(counters.get(cond.get("counter"), 0)), str(cond.get("cmp")), int(cond.get("value", 0)))
		"quest_status":
			return quest_status(str(cond.get("quest"))) == str(cond.get("status"))
		"quest_stage":
			var q: Dictionary = quests.get(cond.get("quest"), {})
			return q.get("status") == "active" and q.get("stage") == cond.get("stage")
		"guide_unlocked":
			var g: Dictionary = guide.get(cond.get("entry"), {})
			if cond.has("part"):
				return g.get("parts", {}).has(cond.get("part"))
			return bool(g.get("discovered", false))
		"encounter_outcome":
			return encounter_outcomes.get(cond.get("encounter")) == cond.get("outcome")
		"understanding":
			return compare(int(understanding.get(cond.get("domain"), 0)), str(cond.get("cmp")), int(cond.get("value", 0)))
		"relationship":
			return compare(int(relationships.get(cond.get("character"), 0)), str(cond.get("cmp")), int(cond.get("value", 0)))
		"mastery":
			var score := learner.score(str(cond.get("target")), str(cond.get("skill"))) if learner else 0.0
			return score >= float(cond.get("at_least", 0.0))
		"meter":
			if encounter.is_empty():
				return false
			return compare(int(encounter.get("meters", {}).get(cond.get("meter"), 0)), str(cond.get("cmp")), int(cond.get("value", 0)))
		"observed":
			return encounter.get("observed", {}).has(cond.get("observation"))
		"world_mode":
			var mode := world.mode if world else WorldCycle.WAKING
			return mode == str(cond.get("mode"))
		"day":
			return compare(world.day if world else 1, str(cond.get("cmp")), int(cond.get("value", 1)))
		"story_complete":
			return story_complete == bool(cond.get("value", true))
		"reentry_ready":
			return (world.can_dream() if world else false) == bool(cond.get("value", true))
	errors.append("E_CONDITION_OP %s" % cond.get("op", ""))
	return false


static func compare(a: int, cmp: String, b: int) -> bool:
	match cmp:
		"==": return a == b
		"!=": return a != b
		"<": return a < b
		"<=": return a <= b
		">": return a > b
		">=": return a >= b
	return false


func quest_status(quest_id: String) -> String:
	return str(quests.get(quest_id, {}).get("status", "inactive"))


# --- Effects ----------------------------------------------------------------------------

## Applies effects in order, then advances quests.
func apply(effects: Array) -> void:
	for e in effects:
		_apply_one(e)
	update_quests()


func _apply_one(e: Dictionary) -> void:
	var grant := str(e.get("grant", ""))
	if grant != "":
		if grants.has(grant):
			return
		grants[grant] = true
	match str(e.get("op", "")):
		"set_flag":
			flags[e.get("flag")] = bool(e.get("value", true))
		"set_counter":
			counters[e.get("counter")] = _clamp_counter(str(e.get("counter")), int(e.get("value", 0)))
		"add_counter":
			var id := str(e.get("counter"))
			counters[id] = _clamp_counter(id, int(counters.get(id, 0)) + int(e.get("amount", 0)))
		"set_quest_status":
			_set_quest_status(str(e.get("quest")), str(e.get("status")))
		"set_quest_stage":
			var qid := str(e.get("quest"))
			if quest_status(qid) in ["inactive", "active"]:
				_enter_stage(qid, str(e.get("stage")))
		"unlock_guide":
			var g: Dictionary = guide.get_or_add(str(e.get("entry")), {"discovered": false, "parts": {}})
			g["discovered"] = true
			if e.has("part"):
				var part := str(e.get("part"))
				if bool(e.get("quiet", false)) and not g["parts"].has(part):
					g.get_or_add("quiet", {})[part] = true
				g["parts"][part] = true
		"travel":
			pending_travel = _dest(e.get("to"))
		"complete_story":
			story_complete = true
			pending_travel = _dest(e.get("to"))
		"sleep":
			if world:
				world.sleep_to(_dest(e.get("dream")), _dest(e.get("morning")))
		"wake":
			if world:
				world.wake(false)
		"spend_time":
			# Repeatable by design (D-044): each use spends waking hours, bounded by the day.
			if world:
				world.spend_time(float(e.get("hours", 0)), str(e.get("kind", "default")))
		"grant_understanding":
			var d := str(e.get("domain"))
			understanding[d] = int(understanding.get(d, 0)) + int(e.get("amount", 0))
		"adjust_relationship":
			var c := str(e.get("character"))
			relationships[c] = int(relationships.get(c, 0)) + int(e.get("amount", 0))
		"adjust_reentry":
			reentry += int(e.get("amount", 0))
		_:
			errors.append("E_EFFECT_OP %s" % e.get("op", ""))


static func _dest(d) -> Dictionary:
	if d is Dictionary:
		return {"map": str(d.get("map", "")), "spawn": str(d.get("spawn", ""))}
	return {}


## Returns and clears the pending map change ({} when none).
func take_travel() -> Dictionary:
	var t := pending_travel
	pending_travel = {}
	return t


func _clamp_counter(id: String, v: int) -> int:
	var decl: Dictionary = registry.counters.get(id, {}) if registry else {}
	if decl.has("min"):
		v = maxi(v, int(decl["min"]))
	if decl.has("max"):
		v = mini(v, int(decl["max"]))
	return v


# --- Quests -----------------------------------------------------------------------------

func _set_quest_status(qid: String, status: String) -> void:
	var cur := quest_status(qid)
	match status:
		"active":
			if cur == "inactive":
				var def: Dictionary = registry.quests.get(qid, {}) if registry else {}
				_enter_stage(qid, str(def.get("start", "")))
		"completed", "failed":
			if cur != status:
				var q: Dictionary = quests.get_or_add(qid, {"status": "inactive", "stage": ""})
				q["status"] = status
				if status == "completed":
					_complete(qid)


func _enter_stage(qid: String, stage_id: String) -> void:
	var def: Dictionary = registry.quests.get(qid, {}) if registry else {}
	var stage := _stage(def, stage_id)
	if stage.is_empty():
		errors.append("E_QUEST_STAGE %s#%s" % [qid, stage_id])
		return
	var q: Dictionary = quests.get_or_add(qid, {"status": "inactive", "stage": ""})
	q["status"] = "active"
	q["stage"] = stage_id
	for e in stage.get("on_enter", []):
		_apply_one(e)
	if stage.has("terminal"):
		q["status"] = str(stage["terminal"])
		if q["status"] == "completed":
			_complete(qid)


func _complete(qid: String) -> void:
	var def: Dictionary = registry.quests.get(qid, {}) if registry else {}
	for e in def.get("on_complete", []):
		_apply_one(e)


static func _stage(def: Dictionary, stage_id: String) -> Dictionary:
	for s in def.get("stages", []):
		if str(s.get("id", "")) == stage_id:
			return s
	return {}


## Starts quests whose `start_when` holds and follows stage transitions until stable.
func update_quests() -> void:
	if registry == null:
		return
	for _i in QUEST_STEP_LIMIT:
		var changed := false
		for qid in registry.quests:
			var def: Dictionary = registry.quests[qid]
			var status := quest_status(qid)
			if status == "inactive" and def.has("start_when") and check(def["start_when"]):
				_enter_stage(qid, str(def.get("start", "")))
				changed = true
			elif status == "active":
				var stage := _stage(def, str(quests[qid]["stage"]))
				for t in stage.get("next", []):
					if check(t.get("when")):
						_enter_stage(qid, str(t.get("stage", "")))
						changed = true
						break
		if not changed:
			return
	errors.append("E_QUEST_LOOP")


## Objectives of the active stage with their completion, for a quest log. IDs only.
func objectives(qid: String) -> Array:
	var def: Dictionary = registry.quests.get(qid, {}) if registry else {}
	var stage := _stage(def, str(quests.get(qid, {}).get("stage", "")))
	var out: Array = []
	for o in stage.get("objectives", []):
		out.append({"id": o.get("id"), "text": o.get("text"), "done": check(o.get("complete_when"))})
	return out


# --- Saves ------------------------------------------------------------------------------

## Plain data for the SaveSystem. Stores IDs and pack versions only.
func to_dict() -> Dictionary:
	var versions := {}
	if registry:
		for pid in registry.packs:
			versions[pid] = registry.packs[pid]["manifest"].get("version", "")
	return {
		"namespace": save_namespace, "packs": versions, "flags": flags.duplicate(),
		"counters": counters.duplicate(), "quests": quests.duplicate(true), "guide": guide.duplicate(true),
		"grants": grants.duplicate(), "understanding": understanding.duplicate(),
		"relationships": relationships.duplicate(), "reentry": reentry,
		"encounter_outcomes": encounter_outcomes.duplicate(), "variants": variants.duplicate(),
		"story_complete": story_complete,
	}


## Restores a to_dict() snapshot. Refuses a save from the other namespace.
func from_dict(d: Dictionary) -> bool:
	if str(d.get("namespace", "")) != save_namespace:
		errors.append("E_SAVE_NAMESPACE %s" % d.get("namespace", ""))
		return false
	reset()
	flags.merge(d.get("flags", {}), true)
	counters.merge(d.get("counters", {}), true)
	quests = d.get("quests", {}).duplicate(true)
	guide = d.get("guide", {}).duplicate(true)
	grants = d.get("grants", {}).duplicate()
	understanding = d.get("understanding", {}).duplicate()
	relationships = d.get("relationships", {}).duplicate()
	reentry = int(d.get("reentry", 0))
	encounter_outcomes = d.get("encounter_outcomes", {}).duplicate()
	variants = d.get("variants", {}).duplicate()
	story_complete = bool(d.get("story_complete", false))
	return true
