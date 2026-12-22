## The church's altar platform (playtest flag 198): walks the player up the aisle and onto the platform,
## prints where it ends up, and saves shots in front of the altar and beside it.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_church_altar.gd -- <out_dir>
extends SceneTree


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var out: String = Array(OS.get_cmdline_user_args())[0]
	DirAccess.make_dir_recursive_absolute(out)
	PaintedTravel.go("vgb.section.church", "vgb.screen.church_01", "from_square", 0.4)
	var scene: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	await create_timer(0.6).timeout
	while scene.first_look != null:
		await create_timer(0.5).timeout
	scene.player.position = Vector2(338, 330)
	await _walk(scene, "move_up", 3.0)
	print("up the aisle: stops at ", scene.player.position)
	await _shot(scene, out, "altar_front")
	await _walk(scene, "move_left", 1.2)
	await _walk(scene, "move_up", 1.0)
	print("beside the altar: stops at ", scene.player.position)
	await _shot(scene, out, "altar_side")
	await _walk(scene, "move_down", 0.6)
	print("on the steps: ", scene.player.position)
	await _shot(scene, out, "altar_steps")
	quit()


func _walk(_scene: Node, action: String, seconds: float) -> void:
	Input.action_press(action)
	await create_timer(seconds).timeout
	Input.action_release(action)
	await process_frame


func _shot(scene: Node, out: String, name: String) -> void:
	scene.camera.snap_now()
	for i in 3:
		await process_frame
	root.get_viewport().get_texture().get_image().save_png(out.path_join(name + ".png"))
