## Checks Matt's playtest flags of 2026-12-21 in the running game: saves a shot of each flagged place
## and prints whether the flagged feet positions are open ground now.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_flags_1221.gd -- <out_dir>
extends SceneTree

const SHOTS := [
	["vgb.section.church_terrace", "vgb.screen.church_terrace_01", "from_square", [
		["180_church_corner", 772, 872, 11.0], ["180_atrio_side", 726, 846, 11.0],
		["180_stair_foot", 746, 893, 11.0], ["181_climb_first_flight", 820, 850, 11.0], ["181_climb_ramp", 850, 740, 11.0],
		["181_climb_long_flight", 860, 570, 11.0], ["181_lookout", 830, 425, 11.0], ["190_pier", 321, 952, 11.0],
		["191_lane_foot", 80, 950, 11.0], ["191_beside_wall", 8, 1040, 11.0]]],
	["vgb.section.grotto", "vgb.screen.grotto_01", "from_terrace", [
		["179_gate_wall", 200, 600, 11.0], ["179_behind_wall", 235, 560, 11.0], ["179_night", 200, 600, 22.0]]],
	["vgb.section.riverside_west", "vgb.screen.riverside_west_01", "from_main_street", [
		["185_ochre_house", 835, 330, 11.0], ["186_green_house", 110, 324, 11.0], ["189_chunk", 910, 330, 11.0],
		["192_extra_door", 943, 330, 11.0],
		["187_callejon", 822, 200, 11.0]]],
	["vgb.section.climbing_lane", "vgb.screen.climbing_lane_01", "from_terrace", [
		["193_behind_rose_house", 675, 385, 11.0], ["194_tortilleria", 512, 380, 22.0], ["193_night", 675, 385, 22.0],
		["193_stair", 712, 640, 11.0], ["193_behind_coral_house", 500, 712, 11.0]]],
	["vgb.section.square", "vgb.screen.square_04", "", [
		["182_pole", 272, 330, 11.0], ["183_side_street", 275, 699, 11.0], ["177_stub", 518, 766, 11.0]]],
]
## Feet positions: section, x, y, whether they should be open ground.
const FEET := [
	["vgb.section.church_terrace", 789, 805, false],
	["vgb.section.church_terrace", 321, 981, false], ["vgb.section.church_terrace", 820, 850, true],
	["vgb.section.riverside_west", 129, 301, false], ["vgb.section.riverside_west", 835, 341, false],
	["vgb.section.square", 272, 330, true], ["vgb.section.grotto", 235, 572, false],
	["vgb.section.church_terrace", 8, 1040, true], ["vgb.section.church_terrace", 27, 990, false],
]


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var out: String = Array(OS.get_cmdline_user_args())[0]
	DirAccess.make_dir_recursive_absolute(out)
	for set: Array in SHOTS:
		PaintedTravel.go(set[0], set[1], set[2], 0.4)
		var scene: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
		root.add_child(scene)
		current_scene = scene
		await create_timer(0.6).timeout
		for f: Array in FEET:
			if f[0] == set[0]:
				print("feet ", f[0], " ", f[1], ",", f[2], " open=", scene.on_ground(Vector2(f[1], f[2])), " want=", f[3])
		for s: Array in set[3]:
			scene.clock = fposmod(float(s[3]) - float(scene.day.get("first_hour", 9.0)), 24.0) / 24.0 * scene.loop_s()
			scene.player.position = Vector2(s[1], s[2])
			scene.player._apply_frame()
			scene.camera.snap_now()
			for i in 40:
				await process_frame
			root.get_viewport().get_texture().get_image().save_png(out.path_join(s[0] + ".png"))
		scene.queue_free()
		await process_frame
	quit()
