## Screenshots of the grotto (vgb.section.grotto): in at the gate, the shrine, the half-open grille, the passage, the
## cave mouth and the yard behind the apse, then the shrine and the cave mouth at night.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_grotto.gd -- <out_dir>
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
	PaintedTravel.go("vgb.section.grotto", "vgb.screen.grotto_01", "from_terrace", 0.4)
	var scene: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	await create_timer(0.4).timeout
	_at(scene, Vector2(200, 752), "up", 11.0)
	await _shot("1_gate")
	_at(scene, Vector2(150, 660), "up", 11.0)
	await _shot("2_shrine")
	_at(scene, Vector2(186, 566), "up", 11.0)
	await _shot("3_grille")
	_at(scene, Vector2(202, 447), "up", 11.0)
	await _shot("4_passage")
	_at(scene, Vector2(259, 356), "up", 11.0)
	await _shot("5_cave_mouth")
	_at(scene, Vector2(318, 370), "right", 11.0)
	await _shot("6_behind_the_apse")
	_at(scene, Vector2(150, 660), "up", 22.0)
	await _shot("7_shrine_night")
	_at(scene, Vector2(259, 356), "up", 22.0)
	await _shot("8_cave_night")
	quit()
