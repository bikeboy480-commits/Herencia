## Night screenshots of the main street (D-068 step 2): the lamps lit, windows and open doorways
## glowing, walls lit by the lamps that face them. One dusk shot, then night down the street.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_main_street_night.gd -- <out_dir>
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
	PaintedTravel.go("vgb.section.main_street", "vgb.screen.main_street_01", "from_square", 0.4)
	var scene: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	await create_timer(0.4).timeout
	_at(scene, Vector2(346, 230), "down", 19.0)
	await _shot("1_row_a_dusk")
	_at(scene, Vector2(346, 230), "down", 22.0)
	await _shot("2_row_a_night")
	_at(scene, Vector2(346, 460), "down", 22.0)
	await _shot("3_row_b_night")
	_at(scene, Vector2(346, 640), "down", 22.0)
	await _shot("4_row_c_night")
	_at(scene, Vector2(346, 760), "down", 22.0)
	await _shot("5_river_walk_night")
	quit()
