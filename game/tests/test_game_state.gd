extends RefCounted
## GameState: conditions, idempotent effects, counter clamps, quests, reset and save namespace.

var reg: ContentRegistry


func setup(_t: SceneTree) -> void:
	reg = ContentRegistry.new()
	reg.load_pack(ProjectSettings.globalize_path("res://").path_join("../content/pueblo_de_pruebas").simplify_path())


func test_defaults_and_namespace() -> String:
	var s := GameState.new(reg)
	var msg := ""
	if s.counters.get("pdp.ctr.coins") != 10:
		msg += "coins default %s; " % s.counters.get("pdp.ctr.coins")
	if s.flags.get("pdp.flag.bought_bread") != false:
		msg += "flag default; "
	if s.save_namespace != "sandbox":
		msg += "namespace %s; " % s.save_namespace
	if s.quest_status("pdp.qst.pan") != "inactive":
		msg += "quest not inactive; "
	return msg


func test_conditions() -> String:
	var s := GameState.new(reg)
	s.flags["pdp.flag.met_vendor"] = true
	var t := [
		[{"op": "flag", "flag": "pdp.flag.met_vendor", "value": true}, true],
		[{"op": "not", "condition": {"op": "flag", "flag": "pdp.flag.met_vendor", "value": true}}, false],
		[{"op": "all", "of": [{"op": "counter", "counter": "pdp.ctr.coins", "cmp": ">=", "value": 10},
				{"op": "quest_status", "quest": "pdp.qst.pan", "status": "inactive"}]}, true],
		[{"op": "any", "of": [{"op": "counter", "counter": "pdp.ctr.coins", "cmp": "<", "value": 3},
				{"op": "guide_unlocked", "entry": "pdp.fg.criatura_a"}]}, false],
		[{"op": "meter", "meter": "tension", "cmp": ">=", "value": 0}, false],
		[{"op": "mastery", "target": "pdp.int.greet", "skill": "recognition", "at_least": 0.5}, false],
		[{"op": "relationship", "character": "pdp.chr.vecino", "cmp": "==", "value": 0}, true],
	]
	var bad := PackedStringArray()
	for i in t.size():
		if s.check(t[i][0]) != t[i][1]:
			bad.append(str(i))
	return "" if bad.is_empty() and s.errors.is_empty() else "cases %s %s" % [bad, s.errors]


func test_grants_apply_once_and_clamp() -> String:
	var s := GameState.new(reg)
	var buy := [{"op": "add_counter", "counter": "pdp.ctr.coins", "amount": -2, "grant": "pdp.grant.compra_pan"}]
	s.apply(buy)
	s.apply(buy)
	var msg := "" if s.counters["pdp.ctr.coins"] == 8 else "coins %d after double apply; " % s.counters["pdp.ctr.coins"]
	s.apply([{"op": "set_counter", "counter": "pdp.ctr.coins", "value": 500}])
	if s.counters["pdp.ctr.coins"] != 99:
		msg += "max clamp %d; " % s.counters["pdp.ctr.coins"]
	s.apply([{"op": "add_counter", "counter": "pdp.ctr.coins", "amount": -1000, "grant": "x.grant.t"}])
	if s.counters["pdp.ctr.coins"] != 0:
		msg += "min clamp %d; " % s.counters["pdp.ctr.coins"]
	return msg


func test_quest_runs_to_completion_once() -> String:
	var s := GameState.new(reg)
	s.apply([{"op": "set_quest_status", "quest": "pdp.qst.pan", "status": "active"}])
	var msg := ""
	if s.quest_status("pdp.qst.pan") != "active" or s.quests["pdp.qst.pan"]["stage"] != "comprar":
		msg += "not started at comprar %s; " % s.quests
	if s.objectives("pdp.qst.pan")[0]["done"]:
		msg += "objective done too early; "
	s.apply([{"op": "set_flag", "flag": "pdp.flag.bought_bread", "value": true}])
	if s.quest_status("pdp.qst.pan") != "completed":
		msg += "not completed: %s; " % s.quests
	s.apply([{"op": "set_quest_status", "quest": "pdp.qst.pan", "status": "active"}])
	s.apply([{"op": "set_quest_status", "quest": "pdp.qst.pan", "status": "completed"}])
	if s.relationships.get("pdp.chr.vecino", 0) != 1 or s.understanding.get("expresion", 0) != 1:
		msg += "rewards %s %s; " % [s.relationships, s.understanding]
	return msg + ("" if s.errors.is_empty() else str(s.errors))


func test_reset_and_save_round_trip() -> String:
	var s := GameState.new(reg)
	s.apply([{"op": "set_flag", "flag": "pdp.flag.met_vendor", "value": true},
		{"op": "unlock_guide", "entry": "pdp.fg.criatura_a", "part": "orig1"}])
	var snap := s.to_dict()
	s.reset()
	var msg := ""
	if s.flags["pdp.flag.met_vendor"] or not s.guide.is_empty():
		msg += "reset kept state; "
	if not s.from_dict(snap) or not s.flags["pdp.flag.met_vendor"] \
			or not s.check({"op": "guide_unlocked", "entry": "pdp.fg.criatura_a", "part": "orig1"}):
		msg += "round trip lost state; "
	if snap["packs"].get("pueblo_de_pruebas") != reg.packs["pueblo_de_pruebas"]["manifest"]["version"]:
		msg += "pack version missing from save; "
	snap["namespace"] = "canonical"
	if s.from_dict(snap):
		msg += "accepted a save from the other namespace; "
	return msg
