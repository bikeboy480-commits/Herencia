## Eight-way walk check (D-067): the hero walks a small loop through all eight directions at the
## bus stop; saves every frame so a contact sheet or GIF can be made.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_eight_way.gd -- <out_dir>
extends SceneTree

const DIRS := [Vector2(1, 0), Vector2(1, 1), Vector2(0, 1), Vector2(-1, 1), Vector2(-1, 0), Vector2(-1, -1), Vector2(0, -1), Vector2(1, -1)]
const FRAMES_PER_DIR := 12

var out := ""


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	out = Array(OS.get_cmdline_user_args())[0]
	DirAccess.make_dir_recursive_absolute(out)
	PaintedTravel.go("vgb.section.arrival", "vgb.screen.arrival_02", "bus_stop", 0.4)
	var scene: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	await create_timer(0.4).timeout
	var p: PlayerController = scene.player
	# Drive the real input actions, so the scene's own movement and walk cycle run (calling
	# step() here would be undone by the scene's idle step each frame).
	Engine.max_fps = 30
	p.position = Vector2(900, 212)
	scene.camera.snap_now()
	var n := 0
	for d in DIRS:
		var v := (d as Vector2).normalized()
		_press("move_right", v.x)
		_press("move_left", -v.x)
		_press("move_down", v.y)
		_press("move_up", -v.y)
		for i in FRAMES_PER_DIR:
			await process_frame
			scene.camera.snap_now()
			var img := root.get_viewport().get_texture().get_image()
			var sp := p.get_global_transform_with_canvas().origin
			img.save_png(out.path_join("f%03d_%s_c%d_%d_%d.png" % [n, p.look, p.current_column(), roundi(sp.x), roundi(sp.y)]))
			n += 1
	quit()


func _press(action: String, strength: float) -> void:
	if strength > 0.0:
		Input.action_press(action, strength)
	else:
		Input.action_release(action)
