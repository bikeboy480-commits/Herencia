## Screenshots of main street shop hours (D-070): each shop door at noon, early evening, late
## evening and night, so shutters, closed cards and the lit farmacia cross can be checked.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_shop_hours.gd -- <out_dir>
extends SceneTree

const DOORS := [
	["panaderia", "vgb.screen.main_street_02", "from_panaderia"],
	["tlapaleria", "vgb.screen.main_street_02", "from_tlapaleria"],
	["farmacia", "vgb.screen.main_street_01", "from_farmacia"],
]
const HOURS := [12.0, 19.5, 21.5, 2.0]


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var out: String = Array(OS.get_cmdline_user_args())[0]
	DirAccess.make_dir_recursive_absolute(out)
	for d in DOORS:
		PaintedTravel.go("vgb.section.main_street", d[1], d[2], 0.0)
		var scene: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
		root.add_child(scene)
		current_scene = scene
		await create_timer(0.5).timeout
		var at: Vector2 = scene.player.position + Vector2(0, 14)
		for h in HOURS:
			var first := float(scene.day.get("first_hour", 9.0))
			scene.clock = fposmod(h - first, 24.0) / 24.0 * scene.loop_s()
			scene._update_hours()
			await create_timer(0.2).timeout
			scene.player.position = at
			scene.player.facing = "up"
			scene.player._apply_frame()
			scene.camera.snap_now()
			for i in 3:
				await process_frame
			var name := "%s_%05.2f" % [d[0], h]
			root.get_viewport().get_texture().get_image().save_png(out.path_join(name.replace(".", "h") + ".png"))
			var vp: Vector2 = root.get_viewport().get_canvas_transform() * scene.player.position
			print("AT %s %d %d" % [d[0], int(vp.x), int(vp.y)])
		scene.queue_free()
		await process_frame
	quit()
