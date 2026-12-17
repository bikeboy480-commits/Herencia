## Screenshots of the v5 church terrace grey-box (garden west, switchback east) at the game camera.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_church_terrace_v5.gd -- <out_dir>
extends SceneTree

var out := ""


func _initialize() -> void:
	_run.call_deferred()


func _shot(name: String) -> void:
	for i in 3:
		await process_frame
	root.get_viewport().get_texture().get_image().save_png(out.path_join(name + ".png"))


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
	await _shot("01_up_from_the_square")
	_face(scene, Vector2(216, 708), "up")
	await _shot("02_garden_gate")
	_face(scene, Vector2(110, 520), "left")
	await _shot("03_in_the_garden")
	_face(scene, Vector2(812, 690), "up")
	await _shot("04_stair_out_of_the_atrio")
	_face(scene, Vector2(950, 600), "right")
	await _shot("05_ramp_east")
	_face(scene, Vector2(1030, 470), "left")
	await _shot("06_jacaranda_landing")
	_face(scene, Vector2(820, 460), "left")
	await _shot("07_long_ramp_west")
	_face(scene, Vector2(726, 400), "up")
	await _shot("08_stair_by_the_dome")
	_face(scene, Vector2(800, 320), "right")
	await _shot("09_last_ramp")
	_face(scene, Vector2(980, 260), "up")
	await _shot("10_mirador")
	quit()
