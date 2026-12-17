## Stair flights on painted screens (docs/painted/stairs.md). A screen's `stairs` mark flights by an
## area polygon or a mask image (opaque pixels). On a flight the walker:
## - slows: the walk speed is scaled by climb_speed heading up the flight and descend_speed heading
##   down it, weighted by how much of the heading is along the flight (crossing a step sideways barely
##   slows). The pace eases in and out over a fraction of a second, so stepping on does not jolt.
## - bobs: the sprite lifts between footfalls and lands on each step frame of the walk cycle, scaled by
##   the same along-the-flight share, so it rises and drops with the legs.
## - sounds: each step frame landed on a flight is a footfall on the flight's surface.
## Off a flight nothing changes, so painted ground stays silent as before.
class_name PaintedStairs
extends RefCounted

const RISES := {"up": Vector2.UP, "down": Vector2.DOWN, "left": Vector2.LEFT, "right": Vector2.RIGHT}
const DEFAULTS := {"rises": "up", "climb_speed": 0.5, "descend_speed": 0.65, "bob_px": 2, "surface": "stone"}
## How fast the pace moves toward its target (share of walk speed per second).
const EASE := 4.0

## Flights with defaults filled in: {id, rises: Vector2, climb_speed, descend_speed, bob_px, surface}.
var flights: Array[Dictionary] = []
## Section-sized map: 0 off the stairs, else flight index + 1.
var _map := PackedByteArray()
var size := Vector2i.ZERO
## Pace now, as a share of the walker's base speed.
var pace := 1.0
var _last_index := -1


## Reads every screen's flights into one section map. `mask_of` returns the Image for a screen's
## mask path (or null when it cannot be loaded).
func build(screens: Array, section_size: Vector2i, mask_of: Callable) -> void:
	size = section_size
	_map.resize(size.x * size.y)
	_map.fill(0)
	flights.clear()
	for sc in screens:
		var o := Vector2i(int(sc["origin"][0]), int(sc["origin"][1]))
		for st in sc.get("stairs", []):
			if flights.size() >= 255:
				push_warning("PaintedStairs: more than 255 flights in one section")
				return
			var f := DEFAULTS.duplicate()
			f.merge(st, true)
			f["rises"] = RISES.get(str(f["rises"]), Vector2.UP)
			flights.append(f)
			var mark := flights.size()
			if st.has("area"):
				var poly := PackedVector2Array()
				for p in st["area"]:
					poly.append(Vector2(o) + Vector2(p[0], p[1]))
				_fill_polygon(poly, mark)
			if st.has("mask"):
				var img: Image = mask_of.call(sc, str(st["mask"]))
				if img != null:
					_fill_mask(img, o, mark)


func _fill_polygon(poly: PackedVector2Array, mark: int) -> void:
	var box := Rect2i(Vector2i(poly[0]), Vector2i.ZERO)
	for q in poly:
		box = box.expand(Vector2i(q))
	# corners are pixel centres, inclusive, as the walk outline and the validator draw them
	var cells := Rect2i(box.position, box.size + Vector2i.ONE).intersection(Rect2i(Vector2i.ZERO, size))
	var rect := poly.size() == 4 and _is_box(poly, box)
	for y in range(cells.position.y, cells.end.y):
		for x in range(cells.position.x, cells.end.x):
			if rect or Geometry2D.is_point_in_polygon(Vector2(x, y), poly):
				_map[y * size.x + x] = mark


static func _is_box(poly: PackedVector2Array, box: Rect2i) -> bool:
	var corners := [Vector2(box.position), Vector2(box.end.x, box.position.y), Vector2(box.end),
		Vector2(box.position.x, box.end.y)]
	for q in poly:
		if not corners.has(q):
			return false
	return true


func _fill_mask(img: Image, o: Vector2i, mark: int) -> void:
	if img.is_compressed():
		img.decompress()
	for y in img.get_height():
		var sy := o.y + y
		if sy < 0 or sy >= size.y:
			continue
		for x in img.get_width():
			var sx := o.x + x
			if sx >= 0 and sx < size.x and img.get_pixel(x, y).a > 0.0:
				_map[sy * size.x + sx] = mark


## The flight under a section point, or {} off the stairs.
func flight_at(p: Vector2) -> Dictionary:
	var x := floori(p.x)
	var y := floori(p.y)
	if x < 0 or y < 0 or x >= size.x or y >= size.y or _map.is_empty():
		return {}
	var m := _map[y * size.x + x]
	return flights[m - 1] if m > 0 else {}


## Share of `dir` that runs along the flight (0 sideways, 1 straight up or down it).
static func along(f: Dictionary, dir: Vector2) -> float:
	if dir.length_squared() < 0.0001:
		return 0.0
	return absf(dir.normalized().dot(f["rises"]))


## Target pace for heading `dir` on flight `f` (1 off the stairs or standing still).
static func target_pace(f: Dictionary, dir: Vector2) -> float:
	if f.is_empty() or dir.length_squared() < 0.04:
		return 1.0
	var climbing := dir.dot(f["rises"]) >= 0.0
	var speed := float(f["climb_speed"] if climbing else f["descend_speed"])
	return lerpf(1.0, speed, along(f, dir))


## Before the walker steps: eases the pace toward the flight's and sets the walk speed.
func before_step(who: PlayerController, base_speed: float, input: Vector2, delta: float) -> void:
	pace = move_toward(pace, target_pace(flight_at(who.position), input), EASE * delta)
	who.walk_speed = base_speed * pace


## After the walker stepped: sets the bob and returns the surface of a footfall landed this frame,
## or "" when none landed.
func after_step(who: PlayerController, input: Vector2) -> String:
	var f := flight_at(who.position)
	var anim := who.animator
	if f.is_empty() or not anim.walking:
		who.sprite.position.y = 0.0
		_last_index = -1 if not anim.walking else anim.index
		return ""
	# the walk sequence alternates step and passing frames ([1, 0, 2, 0]): lowest on the step,
	# highest mid-stride, so the lift follows the legs
	var half := float(anim.index % 2) + clampf(anim._dist / maxf(anim.advance_px, 1.0), 0.0, 1.0)
	var lift := float(f["bob_px"]) * along(f, input) * sin(PI * half / 2.0)
	who.sprite.position.y = -roundf(lift)
	var landed := ""
	if anim.index != _last_index and int(anim.sequence[anim.index]) != anim.idle_column:
		landed = str(f["surface"])
	_last_index = anim.index
	return landed


## Puts the walker back to plain ground (leaving the section, holding still for a talk).
func reset(who: PlayerController, base_speed: float) -> void:
	pace = 1.0
	_last_index = -1
	who.walk_speed = base_speed
	who.sprite.position.y = 0.0
