## Renders 1x screenshots of the testing village movement scene for art review (AC-ART-06, 09).
## Needs a rendering driver (not --headless):
##   godot --path game --script res://../tools/godot/capture_movement.gd -- <out_dir>
extends SceneTree

const SHOTS := {
	"open_field": Vector2(144, 346),
	"behind_tree": Vector2(368, 132),
	"in_front_of_tree": Vector2(368, 180),
	"under_canopy": Vector2(784, 282),
	"near_npc": Vector2(240, 378),
	"river_crossing": Vector2(640, 282),
	"pond_and_creature": Vector2(900, 200),
}


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var out := args[0] if args.size() > 0 else "user://captures"
	DirAccess.make_dir_recursive_absolute(out)
	var scene: Node = load("res://scenes/testing_village/movement_test.tscn").instantiate()
	root.add_child(scene)
	await process_frame
	scene.hud.visible = false
	for name in SHOTS:
		scene.player.position = SHOTS[name]
		scene.player.step(Vector2.ZERO, 0.0)
		scene.camera.snap_now()
		for i in 3:
			await process_frame
		var img := root.get_viewport().get_texture().get_image()
		img.save_png(out.path_join("%s.png" % name))
		print("captured %s %s" % [name, img.get_size()])
	quit()
