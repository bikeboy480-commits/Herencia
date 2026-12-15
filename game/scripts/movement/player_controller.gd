## Field movement for the player character.
## Contract: docs/art-asset-contract.md sections 2 (frame, anchor, timing, footprint) and 5 (layers).
## - The node position is the feet anchor, the y-sort key and the camera target.
## - Collision is the sprite's footprint rectangle (20x10 for characters), so the body slides
##   along walls and fits one-tile doorways (AC-ART-05).
## - Eight-way input, speed normalized. `facing` stays one of four (gameplay: talking, spawns,
##   saves); `look` is the eight-way facing drawn when the sprite has diagonal rows (D-067),
##   otherwise the sheet shows `facing`. Speed comes from config (D-013), not art data.
## - Corner assist: when a cardinal move is blocked but a small sideways shift (at most
##   `corner_assist_px`) would clear the obstacle, the body slides toward the opening.
## - Movement runs in _process so it updates once per rendered frame. step() is deterministic
##   for tests.
class_name PlayerController
extends CharacterBody2D

const DIR_VECTORS := {"down": Vector2.DOWN, "left": Vector2.LEFT, "right": Vector2.RIGHT, "up": Vector2.UP}
const ACTIONS := {
	"move_up": [KEY_UP, KEY_W],
	"move_down": [KEY_DOWN, KEY_S],
	"move_left": [KEY_LEFT, KEY_A],
	"move_right": [KEY_RIGHT, KEY_D],
}
## Eight-way facings by angle index (0 = right, clockwise in screen space, y down).
const LOOKS := ["right", "down_right", "down", "down_left", "left", "up_left", "up", "up_right"]
## Degrees past a sector's edge before `look` changes, so input near a boundary does not flicker.
const LOOK_HYSTERESIS_DEG := 10.0
const MAX_SLIDES := 4
const EDGE_STEP_OFF := 0.1

@export var walk_speed := 120.0
@export var corner_assist_px := 10
## Tapping a new direction from rest turns in place first; holding longer than this walks.
## 0 disables turning in place (any input walks immediately).
@export var turn_in_place_ms := 0.0
## When false, input is ignored (for example while a conversation holds the camera).
@export var controllable := true

## Four-way facing. Setting it (spawns, cutscenes, face_toward) also sets `look`.
var facing := "down":
	set(v):
		facing = v
		look = v
## Eight-way facing for drawing (D-067). Equals `facing` unless moving diagonally.
var look := "down"
var sprite_def: SpriteDef
var sprite: Sprite2D
var animator := WalkAnimator.new()
## Distance actually moved by the last step(), in pixels.
var last_moved_px := 0.0
var _turn_ms := 0.0


func _init() -> void:
	motion_mode = CharacterBody2D.MOTION_MODE_FLOATING
	collision_layer = 2  # characters
	collision_mask = 1 | 2  # world, characters
	sprite = Sprite2D.new()
	sprite.name = "Sprite"
	sprite.centered = false
	add_child(sprite)
	var shape := CollisionShape2D.new()
	shape.name = "Footprint"
	shape.shape = RectangleShape2D.new()
	add_child(shape)


## Applies a sprite definition and tuning section (Tuning.load_section("movement")).
func setup(def: SpriteDef, movement: Dictionary = {}) -> void:
	sprite_def = def
	walk_speed = float(movement.get("walk_speed_px_s", walk_speed))
	corner_assist_px = int(movement.get("corner_assist_px", corner_assist_px))
	turn_in_place_ms = float(movement.get("turn_in_place_ms", turn_in_place_ms))
	sprite.texture = def.texture
	var g := def.grid()
	sprite.hframes = g.x
	sprite.vframes = g.y
	sprite.offset = -Vector2(def.anchor)
	var fp := def.footprint
	var shape: CollisionShape2D = get_node("Footprint")
	(shape.shape as RectangleShape2D).size = Vector2(fp.size)
	shape.position = Vector2(fp.position) + Vector2(fp.size) / 2.0
	animator.configure(def.animations.get("walk", {}), def.animations.get("idle", {}))
	_apply_frame()


static func ensure_input_actions() -> void:
	for action in ACTIONS:
		if InputMap.has_action(action):
			continue
		InputMap.add_action(action)
		for key in ACTIONS[action]:
			var ev := InputEventKey.new()
			ev.physical_keycode = key
			InputMap.action_add_event(action, ev)


static func read_input() -> Vector2:
	return Input.get_vector("move_left", "move_right", "move_up", "move_down")


func _ready() -> void:
	ensure_input_actions()


func _process(delta: float) -> void:
	if sprite_def == null:
		return
	step(read_input() if controllable else Vector2.ZERO, delta)


## Advances movement and animation by `delta` seconds with the given input vector.
func step(input: Vector2, delta: float) -> void:
	var dir := input.normalized() if input.length() > 1.0 else input
	if dir.length() < 0.2:
		dir = Vector2.ZERO
	var new_facing := facing_for(dir, facing)
	var walking := dir != Vector2.ZERO
	if walking and not animator.walking and turn_in_place_ms > 0.0:
		if new_facing != facing:
			_turn_ms = 0.0
		_turn_ms += delta * 1000.0
		if _turn_ms < turn_in_place_ms:
			var turned_look := look_for(dir, look)
			facing = new_facing
			look = turned_look
			last_moved_px = 0.0
			animator.update(false, 0.0, delta)
			_apply_frame()
			return
	_turn_ms = 0.0
	var new_look := look_for(dir, look)
	facing = new_facing
	look = new_look
	var before := global_position
	if walking:
		_move(dir * walk_speed * delta)
	last_moved_px = global_position.distance_to(before)
	animator.update(walking, last_moved_px, delta)
	_apply_frame()


func _move(motion: Vector2) -> void:
	var cardinal := is_zero_approx(motion.x) or is_zero_approx(motion.y)
	for i in MAX_SLIDES:
		var col := move_and_collide(motion)
		if col == null:
			return
		var rest := col.get_remainder()
		var n := col.get_normal()
		if absf(n.dot(motion.normalized())) < 0.05 and col.get_travel().length() < 0.01:
			# Flush against an edge parallel to the motion (for example a doorway jamb exactly
			# in line with the footprint). Step off it by more than the safe margin and retry.
			global_position += n * EDGE_STEP_OFF
			motion = rest
			continue
		if cardinal and i == 0 and _corner_assist(motion, col):
			return
		motion = rest.slide(col.get_normal())
		if motion.length_squared() < 0.0001:
			return


## Shifts the body sideways toward a nearby opening when a cardinal move is blocked head-on.
## Probes from a point backed off 1 px from the obstacle, so contact margins do not hide the gap.
func _corner_assist(motion: Vector2, col: KinematicCollision2D) -> bool:
	var fwd := motion.normalized()
	if corner_assist_px <= 0 or col.get_normal().dot(-fwd) < 0.99:
		return false
	var side := Vector2(fwd.y, -fwd.x)
	var back := global_transform.translated(-fwd)
	for d in range(1, corner_assist_px + 1):
		for sgn in [1.0, -1.0]:
			var offset: Vector2 = side * sgn * d
			if test_move(back, offset):
				continue
			if not test_move(back.translated(offset), fwd * 3.0):
				var budget := motion.length() + col.get_travel().length()
				move_and_collide(side * sgn * minf(d, budget))
				return true
	return false


## Facing for an input vector. The dominant axis wins, with hysteresis so near-diagonal
## input does not flicker: the current facing is kept while its axis still carries at least
## FACING_KEEP_RATIO of the other axis (about 30 degrees past the diagonal). Exact diagonals
## (keyboard) keep the current facing; ties from rest pick horizontal.
## Before this, any nonzero component on the current axis kept it, so an analog stick held
## mostly left with a slight upward tilt walked left while facing up.
const FACING_KEEP_RATIO := 0.577  # tan(30 deg)


static func facing_for(dir: Vector2, current: String) -> String:
	if dir == Vector2.ZERO:
		return current
	var ax := absf(dir.x)
	var ay := absf(dir.y)
	var h := "" if is_zero_approx(dir.x) else ("right" if dir.x > 0 else "left")
	var v := "" if is_zero_approx(dir.y) else ("down" if dir.y > 0 else "up")
	if current == h and h != "" and ax >= ay * FACING_KEEP_RATIO:
		return current
	if current == v and v != "" and ay >= ax * FACING_KEEP_RATIO:
		return current
	if h != "" and ax >= ay:
		return h
	return v if v != "" else h


## Eight-way facing for an input vector: the nearest of the eight directions, keeping the
## current one until the input is LOOK_HYSTERESIS_DEG past its sector.
static func look_for(dir: Vector2, current: String) -> String:
	if dir == Vector2.ZERO:
		return current
	var i := LOOKS.find(current)
	if i >= 0:
		var centre := Vector2.RIGHT.rotated(i * PI / 4.0)
		if absf(dir.angle_to(centre)) <= deg_to_rad(22.5 + LOOK_HYSTERESIS_DEG):
			return current
	return LOOKS[wrapi(roundi(dir.angle() / (PI / 4.0)), 0, 8)]


## Turns to face a world position (the dominant axis), without moving.
func face_toward(world_pos: Vector2) -> void:
	var d := world_pos - global_position
	if d.length_squared() < 1.0:
		return
	facing = ("right" if d.x > 0 else "left") if absf(d.x) > absf(d.y) else ("down" if d.y > 0 else "up")
	_apply_frame()


func current_column() -> int:
	return animator.column()


func _apply_frame() -> void:
	if sprite_def == null:
		return
	var anim := "walk" if animator.walking else "idle"
	var f := sprite_def.frame(anim, look, animator.column(), facing)
	var g := sprite_def.grid()
	var c: Vector2i = f["coords"]
	if c.x < g.x and c.y < g.y:
		sprite.frame_coords = c
	sprite.flip_h = f["flip_h"]
	# Mirrored rows keep the anchor: flip around the anchor column, not the frame center.
	sprite.offset.x = -(sprite_def.frame_size.x - sprite_def.anchor.x) if sprite.flip_h else -sprite_def.anchor.x
