## Full-screen readable and illustration view for dialogue `view` nodes (D-039).
## Shows an illustration (integer scaled, nearest neighbor, centered) and/or a readable text
## (a document, sign or note) with an optional title. The text is the Spanish string; the
## player can switch to the English scaffold of the same key at any time (aid parity, never
## scored). Long texts scroll.
##
## Controls: E, Enter or Space continue; T switches language; Up/Down or a drag scrolls.
## Touch: tap the language button, tap elsewhere to continue.
## The owner calls show_view(runner.view), connects `advanced`, and routes keys and touches.
class_name ReadableView
extends Control

signal advanced
signal language_toggled(english: bool)

const FONT_PATH := "res://assets/fonts/departure_mono/DepartureMono-Regular.otf"
const FONT_SIZE := 11
const LARGE_FONT_SIZE := 22
const BOX := Rect2i(48, 16, 544, 328)
const PAD := 12
const LANG_BUTTON := Rect2i(BOX.position.x + BOX.size.x - 92, BOX.position.y + BOX.size.y - 22, 84, 16)
const C_FILL := Color("#f8ebc5")
const C_BORDER := Color("#50392c")
const C_INK := Color("#191d27")
const C_DIM := Color("#76513b")
const C_SHADE := Color(0.05, 0.06, 0.09, 0.85)

var font: Font
var view: Dictionary = {}
var large_text := false
var english := false
var scroll := 0
var texture: Texture2D
var _drag_from := -1.0


func _init() -> void:
	name = "ReadableView"
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = Vector2(640, 360)
	font = load(FONT_PATH)
	visible = false

func _enter_tree() -> void:
	ScreenMetrics.center_ui(self)


func show_view(v: Dictionary) -> void:
	view = v
	english = false
	scroll = 0
	texture = null
	var path := str(v.get("image", ""))
	if path != "":
		texture = ContentRegistry._load_texture(path)
		if texture == null:
			push_warning("view image did not load")
	visible = true
	queue_redraw()


func close() -> void:
	visible = false
	view = {}
	texture = null


func has_text() -> bool:
	return str(view.get("text", "")) != ""


func font_size() -> int:
	return LARGE_FONT_SIZE if large_text else FONT_SIZE


func row() -> int:
	return int(font.get_height(font_size())) + 2


func shown_text() -> String:
	return str(view.get("text_en" if english else "text", ""))


func toggle_language() -> void:
	if not has_text():
		return
	english = not english
	scroll = 0
	language_toggled.emit(english)
	queue_redraw()


## Text area below the title and illustration.
func text_rect() -> Rect2i:
	var top := BOX.position.y + PAD
	if str(view.get("title", "")) != "":
		top += row() + 4
	if texture != null:
		top += image_rect().size.y + 6
	var bottom := LANG_BUTTON.position.y - 4
	return Rect2i(BOX.position.x + PAD, top, BOX.size.x - 2 * PAD, maxi(0, bottom - top))


## Largest integer scale of the illustration that fits (at least 1x, cropped by the box).
func image_rect() -> Rect2i:
	if texture == null:
		return Rect2i()
	var avail := Vector2i(BOX.size.x - 2 * PAD, BOX.size.y - 2 * PAD - 26)
	if has_text():
		avail.y = avail.y / 2
	if str(view.get("title", "")) != "":
		avail.y -= row() + 4
	var ts := Vector2i(texture.get_size())
	var k := maxi(1, mini(avail.x / maxi(ts.x, 1), avail.y / maxi(ts.y, 1)))
	var sz := ts * k
	var top := BOX.position.y + PAD + ((row() + 4) if str(view.get("title", "")) != "" else 0)
	return Rect2i(BOX.position.x + (BOX.size.x - sz.x) / 2, top, sz.x, sz.y)


func lines() -> PackedStringArray:
	return _wrap(shown_text(), text_rect().size.x)


func visible_rows() -> int:
	return maxi(1, text_rect().size.y / row())


func scroll_by(rows: int) -> void:
	scroll = clampi(scroll + rows, 0, maxi(0, lines().size() - visible_rows()))
	queue_redraw()


func handle_key(event: InputEventKey) -> bool:
	if not visible or not event.pressed:
		return false
	match event.physical_keycode:
		KEY_E, KEY_ENTER, KEY_KP_ENTER, KEY_SPACE:
			if not event.echo:
				advanced.emit()
		KEY_T:
			if not event.echo:
				toggle_language()
		KEY_UP, KEY_W:
			scroll_by(-1)
		KEY_DOWN, KEY_S:
			scroll_by(1)
	return true


func handle_touch(event: InputEvent) -> bool:
	if not visible:
		return false
	event = ScreenMetrics.local_event(self, event)
	if event is InputEventScreenDrag:
		if _drag_from < 0:
			_drag_from = event.position.y
		var rows := int((_drag_from - event.position.y) / row())
		if rows != 0:
			scroll_by(rows)
			_drag_from = event.position.y
		return true
	if event is InputEventScreenTouch:
		if event.pressed:
			_drag_from = event.position.y
			return true
		var dragged := _drag_from >= 0 and absf(_drag_from - event.position.y) > 4
		_drag_from = -1.0
		if dragged:
			return true
		if has_text() and Rect2(LANG_BUTTON).grow(4).has_point(event.position):
			toggle_language()
		else:
			advanced.emit()
	return true


func _wrap(text: String, width: int) -> PackedStringArray:
	var out := PackedStringArray()
	var fs := font_size()
	for para in text.split("\n"):
		var line := ""
		for word in para.split(" ", false):
			var cand := word if line == "" else line + " " + word
			if font.get_string_size(cand, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x <= width:
				line = cand
				continue
			if line != "":
				out.append(line)
			line = word
		out.append(line)
	return out


func _draw() -> void:
	if not visible:
		return
	draw_rect(ScreenMetrics.view_rect_local(self), C_SHADE)
	draw_rect(Rect2(BOX), C_FILL)
	draw_rect(Rect2(BOX), C_BORDER, false, 2.0)
	var fs := font_size()
	var asc := font.get_ascent(fs)
	var y := BOX.position.y + PAD
	var title := str(view.get("title", ""))
	if title != "":
		draw_string(font, Vector2(BOX.position.x + PAD, y + asc), title, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, C_BORDER)
	if texture != null:
		draw_texture_rect(texture, Rect2(image_rect()), false)
	if has_text():
		var tr := text_rect()
		var ls := lines()
		var n := visible_rows()
		for i in range(scroll, mini(ls.size(), scroll + n)):
			draw_string(font, Vector2(tr.position.x, tr.position.y + (i - scroll) * row() + asc), ls[i],
				HORIZONTAL_ALIGNMENT_LEFT, -1, fs, C_INK)
		if scroll + n < ls.size():
			draw_string(font, Vector2(tr.end.x - 10, tr.end.y), "v", HORIZONTAL_ALIGNMENT_LEFT, -1, FONT_SIZE, C_DIM)
		draw_rect(Rect2(LANG_BUTTON), C_DIM, false, 1.0)
		draw_string(font, Vector2(LANG_BUTTON.position.x + 4, LANG_BUTTON.position.y + font.get_ascent(FONT_SIZE) + 2),
			"Español (T)" if english else "English (T)", HORIZONTAL_ALIGNMENT_LEFT, -1, FONT_SIZE, C_INK)
	draw_string(font, Vector2(BOX.position.x + PAD, BOX.end.y - 8), TesterLanguage.ui("E / toca: continuar"),
		HORIZONTAL_ALIGNMENT_LEFT, -1, FONT_SIZE, C_DIM)
