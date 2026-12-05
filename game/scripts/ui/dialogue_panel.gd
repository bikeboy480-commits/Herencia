## Screen-space dialogue panel (docs/framing.md). Ink and parchment frame art (C-4,
## assets/ui/dialogue_panel.png), provisional font Departure Mono (C-5 deferred).
##
## Two text sizes: normal (11 px, the layout below) and large (22 px: two text rows, two
## reply rows, hint in the second reply row; set_large_text). Departure Mono's pixel grid is
## 11 px, so only whole multiples stay crisp.
##
## Touch (handle_touch): tap to continue, tap a reply to select it and tap it again to say
## it, drag or tap the arrows to scroll, tap the field to type (the software keyboard opens),
## "Decir" says the typed reply, footer buttons toggle hints and leave. While the software
## keyboard is up the whole panel slides up so the prompt and field stay above it.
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
## The footer "Salir" button was tapped.
signal exit_requested
## Hints were toggled from the footer.
signal hints_toggled(on: bool)

const PANEL := Rect2i(8, 196, 624, 160)
const PAD := 10
const FONT_PATH := "res://assets/fonts/departure_mono/DepartureMono-Regular.otf"
const FRAME_PATH := "res://assets/ui/dialogue_panel.png"
const FONT_SIZE := 11
const LARGE_FONT_SIZE := 22
const ROW := 14
const LARGE_ROW := 24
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
var frame: Texture2D
var hints_enabled := false
var large_text := false
## Touch affordances (tap labels, footer buttons). On by default on phones and tablets.
var touch_mode := false
## Software keyboard without suggestions or autocorrect (LineEdit URL keyboard type), so
## the learner's own spelling reaches the matcher. Off uses the default text keyboard.
var no_autocorrect := true
## Pixels the panel is lifted while the software keyboard is up (viewport pixels).
var keyboard_lift := 0
## Active layout (normal or large): font_size, row, text_lines, reply_rows and row tops.
var font_size := FONT_SIZE
var row := ROW
var text_lines := TEXT_LINES
var reply_rows_shown := REPLY_ROWS
var marker_w := MARKER_W
var name_y := NAME_Y
var text_y := TEXT_Y
var reply_y := REPLY_Y
var hint_y := HINT_Y
var footer_y := FOOTER_Y
## Touch drag state for reply scrolling.
var _drag_from := Vector2.ZERO
var _drag_scrolled := false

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
	frame = load(FRAME_PATH) if ResourceLoader.exists(FRAME_PATH) else null
	touch_mode = OS.has_feature("mobile")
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
	input.virtual_keyboard_type = LineEdit.KEYBOARD_TYPE_URL
	input.visible = false
	input.text_submitted.connect(_on_input_submitted)
	input.text_changed.connect(_on_input_changed)
	add_child(input)
	visible = false


func _ready() -> void:
	# The LineEdit sizes itself from the default theme when it enters the tree; pin it to one row.
	_layout_input()


func _process(_delta: float) -> void:
	if visible and input.visible:
		fit_above_keyboard(ScreenMetrics.keyboard_top())
	elif keyboard_lift != 0:
		_set_lift(0)


## Switches between the 11 px and 22 px layouts. Keeps the current view.
func set_large_text(on: bool) -> void:
	large_text = on
	font_size = LARGE_FONT_SIZE if on else FONT_SIZE
	row = LARGE_ROW if on else ROW
	text_lines = 2
	reply_rows_shown = 2 if on else REPLY_ROWS
	marker_w = 2 * MARKER_W if on else MARKER_W
	name_y = PANEL.position.y + (5 if on else 8)
	text_y = name_y + row + (2 if on else 4)
	reply_y = text_y + row * text_lines + (2 if on else 6)
	# Large: the hint uses the second reply row (input views have a single field row).
	hint_y = reply_y + row if on else HINT_Y
	footer_y = FOOTER_Y
	input.add_theme_font_size_override("font_size", font_size)
	_layout_input()
	if not view.is_empty():
		var v := view
		var keep_sel := selected
		show_view(v)
		select(keep_sel)


func set_no_autocorrect(on: bool) -> void:
	no_autocorrect = on
	input.virtual_keyboard_type = LineEdit.KEYBOARD_TYPE_URL if on else LineEdit.KEYBOARD_TYPE_DEFAULT


## Room left of the field for the "Decir" button in touch mode.
func say_button_rect() -> Rect2i:
	var w := _w_at("Decir", font_size) + 12
	return Rect2i(PANEL.end.x - PAD - ARROW_W - w, reply_y - 1, w, row + 2)


func _layout_input() -> void:
	var w := PANEL.size.x - 2 * PAD - marker_w - ARROW_W
	if touch_mode:
		w -= say_button_rect().size.x + 6
	input.position = Vector2(PANEL.position.x + PAD + marker_w, reply_y - 1)
	input.size = Vector2(w, row + 2)


## Shows a runner view. Returns false (and hides) for an `end` view.
func show_view(v: Dictionary) -> bool:
	view = v
	if v.is_empty() or v.get("kind") == "end":
		close()
		return false
	var lines := wrap_text(str(v.get("text", "")), wrap_width())
	pages = []
	for i in range(0, maxi(lines.size(), 1), text_lines):
		pages.append(lines.slice(i, i + text_lines))
	page = 0
	selected = 0
	scroll = 0
	reply_rows = []
	if v.get("kind") == "choice":
		var opts: Array = v.get("options", [])
		for i in opts.size():
			var first := true
			for line in wrap_text(str(opts[i]["text"]), wrap_width() - marker_w):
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
	_set_lift(0)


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
	if last >= scroll + reply_rows_shown:
		scroll = last - reply_rows_shown + 1
	queue_redraw()


## Scrolls the reply list by `rows` without changing the selection.
func scroll_by(rows: int) -> void:
	var before := scroll
	scroll = clampi(scroll + rows, 0, maxi(reply_rows.size() - reply_rows_shown, 0))
	if scroll != before:
		cursor_moved.emit()
		queue_redraw()


## Footer buttons in touch mode: {id: rect}. "hints" only when the view has hints.
func footer_buttons() -> Dictionary:
	var out := {}
	var x := PANEL.end.x - PAD
	for id in ["exit", "hints"]:
		if id == "hints" and (view.get("kind") != "input" or view.get("hints", []).is_empty()):
			continue
		var label := _button_label(id)
		var w := _w(label) + 10
		x -= w
		out[id] = Rect2i(x, footer_y - 2, w, ROW + 2)
		x -= 6
	return out


func _button_label(id: String) -> String:
	match id:
		"exit": return "Salir"
		"hints": return "Pistas: sí" if hints_enabled else "Pistas: no"
	return id


## Touch and mouse taps while open, in viewport pixels (before the keyboard lift). Routed by
## the owner from InputEventScreenTouch / InputEventScreenDrag. Returns true when consumed.
func handle_touch(event: InputEvent) -> bool:
	if not visible:
		return false
	var pos: Vector2 = event.position - Vector2(0, -keyboard_lift)
	if event is InputEventScreenDrag:
		if view.get("kind") == "choice" and on_last_page() and _reply_area().has_point(Vector2i(_drag_from)):
			var rows := int((_drag_from.y - pos.y) / row)
			if rows != 0:
				scroll_by(rows)
				_drag_from.y -= rows * row
				_drag_scrolled = true
		return true
	if not event is InputEventScreenTouch:
		return false
	if event.pressed:
		_drag_from = pos
		_drag_scrolled = false
		return true
	if _drag_scrolled:
		return true
	if not Rect2(PANEL).has_point(pos):
		return false
	return tap(pos)


## One tap at a viewport position inside the panel (keyboard lift already removed).
func tap(pos: Vector2) -> bool:
	var p := Vector2i(pos)
	var fb := footer_buttons() if touch_mode else {}
	for id in fb:
		if fb[id].grow(3).has_point(p):
			if id == "exit":
				exit_requested.emit()
			else:
				hints_enabled = not hints_enabled
				hints_toggled.emit(hints_enabled)
				queue_redraw()
			return true
	if not on_last_page():
		page += 1
		page_turned.emit()
		_update_input()
		queue_redraw()
		return true
	match str(view.get("kind")):
		"line":
			advanced.emit()
		"choice":
			var area := _reply_area()
			var arrow_x := PANEL.end.x - PAD - ARROW_W
			if area.has_point(p) and p.x >= arrow_x:
				scroll_by(-1 if p.y < area.get_center().y else 1)
				return true
			for r in visible_reply_rows():
				if (r["rect"] as Rect2i).has_point(p):
					var opts: Array = view.get("options", [])
					if r["option"] == selected and selected < opts.size():
						chosen.emit(int(opts[selected]["index"]))
					else:
						select(int(r["option"]))
					return true
		"input":
			if say_button_rect().grow(3).has_point(p) and touch_mode:
				_on_input_submitted(input.text)
			elif not input.has_focus():
				input.grab_focus()
	return true


func _reply_area() -> Rect2i:
	return Rect2i(PANEL.position.x + PAD, reply_y, text_width(), row * reply_rows_shown)


## Lifts the panel above the software keyboard. `keyboard_top` is the keyboard's top edge in
## viewport pixels (360 or more when hidden). The lift never moves the panel top above y = 2.
func fit_above_keyboard(keyboard_top: float) -> void:
	var need := 0
	if input.visible and keyboard_top < 360.0:
		need = clampi(int(ceil(PANEL.end.y + 2 - keyboard_top)), 0, PANEL.position.y - 2)
	_set_lift(need)


func _set_lift(px: int) -> void:
	if px == keyboard_lift:
		return
	keyboard_lift = px
	position.y = -px


## Reply rows currently on screen: [{option, text, rect}], for drawing and tests.
func visible_reply_rows() -> Array:
	var out: Array = []
	for r in range(scroll, mini(scroll + reply_rows_shown, reply_rows.size())):
		var rr: Dictionary = reply_rows[r].duplicate()
		rr["rect"] = Rect2i(PANEL.position.x + PAD, reply_y + (r - scroll) * row, text_width(), row)
		out.append(rr)
	return out


## Every rectangle drawn this frame (rows and the input field). Tests check they sit inside PANEL.
func content_rects() -> Array:
	var out: Array = [Rect2i(PANEL.position.x + PAD, name_y, text_width(), row)]
	for i in (pages[page] as Array).size() if not pages.is_empty() else 0:
		out.append(Rect2i(PANEL.position.x + PAD, text_y + i * row, text_width(), row))
	for rr in visible_reply_rows():
		out.append(rr["rect"])
	if input.visible:
		out.append(Rect2i(Rect2(input.position, input.size)))
	if not current_hint().is_empty():
		out.append(Rect2i(PANEL.position.x + PAD, hint_y, text_width(), row))
	out.append(Rect2i(PANEL.position.x + PAD, footer_y, text_width(), ROW))
	for b in footer_buttons().values():
		if touch_mode:
			out.append(b)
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
			if _wb(candidate) <= width:
				line = candidate
				continue
			if line != "":
				out.append(line)
				line = ""
			while _wb(word) > width:
				var cut := word.length()
				while cut > 1 and _wb(word.substr(0, cut)) > width:
					cut -= 1
				out.append(word.substr(0, cut))
				word = word.substr(cut)
			line = word
		if line != "" or para == "":
			out.append(line)
	return out


func _w(s: String) -> int:
	return _w_at(s, FONT_SIZE)


## Width at the active text size (wrapping and body text).
func _wb(s: String) -> int:
	return _w_at(s, font_size)


func _w_at(s: String, size: int) -> int:
	return int(ceil(font.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x))


## Small (11 px) text: footer, status, arrows.
func _text(x: int, top: int, s: String, color: Color) -> void:
	draw_string(font, Vector2(x, top + int(font.get_ascent(FONT_SIZE))), s, HORIZONTAL_ALIGNMENT_LEFT, -1, FONT_SIZE, color)


## Body text at the active size, centered in a row.
func _body(x: int, top: int, s: String, color: Color) -> void:
	var asc := int(font.get_ascent(font_size))
	var pad := maxi(0, (row - int(font.get_height(font_size))) / 2)
	draw_string(font, Vector2(x, top + pad + asc), s, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, color)


func _draw() -> void:
	if not visible:
		return
	var p := Rect2(PANEL)
	if frame != null:
		draw_texture_rect(frame, p, false)
	else:
		draw_rect(p, C_BORDER)
		draw_rect(p.grow(-2), C_FILL)
		draw_rect(p.grow(-4), C_INNER, false, 1.0)
	var x := PANEL.position.x + PAD
	if str(view.get("speaker_name", "")) != "":
		_body(x, name_y, str(view["speaker_name"]), C_NAME)
	var status := str(view.get("status", ""))
	if status != "":
		_text(PANEL.end.x - PAD - _w(status), name_y, status, C_DIM)
	if not pages.is_empty():
		var lines: Array = pages[page]
		for i in lines.size():
			_body(x, text_y + i * row, lines[i], C_INK)
	var last := on_last_page()
	if not last:
		_text(PANEL.end.x - PAD - 7, text_y + row * (text_lines - 1), "▼", C_NAME)
	if last and view.get("kind") == "choice":
		for rr in visible_reply_rows():
			var r: Rect2i = rr["rect"]
			var is_sel: bool = rr["option"] == selected
			if is_sel:
				draw_rect(Rect2(r.position.x - 2, r.position.y, r.size.x + 4 - ARROW_W, row), C_SELECT)
			if is_sel and rr["first"]:
				_body(r.position.x, r.position.y, ">", C_NAME)
			_body(r.position.x + marker_w, r.position.y, rr["text"], C_INK)
		if scroll > 0:
			_text(PANEL.end.x - PAD - 7, reply_y, "▲", C_DIM)
		if scroll + reply_rows_shown < reply_rows.size():
			_text(PANEL.end.x - PAD - 7, reply_y + row * (reply_rows_shown - 1), "▼", C_DIM)
	if last and view.get("kind") == "input":
		_body(x, reply_y, ">", C_NAME)
		if touch_mode:
			var b := say_button_rect()
			draw_rect(Rect2(b), C_INNER)
			draw_rect(Rect2(b), C_BORDER, false, 1.0)
			_body(b.position.x + 6, b.position.y + 1, "Decir", C_INK)
	var hint := current_hint()
	if last and not hint.is_empty():
		_body(x, hint_y, "Pista: " + str(hint["text"]), C_HINT)
	_text(x, footer_y, _footer(last), C_DIM)
	if touch_mode:
		var fb := footer_buttons()
		for id in fb:
			var b: Rect2i = fb[id]
			draw_rect(Rect2(b), C_SELECT)
			draw_rect(Rect2(b), C_BORDER, false, 1.0)
			_text(b.position.x + 5, b.position.y + 1, _button_label(id), C_INK)


func _footer(last: bool) -> String:
	if touch_mode:
		return _touch_footer(last)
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


func _touch_footer(last: bool) -> String:
	if not last:
		return "Toca para seguir"
	match str(view.get("kind")):
		"line":
			return "Toca para seguir"
		"choice":
			return "Toca una respuesta y tócala otra vez para decirla"
		"input":
			return "Toca el campo para escribir"
	return ""
