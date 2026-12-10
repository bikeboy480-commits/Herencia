## Renders 1x screenshots of a content map at native scale, for art scale and staging checks.
## Loads the packs beside the repo (../herencia-content/content and content). Each shot puts
## the player on a cell and lets the bounded camera follow, so frames match play. Output names
## are the map's local name and the cell, never content text. Needs a rendering driver:
##   godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_map.gd -- <out_dir> <map_id> <x,y> [<x,y> ...]
## Optional flags before the cells: --set <flag_id> (repeatable) sets a flag before building.
extends SceneTree


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := Array(OS.get_cmdline_user_args())
	if args.size() < 3:
		push_error("usage: <out_dir> <map_id> [--set flag] <x,y> ...")
		quit(1)
		return
	var out: String = args.pop_front()
	var map_id: String = args.pop_front()
	DirAccess.make_dir_recursive_absolute(out)
	var repo := ProjectSettings.globalize_path("res://").path_join("..").simplify_path()
	var scene: Node = load("res://scenes/testing_village/movement_test.tscn").instantiate()
	scene.content_roots = PackedStringArray([repo.path_join("../herencia-content/content").simplify_path(), repo.path_join("content")])
	scene.settings_path = ""
	scene.saves_root = "user://capture_map_saves"
	root.add_child(scene)
	await process_frame
	scene.settings.values["debug"] = false
	scene.apply_settings()
	var cells: Array = []
	while not args.is_empty():
		var a: String = args.pop_front()
		if a == "--set" and not args.is_empty():
			scene.state.flags[args.pop_front()] = true
		else:
			cells.append(a)
	scene.travel(map_id, "")
	for i in 4:
		await process_frame
	scene.refresh_placements()
	var name := map_id.get_slice(".", map_id.get_slice_count(".") - 1)
	for c in cells:
		var xy := (c as String).split(",")
		var cell := Vector2i(int(xy[0]), int(xy[1]))
		scene.player.position = GridMapBuilder.feet_of(cell)
		scene.camera.snap_now()
		for i in 3:
			await process_frame
		scene.end_conversation()  # arrival and ready scenes would cover the map
		for i in 2:
			await process_frame
		var img := root.get_viewport().get_texture().get_image()
		var file := out.path_join("%s_%d_%d.png" % [name, cell.x, cell.y])
		img.save_png(file)
		print("captured %s %s" % [file.get_file(), img.get_size()])
	quit()
