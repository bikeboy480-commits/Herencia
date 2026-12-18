## Screenshots of the main street (vgb.section.main_street, screens 1-3): in from the square, down the street past
## rows A and B, walking behind a house, the river walk and bridge, then the links out to the arrival area and back
## up into the square.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_main_street.gd -- <out_dir>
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
	PaintedTravel.go("vgb.section.main_street", "vgb.screen.main_street_01", "from_square", 0.4)
	var scene: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	await create_timer(0.4).timeout
	scene.camera.snap_now()
	await _shot("1_in_from_the_square")
	_face(scene, Vector2(602, 230), "down")
	await _shot("2_row_a")
	_face(scene, Vector2(456, 318), "left")
	await _shot("3_lane_behind_row_a")
	_face(scene, Vector2(602, 460), "down")
	await _shot("4_row_b")
	_face(scene, Vector2(856, 470), "up")
	await _shot("5_behind_estetica")
	_face(scene, Vector2(602, 640), "down")
	await _shot("6_row_c_and_garden")
	_face(scene, Vector2(602, 740), "down")
	await _shot("7_river_walk")
	_face(scene, Vector2(602, 900), "down")
	await _shot("8_on_the_bridge")
	# the wings (2026-12-18): side streets carry on past the old edge
	for w in [["w1_top_band_west", Vector2(80, 70), "left"], ["w2_street_1_west", Vector2(90, 338), "left"],
			["w3_street_2_west", Vector2(90, 556), "left"], ["w4_street_1_east", Vector2(1110, 338), "right"],
			["w5_street_2_east", Vector2(1110, 556), "right"], ["w6_river_walk_east", Vector2(1110, 740), "right"]]:
		_face(scene, w[1], w[2])
		await _shot(w[0])
	scene.player.position = Vector2(602, 1070)
	await process_frame
	await _walk_through(Vector2(602, 1087))
	await _shot("9_into_arrival")
	var s2: Node = current_scene
	s2.player.position = Vector2(346, 24)
	await process_frame
	await _walk_through(Vector2(346, 2))
	await _shot("10_back_on_main_street")
	var s3: Node = current_scene
	s3.player.position = Vector2(602, 20)
	await process_frame
	await _walk_through(Vector2(602, 1))
	await _shot("11_into_the_square")
	quit()
