## Screenshots of a tester's first minute (docs/playtest-flags.md): the setup steps, the flag
## sheet and the menu rows.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_tester_setup.gd -- <out_dir>
extends SceneTree

const KEY := "user://capture_playtest.cfg"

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
	var scene: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	var fs: FlagSheet = scene.flag_sheet
	fs.flags.online = false
	fs.flags.key_path = KEY
	fs.flags.queue_dir = "user://capture_flags"
	fs.flags.token = ""
	fs.flags.tester = ""
	fs.speech.key_path = "user://capture_voice.cfg"
	scene.talk.speech.key_path = fs.speech.key_path
	scene.talk.settings.path = ""
	await create_timer(1.0).timeout
	fs.open_setup()
	await _shot("1_code")
	fs.use_code("oops")
	await _shot("2_wrong_code")
	fs.use_code(PlaytestFlags.make_code("github_pat_" + "x".repeat(60), "v".repeat(40)))
	fs.note.text = "Ana"
	await _shot("3_name")
	fs._primary()
	await _shot("4_english")
	fs.close()
	fs.open()
	fs.note.text = "The lamp is floating"
	await _shot("5_flag")
	fs.close()
	scene.open_menu()
	await _shot("6_menu")
	DirAccess.remove_absolute(KEY)
	DirAccess.remove_absolute(fs.speech.key_path)
	quit()
