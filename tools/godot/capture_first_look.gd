## Screenshots of a first-look shot (D-065) at native scale (640x360): walking from the square into
## the test shop plays the grey-box shot; frames at the fade-in, mid pan, end of pan, the blend, and
## the room after it. A second visit shows no shot.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_first_look.gd -- <out_dir>
extends SceneTree

var out := ""


func _initialize() -> void:
	_run.call_deferred()


func _shot(name: String) -> void:
	await process_frame
	root.get_viewport().get_texture().get_image().save_png(out.path_join(name + ".png"))


func _wait_for_new_scene(old: Node) -> void:
	while current_scene == old or current_scene == null:
		await process_frame


func _run() -> void:
	out = Array(OS.get_cmdline_user_args())[0]
	DirAccess.make_dir_recursive_absolute(out)
	FirstLook.reset_seen()
	PaintedTravel.pending = {}
	var scene: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	for i in 3:
		await process_frame   # the exits arm once the feet have been clear of them
	scene.player.position = Vector2(1313, 237)
	await _wait_for_new_scene(scene)
	var shop: Node = current_scene
	await process_frame
	var shot: FirstLook = shop.first_look
	if shot == null:
		push_error("no first look on arrival")
		quit(1)
		return
	shot.set_process(false)
	var t := 0.0
	for mark in [[0.3, "1_fade_in"], [1.5, "2_pan_ceiling"], [4.2, "3_pan_down"], [6.5, "4_end_of_pan"],
			[7.0, "5_blend"], [8.0, "6_room"]]:
		while t < float(mark[0]) and is_instance_valid(shot):
			shot.step(1.0 / 60.0)
			t += 1.0 / 60.0
		await _shot(str(mark[1]))
	quit()
