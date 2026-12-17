## Screenshots of the café shop exchange (vgb.dlg.shop_barista) at the counter (D-069), with the dialogue help.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_talk.gd -- <out_dir>
extends SceneTree

var scene: Node
var out: String


func _initialize() -> void:
	_run.call_deferred()


func _shot(name: String) -> void:
	for i in 4:
		await process_frame
	root.get_viewport().get_texture().get_image().save_png(out.path_join(name + ".png"))


func _run() -> void:
	out = Array(OS.get_cmdline_user_args())[0]
	DirAccess.make_dir_recursive_absolute(out)
	PaintedTravel.go("vgb.section.cafe", "vgb.screen.cafe_01", "from_portal", 0.0)
	scene = load("res://scenes/painted_square/square_screen.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	await create_timer(0.6).timeout
	var talk: PaintedTalk = scene.talk
	talk.settings = UiSettings.new().load_file("")
	talk.panel.hints_enabled = false
	talk.panel.english_help = false
	scene.player.position = Vector2(110, 170)
	scene.player.facing = "up"
	scene.player._apply_frame()
	scene.camera.snap_now()
	await _shot("1_at_the_counter")
	scene.interact()
	await _shot("2_barista_greets")
	talk.panel.advanced.emit()
	await _shot("3_reply_list")
	talk.panel.chosen.emit(5)
	await _shot("4_order_prompt")
	talk.toggle_hints()
	await _shot("5_hint_on")
	talk.toggle_english()
	await _shot("6_english_on")
	talk.toggle_english()
	talk.panel.input.text = "Quiero un americano, por favor"
	await _shot("7_typed_order")
	talk.panel.submitted.emit("Quiero un americano, por favor")
	await _shot("8_barista_serves")
	talk.panel.advanced.emit()
	await _shot("9_small_talk")
	talk.panel.advanced.emit()
	talk.panel.chosen.emit(0)
	await _shot("10_goodbye")
	scene.end_talk()
	scene.interact()
	talk.panel.advanced.emit()
	talk.panel.chosen.emit(5)
	talk.panel.submitted.emit("zzz")
	await _shot("11_mande")
	scene.end_talk()
	await _shot("12_back_to_walking")
	quit()
