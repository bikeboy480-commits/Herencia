## Screenshots of the main village grey-box at native scale (640x360). Each shot is x,y,hour:
## the player's cell and the hour of the day (0 to 1; dusk 0.55, night 0.72). The village lives
## from the start of the day until each shot's hour, so routines are mid-flow.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_village.gd -- <out_dir> <x,y,h> ...
extends SceneTree


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := Array(OS.get_cmdline_user_args())
	var out: String = args.pop_front()
	DirAccess.make_dir_recursive_absolute(out)
	var scene: Node = load("res://scenes/village_greybox/village_greybox.tscn").instantiate()
	scene.settings_path = ""
	scene.saves_root = "user://capture_village_saves"
	scene.rng.seed = 11
	root.add_child(scene)
	await process_frame
	scene.settings.values["debug"] = false
	scene.apply_settings()
	for a in args:
		var v: PackedStringArray = (a as String).split(",")
		scene.player.position = GridMapBuilder.feet_of(Vector2i(int(v[0]), int(v[1])))
		var target: float = float(v[2]) * scene.cycle_s()
		while scene.clock < target:
			scene.simulate(0.05)
		scene.camera.snap_now()
		for i in 4:
			await process_frame
		root.get_viewport().get_texture().get_image().save_png(out.path_join("v_%s_%s_%s.png" % [v[0], v[1], v[2]]))
	quit()
