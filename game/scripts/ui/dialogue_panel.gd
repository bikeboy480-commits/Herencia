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
## keyboard is up and leaves room (keyboard top at or below y = COMPACT_BELOW), the whole panel
## slides up so the prompt and field stay above it. On phones the landscape keyboard covers
## most of the screen, so the panel switches to the compact typing view instead (T-13):
##   a short panel anchored just above the keyboard, the world stays visible above it
##   header  name, encounter meters and the Salir / Pistas buttons (no footer row)
##   text    the end of the prompt, as many lines as fit; tap or drag to scroll back
##   field   the reply field and "Decir"          hint  one row (when hints are on and it fits)
## Rows are dropped in this order when space is short: extra prompt lines, hint, header.
## Without the header, Salir and Elegir sit in the field row beside Decir (D-048).
## The field always stays; one prompt line stays unless the keyboard leaves under about
## 70 px (normal) or 90 px (large) of screen.
##
## Layout in viewport pixels (640x360), fixed at the tallest (three-reply) size:
##   panel  x 8..632, y 196..356 (top edge exactly at the framing limit, y = 196)
##   name   one row (encounter meters right-aligned)
##   text   two rows (pages of two wrapped lines; a line view showing English also uses the
##           reply rows, D-052)
##   replies three rows, single column, wrapped at word boundaries, scrolled so the
##           selected reply is fully visible; or the typed-input field for `input` nodes
##   hint   one row (when hints are on)        footer  one row of controls
##
## English meaning (D-052): when the view carries `text_en` (Spanish lines, prompts and
## options), an "English" button (touch, and the compact header or field row) and F2 (owner)
## toggle english_help. On, the English follows the Spanish it explains, in C_GLOSS: prompt
## lines after the Spanish lines (paged like them), each option's English rows under its
## Spanish rows (same option, same index). The Spanish always stays. The setting sticks across
## views; toggling keeps the typed reply and the selection, and records nothing.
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
## The player left typing for the input's choice menu (D-045, "Elegir").
signal menu_requested
## Hints were toggled from the footer.
signal hints_toggled(on: bool)
## English meaning was toggled (D-052).
signal english_toggled(on: bool)
## The "Oír" / "Lento" button (F3 / F4): play the line's voice again, `slow` at reduced speed.
signal replay_requested(slow: bool)
## The "Hablar" / "Listo" button (F5): start or stop a spoken reply.
signal talk_toggled
## The hold-to-talk mic pressed / let go (touch). Keyboard players hold F5 (the owner routes it).
signal talk_pressed
signal talk_released
## A Deepgram key typed or pasted while the field asked for one (key_entry).
signal key_submitted(text: String)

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
## Keyboard top (viewport y) below which the compact typing view replaces the lifted panel.
const COMPACT_BELOW := 240.0
## Most prompt lines the compact view shows at once.
const COMPACT_MAX_LINES := 6
## Frame art rows kept unscaled at the top and bottom when the frame is drawn shorter, and a
## plain band of the paper (no ruled lines) stretched between them.
const FRAME_MARGIN := 16
const FRAME_BAND := Rect2(0, 60, 624, 70)
## Row tops, in viewport pixels.
const NAME_Y := PANEL.position.y + 8
const TEXT_Y := NAME_Y + ROW + 4
const REPLY_Y := TEXT_Y + ROW * TEXT_LINES + 6
const HINT_Y := REPLY_Y + ROW * REPLY_ROWS + 6
const FOOTER_Y := PANEL.end.y - 8 - ROW

## Frame-matched colors from the village palette (UI is outside the palette check). Text colors unchanged.
const C_FILL := Color("#f1e6d2")
const C_BORDER := Color("#5f3f2d")
const C_INNER := Color("#b38a5e")
const C_INK := Color("#191d27")
const C_NAME := Color("#743b3b")
const C_DIM := Color("#76513b")
const C_SELECT := Color("#d4ae80")
const C_HINT := Color("#235461")
const C_GLOSS := Color("#2f5d8a")
const C_MIC := Color("#a8483a")
## Hold-to-talk mic: radius and gap from the panel's right edge and top (viewport px).
const MIC_R := 26
const MIC_INSET := Vector2(36, 12)

var font: Font
var frame: Texture2D
var hints_enabled := false
## The shown line or prompt has a recorded voice: "Oír" and "Lento" buttons (owner sets).
var voice_available := false
## Spoken replies offered at input prompts: "Hablar" button (owner sets).
var talk_enabled := false
## Recording a spoken reply now: the button reads "Listo" (owner sets).
var listening := false
## The field asks for the Deepgram key instead of a reply (owner sets via ask_key()).
var key_entry := false
## Touch: this conversation's replies are typed (the "Escribir" button) rather than spoken.
## While false an input view shows the big hold-to-talk mic and the keyboard stays closed.
var typing := false
var _mic_index := -1
## A short note shown in place of the footer hint (e.g. "Escuchando..."), "" for none.
var note := ""
## Show the English meaning under Spanish text (D-052). Player choice, kept by the owner.
var english_help := false
## Index in prompt_lines (all pages) of the first English line, or -1 when none is shown.
var gloss_from := -1
## Text rows per page for the current view: text_lines, or a line view showing English also
## uses the empty reply rows, so a sentence and its English usually share one page.
var page_lines := TEXT_LINES
var large_text := false
## Touch affordances (tap labels, footer buttons). On by default on phones and tablets.
var touch_mode := false
## Software keyboard without suggestions or autocorrect (LineEdit URL keyboard type), so
## the learner's own spelling reaches the matcher. Off uses the default text keyboard.
var no_autocorrect := true
## Pixels the panel is lifted while the software keyboard is up (viewport pixels).
var keyboard_lift := 0
## Compact typing view (see the header). panel_rect is the panel's current rectangle.
var compact := false
var panel_rect := PANEL
## Prompt lines shown in the compact view, first shown line, and whether the header and the
## hint row are shown (hint_y < 0 when not).
var compact_rows := 0
var compact_scroll := 0
var compact_header := true
## Every wrapped line of the current prompt (all pages), for the compact view.
var prompt_lines := PackedStringArray()
var _compact_pinned := true
var _keyboard_top := 360.0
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
	input.placeholder_text = TesterLanguage.ui("Escribe en español...")
	input.max_length = 120
	input.context_menu_enabled = false
	input.virtual_keyboard_type = LineEdit.KEYBOARD_TYPE_URL
	input.visible = false
	input.text_submitted.connect(_on_input_submitted)
	input.text_changed.connect(_on_input_changed)
	add_child(input)
	visible = false

func _enter_tree() -> void:
	ScreenMetrics.center_ui(self)


func _ready() -> void:
	# The LineEdit sizes itself from the default theme when it enters the tree; pin it to one row.
	_layout_input()


func _process(_delta: float) -> void:
	if listening and visible:
		queue_redraw()
	if visible and input.visible:
		fit_above_keyboard(ScreenMetrics.keyboard_top())
	elif keyboard_lift != 0:
		_set_lift(0)


## Switches between the 11 px and 22 px layouts. Keeps the current view.
func set_large_text(on: bool) -> void:
	large_text = on
	_apply_layout()
	if not view.is_empty():
		var v := view
		var keep_sel := selected
		show_view(v)
		select(keep_sel)


## Normal (or large) layout, then the compact one on top of it when the compact view is on.
func _apply_layout() -> void:
	var on := large_text
	panel_rect = PANEL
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
	if compact:
		_layout_compact()
	input.add_theme_font_size_override("font_size", font_size)
	_layout_input()
	queue_redraw()


## Compact typing view above a keyboard whose top edge is _keyboard_top (viewport pixels).
func _layout_compact() -> void:
	var pad := 5 if large_text else 6
	var bottom := floori(_keyboard_top) - 2
	var avail := bottom - 2
	var h := 2 * pad + row + 2
	var total := prompt_lines.size()
	var n := 0
	if total > 0 and h + row + 4 <= avail:
		n = 1
		h += row + 4
	compact_header = h + row + 2 <= avail
	if compact_header:
		h += row + 2
	var show_hint := h + row + 2 <= avail and not _hint_for_view().is_empty()
	if show_hint:
		h += row + 2
	while n < mini(total, COMPACT_MAX_LINES) and h + row <= avail:
		n += 1
		h += row
	compact_rows = n
	h = maxi(h, 2 * FRAME_MARGIN)
	if _compact_pinned:
		compact_scroll = maxi(total - n, 0)
	compact_scroll = clampi(compact_scroll, 0, maxi(total - n, 0))
	panel_rect = Rect2i(PANEL.position.x, bottom - h, PANEL.size.x, h)
	var y := panel_rect.position.y + pad
	name_y = y
	footer_y = y + (row - ROW) / 2
	if compact_header:
		y += row + 2
	text_y = y
	if n > 0:
		y += n * row + 4
	reply_y = y + 1
	y += row + 2
	hint_y = y + 2 if show_hint else -1


func set_no_autocorrect(on: bool) -> void:
	no_autocorrect = on
	input.virtual_keyboard_type = LineEdit.KEYBOARD_TYPE_URL if on else LineEdit.KEYBOARD_TYPE_DEFAULT


## The "Decir" button left of the field (touch mode and the compact view).
func say_button_rect() -> Rect2i:
	var w := _w_at(TesterLanguage.ui("Decir"), font_size) + 12
	return Rect2i(panel_rect.end.x - PAD - ARROW_W - w, reply_y - 1, w, row + 2)


func _layout_input() -> void:
	var w := panel_rect.size.x - 2 * PAD - marker_w - ARROW_W
	if touch_mode or compact:
		w -= say_button_rect().size.x + 6
	if compact and not compact_header:
		for b in footer_buttons().values():
			w -= b.size.x + 4
	input.position = Vector2(panel_rect.position.x + PAD + marker_w, reply_y - 1)
	input.size = Vector2(w, row + 2)


## Shows a runner view. Returns false (and hides) for an `end` view.
func show_view(v: Dictionary) -> bool:
	view = v
	note = ""
	if v.is_empty() or v.get("kind") == "end":
		close()
		return false
	var lines := wrap_text(str(v.get("text", "")), wrap_width())
	gloss_from = -1
	if english_help and str(v.get("text_en", "")) != "":
		gloss_from = lines.size()
		lines.append_array(wrap_text(str(v["text_en"]), wrap_width()))
	prompt_lines = lines
	_compact_pinned = true
	page_lines = text_lines
	if gloss_from >= 0 and v.get("kind") == "line":
		page_lines += reply_rows_shown
	pages = []
	for i in range(0, maxi(lines.size(), 1), page_lines):
		pages.append(lines.slice(i, i + page_lines))
	page = 0
	selected = 0
	scroll = 0
	reply_rows = []
	if v.get("kind") == "choice":
		var opts: Array = v.get("options", [])
		for i in opts.size():
			var first := true
			for line in wrap_text(str(opts[i]["text"]), wrap_width() - marker_w):
				reply_rows.append({"option": i, "text": line, "first": first, "gloss": false})
				first = false
			if english_help and str(opts[i].get("text_en", "")) != "":
				for line in wrap_text(str(opts[i]["text_en"]), wrap_width() - marker_w):
					reply_rows.append({"option": i, "text": line, "first": false, "gloss": true})
	input.text = ""
	_last_input = ""
	visible = true
	_update_input()
	if compact and input.visible:
		_apply_layout()
	elif compact:
		_set_compact(false)
	queue_redraw()
	return true


## True when the view has English meaning to offer (the button and F2 are shown).
func has_gloss() -> bool:
	if view.is_empty() or not view.get("kind") in ["line", "choice", "input"]:
		return false
	if str(view.get("text_en", "")) != "":
		return true
	for o in view.get("options", []):
		if str(o.get("text_en", "")) != "":
			return true
	return false


## English meaning is on screen for this view (typed answers then count as supported).
func english_shown() -> bool:
	return english_help and has_gloss()


## Turns the English meaning on or off and redraws the current view in place: the typed reply,
## the selection and the reply scroll are kept. Turning it on shows the page where the English
## starts (the Spanish is on that page or the one before). Records nothing.
func set_english_help(on: bool) -> void:
	if on == english_help:
		return
	english_help = on
	english_toggled.emit(on)
	if view.is_empty():
		return
	var typed_text := input.text
	var keep_sel := selected
	var was_last := on_last_page()
	var keep_page := page
	show_view(view)
	if gloss_from >= 0:
		page = mini(gloss_from / page_lines, pages.size() - 1)
	else:
		page = pages.size() - 1 if was_last else mini(keep_page, pages.size() - 1)
	select(keep_sel)
	input.text = typed_text
	_last_input = typed_text
	input.caret_column = typed_text.length()
	_update_input()
	if compact and input.visible:
		_apply_layout()
	queue_redraw()


func toggle_english() -> void:
	set_english_help(not english_help)


func close() -> void:
	visible = false
	input.visible = false
	input.release_focus()
	view = {}
	_set_lift(0)
	_set_compact(false)


func is_open() -> bool:
	return visible


func on_last_page() -> bool:
	return page >= pages.size() - 1


func text_width() -> int:
	return panel_rect.size.x - 2 * PAD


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


## Footer buttons in touch mode (header row in the compact view): {id: rect}. "hints" only
## when the view has hints. When the compact header is dropped, "Salir" and "Elegir" move
## into the field row left of "Decir" (hints wait for the header), so leaving and choosing
## instead stay reachable on any keyboard height.
func footer_buttons() -> Dictionary:
	var out := {}
	if compact and not compact_header:
		var bx := say_button_rect().position.x - 4
		for id in ["exit", "menu", "english", "talk"]:
			if id == "menu" and (view.get("kind") != "input" or not view.get("menu", false)):
				continue
			if id == "talk" and not _offers_switch():
				continue
			if id == "english" and not has_gloss():
				continue
			var bw := _w(_button_label(id)) + 10
			bx -= bw
			out[id] = Rect2i(bx, reply_y - 1, bw, row + 2)
			bx -= 4
		return out
	var x := panel_rect.end.x - PAD
	for id in ["exit", "hints", "menu", "english", "voice", "slow", "talk"]:
		if id in ["voice", "slow"] and not voice_available:
			continue
		if id == "talk" and not _offers_switch():
			continue
		if id == "hints" and (view.get("kind") != "input" or view.get("hints", []).is_empty()):
			continue
		if id == "english" and not has_gloss():
			continue
		if id == "menu" and (view.get("kind") != "input" or not view.get("menu", false)):
			continue
		var label := _button_label(id)
		var w := _w(label) + 10
		x -= w
		out[id] = Rect2i(x, footer_y - 2, w, ROW + 2)
		x -= 6
	return out


func _button_label(id: String) -> String:
	match id:
		"exit": return TesterLanguage.ui("Salir")
		"hints": return TesterLanguage.ui("Pistas: sí") if hints_enabled else TesterLanguage.ui("Pistas: no")
		"menu": return TesterLanguage.ui("Elegir")
		"english": return TesterLanguage.ui("Inglés: sí") if english_help else TesterLanguage.ui("Inglés: no")
		"voice": return TesterLanguage.ui("Oír")
		"slow": return TesterLanguage.ui("Lento")
		"talk": return TesterLanguage.ui("Hablar") if _keyboard_wanted() else TesterLanguage.ui("Escribir")
	return id


## Touch input views offer a switch between speaking and typing ("talk" button): "Escribir"
## while the mic shows, "Hablar" while the keyboard is open.
func _offers_switch() -> bool:
	return touch_mode and talk_enabled and not key_entry and view.get("kind") == "input"


## True when the reply field (and on touch the keyboard) should be up: always on desktop,
## on touch only when typing was chosen or a key is being entered.
func _keyboard_wanted() -> bool:
	return not touch_mode or not talk_enabled or typing or key_entry


## Switches this conversation between typed and spoken replies (touch).
func set_typing(on: bool) -> void:
	typing = on
	_update_input()
	if not _keyboard_wanted():
		input.release_focus()
		DisplayServer.virtual_keyboard_hide()
		if compact:
			_set_compact(false)
	queue_redraw()


## The big hold-to-talk mic is shown: touch, an input view's last page, keyboard closed.
func mic_visible() -> bool:
	return visible and touch_mode and talk_enabled and not compact and not key_entry \
		and view.get("kind") in ["input", "choice"] and on_last_page() and not _keyboard_wanted()


func mic_center() -> Vector2:
	return Vector2(panel_rect.end.x - MIC_INSET.x - MIC_R, panel_rect.position.y - MIC_INSET.y - MIC_R)


## Touch and mouse taps while open, in viewport pixels (before the keyboard lift). Routed by
## the owner from InputEventScreenTouch / InputEventScreenDrag. Returns true when consumed.
func handle_touch(event: InputEvent) -> bool:
	if not visible:
		return false
	var pos: Vector2 = event.position - Vector2(position.x, -keyboard_lift)
	if event is InputEventScreenDrag:
		if event.index == _mic_index:
			return true
		if compact and _compact_text_area().has_point(Vector2i(_drag_from)):
			var lines := int((pos.y - _drag_from.y) / row)
			if lines != 0:
				scroll_prompt(-lines)
				_drag_from.y += lines * row
				_drag_scrolled = true
		elif view.get("kind") == "choice" and on_last_page() and _reply_area().has_point(Vector2i(_drag_from)):
			var rows := int((_drag_from.y - pos.y) / row)
			if rows != 0:
				scroll_by(rows)
				_drag_from.y -= rows * row
				_drag_scrolled = true
		return true
	if not event is InputEventScreenTouch:
		return false
	if event.pressed and mic_visible() and pos.distance_to(mic_center()) <= MIC_R + 6:
		_mic_index = event.index
		talk_pressed.emit()
		queue_redraw()
		return true
	if not event.pressed and event.index == _mic_index:
		_mic_index = -1
		talk_released.emit()
		queue_redraw()
		return true
	if event.pressed:
		_drag_from = pos
		_drag_scrolled = false
		return true
	if _drag_scrolled:
		return true
	if not Rect2(panel_rect).has_point(pos):
		return false
	return tap(pos)


## One tap at a viewport position inside the panel (keyboard lift already removed).
func tap(pos: Vector2) -> bool:
	var p := Vector2i(pos)
	var fb := footer_buttons() if touch_mode or compact else {}
	for id in fb:
		if fb[id].grow(3).has_point(p):
			if id == "exit":
				exit_requested.emit()
			elif id == "menu":
				menu_requested.emit()
			elif id == "english":
				toggle_english()
			elif id == "voice" or id == "slow":
				replay_requested.emit(id == "slow")
			elif id == "talk":
				set_typing(not _keyboard_wanted())
			else:
				hints_enabled = not hints_enabled
				hints_toggled.emit(hints_enabled)
				if compact:
					_apply_layout()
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
			var arrow_x := panel_rect.end.x - PAD - ARROW_W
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
			var area := _compact_text_area()
			if not _keyboard_wanted():
				return true
			if say_button_rect().grow(3).has_point(p) and (touch_mode or compact):
				_on_input_submitted(input.text)
			elif compact and area.has_point(p) and compact_rows < prompt_lines.size():
				scroll_prompt(-1 if p.y < area.get_center().y else 1)
			elif not input.has_focus():
				input.grab_focus()
	return true


func _reply_area() -> Rect2i:
	return Rect2i(panel_rect.position.x + PAD, reply_y, text_width(), row * reply_rows_shown)


## Prompt rows of the compact view (empty when not compact or no lines are shown).
func _compact_text_area() -> Rect2i:
	if not compact or compact_rows == 0:
		return Rect2i()
	return Rect2i(panel_rect.position.x + PAD, text_y, text_width(), row * compact_rows)


## Scrolls the compact view's prompt lines. Scrolling back to the end pins it there again.
func scroll_prompt(lines: int) -> void:
	var last := maxi(prompt_lines.size() - compact_rows, 0)
	var before := compact_scroll
	compact_scroll = clampi(compact_scroll + lines, 0, last)
	_compact_pinned = compact_scroll == last
	if compact_scroll != before:
		cursor_moved.emit()
		queue_redraw()


## Fits the panel to the software keyboard. `keyboard_top` is the keyboard's top edge in
## viewport pixels (360 or more when hidden). A short keyboard lifts the whole panel (never
## above y = 2); a keyboard reaching above COMPACT_BELOW switches to the compact typing view.
func fit_above_keyboard(keyboard_top: float) -> void:
	if not input.visible or keyboard_top >= 360.0:
		_set_lift(0)
		_set_compact(false)
		return
	if keyboard_top >= COMPACT_BELOW:
		_set_compact(false)
		_set_lift(clampi(int(ceil(PANEL.end.y + 2 - keyboard_top)), 0, PANEL.position.y - 2))
		return
	_set_lift(0)
	_set_compact(true, keyboard_top)


func _set_compact(on: bool, keyboard_top := 360.0) -> void:
	var top := floorf(keyboard_top) if on else 360.0
	if on:
		# The field row (with Decir, Salir and Elegir) always fits, even over a keyboard
		# that leaves almost nothing: the panel then overlaps the keyboard's top edge.
		var min_h := maxi((10 if large_text else 12) + (LARGE_ROW if large_text else ROW) + 2, 2 * FRAME_MARGIN)
		top = maxf(top, float(min_h + 4))
	if on == compact and top == _keyboard_top:
		return
	compact = on
	_keyboard_top = top
	_apply_layout()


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
		rr["rect"] = Rect2i(panel_rect.position.x + PAD, reply_y + (r - scroll) * row, text_width(), row)
		out.append(rr)
	return out


## Every rectangle drawn this frame (rows and the input field). Tests check they sit inside panel_rect.
func content_rects() -> Array:
	if compact:
		return _compact_rects()
	var out: Array = [Rect2i(panel_rect.position.x + PAD, name_y, text_width(), row)]
	for i in (pages[page] as Array).size() if not pages.is_empty() else 0:
		out.append(Rect2i(panel_rect.position.x + PAD, text_y + i * row, text_width(), row))
	for rr in visible_reply_rows():
		out.append(rr["rect"])
	if input.visible:
		out.append(Rect2i(Rect2(input.position, input.size)))
	if not current_hint().is_empty():
		out.append(Rect2i(panel_rect.position.x + PAD, hint_y, text_width(), row))
	out.append(Rect2i(panel_rect.position.x + PAD, footer_y, text_width(), ROW))
	for b in footer_buttons().values():
		if touch_mode:
			out.append(b)
	return out


func _compact_rects() -> Array:
	var x := panel_rect.position.x + PAD
	var out: Array = []
	if compact_header:
		out.append(Rect2i(x, name_y, text_width(), row))
	out.append_array(footer_buttons().values())
	for i in compact_rows:
		out.append(Rect2i(x, text_y + i * row, text_width(), row))
	out.append(Rect2i(Rect2(input.position, input.size)))
	out.append(say_button_rect())
	if not current_hint().is_empty():
		out.append(Rect2i(x, hint_y, text_width(), row))
	return out


## The hint to show now, or {}: the lowest tier at first, one tier more per failed attempt.
## In the compact view, {} when the hint row did not fit.
func current_hint() -> Dictionary:
	if compact and hint_y < 0:
		return {}
	return _hint_for_view()


func _hint_for_view() -> Dictionary:
	var hints: Array = view.get("hints", [])
	if not hints_enabled or hints.is_empty() or view.get("kind") != "input":
		return {}
	return hints[mini(int(view.get("attempts", 0)), hints.size() - 1)]


func _update_input() -> void:
	var show: bool = visible and view.get("kind") == "input" and on_last_page() and _keyboard_wanted()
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
	if key_entry:
		set_key_entry(false)
		key_submitted.emit(text)
		return
	submitted.emit(text)


## Turns the field into a Deepgram key prompt (paste, then Decir / Enter) or back.
func set_key_entry(on: bool) -> void:
	key_entry = on
	input.placeholder_text = TesterLanguage.ui("Pega tu clave de Deepgram y pulsa Decir") if on else TesterLanguage.ui("Escribe en español...")
	input.secret = on
	_update_input()
	queue_redraw()


## Shows `text` in the footer until the next view (or "" to clear).
func set_note(text: String) -> void:
	note = text
	queue_redraw()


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
	var p := Rect2(panel_rect)
	if frame != null and not compact:
		draw_texture_rect(frame, p, false)
	elif frame != null:
		var m := FRAME_MARGIN
		draw_texture_rect_region(frame, Rect2(p.position, Vector2(p.size.x, m)), Rect2(0, 0, PANEL.size.x, m))
		draw_texture_rect_region(frame, Rect2(p.position.x, p.position.y + m, p.size.x, p.size.y - 2 * m), FRAME_BAND)
		draw_texture_rect_region(frame, Rect2(p.position.x, p.end.y - m, p.size.x, m), Rect2(0, PANEL.size.y - m, PANEL.size.x, m))
	else:
		draw_rect(p, C_BORDER)
		draw_rect(p.grow(-2), C_FILL)
		draw_rect(p.grow(-4), C_INNER, false, 1.0)
	var x := panel_rect.position.x + PAD
	if compact:
		_draw_compact(x)
		return
	if str(view.get("speaker_name", "")) != "":
		_body(x, name_y, str(view["speaker_name"]), C_NAME)
	var status := str(view.get("status", ""))
	if status != "":
		_text(panel_rect.end.x - PAD - _w(status), name_y, status, C_DIM)
	if not pages.is_empty():
		var lines: Array = pages[page]
		for i in lines.size():
			_body(x, text_y + i * row, lines[i], _line_color(page * page_lines + i))
	var last := on_last_page()
	if not last:
		_text(panel_rect.end.x - PAD - 7, text_y + row * (page_lines - 1), "▼", C_NAME)
	if last and view.get("kind") == "choice":
		for rr in visible_reply_rows():
			var r: Rect2i = rr["rect"]
			var is_sel: bool = rr["option"] == selected
			if is_sel:
				draw_rect(Rect2(r.position.x - 2, r.position.y, r.size.x + 4 - ARROW_W, row), C_SELECT)
			if is_sel and rr["first"]:
				_body(r.position.x, r.position.y, ">", C_NAME)
			_body(r.position.x + marker_w, r.position.y, rr["text"], C_GLOSS if rr.get("gloss", false) else C_INK)
		if scroll > 0:
			_text(panel_rect.end.x - PAD - 7, reply_y, "▲", C_DIM)
		if scroll + reply_rows_shown < reply_rows.size():
			_text(panel_rect.end.x - PAD - 7, reply_y + row * (reply_rows_shown - 1), "▼", C_DIM)
	if last and view.get("kind") == "input" and not _keyboard_wanted():
		_body(x, reply_y, TesterLanguage.ui("Mantén el micro y habla") if not listening else TesterLanguage.ui("Te escucho... suelta para enviar"), C_DIM)
	elif last and view.get("kind") == "input":
		_body(x, reply_y, ">", C_NAME)
		if touch_mode:
			var b := say_button_rect()
			draw_rect(Rect2(b), C_INNER)
			draw_rect(Rect2(b), C_BORDER, false, 1.0)
			_body(b.position.x + 6, b.position.y + 1, TesterLanguage.ui("Decir"), C_INK)
	var hint := current_hint()
	if last and not hint.is_empty():
		_body(x, hint_y, TesterLanguage.ui("Pista: ") + str(hint["text"]), C_HINT)
	var foot := note if note != "" else _footer(last)
	if touch_mode:
		var left := panel_rect.end.x
		for b in footer_buttons().values():
			left = mini(left, b.position.x)
		while foot != "" and x + _w(foot) > left - 6:
			foot = foot.substr(0, foot.length() - 1)
	_text(x, footer_y, foot, C_HINT if note != "" else C_DIM)
	if touch_mode:
		var fb := footer_buttons()
		for id in fb:
			var b: Rect2i = fb[id]
			draw_rect(Rect2(b), C_SELECT)
			draw_rect(Rect2(b), C_BORDER, false, 1.0)
			_text(b.position.x + 5, b.position.y + 1, _button_label(id), C_INK)
	if mic_visible():
		_draw_mic(mic_center())


## The hold-to-talk mic: a round button with a microphone; red with a pulsing ring while
## listening.
func _draw_mic(c: Vector2) -> void:
	var on := listening or _mic_index >= 0
	if listening:
		var t := fmod(Time.get_ticks_msec() / 900.0, 1.0)
		draw_circle(c, MIC_R + 3 + t * 8, Color(C_MIC, 0.5 * (1.0 - t)), false, 2.0)
	draw_circle(c, MIC_R, C_MIC if on else C_FILL)
	draw_circle(c, MIC_R, C_BORDER, false, 2.0)
	var ink := C_FILL if on else C_BORDER
	# capsule
	draw_rect(Rect2(c.x - 5, c.y - 12, 10, 14), ink)
	draw_circle(c + Vector2(0, -12), 5, ink)
	draw_circle(c + Vector2(0, 2), 5, ink)
	# holder, stem, base
	draw_arc(c + Vector2(0, 1), 9, 0.0, PI, 12, ink, 2.0)
	draw_line(c + Vector2(0, 10), c + Vector2(0, 15), ink, 2.0)
	draw_line(c + Vector2(-6, 16), c + Vector2(6, 16), ink, 2.0)


func _draw_compact(x: int) -> void:
	var right := panel_rect.end.x - PAD
	if compact_header:
		var speaker := str(view.get("speaker_name", ""))
		_body(x, name_y, speaker, C_NAME)
		var fb := footer_buttons()
		for id in fb:
			var b: Rect2i = fb[id]
			right = mini(right, b.position.x - 8)
			draw_rect(Rect2(b), C_SELECT)
			draw_rect(Rect2(b), C_BORDER, false, 1.0)
			_text(b.position.x + 5, b.position.y + 1, _button_label(id), C_INK)
		# Meters sit left of the buttons; dropped if they would run into the name.
		var status := str(view.get("status", ""))
		if status != "" and right - _w(status) > x + _wb(speaker) + 8:
			_text(right - _w(status), footer_y, status, C_DIM)
	var arrow_x := panel_rect.end.x - PAD - 7
	for i in compact_rows:
		var li := compact_scroll + i
		if li < prompt_lines.size():
			_body(x, text_y + i * row, prompt_lines[li], _line_color(li))
	if compact_rows > 0 and compact_scroll > 0:
		_text(arrow_x, text_y, "▲", C_DIM)
	if compact_rows > 0 and compact_scroll + compact_rows < prompt_lines.size():
		_text(arrow_x, text_y + row * (compact_rows - 1), "▼", C_DIM)
	if not compact_header:
		var rb := footer_buttons()
		for id in rb:
			var b: Rect2i = rb[id]
			draw_rect(Rect2(b), C_SELECT)
			draw_rect(Rect2(b), C_BORDER, false, 1.0)
			_text(b.position.x + 5, b.position.y + (row - ROW) / 2 + 1, _button_label(id), C_INK)
	_body(x, reply_y, ">", C_NAME)
	var sb := say_button_rect()
	draw_rect(Rect2(sb), C_INNER)
	draw_rect(Rect2(sb), C_BORDER, false, 1.0)
	_body(sb.position.x + 6, sb.position.y + 1, TesterLanguage.ui("Decir"), C_INK)
	var hint := current_hint()
	if not hint.is_empty():
		_body(x, hint_y, TesterLanguage.ui("Pista: ") + str(hint["text"]), C_HINT)


## Ink for prompt line `i` (all pages): English meaning lines in C_GLOSS.
func _line_color(i: int) -> Color:
	return C_GLOSS if gloss_from >= 0 and i >= gloss_from else C_INK


func _footer(last: bool) -> String:
	if touch_mode:
		return _touch_footer(last)
	var extra := TesterLanguage.ui("   F2: inglés") if has_gloss() else ""
	if voice_available:
		extra += TesterLanguage.ui("   F3: oír  F4: lento")
	if talk_enabled and str(view.get("kind")) == "input" and last:
		extra += TesterLanguage.ui("   F5 (mantén): hablar")
	return _key_footer(last) + extra


func _key_footer(last: bool) -> String:
	if not last:
		return TesterLanguage.ui("E: seguir")
	match str(view.get("kind")):
		"line":
			return TesterLanguage.ui("E: seguir")
		"choice":
			return TesterLanguage.ui("↑↓: elegir   E: aceptar")
		"input":
			var h := ""
			if not view.get("hints", []).is_empty():
				h = TesterLanguage.ui("   F1: ocultar pistas") if hints_enabled else TesterLanguage.ui("   F1: pistas")
			return TesterLanguage.ui("Enter: decir") + h + TesterLanguage.ui("   Esc: salir")
	return ""


func _touch_footer(last: bool) -> String:
	if not last:
		return TesterLanguage.ui("Toca para seguir")
	match str(view.get("kind")):
		"line":
			return TesterLanguage.ui("Toca para seguir")
		"choice":
			if mic_visible():
				return TesterLanguage.ui("Te escucho... suelta para enviar") if listening else TesterLanguage.ui("Mantén el micro y di una respuesta, o tócala")
			return TesterLanguage.ui("Toca una respuesta y tócala otra vez para decirla")
		"input":
			if not _keyboard_wanted():
				return ""
			return TesterLanguage.ui("Toca el campo para escribir")
	return ""
