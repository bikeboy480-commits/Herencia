extends RefCounted
## FieldGuide runtime and screen: layers, links, partial discovery, new marks, saves (T-11c).
## Checks use IDs and counts; content text is never compared.

var reg: ContentRegistry


func setup(_t: SceneTree) -> void:
	reg = ContentRegistry.new()
	reg.load_pack(ProjectSettings.globalize_path("res://").path_join("../content/pueblo_de_pruebas").simplify_path())


## First entry with an evidence part that contradicts an original part: [entry, evidence, original].
func _contradiction() -> Array:
	for id in reg.guide_entries:
		for ev in reg.guide_entries[id].get("evidence", []):
			if not ev.get("contradicts", []).is_empty():
				return [id, str(ev["id"]), str(ev["contradicts"][0])]
	return []


func test_undiscovered_entries_are_hidden() -> String:
	var g := FieldGuide.new(reg, GameState.new(reg))
	if not g.entries().is_empty() or not g.entry_view("pdp.fg.criatura_a").is_empty():
		return "undiscovered entry visible"
	return ""


func test_partial_discovery_and_locked_counts() -> String:
	var st := GameState.new(reg)
	var g := FieldGuide.new(reg, st)
	var c := _contradiction()
	if c.is_empty():
		return "sample pack has no contradicting evidence"
	st.apply([{"op": "unlock_guide", "entry": c[0], "part": c[2]}])
	var v := g.entry_view(c[0])
	var e: Dictionary = reg.guide_entries[c[0]]
	var msg := ""
	if v["layers"]["original"].size() != 1 or v["layers"]["evidence"].size() != 0:
		msg += "layers %d/%d; " % [v["layers"]["original"].size(), v["layers"]["evidence"].size()]
	if v["locked"]["evidence"] != e.get("evidence", []).size():
		msg += "locked evidence %d; " % v["locked"]["evidence"]
	if v["layers"]["original"][0]["contested"]:
		msg += "contested by a locked part; "
	var listed: Array = g.entries()
	if listed.size() != 1 or listed[0]["unlocked"] != 1 or not listed[0]["new"]:
		msg += "list %s; " % [listed]
	return msg


func test_contradiction_keeps_both_parts() -> String:
	var st := GameState.new(reg)
	var g := FieldGuide.new(reg, st)
	var c := _contradiction()
	st.apply([{"op": "unlock_guide", "entry": c[0], "part": c[2]}, {"op": "unlock_guide", "entry": c[0], "part": c[1]}])
	var v := g.entry_view(c[0])
	var msg := ""
	var orig: Dictionary = v["layers"]["original"][0]
	if not orig["contested"] or orig["contested_by"] != [c[1]]:
		msg += "original not contested: %s; " % [orig["contested_by"]]
	if v["layers"]["evidence"][0]["contradicts"] != [c[2]]:
		msg += "evidence link %s; " % [v["layers"]["evidence"][0]["contradicts"]]
	if v["layers"]["original"].size() != 1:
		msg += "original part removed by contradiction; "
	return msg


func test_revised_links_only_unlocked_evidence() -> String:
	var st := GameState.new(reg)
	var g := FieldGuide.new(reg, st)
	for id in reg.guide_entries:
		for rv in reg.guide_entries[id].get("revised", []):
			st.apply([{"op": "unlock_guide", "entry": id, "part": str(rv["id"])}])
			var v := g.entry_view(id)
			if not v["layers"]["revised"][0]["based_on"].is_empty():
				return "based_on lists locked evidence"
			st.apply([{"op": "unlock_guide", "entry": id, "part": str(rv["based_on"][0])}])
			v = g.entry_view(id)
			if v["layers"]["revised"][0]["based_on"] != [str(rv["based_on"][0])]:
				return "based_on %s" % [v["layers"]["revised"][0]["based_on"]]
			return ""
	return "sample pack has no revised part"


func test_seen_marks_and_save_round_trip() -> String:
	var st := GameState.new(reg)
	var g := FieldGuide.new(reg, st)
	var c := _contradiction()
	st.apply([{"op": "unlock_guide", "entry": c[0], "part": c[2]}])
	var msg := ""
	if g.new_count() != 1:
		msg += "new count %d; " % g.new_count()
	g.mark_seen(c[0])
	if g.new_count() != 0 or g.entry_view(c[0])["layers"]["original"][0]["new"]:
		msg += "still new after viewing; "
	st.apply([{"op": "unlock_guide", "entry": c[0], "part": c[1]}])
	if g.new_count() != 1:
		msg += "new part not flagged; "
	var saves := SaveSystem.new(st)
	saves.register_system(FieldGuide.SYSTEM_ID, g.to_dict, g.load_dict)
	var snap := saves.snapshot("1")
	var st2 := GameState.new(reg)
	var g2 := FieldGuide.new(reg, st2)
	var loads := SaveSystem.new(st2)
	loads.register_system(FieldGuide.SYSTEM_ID, g2.to_dict, g2.load_dict)
	if not loads.load_data(snap):
		return msg + "load failed %s" % loads.errors
	if g2.new_count() != 1 or not g2.is_unlocked(c[0], c[1]):
		msg += "after load: new %d; " % g2.new_count()
	return msg


func test_manifestations_and_sealed_summary() -> String:
	var r := ContentRegistry.new()
	r.load_pack(ProjectSettings.globalize_path("res://").path_join("../content/pueblo_de_pruebas").simplify_path())
	var e: Dictionary = r.guide_entries["pdp.fg.criatura_a"]
	e["manifestations"] = [{"id": "m1", "when": {"op": "flag", "flag": "pdp.flag.met_vendor", "value": true}}]
	var st := GameState.new(r)
	var g := FieldGuide.new(r, st)
	var msg := ""
	if not g.active_manifestations("pdp.fg.criatura_a").is_empty():
		msg += "manifestation active too early; "
	st.apply([{"op": "set_flag", "flag": "pdp.flag.met_vendor", "value": true},
		{"op": "unlock_guide", "entry": "pdp.fg.criatura_a"}])
	if g.active_manifestations("pdp.fg.criatura_a") != ["m1"]:
		msg += "manifestation not active; "
	if g.debug_summary()[0]["entry"] != "pdp.fg.criatura_a":
		msg += "public entry hashed; "
	r.packs["pueblo_de_pruebas"]["manifest"] = r.packs["pueblo_de_pruebas"]["manifest"].duplicate()
	r.packs["pueblo_de_pruebas"]["manifest"]["visibility"] = "sealed"
	var s: String = g.debug_summary()[0]["entry"]
	if not s.begins_with("sealed:") or s.length() != 17 or s.contains("criatura"):
		msg += "sealed entry not hashed: %s; " % s
	return msg


func test_screen_lists_selects_and_scrolls() -> String:
	var st := GameState.new(reg)
	var g := FieldGuide.new(reg, st)
	for id in reg.guide_entries:
		st.apply([{"op": "unlock_guide", "entry": id}])
		for layer in FieldGuide.LAYERS:
			for p in reg.guide_entries[id].get(layer, []):
				st.apply([{"op": "unlock_guide", "entry": id, "part": str(p["id"])}])
	var screen := FieldGuideScreen.new(g)
	screen.open()
	var msg := ""
	if screen.list.size() != reg.guide_entries.size():
		msg += "list %d; " % screen.list.size()
	if screen.lines.is_empty():
		msg += "no page lines; "
	if g.new_count() != reg.guide_entries.size() - 1:
		msg += "opening did not mark the first entry seen (%d new); " % g.new_count()
	var tap := func(pos: Vector2):
		for pressed in [true, false]:
			var ev := InputEventScreenTouch.new()
			ev.position = pos
			ev.pressed = pressed
			screen.handle_touch(ev)
	tap.call(Vector2(screen.row_rect(1).get_center()))
	if screen.selected != 1:
		msg += "tap did not select row 1; "
	var closed := [false]
	screen.closed.connect(func(): closed[0] = true)
	tap.call(Vector2(screen.close_rect().get_center()))
	if screen.visible or not closed[0]:
		msg += "close button; "
	screen.free()
	return msg


## Unlocks an entry with all text parts plus the given illustration IDs, opens the screen on it.
func _screen_with(art: Array) -> Array:
	var st := GameState.new(reg)
	var g := FieldGuide.new(reg, st)
	var id := ""
	for eid in reg.guide_entries:
		if not reg.guide_entries[eid].get("illustrations", []).is_empty():
			id = eid
			break
	st.apply([{"op": "unlock_guide", "entry": id}])
	for layer in FieldGuide.LAYERS:
		for p in reg.guide_entries[id].get(layer, []):
			st.apply([{"op": "unlock_guide", "entry": id, "part": str(p["id"])}])
	for a in art:
		st.apply([{"op": "unlock_guide", "entry": id, "part": a}])
	var screen := FieldGuideScreen.new(g)
	screen.open()
	for i in screen.list.size():
		if screen.list[i]["id"] == id:
			screen._select(i)
	return [screen, id]


func _asset_of(id: String, art_id: String) -> String:
	for il in reg.guide_entries[id]["illustrations"]:
		if il["id"] == art_id:
			return str(il["asset"]).get_file()
	return ""


func test_screen_draws_most_advanced_plate() -> String:
	var msg := ""
	# No illustration unlocked: no plate, no reserved rows.
	var r: Array = _screen_with([])
	var s: FieldGuideScreen = r[0]
	if s.plate != null or s.plate_line != -1:
		msg += "plate without unlock; "
	var plain := s.lines.size()
	s.free()
	# Both unlock orders end on the player plate; original alone shows the original.
	for order in [["art_original"], ["art_original", "art_player"], ["art_player", "art_original"], ["art_player"]]:
		r = _screen_with(order)
		s = r[0]
		var want := _asset_of(r[1], "art_player" if "art_player" in order else "art_original")
		if s.plate == null:
			msg += "%s: no plate; " % [order]
			s.free()
			continue
		if s._textures.keys()[0].get_file() != want:
			msg += "%s: wrong plate; " % [order]
		if s.plate.get_width() != 352 or s.plate.get_height() != 264:
			msg += "plate size %s; " % s.plate.get_size()
		var rect := s.plate_rect()
		if int(rect.position.x) != 235:
			msg += "plate x %d; " % int(rect.position.x)
		if s.lines.size() != plain + 1 + s.plate_rows() or s.plate_rows() * FieldGuideScreen.LINE_H < 264:
			msg += "%s: rows %d lines %d vs %d; " % [order, s.plate_rows(), s.lines.size(), plain]
		s.free()
	# Scroll bounds and clipping: the visible part always stays inside PAGE and maps 1:1.
	r = _screen_with(["art_player"])
	s = r[0]
	if s.max_scroll() <= 0:
		msg += "page with plate does not scroll; "
	var page := Rect2(FieldGuideScreen.PAGE)
	for sc in range(0, s.max_scroll() + 1):
		s.scroll = sc
		var pv := s.plate_visible()
		if pv.is_empty():
			continue
		if not page.encloses(pv[0]) or pv[0].size != pv[1].size:
			msg += "clip at scroll %d; " % sc
		if pv[1].position.x < 0 or pv[1].position.y < 0 or pv[1].end.y > 264:
			msg += "region at scroll %d; " % sc
	# At the bottom, the last text line is on screen.
	s.scroll = s.max_scroll()
	if s.scroll + s.visible_lines() < s.lines.size():
		msg += "last line unreachable; "
	s.free()
	return msg
