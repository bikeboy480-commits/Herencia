## Screenshots of the arrival area (vgb.section.arrival, screens 1-3): getting off at the bus stop, the
## fonda, the tiendita, walking behind the jacaranda, the farm and milpa, under the welcome arch, the pasture, and the
## test link up the main street mouth into the square.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_arrival.gd -- <out_dir>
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
	PaintedTravel.go("vgb.section.arrival", "vgb.screen.arrival_02", "bus_stop", 0.4)
	var scene: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	await create_timer(0.4).timeout
	scene.camera.snap_now()
	await _shot("1_bus_stop")
	_face(scene, Vector2(1100, 272), "up")
	await _shot("2_fonda")
	_face(scene, Vector2(520, 196), "up")
	await _shot("3_tiendita")
	_face(scene, Vector2(606, 150), "left")
	await _shot("4_behind_jacaranda")
	_face(scene, Vector2(200, 180), "down")
	await _shot("5_farm_and_milpa")
	_face(scene, Vector2(345, 428), "down")
	await _shot("6_under_the_arch")
	_face(scene, Vector2(470, 470), "down")
	await _shot("7_orchard_gate")
	_face(scene, Vector2(1016, 560), "down")
	await _shot("9_pasture_track")
	_face(scene, Vector2(1240, 592), "up")
	await _shot("10_behind_the_shed")
	_face(scene, Vector2(1016, 470), "down")
	await create_timer(1.0).timeout
	await _shot("11_goats_grazing")
	await create_timer(12.0).timeout
	await _shot("12_goats_later")
	scene.player.position = Vector2(346, 24)
	await process_frame
	await _walk_through(Vector2(346, 2))
	await _shot("8_into_the_square")
	quit()
