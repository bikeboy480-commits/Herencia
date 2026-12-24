## Screenshots of the maize fields (vgb.section.maize_fields): walks in and out by all three ways (river path from main
## street, the grass behind the arrival farmhouse, the footpath through the farm's maize), then stops round the section.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_maize_fields.gd -- <out_dir> [night|links]
## "links" takes only the ways in and out, "night" only the night stops.
extends "res://../tools/godot/capture_school_court.gd"

const FIELDS := "vgb.section.maize_fields"
const PLACES := {
	"river_path": [Vector2(1080, 90), "down"], "porch": [Vector2(935, 196), "up"], "yard": [Vector2(600, 196), "up"],
	"gate": [Vector2(90, 222), "left"], "alley_west": [Vector2(326, 380), "down"], "alley": [Vector2(770, 380), "down"],
	"scarecrow": [Vector2(1066, 430), "up"], "behind_young": [Vector2(1000, 492), "right"], "mango": [Vector2(250, 712), "left"],
	"planks": [Vector2(784, 750), "down"], "ditch_path": [Vector2(1000, 790), "right"], "cart_track": [Vector2(460, 222), "right"],
}
const WAYS := [
	["vgb.section.main_street", "vgb.screen.main_street_03", "from_fields", Vector2(3, 1044), "main_street", Vector2(1058, 3)],
	["vgb.section.arrival", "vgb.screen.arrival_01", "from_fields", Vector2(3, 88), "arrival", Vector2(1309, 90)],
	["vgb.section.arrival", "vgb.screen.arrival_03", "from_fields", Vector2(3, 472), "arrival_low", Vector2(1309, 472)],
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
	await _start(FIELDS, "vgb.screen.maize_fields_01", "start")
	var hour := 22.0 if "night" in args else 11.0
	for place in PLACES:
		_at(PLACES[place][0], PLACES[place][1], hour)
		await _shot("%s_%d" % [place, int(hour)])
	quit()
