## Screenshots of the grocery exchange (vgb.dlg.shop_tendero) across the long counter (D-069).
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_grocery_talk.gd -- <out_dir>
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
	PaintedTravel.go("vgb.section.grocery", "vgb.screen.grocery_01", "from_street", 0.0)
	scene = load("res://scenes/painted_square/square_screen.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	await create_timer(0.6).timeout
	var talk: PaintedTalk = scene.talk
	talk.settings = UiSettings.new().load_file("")
	talk.panel.hints_enabled = false
	talk.panel.english_help = false
	scene.player.position = scene.keep_out(Vector2(250, 240))
	scene.player.facing = "right"
	scene.player._apply_frame()
	scene.camera.snap_now()
	await _shot("1_at_the_counter")
	scene.interact()
	await _shot("2_tendero_greets")
	talk.panel.advanced.emit()
	await _shot("3_order_prompt")
	talk.toggle_hints()
	await _shot("4_hint_on")
	talk.toggle_hints()
	talk.panel.input.text = "Un refresco, por favor"
	await _shot("5_typed_order")
	talk.panel.submitted.emit("Un refresco, por favor")
	await _shot("6_tendero_serves")
	talk.panel.advanced.emit()
	await _shot("7_small_talk")
	scene.end_talk()
	scene.interact()
	talk.panel.advanced.emit()
	talk.choose_instead()
	await _shot("8_choose_from_list")
	scene.end_talk()
	await _shot("9_back_to_walking")
	quit()
