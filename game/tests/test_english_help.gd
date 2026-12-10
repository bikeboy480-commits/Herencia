extends RefCounted
## D-052 English meaning help on Spanish dialogue, on the spoiler-free Pueblo de Pruebas pack:
## runner views carry the pack's `en` text (selected variant, inherited prompt, visible options),
## the panel shows it after the Spanish without changing indices, typed text or state, it fits
## at 11 and 22 px, in touch mode and in the compact typing view, and an answer typed while it
## is on counts as supported. Every test leaves the tester switch and the menu language off.

const SCENE := "res://scenes/testing_village/movement_test.tscn"

var tree: SceneTree
var reg: ContentRegistry


func setup(t: SceneTree) -> void:
	tree = t
	reg = ContentRegistry.new()
	reg.load_pack(ProjectSettings.globalize_path("res://").path_join("../content/pueblo_de_pruebas").simplify_path())


func _en(key: String) -> String:
	return str(reg.strings.get("en", {}).get(key, ""))


func _spawn() -> Node:
	var s: Node = load(SCENE).instantiate()
	var repo := ProjectSettings.globalize_path("res://").path_join("..").simplify_path()
	s.content_roots = PackedStringArray([repo.path_join("tests/fixtures/packs"), repo.path_join("content")])
	s.settings_path = ""
	tree.root.add_child(s)
	return s


func _inside(p: DialoguePanel) -> String:
	for r in p.content_rects():
		if not Rect2i(p.panel_rect).encloses(r):
			return "row %s outside panel; " % r
	return ""


## Touch footer text must end before the leftmost footer button.
func _footer_clear(p: DialoguePanel) -> String:
	if not p.touch_mode or p.compact:
		return ""
	var left := p.panel_rect.end.x
	for b in p.footer_buttons().values():
		left = mini(left, b.position.x)
	var end := p.panel_rect.position.x + DialoguePanel.PAD + p._w(p._footer(p.on_last_page()))
	return "" if end <= left - 2 else "footer text runs into buttons (%d > %d); " % [end, left]


func test_runner_glosses_lines_prompts_and_options() -> String:
	var msg := ""
	var r := DialogueRunner.new(reg, GameState.new(reg))
	r.start("pdp.dlg.tienda")
	if r.view.get("text_en") != _en("pdp.str.tienda_saludo_1") or r.view["text_en"] == "":
		msg += "line gloss; "
	r.advance()
	if r.view.get("kind") != "input" or r.view.get("text_en") != _en("pdp.str.tienda_saludo_1"):
		msg += "inherited prompt lost its English; "
	for h in r.view.get("hints", []):
		if not h.has("text_en"):
			msg += "hint without text_en; "
			break
	r.choose_instead()
	if r.view.get("kind") != "choice":
		return msg + "menu fallback not reached; "
	var en_values: Array = reg.strings.get("en", {}).values()
	for o in r.view["options"]:
		if str(o.get("text_en", "")) == "" or not o["text_en"] in en_values:
			msg += "option %d gloss; " % o["index"]
	if r.view.get("text_en", "") == "":
		msg += "choice prompt gloss; "
	# Home-language locale and the tester switch: nothing to add.
	if reg.gloss("pdp.str.tienda_saludo_1", "en") != "":
		msg += "gloss offered for an English line; "
	TesterLanguage.english = true
	if TesterLanguage.available() and reg.gloss("pdp.str.tienda_saludo_1") != "":
		msg += "gloss offered while the tester switch shows English; "
	TesterLanguage.english = false
	if reg.gloss("pdp.str.no_such_key") != "":
		msg += "gloss for a missing key; "
	return msg


func test_encounter_lines_carry_gloss() -> String:
	var st := GameState.new(reg)
	var e := EncounterRunner.new(reg, st)
	var v := e.start("pdp.enc.puente")
	if v.get("kind") != "line" or str(v.get("text_en", "")) == "":
		return "encounter intro has no English meaning (%s)" % v.get("kind")
	return ""


func _choice_view() -> Dictionary:
	var r := DialogueRunner.new(reg, GameState.new(reg))
	r.start("pdp.dlg.tienda")
	r.advance()
	r.choose_instead()
	return r.view


func test_panel_shows_english_after_spanish_and_keeps_indices() -> String:
	var msg := ""
	var v := _choice_view()
	for large in [false, true]:
		for touch in [false, true]:
			var p := DialoguePanel.new()
			tree.root.add_child(p)
			p.touch_mode = touch
			p.set_large_text(large)
			p.show_view(v)
			var es_lines := p.prompt_lines.duplicate()
			var es_rows := p.reply_rows.size()
			if not p.has_gloss() or (touch and not p.footer_buttons().has("english")):
				msg += "no English control (large %s touch %s); " % [large, touch]
			var got := []
			p.chosen.connect(func(i: int): got.append(i))
			p.set_english_help(true)
			if p.gloss_from != es_lines.size() or p.prompt_lines.slice(0, es_lines.size()) != es_lines:
				msg += "Spanish prompt not kept first; "
			if p.reply_rows.size() <= es_rows:
				msg += "no English option rows; "
			for rr in p.reply_rows:
				if rr["gloss"] and rr["first"]:
					msg += "gloss row marked first; "
					break
			msg += _inside(p) + _footer_clear(p)
			while not p.on_last_page():
				p.page += 1
			p.select(1)
			msg += _inside(p)
			var ev := InputEventKey.new()
			ev.physical_keycode = KEY_E
			ev.pressed = true
			p.handle_key(ev)
			if got != [int(v["options"][1]["index"])]:
				msg += "chose %s, want option index %s; " % [got, v["options"][1]["index"]]
			p.set_english_help(false)
			if p.reply_rows.size() != es_rows or p.gloss_from != -1:
				msg += "turning off left English rows; "
			p.free()
	return msg


## A long line with its English: the line view also uses the empty reply rows, every row stays
## above the footer, and the English is never on a page before its Spanish.
func test_long_line_pages_fit() -> String:
	var msg := ""
	var r := DialogueRunner.new(reg, GameState.new(reg))
	r.start("pdp.dlg.guia")
	for large in [false, true]:
		var p := DialoguePanel.new()
		tree.root.add_child(p)
		p.set_large_text(large)
		p.english_help = true
		p.show_view(r.view)
		if p.page_lines <= p.text_lines:
			msg += "line view did not use the reply rows; "
		for pg in p.pages.size():
			p.page = pg
			for rr in p.content_rects().slice(1, 1 + (p.pages[pg] as Array).size()):
				if rr.end.y > p.footer_y:
					msg += "row %s overlaps the footer (large %s); " % [rr, large]
			msg += _inside(p)
		p.free()
	return msg


func test_toggle_keeps_typed_text_compact_and_touch() -> String:
	var msg := ""
	var r := DialogueRunner.new(reg, GameState.new(reg))
	r.start("pdp.dlg.tienda")
	r.advance()
	var before_attempts: int = r.view["attempts"]
	for spanish_menus in [false, true]:
		TesterLanguage.menus_spanish = spanish_menus
		for large in [false, true]:
			var p := DialoguePanel.new()
			tree.root.add_child(p)
			p.touch_mode = true
			p.set_large_text(large)
			p.show_view(r.view)
			while not p.on_last_page():
				p.page += 1
			p._update_input()
			p.input.text = "buenas"
			msg += _footer_clear(p)
			p.tap(Vector2(p.footer_buttons()["english"].get_center()))
			if not p.english_help or p.input.text != "buenas":
				msg += "tap toggle lost the typed reply or did nothing; "
			msg += _inside(p) + _footer_clear(p)
			for top in [250.0, 200.0, 150.0, 110.0, 80.0]:
				p.fit_above_keyboard(top)
				if p.compact and not p.footer_buttons().has("english"):
					msg += "compact view (kb %d) lost the English control; " % top
				if p.compact and p.gloss_from >= 0 and p.compact_rows > 0 and p.compact_scroll + p.compact_rows < p.prompt_lines.size():
					msg += "compact view not pinned to the English end; "
				msg += _inside(p)
			p.fit_above_keyboard(400.0)
			p.free()
	TesterLanguage.menus_spanish = false
	if r.view["attempts"] != before_attempts or r.state.grants.size() != 0:
		msg += "toggling recorded something; "
	return msg


func test_scene_f2_setting_and_supported_answer() -> String:
	var msg := ""
	var s := _spawn()
	await tree.process_frame
	var p: DialoguePanel = s.panel
	s.start_interaction("pdp.dlg.tienda", "", [s.player])
	if not p.is_open() or not p.has_gloss():
		s.queue_free()
		return "shop line shows no English control"
	var ev := InputEventKey.new()
	ev.physical_keycode = KEY_F2
	ev.pressed = true
	s._input(ev)
	if not p.english_help or not s.settings.get_flag("english_help"):
		msg += "F2 did not turn English meaning on and save it; "
	if p.gloss_from < 0:
		msg += "English not shown on the first Spanish line; "
	p.advanced.emit()
	if s.runner.view.get("kind") != "input" or not p.english_shown():
		msg += "English not kept on the typed prompt; "
	p.input.text_submitted.emit("Buenas tardes")
	var intent := str(s.runner.last_match.get("intent", ""))
	if intent == "" or s.learner.score(intent, "independent_recall") != 0.0 or s.learner.score(intent, "supported_recall") <= 0.0:
		msg += "answer with English shown should count as supported only; "
	s.end_conversation()
	s.settings.set_flag("english_help", false)
	s.queue_free()
	return msg
