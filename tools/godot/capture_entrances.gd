## Walks through the new entrances: main street's river walk <-> riverside west, market lane stair <-> climbing lane.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_entrances.gd -- <out_dir>
extends SceneTree

var out := ""


func _initialize() -> void:
	_run.call_deferred()


func _shot(name: String) -> void:
	for i in 3:
		await process_frame
	root.get_viewport().get_texture().get_image().save_png(out.path_join(name + ".png"))


func _walk_through(at: Vector2) -> void:
	var s: Node = current_scene
	s.player.position = at
	while not s.travelling:
		await process_frame
	while current_scene == s or current_scene == null:
		await process_frame
	await create_timer(0.4).timeout


func _start(section: String, screen: String, spawn: String) -> void:
	PaintedTravel.go(section, screen, spawn, 0.4)
	var scene: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	await create_timer(0.4).timeout
	scene.camera.snap_now()


func _run() -> void:
	out = Array(OS.get_cmdline_user_args())[0]
	DirAccess.make_dir_recursive_absolute(out)
	await _start("vgb.section.main_street", "vgb.screen.main_street_03", "from_riverside")
	await _shot("1_main_street_river_walk_west_end")
	await _walk_through(Vector2(3, 742))
	await _shot("2_arrived_riverside_west")
	await _walk_through(Vector2(1069, 320))
	await _shot("3_back_on_main_street")
	current_scene.queue_free()
	await process_frame
	await _start("vgb.section.market", "vgb.screen.market_01", "from_lane")
	await _shot("4_market_from_lane")
	await _walk_through(Vector2(840, 3))
	await _shot("5_up_the_lane")
	current_scene.player.position = Vector2(470, 1064)
	await process_frame
	await _walk_through(Vector2(447, 1064))
	await _shot("6_back_down_in_the_market")
	quit()
