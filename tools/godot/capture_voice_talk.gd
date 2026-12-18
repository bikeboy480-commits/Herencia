## Screenshots of listening and speaking at the café counter (phone buttons): the walk-up
## Hablar / Escribir buttons, voiced line with Oír / Lento, the order prompt with the hold-to-talk
## mic, listening (mic held), a heard reply matched, and the typing alternative.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_voice_talk.gd -- <out_dir>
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
	talk.panel.touch_mode = true
	talk.panel.hints_enabled = false
	talk.panel.english_help = false
	scene.player.position = Vector2(110, 170)
	scene.player.facing = "up"
	scene.player._apply_frame()
	scene.camera.snap_now()
	scene.touch.show_controls = true
	await _shot("0_walk_up_buttons")
	scene.interact()
	await _shot("1_voiced_greeting")
	talk.panel.advanced.emit()
	await _shot("2_order_prompt_mic")
	talk.panel.listening = true
	await _shot("3_listening")
	talk.panel.listening = false
	talk._on_heard("quiero un americano por favor", 0.98)
	await _shot("4_heard_and_served")
	for i in 6:
		if talk.runner.view.get("kind") == "choice":
			break
		talk.panel.advanced.emit()
	await _shot("4b_reply_list_with_mic")
	scene.end_talk()
	scene.interact(true)
	talk.panel.advanced.emit()
	talk.panel.input.release_focus()
	await _shot("5_typing_instead")
	quit()
