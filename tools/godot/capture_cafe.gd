## Screenshots of the portal café grey-box (gate 1 plan, D-062): the portal from the square, the
## café on arrival, at the bar, the staff door's sign read up close, and the square on the way out.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_cafe.gd -- <out_dir>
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
	PaintedTravel.pending = {}
	var scene: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	await process_frame
	_face(scene, Vector2(1690, 476), "up")
	await _shot("1_portal")
	await _walk_through(Vector2(1690, 464))
	await _shot("2_cafe_arrival")
	_face(current_scene, Vector2(150, 176), "up")
	await _shot("3_at_the_bar")
	_face(current_scene, Vector2(55, 172), "up")
	current_scene.toggle_reading()
	await _shot("4_staff_sign")
	current_scene.close_reading()
	current_scene.player.position = Vector2(176, 250)
	await process_frame
	await _walk_through(Vector2(176, 266))
	await _shot("5_back_in_portal")
	quit()
