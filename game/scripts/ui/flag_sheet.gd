## The playtest flag button and its sheet (test builds only, docs/playtest-flags.md).
##
## A small "Flag" button sits at the top right, left of the menu button: well away from the
## stick (bottom left) and the talk buttons (bottom right). Tapping it (or F9) takes a screenshot
## of what is on screen, then opens a short sheet at the top of the screen (above the keyboard):
##   title + status     how many flags wait to send, and why
##   thumbnail | note   type a note, or hold "Hold to talk" and say it (added to the note)
##             | Send  Cancel
## A phone is set up once through the same sheet (open_setup, shown on the first start of the
## village build and from the menu): paste the setup code, first name, English help yes or no.
## Flags can be made before that; they wait on the phone.
## The owner routes touches and keys here first (handle_touch / handle_key) and gives the sheet
## the scene context when a flag is sent (context_provider). Text is English: a tester tool.
class_name FlagSheet
extends Control

signal opened
signal closed
## The tester chose whether to see English under the Spanish.
signal english_chosen(on: bool)
## A setup code brought the voice key, saved where the talk mic reads it.
signal voice_key_saved

const FONT_PATH := "res://assets/fonts/departure_mono/DepartureMono-Regular.otf"
const BUTTON_SIZE := Vector2(44, 24)
const GAP := 8.0
const PANEL_W := 460.0
const PANEL_H := 86.0
const PANEL_TOP := 6.0
const THUMB := Vector2(96, 54)
const C_FILL := Color("#f8ebc5")
const C_INK := Color("#50392c")
const C_DIM := Color("#8a6d55")
const C_MIC := Color("#a8483a")
const C_FLAG := Color("#c0503a")

var font: Font
var flags: PlaytestFlags
var speech: SpeechInput
## Returns the context Dictionary for a new flag (section, screen, position...).
var context_provider: Callable
## The menu button's rect (viewport px): the flag button sits just left of it.
var menu_rect := Rect2(572, 10, 52, 24)
var is_open := false
## What the sheet shows: "note" (a flag), or the setup steps "code", "name", "english".
var step := "note"
var shot: Image
var _thumb: ImageTexture
var note: LineEdit
var _button_index := -1
var _mic_index := -1
var _pressed := ""
var message := ""


func _init() -> void:
	name = "FlagSheet"
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = Vector2(640, 360)
	font = load(FONT_PATH)
	flags = PlaytestFlags.new()
	add_child(flags)
	flags.changed.connect(queue_redraw)
	flags.filed.connect(func(n: int): message = "Filed as issue #%d." % n; queue_redraw())
	speech = SpeechInput.new()
	speech.language = "multi"
	add_child(speech)
	speech.heard.connect(_on_heard)
	speech.failed.connect(func(r: String): message = "Voice: %s" % r.replace("_", " "); queue_redraw())
	speech.listening_changed.connect(func(_on: bool): queue_redraw())
	note = LineEdit.new()
	note.add_theme_font_override("font", font)
	note.add_theme_font_size_override("font_size", 11)
	note.add_theme_color_override("font_color", C_INK)
	note.add_theme_color_override("caret_color", C_INK)
	note.add_theme_color_override("font_placeholder_color", C_DIM)
	note.add_theme_constant_override("minimum_character_width", 0)
	var box := StyleBoxFlat.new()
	box.bg_color = Color("#ead8b0")
	box.content_margin_left = 3
	box.content_margin_right = 3
	box.content_margin_top = 0
	box.content_margin_bottom = 0
	for s in ["normal", "focus", "read_only"]:
		note.add_theme_stylebox_override(s, box)
	note.context_menu_enabled = false
	note.visible = false
	note.text_submitted.connect(func(_t: String): _primary())
	add_child(note)


func _enter_tree() -> void:
	size = get_viewport_rect().size


func button_rect() -> Rect2:
	return Rect2(menu_rect.position.x - GAP - BUTTON_SIZE.x, menu_rect.position.y, BUTTON_SIZE.x, BUTTON_SIZE.y)


func panel_rect() -> Rect2:
	var w := size.x
	return Rect2(roundf((w - PANEL_W) / 2.0), PANEL_TOP, PANEL_W, PANEL_H)


func _right_x() -> float:
	return panel_rect().position.x + 8 + THUMB.x + 8


## Buttons on the bottom row of the sheet, right to left; the mic takes the room left over.
func buttons() -> Dictionary:
	var p := panel_rect()
	var y := p.position.y + 54
	var out := {}
	var x := p.end.x - 8
	for id in {"note": ["cancel", "send"], "code": ["skip", "paste"], "name": ["save_name"],
			"english": ["english_no", "english_yes"]}[step]:
		var w := font.get_string_size(_label(id), HORIZONTAL_ALIGNMENT_LEFT, -1, 11).x + 16
		x -= w
		out[id] = Rect2(x, y, w, 24)
		x -= 6
	if step == "note":
		out["mic"] = Rect2(_right_x(), y, x - _right_x(), 24)
	return out


func _label(id: String) -> String:
	match id:
		"cancel": return "Cancel"
		"send": return "Send"
		"skip": return "Later"
		"paste": return "Paste the code"
		"save_name": return "Next"
		"english_yes": return "Yes, show English"
		"english_no": return "No, just Spanish"
		"mic":
			if not speech.has_key():
				return "Type your note above"
			if speech.listening:
				return "Listening... let go to stop"
			if speech.busy:
				return "Hearing..."
			return "Hold to talk"
	return id


func needs_setup() -> bool:
	return not flags.has_token() or flags.tester == ""


## Opens the setup steps: the code (skipped when a working token is here), name, English help.
func open_setup() -> void:
	if is_open:
		return
	shot = null
	_thumb = null
	is_open = true
	_go("name" if flags.has_token() and flags.state != "bad_token" else "code")
	opened.emit()


func _go(to: String) -> void:
	step = to
	message = ""
	note.text = flags.tester if step == "name" else ""
	note.visible = step != "english"
	_layout_note()
	if step == "name" or step == "note":
		note.grab_focus.call_deferred()
	else:
		note.release_focus()
		DisplayServer.virtual_keyboard_hide()
	queue_redraw()


## Takes a pasted setup code (the whole text message is fine) or a bare flags token.
func use_code(text: String) -> bool:
	var code := PlaytestFlags.read_code(text)
	if not flags.set_token(str(code.get("flags", text))):
		message = "That is not the code. Copy the whole message again."
		note.text = ""
		queue_redraw()
		return false
	if str(code.get("voice", "")) != "":
		speech.set_key(code["voice"])
		voice_key_saved.emit()
	_go("name")
	return true


## The text to send to another tester's phone, or "" when this phone has no token.
func invite() -> String:
	if not flags.has_token():
		return ""
	return ("Herencia setup: copy this whole message, open the game and tap Paste the code.\n"
		+ PlaytestFlags.make_code(flags.token, speech.api_key))


## Takes the screenshot and opens the sheet.
func open() -> void:
	if is_open:
		return
	var vp := get_viewport()
	shot = vp.get_texture().get_image() if vp != null else null
	_thumb = null
	if shot != null and not shot.is_empty():
		var small := shot.duplicate() as Image
		small.resize(int(THUMB.x), int(THUMB.y), Image.INTERPOLATE_BILINEAR)
		_thumb = ImageTexture.create_from_image(small)
	is_open = true
	_go("note")
	opened.emit()


func close() -> void:
	if not is_open:
		return
	speech.cancel()
	is_open = false
	note.visible = false
	note.release_focus()
	DisplayServer.virtual_keyboard_hide()
	_button_index = -1
	_mic_index = -1
	_pressed = ""
	closed.emit()
	queue_redraw()


func _layout_note() -> void:
	var p := panel_rect()
	var x := _right_x() if step == "note" else p.position.x + 8
	note.secret = step == "code"
	note.max_length = {"note": 400, "name": PlaytestFlags.NAME_CHARS}.get(step, 0)
	note.placeholder_text = {"note": "What did you notice? Type or hold to talk",
		"code": "Tap Paste the code (or paste it here)", "name": "Your first name or a nickname"}.get(step, "")
	note.position = Vector2(x, p.position.y + 28)
	note.size = Vector2(p.end.x - 8 - x, 18)


## Enter in the field, or the step's main button. Sending closes the sheet; the flag waits on
## the device until sent.
func _primary() -> void:
	match step:
		"code":
			use_code(note.text)
			return
		"name":
			if note.text.strip_edges() == "":
				message = "Type a name first."
				queue_redraw()
				return
			flags.set_tester(note.text)
			_go("english")
			return
		"english":
			return
	var ctx: Dictionary = context_provider.call() if context_provider.is_valid() else {}
	flags.add(note.text, shot, ctx)
	close()


func _on_heard(text: String, _confidence: float) -> void:
	if text.strip_edges() == "":
		message = "Didn't catch that."
	else:
		note.text = (note.text.strip_edges() + " " + text).strip_edges()
		note.caret_column = note.text.length()
		message = ""
	queue_redraw()


## Touches (viewport px). Returns true when used: the button always, everything while open.
func handle_touch(event: InputEvent) -> bool:
	if not (event is InputEventScreenTouch or event is InputEventScreenDrag):
		return false
	var pos: Vector2 = event.position
	if not is_open:
		if event is InputEventScreenTouch:
			if event.pressed and button_rect().grow(4).has_point(pos):
				_button_index = event.index
				queue_redraw()
				return true
			if not event.pressed and event.index == _button_index:
				_button_index = -1
				if button_rect().grow(10).has_point(pos):
					open()
				queue_redraw()
				return true
		return event is InputEventScreenDrag and event.index == _button_index
	if event is InputEventScreenTouch:
		var b := buttons()
		if event.pressed:
			if note.visible and note.get_rect().grow(2).has_point(pos):
				note.grab_focus()
				DisplayServer.virtual_keyboard_show(note.text)
				return true
			for id in b:
				if (b[id] as Rect2).grow(3).has_point(pos):
					_pressed = id
					if id == "mic" and speech.has_key():
						_mic_index = event.index
						speech.start()
					queue_redraw()
					return true
			return true
		if event.index == _mic_index:
			_mic_index = -1
			_pressed = ""
			speech.stop()
			queue_redraw()
			return true
		var id := _pressed
		_pressed = ""
		if id != "" and b.has(id) and (b[id] as Rect2).grow(8).has_point(pos):
			match id:
				"cancel", "skip": close()
				"send", "save_name": _primary()
				"paste": use_code(DisplayServer.clipboard_get())
				"english_yes", "english_no":
					english_chosen.emit(id == "english_yes")
					close()
		queue_redraw()
	return true


## Keys: F9 opens; while open Esc cancels and F5 (hold) records. Returns true when used.
func handle_key(event: InputEventKey) -> bool:
	if not is_open:
		if event.pressed and not event.echo and event.physical_keycode == KEY_F9:
			open()
			return true
		return false
	if event.physical_keycode == KEY_ESCAPE and event.pressed:
		close()
		return true
	if event.physical_keycode == KEY_F5 and not event.echo:
		if event.pressed and step == "note":
			speech.start()
		elif not event.pressed:
			speech.stop()
		return true
	return false


func _draw() -> void:
	var r := button_rect()
	var n := flags.pending().size()
	draw_rect(r, Color(C_FILL, 0.95 if _button_index >= 0 or is_open else 0.85))
	draw_rect(r, C_INK, false, 2.0)
	# a little flag: pole and pennant
	draw_rect(Rect2(r.position.x + 7, r.position.y + 5, 2, 14), C_INK)
	draw_colored_polygon(PackedVector2Array([r.position + Vector2(9, 5), r.position + Vector2(17, 8.5),
		r.position + Vector2(9, 12)]), C_FLAG)
	draw_string(font, Vector2(r.position.x + 19, r.position.y + 16), "Flag", HORIZONTAL_ALIGNMENT_LEFT, -1, 11, C_INK)
	if n > 0:
		var c := Vector2(r.position.x + 2, r.position.y + 2)
		draw_circle(c, 7, C_FLAG)
		var t := str(n) if n < 10 else "9+"
		var tw := font.get_string_size(t, HORIZONTAL_ALIGNMENT_LEFT, -1, 11).x
		draw_string(font, c + Vector2(-tw / 2.0, 4), t, HORIZONTAL_ALIGNMENT_LEFT, -1, 11, C_FILL)
	if not is_open:
		return
	draw_rect(Rect2(Vector2.ZERO, size), Color(0, 0, 0, 0.25))
	var p := panel_rect()
	draw_rect(p, C_FILL)
	draw_rect(p, C_INK, false, 2.0)
	var title: String = {"note": "Flag this spot", "code": "Welcome to Herencia!", "name": "Who is playing?",
		"english": "Show English under the Spanish?"}[step]
	if step != "note" and message != "":
		title = message
	draw_string(font, p.position + Vector2(8, 16), title, HORIZONTAL_ALIGNMENT_LEFT, -1, 11, C_INK)
	var status := message if message != "" else flags.status_text()
	if step != "note":
		status = ""
	var sw := font.get_string_size(status, HORIZONTAL_ALIGNMENT_LEFT, -1, 11).x
	draw_string(font, Vector2(p.end.x - 8 - sw, p.position.y + 16), status, HORIZONTAL_ALIGNMENT_LEFT, -1, 11, C_DIM)
	if step == "english":
		draw_string(font, p.position + Vector2(8, 41), "You can change this any time while talking to someone.",
			HORIZONTAL_ALIGNMENT_LEFT, -1, 11, C_DIM)
	if step == "note":
		var tr := Rect2(p.position + Vector2(8, 26), THUMB)
		if _thumb != null:
			draw_texture_rect(_thumb, tr, false)
		draw_rect(tr, C_INK, false, 1.0)
	var b := buttons()
	for id in b:
		var br: Rect2 = b[id]
		var live: bool = id != "mic" or speech.has_key()
		var fill := C_MIC if id == "mic" and speech.listening else Color(C_FILL, 1.0)
		if _pressed == id and id != "mic":
			fill = Color("#e2c992")
		draw_rect(br, fill)
		draw_rect(br, Color(C_INK, 1.0 if live else 0.4), false, 2.0)
		var label := _label(id)
		var lw := font.get_string_size(label, HORIZONTAL_ALIGNMENT_LEFT, -1, 11).x
		var ink := C_FILL if id == "mic" and speech.listening else Color(C_INK, 1.0 if live else 0.5)
		draw_string(font, Vector2(br.get_center().x - lw / 2.0, br.position.y + 16), label,
			HORIZONTAL_ALIGNMENT_LEFT, -1, 11, ink)
