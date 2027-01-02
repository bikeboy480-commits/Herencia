## Night (or any hour) screenshots of every painted area and room: lit windows and lamp pools from
## art/painted/<area>/night.json (tools/art/night_kit.py, docs/night-light-standard.md).
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_new_areas_night.gd -- <out_dir> [hour]
extends SceneTree

var out := ""
var hour := 22.0
const SHOTS := [
	["vgb.section.square", "vgb.screen.square_01", "start", [[330, 190], [990, 190], [1650, 190], [330, 540], [990, 540], [1650, 540], [330, 900], [990, 900], [1650, 900]]],
	["vgb.section.main_street", "vgb.screen.main_street_01", "from_square", [[300, 190], [900, 190], [300, 540], [900, 540], [300, 900], [900, 900]]],
	["vgb.section.arrival", "vgb.screen.arrival_01", "from_main_street", [[330, 190], [990, 190]]],
	["vgb.section.church", "vgb.screen.church_01", "from_square", [[338, 480], [338, 250]]],
	["vgb.section.church_terrace", "vgb.screen.church_terrace_01", "from_square", [[327, 600], [600, 330], [1000, 890]]],
	["vgb.section.climbing_lane", "vgb.screen.climbing_lane_01", "from_terrace", [[430, 330], [640, 800], [480, 960]]],
	["vgb.section.market", "vgb.screen.market_01", "start", [[250, 300], [620, 280]]],
	["vgb.section.riverside_west", "vgb.screen.riverside_west_01", "from_main_street", [[460, 380], [880, 330]]],
	["vgb.section.hillside_lower", "vgb.screen.hillside_lower_01", "start", [[330, 240], [820, 440], [1000, 560], [330, 560]]],
	["vgb.section.hillside_upper", "vgb.screen.hillside_upper_01", "start", [[330, 180], [980, 180], [330, 540], [980, 540]]],
	["vgb.section.school_court", "vgb.screen.school_court_01", "start", [[330, 250], [980, 250], [330, 560], [980, 560]]],
	["vgb.section.coffee_edge", "vgb.screen.coffee_edge_01", "start", [[330, 420], [960, 262], [180, 720], [800, 620], [1100, 560]]],
	["vgb.section.orchards", "vgb.screen.orchards_01", "start", [[330, 230], [760, 300], [330, 560], [820, 600]]],
	["vgb.section.maize_fields", "vgb.screen.maize_fields_01", "start", [[600, 200], [960, 210], [1080, 200], [770, 640]]],
	["vgb.section.road_south", "vgb.screen.road_south_01", "start", [[540, 330], [940, 360], [780, 600], [230, 600]]],
	["vgb.section.cemetery", "vgb.screen.cemetery_01", "start", [[340, 200], [740, 245], [740, 500], [576, 640]]],
	["vgb.section.grotto", "vgb.screen.grotto_01", "from_terrace", [[139, 644], [239, 360]]],
	["vgb.section.cafe", "vgb.screen.cafe_01", "from_square", [[176, 170]]],
	["vgb.section.grocery", "vgb.screen.grocery_01", "from_square", [[176, 300]]],
	["vgb.section.farmacia", "vgb.screen.farmacia_01", "from_main_street", [[150, 150]]],
	["vgb.section.panaderia", "vgb.screen.panaderia_01", "from_main_street", [[168, 170]]],
	["vgb.section.tlapaleria", "vgb.screen.tlapaleria_01", "from_main_street", [[144, 180]]],
]


func _initialize() -> void:
	_run.call_deferred()


func _shot(name: String) -> void:
	for i in 4:
		await process_frame
	root.get_viewport().get_texture().get_image().save_png(out.path_join(name + ".png"))


func _run() -> void:
	var args := Array(OS.get_cmdline_user_args())
	out = args[0]
	if args.size() > 1:
		hour = float(args[1])
	DirAccess.make_dir_recursive_absolute(out)
	var only: String = args[2] if args.size() > 2 else ""
	for shot in SHOTS:
		if only != "" and not str(shot[0]).get_slice(".", 2) in only.split(","):
			continue
		PaintedTravel.go(shot[0], shot[1], shot[2], 0.4)
		var s: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
		root.add_child(s)
		current_scene = s
		await create_timer(0.5).timeout
		while s.first_look != null:
			await create_timer(0.5).timeout
		var i := 0
		for at in shot[3]:
			s.clock = fposmod(hour - float(s.day.get("first_hour", 9.0)), 24.0) / 24.0 * s.loop_s()
			s.armed = false
			s.player.position = Vector2(at[0], at[1])
			s.camera.snap_now()
			i += 1
			await _shot("%s_%d" % [str(shot[0]).get_slice(".", 2), i])
		if is_instance_valid(s):
			s.queue_free()
		await process_frame
	quit()
