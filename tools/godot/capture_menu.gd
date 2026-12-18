## The painted village menu button and its settings menu, at a wide phone size with a touch layout.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_menu.gd -- <out_dir>
extends SceneTree

var out := ""


func _initialize() -> void:
	_run.call_deferred()


func _shot(name: String) -> void:
	for i in 3:
		await process_frame
	root.get_viewport().get_texture().get_image().save_png(out.path_join(name + ".png"))


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	out = args[0] if args.size() > 0 else "/tmp"
	PaintedTravel.go("vgb.section.church_terrace", "vgb.screen.church_terrace_01", "from_square", 0.4)
	var s: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
	root.add_child(s)
	current_scene = s
	await create_timer(16.0).timeout
	s.touch.show_controls = true
	s.touch.queue_redraw()
	await _shot("menu_button")
	s.touch.menu_pressed.emit()
	await _shot("menu_open")
	quit()
