## Screenshots of the hillside homes, upper half (vgb.section.hillside_upper): walks in and out by the lane, the
## market's path and the square's west lane, goes round the section, then night.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_hillside_upper.gd -- <out_dir>
extends SceneTree

const HILL := "vgb.section.hillside_upper"
const STOPS := {
	"plazuela": [Vector2(970, 430), "up"], "tower": [Vector2(830, 390), "down"], "lane": [Vector2(480, 460), "left"],
	"lane_bend": [Vector2(250, 600), "down"], "yard": [Vector2(620, 672), "down"], "square_steps": [Vector2(1058, 580), "up"],
	"earth_steps": [Vector2(380, 290), "up"], "gardens": [Vector2(620, 158), "right"], "east": [Vector2(1190, 430), "right"],
}

var out := ""


func _initialize() -> void:
	_run.call_deferred()


func _shot(name: String) -> void:
	for i in 40:
		await process_frame
	root.get_viewport().get_texture().get_image().save_png(out.path_join(name + ".png"))


func _start(section: String, screen: String, spawn: String) -> void:
	if current_scene != null:
		current_scene.queue_free()
		await process_frame
	PaintedTravel.go(section, screen, spawn, 0.4)
	var scene: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	await create_timer(0.4).timeout
	scene.camera.snap_now()


## Steps onto an exit and waits for the section behind it.
func _through(at: Vector2, name: String) -> void:
	var s: Node = current_scene
	s.player.position = at
	while not s.travelling:
		await process_frame
	while current_scene == s or current_scene == null:
		await process_frame
	await create_timer(0.4).timeout
	print(name, " -> ", current_scene.player.position)
	await _shot(name)


func _at(at: Vector2, facing: String, hour: float) -> void:
	var s: Node = current_scene
	s.clock = fposmod(hour - float(s.day.get("first_hour", 9.0)), 24.0) / 24.0 * s.loop_s()
	s.player.position = at
	s.player.facing = facing
	s.player._apply_frame()
	s.camera.snap_now()


func _run() -> void:
	out = Array(OS.get_cmdline_user_args())[0]
	DirAccess.make_dir_recursive_absolute(out)
	await _start("vgb.section.hillside_lower", "vgb.screen.hillside_lower_01", "from_upper")
	await _through(Vector2(248, 3), "in_from_lower")
	await _through(Vector2(242, 733), "out_to_lower")
	await _start("vgb.section.market", "vgb.screen.market_01", "from_hillside")
	await _through(Vector2(76, 541), "in_from_market")
	await _through(Vector2(1071, 3), "out_to_market")
	await _start("vgb.section.square", "vgb.screen.square_04", "from_hillside")
	await _through(Vector2(3, 698), "in_from_square")
	await _through(Vector2(1309, 690), "out_to_square")
	await _start(HILL, "vgb.screen.hillside_upper_01", "start")
	for hour in [11.0, 22.0]:
		for stop in STOPS:
			_at(STOPS[stop][0], STOPS[stop][1], hour)
			await _shot("%s_%d" % [stop, int(hour)])
	quit()
