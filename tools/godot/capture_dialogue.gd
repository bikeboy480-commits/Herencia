## Renders 1x screenshots of the dialogue panel in the testing village (framing review).
## Needs a rendering driver (not --headless):
##   godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_dialogue.gd -- <out_dir>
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


func _press(scene: Node, code: Key) -> void:
	var ev := InputEventKey.new()
	ev.physical_keycode = code
	ev.pressed = true
	scene.panel.handle_key(ev)


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var out := args[0] if args.size() > 0 else "user://captures"
	DirAccess.make_dir_recursive_absolute(out)
	var scene: Node = load("res://scenes/testing_village/movement_test.tscn").instantiate()
	root.add_child(scene)
	await process_frame
	scene.hud.visible = false
	_talk(scene, "pdp.chr.guia")
	await _shot(out, "guide_page_1")
	_press(scene, KEY_E)
	await _shot(out, "guide_page_2")
	_press(scene, KEY_E)
	await _shot(out, "guide_replies")
	scene.panel.select(2)
	await _shot(out, "guide_replies_scrolled")
	scene.end_conversation()
	_talk(scene, "pdp.chr.vendedora")
	_press(scene, KEY_E)
	scene.panel.hints_enabled = true
	scene.panel.input.text = "Buenos dí"
	await _shot(out, "shop_typing")
	scene.end_conversation()
	_talk(scene, "pdp.chr.criatura_a")
	_press(scene, KEY_E)
	await _shot(out, "bridge_menu")
	scene.panel.chosen.emit(0)
	await _shot(out, "bridge_observation")
	scene.end_conversation()
	# English meaning help (D-052): keyboard layout, then touch, then large text.
	scene.panel.english_help = true
	_talk(scene, "pdp.chr.guia")
	await _shot(out, "english_guide_line")
	while not scene.panel.on_last_page():
		_press(scene, KEY_E)
	await _shot(out, "english_guide_replies")
	scene.end_conversation()
	scene.panel.touch_mode = true
	_talk(scene, "pdp.chr.vendedora")
	await _shot(out, "english_shop_line_touch")
	_press(scene, KEY_E)
	scene.panel.input.text = "Buenos dí"
	await _shot(out, "english_shop_typing_touch")
	scene.end_conversation()
	scene.panel.set_large_text(true)
	_talk(scene, "pdp.chr.vendedora")
	await _shot(out, "english_shop_line_large")
	scene.end_conversation()
	_talk(scene, "pdp.chr.criatura_a")
	await _shot(out, "english_bridge_intro")
	quit()
