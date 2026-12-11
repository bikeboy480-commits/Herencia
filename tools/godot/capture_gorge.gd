## Screenshots of the painted gorge at native scale. Each shot is x,y,seconds,facing.
##   godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_gorge.gd -- <out_dir> <x,y,s,facing> ...
extends SceneTree


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := Array(OS.get_cmdline_user_args())
	var out: String = args.pop_front()
	DirAccess.make_dir_recursive_absolute(out)
	var s: Node = load("res://scenes/benchmark/gorge.tscn").instantiate()
	root.add_child(s)
	await process_frame
	for a in args:
		var v: PackedStringArray = (a as String).split(",")
		while s.clock < float(v[2]):
			s.live(0.05)
		s.player.position = s.nearest_ground(Vector2(float(v[0]), float(v[1]))) if not Geometry2D.is_point_in_polygon(Vector2(float(v[0]), float(v[1])), s.outline) else Vector2(float(v[0]), float(v[1]))
		s.player.facing = v[3]
		s.player.step(Vector2.ZERO, 0.0)
		s.camera.snap_now()
		for i in 5:
			await process_frame
		root.get_viewport().get_texture().get_image().save_png(out.path_join("g_%s.png" % v[2]))
	quit()
