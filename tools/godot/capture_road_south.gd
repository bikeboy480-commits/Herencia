## Screenshots of the road south (vgb.section.road_south): walks in and out by all three ways (the arch road and the
## pasture from the arrival, the ditch path from the maize fields), then stops round the section.
##   xvfb-run godot --path game --rendering-driver opengl3 --fixed-fps 60 --script res://../tools/godot/capture_road_south.gd -- <out_dir> [night|links]
## "links" takes only the ways in and out, "night" only the night stops.
extends "res://../tools/godot/capture_school_court.gd"

const ROAD := "vgb.section.road_south"
const PLACES := {
	"arch_road": [Vector2(355, 130), "down"], "slab": [Vector2(266, 92), "left"], "planks": [Vector2(445, 370), "left"],
	"unfinished": [Vector2(180, 385), "up"], "chapel": [Vector2(584, 340), "up"], "side_house": [Vector2(815, 300), "right"],
	"pasture_gate": [Vector2(1054, 180), "up"], "tyre_shop": [Vector2(780, 590), "up"], "food_stand": [Vector2(190, 590), "up"],
	"highway": [Vector2(540, 630), "down"], "shoulder_east": [Vector2(1180, 620), "right"],
}
const WAYS := [
	["vgb.section.arrival", "vgb.screen.arrival_03", "from_road_south", Vector2(346, 733), "arrival", Vector2(346, 3)],
	["vgb.section.arrival", "vgb.screen.arrival_04", "from_road_south", Vector2(1038, 733), "pasture", Vector2(1041, 3)],
	["vgb.section.maize_fields", "vgb.screen.maize_fields_01", "from_road_south", Vector2(1309, 792), "fields", Vector2(3, 56)],
]


## Frames are drawn only for the pictures, which makes a software renderer several times faster. Needs --fixed-fps 60,
## and must go if the game gets GPU particles.
func _shot(name: String) -> void:
	for i in 7:
		await process_frame
	RenderingServer.render_loop_enabled = true
	for i in 5:
		await process_frame
	root.get_viewport().get_texture().get_image().save_png(out.path_join(name + ".png"))
	RenderingServer.render_loop_enabled = false


func _run() -> void:
	RenderingServer.render_loop_enabled = false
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
	await _start(ROAD, "vgb.screen.road_south_01", "start")
	var hour := 22.0 if "night" in args else 11.0
	for place in PLACES:
		_at(PLACES[place][0], PLACES[place][1], hour)
		await _shot("%s_%d" % [place, int(hour)])
	quit()
