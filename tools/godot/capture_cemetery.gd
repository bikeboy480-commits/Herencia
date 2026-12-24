## Screenshots of the cemetery, chapel and look-out (vgb.section.cemetery): walks in from the log steps and back out,
## then stops round the section by day or by night.
##   xvfb-run godot --path game --rendering-driver opengl3 --script res://../tools/godot/capture_cemetery.gd -- <out_dir> [night]
## "night" takes the night pictures instead of the walk in and the day ones.
extends "res://../tools/godot/capture_school_court.gd"

const CEMETERY := "vgb.section.cemetery"
const PLACES := {
	"path": [Vector2(576, 700), "up"], "fork": [Vector2(556, 610), "up"], "gate": [Vector2(341, 436), "up"],
	"cross": [Vector2(341, 200), "up"], "beside_cross": [Vector2(300, 140), "right"],
	"between_graves": [Vector2(222, 236), "left"], "behind_mausoleum": [Vector2(290, 252), "left"],
	"chapel_steps": [Vector2(736, 320), "up"], "chapel_door": [Vector2(741, 246), "up"],
	"chapel_side": [Vector2(630, 205), "right"], "lookout": [Vector2(790, 520), "down"],
	"by_benches": [Vector2(790, 474), "down"], "at_rail": [Vector2(660, 548), "down"],
}


func _run() -> void:
	out = Array(OS.get_cmdline_user_args())[0]
	DirAccess.make_dir_recursive_absolute(out)
	if not "night" in OS.get_cmdline_user_args():
		await _start("vgb.section.school_court", "vgb.screen.school_court_01", "start")
		await _through(Vector2(1170, 48), "in_from_steps")
		await _through(Vector2(579, 788), "out_to_steps")
	await _start(CEMETERY, "vgb.screen.cemetery_01", "start")
	for hour in ([22.0] if "night" in OS.get_cmdline_user_args() else [11.0]):
		for place in PLACES:
			_at(PLACES[place][0], PLACES[place][1], hour)
			await _shot("%s_%d" % [place, int(hour)])
	quit()
