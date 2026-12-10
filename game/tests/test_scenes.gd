extends RefCounted
## First-slice authoring features (D-037 to D-042): inspectable objects, scene triggers,
## closed exits, staging, readable and image views, slot routing, authored tiles, canonical
## save slots and autosave. Uses the tst_core fixture's map tst.map.c. IDs and counts only.

const SCENE := "res://scenes/testing_village/movement_test.tscn"
const FLAG := "tst.flag.scene"
const CTR := "tst.ctr.a"

var reg: ContentRegistry
var tree: SceneTree


func setup(t: SceneTree) -> void:
	tree = t
	reg = ContentRegistry.new()
	var repo := ProjectSettings.globalize_path("res://").path_join("..").simplify_path()
	reg.load_pack(repo.path_join("tests/fixtures/packs/tst_core"))


func _spawn() -> Node:
	var s: Node = load(SCENE).instantiate()
	var repo := ProjectSettings.globalize_path("res://").path_join("..").simplify_path()
	s.content_roots = PackedStringArray([repo.path_join("tests/fixtures/packs"), repo.path_join("content")])
	s.settings_path = ""
	s.saves_root = "user://test_scene_saves"
	s.staging_instant = true
	tree.root.add_child(s)
	return s


func _frames(n := 3) -> void:
	for i in n:
		await tree.process_frame


func _object(s: Node, id: String) -> Node2D:
	for o in s.map_objects:
		if s.object_of[o]["id"] == id:
			return o
	return null


func _npc(s: Node, id: String) -> PlayerController:
	for n in s.npcs:
		if s.cast_of[n]["id"] == id:
			return n
	return null


func test_matcher_reports_slot_values() -> String:
	var m := IntentMatcher.new(reg)
	var r := m.match_text("hola, amiga")
	if r.get("result") != "intent" or r.get("slots", {}).get("name") != "amiga":
		return "slots %s" % r.get("slots")
	if not m.match_text("hola").get("slots", {"x": 1}).is_empty():
		return "plain greeting should have no slots"
	return ""


func test_answers_route_by_slot_value() -> String:
	var msg := ""
	for case in [["hola amiga", 2], ["hola amigo", 3], ["hola", 3]]:
		var st := GameState.new(reg)
		var r := DialogueRunner.new(reg, st)
		r.start("tst.dlg.slots")
		r.submit(case[0])
		if int(st.counters.get(CTR, 0)) != case[1]:
			msg += "%d: counter %d; " % [case[1], st.counters.get(CTR, 0)]
	return msg


func test_stage_and_view_nodes_in_the_runner() -> String:
	var msg := ""
	var r := DialogueRunner.new(reg, GameState.new(reg))
	var v := r.start("tst.dlg.scene")
	if v.get("kind") != "stage" or v.get("actions", []).size() != 6:
		msg += "stage view %s; " % v.get("kind")
	if r.advance().get("kind") != "stage":
		msg += "advance passed a stage; "
	if r.resume().get("kind") != "line":
		msg += "resume did not continue; "
	v = r.start("tst.dlg.sign")
	if v.get("kind") != "view" or not str(v.get("image", "")).ends_with("assets/guide/fg_a_0.png"):
		msg += "view image %s; " % v.get("image")
	if v.get("text", "") == "" or v.get("text_en", "") == "" or v["text"] == v["text_en"] or v.get("title", "") == "":
		msg += "view text missing or not bilingual; "
	if r.advance().get("kind") != "end":
		msg += "advance past a view; "
	return msg


func test_enter_trigger_plays_staging_once() -> String:
	var s := _spawn()
	var msg := ""
	s.state.flags[FLAG] = true
	s.travel("tst.map.c", "llegada")
	if not s.staging or s.panel.is_open():
		msg += "arrival scene did not start staging; "
	await _frames()
	var c1 := _npc(s, "c1")
	if c1.position != GridMapBuilder.feet_of(Vector2i(5, 2)) or s.player.position != GridMapBuilder.feet_of(Vector2i(2, 3)):
		msg += "staging end positions; "
	if s.player.facing != "down" or s.fade.color.a != 0.0:
		msg += "facing %s fade %.1f; " % [s.player.facing, s.fade.color.a]
	if s.staging or not s.panel.is_open() or s.runner.view.get("kind") != "line":
		msg += "dialogue did not continue after staging; "
	if not s.state.grants.has("tst.map.c.al_llegar"):
		msg += "once trigger not recorded; "
	s.end_conversation()
	await _frames(1)
	s.travel("tst.map.b", "desde_c")
	s.travel("tst.map.c", "llegada")
	if s.panel.is_open() or s.staging:
		msg += "once trigger played twice; "
	s.queue_free()
	return msg


func test_step_trigger_and_closed_exit() -> String:
	var s := _spawn()
	var msg := ""
	s.state.grants["tst.map.c.al_llegar"] = true
	s.travel("tst.map.c", "llegada")
	s._check_exits()
	s.player.position = GridMapBuilder.feet_of(Vector2i(4, 3))
	s._check_step_triggers()
	if not s.panel.is_open() or s.runner.view.get("node", "").get_slice("#", 0) != "tst.dlg.closed":
		msg += "step trigger did not play; "
	s.end_conversation()
	# The closed exit tells its dialogue once per visit and does not move the player.
	s.player.position = GridMapBuilder.feet_of(Vector2i(6, 3))
	s._check_exits()
	s.player.position = GridMapBuilder.feet_of(Vector2i(7, 3))
	s._check_exits()
	if s.map_id != "tst.map.c" or not s.panel.is_open():
		msg += "closed exit: map %s open %s; " % [s.map_id, s.panel.is_open()]
	s.end_conversation()
	s._check_exits()
	if s.panel.is_open():
		msg += "closed exit repeated without stepping off; "
	s.state.counters[CTR] = 1
	s.player.position = GridMapBuilder.feet_of(Vector2i(6, 3))
	s._check_exits()
	s.player.position = GridMapBuilder.feet_of(Vector2i(7, 3))
	s._check_exits()
	if s.map_id != "tst.map.a":
		msg += "open exit did not travel: %s; " % s.map_id
	s.queue_free()
	return msg


func test_inspect_object_shows_readable_view() -> String:
	var s := _spawn()
	var msg := ""
	s.state.grants["tst.map.c.al_llegar"] = true
	s.travel("tst.map.c", "llegada")
	var sign := _object(s, "letrero")
	var nota := _object(s, "nota")
	if sign == null or nota == null or not sign.visible or nota.visible:
		msg += "object presence; "
	if s.object_parts[sign]["body"] == null or s.object_parts[sign]["node"] == null:
		msg += "solid sign without body or tile; "
	s.player.position = GridMapBuilder.feet_of(Vector2i(3, 2))
	if s.nearest_object() != sign:
		msg += "sign not in range; "
	s.toggle_conversation()
	if not s.readable.visible or s.panel.visible or not s.readable.has_text() or s.readable.texture == null:
		msg += "readable view not shown; "
	var es: String = s.readable.shown_text()
	s.readable.toggle_language()
	if s.readable.shown_text() == es or not s.readable.english:
		msg += "language toggle; "
	s.readable.advanced.emit()
	if s.readable.visible or s.panel.is_open() or s.runner.is_active():
		msg += "view did not end the dialogue; "
	s.end_conversation()
	s.state.counters[CTR] = 1
	s.refresh_placements()
	if not nota.visible or s.builder.ground_detail.get_cell_source_id(Vector2i(5, 4)) == -1:
		msg += "conditional object not shown; "
	s.state.counters[CTR] = 0
	s.refresh_placements()
	if nota.visible or s.builder.ground_detail.get_cell_source_id(Vector2i(5, 4)) != -1:
		msg += "conditional object not hidden; "
	s.queue_free()
	return msg


## D-054: a map object with a creature sprite draws its chosen pose y-sorted with the player,
## anchored on the bottom edge of its cells, and conversation framing keeps its whole frame
## above the panel. Injects a creature sprite (the fixture character sheet, 48x64) and an object.
func test_object_sprite_is_drawn_and_framed() -> String:
	var s := _spawn()
	var msg := ""
	var src: Dictionary = s.registry._sprite_docs["tst.spr.chr_a"]
	var d: Dictionary = src["def"].duplicate(true)
	d["id"] = "tst.spr.cr"
	d["class"] = "creature"
	d["animations"] = {"idle": {"row": 0, "sequence": [0], "frame_ms": 1000, "loop": true},
		"low": {"row": 1, "sequence": [2], "frame_ms": 1000, "loop": true}}
	s.registry._sprite_docs["tst.spr.cr"] = {"def": d, "pack": src["pack"], "dir": src["dir"]}
	var m: Dictionary = s.registry.maps["tst.map.c"]
	m["objects"].append({"id": "bicho", "cell": [5, 1], "size": [2, 1], "sprite": "tst.spr.cr",
		"animation": "low", "solid": true, "dialogue": "tst.dlg.sign",
		"conditions": {"op": "flag", "flag": FLAG, "value": false}})
	s.state.grants["tst.map.c.al_llegar"] = true
	s.travel("tst.map.c", "llegada")
	var o := _object(s, "bicho")
	var spr = s.object_parts[o]["node"] if o != null else null
	if not spr is Sprite2D:
		s.queue_free()
		return "no object sprite"
	if spr.get_parent() != s.builder.objects or spr.position != Vector2(192, 64):
		msg += "sprite parent or anchor %s; " % spr.position
	if spr.frame_coords != Vector2i(2, 1) or spr.offset != Vector2(-24, -60):
		msg += "pose %s offset %s; " % [spr.frame_coords, spr.offset]
	if o.get_meta("frame_rect") != Rect2i(Vector2i(-24, -54), Vector2i(48, 64)):
		msg += "frame rect %s; " % o.get_meta("frame_rect")
	if not s.builder.objects.y_sort_enabled:
		msg += "objects not y-sorted; "
	s.player.position = GridMapBuilder.feet_of(Vector2i(5, 2))
	if s.nearest_object() != o:
		msg += "creature not in range; "
	var f: Dictionary = s.toggle_conversation()
	if not f.get("fits", false):
		msg += "framing does not fit; "
	else:
		var top_left: Vector2 = spr.global_position + spr.offset - s.camera.global_position + Vector2(320, 180)
		if top_left.y < 0 or top_left.y + 64 > 196 - 10 or top_left.x < 0 or top_left.x + 48 > 640:
			msg += "frame off screen at %s; " % top_left
	s.end_conversation()
	s.state.flags[FLAG] = true
	s.refresh_placements()
	if spr.visible or s.object_parts[o]["body"].collision_layer != 0:
		msg += "hidden creature still drawn or solid; "
	s.queue_free()
	return msg


func test_authored_tiles_are_placed() -> String:
	var s := _spawn()
	s.state.grants["tst.map.c.al_llegar"] = true
	s.travel("tst.map.c", "llegada")
	var b: GridMapBuilder = s.builder
	var msg := ""
	if b.tiles_placed.get("ground", 0) != 2 or b.tiles_placed.get("overhead", 0) != 1:
		msg += "tiles placed %s; " % b.tiles_placed
	if not b.is_solid(Vector2i(1, 4)) or b.is_solid(Vector2i(3, 4)):
		msg += "solid ground tiles; "
	if b.overhead.get_child_count() < 1 or b.decals.size() != 0:
		msg += "overhead %d decals %d; " % [b.overhead.get_child_count(), b.decals.size()]
	s.queue_free()
	return msg


func test_canonical_slots_and_autosave() -> String:
	var s := _spawn()
	var msg := ""
	s.save_slots = PackedStringArray(s.CANONICAL_SLOTS)
	s.autosave_enabled = true
	for slot in ["1", "2", "3", "auto"]:
		s.saves.delete_slot(slot)
	s.travel("tst.map.b", "llegada")
	if not s.saves.has_slot("auto"):
		msg += "no autosave on area change; "
	s.open_menu()
	s._on_menu("save")
	if s.menu.items != ["save_1", "save_2", "save_3", "back"]:
		msg += "save rows %s; " % [s.menu.items]
	s._on_menu("save_2")
	if not s.saves.has_slot("2") or s.saves.has_slot("1") or s.menu.visible:
		msg += "slot 2 save; "
	s.travel("pdp.map.village", "")
	s.open_menu()
	s._on_menu("load")
	if not "load_auto" in s.menu.items:
		msg += "load rows %s; " % [s.menu.items]
	s._on_menu("load_2")
	if s.map_id != "tst.map.b":
		msg += "loaded into %s; " % s.map_id
	s.open_menu()
	s._on_menu("load")
	s._on_menu("back")
	if s.menu.items != s.main_menu_items():
		msg += "back to main menu; "
	s.menu.close()
	for slot in ["1", "2", "3", "auto"]:
		s.saves.delete_slot(slot)
	s.queue_free()
	return msg


## D-044: from the worst readiness state (a forced wake), a repeatable home activity that uses
## waking hours restores readiness until the next sleep brings a dream. No language, no grants.
func test_repeatable_rest_restores_reentry_after_forced_wake() -> String:
	var s := _spawn()
	var msg := ""
	s.state.grants["tst.map.c.al_llegar"] = true
	s.travel("tst.map.c", "llegada")
	s.state.reentry = int(s.world.reentry_tuning["max"])
	s.world.sleep()
	s.world.wake(true)
	if s.world.can_dream() or s.state.check({"op": "reentry_ready"}):
		msg += "forced wake left readiness %d; " % s.world.readiness()
	s.player.position = GridMapBuilder.feet_of(Vector2i(2, 3))
	var spot := _object(s, "descanso")
	if s.nearest_object() != spot:
		msg += "rest spot not in range; "
	var uses := 0
	while not s.world.can_dream() and uses < 12:
		s.toggle_conversation()
		if not s.panel.is_open():
			msg += "rest did not open; "
			break
		s.end_conversation()
		uses += 1
	if not s.world.can_dream():
		msg += "not ready after %d uses (%d); " % [uses, s.world.readiness()]
	if uses < 2:
		msg += "one use was enough (%d): not a repeatable path test; " % uses
	if s.world.hours_left() <= 0.0 and not s.world.can_dream():
		msg += "day ran out first; "
	s.toggle_conversation()
	if s.runner.view.get("node", "").get_slice("#", 1) != "listo":
		msg += "ready feedback not shown: %s; " % s.runner.view.get("node", "")
	s.end_conversation()
	s.state.apply([{"op": "sleep", "dream": {"map": "tst.map.c", "spawn": "llegada"}, "morning": {"map": "tst.map.c", "spawn": "llegada"}}])
	if not s.world.is_dreaming():
		msg += "sleep after recovery did not dream; "
	s.queue_free()
	return msg


## Shipped tuning: one waking day of the `rest` activity always lifts readiness from the
## forced-wake floor to the dream threshold (D-044 invariant; numbers stay placeholders).
func test_shipped_tuning_recovers_within_one_day() -> String:
	var r := Tuning.load_section("reentry")
	var hours := float(Tuning.load_section("day")["activity_hours"])
	var rate := float(r["per_hour"].get("rest", r["per_hour"].get("default", 0)))
	var best := int(r["after_forced_wake"]) + int(floor(rate * hours))
	if best < int(r["threshold"]):
		return "rest for a whole day reaches %d, threshold %d" % [best, int(r["threshold"])]
	return ""


## D-044: conditional props and characters follow state set during a scene when a staging
## fade or the stage node finishes, so a witnessed change does not wait for the end.
func test_staging_rechecks_conditional_objects() -> String:
	var s := _spawn()
	var msg := ""
	s.state.flags[FLAG] = true
	s.travel("tst.map.c", "llegada")
	var nota := _object(s, "nota")
	if not s.staging or nota.visible:
		msg += "scene did not start with the note hidden; "
	s.state.counters[CTR] = 1
	await _frames()
	if not s.panel.is_open() or not nota.visible:
		msg += "note not shown after staging (open %s); " % s.panel.is_open()
	s.end_conversation()
	s.queue_free()
	return msg


## D-044: a repeating `step` trigger plays again each time the player steps back onto it.
func test_repeating_step_trigger_rearms_off_its_cells() -> String:
	var s := _spawn()
	var msg := ""
	s.state.grants["tst.map.c.al_llegar"] = true
	s.travel("tst.map.c", "llegada")
	for t in s.map_def["triggers"]:
		if t["id"] == "paso":
			t["once"] = false
	var plays := 0
	for i in 3:
		s.player.position = GridMapBuilder.feet_of(Vector2i(4, 3))
		s._check_step_triggers()
		if s.panel.is_open():
			plays += 1
		s.end_conversation()
		s.player.position = GridMapBuilder.feet_of(Vector2i(3, 3))
		s._check_step_triggers()
	if plays != 3:
		msg += "repeating step trigger played %d of 3; " % plays
	s.player.position = GridMapBuilder.feet_of(Vector2i(4, 3))
	s._check_step_triggers()
	s.end_conversation()
	s._last_cell = Vector2i(-1, -1)
	s._check_step_triggers()
	if s.panel.is_open():
		msg += "replayed while standing on it; "
	s.queue_free()
	return msg


## D-045: "Elegir" leaves typing for the input's choice menu without recording anything, and
## the panel offers the button only on inputs that have a menu.
func test_choose_instead_goes_to_the_menu() -> String:
	var msg := ""
	var st := GameState.new(reg)
	st.learner = LearnerModel.new(reg)
	var r := DialogueRunner.new(reg, st)
	r.start("tst.dlg.a")
	r.advance()
	if r.view.get("kind") != "input" or not r.view.get("menu", false):
		return "input view without menu flag: %s" % r.view
	var v := r.choose_instead()
	if v.get("kind") != "choice" or str(v.get("node", "")).get_slice("#", 1) != "n5":
		msg += "choose_instead went to %s; " % v.get("node", "")
	if not st.learner.items.is_empty() or r.choose_instead() != v:
		msg += "choose_instead recorded evidence or acted outside an input; "
	var s := _spawn()
	s.panel.touch_mode = true
	s.start_interaction("tst.dlg.a", "", [s.player])
	s.panel.advanced.emit()
	if not s.panel.footer_buttons().has("menu"):
		msg += "no Elegir button on an input with a menu; "
	s.panel.menu_requested.emit()
	if s.runner.view.get("kind") != "choice" or s.panel.footer_buttons().has("menu"):
		msg += "Elegir did not open the menu; "
	s.end_conversation()
	s.start_interaction("tst.dlg.slots", "", [s.player])
	if s.runner.view.get("kind") != "input" or s.panel.footer_buttons().has("menu") or s.choose_instead():
		msg += "Elegir offered on an input without a menu; "
	s.end_conversation()
	s.queue_free()
	return msg


## Wrapper contract (DB-001): leaving inside a called fragment ends the conversation; the
## caller's commit after the fragment never runs. Only a normal return reaches it.
func test_leaving_a_fragment_never_commits_the_caller() -> String:
	var msg := ""
	var st := GameState.new(reg)
	var r := DialogueRunner.new(reg, st)
	r.start("tst.dlg.wrap")
	if r.view.get("kind") != "line":
		return "fragment line not shown: %s" % r.view
	r.abort()
	if st.flags.get("tst.flag.a", false) or r.is_active():
		msg += "abort inside the fragment committed or stayed active; "
	r.start("tst.dlg.wrap")
	r.advance()
	if not st.flags.get("tst.flag.a", false) or r.is_active():
		msg += "normal return did not commit; "
	return msg


## D-047: a dialogue with `locale: en` shows its text in English; others stay in Spanish.
func test_dialogue_locale_selects_display_language() -> String:
	var st := GameState.new(reg)
	var r := DialogueRunner.new(reg, st)
	var en: Dictionary = r.start("tst.dlg.closed")
	var es: Dictionary = r.start("tst.dlg.wrap")
	if en.get("text") != reg.text("tst.str.closed_1", "en") or es.get("text") != reg.text("tst.str.dlg_a_3"):
		return "locale: en %s es %s" % [en.get("text") == reg.text("tst.str.closed_1", "en"), es.get("text") == reg.text("tst.str.dlg_a_3")]
	return ""
