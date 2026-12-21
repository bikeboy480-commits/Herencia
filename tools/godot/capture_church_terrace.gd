## Screenshots of the church terrace v8 (vgb.section.church_terrace): up from the square, the atrio, the grotto gate,
## the lane foot, the east climb, the look-out, the parish garden, through the grotto gate and up the lane.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_church_terrace.gd -- <out_dir>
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
	scene.camera.snap_now()
	await _shot("1_up_from_the_square")
	for shot in [["2_atrio", Vector2(435, 900), "up"], ["3_grotto_gate", Vector2(203, 832), "up"],
			["4_lane_foot", Vector2(40, 880), "up"], ["5_behind_the_stall", Vector2(130, 940), "left"],
			["6_climb_low", Vector2(820, 830), "up"], ["7_climb_mid", Vector2(800, 600), "up"],
			["8_lookout", Vector2(960, 430), "up"], ["9_parish_gate", Vector2(660, 330), "up"],
			["10_parish_garden", Vector2(520, 240), "up"]]:
		_face(scene, shot[1], shot[2])
		await _shot(shot[0])
	scene.player.position = Vector2(203, 840)
	await process_frame
	await _walk_through(Vector2(203, 805))
	await _shot("11_into_the_grotto")
	PaintedTravel.go("vgb.section.church_terrace", "vgb.screen.church_terrace_01", "from_lane", 0.4)
	var t: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
	current_scene.queue_free()
	root.add_child(t)
	current_scene = t
	await create_timer(0.4).timeout
	t.camera.snap_now()
	await _shot("12_back_from_the_lane")
	t.player.position = Vector2(22, 820)
	await process_frame
	await _walk_through(Vector2(22, 803))
	await _shot("13_up_into_the_lane")
	quit()
