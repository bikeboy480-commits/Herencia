## Runtime form of one entry in a `sprites` pack document.
## Contract: docs/art-asset-contract.md sections 2 and 9.
class_name SpriteDef
extends RefCounted

const DIRECTIONS := ["down", "left", "right", "up"]
## Optional diagonal rows (D-067). A sprite without them shows the four-way fallback.
const DIAGONALS := ["down_left", "down_right", "up_left", "up_right"]

var id: String = ""
var texture: Texture2D
var frame_size := Vector2i(48, 64)
var anchor := Vector2i(24, 60)
## Collision footprint relative to the anchor.
var footprint := Rect2i(-10, -10, 20, 10)
var animations: Dictionary = {}
## Directions drawn by mirroring another row, for example {"left": "right"}.
var mirror: Dictionary = {}
## True when this is the engine's stand-in sheet, not pack art.
var is_placeholder := false


static func from_dict(d: Dictionary, tex: Texture2D) -> SpriteDef:
	var s := SpriteDef.new()
	s.id = str(d.get("id", ""))
	s.texture = tex
	var fs: Array = d.get("frame_size", [48, 64])
	s.frame_size = Vector2i(int(fs[0]), int(fs[1]))
	var an: Array = d.get("anchor", [24, 60])
	s.anchor = Vector2i(int(an[0]), int(an[1]))
	var fp: Dictionary = d.get("footprint", {"x": -10, "y": -10, "w": 20, "h": 10})
	s.footprint = Rect2i(int(fp["x"]), int(fp["y"]), int(fp["w"]), int(fp["h"]))
	s.animations = _int_animations(d.get("animations", {}))
	s.mirror = d.get("mirror", {})
	return s


## JSON numbers arrive as floats; frame indices are ints at runtime.
static func _int_animations(src: Dictionary) -> Dictionary:
	var out := {}
	for name in src:
		var a: Dictionary = src[name].duplicate(true)
		var seq: Array[int] = []
		for v in a.get("sequence", [0]):
			seq.append(int(v))
		a["sequence"] = seq
		var rows := {}
		for k in a.get("rows", {}):
			rows[k] = int(a["rows"][k])
		a["rows"] = rows
		out[name] = a
	return out


func grid() -> Vector2i:
	if texture == null:
		return Vector2i.ONE
	return Vector2i(texture.get_width() / frame_size.x, texture.get_height() / frame_size.y)


func has_animation(anim: String) -> bool:
	return animations.has(anim)


func sequence(anim: String) -> Array:
	return animations.get(anim, {}).get("sequence", [0])


## True when the animation draws `direction` (its own row or a mirrored one).
func has_direction(anim: String, direction: String) -> bool:
	var a: Dictionary = animations.get(anim, animations.get("idle", {}))
	return a.get("rows", {}).has(direction) or mirror.has(direction) or a.get("mirror", {}).has(direction)


## Sheet cell and mirroring for an animation, direction and sheet column. When the sprite has
## no row for `direction` (a diagonal on a four-way sheet), `fallback` is drawn instead.
## Returns {coords: Vector2i, flip_h: bool}.
func frame(anim: String, direction: String, column: int, fallback: String = "") -> Dictionary:
	if fallback != "" and direction != fallback and not has_direction(anim, direction):
		direction = fallback
	var flip := false
	var dir := direction
	var amirror: Dictionary = animations.get(anim, animations.get("idle", {})).get("mirror", {})
	if mirror.has(direction):
		dir = str(mirror[direction])
		flip = true
	elif amirror.has(direction):
		dir = str(amirror[direction])
		flip = true
	var rows: Dictionary = animations.get(anim, animations.get("idle", {})).get("rows", {})
	var row := int(rows.get(dir, DIRECTIONS.find(dir)))
	return {"coords": Vector2i(column, row), "flip_h": flip}


## Engine stand-in walk sheet (144x256, contract layout) used when the requested sprite is not
## loaded, for example when herencia-content is not checked out. Simple shapes, palette colors.
static func placeholder(sprite_id: String = "placeholder") -> SpriteDef:
	var img := Image.create(144, 256, false, Image.FORMAT_RGBA8)
	var body := Color("#466d43")
	var head := Color("#e4b18a")
	var mark := Color("#e1ded1")
	var foot := Color("#2c323e")
	for row in 4:
		for col in 3:
			var o := Vector2i(col * 48, row * 64)
			img.fill_rect(Rect2i(o + Vector2i(16, 20), Vector2i(16, 14)), head)
			img.fill_rect(Rect2i(o + Vector2i(14, 34), Vector2i(20, 18)), body)
			# Facing marker.
			var m: Vector2i = [Vector2i(22, 28), Vector2i(16, 26), Vector2i(28, 26), Vector2i(22, 21)][row]
			img.fill_rect(Rect2i(o + m, Vector2i(4, 4)), mark)
			# Feet: neutral together on row 59; step A left foot forward, step B right foot.
			var lf := 56 + (3 if col == 1 else 0)
			var rf := 56 + (3 if col == 2 else 0)
			img.fill_rect(Rect2i(o + Vector2i(16, 52), Vector2i(6, lf - 48)), foot)
			img.fill_rect(Rect2i(o + Vector2i(26, 52), Vector2i(6, rf - 48)), foot)
	var d := {
		"id": sprite_id,
		"animations": {
			"idle": {"rows": {"down": 0, "left": 1, "right": 2, "up": 3}, "sequence": [0], "frame_ms": 1000, "loop": true},
			"walk": {"rows": {"down": 0, "left": 1, "right": 2, "up": 3}, "sequence": [1, 0, 2, 0], "frame_ms": 133, "advance_px": 16, "loop": true},
		},
	}
	var s := from_dict(d, ImageTexture.create_from_image(img))
	s.is_placeholder = true
	return s
