## Headless test runner.
## godot --headless --path game --script res://tests/run_tests.gd
## Each test file is a RefCounted script with methods named test_*. A test fails by
## returning a non-empty String (the failure message), by returning anything that is not a
## String, or by raising a script error. The return value alone cannot show a script error:
## a function declared `-> String` that stops partway returns "", the same as a pass, so
## ScriptErrorLog listens for the errors themselves. Tests may await (for example physics
## frames). Exit code 0 means all passed. Words after `--` run only the test files whose path
## contains one of them: ... run_tests.gd -- village
extends SceneTree

const TEST_FILES := [
	"res://tests/test_pixel_camera.gd",
	"res://tests/test_corner_terrain.gd",
	"res://tests/test_project_settings.gd",
	"res://tests/test_walk_animator.gd",
	"res://tests/test_content_registry.gd",
	"res://tests/test_player_movement.gd",
	"res://tests/test_movement_scene.gd",
	"res://tests/test_intent_matcher.gd",
	"res://tests/test_game_state.gd",
	"res://tests/test_dialogue_runner.gd",
	"res://tests/test_dialogue_panel.gd",
	"res://tests/test_encounter_runner.gd",
	"res://tests/test_audio_director.gd",
	"res://tests/test_pack_tileset.gd",
	"res://tests/test_screen_metrics.gd",
	"res://tests/test_touch_controls.gd",
	"res://tests/test_save_system.gd",
	"res://tests/test_learner_model.gd",
	"res://tests/test_field_guide.gd",
	"res://tests/test_world_cycle.gd",
	"res://tests/test_engine_features.gd",
	"res://tests/test_scenes.gd",
	"res://tests/test_slice.gd",
	"res://tests/test_tester_language.gd",
	"res://tests/test_english_help.gd",
	"res://tests/test_village_greybox.gd",
	"res://tests/test_painted_square.gd",
	"res://tests/test_painted_signs.gd",
	"res://tests/test_painted_doors.gd",
	"res://tests/test_painted_talk.gd",
	"res://tests/test_voice_speech.gd",
	"res://tests/test_store_hours.gd",
	"res://tests/test_first_look.gd",
	"res://tests/test_placer_scene.gd",
	"res://tests/test_painted_stairs.gd",
	"res://tests/test_painted_orchards.gd",
	"res://tests/test_playtest_flags.gd",
]


## Collects GDScript runtime errors, including those in helpers, callbacks and game code that
## do not stop the test itself. push_error and engine errors are not collected.
class ScriptErrorLog extends Logger:
	var _errors: Array[String] = []
	var _mutex := Mutex.new()  # the engine may log from any thread

	func _log_error(function: String, file: String, line: int, code: String, rationale: String,
			_editor_notify: bool, error_type: int, _backtraces: Array[ScriptBacktrace]) -> void:
		if error_type != ERROR_TYPE_SCRIPT:
			return
		_mutex.lock()
		_errors.append("%s (%s:%d, %s)" % [rationale if rationale != "" else code, file, line, function])
		_mutex.unlock()

	## Returns the errors since the last call, joined, or "" when there were none.
	func take() -> String:
		_mutex.lock()
		var out := "; ".join(_errors)
		_errors.clear()
		_mutex.unlock()
		return out


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var failed := 0
	var passed := 0
	var errors := ScriptErrorLog.new()
	OS.add_logger(errors)
	var only := OS.get_cmdline_user_args()
	for path in TEST_FILES:
		if not only.is_empty() and not Array(only).any(func(w: String) -> bool: return path.contains(w)):
			continue
		var script: GDScript = load(path)
		if script == null or not script.can_instantiate():
			failed += 1
			printerr("FAIL %s: script did not load" % path)
			errors.take()
			continue
		var suite = script.new()
		if suite.has_method("setup"):
			suite.setup(self)
		var setup_error := errors.take()
		if setup_error != "":
			failed += 1
			printerr("FAIL %s::setup: script error: %s" % [path.get_file(), setup_error])
		for m in suite.get_method_list():
			var name: String = m["name"]
			if not name.begins_with("test_"):
				continue
			var result = await suite.call(name)
			var problem := ""
			if not result is String:
				problem = "returned %s instead of a String" % type_string(typeof(result))
			else:
				problem = result
			var script_error := errors.take()
			if script_error != "":
				problem += ("; " if problem != "" else "") + "script error: " + script_error
			if problem != "":
				failed += 1
				printerr("FAIL %s::%s: %s" % [path.get_file(), name, problem])
			else:
				passed += 1
	# Let freed scenes leave the tree so audio playbacks are released before exit.
	for i in 3:
		await process_frame
	await create_timer(0.3).timeout
	var late_error := errors.take()
	if late_error != "":
		failed += 1
		printerr("FAIL after the last test: script error: %s" % late_error)
	OS.remove_logger(errors)
	print("godot tests: %d passed, %d failed" % [passed, failed])
	quit(1 if failed or passed == 0 else 0)
