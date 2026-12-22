## The church's altar view (D-075): walks the player up the aisle from the pews to the altar and back,
## saving a frame every few ticks, plus a talk-size still. Phone size (2424x1080, 3x).
##   xvfb-run -s "-screen 0 2424x1080x24" godot --path game --rendering-driver opengl3 --fixed-fps 60 \
##     --script res://../tools/godot/capture_church_view.gd -- <out_dir>
extends SceneTree

const STEP := 4  # save every 4th frame: 15 fps

var out := ""
var n := 0


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	out = Array(OS.get_cmdline_user_args())[0]
	DirAccess.make_dir_recursive_absolute(out)
	root.size = Vector2i(2424, 1080)
	await process_frame
	await process_frame
	FirstLook.mark("vgb.screen.church_01")
	PaintedTravel.go("vgb.section.church", "vgb.screen.church_01", "from_square", 0.4)
	var s: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
	root.add_child(s)
	current_scene = s
	for i in 60:
		await process_frame
	await _still("still_door")
	s.player.position = Vector2(338, 440)
	s.player.facing = "up"
	s.camera.snap_now()
	await _walk("move_up", 170)
	await _still("still_altar")
	print("altar: feet ", s.player.position, " zoom ", s.camera.zoom.x, " center ", s.camera.global_position)
	await _walk("", 40)
	await _walk("move_down", 200)
	await _still("still_back")
	print("back: feet ", s.player.position, " zoom ", s.camera.zoom.x)
	for shot in [["front_of_pews", Vector2(338, 336)], ["west_arm", Vector2(60, 330)], ["east_arm", Vector2(630, 330)]]:
		s.player.position = shot[1]
		s.camera.snap_now()
		await process_frame
		await process_frame
		await _still("still_" + shot[0])
	# Talking in front of the altar: both people clear the panel.
	s.player.position = Vector2(338, 336)
	var r: Dictionary = s.camera.begin_conversation([s.player, s.walkers[0]["who"]])
	print("conversation: ", r, " zoom ", s.camera.zoom.x)
	quit()


func _walk(action: String, frames: int) -> void:
	if action != "":
		Input.action_press(action)
	for i in frames:
		await process_frame
		if i % STEP == 0:
			root.get_texture().get_image().save_png(out.path_join("f%04d.png" % n))
			n += 1
	if action != "":
		Input.action_release(action)


func _still(name: String) -> void:
	await process_frame
	root.get_texture().get_image().save_png(out.path_join(name + ".png"))
