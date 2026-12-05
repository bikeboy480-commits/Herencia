## Screen-space dialogue panel (docs/framing.md). Stand-in art and font until C-4 (ink and
## parchment panel) and C-5 (pixel font) arrive; only the style constants below change then.
##
## Layout in viewport pixels (640x360), fixed at the tallest (three-reply) size:
##   panel  x 8..632, y 196..356 (top edge exactly at the framing limit, y = 196)
##   name   one row (encounter meters right-aligned)
##   text   two rows (pages of two wrapped lines)
##   replies three rows, single column, wrapped at word boundaries, scrolled so the
##           selected reply is fully visible; or the typed-input field for `input` nodes
##   hint   one row (when hints are on)        footer  one row of controls
##
## Drive it with show_view(runner.view). It emits `advanced`, `chosen(index)` and
## `submitted(text)`; the owner calls the runner and passes the next view back.
## `page_turned`, `cursor_moved` and `typed(ch)` exist for sound and change nothing.
## Everything is drawn in _draw except the LineEdit used for typing.
class_name DialoguePanel
extends Control

signal advanced
signal chosen(index: int)
signal submitted(text: String)
signal page_turned
signal cursor_moved
## One character added to the reply field (typed or pasted: the last one only).
signal typed(ch: String)

const PANEL := Rect2i(8, 196, 624, 160)
const PAD := 10
const FONT_PATH := "res://assets/fonts/departure_mono/DepartureMono-Regular.otf"
const FONT_SIZE := 11
const ROW := 14
const TEXT_LINES := 2
const REPLY_ROWS := 3
const MARKER_W := 14
## Right-hand column kept free for the page and scroll arrows.
const ARROW_W := 12
## Row tops, in viewport pixels.
const NAME_Y := PANEL.position.y + 8
const TEXT_Y := NAME_Y + ROW + 4
const REPLY_Y := TEXT_Y + ROW * TEXT_LINES + 6
const HINT_Y := REPLY_Y + ROW * REPLY_ROWS + 6
const FOOTER_Y := PANEL.end.y - 8 - ROW

## Stand-in colors from Herencia-48 (UI is outside the palette check, but stays close to it).
const C_FILL := Color("#f8ebc5")
const C_BORDER := Color("#50392c")
const C_INNER := Color("#c69a70")
const C_INK := Color("#191d27")
const C_NAME := Color("#743b3b")
const C_DIM := Color("#76513b")
const C_SELECT := Color("#e5c6a0")
const C_HINT := Color("#235461")

var font: Font
var hints_enabled := false

var view: Dictionary = {}
## Wrapped text lines of the current view, and pages of TEXT_LINES lines.
var pages: Array = []
var page := 0
## Reply rows: [{option: int (position in view.options), text: String, first: bool}]
var reply_rows: Array = []
var selected := 0
var scroll := 0
var input: LineEdit


func _init() -> void:
	name = "DialoguePanel"
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	position = Vector2.ZERO
	size = Vector2(640, 360)
	font = load(FONT_PATH)
	input = LineEdit.new()
	input.name = "Input"
	input.position = Vector2(PANEL.position.x + PAD + MARKER_W, REPLY_Y - 1)
	input.size = Vector2(PANEL.size.x - 2 * PAD - MARKER_W - ARROW_W, ROW + 2)
	input.add_theme_font_override("font", font)
	input.add_theme_font_size_override("font_size", FONT_SIZE)
	input.add_theme_color_override("font_color", C_INK)
	input.add_theme_color_override("caret_color", C_INK)
	input.add_theme_color_override("font_placeholder_color", C_DIM)
	input.add_theme_constant_override("minimum_character_width", 0)
	var box := StyleBoxFlat.new()
	box.bg_color = C_SELECT
	box.content_margin_left = 3
	box.content_margin_right = 3
	box.content_margin_top = 0
	box.content_margin_bottom = 0
	for s in ["normal", "focus", "read_only"]:
		input.add_theme_stylebox_override(s, box)
	input.placeholder_text = "Escribe en español..."
	input.max_length = 120
	input.context_menu_enabled = false
	input.visible = false
	input.text_submitted.connect(_on_input_submitted)
	input.text_changed.connect(_on_input_changed)
	add_child(input)
	visible = false


func _ready() -> void:
	# The LineEdit sizes itself from the default theme when it enters the tree; pin it to one row.
	input.size = Vector2(PANEL.size.x - 2 * PAD - MARKER_W - ARROW_W, ROW + 2)


## Shows a runner view. Returns false (and hides) for an `end` view.
func show_view(v: Dictionary) -> bool:
	view = v
	if v.is_empty() or v.get("kind") == "end":
		close()
		return false
	var lines := wrap_text(str(v.get("text", "")), wrap_width())
	pages = []
	for i in range(0, maxi(lines.size(), 1), TEXT_LINES):
		pages.append(lines.slice(i, i + TEXT_LINES))
	page = 0
	selected = 0
	scroll = 0
	reply_rows = []
	if v.get("kind") == "choice":
		var opts: Array = v.get("options", [])
		for i in opts.size():
			var first := true
			for line in wrap_text(str(opts[i]["text"]), wrap_width() - MARKER_W):
				reply_rows.append({"option": i, "text": line, "first": first})
				first = false
	input.text = ""
	_last_input = ""
	visible = true
	_update_input()
	queue_redraw()
	return true


func close() -> void:
	visible = false
	input.visible = false
	input.release_focus()
	view = {}


func is_open() -> bool:
	return visible


func on_last_page() -> bool:
	return page >= pages.size() - 1


func text_width() -> int:
	return PANEL.size.x - 2 * PAD


## Width available to wrapped text: the row minus the arrow column.
func wrap_width() -> int:
	return text_width() - ARROW_W


## Keyboard handling while open, routed by the owner. Returns true when consumed.
func handle_key(event: InputEventKey) -> bool:
	if not visible or not event.pressed:
		return false
	var k := event.physical_keycode
	var confirm := k in [KEY_E, KEY_ENTER, KEY_KP_ENTER, KEY_SPACE]
	if not on_last_page():
		if confirm and not event.echo:
			page += 1
			page_turned.emit()
			_update_input()
			queue_redraw()
		return true
	match str(view.get("kind")):
		"line":
			if confirm and not event.echo:
				advanced.emit()
			return true
		"choice":
			if k in [KEY_UP, KEY_W]:
				select(selected - 1)
			elif k in [KEY_DOWN, KEY_S]:
				select(selected + 1)
			elif confirm and not event.echo:
				var opts: Array = view.get("options", [])
				if selected < opts.size():
					chosen.emit(int(opts[selected]["index"]))
			return true
		"input":
			if not input.has_focus():
				input.grab_focus()
			return true
	return false


## Selects a reply (clamped) and scrolls so all of its rows are visible.
func select(i: int) -> void:
	var n: int = view.get("options", []).size()
	if n == 0:
		return
	var before := selected
	selected = clampi(i, 0, n - 1)
	if selected != before:
		cursor_moved.emit()
	var first := -1
	var last := -1
	for r in reply_rows.size():
		if reply_rows[r]["option"] == selected:
			if first < 0:
				first = r
			last = r
	if first < scroll:
		scroll = first
	if last >= scroll + REPLY_ROWS:
		scroll = last - REPLY_ROWS + 1
	queue_redraw()


## Reply rows currently on screen: [{option, text, rect}], for drawing and tests.
func visible_reply_rows() -> Array:
	var out: Array = []
	for r in range(scroll, mini(scroll + REPLY_ROWS, reply_rows.size())):
		var row: Dictionary = reply_rows[r].duplicate()
		row["rect"] = Rect2i(PANEL.position.x + PAD, REPLY_Y + (r - scroll) * ROW, text_width(), ROW)
		out.append(row)
	return out


## Every rectangle drawn this frame (rows and the input field). Tests check they sit inside PANEL.
func content_rects() -> Array:
	var out: Array = [Rect2i(PANEL.position.x + PAD, NAME_Y, text_width(), ROW)]
	for i in (pages[page] as Array).size() if not pages.is_empty() else 0:
		out.append(Rect2i(PANEL.position.x + PAD, TEXT_Y + i * ROW, text_width(), ROW))
	for row in visible_reply_rows():
		out.append(row["rect"])
	if input.visible:
		out.append(Rect2i(Rect2(input.position, input.size)))
	out.append(Rect2i(PANEL.position.x + PAD, FOOTER_Y, text_width(), ROW))
	return out


## The hint to show now, or {}: the lowest tier at first, one tier more per failed attempt.
func current_hint() -> Dictionary:
	var hints: Array = view.get("hints", [])
	if not hints_enabled or hints.is_empty() or view.get("kind") != "input":
		return {}
	return hints[mini(int(view.get("attempts", 0)), hints.size() - 1)]


func _update_input() -> void:
	var show: bool = visible and view.get("kind") == "input" and on_last_page()
	input.visible = show
	if show:
		input.grab_focus.call_deferred()
	else:
		input.release_focus()


var _last_input := ""


func _on_input_changed(text: String) -> void:
	if text.length() > _last_input.length():
		var at := clampi(input.caret_column - 1, 0, text.length() - 1)
		typed.emit(text[at])
	_last_input = text


func _on_input_submitted(text: String) -> void:
	if text.strip_edges() == "":
		return
	input.text = ""
	_last_input = ""
	submitted.emit(text)


## Word-boundary wrap. A single word wider than the line is split by characters.
func wrap_text(text: String, width: int) -> PackedStringArray:
	var out := PackedStringArray()
	for para in text.split("\n"):
		var line := ""
		for word in para.split(" ", false):
			var candidate := word if line == "" else line + " " + word
			if _w(candidate) <= width:
				line = candidate
				continue
			if line != "":
				out.append(line)
				line = ""
			while _w(word) > width:
				var cut := word.length()
				while cut > 1 and _w(word.substr(0, cut)) > width:
					cut -= 1
				out.append(word.substr(0, cut))
				word = word.substr(cut)
			line = word
		if line != "" or para == "":
			out.append(line)
	return out


func _w(s: String) -> int:
	return int(ceil(font.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, FONT_SIZE).x))


func _text(x: int, top: int, s: String, color: Color) -> void:
	draw_string(font, Vector2(x, top + int(font.get_ascent(FONT_SIZE))), s, HORIZONTAL_ALIGNMENT_LEFT, -1, FONT_SIZE, color)


func _draw() -> void:
	if not visible:
		return
	var p := Rect2(PANEL)
	draw_rect(p, C_BORDER)
	draw_rect(p.grow(-2), C_FILL)
	draw_rect(p.grow(-4), C_INNER, false, 1.0)
	var x := PANEL.position.x + PAD
	if str(view.get("speaker_name", "")) != "":
		_text(x, NAME_Y, str(view["speaker_name"]), C_NAME)
	var status := str(view.get("status", ""))
	if status != "":
		_text(PANEL.end.x - PAD - _w(status), NAME_Y, status, C_DIM)
	if not pages.is_empty():
		var lines: Array = pages[page]
		for i in lines.size():
			_text(x, TEXT_Y + i * ROW, lines[i], C_INK)
	var last := on_last_page()
	if not last:
		_text(PANEL.end.x - PAD - 7, TEXT_Y + ROW, "▼", C_NAME)
	if last and view.get("kind") == "choice":
		for row in visible_reply_rows():
			var r: Rect2i = row["rect"]
			var is_sel: bool = row["option"] == selected
			if is_sel:
				draw_rect(Rect2(r.position.x - 2, r.position.y, r.size.x + 4, ROW), C_SELECT)
			if is_sel and row["first"]:
				_text(r.position.x, r.position.y, ">", C_NAME)
			_text(r.position.x + MARKER_W, r.position.y, row["text"], C_INK)
		if scroll > 0:
			_text(PANEL.end.x - PAD - 7, REPLY_Y, "▲", C_DIM)
		if scroll + REPLY_ROWS < reply_rows.size():
			_text(PANEL.end.x - PAD - 7, REPLY_Y + ROW * (REPLY_ROWS - 1), "▼", C_DIM)
	if last and view.get("kind") == "input":
		_text(x, REPLY_Y, ">", C_NAME)
	var hint := current_hint()
	if last and not hint.is_empty():
		_text(x, HINT_Y, "Pista: " + str(hint["text"]), C_HINT)
	_text(x, FOOTER_Y, _footer(last), C_DIM)


func _footer(last: bool) -> String:
	if not last:
		return "E: seguir"
	match str(view.get("kind")):
		"line":
			return "E: seguir"
		"choice":
			return "↑↓: elegir   E: aceptar"
		"input":
			var h := ""
			if not view.get("hints", []).is_empty():
				h = "   F1: ocultar pistas" if hints_enabled else "   F1: pistas"
			return "Enter: decir" + h + "   Esc: salir"
	return ""
