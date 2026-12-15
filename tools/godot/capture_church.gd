## Screenshots of the church interior (vgb.section.church): the church steps on the square, the
## first-look ceiling sweep and the room on arrival, the aisle, the altar end, walking behind the pulpit and the arcade, the font,
## and back out on the steps.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_church.gd -- <out_dir>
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
	FirstLook.reset_seen()
	PaintedTravel.pending = {}
	var scene: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	await process_frame
	_face(scene, Vector2(988, 252), "up")
	await _shot("1_church_steps")
	await _walk_through(Vector2(988, 239))
	var shot: FirstLook = current_scene.first_look
	if shot == null:
		push_error("no first look on arriving in the church")
		quit(1)
		return
	shot.set_process(false)
	var t := 0.0
	for mark in [[1.0, "2a_first_look_vault"], [5.0, "2b_first_look_dome"], [9.0, "2c_first_look_retablo"],
			[13.5, "2_church_arrival"]]:
		while t < float(mark[0]) and is_instance_valid(shot):
			shot.step(1.0 / 60.0)
			t += 1.0 / 60.0
		await _shot(str(mark[1]))
	_face(current_scene, Vector2(344, 470), "up")
	await _shot("3_aisle")
	_face(current_scene, Vector2(300, 320), "up")
	await _shot("4_altar_end")
	_face(current_scene, Vector2(505, 404), "left")
	await _shot("5_behind_pulpit")
	_face(current_scene, Vector2(116, 440), "down")
	await _shot("6_west_aisle")
	_face(current_scene, Vector2(104, 630), "down")
	await _shot("7_font")
	current_scene.player.position = Vector2(338, 700)
	await process_frame
	await _walk_through(Vector2(338, 730))
	await _shot("8_back_on_the_steps")
	quit()
