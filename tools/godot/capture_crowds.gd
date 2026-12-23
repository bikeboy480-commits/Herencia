## Screenshots of the outdoor crowds (main street, square, market, arrival, grotto) by day, at dusk and at night (D-072): people
## follow their routine for the part of the day. Each time is reached by running the crowd for a
## few seconds first, so people are mid-routine.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_crowds.gd -- <out_dir>
extends SceneTree

const TIMES := {"day": [10.5, 8.0], "dusk": [17.2, 5.0], "night": [20.2, 22.0]}
const VIEWS := {
	"main_street": ["vgb.screen.main_street_01", "from_square", [Vector2(346, 190), Vector2(300, 560)]],
	"square": ["vgb.screen.square_01", "start", [Vector2(1000, 560), Vector2(420, 420), Vector2(1500, 860)]],
	"market": ["vgb.screen.market_01", "start", [Vector2(560, 300)]],
	"arrival": ["vgb.screen.arrival_02", "bus_stop", [Vector2(400, 260), Vector2(860, 240)]],
	"grotto": ["vgb.screen.grotto_01", "from_terrace", [Vector2(200, 640)]],
}

var out := ""


func _initialize() -> void:
	_run.call_deferred()


func _shot(name: String) -> void:
	for i in 3:
		await process_frame
	root.get_viewport().get_texture().get_image().save_png(out.path_join(name + ".png"))


func _run() -> void:
	out = Array(OS.get_cmdline_user_args())[0]
	DirAccess.make_dir_recursive_absolute(out)
	for area in VIEWS:
		for t in TIMES:
			var v: Array = VIEWS[area]
			PaintedTravel.go("vgb.section." + area, v[0], v[1], 0.0)
			var s: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
			root.add_child(s)
			current_scene = s
			s.set_process(false)
			var hour: float = TIMES[t][0]
			s.clock = fposmod(hour - float(s.day.get("first_hour", 9.0)), 24.0) / 24.0 * s.loop_s()
			# Spawned at their day starts: run the crowd so the part of the day has taken hold.
			for i in int(TIMES[t][1] / 0.05):
				s.live(0.05)
			var k := 1
			var views: Array = v[2].duplicate()
			views.append(_busiest(s))
			for at: Vector2 in views:
				s.player.position = at
				s.player.visible = false
				s.camera.snap_now()
				await _shot("%s_%s_%d" % [area, t, k])
				k += 1
			s.queue_free()
			await process_frame
	quit()


## Where the view holds the most people out and about (centred on one of them).
func _busiest(s: Node) -> Vector2:
	var best := Vector2(s.size) / 2.0
	var most := -1
	for w in s.walkers:
		var c: Vector2 = (w["who"] as Node2D).position
		if not (w["who"] as Node2D).visible:
			continue
		var n := 0
		for o in s.walkers:
			var q: Vector2 = (o["who"] as Node2D).position
			if (o["who"] as Node2D).visible and absf(q.x - c.x) < 300.0 and absf(q.y - c.y) < 160.0:
				n += 1
		if n > most:
			most = n
			best = c
	return best
