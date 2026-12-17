## Frames of a stair clip on the church terrace (docs/painted/stairs.md): walk across the atrio, climb the
## east flight to the look-out, turn and come back down. Saves f_000.png... at 30 fps and footfalls.txt
## (the frame of each footfall on the stairs), for an MP4 with footstep sounds.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_stairs.gd -- <out_dir>
extends SceneTree

const DT := 1.0 / 30.0
## [action, seconds]: right across the paving, up the flight, a pause, back down.
const PLAN := [["move_right", 1.4], ["move_up", 9.2], ["", 0.6], ["move_down", 3.0]]
var out := ""
var n := 0
var falls: PackedStringArray = []


func _initialize() -> void:
	_run.call_deferred()


func _frame(s: Node) -> void:
	var anim: WalkAnimator = s.player.animator
	var before: int = anim.index if anim.walking else -1
	s._process(DT)
	if anim.walking and anim.index != before and int(anim.sequence[anim.index]) != anim.idle_column \
			and not s.stairs.flight_at(s.player.position).is_empty():
		falls.append(str(n))
	await process_frame
	root.get_viewport().get_texture().get_image().save_png(out.path_join("f_%03d.png" % n))
	n += 1


func _run() -> void:
	out = Array(OS.get_cmdline_user_args())[0]
	DirAccess.make_dir_recursive_absolute(out)
	PaintedTravel.go("vgb.section.church_terrace", "vgb.screen.church_terrace_01", "from_square", 0.4)
	var s: Node = load("res://scenes/painted_square/square_screen.tscn").instantiate()
	root.add_child(s)
	current_scene = s
	s.set_process(false)
	for i in 10:
		await process_frame
	s.player.position = Vector2(470, 575)
	s.player.facing = "right"
	s.camera.snap_now()
	for step in PLAN:
		if step[0] != "":
			Input.action_press(step[0])
		for i in roundi(float(step[1]) / DT):
			await _frame(s)
		if step[0] != "":
			Input.action_release(step[0])
	var f := FileAccess.open(out.path_join("footfalls.txt"), FileAccess.WRITE)
	f.store_string("\n".join(falls))
	f.close()
	print("frames ", n, " footfalls ", falls.size())
	quit()
