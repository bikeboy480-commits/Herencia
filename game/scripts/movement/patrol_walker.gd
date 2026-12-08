## A non-controllable character that walks a fixed square loop (right, down, left, up) and
## pauses at each corner, so every facing and the walk cycle can be seen. Used by the art
## review build to show sprites at game scale (D-027). Walks through walls and characters.
class_name PatrolWalker
extends PlayerController

const ROUTE := [Vector2.RIGHT, Vector2.DOWN, Vector2.LEFT, Vector2.UP]

## Length of each side of the loop, in pixels.
var side_px := 64.0
## Pause at each corner, in seconds.
var pause_s := 0.8
var _leg := 0
var _walked := 0.0
var _paused := 0.0


func _init() -> void:
	super()
	controllable = false
	collision_layer = 2
	collision_mask = 0


func _process(delta: float) -> void:
	if sprite_def == null:
		return
	tick(delta)


## Advances the loop by `delta` seconds.
func tick(delta: float) -> void:
	if _paused > 0.0:
		_paused -= delta
		step(Vector2.ZERO, delta)
		return
	var before := global_position
	step(ROUTE[_leg], delta)
	_walked += global_position.distance_to(before)
	if _walked >= side_px:
		_walked = 0.0
		_leg = (_leg + 1) % ROUTE.size()
		_paused = pause_s


## The current leg of the loop (index into ROUTE).
func leg() -> int:
	return _leg
