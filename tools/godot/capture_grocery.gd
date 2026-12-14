## Screenshots of the main street grocery grey-box (gate 1 plan, D-062). The main street is not in
## the game yet, so the shot opens the room directly (its way out leads to the square for now).
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_grocery.gd -- <out_dir>
extends SceneTree


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var out: String = Array(OS.get_cmdline_user_args())[0]
	DirAccess.make_dir_recursive_absolute(out)
	PaintedTravel.go("vgb.section.grocery", "vgb.screen.grocery_01", "from_street", 0.0)
	var scene: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	await create_timer(0.5).timeout
	for shot in [["1_arrival", Vector2(114, 288), "up"], ["2_at_the_counter", Vector2(150, 200), "right"]]:
		scene.player.position = shot[1]
		scene.player.facing = shot[2]
		scene.player._apply_frame()
		scene.camera.snap_now()
		for i in 3:
			await process_frame
		root.get_viewport().get_texture().get_image().save_png(out.path_join(shot[0] + ".png"))
	quit()
