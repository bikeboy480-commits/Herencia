## Headless test runner.
## godot --headless --path game --script res://tests/run_tests.gd
## Each test file is a RefCounted script with methods named test_*. A test fails by
## returning a non-empty String (the failure message). Tests may await (for example
## physics frames). Exit code 0 means all passed.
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
]


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	var failed := 0
	var passed := 0
	for path in TEST_FILES:
		var script: GDScript = load(path)
		if script == null or not script.can_instantiate():
			failed += 1
			printerr("FAIL %s: script did not load" % path)
			continue
		var suite = script.new()
		if suite.has_method("setup"):
			suite.setup(self)
		for m in suite.get_method_list():
			var name: String = m["name"]
			if not name.begins_with("test_"):
				continue
			var result = await suite.call(name)
			if result is String and result != "":
				failed += 1
				printerr("FAIL %s::%s: %s" % [path.get_file(), name, result])
			else:
				passed += 1
	# Let freed scenes leave the tree so audio playbacks are released before exit.
	for i in 3:
		await process_frame
	await create_timer(0.3).timeout
	print("godot tests: %d passed, %d failed" % [passed, failed])
	quit(1 if failed or passed == 0 else 0)
