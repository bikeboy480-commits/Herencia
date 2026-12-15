extends RefCounted
## Sign text on painted screens (D-058): signs come from the screen data, always show the Spanish
## text inside their rect in the pixel font, and a sign with a reading spot opens up close with
## its English when the player stands there.

const SCENE := "res://scenes/painted_square/square_screen.tscn"

var tree: SceneTree


func setup(t: SceneTree) -> void:
	tree = t


func _spawn() -> Node:
	var s: Node = load(SCENE).instantiate()
	tree.root.add_child(s)
	s.set_process(false)
	return s


func _sign(s: Node, id: String) -> PaintedSign:
	for sg in s.signs:
		if sg.id == id:
			return sg
	return null


func test_signs_load_from_screen_data_in_spanish() -> String:
	var s := _spawn()
	var shop := _sign(s, "sign_test_shop")
	var band := _sign(s, "sign_test_band")
	var msg := ""
	if s.signs.size() != 3 or shop == null or band == null:
		msg = "expected the 2 test signs and the café closed sign, got %d" % s.signs.size()
	elif shop.lines != PackedStringArray(["PRUEBA"]):
		msg = "case upper should show the Spanish in capitals, got %s" % shop.lines
	elif band.lines.size() != 1 or not band.lines[0].contains("ñ") or not band.lines[0].contains("á"):
		msg = "band sign should keep accents and ñ"
	elif shop.material == null or band.material == null:
		msg = "signs with a surface need the face mask"
	elif shop.read_at == null or band.read_at != null:
		msg = "only the shop sign has a reading spot"
	elif shop.position != Vector2.ZERO:
		msg = "screen 1 signs sit at its origin"
	s.queue_free()
	return msg


func test_letters_stay_inside_the_sign_rect() -> String:
	var s := _spawn()
	var msg := ""
	for sg: PaintedSign in s.signs:
		var pts := sg.layout()
		for i in sg.lines.size():
			var w := sg.font.get_string_size(sg.lines[i], HORIZONTAL_ALIGNMENT_LEFT, -1, sg.font_size()).x
			var cap_top := pts[i].y - PaintedSign.CAP * sg.px_scale
			if pts[i].x < sg.rect.position.x or pts[i].x + w > sg.rect.end.x:
				msg = "%s line %d is wider than its rect" % [sg.id, i]
			elif cap_top < sg.rect.position.y or pts[i].y > sg.rect.end.y:
				msg = "%s line %d is outside its rect vertically" % [sg.id, i]
	s.queue_free()
	return msg


func test_layout_centres_and_aligns_like_the_validator() -> String:
	var sg := PaintedSign.new()
	sg.setup({"id": "t", "text": "x.str.t", "rect": {"x": 10, "y": 20, "w": 100, "h": 40}, "ink": "#000000"}, "AB\ncd", null)
	var pts := sg.layout()
	# Block of capitals: 8 + 14 = 22 px, so the first baseline is 20 + 9 + 8 = 37; 2 letters of 7 px.
	var want: Array[Vector2i] = [Vector2i(53, 37), Vector2i(53, 51)]
	sg.align = "right"
	var right := sg.layout()[0].x
	sg.free()
	if pts != want:
		return "layout %s, expected %s" % [pts, want]
	return "" if right == 96 else "right aligned x %d, expected 96" % right


func test_reading_a_sign_up_close_shows_spanish_with_english() -> String:
	var s := _spawn()
	var shop := _sign(s, "sign_test_shop")
	var msg := ""
	s.player.position = Vector2(40, 222)
	if s.toggle_reading() != null:
		msg = "a sign opened from far away"
	s.player.position = shop.position + (shop.read_at as Vector2) + Vector2(10, 0)
	var opened = s.toggle_reading()
	if msg == "" and opened != shop:
		msg = "standing at the reading spot did not open the shop sign"
	elif msg == "":
		var v: Dictionary = s.readable.view
		if not s.readable.visible or v.get("text") != "Prueba" or v.get("text_en") != "Test":
			msg = "readable shows %s" % v
		var before: Vector2 = s.player.position
		Input.action_press("move_left")
		s._process(0.2)
		Input.action_release("move_left")
		if msg == "" and s.player.position != before:
			msg = "the player walked while reading"
		s.toggle_reading()
		if msg == "" and (s.readable.visible or s.reading != null):
			msg = "second press did not close the sign"
	s.queue_free()
	return msg


func test_signs_stay_spanish_with_tester_english_on() -> String:
	var was := TesterLanguage.english
	TesterLanguage.english = true
	var s := _spawn()
	var shop := _sign(s, "sign_test_shop")
	var lines := shop.lines if shop != null else PackedStringArray()
	s.queue_free()
	TesterLanguage.english = was
	return "" if lines == PackedStringArray(["PRUEBA"]) else "sign switched language: %s" % lines
