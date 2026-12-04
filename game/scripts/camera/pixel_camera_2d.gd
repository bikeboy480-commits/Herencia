## Bounded, player-following camera with pixel-aligned output.
##
## Contract: docs/art-asset-contract.md section "Viewport and camera".
## - The rendered camera position is always whole pixels.
## - The follow target is rounded before use so the world and the player snap together.
## - Optional smoothing runs on an unrounded internal position; only the rounded value is applied.
## - Bounds smaller than the viewport on an axis are centered on that axis (small interiors).
## Built-in Camera2D smoothing and limits stay off; this script owns both.
class_name PixelCamera2D
extends Camera2D

## Node to follow. Usually the player. Its global_position is the feet anchor.
@export var target: Node2D
## Offset from the target anchor to the framing point, in pixels. Negative y frames the body, not the feet.
@export var follow_offset: Vector2i = Vector2i(0, -16)
## World-space map rectangle in pixels. Zero size means unbounded.
@export var bounds: Rect2i = Rect2i()
## Exponential smoothing rate per second. 0 disables smoothing (default).
@export_range(0.0, 60.0, 0.5) var smoothing_speed: float = 0.0

var _exact: Vector2 = Vector2.ZERO
var _initialized := false


func _ready() -> void:
	position_smoothing_enabled = false
	limit_enabled = false
	anchor_mode = Camera2D.ANCHOR_MODE_DRAG_CENTER
	snap_now()


## Jump to the target with no smoothing. Call after teleports and room changes.
func snap_now() -> void:
	if target == null:
		return
	_exact = Vector2(desired_center())
	_initialized = true
	global_position = Vector2(_exact.round())


func _process(delta: float) -> void:
	if target == null:
		return
	if not _initialized:
		snap_now()
		return
	var want := Vector2(desired_center())
	if smoothing_speed <= 0.0:
		_exact = want
	else:
		_exact = _exact.lerp(want, 1.0 - exp(-smoothing_speed * delta))
		if _exact.distance_squared_to(want) < 0.25:
			_exact = want
	global_position = Vector2(_exact.round())


func desired_center() -> Vector2i:
	var view := Vector2i(get_viewport_rect().size)
	return compute_center(target.global_position, follow_offset, bounds, view)


## Pure framing rule, shared by runtime and tests.
static func compute_center(target_pos: Vector2, offset: Vector2i, map: Rect2i, view: Vector2i) -> Vector2i:
	var p := Vector2i(target_pos.round()) + offset
	if map.size == Vector2i.ZERO:
		return p
	return Vector2i(_axis(p.x, map.position.x, map.size.x, view.x), _axis(p.y, map.position.y, map.size.y, view.y))


static func _axis(value: int, start: int, length: int, view: int) -> int:
	if length <= view:
		# Small room: center it. Odd leftovers put the extra pixel on the right or bottom.
		return start + length / 2
	var half := view / 2
	return clampi(value, start + half, start + length - half)
