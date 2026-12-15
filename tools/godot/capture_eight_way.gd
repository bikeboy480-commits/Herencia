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
	p.controllable = false
	p.position = Vector2(900, 212)
	scene.camera.snap_now()
	var n := 0
	for d in DIRS:
		for i in FRAMES_PER_DIR:
			p.step((d as Vector2).normalized(), 1.0 / 30.0)
			scene.camera.snap_now()
			await process_frame
			var img := root.get_viewport().get_texture().get_image()
			var sp := p.get_global_transform_with_canvas().origin
			img.save_png(out.path_join("f%03d_%s_%d_%d.png" % [n, p.look, roundi(sp.x), roundi(sp.y)]))
			n += 1
	quit()
