## Screenshots of the hillside homes interiors: walks in from the street and out again, then stands inside by day and night.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_hillside_rooms.gd -- <out_dir>
extends SceneTree

const ROOMS := [  # room, street section, the exit's middle, a spot inside, the room's own way out, more spots to look from
	["casa_teal", "vgb.section.hillside_lower", Vector2(804, 348), Vector2(238, 184), Vector2(251, 219),
		[Vector2(128, 114), Vector2(80, 166), Vector2(80, 138), Vector2(276, 116)]],
	["capilla", "vgb.section.hillside_lower", Vector2(334, 277), Vector2(104, 172), Vector2(104, 307), [Vector2(104, 118), Vector2(60, 160), Vector2(160, 226)]],
	["casa_lamina", "vgb.section.hillside_upper", Vector2(253, 483), Vector2(140, 170), Vector2(158, 211),
		[Vector2(128, 116), Vector2(180, 140), Vector2(60, 160)]],
]

var out: String


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	out = Array(OS.get_cmdline_user_args())[0]
	DirAccess.make_dir_recursive_absolute(out)
	for r in ROOMS:
		await _open(r[1], r[1].replace("section", "screen") + "_01", "from_" + r[0])
		await _shot(r[0] + "_0_street")
		await _through(r[2], r[0] + "_1_in")
		await _at(r[3])
		await _shot(r[0] + "_2_day")
		for i in r[5].size():
			await _at(r[5][i])
			await _shot("%s_2_day_%d" % [r[0], i + 1])
		await _at(r[3])
		var best := 0.0
		for i in 200:
			var t: float = current_scene.loop_s() * i / 200.0
			if current_scene.darkness(t) > current_scene.darkness(best):
				best = t
		current_scene.clock = best
		await create_timer(0.3).timeout
		await _shot(r[0] + "_3_night")
		await _through(r[4], r[0] + "_4_out")
	quit()


func _open(section: String, screen: String, spawn: String) -> void:
	PaintedTravel.go(section, screen, spawn, 0.0)
	change_scene_to_file("res://scenes/painted_square/square_screen.tscn")
	await create_timer(0.8).timeout


func _at(at: Vector2) -> void:
	current_scene.player.position = at
	current_scene.player.facing = "up"
	current_scene.player._apply_frame()
	current_scene.camera.snap_now()
	await create_timer(0.2).timeout


func _through(at: Vector2, label: String) -> void:
	current_scene.player.position = at
	await create_timer(1.5).timeout
	print(label, " -> ", current_scene.section_id, " ", current_scene.player.position)
	await _shot(label)


func _shot(label: String) -> void:
	await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(out.path_join(label + ".png"))
