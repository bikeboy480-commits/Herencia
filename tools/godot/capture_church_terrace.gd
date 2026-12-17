## Screenshots of the church terrace (vgb.section.church_terrace): up from the square, the atrio, walking behind the
## stall and the cart, both side stairways, the look-out, into the church and back out, then down to the square.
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
	_face(scene, Vector2(330, 600), "up")
	await _shot("2_atrio")
	_face(scene, Vector2(90, 640), "left")
	await _shot("3_behind_the_flower_stall")
	_face(scene, Vector2(480, 610), "right")
	await _shot("4_behind_the_cart")
	_face(scene, Vector2(60, 300), "up")
	await _shot("5_west_stairs")
	_face(scene, Vector2(640, 330), "up")
	await _shot("6_east_stairs")
	_face(scene, Vector2(560, 200), "left")
	await _shot("7_lookout")
	scene.player.position = Vector2(327, 534)
	await process_frame
	await _walk_through(Vector2(327, 522))
	await create_timer(14.0).timeout  # first entry plays the church's first-look sweep (D-065)
	await _shot("8_into_the_church")
	var s2: Node = current_scene
	s2.player.position = Vector2(338, 715)
	await process_frame
	await _walk_through(Vector2(338, 731))
	await _shot("9_back_out_on_the_atrio")
	var s3: Node = current_scene
	s3.player.position = Vector2(324, 720)
	await process_frame
	await _walk_through(Vector2(324, 733))
	await _shot("10_down_to_the_square")
	quit()
