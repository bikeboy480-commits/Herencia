## Room view screenshots (rooms drawn closer, walls sinking into shade): every room from the door
## and at its exchange spot, at the phone's size (2400x1080, 3x scale), before (street scale, flat
## backdrop) and after. Saves the whole window, bars included, as the phone shows it.
##   xvfb-run -s "-screen 0 2400x1080x24" godot --path game --rendering-driver opengl3 \
##     --script res://../tools/godot/capture_room_view.gd -- <out_dir> [zoom ...]
extends SceneTree

const SCREEN := Vector2i(2400, 1080)
const ROOMS := [
	["panaderia", "from_street", [["door", Vector2(276, 230), "up"], ["island", Vector2(144, 196), "up"]]],
	["farmacia", "from_street", [["door", Vector2(58, 200), "up"], ["counter", Vector2(200, 176), "up"]]],
	["tlapaleria", "from_street", [["door", Vector2(144, 248), "up"], ["counter", Vector2(144, 196), "up"]]],
	["cafe", "from_portal", [["door", Vector2(176, 236), "up"], ["bar", Vector2(110, 190), "up"],
		["patio", Vector2(290, 150), "up"]]],
	["grocery", "from_street", [["door", Vector2(114, 288), "up"], ["counter", Vector2(150, 236), "right"]]],
]


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := Array(OS.get_cmdline_user_args())
	var out: String = args[0]
	var zooms: Array = [1.0, 4.0 / 3.0]
	if args.size() > 1:
		zooms = args.slice(1).map(func(a): return float(a))
	DirAccess.make_dir_recursive_absolute(out)
	root.size = SCREEN
	await process_frame
	for z in zooms:
		var tag := "z%s" % str(snappedf(z, 0.01)).replace(".", "_")
		var scene_class = load("res://scenes/painted_square/square_screen.gd")
		scene_class.indoor_zoom = z
		scene_class.room_fade = Vector4.ZERO if z <= 1.0 else Vector4(22, 22, 22, 10)
		for room in ROOMS:
			var scene := await _open("vgb.section." + room[0], "vgb.screen.%s_01" % room[0], room[1])
			for shot in room[2]:
				await _shot(scene, out, "%s_%s_%s" % [room[0], shot[0], tag], shot[1], shot[2])
			scene.queue_free()
			await process_frame
			await process_frame
	quit()


func _open(section: String, screen: String, spawn: String) -> Node:
	PaintedTravel.go(section, screen, spawn, 0.0)
	var scene: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	await create_timer(0.5).timeout
	return scene


func _shot(scene: Node, out: String, name: String, at: Vector2, facing: String) -> void:
	scene.player.position = at
	scene.player.facing = facing
	scene.player._apply_frame()
	scene.camera.snap_now()
	for i in 3:
		await process_frame
	var img := root.get_texture().get_image()
	if img.get_size() != SCREEN:
		# Viewport stretch hands back the 640x360 view, canvas items stretch the scaled view
		# without the bars: scale it if needed and centre it as the phone does.
		var s := ScreenMetrics.integer_scale(SCREEN)
		if img.get_size() == ScreenMetrics.VIEW:
			img.resize(img.get_width() * s, img.get_height() * s, Image.INTERPOLATE_NEAREST)
		var full := Image.create(SCREEN.x, SCREEN.y, false, img.get_format())
		full.fill(Color.BLACK)
		full.blit_rect(img, Rect2i(Vector2i.ZERO, img.get_size()), (SCREEN - img.get_size()) / 2)
		img = full
	img.save_png(out.path_join(name + ".png"))
