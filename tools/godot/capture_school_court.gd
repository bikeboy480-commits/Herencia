## Screenshots of the school and basketball court (vgb.section.school_court): walks in and out by both side streets
## and the river walk, goes round the section, then night.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_school_court.gd -- <out_dir> [night]
## "night" takes only the night pictures (a software renderer needs minutes for all of it).
extends SceneTree

const SCHOOL := "vgb.section.school_court"
const STOPS := {
	"street": [Vector2(300, 260), "right"], "behind_house": [Vector2(115, 250), "right"], "gate": [Vector2(443, 252), "up"],
	"yard": [Vector2(900, 250), "left"], "by_fence": [Vector2(960, 324), "right"], "crossing": [Vector2(1060, 360), "down"],
	"log_steps": [Vector2(1170, 120), "up"], "court_gap": [Vector2(364, 470), "right"], "under_hoop": [Vector2(470, 440), "up"],
	"court": [Vector2(690, 500), "down"], "east_gap": [Vector2(975, 522), "left"], "court_steps": [Vector2(705, 385), "down"],
	"river_steps": [Vector2(525, 585), "down"], "river_path": [Vector2(700, 645), "right"],
}

var out := ""


func _initialize() -> void:
	_run.call_deferred()


func _shot(name: String) -> void:
	for i in 12:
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
	if "night" in OS.get_cmdline_user_args():
		await _round([22.0])
		quit()
		return
	var main := "vgb.section.main_street"
	await _start(main, "vgb.screen.main_street_01", "from_school")
	await _through(Vector2(1198, 314), "in_side_street_1")
	await _through(Vector2(3, 226), "out_side_street_1")
	await _start(main, "vgb.screen.main_street_02", "from_school_low")
	await _through(Vector2(1198, 516), "in_side_street_2")
	await _through(Vector2(3, 428), "out_side_street_2")
	await _start(main, "vgb.screen.main_street_03", "from_school")
	await _through(Vector2(1198, 732), "in_river_walk")
	await _through(Vector2(3, 644), "out_river_walk")
	await _round([11.0, 22.0])
	quit()


func _round(hours: Array) -> void:
	await _start(SCHOOL, "vgb.screen.school_court_01", "start")
	for hour in hours:
		for stop in STOPS:
			_at(STOPS[stop][0], STOPS[stop][1], hour)
			await _shot("%s_%d" % [stop, int(hour)])
