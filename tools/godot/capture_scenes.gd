## Renders 1x screenshots of the first-slice authoring features on the test fixture map
## tst.map.c (objects, authored tiles, readable view). Needs a rendering driver:
##   godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_scenes.gd -- <out_dir>
extends SceneTree


func _initialize() -> void:
	_run.call_deferred()


func _shot(out: String, name: String) -> void:
	for i in 3:
		await process_frame
	var img := root.get_viewport().get_texture().get_image()
	img.save_png(out.path_join("%s.png" % name))
	print("captured %s %s" % [name, img.get_size()])


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var out := args[0] if args.size() > 0 else "user://captures"
	DirAccess.make_dir_recursive_absolute(out)
	var scene: Node = load("res://scenes/testing_village/movement_test.tscn").instantiate()
	var repo := ProjectSettings.globalize_path("res://").path_join("..").simplify_path()
	scene.content_roots = PackedStringArray([repo.path_join("tests/fixtures/packs"), repo.path_join("content")])
	scene.settings_path = ""
	scene.staging_instant = true
	root.add_child(scene)
	await process_frame
	scene.hud.visible = false
	scene.state.grants["tst.map.c.al_llegar"] = true
	scene.state.counters["tst.ctr.a"] = 1
	scene.travel("tst.map.c", "llegada")
	scene.player.position = GridMapBuilder.feet_of(Vector2i(3, 2))
	scene.camera.snap_now()
	await _shot(out, "fixture_map_objects")
	scene.toggle_conversation()
	await _shot(out, "readable_view_es")
	scene.readable.toggle_language()
	await _shot(out, "readable_view_en")
	quit()
