## Screenshots of the door loop (D-062) at native scale (640x360): the square by the test shop's
## door, the fade on the way in, the shop (a room smaller than the view, centred), its closed back
## door read up close, and the square again on the way out.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_doors.gd -- <out_dir>
extends SceneTree

var out := ""


func _initialize() -> void:
	_run.call_deferred()


func _shot(name: String) -> void:
	for i in 3:
		await process_frame
	root.get_viewport().get_texture().get_image().save_png(out.path_join(name + ".png"))


## Feet to `at` on the current scene, then let it run until a new scene has loaded and faded in.
func _walk_through(at: Vector2, mid_fade_shot: String) -> void:
	var s: Node = current_scene
	s.player.position = at
	while not s.travelling:
		await process_frame
	await create_timer(0.15).timeout
	await _shot(mid_fade_shot)
	while current_scene == s or current_scene == null:
		await process_frame
	await create_timer(0.4).timeout


func _run() -> void:
	out = Array(OS.get_cmdline_user_args())[0]
	DirAccess.make_dir_recursive_absolute(out)
	PaintedTravel.pending = {}
	var scene: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
	root.add_child(scene)
	current_scene = scene
	await process_frame
	scene.player.position = Vector2(1313, 262)
	scene.player.facing = "up"
	scene.player._apply_frame()
	scene.camera.snap_now()
	await _shot("1_square_store_door")
	await _walk_through(Vector2(1313, 237), "2_fade_in")
	await _shot("3_shop_arrival")
	var shop: Node = current_scene
	shop.player.position = Vector2(266, 108)
	shop.player.facing = "up"
	shop.player._apply_frame()
	shop.camera.snap_now()
	await _shot("4_shop_back_door")
	shop.toggle_reading()
	await _shot("5_read_closed_sign")
	shop.close_reading()
	shop.player.position = Vector2(160, 226)
	await process_frame
	await _walk_through(Vector2(160, 236), "6_fade_out")
	await _shot("7_back_on_square")
	quit()
