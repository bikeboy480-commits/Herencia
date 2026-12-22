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


# ---------------------------------------------------------------- conversation framing
const MAP := Rect2i(0, 0, 64 * 32, 40 * 32)


func _frames_clear(anchors: Array[Vector2], c: Vector2i) -> String:
	for a in anchors:
		var s := Vector2i(a.round()) - c + VIEW / 2
		var top := s.y - 60
		var bottom := s.y + 4
		if top < 0 or bottom > 196 - 10 or s.x - 24 < 0 or s.x + 24 > 640:
			return "frame at anchor %s lands at screen %s" % [a, s]
	return ""


func _talk(anchors: Array[Vector2], map: Rect2i) -> Dictionary:
	var preferred := Cam.compute_center(anchors[0], OFF, map, VIEW)
	return Cam.compute_conversation_center(anchors, preferred, map, VIEW)


func test_conversation_lifts_speakers_above_panel() -> String:
	var anchors: Array[Vector2] = [Vector2(1000, 640), Vector2(1032, 640)]
	var f := _talk(anchors, MAP)
	if not f["fits"] or f["out_of_bounds"]:
		return "expected in-bounds fit, got %s" % f
	var r := _frames_clear(anchors, f["center"])
	if r: return r
	# Minimal move: the lower frame bottom sits exactly 10 px above the panel.
	return _eq(f["center"], Vector2i(1000, 638), "center")


func test_conversation_near_bottom_edge_passes_map_edge() -> String:
	var anchors: Array[Vector2] = [Vector2(600, 1240), Vector2(632, 1240)]
	var f := _talk(anchors, MAP)
	if not f["fits"] or not f["out_of_bounds"]:
		return "expected out-of-bounds fallback, got %s" % f
	return _frames_clear(anchors, f["center"])


func test_design_rule_spot_stays_in_bounds() -> String:
	# Level rule: talk spots at least 178 px above the map bottom need no fallback.
	var ok: Array[Vector2] = [Vector2(600, 1280 - 178)]
	var bad: Array[Vector2] = [Vector2(600, 1280 - 177)]
	if _talk(ok, MAP)["out_of_bounds"]:
		return "178 px from the bottom should stay in bounds"
	if not _talk(bad, MAP)["out_of_bounds"]:
		return "177 px from the bottom should need the fallback"
	return ""


func test_small_interior_upper_half_stays_centered() -> String:
	var room := Rect2i(64, 32, 12 * 32, 8 * 32)  # centered at (256, 160)
	var ok: Array[Vector2] = [Vector2(200, 162), Vector2(232, 150)]
	var f := _talk(ok, room)
	var r := _eq(f["center"], Vector2i(256, 160), "centered room")
	if r: return r
	if f["out_of_bounds"]:
		return "upper-half talk spot should keep the room centered"
	var low: Array[Vector2] = [Vector2(200, 272)]
	var g := _talk(low, room)
	if not g["out_of_bounds"]:
		return "low talk spot should shift the room off center"
	return _frames_clear(low, g["center"])


func test_speakers_too_far_apart_report_no_fit() -> String:
	var anchors: Array[Vector2] = [Vector2(500, 500), Vector2(500, 700)]
	return "" if not _talk(anchors, MAP)["fits"] else "200 px apart vertically cannot fit"


func test_conversation_holds_then_resumes() -> String:
	var root := Node2D.new()
	var player := Node2D.new()
	var npc := Node2D.new()
	var cam: Camera2D = Cam.new()
	cam.target = player
	cam.bounds = MAP
	root.add_child(player)
	root.add_child(npc)
	root.add_child(cam)
	tree.root.add_child(root)
	player.global_position = Vector2(1000, 640)
	npc.global_position = Vector2(1032, 640)
	cam.snap_now()
	var f: Dictionary = cam.begin_conversation([player, npc])
	var msg := _eq(Vector2i(cam.global_position), f["center"], "held center")
	player.global_position += Vector2(200, 0)
	cam._process(1.0 / 60.0)
	if not msg:
		msg = _eq(Vector2i(cam.global_position), f["center"], "camera moved while held")
	cam.end_conversation()
	cam._process(1.0 / 60.0)
	if not msg:
		msg = _eq(Vector2i(cam.global_position), Vector2i(1200, 624), "resumed follow")
	root.queue_free()
	return msg


## D-054: a per-speaker frame rectangle (a large map object sprite) replaces the 48x64 frame
## for that speaker; the default rectangle gives the same result as before.
func test_conversation_uses_per_speaker_rects() -> String:
	var anchors: Array[Vector2] = [Vector2(1000, 640), Vector2(1080, 640)]
	var preferred := Cam.compute_center(anchors[0], OFF, MAP, VIEW)
	var plain := Cam.compute_conversation_center(anchors, preferred, MAP, VIEW)
	var same := Cam.compute_conversation_center(anchors, preferred, MAP, VIEW, 196, 10,
		Vector2i(48, 64), Vector2i(24, 60), [null, Rect2i(-24, -60, 48, 64)])
	if plain != same:
		return "default rect changed framing: %s vs %s" % [plain, same]
	var big := Rect2i(-64, -92, 128, 96)
	var f := Cam.compute_conversation_center(anchors, preferred, MAP, VIEW, 196, 10,
		Vector2i(48, 64), Vector2i(24, 60), [null, big])
	if not f["fits"]:
		return "large frame should fit: %s" % f
	var s: Vector2i = Vector2i(anchors[1]) - (f["center"] as Vector2i) + VIEW / 2
	if s.y + big.end.y > 186 or s.y + big.position.y < 0:
		return "large frame lands at screen y %d..%d" % [s.y + big.position.y, s.y + big.end.y]
	var tall := Cam.compute_conversation_center(anchors, preferred, MAP, VIEW, 196, 10,
		Vector2i(48, 64), Vector2i(24, 60), [null, Rect2i(-64, -200, 128, 204)])
	if tall["fits"]:
		return "a frame taller than the space above the panel cannot fit"
	return ""


func test_zoomed_framing_uses_world_view() -> String:
	# A room drawn 4/3 closer sees 480x270 world px: a 336x256 room is centred across, not along.
	var room := Rect2i(0, 0, 336, 300)
	var view := Vector2i(Vector2(VIEW) / (4.0 / 3.0))
	var r := _eq(view, Vector2i(480, 270), "world view")
	if r: return r
	return _eq(Cam.compute_center(Vector2(10, 10), OFF, room, view), Vector2i(168, 135), "zoomed room")


# ---------------------------------------------------------------- views (D-075)
func test_view_zoom_and_center() -> String:
	# A 688x736 church: the whole back wall needs the street's scale, seen from the top edge.
	var room := Rect2i(0, 0, 688, 736)
	var wall := Rect2i(24, 0, 640, 360)
	var r := _eq(Cam.view_zoom(wall, Vector2(640, 360)), 1.0, "zoom")
	if r: return r
	r = _eq(Cam.view_zoom(Rect2i(0, 0, 320, 170), Vector2(808, 360)), 2.0, "small view stays close")
	if r: return r
	r = _eq(Cam.view_center(wall, room, VIEW), Vector2i(344, 180), "center")
	if r: return r
	return _eq(Cam.view_center(wall, room, Vector2i(808, 360)), Vector2i(344, 180), "wide phone center")


func test_view_keeps_hold_just_past_its_area() -> String:
	var list: Array[Dictionary] = [{"area": Rect2(0, 200, 600, 140), "show": Rect2i(0, 0, 640, 360)}]
	var r := _eq(Cam.view_at(list, Vector2(300, 345)), -1, "not yet in")
	if r: return r
	r = _eq(Cam.view_at(list, Vector2(300, 345), 0), 0, "still in")
	if r: return r
	return _eq(Cam.view_at(list, Vector2(300, 355), 0), -1, "left")


func test_view_eases_in_and_out_inside_the_map() -> String:
	var root := Node2D.new()
	var player := Node2D.new()
	var cam: Camera2D = Cam.new()
	cam.target = player
	cam.bounds = Rect2i(0, 0, 688, 736)
	root.add_child(player)
	root.add_child(cam)
	tree.root.add_child(root)
	player.global_position = Vector2(338, 400)
	var list: Array[Dictionary] = [{"area": Rect2(30, 220, 628, 126), "show": Rect2i(24, 0, 640, 360)}]
	cam.set_views(list, 2.0)
	var msg := _eq(cam.zoom.x, 2.0, "following zoom")
	player.global_position = Vector2(338, 330)
	for i in 90:
		cam._process(1.0 / 60.0)
		var top: float = cam.global_position.y - cam.get_viewport_rect().size.y / cam.zoom.y / 2.0
		if not msg and top < -0.51:
			msg = "view passes the map's top at step %d: %s" % [i, top]
	if not msg:
		msg = _eq(cam.zoom.x, 1.0, "view zoom")
	if not msg:
		msg = _eq(int(cam.global_position.y), int(cam.get_viewport_rect().size.y) / 2, "view starts at the wall's top")
	# A conversation is framed from the settled view, and the view is still there afterwards.
	cam.begin_conversation([player])
	cam.end_conversation()
	if not msg:
		msg = _eq(cam.zoom.x, 1.0, "zoom in conversation")
	player.global_position = Vector2(338, 420)
	for i in 90:
		cam._process(1.0 / 60.0)
	if not msg:
		msg = _eq(cam.zoom.x, 2.0, "zoom after leaving")
	if not msg:
		msg = _eq(Vector2i(cam.global_position), cam.desired_center(), "follows again")
	root.queue_free()
	return msg
