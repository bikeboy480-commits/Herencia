extends RefCounted
## Touch play in the testing village: stick, talk button, tap to talk, touch dialogue,
## keyboard lift, compact typing view, menu and Android back. Events go through the scene's route_touch.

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
	# A short keyboard (tablet) lifts the whole panel; phones get the compact view (below).
	panel.fit_above_keyboard(250.0)
	if panel.compact:
		msg += "compact view for a short keyboard; "
	if panel.keyboard_lift <= 0 or panel.position.y != -panel.keyboard_lift:
		msg += "panel not lifted (%d); " % panel.keyboard_lift
	var field_bottom := panel.input.position.y + panel.input.size.y - panel.keyboard_lift
	if field_bottom > 250.0:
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


## Phone keyboards (Pixel 9: about two thirds of the screen) at both text sizes, hints on
## and off: a short panel above the keyboard with the field, at least one prompt line, the
## header when it fits, everything inside the panel and nothing under the keyboard.
func test_compact_typing_view() -> String:
	var s := _spawn()
	await tree.process_frame
	var panel: DialoguePanel = s.panel
	var msg := ""
	for large in [false, true]:
		s.settings.values["large_text"] = large
		s.apply_settings()
		var v := _npc(s, "pdp.chr.vendedora")
		s.player.position = v.position + Vector2(40, 0)
		s.camera.snap_now()
		s.toggle_conversation()
		for i in 8:
			if panel.input.visible:
				break
			_tap(s, Vector2(320, 230))
		if not panel.input.visible:
			s.end_conversation()
			s.queue_free()
			return "no reply field"
		for hints in [false, true]:
			panel.hints_enabled = hints
			for top in [173.0, 120.0, 90.0, 60.0]:
				var tag := "%s hints=%s top=%d: " % ["large" if large else "normal", hints, top]
				panel.fit_above_keyboard(top)
				var r := panel.panel_rect
				if not panel.compact or panel.keyboard_lift != 0 or panel.position.y != 0:
					msg += tag + "not compact; "
					continue
				if r.end.y > top or r.position.y < 2 or r.size.y >= DialoguePanel.PANEL.size.y:
					msg += tag + "panel %s does not fit above the keyboard; " % r
				var min_rows := 1 if top >= 90.0 else 0
				if panel.compact_rows < min_rows or panel.compact_rows > panel.prompt_lines.size():
					msg += tag + "%d prompt lines shown; " % panel.compact_rows
				for c in panel.content_rects():
					if not r.encloses(c):
						msg += tag + "row %s outside panel %s; " % [c, r]
				if top >= 120.0 and not panel.compact_header:
					msg += tag + "header dropped; "
				if top >= 120.0 and hints and panel.current_hint().is_empty():
					msg += tag + "hint dropped; "
				if top >= 120.0 and not large and r.position.y < 20:
					msg += tag + "no world left above the panel; "
		panel.hints_enabled = false
		# Taps land where the compact view draws: Salir sits in the header row.
		panel.fit_above_keyboard(120.0)
		var exits := [0]
		panel.exit_requested.connect(func() -> void: exits[0] += 1)
		var salir: Rect2i = panel.footer_buttons().get("exit", Rect2i())
		_tap(s, Vector2(salir.get_center()))
		if exits[0] != 1:
			msg += "Salir not tappable in the compact view; "
		for c in panel.exit_requested.get_connections():
			panel.exit_requested.disconnect(c["callable"])
		if panel.is_open():
			panel.fit_above_keyboard(360.0)
			if panel.compact or panel.panel_rect != DialoguePanel.PANEL:
				msg += "compact view stayed after the keyboard closed; "
		s.end_conversation()
	s.queue_free()
	return msg


## D-048: on a keyboard that leaves no room for the header, "Salir" and "Elegir" move into
## the field row beside "Decir", inside the panel and tappable, at both text sizes and down
## to keyboards that cover almost the whole screen. Choosing instead reaches the menu.
func test_compact_fallback_keeps_elegir_and_salir() -> String:
	var s := _spawn()
	await tree.process_frame
	var panel: DialoguePanel = s.panel
	var msg := ""
	for large in [false, true]:
		s.settings.values["large_text"] = large
		s.apply_settings()
		for top in [90.0, 60.0, 40.0, 20.0, 0.0]:
			var tag := "%s top=%d: " % ["large" if large else "normal", top]
			s.start_interaction("tst.dlg.a", "", [s.player])
			panel.advanced.emit()
			if s.runner.view.get("kind") != "input" or not panel.input.visible:
				msg += tag + "no input; "
				s.end_conversation()
				continue
			panel.fit_above_keyboard(top)
			var r := panel.panel_rect
			var fb := panel.footer_buttons()
			if not fb.has("menu") or not fb.has("exit"):
				msg += tag + "buttons %s; " % fb.keys()
			if r.position.y < 2:
				msg += tag + "panel above the screen %s; " % r
			var field := Rect2i(Rect2(panel.input.position, panel.input.size))
			for c in panel.content_rects():
				if not r.encloses(c):
					msg += tag + "rect %s outside panel %s; " % [c, r]
			for id in fb:
				if (fb[id] as Rect2i).intersects(field) or (fb[id] as Rect2i).intersects(panel.say_button_rect()):
					msg += tag + "%s overlaps the field or Decir; " % id
			if field.size.x < 120:
				msg += tag + "field only %d px; " % field.size.x
			if not panel.compact_header:
				var b: Rect2i = fb.get("menu", Rect2i())
				_tap(s, Vector2(b.get_center()))
				if s.runner.view.get("kind") != "choice":
					msg += tag + "Elegir tap did not open the menu; "
			s.end_conversation()
		# The dropped-header case must actually occur on the lowest keyboards.
		s.start_interaction("tst.dlg.a", "", [s.player])
		panel.advanced.emit()
		panel.fit_above_keyboard(20.0)
		if panel.compact_header:
			msg += "header never dropped (%s); " % ("large" if large else "normal")
		var exits := [0]
		var cb := func() -> void: exits[0] += 1
		panel.exit_requested.connect(cb)
		_tap(s, Vector2((panel.footer_buttons().get("exit", Rect2i()) as Rect2i).get_center()))
		panel.exit_requested.disconnect(cb)
		if exits[0] != 1:
			msg += "Salir not tappable without the header; "
		s.end_conversation()
	s.queue_free()
	return msg


## In the compact view a prompt longer than the shown lines scrolls back by tap, and Decir
## submits from its compact position.
func test_compact_prompt_scroll_and_say() -> String:
	var s := _spawn()
	await tree.process_frame
	var panel: DialoguePanel = s.panel
	var v := _npc(s, "pdp.chr.vendedora")
	s.player.position = v.position + Vector2(40, 0)
	s.camera.snap_now()
	s.toggle_conversation()
	for i in 8:
		if panel.input.visible:
			break
		_tap(s, Vector2(320, 230))
	var msg := ""
	if not panel.input.visible:
		s.queue_free()
		return "no reply field"
	# A long placeholder prompt (six pages) on the panel, at its last page.
	var view := (s.runner.view as Dictionary).duplicate()
	view["text"] = " ".join(PackedStringArray(range(60).map(func(i: int) -> String: return "palabra%d" % i)))
	panel.show_view(view)
	panel.page = panel.pages.size() - 1
	panel._update_input()
	panel.fit_above_keyboard(120.0)
	if panel.prompt_lines.size() > panel.compact_rows:
		var last := panel.compact_scroll
		if last != panel.prompt_lines.size() - panel.compact_rows:
			msg += "prompt not showing its last lines; "
		_tap(s, Vector2(320, panel.text_y + 2))
		if panel.compact_scroll != last - 1:
			msg += "tap did not scroll the prompt back (%d -> %d); " % [last, panel.compact_scroll]
		panel.scroll_prompt(99)
		if panel.compact_scroll != last:
			msg += "prompt did not scroll back to its end; "
	else:
		msg += "long prompt (%d lines) not scrollable; " % panel.prompt_lines.size()
	panel.show_view(s.runner.view)
	panel.input.text = "Buenas tardes"
	var node_before := str(s.runner.view.get("node"))
	_tap(s, Vector2(panel.say_button_rect().get_center()))
	if str(s.runner.view.get("node")) == node_before and s.runner.last_match.is_empty():
		msg += "Decir did not submit in the compact view; "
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
