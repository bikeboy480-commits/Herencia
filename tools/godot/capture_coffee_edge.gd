## Screenshots of the coffee edge (vgb.section.coffee_edge): walks in and out by all four ways (square, main street,
## school steps, cemetery path), then stops round the section by day or by night.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_coffee_edge.gd -- <out_dir> [night|links]
## "links" takes only the ways in and out, "night" only the night stops.
extends "res://../tools/godot/capture_school_court.gd"

const COFFEE := "vgb.section.coffee_edge"
const PLACES := {
	"cobbles": [Vector2(180, 440), "right"], "under_fig": [Vector2(365, 300), "up"], "behind_fig": [Vector2(450, 185), "right"],
	"trail": [Vector2(640, 140), "right"], "hill_steps": [Vector2(767, 185), "up"], "porch": [Vector2(935, 258), "up"],
	"behind_row": [Vector2(900, 283), "right"], "bend": [Vector2(1215, 380), "down"], "nursery": [Vector2(1000, 462), "up"],
	"patio_steps": [Vector2(542, 470), "down"], "patio": [Vector2(540, 562), "down"], "mill": [Vector2(790, 612), "up"],
	"corn_mill": [Vector2(52, 696), "up"], "lower_street": [Vector2(420, 700), "right"], "pickup": [Vector2(880, 684), "down"],
	"school_path": [Vector2(771, 780), "down"],
}
const WAYS := [
	["vgb.section.square", "vgb.screen.square_09", "from_coffee", Vector2(1997, 814), "square", Vector2(3, 450)],
	["vgb.section.main_street", "vgb.screen.main_street_01", "from_coffee", Vector2(1198, 66), "main_street", Vector2(3, 736)],
	["vgb.section.school_court", "vgb.screen.school_court_01", "from_coffee", Vector2(1170, 48), "school", Vector2(771, 829)],
	["vgb.section.cemetery", "vgb.screen.cemetery_01", "from_path", Vector2(579, 788), "cemetery", Vector2(740, 3)],
]


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	out = args[0]
	DirAccess.make_dir_recursive_absolute(out)
	if "links" in args:
		for way in WAYS:
			await _start(way[0], way[1], way[2])
			await _through(way[3], "in_from_" + way[4])
			await _through(way[5], "out_to_" + way[4])
		quit()
		return
	await _start(COFFEE, "vgb.screen.coffee_edge_01", "start")
	var hour := 22.0 if "night" in args else 11.0
	for place in PLACES:
		_at(PLACES[place][0], PLACES[place][1], hour)
		await _shot("%s_%d" % [place, int(hour)])
	quit()
