## Pause menu for phones and desktop: settings, save and load, reset and a device line (screen, scale, safe
## area) for test reports. Rows are 20 px tall for touch. Tap a row, or Up/Down and Enter.
## The owner fills `labels` (id -> text), routes touches and keys, and handles `activated`.
class_name PauseMenu
extends Control

signal activated(id: String)

const FONT_PATH := "res://assets/fonts/departure_mono/DepartureMono-Regular.otf"
const BOX := Rect2i(150, 14, 340, 332)
const ROW_H := 19
const ITEMS := ["menus_spanish", "hints", "large_text", "no_autocorrect", "music", "sfx", "touch_controls", "debug", "guide", "save", "load", "reset", "close"]
## Test builds add this row after "debug" (D-050, TesterLanguage.available()).
const TESTER_ITEM := "tester_english"
const C_FILL := Color("#f8ebc5")
const C_BORDER := Color("#50392c")
const C_INK := Color("#191d27")
const C_SELECT := Color("#e5c6a0")
const C_DIM := Color("#76513b")

var font: Font
## Rows shown, in order. ITEMS by default; the owner may list others (for example save slots).
var items: Array = ITEMS.duplicate()
var labels: Dictionary = {}
var info := ""
var selected := 0


func _init() -> void:
	name = "PauseMenu"
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = Vector2(640, 360)
	font = load(FONT_PATH)
	visible = false

func _enter_tree() -> void:
	ScreenMetrics.center_ui(self)


func open() -> void:
	selected = 0
	visible = true
	queue_redraw()


func close() -> void:
	visible = false


func row_rect(i: int) -> Rect2i:
	return Rect2i(BOX.position.x + 10, BOX.position.y + 30 + i * ROW_H, BOX.size.x - 20, ROW_H)


func handle_touch(event: InputEvent) -> bool:
	if not visible:
		return false
	event = ScreenMetrics.local_event(self, event)
	if event is InputEventScreenTouch and not event.pressed:
		for i in items.size():
			if row_rect(i).has_point(Vector2i(event.position)):
				selected = i
				activated.emit(items[i])
				queue_redraw()
				return true
		if not Rect2(BOX).has_point(event.position):
			activated.emit("close")
	return true


func handle_key(event: InputEventKey) -> bool:
	if not visible or not event.pressed:
		return false
	match event.physical_keycode:
		KEY_UP, KEY_W:
			selected = posmod(selected - 1, items.size())
		KEY_DOWN, KEY_S:
			selected = posmod(selected + 1, items.size())
		KEY_ENTER, KEY_KP_ENTER, KEY_SPACE, KEY_E:
			if not event.echo:
				activated.emit(items[selected])
		KEY_ESCAPE, KEY_TAB:
			activated.emit("close")
	queue_redraw()
	return true


func _draw() -> void:
	if not visible:
		return
	draw_rect(ScreenMetrics.view_rect_local(self), Color(0.1, 0.11, 0.15, 0.55))
	var b := Rect2(BOX)
	draw_rect(b, C_BORDER)
	draw_rect(b.grow(-2), C_FILL)
	draw_rect(b.grow(-4), C_DIM, false, 1.0)
	_text(BOX.position.x + 14, BOX.position.y + 10, TesterLanguage.ui("Menú"), C_BORDER)
	for i in items.size():
		var r := row_rect(i)
		if i == selected:
			draw_rect(Rect2(r), C_SELECT)
		_text(r.position.x + 6, r.position.y + 5, str(labels.get(items[i], items[i])), C_INK)
	var y := row_rect(items.size()).position.y + 4
	for line in _wrap(info, BOX.size.x - 28):
		_text(BOX.position.x + 14, y, line, C_DIM)
		y += 13


func _text(x: int, top: int, s: String, color: Color) -> void:
	draw_string(font, Vector2(x, top + int(font.get_ascent(11))), s, HORIZONTAL_ALIGNMENT_LEFT, -1, 11, color)


func _wrap(text: String, width: int) -> PackedStringArray:
	var out := PackedStringArray()
	for para in text.split("\n"):
		var line := ""
		for word in para.split(" ", false):
			var cand := word if line == "" else line + " " + word
			if font.get_string_size(cand, HORIZONTAL_ALIGNMENT_LEFT, -1, 11).x <= width or line == "":
				line = cand
			else:
				out.append(line)
				line = word
		out.append(line)
	return out
