## Screenshots of the painted square screen at native scale (640x360). Each shot is x,y,t: the
## player's feet in pixels and the seconds of the day loop (day from 0, night from 50 to 95). A fourth
## field `read` opens the sign in reach up close (D-058) before the shot.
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
		if v.size() > 3 and v[3] == "read" and scene.reading == null:
			scene.toggle_reading()
		elif scene.reading != null:
			scene.close_reading()
		scene.camera.snap_now()
		for i in 4:
			await process_frame
		root.get_viewport().get_texture().get_image().save_png(out.path_join("sq_%s.png" % "_".join(v)))
	quit()
