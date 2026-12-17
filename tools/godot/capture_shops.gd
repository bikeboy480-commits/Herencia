## Screenshots of the three main street shops (and the café and grocery, for the indoor night look; the grocery door is on row C) (gate 1 grey-boxes, D-062): each room from the door, at the
## exchange spot and at night, plus the street outside each door.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_shops.gd -- <out_dir>
extends SceneTree

const ROOMS := [
	["panaderia", [["1_in_the_door", Vector2(276, 230), "up"], ["2_at_the_island", Vector2(144, 196), "up"],
		["3_at_the_till", Vector2(110, 196), "left"], ["4_bakery_pass", Vector2(262, 196), "up"]]],
	["farmacia", [["1_in_the_door", Vector2(58, 200), "up"], ["2_at_the_counter", Vector2(200, 176), "up"],
		["3_waiting_nook", Vector2(66, 150), "left"]]],
	["tlapaleria", [["1_in_the_door", Vector2(144, 248), "up"], ["2_at_the_counter", Vector2(144, 196), "up"],
		["3_under_the_buckets", Vector2(90, 200), "right"]]],
	["cafe", [["1_in_the_door", Vector2(176, 236), "up"], ["2_at_the_bar", Vector2(110, 190), "up"]], "from_portal"],
	["grocery", [["1_in_the_door", Vector2(176, 416), "up"], ["2_at_the_counter", Vector2(232, 260), "right"],
		["3_produce_aisle", Vector2(62, 230), "left"], ["4_back_by_the_fridge", Vector2(150, 175), "up"]]],
]
const STREET := [
	["street_panaderia", "vgb.screen.main_street_02", "from_panaderia"],
	["street_tlapaleria", "vgb.screen.main_street_02", "from_tlapaleria"],
	["street_farmacia", "vgb.screen.main_street_01", "from_farmacia"],
	["street_grocery", "vgb.screen.main_street_02", "from_grocery"],
]


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var out: String = Array(OS.get_cmdline_user_args())[0]
	DirAccess.make_dir_recursive_absolute(out)
	for room in ROOMS:
		var spawn: String = room[2] if room.size() > 2 else "from_street"
		var scene := await _open("vgb.section." + room[0], "vgb.screen.%s_01" % room[0], spawn)
		for shot in room[1]:
			await _shot(scene, out, "%s_%s" % [room[0], shot[0]], shot[1], shot[2])
		var best := 0.0
		for i in 200:
			var t: float = scene.loop_s() * i / 200.0
			if scene.darkness(t) > scene.darkness(best):
				best = t
		scene.clock = best
		await create_timer(0.3).timeout
		await _shot(scene, out, "%s_9_night" % room[0], room[1][1][1], "up")
		scene.queue_free()
		await process_frame
	for s in STREET:
		var scene := await _open("vgb.section.main_street", s[1], s[2])
		await _shot(scene, out, s[0], scene.player.position, "up")
		scene.queue_free()
		await process_frame
	quit()


func _open(section: String, screen: String, spawn: String) -> Node:
	PaintedTravel.go(section, screen, spawn, 0.0)
	var scene: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	await create_timer(0.5).timeout
	return scene


func _shot(scene: Node, out: String, name: String, at: Vector2, facing: String) -> void:
	scene.player.position = at
	scene.player.facing = facing
	scene.player._apply_frame()
	scene.camera.snap_now()
	for i in 3:
		await process_frame
	root.get_viewport().get_texture().get_image().save_png(out.path_join(name + ".png"))
