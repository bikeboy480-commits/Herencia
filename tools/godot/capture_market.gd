## Screenshots of the small market (vgb.section.market): the atrio walk-in, the hall arcade, the stalls,
## the west steps and the lane foot, then the plaza at dusk and night.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_market.gd -- <out_dir>
extends SceneTree

var out := ""


func _initialize() -> void:
	_run.call_deferred()


func _shot(name: String) -> void:
	for i in 3:
		await process_frame
	root.get_viewport().get_texture().get_image().save_png(out.path_join(name + ".png"))


func _at(s: Node, at: Vector2, facing: String, hour: float) -> void:
	s.clock = fposmod(hour - float(s.day.get("first_hour", 9.0)), 24.0) / 24.0 * s.loop_s()
	s.player.position = at
	s.player.facing = facing
	s.player._apply_frame()
	s.camera.snap_now()


func _run() -> void:
	out = Array(OS.get_cmdline_user_args())[0]
	DirAccess.make_dir_recursive_absolute(out)
	PaintedTravel.go("vgb.section.market", "vgb.screen.market_01", "from_atrio", 0.4)
	var scene: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	await create_timer(0.4).timeout
	_at(scene, Vector2(868, 287), "left", 11.0)
	await _shot("1_from_the_atrio")
	_at(scene, Vector2(450, 260), "up", 11.0)
	await _shot("2_hall_arcade")
	_at(scene, Vector2(450, 360), "down", 11.0)
	await _shot("3_stalls")
	_at(scene, Vector2(200, 170), "up", 11.0)
	await _shot("4_west_steps")
	_at(scene, Vector2(770, 248), "up", 11.0)
	await _shot("5_lane_foot")
	_at(scene, Vector2(450, 300), "down", 19.0)
	await _shot("6_plaza_dusk")
	_at(scene, Vector2(450, 300), "down", 22.0)
	await _shot("7_plaza_night")
	quit()
