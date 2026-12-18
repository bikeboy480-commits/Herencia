## Screenshots of the climbing lane (vgb.section.climbing_lane): from the terrace's west walk into the lane foot,
## up the stairs, along a side lane behind the corner house (it fades), the top landing, and back down to the terrace.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_climbing_lane.gd -- <out_dir>
extends SceneTree

var out := ""


func _initialize() -> void:
	_run.call_deferred()


func _shot(name: String) -> void:
	for i in 3:
		await process_frame
	root.get_viewport().get_texture().get_image().save_png(out.path_join(name + ".png"))


func _walk_through(at: Vector2) -> void:
	var s: Node = current_scene
	s.player.position = at
	while not s.travelling:
		await process_frame
	while current_scene == s or current_scene == null:
		await process_frame
	await create_timer(0.4).timeout


func _face(s: Node, at: Vector2, facing: String) -> void:
	s.player.position = at
	s.player.facing = facing
	s.player._apply_frame()
	s.camera.snap_now()


func _run() -> void:
	out = Array(OS.get_cmdline_user_args())[0]
	DirAccess.make_dir_recursive_absolute(out)
	PaintedTravel.go("vgb.section.church_terrace", "vgb.screen.church_terrace_01", "from_square", 0.4)
	var scene: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	await create_timer(0.4).timeout
	_face(scene, Vector2(60, 190), "up")
	await _shot("1_terrace_west_walk_top")
	await _walk_through(Vector2(60, 162))
	var lane: Node = current_scene
	lane.camera.snap_now()
	await _shot("2_lane_foot")
	_face(lane, Vector2(700, 800), "up")
	await _shot("3_on_the_stairs")
	_face(lane, Vector2(500, 712), "left")
	await create_timer(0.5).timeout
	await _shot("4_behind_the_corner_house_faded")
	_face(lane, Vector2(300, 700), "left")
	await create_timer(0.5).timeout
	await _shot("5_lower_side_lane")
	_face(lane, Vector2(940, 170), "up")
	await create_timer(0.5).timeout
	await _shot("6_top_landing")
	lane.player.position = Vector2(626, 1070)
	await process_frame
	await _walk_through(Vector2(626, 1084))
	current_scene.camera.snap_now()
	await _shot("7_back_on_the_terrace")
	quit()
