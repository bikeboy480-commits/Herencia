## Screenshots of the main street grocery (gate 1 grey-box, gate 2 painting; D-062). The main street is not in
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
	var shots := [
		["1_arrival", Vector2(176, 416), "up"],
		["2_at_the_counter", Vector2(232, 260), "right"],
		["3_produce_aisle", Vector2(62, 230), "left"],
		["4_shopkeeper_side", Vector2(282, 400), "up"],
		["5_back_by_the_fridge", Vector2(150, 175), "up"],
	]
	for shot in shots:
		await _shot(scene, out, shot[0], shot[1], shot[2])
	# Night: move the clock to the darkest point of the day and let the lights settle.
	var best := 0.0
	for i in 200:
		var t: float = scene.loop_s() * i / 200.0
		if scene.darkness(t) > scene.darkness(best):
			best = t
	scene.clock = best
	await create_timer(0.3).timeout
	await _shot(scene, out, "6_night", Vector2(232, 260), "up")
	quit()


func _shot(scene: Node, out: String, name: String, at: Vector2, facing: String) -> void:
	scene.player.position = at
	scene.player.facing = facing
	scene.player._apply_frame()
	scene.camera.snap_now()
	for i in 3:
		await process_frame
	root.get_viewport().get_texture().get_image().save_png(out.path_join(name + ".png"))
