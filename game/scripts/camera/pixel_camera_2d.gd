## Bounded, player-following camera with pixel-aligned output.
##
## Contract: docs/art-asset-contract.md section "Viewport and camera".
## - The rendered camera position is always whole pixels.
## - The follow target is rounded before use so the world and the player snap together.
## - Optional smoothing runs on an unrounded internal position; only the rounded value is applied.
## - Bounds smaller than the viewport on an axis are centered on that axis (small interiors).
## - Conversation framing (docs/framing.md): begin_conversation() moves the camera so every
##   speaker's full frame is on screen and clears the dialogue panel, then holds it until
##   end_conversation(). It stays inside the map when it can and passes the edge only when it must.
## - Zoom (rooms): a zoom above 1 makes each world pixel bigger. Framing works in world
##   pixels, so the view and the dialogue panel line are divided by the zoom.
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

@export_group("Conversation framing")
## Top edge of the tallest dialogue panel, in viewport pixels (docs/framing.md).
@export var panel_top: int = 196
## Minimum gap between a speaker's frame bottom and the panel top.
@export var panel_clearance: int = 10
## Character frame size and anchor (docs/art-asset-contract.md).
@export var speaker_frame: Vector2i = Vector2i(48, 64)
@export var speaker_anchor: Vector2i = Vector2i(24, 60)

## Result of the last begin_conversation(): {center, fits, out_of_bounds}.
var last_framing: Dictionary = {}
var _held := false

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


## Frames the given speakers (their global positions are feet anchors) and holds the camera.
## Returns {center: Vector2i, fits: bool, out_of_bounds: bool}. When fits is false the camera
## still holds a best-effort center; the caller must apply a fallback before opening the panel.
func begin_conversation(speakers: Array) -> Dictionary:
	var anchors: Array[Vector2] = []
	var rects: Array = []
	for n in speakers:
		anchors.append((n as Node2D).global_position)
		# Map objects with a sprite (D-054) carry their frame rectangle relative to the anchor.
		rects.append((n as Node2D).get_meta("frame_rect") if (n as Node2D).has_meta("frame_rect") else null)
	var view := world_view()
	var preferred: Vector2i = desired_center() if target else Vector2i(global_position.round())
	last_framing = compute_conversation_center(anchors, preferred, bounds, view,
			floori(panel_top / zoom.y), ceili(panel_clearance / zoom.y), speaker_frame, speaker_anchor, rects)
	_held = true
	_exact = Vector2(last_framing["center"])
	_initialized = true
	global_position = _exact
	return last_framing


## Resumes following the target. Smoothing, if enabled, eases back.
func end_conversation() -> void:
	_held = false


func is_holding() -> bool:
	return _held


func _process(delta: float) -> void:
	if target == null or _held:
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
	return compute_center(target.global_position, follow_offset, bounds, world_view())


## The view's size in world pixels (the viewport divided by the zoom, rounded down).
func world_view() -> Vector2i:
	var v := get_viewport_rect().size / zoom
	return Vector2i(floori(v.x), floori(v.y))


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


## Pure conversation framing rule, shared by runtime and tests.
## Each anchor's frame must lie inside the viewport horizontally, and vertically between the
## viewport top and (panel_top - clearance). Within that window the camera stays as close to
## `preferred` as possible, inside the map if it can be, otherwise past the edge.
static func compute_conversation_center(anchors: Array[Vector2], preferred: Vector2i, map: Rect2i,
		view: Vector2i, panel_top_y: int = 196, clearance: int = 10,
		frame: Vector2i = Vector2i(48, 64), anchor: Vector2i = Vector2i(24, 60), rects: Array = []) -> Dictionary:
	var half := view / 2
	var lo := Vector2i(-2147483647, -2147483647)
	var hi := Vector2i(2147483647, 2147483647)
	for i in anchors.size():
		var p := Vector2i(anchors[i].round())
		# Frame rectangle relative to the anchor: the standard speaker frame, or a per-speaker
		# rectangle (rects[i], a Rect2i) for larger map object sprites (D-054).
		var r := Rect2i(-anchor, frame)
		if i < rects.size() and rects[i] is Rect2i:
			r = rects[i]
		# Screen x of the anchor = p.x - c.x + half.x, which must lie in [-r.left, view.x - r.right].
		lo.x = maxi(lo.x, p.x + half.x - (view.x - r.end.x))
		hi.x = mini(hi.x, p.x + half.x + r.position.x)
		# Screen y must lie in [-r.top, panel_top - clearance - r.bottom].
		lo.y = maxi(lo.y, p.y + half.y - (panel_top_y - clearance - r.end.y))
		hi.y = mini(hi.y, p.y + half.y + r.position.y)
	var fits := lo.x <= hi.x and lo.y <= hi.y
	var out_of_bounds := false
	var c := Vector2i()
	for axis in 2:
		var l: int = lo[axis]
		var h: int = hi[axis]
		if l > h:
			c[axis] = (l + h) / 2
			continue
		var want := clampi(preferred[axis], l, h)
		if map.size != Vector2i.ZERO:
			var b := _bounds_interval(map.position[axis], map.size[axis], view[axis])
			var bl := maxi(l, b.x)
			var bh := mini(h, b.y)
			if bl <= bh:
				want = clampi(preferred[axis], bl, bh)
			else:
				out_of_bounds = true
		c[axis] = want
	return {"center": c, "fits": fits, "out_of_bounds": out_of_bounds}


## Camera centers allowed by the map on one axis, as [min, max].
static func _bounds_interval(start: int, length: int, view: int) -> Vector2i:
	if length <= view:
		var mid := start + length / 2
		return Vector2i(mid, mid)
	var half := view / 2
	return Vector2i(start + half, start + length - half)
