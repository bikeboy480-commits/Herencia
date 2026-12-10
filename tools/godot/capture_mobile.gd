## Renders 1x screenshots of the phone interface in the testing village: touch controls,
## touch dialogue at both text sizes, the compact typing view above simulated phone keyboards,
## the menu and the Field Guide. Needs a rendering driver (not --headless):
##   godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_mobile.gd -- <out_dir>
extends SceneTree


func _initialize() -> void:
	_run.call_deferred()


func _shot(out: String, name: String) -> void:
	for i in 3:
		await process_frame
	var img := root.get_viewport().get_texture().get_image()
	img.save_png(out.path_join("%s.png" % name))
	print("captured %s %s" % [name, img.get_size()])


func _talk(scene: Node, character: String) -> void:
	for n in scene.npcs:
		if scene.cast_of[n]["character"] == character:
			scene.player.position = n.position + Vector2(40, 0)
			scene.player.step(Vector2.ZERO, 0.0)
			scene.camera.snap_now()
			scene.toggle_conversation()


func _tap(scene: Node, pos: Vector2) -> void:
	for pressed in [true, false]:
		var ev := InputEventScreenTouch.new()
		ev.position = pos
		ev.pressed = pressed
		scene.route_touch(ev)


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var out := args[0] if args.size() > 0 else "user://captures"
	DirAccess.make_dir_recursive_absolute(out)
	var scene: Node = load("res://scenes/testing_village/movement_test.tscn").instantiate()
	scene.settings_path = ""
	root.add_child(scene)
	await process_frame
	scene.settings.values["touch_controls"] = true
	scene.settings.values["debug"] = false
	scene.apply_settings()
	# Field: stick held toward the upper right, next to the shopkeeper so "Hablar" lights up.
	for n in scene.npcs:
		if scene.cast_of[n]["character"] == "pdp.chr.vendedora":
			scene.player.position = n.position + Vector2(40, 0)
	scene.camera.snap_now()
	var press := InputEventScreenTouch.new()
	press.position = Vector2(80, 290)
	press.pressed = true
	scene.route_touch(press)
	var drag := InputEventScreenDrag.new()
	drag.position = Vector2(98, 278)
	scene.route_touch(drag)
	await _shot(out, "touch_field")
	press.pressed = false
	scene.route_touch(press)
	for large in [false, true]:
		var tag := "large" if large else "normal"
		scene.settings.values["large_text"] = large
		scene.apply_settings()
		_talk(scene, "pdp.chr.guia")
		await _shot(out, "touch_guide_%s" % tag)
		for i in 8:
			if scene.panel.view.get("kind") == "choice" and scene.panel.on_last_page():
				break
			_tap(scene, Vector2(320, 230))
		await _shot(out, "touch_replies_%s" % tag)
		scene.end_conversation()
		_talk(scene, "pdp.chr.vendedora")
		_tap(scene, Vector2(320, 260))
		scene.panel.hints_enabled = true
		scene.panel.input.text = "Buenos dí"
		await _shot(out, "touch_typing_%s" % tag)
		# A keyboard covering the lower 52 % of a 2400x1080 phone.
		scene.panel.fit_above_keyboard(ScreenMetrics.keyboard_top_for(Vector2i(2400, 1080), 560))
		scene.panel.set_process(false)
		await _shot(out, "touch_keyboard_%s" % tag)
		# Pixel 9 (2424x1080, 3x): the keyboard covers about two thirds of the screen.
		scene.panel.fit_above_keyboard(ScreenMetrics.keyboard_top_for(Vector2i(2424, 1080), 720))
		await _shot(out, "touch_keyboard_pixel9_%s" % tag)
		# D-048: a keyboard that leaves no room for the header; Salir and Elegir join Decir.
		var mv: Dictionary = (scene.panel.view as Dictionary).duplicate()
		mv["menu"] = true
		scene.panel.show_view(mv)
		scene.panel.page = scene.panel.pages.size() - 1
		scene.panel.input.text = "Buenos dí"
		scene.panel.fit_above_keyboard(44.0)
		await _shot(out, "touch_keyboard_tall_%s" % tag)
		scene.panel.set_process(true)
		scene.end_conversation()
	scene.open_menu()
	await _shot(out, "menu")
	# Field Guide with every part and illustration of every sample entry unlocked, one part
	# left unseen: the top of the page (plate) and the page scrolled to its text.
	for id in scene.registry.guide_entries:
		var e: Dictionary = scene.registry.guide_entries[id]
		scene.state.apply([{"op": "unlock_guide", "entry": id}])
		for layer in FieldGuide.LAYERS:
			for p in e.get(layer, []):
				scene.state.apply([{"op": "unlock_guide", "entry": id, "part": str(p["id"])}])
		for il in e.get("illustrations", []):
			scene.state.apply([{"op": "unlock_guide", "entry": id, "part": str(il["id"])}])
	scene.open_guide()
	await _shot(out, "field_guide")
	var gs: FieldGuideScreen = scene.guide_screen
	gs.scroll = mini(gs.plate_line + gs.plate_rows() - 3, gs.max_scroll()) if gs.plate != null else gs.max_scroll()
	gs.queue_redraw()
	await _shot(out, "field_guide_scrolled")
	quit()
