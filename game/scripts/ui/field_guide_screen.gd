## Field Guide screen (T-11c): discovered entries on the left, the selected entry's page on
## the right with its three layers kept apart. Draws on the parchment colours of the pause
## menu. UI labels are hardcoded Spanish stand-ins until a UI strings table exists (D-018).
## Touch: tap an entry, drag the page to scroll, tap "Cerrar" or outside to close.
## Keys: Up/Down pick an entry, PgUp/PgDn or W/S scroll the page, Esc or G closes.
## Illustrations (T-14, engine #36): the most advanced unlocked plate of the entry (a `player`
## plate already contains the original drawing) is drawn 1:1 below the entry heading, centered in
## PAGE, scrolling with the text and clipped to PAGE. It reserves whole text rows.
## The owner routes touches (handle_touch) and keys (handle_key) while it is visible.
class_name FieldGuideScreen
extends Control

signal closed

const FONT_PATH := "res://assets/fonts/departure_mono/DepartureMono-Regular.otf"
const BOX := Rect2i(16, 12, 608, 336)
const LIST := Rect2i(26, 40, 172, 300)
const PAGE := Rect2i(208, 40, 406, 300)
const ROW_H := 22
const LINE_H := 13
const SIZE := 11
const C_FILL := Color("#f8ebc5")
const C_BORDER := Color("#50392c")
const C_INK := Color("#191d27")
const C_SELECT := Color("#e5c6a0")
const C_DIM := Color("#76513b")
const C_NEW := Color("#9c2f2f")
const LAYER_TITLES := {"original": "Relato original", "evidence": "Lo que encontré", "revised": "Lo que ahora pienso"}
const TOPICS := {"habitat": "Hábitat", "appearance": "Aspecto", "behavior": "Comportamiento", "diet": "Dieta",
	"approach": "Cómo acercarse", "ecology": "Ecología", "other": "Otro"}
const CATEGORIES := {"fauna": "Fauna", "flora": "Flora", "fungi": "Hongos", "place": "Lugar", "other": "Otro"}

var guide: FieldGuide
var font: Font
var list: Array = []
var selected := 0
var scroll := 0
## Page lines for the selected entry: [{text, color, indent}]
var lines: Array = []
## Illustration plate of the selected entry, null when none is unlocked or it did not load.
var plate: Texture2D
## Page line where the plate starts; it covers plate_rows() lines.
var plate_line := -1
var _textures := {}
var _drag_from := -1.0
var _drag_scroll := 0


func _init(field_guide: FieldGuide = null) -> void:
	name = "FieldGuideScreen"
	guide = field_guide
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = Vector2(640, 360)
	font = load(FONT_PATH)
	visible = false

func _enter_tree() -> void:
	ScreenMetrics.center_ui(self)


func open() -> void:
	list = guide.entries()
	selected = clampi(selected, 0, maxi(list.size() - 1, 0))
	visible = true
	_select(selected)


func close() -> void:
	if visible:
		visible = false
		closed.emit()


func close_rect() -> Rect2i:
	return Rect2i(BOX.end.x - 78, BOX.position.y + 6, 68, 20)


func row_rect(i: int) -> Rect2i:
	return Rect2i(LIST.position.x, LIST.position.y + i * ROW_H, LIST.size.x, ROW_H)


func visible_lines() -> int:
	return PAGE.size.y / LINE_H


func max_scroll() -> int:
	return maxi(lines.size() - visible_lines(), 0)


func _select(i: int) -> void:
	selected = i
	scroll = 0
	lines.clear()
	plate = null
	plate_line = -1
	if not list.is_empty():
		var id := str(list[i]["id"])
		_build_lines(guide.entry_view(id))
		guide.mark_seen(id)
		list[i]["new"] = false
	queue_redraw()


func handle_touch(event: InputEvent) -> bool:
	if not visible:
		return false
	event = ScreenMetrics.local_event(self, event)
	if event is InputEventScreenTouch:
		var p := Vector2i(event.position)
		if event.pressed:
			_drag_from = event.position.y if Rect2(PAGE).has_point(event.position) else -1.0
			_drag_scroll = scroll
			return true
		_drag_from = -1.0
		if close_rect().has_point(p) or not Rect2(BOX).has_point(event.position):
			close()
			return true
		for i in list.size():
			if row_rect(i).has_point(p):
				_select(i)
				return true
	elif event is InputEventScreenDrag and _drag_from >= 0.0:
		scroll = clampi(_drag_scroll + int((_drag_from - event.position.y) / LINE_H), 0, max_scroll())
		queue_redraw()
	return true


func handle_key(event: InputEvent) -> bool:
	if not visible:
		return false
	if event is InputEventMouseButton and event.pressed:
		if event.button_index == MOUSE_BUTTON_WHEEL_UP:
			scroll = maxi(scroll - 2, 0)
		elif event.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			scroll = mini(scroll + 2, max_scroll())
		queue_redraw()
		return true
	if not (event is InputEventKey and event.pressed):
		return true
	match event.physical_keycode:
		KEY_UP:
			if not list.is_empty():
				_select(posmod(selected - 1, list.size()))
		KEY_DOWN:
			if not list.is_empty():
				_select(posmod(selected + 1, list.size()))
		KEY_PAGEUP, KEY_W:
			scroll = maxi(scroll - visible_lines() + 1, 0)
		KEY_PAGEDOWN, KEY_S:
			scroll = mini(scroll + visible_lines() - 1, max_scroll())
		KEY_ESCAPE, KEY_G, KEY_TAB:
			if not event.echo:
				close()
	queue_redraw()
	return true


func _build_lines(v: Dictionary) -> void:
	if v.is_empty():
		return
	var width := PAGE.size.x
	_add(str(v["name"]), C_INK, 0, width)
	var head: String = TesterLanguage.ui(CATEGORIES.get(v["category"], "Otro"))
	if int(v["number"]) >= 0:
		head = "Nº %02d · %s" % [int(v["number"]), head]
	_add(head, C_DIM, 0, width)
	plate = _plate_texture(str(v["id"]), v["illustrations"])
	if plate != null:
		lines.append({"text": "", "color": C_INK, "indent": 0})
		plate_line = lines.size()
		for i in plate_rows():
			lines.append({"text": "", "color": C_INK, "indent": 0})
	for layer in FieldGuide.LAYERS:
		var parts: Array = v["layers"][layer]
		var locked := int(v["locked"][layer])
		if parts.is_empty() and locked == 0:
			continue
		lines.append({"text": "", "color": C_INK, "indent": 0})
		_add(TesterLanguage.ui(LAYER_TITLES[layer]), C_BORDER, 0, width)
		for p in parts:
			var tag := ""
			match layer:
				"original":
					if p["contested"] and p["supported"]:
						tag = TesterLanguage.ui(" (en duda y apoyado)")
					elif p["contested"]:
						tag = TesterLanguage.ui(" (en duda)")
					elif p["supported"]:
						tag = TesterLanguage.ui(" (apoyado)")
				"evidence":
					if not p["contradicts"].is_empty():
						tag = TesterLanguage.ui(" (contradice el relato)")
					elif not p["supports"].is_empty():
						tag = TesterLanguage.ui(" (apoya el relato)")
			var mark := "* " if p["new"] else "- "
			_add("%s%s: %s%s" % [mark, TesterLanguage.ui(TOPICS.get(p["topic"], "Otro")), p["text"], tag], C_NEW if p["new"] else C_INK, 8, width)
		if locked > 0:
			_add(TesterLanguage.ui("  (%d por descubrir)") % locked, C_DIM, 8, width)
	if plate == null and not v["illustrations"].is_empty():
		lines.append({"text": "", "color": C_INK, "indent": 0})
		_add(TesterLanguage.ui("Ilustraciones: %d") % v["illustrations"].size(), C_DIM, 0, width)


## Text rows the plate occupies (whole rows, so scrolling stays line based).
func plate_rows() -> int:
	return ceili(float(plate.get_height()) / LINE_H) if plate != null else 0


## Where the plate is drawn at the current scroll, before clipping: centered in PAGE.
func plate_rect() -> Rect2:
	if plate == null:
		return Rect2()
	var x := PAGE.position.x + (PAGE.size.x - plate.get_width()) / 2
	var y := PAGE.position.y + (plate_line - scroll) * LINE_H
	return Rect2(x, y, plate.get_width(), plate.get_height())


## The visible part of the plate: the screen rectangle and the matching texture region.
func plate_visible() -> Array:
	var dst := plate_rect()
	var clip := dst.intersection(Rect2(PAGE))
	if plate == null or clip.size.x <= 0 or clip.size.y <= 0:
		return []
	return [clip, Rect2(clip.position - dst.position, clip.size)]


## Most advanced unlocked illustration: the last unlocked `player` plate, else the last
## `original` one. Assets resolve against the entry's pack directory.
func _plate_texture(entry_id: String, pics: Array) -> Texture2D:
	var pick := {}
	for il in pics:
		if il["layer"] == "player" or pick.is_empty() or pick["layer"] != "player":
			pick = il
	if pick.is_empty() or str(pick["asset"]) == "":
		return null
	var e: Dictionary = guide.registry.guide_entries.get(entry_id, {})
	var pack: Dictionary = guide.registry.packs.get(str(e.get("_pack", "")), {})
	if pack.is_empty():
		return null
	var path := str(pack["dir"]).path_join(str(pick["asset"]))
	if not _textures.has(path):
		_textures[path] = ContentRegistry._load_texture(path)
		if _textures[path] == null:
			push_warning("guide illustration did not load")
	return _textures[path]


func _add(text: String, color: Color, indent: int, width: int) -> void:
	var first := true
	for line in _wrap(text, width - indent - 12):
		lines.append({"text": line, "color": color, "indent": indent if first else indent + 12})
		first = false


func _draw() -> void:
	if not visible:
		return
	draw_rect(ScreenMetrics.view_rect_local(self), Color(0.1, 0.11, 0.15, 0.55))
	var b := Rect2(BOX)
	draw_rect(b, C_BORDER)
	draw_rect(b.grow(-2), C_FILL)
	draw_rect(b.grow(-4), C_DIM, false, 1.0)
	_text(BOX.position.x + 12, BOX.position.y + 10, TesterLanguage.ui("Guía de campo"), C_BORDER)
	var cr := close_rect()
	draw_rect(Rect2(cr), C_SELECT)
	_text(cr.position.x + 8, cr.position.y + 4, TesterLanguage.ui("Cerrar"), C_INK)
	draw_line(Vector2(PAGE.position.x - 6, LIST.position.y), Vector2(PAGE.position.x - 6, LIST.end.y), C_DIM)
	if list.is_empty():
		_text(PAGE.position.x, PAGE.position.y, TesterLanguage.ui("Aún no hay entradas."), C_DIM)
		return
	for i in list.size():
		var r := row_rect(i)
		if r.end.y > LIST.end.y:
			break
		if i == selected:
			draw_rect(Rect2(r), C_SELECT)
		var e: Dictionary = list[i]
		var label := str(e["name"])
		var count := "%d/%d" % [e["unlocked"], e["total"]]
		var cw := int(font.get_string_size(count, HORIZONTAL_ALIGNMENT_LEFT, -1, SIZE).x)
		label = _clip(("* " if e["new"] else "") + label, r.size.x - cw - 14)
		_text(r.position.x + 4, r.position.y + 5, label, C_NEW if e["new"] else C_INK)
		_text(r.end.x - cw - 4, r.position.y + 5, count, C_DIM)
	var pv := plate_visible()
	if not pv.is_empty():
		draw_texture_rect_region(plate, pv[0], pv[1])
	for j in visible_lines():
		var k := scroll + j
		if k >= lines.size():
			break
		var ln: Dictionary = lines[k]
		_text(PAGE.position.x + int(ln["indent"]), PAGE.position.y + j * LINE_H, str(ln["text"]), ln["color"])
	if max_scroll() > 0:
		var track := Rect2(PAGE.end.x + 2, PAGE.position.y, 3, PAGE.size.y)
		draw_rect(track, C_SELECT)
		var h := maxf(12.0, track.size.y * visible_lines() / lines.size())
		var y := track.position.y + (track.size.y - h) * scroll / max_scroll()
		draw_rect(Rect2(track.position.x, y, 3, h), C_DIM)


func _text(x: int, top: int, s: String, color: Color) -> void:
	draw_string(font, Vector2(x, top + int(font.get_ascent(SIZE))), s, HORIZONTAL_ALIGNMENT_LEFT, -1, SIZE, color)


func _clip(s: String, width: int) -> String:
	if font.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, SIZE).x <= width:
		return s
	while s.length() > 1 and font.get_string_size(s + "…", HORIZONTAL_ALIGNMENT_LEFT, -1, SIZE).x > width:
		s = s.left(-1)
	return s + "…"


func _wrap(text: String, width: int) -> PackedStringArray:
	var out := PackedStringArray()
	var line := ""
	for word in text.split(" ", false):
		var cand := word if line == "" else line + " " + word
		if font.get_string_size(cand, HORIZONTAL_ALIGNMENT_LEFT, -1, SIZE).x <= width or line == "":
			line = cand
		else:
			out.append(line)
			line = word
	out.append(line)
	return out
