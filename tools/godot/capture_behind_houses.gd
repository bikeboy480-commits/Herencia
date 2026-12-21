## Pictures of the player walking behind houses and stalls: they show faintly, the house stays solid.
## Saves behind_<n>.png (day, then the same spots at night).
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_behind_houses.gd -- <out_dir>
extends SceneTree

## [section, feet, share of the day (0.3 day, 0.8 night)]
const SHOTS := [["main_street", Vector2(860, 395), 0.3], ["main_street", Vector2(330, 385), 0.3],
	["arrival", Vector2(500, 90), 0.3], ["church_terrace", Vector2(200, 900), 0.3],
	["main_street", Vector2(860, 395), 0.8], ["main_street", Vector2(600, 500), 0.3]]


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var out: String = Array(OS.get_cmdline_user_args())[0]
	DirAccess.make_dir_recursive_absolute(out)
	for n in SHOTS.size():
		var shot: Array = SHOTS[n]
		PaintedTravel.go("vgb.section." + shot[0], "", "", 0.3)
		var t0 := Time.get_ticks_msec()
		var s: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
		root.add_child(s)
		current_scene = s
		s.set_process(false)
		print(shot[0], " loaded in ", Time.get_ticks_msec() - t0, " ms")
		s.clock = float(shot[2]) * s.loop_s()
		s.player.position = shot[1]
		s.camera.snap_now()
		for i in 20:
			s._process(0.03)
			await process_frame
		root.get_viewport().get_texture().get_image().save_png(out.path_join("behind_%d.png" % n))
		print("covered ", s.covered(s.player.position), " at ", s.player.position)
		s.queue_free()
		await process_frame
	quit()
