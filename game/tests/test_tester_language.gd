extends RefCounted
## D-050 tester English switch: engine UI labels, content strings and the pause menu row.
## Every test leaves the switch off.

const SCENE := "res://scenes/testing_village/movement_test.tscn"

var tree: SceneTree


func setup(t: SceneTree) -> void:
	tree = t


func _spawn() -> Node:
	var s: Node = load(SCENE).instantiate()
	var repo := ProjectSettings.globalize_path("res://").path_join("..").simplify_path()
	s.content_roots = PackedStringArray([repo.path_join("tests/fixtures/packs"), repo.path_join("content")])
	s.settings_path = ""
	tree.root.add_child(s)
	return s


func test_ui_labels_follow_the_switch() -> String:
	var msg := ""
	TesterLanguage.english = false
	TesterLanguage.menus_spanish = true
	if TesterLanguage.ui("Guardar partida") != "Guardar partida":
		msg += "off with Spanish menus should keep Spanish; "
	TesterLanguage.english = true
	if not TesterLanguage.available():
		TesterLanguage.english = false
		return "tests run in a debug build, so the switch should be available"
	if TesterLanguage.ui("Guardar partida") != "Save game":
		msg += "on should show English; "
	if TesterLanguage.ui("zz sin traducción") != TesterLanguage.MISSING + "zz sin traducción":
		msg += "missing English should be marked; "
	TesterLanguage.english = false
	TesterLanguage.menus_spanish = false
	return msg


func test_content_text_shows_english_or_marker() -> String:
	var r := ContentRegistry.new()
	r.strings = {"es-MX": {"k.both": "hola", "k.es": "solo"}, "en": {"k.both": "hello"}}
	var msg := ""
	if r.text("k.both") != "hola":
		msg += "off: %s; " % r.text("k.both")
	TesterLanguage.english = true
	if r.text("k.both") != "hello":
		msg += "on: %s; " % r.text("k.both")
	if r.text("k.es") != TesterLanguage.MISSING + "solo":
		msg += "missing gloss: %s; " % r.text("k.es")
	if r.text("k.none") != TesterLanguage.MISSING + "[k.none]":
		msg += "missing key: %s; " % r.text("k.none")
	TesterLanguage.english = false
	return msg


func test_menu_row_switches_ui_and_dialogue() -> String:
	var s := _spawn()
	await tree.process_frame
	var msg := ""
	s.open_menu()
	if not PauseMenu.TESTER_ITEM in s.menu.items:
		msg += "test build menu lacks the switch row; "
	if s.menu.labels.get("save") != "Save game":
		msg += "default menus should be English (D-051); "
	s._on_menu(PauseMenu.TESTER_ITEM)
	if not TesterLanguage.active():
		msg += "row did not turn the switch on; "
	s._refresh_menu()
	if s.menu.labels.get("save") != "Save game" or s.menu.labels.get("close") != "Back":
		msg += "menu not English: %s; " % [s.menu.labels.get("save")]
	if s.menu.labels.get(PauseMenu.TESTER_ITEM) != "Tester English: on":
		msg += "switch label %s; " % s.menu.labels.get(PauseMenu.TESTER_ITEM)
	# Every content string the registry shows is English while the switch is on.
	var en: Dictionary = s.registry.strings.get("en", {})
	for key in s.registry.strings.get("es-MX", {}):
		var t: String = s.registry.text(key)
		if en.has(key) and t != str(en[key]):
			msg += "%s not English; " % key
			break
	if s.panel.input.placeholder_text != "Type in Spanish...":
		msg += "placeholder %s; " % s.panel.input.placeholder_text
	if s.panel._button_label("exit") != "Leave":
		msg += "panel button %s; " % s.panel._button_label("exit")
	s._on_menu(PauseMenu.TESTER_ITEM)
	if TesterLanguage.english:
		msg += "row did not turn the switch off; "
	TesterLanguage.english = false
	s.menu.close()
	s.queue_free()
	return msg


## D-051 player menu language: English menus by default in every build, Spanish by choice from
## the pause menu (saved), labels only; content keeps its authored locale. In a simulated
## release build the tester switch is not offered or honoured but the menu language is.
func test_player_menu_language_default_english_and_spanish_option() -> String:
	var msg := ""
	TesterLanguage.english = false
	TesterLanguage.menus_spanish = false
	TesterLanguage.simulate_release = true
	var s := _spawn()
	await tree.process_frame
	s.open_menu()
	if PauseMenu.TESTER_ITEM in s.menu.items:
		msg += "release build lists the tester switch; "
	if not "menus_spanish" in s.menu.items:
		msg += "menu language row missing; "
	if s.menu.labels.get("save") != "Save game" or s.menu.labels.get("menus_spanish") != "Menus: English":
		msg += "release default not English: %s; " % s.menu.labels.get("save")
	if s.panel.input.placeholder_text != "Type in Spanish...":
		msg += "placeholder %s; " % s.panel.input.placeholder_text
	if s.panel._button_label("exit") != "Leave":
		msg += "panel button %s; " % s.panel._button_label("exit")
	# Content is not translated by the menu language.
	var es: Dictionary = s.registry.strings.get("es-MX", {})
	for key in es:
		if s.registry.text(key) != str(es[key]):
			msg += "menu language changed content %s; " % key
			break
	s._on_menu("menus_spanish")
	s._refresh_menu()
	if not s.settings.get_flag("menus_spanish") or s.menu.labels.get("save") != "Guardar partida":
		msg += "Spanish menus not applied: %s; " % s.menu.labels.get("save")
	if s.menu.labels.get("menus_spanish") != "Menús: español" or s.panel.input.placeholder_text != "Escribe en español...":
		msg += "Spanish labels %s / %s; " % [s.menu.labels.get("menus_spanish"), s.panel.input.placeholder_text]
	s.settings.set_flag("tester_english", true)
	s.apply_settings()
	if TesterLanguage.active() or s.registry.text(es.keys()[0]) != str(es.values()[0]):
		msg += "release honoured the tester switch; "
	s._on_menu("menus_spanish")
	s._refresh_menu()
	if s.menu.labels.get("save") != "Save game":
		msg += "switching back did not restore English; "
	s.menu.close()
	s.queue_free()
	TesterLanguage.simulate_release = false
	TesterLanguage.english = false
	TesterLanguage.menus_spanish = false
	return msg


## D-051 persistence: the menu language is saved in ui_settings.cfg and read back.
func test_menu_language_persists() -> String:
	var path := "user://test_ui_settings_d051.cfg"
	DirAccess.remove_absolute(ProjectSettings.globalize_path(path))
	var a := UiSettings.new().load_file(path)
	if a.get_flag("menus_spanish"):
		return "default should be English menus"
	a.set_flag("menus_spanish", true)
	var b := UiSettings.new().load_file(path)
	DirAccess.remove_absolute(ProjectSettings.globalize_path(path))
	return "" if b.get_flag("menus_spanish") else "menu language not saved"
