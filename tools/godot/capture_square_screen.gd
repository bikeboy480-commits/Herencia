## Screenshots of the painted square screen at native scale (640x360). Each shot is x,y,t: the
## player's feet in pixels and the seconds of the day loop (day from 0, night from 50 to 95).
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_square_screen.gd -- <out_dir> <x,y,t> ...
extends SceneTree


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := Array(OS.get_cmdline_user_args())
	var out: String = args.pop_front()
	DirAccess.make_dir_recursive_absolute(out)
	var scene: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
	root.add_child(scene)
	await process_frame
	for a in args:
		var v: PackedStringArray = (a as String).split(",")
		scene.player.position = Vector2(float(v[0]), float(v[1]))
		var target := float(v[2])
		while scene.clock < target:
			scene.live(0.05)
		scene.camera.snap_now()
		for i in 4:
			await process_frame
		root.get_viewport().get_texture().get_image().save_png(out.path_join("sq_%s_%s_%s.png" % [v[0], v[1], v[2]]))
	quit()
