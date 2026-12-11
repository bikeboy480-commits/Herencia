## Screenshots of the grey-box benchmark at native scale, after letting the village live for a
## while. Each shot is x,y,seconds: the player's cell and the second of the evening.
##   godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_benchmark.gd -- <out_dir> <x,y,s> ...
extends SceneTree


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := Array(OS.get_cmdline_user_args())
	var out: String = args.pop_front()
	DirAccess.make_dir_recursive_absolute(out)
	var scene: Node = load("res://scenes/benchmark/benchmark.tscn").instantiate()
	scene.settings_path = ""
	scene.saves_root = "user://capture_benchmark_saves"
	root.add_child(scene)
	await process_frame
	scene.settings.values["debug"] = false
	scene.apply_settings()
	for a in args:
		var v: PackedStringArray = (a as String).split(",")
		scene.player.position = GridMapBuilder.feet_of(Vector2i(int(v[0]), int(v[1])))
		while scene.clock < float(v[2]):
			scene.simulate(0.05)
		scene.camera.snap_now()
		for i in 4:
			await process_frame
		root.get_viewport().get_texture().get_image().save_png(out.path_join("b_%s_%s_%s.png" % [v[0], v[1], v[2]]))
	quit()
