## Walks the player across weed and dirt patches in the square's cobbles (they used to block feet) and into one
## real obstacle (a lamp), printing where the player ends up and saving a shot of each.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_square_weeds.gd -- <out_dir>
extends SceneTree

# name, start (section px), direction, seconds
const WALKS := [
	["weed_clump_north", Vector2(1100, 292), Vector2.RIGHT, 1.2],
	["weed_on_kerb", Vector2(1290, 274), Vector2.RIGHT, 1.2],
	["dirt_by_kerb", Vector2(1168, 796), Vector2.UP, 0.8],
	["dirt_stripe_south", Vector2(1030, 1010), Vector2.RIGHT, 1.0],
	["lamp_still_solid", Vector2(930, 790), Vector2.UP, 1.0],
]


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var out: String = Array(OS.get_cmdline_user_args())[0]
	DirAccess.make_dir_recursive_absolute(out)
	PaintedTravel.go("vgb.section.square", "vgb.screen.square_08", "from_main_street", 0.4)
	var scene: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	await create_timer(0.4).timeout
	for w in WALKS:
		scene.player.position = w[1]
		await physics_frame
		var t := 0.0
		while t < w[3]:
			scene.player.step(w[2], 1.0 / 60.0)
			await physics_frame
			t += 1.0 / 60.0
		print("WALK %s from %s -> %s" % [w[0], w[1], scene.player.position])
		scene.camera.snap_now()
		for i in 3:
			await process_frame
		root.get_viewport().get_texture().get_image().save_png(out.path_join(w[0] + ".png"))
	quit()
