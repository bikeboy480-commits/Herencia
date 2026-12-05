extends RefCounted
## DialoguePanel layout and the framing scenarios of docs/framing.md, played in the testing
## village scene with the Pueblo de Pruebas cast: multi-page prompt, three stacked replies
## with a wrapped reply that forces scrolling, typed input, hints, and constant clearance.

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
	return s


func _npc(s: Node, character: String) -> PlayerController:
	for n in s.npcs:
		if s.cast_of[n]["character"] == character:
			return n
	return null


func _talk(s: Node, character: String) -> Dictionary:
	var n := _npc(s, character)
	if n == null:
		return {}
	s.player.position = n.position + Vector2(40, 0)
	s.camera.snap_now()
	return s.toggle_conversation()


## Both full frames on screen and at least 10 px above the panel top. Returns "" or a message.
func _clearance(s: Node) -> String:
	var cam: PixelCamera2D = s.camera
	var msg := ""
	for n in [s.player, s.talking_to]:
		var screen: Vector2 = (n as Node2D).global_position - cam.global_position + Vector2(320, 180)
		var frame := Rect2(screen - Vector2(24, 60), Vector2(48, 64))
		if frame.position.x < 0 or frame.end.x > 640 or frame.position.y < 0:
			msg += "%s frame off screen %s; " % [n.name, frame]
		if frame.end.y > DialoguePanel.PANEL.position.y - 10:
			msg += "%s frame bottom %d too close to panel; " % [n.name, frame.end.y]
	return msg


func _inside_panel(p: DialoguePanel) -> String:
	for r in p.content_rects():
		if not Rect2i(DialoguePanel.PANEL).encloses(r):
			return "row %s outside panel; " % r
	return ""


func _key(p: DialoguePanel, code: Key) -> void:
	var ev := InputEventKey.new()
	ev.physical_keycode = code
	ev.pressed = true
	p.handle_key(ev)


func test_panel_geometry() -> String:
	var r := DialoguePanel.PANEL
	var msg := ""
	if r.position.y != 196 or r.end.y > 360 or r.position.x < 0 or r.end.x > 640:
		msg += "panel %s breaks the framing limits; " % r
	if DialoguePanel.HINT_Y + DialoguePanel.ROW > DialoguePanel.FOOTER_Y:
		msg += "hint row overlaps footer; "
	return msg


func test_wrap_keeps_words_and_width() -> String:
	var p := DialoguePanel.new()
	var text := "Esta es una respuesta de prueba muy larga, para ver cómo se ajusta sin cortar ninguna palabra. ¿Sí? ¡Claro!"
	var msg := ""
	for width in [120, 200, 604]:
		var lines := p.wrap_text(text, width)
		if " ".join(lines) != text:
			msg += "words changed at width %d; " % width
		for l in lines:
			if p._w(l) > width:
				msg += "line over %d px; " % width
	var long := p.wrap_text("supercalifragilisticoespialidoso", 70)
	if "".join(long) != "supercalifragilisticoespialidoso" or long.size() < 2:
		msg += "overlong word not split: %s; " % [long]
	p.free()
	return msg


func test_framing_multipage_prompt_and_scrolling_replies() -> String:
	var s := _spawn()
	await tree.process_frame
	var r := _talk(s, "pdp.chr.guia")
	var p: DialoguePanel = s.panel
	var msg := ""
	if r.is_empty() or not r["fits"] or not p.is_open():
		s.queue_free()
		return "guide conversation did not open: %s %s" % [r, s.runner.warnings]
	var cam_pos: Vector2 = s.camera.global_position
	msg += _clearance(s)
	if p.pages.size() < 2:
		msg += "welcome should need 2+ pages, got %d; " % p.pages.size()
	# Page through the welcome with E; framing must not move.
	var guard := 0
	while s.runner.view["kind"] == "line" and guard < 10:
		msg += _inside_panel(p)
		_key(p, KEY_E)
		guard += 1
	if s.runner.view["kind"] != "choice":
		msg += "did not reach the reply menu; "
	if p.view["options"].size() != 4 or p.reply_rows.size() <= DialoguePanel.REPLY_ROWS:
		msg += "menu %d options %d rows, want 4 options and scrolling; " % [p.view["options"].size(), p.reply_rows.size()]
	if p.visible_reply_rows().size() != DialoguePanel.REPLY_ROWS:
		msg += "not three stacked rows; "
	for i in p.view["options"].size():
		p.select(i)
		var shown := p.visible_reply_rows().filter(func(row): return row["option"] == i).size()
		var total := p.reply_rows.filter(func(row): return row["option"] == i).size()
		if shown != total:
			msg += "option %d shows %d of %d rows; " % [i, shown, total]
		msg += _inside_panel(p)
		msg += _clearance(s)
	_key(p, KEY_UP)
	_key(p, KEY_UP)
	if p.selected != 1:
		msg += "Up did not move selection (at %d); " % p.selected
	# Pick the long reply, read the answer, come back to the menu.
	p.select(2)
	_key(p, KEY_E)
	if s.runner.view.get("node") != "pdp.dlg.guia#info_larga":
		msg += "long reply led to %s; " % s.runner.view.get("node")
	_key(p, KEY_E)
	if s.camera.global_position != cam_pos:
		msg += "camera moved during the conversation; "
	p.select(3)
	_key(p, KEY_E)
	_key(p, KEY_E)
	if p.is_open() or s.camera.is_holding() or not s.player.controllable:
		msg += "conversation did not close after the goodbye; "
	s.queue_free()
	return msg


func test_typed_shop_conversation_in_scene() -> String:
	var s := _spawn()
	await tree.process_frame
	var r := _talk(s, "pdp.chr.vendedora")
	var p: DialoguePanel = s.panel
	if r.is_empty() or not p.is_open():
		s.queue_free()
		return "shop conversation did not open"
	var msg := _clearance(s)
	_key(p, KEY_E)
	if p.view["kind"] != "input" or not p.input.visible:
		msg += "reply field not shown; "
	await tree.process_frame
	if p.input.size.y > DialoguePanel.ROW + 2:
		msg += "reply field %d px tall, want one row; " % p.input.size.y
	msg += _inside_panel(p)
	if not p.current_hint().is_empty():
		msg += "hint shown while hints are off; "
	p.input.text_submitted.emit("Buenas tardes")
	_key(p, KEY_E)
	p.hints_enabled = true
	if p.current_hint().get("tier") != 1:
		msg += "first hint tier %s; " % p.current_hint().get("tier")
	p.input.text_submitted.emit("Quiero tortillas")  # not sold: on_unmatched, then retry
	_key(p, KEY_E)
	if p.current_hint().get("tier") != 3:
		msg += "hint did not step up after a miss (%s); " % p.current_hint().get("tier")
	msg += _inside_panel(p)
	p.input.text_submitted.emit("quiero el pan por favor")
	_key(p, KEY_E)
	p.input.text_submitted.emit("Gracias")
	_key(p, KEY_E)
	if p.is_open():
		msg += "conversation still open at %s; " % s.runner.view.get("node")
	if s.state.counters["pdp.ctr.coins"] != 8 or not s.state.flags["pdp.flag.bought_bread"]:
		msg += "purchase not recorded; "
	# The neighbor now thanks the player; the errand quest completed.
	s.player.controllable = true
	_talk(s, "pdp.chr.vecino")
	if s.runner.view.get("node") != "pdp.dlg.vecino#despues":
		msg += "neighbor at %s; " % s.runner.view.get("node")
	s.end_conversation()
	s.state.reset()
	if s.state.counters["pdp.ctr.coins"] != 10:
		msg += "reset did not restore coins; "
	s.queue_free()
	return msg


func test_escape_leaves_conversation() -> String:
	var s := _spawn()
	await tree.process_frame
	_talk(s, "pdp.chr.guia")
	var ev := InputEventKey.new()
	ev.physical_keycode = KEY_ESCAPE
	ev.pressed = true
	s._input(ev)
	var ok: bool = not s.panel.is_open() and not s.camera.is_holding() and s.player.controllable and not s.runner.is_active()
	s.queue_free()
	return "" if ok else "Esc did not leave the conversation"
