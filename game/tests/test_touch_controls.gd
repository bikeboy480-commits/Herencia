extends RefCounted
## Touch play in the testing village: stick, talk button, tap to talk, touch dialogue,
## keyboard lift, menu and Android back. Events go through the scene's route_touch.

const SCENE := "res://scenes/testing_village/movement_test.tscn"

var tree: SceneTree


func setup(t: SceneTree) -> void:
	tree = t


func _spawn() -> Node:
	var s: Node = load(SCENE).instantiate()
	var repo := ProjectSettings.globalize_path("res://").path_join("..").simplify_path()
	s.content_roots = PackedStringArray([repo.path_join("tests/fixtures/packs"), repo.path_join("content")])
	s.settings_path = ""
	tree.root.add_child(s)
	s.settings.values["touch_controls"] = true
	s.apply_settings()
	return s


func _npc(s: Node, character: String) -> PlayerController:
	for n in s.npcs:
		if s.cast_of[n]["character"] == character:
			return n
	return null


func _touch(s: Node, pos: Vector2, pressed: bool, index := 0) -> void:
	var ev := InputEventScreenTouch.new()
	ev.position = pos
	ev.pressed = pressed
	ev.index = index
	s.route_touch(ev)


func _drag(s: Node, pos: Vector2, index := 0) -> void:
	var ev := InputEventScreenDrag.new()
	ev.position = pos
	ev.index = index
	s.route_touch(ev)


func _tap(s: Node, pos: Vector2) -> void:
	_touch(s, pos, true)
	_touch(s, pos, false)


func test_stick_moves_player() -> String:
	var s := _spawn()
	await tree.process_frame
	var p: PlayerController = s.player
	var start := p.position
	_touch(s, Vector2(80, 280), true)
	_drag(s, Vector2(110, 280))
	for i in 20:
		await tree.process_frame
	var moved := p.position.x - start.x
	_touch(s, Vector2(110, 280), false)
	var released := Input.get_vector("move_left", "move_right", "move_up", "move_down") == Vector2.ZERO
	s.queue_free()
	if moved <= 1.0:
		return "player did not move right (%.1f px)" % moved
	return "" if released else "move actions still pressed after release"


func test_talk_button_and_touch_dialogue() -> String:
	var s := _spawn()
	await tree.process_frame
	var guide := _npc(s, "pdp.chr.guia")
	s.player.position = guide.position + Vector2(40, 0)
	s.camera.snap_now()
	await tree.process_frame
	var msg := ""
	if not s.touch.talk_ready:
		msg += "talk button not lit next to a character; "
	_tap(s, s.touch.talk_center())
	var panel: DialoguePanel = s.panel
	if not panel.is_open():
		s.queue_free()
		return msg + "talk button did not open the conversation"
	if s.touch.active:
		msg += "field controls still active during the conversation; "
	for i in 8:
		if panel.view.get("kind") == "choice" and panel.on_last_page():
			break
		_tap(s, Vector2(320, 230))
	if panel.view.get("kind") != "choice":
		s.queue_free()
		return msg + "taps did not reach the reply menu (%s)" % panel.view.get("kind")
	var rows: Array = panel.visible_reply_rows()
	var second: Rect2i = rows[1]["rect"]
	var node_before := str(s.runner.view.get("node"))
	_tap(s, Vector2(second.get_center()))
	if panel.selected != int(rows[1]["option"]):
		msg += "first tap did not select the reply; "
	if str(s.runner.view.get("node")) != node_before:
		msg += "first tap already chose; "
	_tap(s, Vector2(second.get_center()))
	if str(s.runner.view.get("node")) == node_before and panel.is_open():
		msg += "second tap did not choose; "
	if panel.is_open():
		var exit: Rect2i = panel.footer_buttons()["exit"]
		_tap(s, Vector2(exit.get_center()))
	if panel.is_open() or not s.player.controllable:
		msg += "Salir did not leave; "
	s.queue_free()
	return msg


func test_tap_character_to_talk() -> String:
	var s := _spawn()
	await tree.process_frame
	var v := _npc(s, "pdp.chr.vendedora")
	s.player.position = v.position + Vector2(40, 0)
	s.camera.snap_now()
	await tree.process_frame
	var screen: Vector2 = s.get_viewport().get_canvas_transform() * (v.global_position - Vector2(0, 30))
	_tap(s, screen)
	var ok: bool = s.panel.is_open()
	s.end_conversation()
	s.queue_free()
	return "" if ok else "tapping the character did not start the conversation"


func test_typed_reply_with_say_button_and_keyboard_lift() -> String:
	var s := _spawn()
	await tree.process_frame
	var v := _npc(s, "pdp.chr.vendedora")
	s.player.position = v.position + Vector2(40, 0)
	s.camera.snap_now()
	s.toggle_conversation()
	var panel: DialoguePanel = s.panel
	_tap(s, Vector2(320, 230))
	var msg := ""
	if panel.view.get("kind") != "input" or not panel.input.visible:
		s.queue_free()
		return "no reply field"
	if panel.input.virtual_keyboard_type != LineEdit.KEYBOARD_TYPE_URL:
		msg += "keyboard allows autocorrect by default; "
	panel.fit_above_keyboard(180.0)
	if panel.keyboard_lift <= 0 or panel.position.y != -panel.keyboard_lift:
		msg += "panel not lifted (%d); " % panel.keyboard_lift
	var field_bottom := panel.input.position.y + panel.input.size.y - panel.keyboard_lift
	if field_bottom > 180.0:
		msg += "reply field bottom %.0f under the keyboard; " % field_bottom
	if DialoguePanel.PANEL.position.y - panel.keyboard_lift < 2:
		msg += "panel lifted off screen; "
	# Taps land on the lifted panel: Decir sits at its lifted position.
	panel.input.text = "Buenas tardes"
	var say := Vector2(panel.say_button_rect().get_center()) - Vector2(0, panel.keyboard_lift)
	var node_before := str(s.runner.view.get("node"))
	_tap(s, say)
	if str(s.runner.view.get("node")) == node_before and s.runner.last_match.is_empty():
		msg += "Decir did not submit; "
	panel.fit_above_keyboard(360.0)
	if panel.keyboard_lift != 0:
		msg += "panel stayed lifted after the keyboard closed; "
	s.end_conversation()
	s.queue_free()
	return msg


func test_large_text_fits_panel() -> String:
	var s := _spawn()
	await tree.process_frame
	s.settings.values["large_text"] = true
	s.apply_settings()
	var panel: DialoguePanel = s.panel
	var msg := ""
	for who in ["pdp.chr.guia", "pdp.chr.vendedora"]:
		var n := _npc(s, who)
		s.player.position = n.position + Vector2(40, 0)
		s.camera.snap_now()
		s.toggle_conversation()
		for i in 8:
			for r in panel.content_rects():
				if not Rect2i(DialoguePanel.PANEL).encloses(r):
					msg += "%s row %s outside panel; " % [who, r]
			if panel.view.get("kind") != "line" and panel.on_last_page():
				break
			_tap(s, Vector2(320, 230))
		s.end_conversation()
	if panel.font_size != 22 or panel.reply_rows_shown != 2:
		msg += "large layout not applied; "
	s.queue_free()
	return msg


func test_menu_and_back() -> String:
	var s := _spawn()
	await tree.process_frame
	var msg := ""
	_tap(s, s.touch.menu_rect().get_center())
	if not s.menu.visible:
		msg += "menu button did not open the menu; "
	var hints_row: Rect2i = s.menu.row_rect(PauseMenu.ITEMS.find("hints"))
	_tap(s, Vector2(hints_row.get_center()))
	if not s.settings.get_flag("hints") or not s.panel.hints_enabled:
		msg += "hints toggle did not apply; "
	s._notification(Node.NOTIFICATION_WM_GO_BACK_REQUEST)
	if s.menu.visible:
		msg += "back did not close the menu; "
	var g := _npc(s, "pdp.chr.guia")
	s.player.position = g.position + Vector2(40, 0)
	s.camera.snap_now()
	s.toggle_conversation()
	s._notification(Node.NOTIFICATION_WM_GO_BACK_REQUEST)
	if s.panel.is_open():
		msg += "back did not leave the conversation; "
	s._notification(Node.NOTIFICATION_WM_GO_BACK_REQUEST)
	if not s.menu.visible:
		msg += "back in the field did not open the menu; "
	if not ScreenMetrics.report().begins_with("Pantalla"):
		msg += "device line missing; "
	s.queue_free()
	return msg
