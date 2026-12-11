## Frames of a short clip of the main village grey-box at native scale, for a GIF. The player
## stands at x,y; the village lives until `hour`, then `frames` frames are saved 0.1 s apart.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_village_clip.gd -- <out_dir> <x,y,hour,frames>
extends SceneTree


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := Array(OS.get_cmdline_user_args())
	var out: String = args.pop_front()
	var v: PackedStringArray = (args[0] as String).split(",")
	DirAccess.make_dir_recursive_absolute(out)
	var scene: Node = load("res://scenes/village_greybox/village_greybox.tscn").instantiate()
	scene.settings_path = ""
	scene.saves_root = "user://capture_village_saves"
	scene.rng.seed = 11
	root.add_child(scene)
	scene.set_process(false)
	await process_frame
	scene.player.position = GridMapBuilder.feet_of(Vector2i(int(v[0]), int(v[1])))
	var target: float = float(v[2]) * scene.cycle_s()
	while scene.clock < target:
		scene.simulate(0.05)
	scene.camera.snap_now()
	for i in int(v[3]):
		scene.simulate(0.05)
		scene.simulate(0.05)
		await process_frame
		await process_frame
		root.get_viewport().get_texture().get_image().save_png(out.path_join("f_%03d.png" % i))
	quit()
