## A one-time establishing shot on a painted screen (D-065, docs/painted/first-look.md).
##
## The first time the player arrives on a screen that declares `first_look`, a tall or wide
## painting (the canvas, 1x game pixels) fills the view, fades in from black, and the view pans
## along the authored path. At the end the canvas blends away and the ordinary game view, already
## set up below it, shows through. A tap, a click or a key skips to the blend. Each shot plays once
## per save: FirstLook.seen holds the screen ids already shown, saved by the SaveSystem as section
## "first_look" where a save system runs.
##
## Path keys are {t: seconds from the start, at: [x, y]}: the top-left of the view on the canvas.
## Between keys the view eases in and out (smoothstep), so every key is a gentle stop.
class_name FirstLook
extends CanvasLayer

signal finished(screen_id: String)
## Asks the scene to play an audio cue (AudioDirector stinger) when the shot starts.
signal cue(cue_id: String)

const VIEW := Vector2(640, 360)
const FADE_IN_S := 0.6
const BLEND_OUT_S := 1.0
## How long the blend takes after a skip.
const SKIP_BLEND_S := 0.35
## Seconds after the start before a skip is taken, so the tap that opened the door does not skip.
const SKIP_GUARD_S := 0.3
const SAVE_SECTION := "first_look"

## Screen ids whose shot has played, as a set. Static so it survives scene changes.
static var seen: Dictionary = {}

var screen_id := ""
var spec: Dictionary = {}
var path: Array = []
var elapsed := 0.0
var blending := false
var blend_s := BLEND_OUT_S
var blend_left := 0.0
var done := false
var canvas: Sprite2D
var light: Sprite2D
var root: Node2D
var _black: ColorRect


## True when the screen declares a first look the player has not seen.
static func wants(sc: Dictionary) -> bool:
	return sc.has("first_look") and not seen.has(str(sc.get("id", "")))


static func mark(screen: String) -> void:
	seen[screen] = true


static func reset_seen() -> void:
	seen = {}


## SaveSystem section "first_look": {seen: [screen ids]}.
static func save_dict() -> Dictionary:
	var ids: Array = seen.keys()
	ids.sort()
	return {"seen": ids}


static func load_dict(d: Dictionary, _saves: SaveSystem = null) -> void:
	seen = {}
	for id in d.get("seen", []):
		seen[str(id)] = true


static func register(saves: SaveSystem) -> void:
	saves.register_system(SAVE_SECTION, FirstLook.save_dict, FirstLook.load_dict)


## Duration of the pan: the time of the last key.
static func duration(keys: Array) -> float:
	return float(keys[-1]["t"]) if not keys.is_empty() else 0.0


static func smooth(u: float) -> float:
	u = clampf(u, 0.0, 1.0)
	return u * u * (3.0 - 2.0 * u)


## Top-left of the view on the canvas at time t, eased between keys, whole pixels.
static func view_at(keys: Array, t: float) -> Vector2:
	if keys.is_empty():
		return Vector2.ZERO
	var first: Dictionary = keys[0]
	if t <= float(first["t"]):
		return Vector2(first["at"][0], first["at"][1])
	for i in range(1, keys.size()):
		var a: Dictionary = keys[i - 1]
		var b: Dictionary = keys[i]
		if t <= float(b["t"]):
			var span := float(b["t"]) - float(a["t"])
			var u := smooth((t - float(a["t"])) / span) if span > 0.0 else 1.0
			var pa := Vector2(a["at"][0], a["at"][1])
			var pb := Vector2(b["at"][0], b["at"][1])
			return (pa + (pb - pa) * u).round()
	var last: Dictionary = keys[-1]
	return Vector2(last["at"][0], last["at"][1])


## Builds the shot for screen `sc` (its first_look entry) with its canvas and optional light
## textures. Call before adding to the tree.
func setup(sc: Dictionary, canvas_tex: Texture2D, light_tex: Texture2D = null) -> void:
	screen_id = str(sc["id"])
	spec = sc["first_look"]
	path = spec["path"]
	layer = 40
	_black = ColorRect.new()
	_black.color = Color.BLACK
	_black.size = VIEW
	_black.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_black)
	root = Node2D.new()
	add_child(root)
	canvas = Sprite2D.new()
	canvas.centered = false
	canvas.texture = canvas_tex
	root.add_child(canvas)
	if light_tex != null:
		light = Sprite2D.new()
		light.centered = false
		light.texture = light_tex
		var mat := CanvasItemMaterial.new()
		mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
		light.material = mat
		light.modulate.a = float(spec.get("light_strength", 1.0))
		canvas.add_child(light)
	_place(0.0)


func _ready() -> void:
	# Wide view: the authored 640x360 window sits in the middle; a wider screen sees more of the
	# canvas on each side where the canvas has it, black where it ends.
	var v := get_viewport().get_visible_rect().size
	_black.size = v
	root.position.x = floorf((v.x - VIEW.x) / 2.0)
	if spec.has("audio"):
		cue.emit(str(spec["audio"]))


func fade_in_s() -> float:
	return float(spec.get("fade_in_s", FADE_IN_S))


## Moves the shot to time t: canvas position, fade from black, light breathing.
func _place(t: float) -> void:
	canvas.position = -view_at(path, t)
	var fi := fade_in_s()
	var shade := smooth(t / fi) if fi > 0.0 else 1.0
	root.modulate = Color(shade, shade, shade, 1.0)
	if light != null and spec.has("light_pulse_s"):
		var period := float(spec["light_pulse_s"])
		var base := float(spec.get("light_strength", 1.0))
		light.modulate.a = base * (0.8 + 0.2 * sin(TAU * t / period))


## Advances the shot by delta seconds. The scene calls this from _process (tests call it directly).
func step(delta: float) -> void:
	if done:
		return
	elapsed += delta
	if not blending:
		_place(minf(elapsed, duration(path)))
		if elapsed >= duration(path):
			_start_blend(float(spec.get("blend_out_s", BLEND_OUT_S)))
		return
	blend_left -= delta
	var a := clampf(blend_left / blend_s, 0.0, 1.0) if blend_s > 0.0 else 0.0
	_black.modulate.a = a
	root.modulate.a = a
	if blend_left <= 0.0:
		_finish()


func _start_blend(seconds: float) -> void:
	blending = true
	blend_s = seconds
	blend_left = seconds
	mark(screen_id)


## Skips to the blend. Ignored in the first moments and once blending.
func skip() -> bool:
	if blending or done or elapsed < SKIP_GUARD_S:
		return false
	_start_blend(minf(SKIP_BLEND_S, float(spec.get("blend_out_s", BLEND_OUT_S))))
	return true


func _finish() -> void:
	done = true
	mark(screen_id)
	finished.emit(screen_id)
	queue_free()


func _process(delta: float) -> void:
	step(delta)


func _input(event: InputEvent) -> void:
	var press: bool = (event is InputEventScreenTouch and event.pressed) \
		or (event is InputEventMouseButton and event.pressed) \
		or (event is InputEventKey and event.pressed and not event.echo)
	if press:
		skip()
		get_viewport().set_input_as_handled()
