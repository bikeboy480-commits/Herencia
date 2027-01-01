## Checks the playtest flags of 2026-12-25 in the running game: walks or talks at each flagged place the way the
## tester did, saves a picture and prints where the feet ended.
##   xvfb-run godot --path game --rendering-driver opengl3 --resolution 2424x1080 --fixed-fps 60 \
##     --script res://../tools/godot/capture_flags_1225.gd -- <out_dir>
extends SceneTree

var out := ""
var scene: Node


func _initialize() -> void:
	_run.call_deferred()


func _open(section: String, spawn: String, hour: float) -> void:
	if scene != null:
		scene.queue_free()
		await process_frame
	PaintedTravel.go("vgb.section." + section, "vgb.screen.%s_01" % section, spawn, 0.4)
	scene = load("res://scenes/painted_square/square_screen.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	await create_timer(0.5).timeout
	scene.clock = fposmod(hour - float(scene.day.get("first_hour", 9.0)), 24.0) / 24.0 * scene.loop_s()


func _at(at: Vector2) -> void:
	scene.player.position = at
	scene.player._apply_frame()
	scene.camera.snap_now()


func _walk(dir: Vector2, seconds: float) -> void:
	for i in int(seconds * 60):
		scene._walk(scene.player, dir, 1.0 / 60)


func _shot(name: String) -> void:
	scene.camera.snap_now()
	await _keep(name)


func _keep(name: String) -> void:
	for i in 25:
		await process_frame
	RenderingServer.render_loop_enabled = true
	for i in 5:
		await process_frame
	root.get_viewport().get_texture().get_image().save_png(out.path_join(name + ".png"))
	# needs --fixed-fps 60; take this out if the game gets GPU particles
	RenderingServer.render_loop_enabled = false
	print(name, " feet ", scene.player.position, " in ", scene.section_id)


func _run() -> void:
	out = Array(OS.get_cmdline_user_args())[0]
	RenderingServer.render_loop_enabled = false
	DirAccess.make_dir_recursive_absolute(out)
	await _open("panaderia", "from_street", 11.0)
	_at(Vector2(59, 188))
	print("225 opens ", scene.talk.start())
	await _keep("225_bakery_till")
	scene.end_talk()
	await _open("grocery", "from_street", 11.0)
	_at(Vector2(236, 200))
	_walk(Vector2.RIGHT, 2.0)
	await _shot("224_grocery_counter")
	await _open("climbing_lane", "from_terrace", 11.0)
	_at(Vector2(476, 400))
	_walk(Vector2.DOWN, 1.0)
	await _shot("229_side_lane")
	await _open("church_terrace", "from_lane", 11.0)
	for i in 200:
		if scene.player.position.y >= 915:
			break
		_walk(Vector2(0, 1), 0.02)
	await _shot("230_beside_basin")
	for i in 200:
		if scene.player.position.y >= 958:
			break
		_walk(Vector2(0, 1), 0.02)
	_walk(Vector2(1, 0), 2.0)
	await _shot("230_on_the_paving")
	await _open("school_court", "from_river_walk", 11.0)
	_at(Vector2(129, 660))
	await _shot("226_river_bank")
	await _open("hillside_lower", "from_riverside_path", 11.0)
	_at(Vector2(140, 620))
	_walk(Vector2.UP, 2.0)
	await _shot("223_firewood")
	# 228: on foot through the new way, there and back
	await _open("church_terrace", "from_market", 11.0)
	await _shot("228_terrace_side")
	for dir: Vector2 in [Vector2.LEFT, Vector2.RIGHT]:
		var from: String = scene.section_id
		for i in 240:
			if current_scene == null or current_scene.section_id != from:
				break
			current_scene._walk(current_scene.player, dir, 1.0 / 60)
			await process_frame
		await create_timer(1.0).timeout
		scene = current_scene
		await _shot("228_from_%s" % from.get_slice(".", 2))
	quit()
