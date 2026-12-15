## A villager who lives by a routine (grey-box trial, docs/village-greybox.md): walks to
## places, works, carries things, talks to others, goes indoors. Runs whether or not the player
## is near. `world` is the scene that owns the map; it answers find_path(), place(), signals,
## speech and the clock (game/scenes/greybox/living_area.gd).
##
## Routines are lists of steps, [name, arguments...]; see OPS in _begin(). The list loops.
## Manners: an actor stops for the player, then walks around; it stops to talk and carries on.
## It is solid only while standing still with the player clear of it, so nobody gets boxed in.
class_name RoutineActor
extends PlayerController

const BODY := Rect2(-10, -10, 20, 10)
const YIELD_PX := 26.0
const YIELD_S := 0.7

var world: Node
var id := ""
## phase name -> steps. `day` is required; other phases replace it when their time comes.
var routines: Dictionary = {}
var phase := "day"
var index := 0
## What the actor is doing, for tests and the debug overlay.
var activity := ""
## Seconds since the actor last changed activity.
var unchanged_s := 0.0
var finished_loops := 0
var indoors := false
var cell := Vector2i.ZERO
var carrying := ""
var talking := false
## A contact the story relies on: never goes indoors and never leaves its frontage.
var required := false

var _path: Array[Vector2i] = []
var _goal := Vector2i(-1, -1)
var _left := 0.0
var _started := false
var _blocked_s := 0.0
var _ghost_s := 0.0
var _bob := 0.0
var _heard := false
var _item: ColorRect


func _init() -> void:
	super()
	controllable = false
	collision_mask = 0
	set_process(false)  # the scene ticks actors, so tests can run hours in seconds
	_item = ColorRect.new()
	_item.name = "Carried"
	_item.size = Vector2(16, 7)
	_item.visible = false
	_item.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_item)


func tick(delta: float) -> void:
	if sprite_def == null:
		return
	unchanged_s += delta
	_ghost_s = maxf(_ghost_s - delta, 0.0)
	if talking:
		step(Vector2.ZERO, delta)
	else:
		_run(delta)
	cell = world.builder.cell_of(position)
	_update_solid()
	_item.visible = carrying != ""
	_item.position = Vector2(-8, -34)
	sprite.position.y = -roundf(absf(sin(_bob)) * 3.0) if _bob > 0.0 else 0.0


func set_phase(p: String) -> void:
	if phase == p or not routines.has(p):
		return
	phase = p
	index = 0
	_started = false
	if indoors:
		_set_indoors(false)


func steps() -> Array:
	return routines.get(phase, routines.get("day", []))


func _run(delta: float) -> void:
	var list := steps()
	if list.is_empty():
		step(Vector2.ZERO, delta)
		return
	var op: Array = list[index]
	if not _started:
		_started = true
		_begin(op)
	if _advance(op, delta):
		_bob = 0.0
		_started = false
		index += 1
		if index >= list.size():
			index = 0
			finished_loops += 1


func _set_activity(a: String) -> void:
	if a != activity:
		unchanged_s = 0.0
	activity = a


## Steps that take no time act here; _advance() returns true for them at once.
func _begin(op: Array) -> void:
	match str(op[0]):
		"go":
			_set_activity("go:%s" % [op[1]])
			walk_to(world.place(op[1]))
		"wait":
			_set_activity("wait")
			_left = float(op[1]) * world.rng.randf_range(0.8, 1.25)
		"work":
			_set_activity("work")
			_left = float(op[1]) * world.rng.randf_range(0.8, 1.25)
		"look":
			face(str(op[1]))
		"carry":
			carrying = str(op[1])
			_item.color = Color(str(op[2])) if op.size() > 2 else Color("#f1d489")
		"say":
			world.say(self, str(op[1]))
		"enter":
			_set_activity("indoors")
			_set_indoors(not required)
			_left = float(op[1]) * world.rng.randf_range(0.8, 1.25)
		"reply":  # only when the last "await" was answered
			if _heard:
				world.say(self, str(op[1]))
		"signal":
			world.send(str(op[1]))
		"await":
			_set_activity("wait:%s" % op[1])
			_left = float(op[2])
			world.clear(str(op[1]))
		"near":
			_set_activity("wait")
			_left = float(op[2])
		"drop":
			world.drop_food(position + Vector2(float(op[1]) * 32.0, float(op[2]) * 32.0))
		"lamp":
			world.light_lamp(int(op[1]))
		"dialogue":
			world.cast_of[self]["dialogue"] = str(op[1])
		"chase":
			_set_activity("chase")
			_left = float(op[2])


func _advance(op: Array, delta: float) -> bool:
	match str(op[0]):
		"go":
			return _walk(delta)
		"wait":
			_left -= delta
			step(Vector2.ZERO, delta)
			return _left <= 0.0
		"work":
			_left -= delta
			_bob += delta * 6.0
			step(Vector2.ZERO, delta)
			return _left <= 0.0
		"enter":
			_left -= delta
			if _left <= 0.0:
				_set_indoors(false)
				return true
			return false
		"await":
			_left -= delta
			step(Vector2.ZERO, delta)
			_heard = world.heard(str(op[1]))
			return _left <= 0.0 or _heard
		"near":
			_left -= delta
			step(Vector2.ZERO, delta)
			return _left <= 0.0 or world.player.position.distance_to(position) < float(op[1])
		"chase":
			_left -= delta
			if _walk(delta) or _path.size() > 14:
				var other: RoutineActor = world.actor(str(op[1]))
				if other != null:
					walk_to(other.cell)
			return _left <= 0.0
	return true


func face(dir: String) -> void:
	if DIR_VECTORS.has(dir):
		facing = dir
		_apply_frame()


func walk_to(to: Vector2i) -> void:
	_goal = to
	_blocked_s = 0.0
	_path = world.find_path(world.builder.cell_of(position), to, false)


## Moves along the path. True on arrival (or when there is no way there).
func _walk(delta: float) -> bool:
	var budget := walk_speed * delta
	if _path.is_empty():
		step(Vector2.ZERO, delta)
		return true
	var feet := GridMapBuilder.feet_of(_path[0])
	if _ghost_s <= 0.0 and _player_ahead(feet):
		_blocked_s += delta
		step(Vector2.ZERO, delta)
		if _blocked_s > YIELD_S:
			_blocked_s = 0.0
			_ghost_s = 2.0  # if there is no way around, squeeze past
			var around: Array[Vector2i] = world.find_path(world.builder.cell_of(position), _goal, true)
			if not around.is_empty():
				_path = around
		return false
	var left := budget
	while left > 0.0 and not _path.is_empty():
		feet = GridMapBuilder.feet_of(_path[0])
		var d := position.distance_to(feet)
		if d <= left:
			left -= d
			_stride(feet)
			_path.pop_front()
		else:
			var dir := (feet - position) / d
			_stride(position + dir * left)
			left = 0.0
	return _path.is_empty()


## Places the actor at `to`, with facing and walk frames as if it had walked there.
func _stride(to: Vector2) -> void:
	var d := to - position
	if d.length_squared() > 0.0001:
		var new_look := look_for(d.normalized(), look)
		facing = facing_for(d.normalized(), facing)
		look = new_look
	last_moved_px = d.length()
	position = to
	animator.update(true, last_moved_px, 0.0)
	_apply_frame()


func _player_ahead(next_feet: Vector2) -> bool:
	var to_player: Vector2 = world.player.position - position
	return to_player.length() < YIELD_PX and to_player.dot(next_feet - position) > 0.0


func _set_indoors(on: bool) -> void:
	indoors = on
	visible = not on


func _update_solid() -> void:
	var clear: bool = not Rect2(position + BODY.position, BODY.size).grow(6.0).intersects(
		Rect2(world.player.position + BODY.position, BODY.size))
	if indoors or animator.walking:
		collision_layer = 0
	elif collision_layer == 0 and clear:
		collision_layer = 2


## State to carry across a visit to another map.
func snapshot() -> Dictionary:
	return {"phase": phase, "index": index, "position": position, "indoors": indoors, "carrying": carrying,
		"activity": activity, "color": _item.color, "left": _left, "started": _started and indoors,
		"dialogue": world.cast_of[self].get("dialogue", "")}


func restore(s: Dictionary) -> void:
	phase = s["phase"]
	index = s["index"]
	activity = s["activity"]
	position = s["position"]
	carrying = s["carrying"]
	_item.color = s["color"]
	_left = s["left"]
	_started = s["started"]
	_set_indoors(s["indoors"])
	world.cast_of[self]["dialogue"] = s["dialogue"]
