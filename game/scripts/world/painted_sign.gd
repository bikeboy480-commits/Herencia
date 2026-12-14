## Text written on a blank painted sign (D-058, docs/painted/signs.md). One node per sign, placed at
## its screen's origin and drawn in screen pixels just above the ground painting, so people, front
## pieces and the overhead layer pass in front and the night tint darkens it like the paint.
##
## With `board` set, the engine draws a small card behind the text instead of using a painted face.
##
## The sign always shows the Spanish (primary locale) text: it is part of the place, not UI. Lines
## come only from line breaks in the text (no wrapping). With `surface` set, a letter pixel shows only
## where the painting has one of those colours, so a wire or vine painted across the board stays in
## front. tools/validator/herencia_validator/signs.py uses the same layout to check the fit.
class_name PaintedSign
extends Node2D

const FONT_PATH := "res://assets/fonts/departure_mono/DepartureMono-Regular.otf"
const UNIT := 11
const CAP := 8
const PITCH := 14
const MAX_SURFACE := 4
const SHADER := """
shader_type canvas_item;
uniform sampler2D ground : filter_nearest;
uniform vec2 ground_size = vec2(1.0);
uniform vec3 surface[4];
uniform int surface_count = 0;
varying vec2 local;

void vertex() {
	local = VERTEX;
}

void fragment() {
	vec4 c = COLOR * texture(TEXTURE, UV);
	if (surface_count > 0) {
		vec3 g = texture(ground, (floor(local) + 0.5) / ground_size).rgb;
		bool face = false;
		for (int i = 0; i < 4; i++) {
			if (i < surface_count && distance(g, surface[i]) < 0.01) {
				face = true;
			}
		}
		if (!face) {
			discard;
		}
	}
	COLOR = c;
}
"""

static var _shader: Shader

var id := ""
var text_key := ""
var lines := PackedStringArray()
var rect := Rect2i()
var ink := Color.BLACK
var px_scale := 1
var align := "center"
## Feet position (screen pixels) from which the sign can be read up close, or null.
var read_at = null
var font: Font
## Board drawn behind the text (a card hung on a closed door, D-062): [fill, edge], or empty.
var board: Array[Color] = []


## `def` is one entry of a painted screen's `signs`; `text` its Spanish string.
func setup(def: Dictionary, text: String, ground: Texture2D) -> void:
	id = str(def["id"])
	name = "Sign_" + id
	text_key = str(def["text"])
	var r: Dictionary = def["rect"]
	rect = Rect2i(int(r["x"]), int(r["y"]), int(r["w"]), int(r["h"]))
	ink = Color(str(def["ink"]))
	px_scale = int(def.get("scale", 1))
	align = str(def.get("align", "center"))
	if str(def.get("case", "as_is")) == "upper":
		text = text.to_upper()
	lines = text.split("\n")
	if def.has("read_at"):
		read_at = Vector2(def["read_at"][0], def["read_at"][1])
	font = load(FONT_PATH)
	if def.has("board"):
		board = [Color(str(def["board"]["fill"])), Color(str(def["board"]["edge"]))]
	var surface: Array = def.get("surface", [])
	if not surface.is_empty() and ground != null:
		if _shader == null:
			_shader = Shader.new()
			_shader.code = SHADER
		var m := ShaderMaterial.new()
		m.shader = _shader
		var cols := PackedVector3Array()
		for i in MAX_SURFACE:
			var c := Color(str(surface[mini(i, surface.size() - 1)]))
			cols.append(Vector3(c.r, c.g, c.b))
		m.set_shader_parameter("ground", ground)
		m.set_shader_parameter("ground_size", Vector2(ground.get_size()))
		m.set_shader_parameter("surface", cols)
		m.set_shader_parameter("surface_count", mini(surface.size(), MAX_SURFACE))
		material = m
	queue_redraw()


func font_size() -> int:
	return UNIT * px_scale


## Baseline-left pen position of each line, in screen pixels (same rule as the validator).
func layout() -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	var block := CAP * px_scale + PITCH * px_scale * (lines.size() - 1)
	var base := rect.position.y + floori((rect.size.y - block) / 2.0) + CAP * px_scale
	for i in lines.size():
		var width := int(font.get_string_size(lines[i], HORIZONTAL_ALIGNMENT_LEFT, -1, font_size()).x)
		var x := rect.position.x
		if align == "right":
			x = rect.end.x - width
		elif align == "center":
			x = rect.position.x + floori((rect.size.x - width) / 2.0)
		out.append(Vector2i(x, base + i * PITCH * px_scale))
	return out


## The whole sign as one readable: Spanish text, English of the same key for the toggle.
func readable_view(registry: ContentRegistry) -> Dictionary:
	var es = registry.strings.get(ContentRegistry.LOCALE, {}).get(text_key)
	var en = registry.strings.get("en", {}).get(text_key)
	return {"text": str(es) if es != null else "[%s]" % text_key, "text_en": str(en) if en != null else ""}


## The board's outline: the text rect grown by 2 px (the validator checks it stays on the screen).
func board_rect() -> Rect2i:
	return rect.grow(2)


func _draw() -> void:
	if not board.is_empty():
		var b := board_rect()
		draw_rect(Rect2(b), board[1])
		draw_rect(Rect2(b.grow(-1)), board[0])
	var pts := layout()
	for i in lines.size():
		draw_string(font, Vector2(pts[i]), lines[i], HORIZONTAL_ALIGNMENT_LEFT, -1, font_size(), ink)
