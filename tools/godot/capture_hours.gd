## Screenshots of store hours (D-070): the café portal by day (open, no sign) and at night (closed
## sign on the arch, shown up close when walking in).
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_hours.gd -- <out_dir>
extends SceneTree


func _initialize() -> void:
	_run.call_deferred()


func _shot(out: String, name: String) -> void:
	for i in 4:
		await process_frame
	root.get_viewport().get_texture().get_image().save_png(out.path_join(name + ".png"))


func _run() -> void:
	var out: String = Array(OS.get_cmdline_user_args())[0]
	DirAccess.make_dir_recursive_absolute(out)
	PaintedTravel.pending = {}
	var s: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
	root.add_child(s)
	current_scene = s
	await create_timer(0.5).timeout
	var e: Dictionary = {}
	for x in s.exits:
		if x["id"] == "to_cafe":
			e = x
	var front: Vector2 = (e["rect"] as Rect2).get_center() + Vector2(0, 26)
	for shot in [["1_day_open", 12.0], ["2_night_closed", 23.0]]:
		s.clock = fposmod(float(shot[1]) - float(s.day.get("first_hour", 9.0)), 24.0) / 24.0 * s.loop_s()
		s.player.position = front
		s.player.facing = "up"
		s.player._apply_frame()
		s.camera.snap_now()
		await create_timer(0.4).timeout
		await _shot(out, shot[0])
	s.player.position = (e["rect"] as Rect2).get_center()
	s.armed = true
	await create_timer(0.3).timeout
	await _shot(out, "3_night_walk_in")
	quit()
