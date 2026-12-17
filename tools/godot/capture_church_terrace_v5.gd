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
	_face(scene, Vector2(206, 600), "up")
	await _shot("03_in_the_garden")
	_face(scene, Vector2(812, 692), "up")
	await _shot("04_stair_out_of_the_atrio")
	_face(scene, Vector2(940, 606), "right")
	await _shot("05_path_winds_east")
	_face(scene, Vector2(1078, 530), "up")
	await _shot("06_first_hairpin")
	_face(scene, Vector2(880, 462), "left")
	await _shot("07_long_stretch_west")
	_face(scene, Vector2(722, 394), "up")
	await _shot("08_second_hairpin")
	_face(scene, Vector2(850, 318), "right")
	await _shot("09_last_curve")
	_face(scene, Vector2(985, 262), "up")
	await _shot("10_mirador")
	quit()
