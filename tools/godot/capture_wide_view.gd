## Wide view screenshots (phone fills a 20:9 screen, no side bars): street, square, terrace,
## a shop, a sign up close and a conversation, at the Pixel 9's size (2424x1080, 3x scale).
## Saves the whole window as the phone shows it, bars included when the view does not fill.
##   xvfb-run -s "-screen 0 2424x1080x24" godot --path game --rendering-driver opengl3 \
##     --script res://../tools/godot/capture_wide_view.gd -- <out_dir> [width height]
extends SceneTree

const SHOTS := [
	# [name, section, screen, spawn, player position in section px or null, what to open]
	["square", "vgb.section.square", "vgb.screen.square_08", "from_main_street", Vector2(1000, 760), ""],
	["square_sign", "vgb.section.square", "vgb.screen.square_01", "start", null, "sign"],
	["panaderia_talk", "vgb.section.panaderia", "vgb.screen.panaderia_01", "from_street", null, "talk"],
	["main_street", "vgb.section.main_street", "vgb.screen.main_street_02", "from_panaderia", null, ""],
	["church_terrace", "vgb.section.church_terrace", "vgb.screen.church_terrace_01", "from_square", Vector2(324, 600), ""],
	["arrival", "vgb.section.arrival", "vgb.screen.arrival_02", "bus_stop", null, ""],
	["panaderia", "vgb.section.panaderia", "vgb.screen.panaderia_01", "from_street", Vector2(144, 196), ""],
]

var screen := Vector2i(2424, 1080)


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := Array(OS.get_cmdline_user_args())
	var out: String = args[0]
	if args.size() >= 3:
		screen = Vector2i(int(args[1]), int(args[2]))
	DirAccess.make_dir_recursive_absolute(out)
	root.size = screen
	await process_frame
	await process_frame
	for shot in SHOTS:
		PaintedTravel.go(shot[1], shot[2], shot[3], 0.0)
		var scene: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
		root.add_child(scene)
		current_scene = scene
		await create_timer(0.6).timeout
		if scene.get("first_look") != null and is_instance_valid(scene.first_look):
			scene.first_look.skip()
			await create_timer(0.6).timeout
		if shot[4] != null:
			scene.player.position = shot[4]
		scene.touch.show_controls = true
		scene.touch.queue_redraw()
		if shot[5] == "sign":
			for sg in scene.signs:
				if sg.read_at != null:
					scene.player.position = sg.position + (sg.read_at as Vector2)
					break
			scene.camera.snap_now()
			scene.toggle_reading()
		elif shot[5] == "talk":
			# The first person who can be talked to from a step away.
			for p in scene.talk.people:
				if scene.talk.is_open():
					break
				if not p["who"].visible:
					continue
				for off in [Vector2(30, 0), Vector2(-30, 0), Vector2(0, 24), Vector2(0, -24)]:
					scene.player.position = p["who"].position + off
					scene.camera.snap_now()
					scene.interact()
					if scene.talk.is_open():
						break
			print("talk open: ", scene.talk.is_open(), " people ", scene.talk.people.size())
		else:
			scene.camera.snap_now()
		await _save(out, shot[0])
		scene.queue_free()
		await process_frame
		await process_frame
	quit()


func _save(out: String, name: String) -> void:
	for i in 4:
		await process_frame
	var img := root.get_texture().get_image()
	if img.get_size() != screen:
		# Viewport stretch hands back the unscaled view: scale it and centre it as the phone does.
		var s := ScreenMetrics.integer_scale(screen)
		img.resize(img.get_width() * s, img.get_height() * s, Image.INTERPOLATE_NEAREST)
		var full := Image.create(screen.x, screen.y, false, img.get_format())
		full.fill(Color.BLACK)
		full.blit_rect(img, Rect2i(Vector2i.ZERO, img.get_size()), (screen - img.get_size()) / 2)
		img = full
	img.save_png(out.path_join(name + ".png"))
	print("captured %s %s" % [name, img.get_size()])
