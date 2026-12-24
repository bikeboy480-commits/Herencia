## Screenshots of the orchards (vgb.section.orchards): walks in and out by all four ways of the school join, then stops
## round the section by day or by night.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_orchards.gd -- <out_dir> [night|links]
## "links" takes only the ways in and out, "night" only the night stops.
extends "res://../tools/godot/capture_school_court.gd"

const PLACES := {
	"orange_gate": [Vector2(352, 280), "up"], "crates": [Vector2(215, 230), "up"], "behind_orange": [Vector2(430, 170), "right"],
	"farmhouse": [Vector2(679, 292), "up"], "bend": [Vector2(960, 430), "down"], "peach_lane_gate": [Vector2(506, 336), "down"],
	"behind_peach": [Vector2(230, 500), "right"], "peach_river_gate": [Vector2(502, 570), "down"], "beach": [Vector2(480, 725), "down"],
	"river_tree": [Vector2(50, 500), "right"], "river_trunk": [Vector2(50, 603), "right"], "swing": [Vector2(162, 606), "right"], "pink_house": [Vector2(700, 556), "up"],
	"picnic": [Vector2(900, 600), "left"],
}
const ROWS := {"lane": 402, "lot_top": 455, "lot_low": 545, "river": 603}


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	out = args[0]
	DirAccess.make_dir_recursive_absolute(out)
	if "links" in args:
		for way in ROWS:
			await _start(SCHOOL, "vgb.screen.school_court_01", "from_orchards_" + way)
			await _through(Vector2(1309, ROWS[way]), "in_" + way)
			await _through(Vector2(3, ROWS[way]), "out_" + way)
		quit()
		return
	await _start("vgb.section.orchards", "vgb.screen.orchards_01", "start")
	var hour := 22.0 if "night" in args else 11.0
	for place in PLACES:
		_at(PLACES[place][0], PLACES[place][1], hour)
		await _shot("%s_%d" % [place, int(hour)])
	quit()
