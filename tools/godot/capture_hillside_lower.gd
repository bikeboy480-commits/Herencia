## Screenshots of the hillside homes, lower half (vgb.section.hillside_lower): walks in from riverside's two
## callejones and main street's two west side streets, goes round every corner of the section, then dusk and night.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_hillside_lower.gd -- <out_dir>
extends SceneTree

const HILL := "vgb.section.hillside_lower"
const STOPS := {
	"home": [Vector2(554, 352), "up"], "chapel": [Vector2(334, 290), "up"], "lane_top": [Vector2(236, 110), "up"],
	"lane_behind_roofs": [Vector2(440, 452), "right"], "steps_top": [Vector2(765, 455), "down"],
	"steps_middle": [Vector2(765, 560), "down"], "coral_steps": [Vector2(960, 451), "up"],
	"upper_street": [Vector2(1200, 430), "left"], "behind_tree": [Vector2(1010, 540), "down"],
	"shop": [Vector2(1228, 656), "up"], "street": [Vector2(600, 672), "right"], "farm_street": [Vector2(150, 630), "left"],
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
	await _start("vgb.section.riverside_west", "vgb.screen.riverside_west_01", "start")
	await _through(Vector2(832, 3), "in_from_riverside_alley")
	await _through(Vector2(825, 717), "out_to_riverside_alley")
	await _through(Vector2(237, 93), "in_from_riverside_path")
	await _through(Vector2(222, 717), "out_to_riverside_path")
	await _start(HILL, "vgb.screen.hillside_lower_01", "start")
	await _through(Vector2(1309, 424), "out_to_main_street_top")
	await _through(Vector2(3, 72), "in_from_main_street_top")
	await _through(Vector2(1309, 672), "out_to_main_street")
	await _through(Vector2(3, 300), "in_from_main_street")
	for hour in [11.0, 22.0]:
		for stop in STOPS:
			_at(STOPS[stop][0], STOPS[stop][1], hour)
			await _shot("%s_%d" % [stop, int(hour)])
	quit()
