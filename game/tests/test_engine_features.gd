extends RefCounted
## T-15 engine features: mode and day conditions, sleep and wake travel, post-ending free play,
## quiet Field Guide parts, ally hint at encounter start, map exits in the testing village.
## IDs and counts only; content text is never compared.

const SCENE := "res://scenes/testing_village/movement_test.tscn"
const REENTRY := {"max": 10, "start": 8, "threshold": 6, "cost": 6, "per_hour": {"default": 1},
	"night_without_dream": 3, "after_forced_wake": 1}
const PROFILES := {
	"default": {"start": {"tension": 1, "mutual_understanding": 0, "lucidity": 0}, "max": 5, "dream": false},
	"observation": {"start": {"tension": 0, "mutual_understanding": 0, "lucidity": 0}, "max": 5, "dream": false},
}
const DREAM := {"map": "pdp.map.sueno", "spawn": "llegada"}
const MORNING := {"map": "pdp.map.village", "spawn": "inicio"}

var reg: ContentRegistry
var tree: SceneTree


func setup(t: SceneTree) -> void:
	tree = t
	reg = ContentRegistry.new()
	reg.load_pack(ProjectSettings.globalize_path("res://").path_join("../content/pueblo_de_pruebas").simplify_path())


func _state() -> GameState:
	var st := GameState.new(reg)
	st.world = WorldCycle.new(st, {"activity_hours": 8}, {"lucidity_start": 3, "lucidity_max": 5}, REENTRY)
	return st


func test_world_mode_and_day_conditions() -> String:
	var st := _state()
	var msg := ""
	if not st.check({"op": "world_mode", "mode": "waking"}) or st.check({"op": "world_mode", "mode": "dream"}):
		msg += "waking mode; "
	if not st.check({"op": "day", "cmp": "==", "value": 1}) or st.check({"op": "day", "cmp": ">=", "value": 2}):
		msg += "day 1; "
	st.world.sleep()
	if not st.check({"op": "world_mode", "mode": "dream"}) or not st.check({"op": "day", "cmp": ">=", "value": 2}):
		msg += "after sleep: %s day %d; " % [st.world.mode, st.world.day]
	var bare := GameState.new(reg)
	if not bare.check({"op": "world_mode", "mode": "waking"}) or not bare.check({"op": "day", "cmp": "==", "value": 1}):
		msg += "no WorldCycle should read waking day 1; "
	return msg


func test_sleep_effect_dreams_then_wake_returns() -> String:
	var st := _state()
	var msg := ""
	st.apply([{"op": "sleep", "dream": DREAM, "morning": MORNING}])
	if not st.world.is_dreaming() or st.take_travel() != DREAM:
		msg += "sleep did not travel to the dream; "
	if st.world.return_to != MORNING:
		msg += "return point %s; " % st.world.return_to
	var saved := st.world.to_dict()
	st.apply([{"op": "wake"}])
	if st.world.is_dreaming() or st.take_travel() != MORNING or not st.world.return_to.is_empty():
		msg += "wake did not return; "
	var again := _state()
	again.world.load_dict(saved, null)
	if again.world.return_to != MORNING:
		msg += "return point not restored from save; "
	return msg


func test_sleep_without_dream_goes_to_morning() -> String:
	var st := _state()
	st.reentry = 0
	st.apply([{"op": "sleep", "dream": DREAM, "morning": MORNING}])
	if st.world.is_dreaming() or st.take_travel() != MORNING:
		return "rested night should travel to the morning spot"
	return ""


func test_forced_wake_returns_to_morning() -> String:
	var st := _state()
	st.apply([{"op": "sleep", "dream": DREAM, "morning": MORNING}])
	st.take_travel()
	st.world.lucidity_from_encounter(0)
	if st.world.last_wake != "forced" or st.take_travel() != MORNING:
		return "forced wake: %s" % st.world.last_wake
	return ""


func test_complete_story_and_post_ending_save() -> String:
	var st := _state()
	var msg := ""
	if st.check({"op": "story_complete"}) or not st.check({"op": "story_complete", "value": false}):
		msg += "story complete at start; "
	st.apply([{"op": "complete_story", "to": MORNING}])
	if not st.story_complete or st.take_travel() != MORNING or not st.check({"op": "story_complete"}):
		msg += "complete_story; "
	var d := st.to_dict()
	var back := _state()
	back.from_dict(d)
	if not back.story_complete:
		msg += "story_complete not saved; "
	back.reset()
	if back.story_complete:
		msg += "reset kept story_complete; "
	return msg


func test_quiet_guide_parts_show_no_new_marker() -> String:
	var st := GameState.new(reg)
	var g := FieldGuide.new(reg, st)
	var entry := ""
	var parts: Array = []
	for id in reg.guide_entries:
		parts = reg.guide_entries[id].get("original", [])
		if parts.size() >= 2:
			entry = id
			break
	if entry == "":
		return "no guide entry with two original parts"
	st.apply([{"op": "unlock_guide", "entry": entry, "part": parts[0]["id"], "quiet": true}])
	var msg := ""
	if g.new_count() != 0 or g.entries().is_empty() or g.entries()[0]["unlocked"] != 1:
		msg += "quiet unlock: new %d; " % g.new_count()
	st.apply([{"op": "unlock_guide", "entry": entry, "part": parts[1]["id"]}])
	if g.new_count() != 1:
		msg += "loud unlock not new; "
	var view := g.entry_view(entry)
	var flags := {}
	for p in view["layers"]["original"]:
		flags[p["id"]] = p["new"]
	if flags.get(parts[0]["id"]) != false or flags.get(parts[1]["id"]) != true:
		msg += "part flags %s; " % flags
	var restored := GameState.new(reg)
	restored.from_dict(st.to_dict())
	if restored.guide[entry].get("quiet", {}).size() != 1 or FieldGuide.new(reg, restored).new_count() != 1:
		msg += "quiet parts not saved; "
	reg.guide_entries[entry]["quiet"] = true
	if g.new_count() != 0:
		msg += "quiet entry still new; "
	reg.guide_entries[entry].erase("quiet")
	return msg


func _encounter_with_ally(cond) -> Array:
	var eid := ""
	for id in reg.encounters:
		eid = id
		break
	var enc: Dictionary = reg.encounters[eid]
	var ally := ""
	for cid in reg.characters:
		if not cid in enc.get("participants", []):
			ally = cid
			break
	var text_key := str(reg.characters[ally].get("name", ""))
	var hint := {"character": ally, "text": text_key}
	if cond != null:
		hint["conditions"] = cond
	enc["ally_hint"] = hint
	return [eid, ally]


func test_ally_hint_speaks_first_when_conditions_hold() -> String:
	var info := _encounter_with_ally({"op": "flag", "flag": reg.flags.keys()[0], "value": true})
	var eid: String = info[0]
	var msg := ""
	var st := GameState.new(reg)
	var r := EncounterRunner.new(reg, st, null, PROFILES)
	var v := r.start(eid)
	if v.get("speaker") == info[1] or "ally_hint %s" % info[1] in r.trace:
		msg += "hint shown while its condition fails; "
	st.flags[reg.flags.keys()[0]] = true
	v = r.start(eid)
	if v.get("kind") != "line" or v.get("speaker") != info[1] or v.get("speaker_name") == "":
		msg += "first line speaker %s; " % v.get("speaker")
	var meters_before: Dictionary = r.meters.duplicate()
	v = r.advance()
	if v.get("speaker") == info[1] or r.meters != meters_before:
		msg += "hint repeated or moved meters; "
	reg.encounters[eid].erase("ally_hint")
	return msg


func _spawn() -> Node:
	var s: Node = load(SCENE).instantiate()
	var repo := ProjectSettings.globalize_path("res://").path_join("..").simplify_path()
	s.content_roots = PackedStringArray([repo.path_join("tests/fixtures/packs"), repo.path_join("content")])
	s.settings_path = ""
	s.saves_root = "user://test_feature_saves"
	tree.root.add_child(s)
	return s


func test_scene_exits_and_travel() -> String:
	var s := _spawn()
	var msg := ""
	if not s.travel("tst.map.a", "inicio") or s.map_id != "tst.map.a" or s.npcs.size() != 2:
		msg += "travel to tst.map.a: %s npcs %d; " % [s.map_id, s.npcs.size()]
	s._check_exits()  # arms exits: arrival spot is not an exit
	s.player.position = GridMapBuilder.feet_of(Vector2i(6, 2))
	s._check_exits()
	if s.map_id != "tst.map.b" or s.player.position != GridMapBuilder.feet_of(Vector2i(0, 0)):
		msg += "exit led to %s at %s; " % [s.map_id, s.player.position]
	s.player.position = GridMapBuilder.feet_of(Vector2i(3, 1))
	s.registry.maps["tst.map.a"]["realm"] = "dream"
	s._check_exits()
	if s.map_id != "tst.map.b":
		msg += "exit crossed realms; "
	s.registry.maps["tst.map.a"].erase("realm")
	s.state.pending_travel = {"map": "pdp.map.village", "spawn": "inicio"}
	s.end_conversation()
	if s.map_id != "pdp.map.village" or s.npcs.is_empty():
		msg += "pending travel after a conversation: %s; " % s.map_id
	s.queue_free()
	return msg


func test_scene_saves_the_map() -> String:
	var s := _spawn()
	s.saves.delete_slot(s.SAVE_SLOT)
	var msg := ""
	s.travel("tst.map.b", "llegada")
	s.player.position = GridMapBuilder.feet_of(Vector2i(1, 1))
	s.save_game()
	s.travel("pdp.map.village", "")
	s.load_game()
	if s.map_id != "tst.map.b" or s.player.position != GridMapBuilder.feet_of(Vector2i(1, 1)):
		msg += "loaded into %s at %s; " % [s.map_id, s.player.position]
	s._on_menu("reset")
	if s.map_id != "pdp.map.village":
		msg += "reset left the player in %s; " % s.map_id
	s.saves.delete_slot(s.SAVE_SLOT)
	s.queue_free()
	return msg
