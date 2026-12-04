extends RefCounted

const Cam := preload("res://scripts/camera/pixel_camera_2d.gd")
const VIEW := Vector2i(640, 360)
const OFF := Vector2i(0, -16)

var tree: SceneTree


func setup(t: SceneTree) -> void:
	tree = t


func _eq(got, want, what: String) -> String:
	return "" if got == want else "%s: got %s, want %s" % [what, got, want]


func test_unbounded_follows_rounded_target() -> String:
	return _eq(Cam.compute_center(Vector2(100.6, 200.4), OFF, Rect2i(), VIEW), Vector2i(101, 184), "center")


func test_clamps_to_map_edges() -> String:
	var map := Rect2i(0, 0, 64 * 32, 40 * 32)
	var r := _eq(Cam.compute_center(Vector2(10, 10), OFF, map, VIEW), Vector2i(320, 180), "top left")
	if r: return r
	return _eq(Cam.compute_center(Vector2(5000, 5000), OFF, map, VIEW), Vector2i(2048 - 320, 1280 - 180), "bottom right")


func test_partial_tiles_allowed_mid_map() -> String:
	# 360 / 32 = 11.25 rows; the camera stops wherever the player is, not on tile boundaries.
	var map := Rect2i(0, 0, 64 * 32, 40 * 32)
	return _eq(Cam.compute_center(Vector2(517, 611), OFF, map, VIEW), Vector2i(517, 595), "mid map")


func test_small_interior_is_centered() -> String:
	# 12 x 8 tile room, smaller than the viewport on both axes.
	var room := Rect2i(64, 32, 12 * 32, 8 * 32)
	var want := Vector2i(64 + 192, 32 + 128)
	var r := _eq(Cam.compute_center(Vector2(70, 40), OFF, room, VIEW), want, "corner")
	if r: return r
	return _eq(Cam.compute_center(Vector2(400, 250), OFF, room, VIEW), want, "other corner")


func test_centered_on_one_axis_only() -> String:
	# Wide corridor: 40 tiles wide, 6 tall. Scrolls horizontally, centered vertically.
	var room := Rect2i(0, 0, 40 * 32, 6 * 32)
	return _eq(Cam.compute_center(Vector2(700, 10), OFF, room, VIEW), Vector2i(700, 96), "corridor")


func test_runtime_position_is_whole_pixels() -> String:
	var root := Node2D.new()
	var player := Node2D.new()
	var cam: Camera2D = Cam.new()
	cam.target = player
	cam.smoothing_speed = 8.0
	cam.bounds = Rect2i(0, 0, 64 * 32, 40 * 32)
	root.add_child(player)
	root.add_child(cam)
	tree.root.add_child(root)
	player.global_position = Vector2(400.3, 300.7)
	cam.snap_now()
	var msg := ""
	for i in 30:
		player.global_position += Vector2(1.37, 0.61)
		cam._process(1.0 / 60.0)
		var p := cam.global_position
		if p != p.round():
			msg = "subpixel camera position %s at step %d" % [p, i]
			break
	root.queue_free()
	return msg
