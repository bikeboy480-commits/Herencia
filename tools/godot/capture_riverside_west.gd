## Screenshots of riverside west (vgb.section.riverside_west): the east end where main street's river walk will join,
## both callejones, the hangout by the sabino and the steps to the water, then the hangout at dusk and night.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_riverside_west.gd -- <out_dir>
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
	PaintedTravel.go("vgb.section.riverside_west", "vgb.screen.riverside_west_01", "from_main_street", 0.4)
	var scene: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	await create_timer(0.4).timeout
	_at(scene, Vector2(1052, 334), "left", 11.0)
	await _shot("1_east_end")
	_at(scene, Vector2(808, 200), "up", 11.0)
	await _shot("2_callejon_1")
	_at(scene, Vector2(226, 240), "up", 11.0)
	await _shot("3_callejon_2")
	_at(scene, Vector2(560, 360), "down", 11.0)
	await _shot("4_hangout")
	_at(scene, Vector2(654, 470), "down", 11.0)
	await _shot("5_steps_to_the_water")
	_at(scene, Vector2(560, 360), "down", 19.0)
	await _shot("6_hangout_dusk")
	_at(scene, Vector2(560, 360), "down", 22.0)
	await _shot("7_hangout_night")
	quit()
