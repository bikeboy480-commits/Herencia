extends RefCounted
## First-slice blockout smoke tests (sealed pack `sl1` in herencia-content, beside this repo).
## Skipped when the pack is not checked out (engine CI). Plays the critical route through the
## TD wrapper dialogues with menu choices only (T01), checks interruption (T07), recovery and
## reentry persistence (T04 to T06). Opaque IDs only; failures report codes, never text.

const SCENE := "res://scenes/testing_village/movement_test.tscn"
const Q := "sl1.qst.q01"

var tree: SceneTree
var roots: PackedStringArray
var available := false


func setup(t: SceneTree) -> void:
	tree = t
	var repo := ProjectSettings.globalize_path("res://").path_join("..").simplify_path()
	var content := repo.path_join("../herencia-content/content").simplify_path()
	available = DirAccess.dir_exists_absolute(content.path_join("sl1"))
	roots = PackedStringArray([content, repo.path_join("content")])


func _spawn() -> Node:
	var s: Node = load(SCENE).instantiate()
	s.content_roots = roots
	s.settings_path = ""
	s.saves_root = "user://test_slice_saves"
	s.staging_instant = true
	tree.root.add_child(s)
	return s


func _frames(n := 3) -> void:
	for i in n:
		await tree.process_frame


func _f(s: Node, n: int) -> bool:
	return bool(s.state.flags.get("sl1.flag.f%02d" % n, false))


func _stage(s: Node) -> String:
	var q: Dictionary = s.state.quests.get(Q, {})
	return "%s:%s" % [q.get("status", "inactive"), q.get("stage", "")]


## Plays whatever conversation is open (and scenes that start after it) to the end. `picks`
## gives the option index for each choice in order; 0 when it runs out.
func _drive(s: Node, picks: Array = []) -> void:
	for i in 80:
		await _frames(2)
		if s.staging:
			continue
		if not s.runner.is_active() or not (s.panel.is_open() or s.readable.visible):
			await _frames(2)
			if not s.runner.is_active() and not s.staging:
				return
			continue
		var v: Dictionary = s.runner.view
		match str(v.get("kind")):
			"line":
				s.panel.advanced.emit()
			"view":
				s.readable.advanced.emit()
			"choice":
				var k: int = picks.pop_front() if not picks.is_empty() else 0
				s.panel.chosen.emit(int(v["options"][k]["index"]))
			_:
				return


func test_t01_critical_route_menu_only() -> String:
	if not available:
		print("  (skipped: herencia-content sl1 not checked out)")
		return ""
	var s := _spawn()
	var msg := ""
	s.travel("sl1.map.casa_us", "inicio")
	s.state.update_quests()
	if _stage(s) != "active:s01":
		msg += "start %s; " % _stage(s)
	s.start_interaction("sl1.dlg.w01", "", [s.player])
	await _drive(s)
	if not _f(s, 1) or s.map_id != "sl1.map.calle" or _stage(s) != "active:s03":
		msg += "B01-B02: f01 %s map %s stage %s; " % [_f(s, 1), s.map_id, _stage(s)]
	s.start_interaction("sl1.dlg.w03", "", [s.player])
	await _drive(s)
	s.start_interaction("sl1.dlg.w06", "", [s.player])
	await _drive(s)
	if _stage(s) != "active:s05":
		msg += "B03-B05 stage %s; " % _stage(s)
	s.travel("sl1.map.casa", "puerta")
	s.start_interaction("sl1.dlg.w09", "", [s.player])
	await _drive(s)
	if s.map_id != "sl1.map.bosque" or _stage(s) != "active:s06":
		msg += "B06 sleep: map %s stage %s; " % [s.map_id, _stage(s)]
	s.start_interaction("sl1.dlg.w12", "", [s.player])
	await _drive(s)
	s.start_interaction("sl1.dlg.w17", "", [s.player])
	await _drive(s)
	if not _f(s, 7) or not _f(s, 8) or _stage(s) != "active:s08":
		msg += "B10-B11: f07 %s f08 %s stage %s; " % [_f(s, 7), _f(s, 8), _stage(s)]
	s.start_interaction("sl1.dlg.w20", "", [s.player])
	await _drive(s)
	if s.map_id != "sl1.map.casa" or _stage(s) != "active:s09" or _f(s, 9):
		msg += "B12-B13: map %s stage %s f09 %s; " % [s.map_id, _stage(s), _f(s, 9)]
	# B14: readiness after one dream is below the threshold; rest (D-044) until ready.
	var uses := 0
	while not s.world.can_dream() and uses < 8:
		s.start_interaction("sl1.dlg.w10", "", [s.player])
		await _drive(s)
		uses += 1
	if not s.world.can_dream():
		msg += "rest did not restore readiness; "
	s.start_interaction("sl1.dlg.w09", "", [s.player])
	await _drive(s)
	if s.map_id != "sl1.map.bosque" or _stage(s) != "completed:s10" or not _f(s, 10):
		msg += "B16 reentry: map %s stage %s; " % [s.map_id, _stage(s)]
	if s.state.grants.size() > 6:
		msg += "unexpected grants %d; " % s.state.grants.size()
	s.queue_free()
	return msg


func test_t07_interruptions_never_commit_or_lose_state() -> String:
	if not available:
		return ""
	var s := _spawn()
	var msg := ""
	s.travel("sl1.map.casa_us", "inicio")
	s.state.update_quests()
	s.start_interaction("sl1.dlg.w01", "", [s.player])
	await _frames(2)
	s.end_conversation()
	await _frames(3)
	if _f(s, 1) or _stage(s) != "active:s01":
		msg += "leaving B01 early committed; "
	# B11 cut short after the handover commit: the prepared state stays, the replay trigger
	# plays the acknowledgment once.
	for n in [1, 2, 3, 4, 5]:
		s.state.flags["sl1.flag.f%02d" % n] = true
	s.state.update_quests()
	s.state.apply([{"op": "sleep", "dream": {"map": "sl1.map.bosque", "spawn": "reentrada"},
		"morning": {"map": "sl1.map.casa", "spawn": "cama"}}])
	s.take_pending_travel()
	await _drive(s)
	s.staging_instant = false  # real staging time, so the scene can be cut mid-stage
	s.start_interaction("sl1.dlg.w17", "", [s.player])
	for i in 6:
		await _frames(2)
		if s.staging:
			break
		if s.runner.view.get("kind") == "line":
			s.panel.advanced.emit()
		elif s.runner.view.get("kind") == "choice":
			s.panel.chosen.emit(0)
	s.end_conversation()
	s.staging_instant = true
	if not _f(s, 7) or _f(s, 8):
		msg += "cut B11: f07 %s f08 %s; " % [_f(s, 7), _f(s, 8)]
	await _drive(s)
	if not _f(s, 8) or s.runner.is_active():
		msg += "replay trigger did not finish B11; "
	var shown := 0
	for o in s.map_objects:
		if o.visible and s.object_of[o].get("conditions", {}).get("flag", "") == "sl1.flag.f07":
			shown += 1
	if shown != 1:
		msg += "prepared props shown %d; " % shown
	s.queue_free()
	return msg
