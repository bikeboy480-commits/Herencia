extends RefCounted
## First-slice blockout smoke tests (sealed pack `sl1` in herencia-content, beside this repo).
## Skipped when the pack is not checked out (engine CI). Plays the critical route through the
## TD wrapper dialogues with menu choices only (T01), checks interruption (T07), recovery and
## reentry persistence (T04 to T06). Opaque IDs only; failures report codes, never text.

const SCENE := "res://scenes/testing_village/movement_test.tscn"
const Q := "sl1.qst.q01"

var tree: SceneTree
var roots: PackedStringArray
var available := false
## D-052 coverage collected by _drive: Spanish views checked, node keys lacking English meaning.
var gloss_checked := 0
var gloss_missing := PackedStringArray()


func setup(t: SceneTree) -> void:
	tree = t
	var repo := ProjectSettings.globalize_path("res://").path_join("..").simplify_path()
	var content := repo.path_join("../herencia-content/content").simplify_path()
	available = DirAccess.dir_exists_absolute(content.path_join("sl1"))
	roots = PackedStringArray([content, repo.path_join("content")])


func _spawn(canonical_only := false) -> Node:
	var s: Node = load(SCENE).instantiate()
	s.content_roots = PackedStringArray([roots[0]]) if canonical_only else roots
	s.settings_path = ""
	s.saves_root = "user://test_slice_saves"
	s.staging_instant = true
	tree.root.add_child(s)
	return s


func _frames(n := 3) -> void:
	for i in n:
		await tree.process_frame


func _f(s: Node, n: int) -> bool:
	return bool(s.state.flags.get("sl1.flag.f%02d" % n, false))


func _stage(s: Node) -> String:
	var q: Dictionary = s.state.quests.get(Q, {})
	return "%s:%s" % [q.get("status", "inactive"), q.get("stage", "")]


## Plays whatever conversation is open (and scenes that start after it) to the end. `picks`
## gives the option index for each choice in order; 0 when it runs out.
func _drive(s: Node, picks: Array = []) -> void:
	for i in 80:
		await _frames(2)
		if s.staging:
			continue
		if not s.runner.is_active() or not (s.panel.is_open() or s.readable.visible):
			await _frames(2)
			if not s.runner.is_active() and not s.staging:
				return
			continue
		var v: Dictionary = s.runner.view
		_check_gloss(s, v)
		match str(v.get("kind")):
			"line":
				s.panel.advanced.emit()
			"view":
				s.readable.advanced.emit()
			"choice":
				var k: int = picks.pop_front() if not picks.is_empty() else 0
				s.panel.chosen.emit(int(v["options"][k]["index"]))
			_:
				return


## D-052 U02/U04: a Spanish line, prompt or option the player sees must offer English meaning
## (unless its English is the same text). Home-language views must offer none.
func _check_gloss(s: Node, v: Dictionary) -> void:
	if not str(v.get("kind")) in ["line", "choice"]:
		return
	var spanish := not str(s.runner._dialogue.get("locale", ContentRegistry.LOCALE)).begins_with("en")
	var en: Dictionary = s.registry.strings.get("en", {})
	var texts := [[str(v.get("text", "")), str(v.get("text_en", ""))]]
	for o in v.get("options", []):
		texts.append([str(o.get("text", "")), str(o.get("text_en", ""))])
	for t in texts:
		if t[0] == "":
			continue
		gloss_checked += 1
		var same := false
		for e in en.values():
			if str(e).strip_edges().to_lower() == t[0].strip_edges().to_lower():
				same = true
				break
		if spanish and t[1] == "" and not same:
			gloss_missing.append(str(v["node"]))
		elif not spanish and t[1] != "":
			gloss_missing.append("%s(home)" % v["node"])


func test_t01_critical_route_menu_only() -> String:
	if not available:
		print("  (skipped: herencia-content sl1 not checked out)")
		return ""
	var s := _spawn()
	var msg := ""
	gloss_checked = 0
	gloss_missing.clear()
	s.travel("sl1.map.casa_us", "inicio")
	s.state.update_quests()
	if _stage(s) != "active:s01":
		msg += "start %s; " % _stage(s)
	s.start_interaction("sl1.dlg.w01", "", [s.player])
	await _drive(s)
	if not _f(s, 1) or s.map_id != "sl1.map.calle" or _stage(s) != "active:s03":
		msg += "B01-B02: f01 %s map %s stage %s; " % [_f(s, 1), s.map_id, _stage(s)]
	s.start_interaction("sl1.dlg.w03", "", [s.player])
	await _drive(s)
	s.start_interaction("sl1.dlg.w06", "", [s.player])
	await _drive(s)
	if _stage(s) != "active:s05":
		msg += "B03-B05 stage %s; " % _stage(s)
	s.travel("sl1.map.casa", "puerta")
	s.start_interaction("sl1.dlg.w09", "", [s.player])
	await _drive(s)
	if s.map_id != "sl1.map.bosque" or _stage(s) != "active:s06":
		msg += "B06 sleep: map %s stage %s; " % [s.map_id, _stage(s)]
	s.start_interaction("sl1.dlg.w12", "", [s.player])
	await _drive(s)
	s.start_interaction("sl1.dlg.w17", "", [s.player])
	await _drive(s)
	if not _f(s, 7) or not _f(s, 8) or _stage(s) != "active:s08":
		msg += "B10-B11: f07 %s f08 %s stage %s; " % [_f(s, 7), _f(s, 8), _stage(s)]
	s.start_interaction("sl1.dlg.w20", "", [s.player])
	await _drive(s)
	if s.map_id != "sl1.map.casa" or _stage(s) != "active:s09" or _f(s, 9):
		msg += "B12-B13: map %s stage %s f09 %s; " % [s.map_id, _stage(s), _f(s, 9)]
	# B14: readiness after one dream is below the threshold; rest (D-044) until ready.
	var uses := 0
	while not s.world.can_dream() and uses < 8:
		s.start_interaction("sl1.dlg.w10", "", [s.player])
		await _drive(s)
		uses += 1
	if not s.world.can_dream():
		msg += "rest did not restore readiness; "
	s.start_interaction("sl1.dlg.w09", "", [s.player])
	await _drive(s)
	if s.map_id != "sl1.map.bosque" or _stage(s) != "completed:s10" or not _f(s, 10):
		msg += "B16 reentry: map %s stage %s; " % [s.map_id, _stage(s)]
	if s.state.grants.size() > 6:
		msg += "unexpected grants %d; " % s.state.grants.size()
	print("  T01 D-052: %d displayed texts checked, %d without English meaning" % [gloss_checked, gloss_missing.size()])
	if not gloss_missing.is_empty():
		msg += "no English meaning at %s; " % ", ".join(gloss_missing.slice(0, 5))
	s.queue_free()
	return msg


func test_t07_interruptions_never_commit_or_lose_state() -> String:
	if not available:
		return ""
	var s := _spawn()
	var msg := ""
	s.travel("sl1.map.casa_us", "inicio")
	s.state.update_quests()
	s.start_interaction("sl1.dlg.w01", "", [s.player])
	await _frames(2)
	s.end_conversation()
	await _frames(3)
	if _f(s, 1) or _stage(s) != "active:s01":
		msg += "leaving B01 early committed; "
	# B11 cut short after the handover commit: the prepared state stays, the replay trigger
	# plays the acknowledgment once.
	for n in [1, 2, 3, 4, 5]:
		s.state.flags["sl1.flag.f%02d" % n] = true
	s.state.update_quests()
	s.state.apply([{"op": "sleep", "dream": {"map": "sl1.map.bosque", "spawn": "reentrada"},
		"morning": {"map": "sl1.map.casa", "spawn": "cama"}}])
	s.take_pending_travel()
	await _drive(s)
	s.staging_instant = false  # real staging time, so the scene can be cut mid-stage
	s.start_interaction("sl1.dlg.w17", "", [s.player])
	for i in 6:
		await _frames(2)
		if s.staging:
			break
		if s.runner.view.get("kind") == "line":
			s.panel.advanced.emit()
		elif s.runner.view.get("kind") == "choice":
			s.panel.chosen.emit(0)
	s.end_conversation()
	s.staging_instant = true
	if not _f(s, 7) or _f(s, 8):
		msg += "cut B11: f07 %s f08 %s; " % [_f(s, 7), _f(s, 8)]
	await _drive(s)
	if not _f(s, 8) or s.runner.is_active():
		msg += "replay trigger did not finish B11; "
	var shown := 0
	for o in s.map_objects:
		if o.visible and s.object_of[o].get("conditions", {}).get("flag", "") == "sl1.flag.f07":
			shown += 1
	if shown != 1:
		msg += "prepared props shown %d; " % shown
	s.queue_free()
	return msg


## T03 (D-048): every typed input in a canonical dialogue is an offered branch. For each one:
## "Elegir" reaches its menu choice without recording anything; each match test case that
## expects one of its accepted intents routes to that accept entry's next node; an uncertain
## recognition result goes to on_unclear; gibberish goes to on_unmatched. Reports node keys
## and case IDs only. Passes trivially (with a count) while no canonical input exists yet.
func test_t03_canonical_typed_inputs() -> String:
	if not available:
		return ""
	var s := _spawn()
	var reg: ContentRegistry = s.registry
	var msg := ""
	var inputs := 0
	var cases_run := 0
	for did in reg.dialogues:
		var d: Dictionary = reg.dialogues[did]
		if reg.classification_of_pack(str(d.get("_pack", ""))) != "canonical":
			continue
		var nodes: Dictionary = d.get("_nodes", {})
		for nid in nodes:
			var n: Dictionary = nodes[nid]
			if n.get("type") != "input":
				continue
			inputs += 1
			var key := "%s#%s" % [did, nid]
			if not n.has("menu"):
				msg += "%s: no menu; " % key
				continue
			var intents: Array = []
			for a in n.get("accept", []):
				intents.append(str(a.get("intent", "")))
			# Elegir: menu choice, nothing recorded.
			var r := _runner_at(s, d, nid)
			var v := r.choose_instead()
			if v.get("kind") != "choice" or not str(v.get("node", "")).ends_with("#" + str(n["menu"])):
				msg += "%s: Elegir went to %s; " % [key, v.get("node", "")]
			if not s.state.learner.items.is_empty():
				msg += "%s: Elegir recorded evidence; " % key
			# Uncertain recognition and gibberish.
			r = _runner_at(s, d, nid)
			r.submit("xq", true)
			if not r.trace.has("%s#%s" % [did, n["on_unclear"]]):
				msg += "%s: uncertain did not reach on_unclear; " % key
			r = _runner_at(s, d, nid)
			r.submit("qqqq zzzz")
			if not r.trace.has("%s#%s" % [did, n["on_unmatched"]]):
				msg += "%s: gibberish did not reach on_unmatched; " % key
			# Match tests for the accepted intents route to their entries.
			var covered := {}
			for doc in reg.match_tests:
				for c in doc["cases"]:
					var want := str(c["expect"].get("intent", ""))
					if not intents.has(want):
						continue
					var entry: Dictionary = n["accept"][intents.find(want)]
					if entry.has("slots") or entry.has("conditions"):
						covered[want] = true
						continue  # slot or condition routing: covered by the dialogue's own trace tests
					r = _runner_at(s, d, nid)
					r.submit(str(c["input"]))
					cases_run += 1
					if not r.trace.has("%s#%s" % [did, entry["next"]]):
						msg += "%s: case %s did not route; " % [key, c["id"]]
					covered[want] = true
			for want in intents:
				if not covered.has(want):
					msg += "%s: no match test for an accepted intent; " % key
	print("  T03: %d canonical inputs, %d routed cases" % [inputs, cases_run])
	s.queue_free()
	return msg


## Batch 03 match coverage: every match test case of every canonical pack, run through the
## runtime IntentMatcher with the case's own candidates (or, without candidates, the intents of
## the case's pack and its dependencies). Covers the `unclear` cases the Python validator still
## skips (T-6), so validator plus runtime account for every case. Reports case IDs only.
func test_canonical_match_tests_runtime() -> String:
	if not available:
		return ""
	var s := _spawn()
	var reg: ContentRegistry = s.registry
	var m := IntentMatcher.new(reg)
	var msg := ""
	var n := 0
	var unclear := 0
	for doc in reg.match_tests:
		var pid := str(doc["pack"])
		if reg.classification_of_pack(pid) != "canonical":
			continue
		var scope := [pid]
		for dep in reg.packs.get(pid, {}).get("manifest", {}).get("dependencies", []):
			scope.append(str(dep.get("id", dep)) if dep is Dictionary else str(dep))
		var pool: Array = []
		for iid in reg.intents:
			if str(reg.intents[iid].get("_pack", "")) in scope:
				pool.append(iid)
		for c in doc["cases"]:
			n += 1
			var cands: Array = c.get("candidates", pool)
			var r := m.match_text(str(c["input"]), cands)
			var exp: Dictionary = c["expect"]
			var want: String = exp["intent"] if exp.has("intent") else exp["result"]
			var got: String = r["intent"] if r["result"] == "intent" else r["result"]
			if want == "unclear":
				unclear += 1
			if got != want:
				msg += "%s: got %s want %s; " % [c["id"], got, want]
	print("  canonical match tests at runtime: %d cases (%d unclear)" % [n, unclear])
	s.queue_free()
	return msg


## T07 for typed input (Batch 03 pilot contract): at every canonical typed input, leaving the
## conversation (Salir or Back) records no evidence and runs no effect of any accept entry, and
## an uncertain or unmatched answer records no evidence either. Passes with a count while no
## canonical input exists yet.
func test_t07_typed_input_cancel_commits_nothing() -> String:
	if not available:
		return ""
	var s := _spawn()
	var reg: ContentRegistry = s.registry
	var msg := ""
	var inputs := 0
	for did in reg.dialogues:
		var d: Dictionary = reg.dialogues[did]
		if reg.classification_of_pack(str(d.get("_pack", ""))) != "canonical":
			continue
		var nodes: Dictionary = d.get("_nodes", {})
		for nid in nodes:
			if nodes[nid].get("type") != "input":
				continue
			inputs += 1
			var key := "%s#%s" % [did, nid]
			var flags_before: Dictionary = s.state.flags.duplicate(true)
			var grants_before: int = s.state.grants.size()
			var r := _runner_at(s, d, nid)
			r.abort()
			if not s.state.learner.items.is_empty():
				msg += "%s: leaving recorded evidence; " % key
			if s.state.flags != flags_before or s.state.grants.size() != grants_before:
				msg += "%s: leaving changed state; " % key
			for probe in [["xq", true], ["qqqq zzzz", false]]:
				r = _runner_at(s, d, nid)
				r.submit(probe[0], probe[1])
				if not s.state.learner.items.is_empty():
					msg += "%s: %s answer recorded evidence; " % [key, "uncertain" if probe[1] else "unmatched"]
	print("  T07 typed: %d canonical inputs" % inputs)
	s.queue_free()
	return msg


## A runner on a canonical input node with a fresh learner (test-only entry point).
func _runner_at(s: Node, d: Dictionary, node_id: String) -> DialogueRunner:
	s.state.learner = LearnerModel.new(s.registry)
	var r := DialogueRunner.new(s.registry, s.state)
	r._dialogue = d
	r._goto(node_id)
	return r


## T07 (Batch 02/03 wiring): leaving inside the called fragments (w03 -> d004, w06 -> d005, w12 -> d006)
## commits nothing; finishing them commits once. Re-talking after a commit adds nothing.
func test_t07_fragment_cancel_never_commits() -> String:
	if not available:
		return ""
	var s := _spawn()
	var msg := ""
	s.travel("sl1.map.calle", "llegada")
	s.state.flags["sl1.flag.f01"] = true
	s.state.flags["sl1.flag.f02"] = true
	s.state.update_quests()
	for pair in [["sl1.dlg.w03", "sl1.dlg.d004", 3], ["sl1.dlg.w06", "sl1.dlg.d005", 4], ["sl1.dlg.w12", "sl1.dlg.d006", 5]]:
		var entered := false
		s.start_interaction(pair[0], "", [s.player])
		for i in 20:
			await _frames(2)
			var v: Dictionary = s.runner.view
			if str(v.get("node", "")).begins_with(pair[1] + "#"):
				entered = true
				break
			if v.get("kind") == "line":
				s.panel.advanced.emit()
			elif v.get("kind") == "choice":
				s.panel.chosen.emit(int(v["options"][0]["index"]))
			else:
				break
		s.end_conversation()
		await _frames(3)
		if not entered:
			msg += "%s did not reach its fragment; " % pair[0]
		if _f(s, pair[2]):
			msg += "leaving %s committed f%02d; " % [pair[1], pair[2]]
		s.start_interaction(pair[0], "", [s.player])
		await _drive(s)
		if not _f(s, pair[2]):
			msg += "finishing %s did not commit f%02d; " % [pair[0], pair[2]]
		var grants: int = s.state.grants.size()
		s.start_interaction(pair[0], "", [s.player])
		await _drive(s)
		if s.state.grants.size() != grants:
			msg += "re-talk to %s granted again; " % pair[0]
	s.queue_free()
	return msg


## T09/T02 (Batch 03 wiring): the B07 object starts the nonverbal observation encounter. Each
## observation quietly unlocks only its own evidence plus the original page (no new marker,
## D-035); withdrawing keeps what was observed, sets no flag and costs no Lucidity; a revisit
## completes the rest. The Guide's original page uses the same text key as the B06 view.
func test_t09_observation_encounter_wiring() -> String:
	if not available:
		return ""
	var s := _spawn()
	var reg: ContentRegistry = s.registry
	var msg := ""
	const E := "sl1.enc.e001"
	const G := "sl1.fg.f01"
	var w14: Dictionary = reg.dialogues.get("sl1.dlg.w14", {})
	var starts := false
	for n in w14.get("nodes", []):
		if n.get("type") == "encounter" and n.get("encounter") == E:
			starts = true
	if not starts:
		msg += "w14 does not start the encounter; ";
	var w08_key := ""
	for n in reg.dialogues.get("sl1.dlg.w08", {}).get("nodes", []):
		if n.get("type") == "view":
			w08_key = str(n.get("text", ""))
	var entry: Dictionary = reg.guide_entries.get(G, {})
	if entry.get("original", [{}])[0].get("text", "") != w08_key:
		msg += "original page key differs from the B06 view; "
	for n in [1, 2, 3, 4]:
		s.state.flags["sl1.flag.f%02d" % n] = true
	s.state.update_quests()
	var flags_before: Dictionary = s.state.flags.duplicate(true)
	var luc: int = s.world.lucidity
	var r: EncounterRunner = s.encounter_runner
	r.start(E)
	while r.view.get("kind") == "line":
		r.advance()
	r.choose(0)  # observar
	while r.view.get("kind") == "line":
		r.advance()
	if not (s.guide.is_unlocked(G, "p01") and s.guide.is_unlocked(G, "p02")) or s.guide.is_unlocked(G, "p03"):
		msg += "first observation unlocked the wrong parts; "
	if s.guide.new_count() != 0:
		msg += "quiet parts showed a new marker; "
	r.choose(1)  # retirarse
	while r.view.get("kind") == "line":
		r.advance()
	if r.outcome != "r02":
		msg += "withdraw outcome %s; " % r.outcome
	if not s.guide.is_unlocked(G, "p02"):
		msg += "withdrawing lost the observation; "
	if s.state.flags != flags_before or s.world.lucidity != luc:
		msg += "observation changed flags or Lucidity; "
	r.start(E)
	for k in 6:
		while r.view.get("kind") == "line":
			r.advance()
		if r.outcome != "" or r.view.get("kind") != "choice":
			break
		r.choose(0)
	if r.outcome != "r01" or not s.guide.is_unlocked(G, "p03"):
		msg += "revisit did not complete: %s; " % r.outcome
	if s.state.flags != flags_before:
		msg += "completing set a flag; "
	s.queue_free()
	return msg


## D-054 framing: for every map object with a sprite, from every free cell where talking would
## inspect it, the conversation fits and the sprite's whole frame (and the player's) is on
## screen above the panel with 10 px clearance. Counts only; passes while no object has a sprite.
func test_object_sprites_framed_from_every_inspect_cell() -> String:
	if not available:
		return ""
	var s := _spawn()
	var reg: ContentRegistry = s.registry
	var msg := ""
	var checked := 0
	for map_id in reg.maps:
		var objs: Array = reg.maps[map_id].get("objects", []).filter(func(o): return o.has("sprite"))
		if objs.is_empty():
			continue
		for t in reg.maps[map_id].get("triggers", []):
			s.state.grants["%s.%s" % [map_id, t.get("id", "")]] = true
		s.travel(map_id, "")
		await _frames(2)
		s.end_conversation()
		for o in s.map_objects:
			var e: Dictionary = s.object_of[o]
			if not e.has("sprite") or not o.visible:
				continue
			var spr = s.object_parts[o]["node"]
			if not spr is Sprite2D:
				msg += "%s.%s sprite not drawn; " % [map_id, e["id"]]
				continue
			var c0 := Vector2i(int(e["cell"][0]), int(e["cell"][1]))
			for y in range(c0.y - 3, c0.y + 4):
				for x in range(c0.x - 3, c0.x + 6):
					var c := Vector2i(x, y)
					if s.builder.is_solid(c) or s._object_rect(o).has_point(c * 32 + Vector2i(16, 16)):
						continue
					s.player.position = GridMapBuilder.feet_of(c)
					if s.nearest_object() != o:
						continue
					var f: Dictionary = s.toggle_conversation()
					checked += 1
					if not f.get("fits", false):
						msg += "%s.%s does not fit from %s; " % [map_id, e["id"], c]
					else:
						var cam: Vector2 = s.camera.global_position - Vector2(320, 180)
						var r: Rect2i = o.get_meta("frame_rect")
						var tl: Vector2 = o.global_position + Vector2(r.position) - cam
						var pt: Vector2 = s.player.global_position + Vector2(-24, -60) - cam
						for box in [Rect2(tl, Vector2(r.size)), Rect2(pt, Vector2(48, 64))]:
							if box.position.x < 0 or box.position.y < 0 or box.end.x > 640 or box.end.y > 186:
								msg += "%s.%s frame off screen from %s; " % [map_id, e["id"], c]
					s.end_conversation()
	print("  object sprite framing: %d inspect cells" % checked)
	s.queue_free()
	return msg


## T07 for typed input inside a called fragment (Batch 03 pilot): for every canonical input in
## a fragment, play its wrapper to the input (taking the option that opens it), leave there and
## check the wrapper's commit did not run; then reach it again, take "Elegir", finish, and check
## the commit ran once. Wrappers are found by their `call` nodes. Passes with a count while no
## such input exists.
func test_t07_typed_pilot_cancel_then_menu_commits_once() -> String:
	if not available:
		return ""
	var s := _spawn()
	var reg: ContentRegistry = s.registry
	var msg := ""
	var checked := 0
	for fid in reg.dialogues:
		var f: Dictionary = reg.dialogues[fid]
		if not f.get("fragment", false) or reg.classification_of_pack(str(f.get("_pack", ""))) != "canonical":
			continue
		var input_id := ""
		for n in f.get("nodes", []):
			if n.get("type") == "input":
				input_id = str(n["id"])
		if input_id == "":
			continue
		for wid in reg.dialogues:
			var calls := false
			for n in reg.dialogues[wid].get("nodes", []):
				if n.get("type") == "call" and n.get("dialogue") == fid:
					calls = true
			if not calls:
				continue
			checked += 1
			s.travel("sl1.map.calle", "llegada")
			for k in [1, 2]:
				s.state.flags["sl1.flag.f%02d" % k] = true
			s.state.update_quests()
			var flags0: Dictionary = s.state.flags.duplicate(true)
			var grants0: int = s.state.grants.size()
			if not await _reach_input(s, wid, fid, input_id):
				msg += "%s: input not reached; " % wid
				continue
			s.end_conversation()
			await _frames(3)
			if s.state.flags != flags0 or s.state.grants.size() != grants0:
				msg += "%s: leaving at the input committed; " % wid
			if not await _reach_input(s, wid, fid, input_id):
				msg += "%s: input not reached again; " % wid
				continue
			s.panel.menu_requested.emit()
			await _drive(s)
			var changed := 0
			for key in s.state.flags:
				if s.state.flags[key] != flags0.get(key, false):
					changed += 1
			if changed == 0:
				msg += "%s: finishing through the menu did not commit; " % wid
			var after: int = s.state.grants.size()
			s.start_interaction(wid, "", [s.player])
			await _drive(s)
			if s.state.grants.size() != after:
				msg += "%s: re-talk granted again; " % wid
	print("  T07 typed pilot: %d wrapper/input pairs" % checked)
	s.queue_free()
	return msg


func _reach_input(s: Node, wid: String, fid: String, input_id: String) -> bool:
	s.start_interaction(wid, "", [s.player])
	for i in 30:
		await _frames(2)
		var v: Dictionary = s.runner.view
		var node := str(v.get("node", ""))
		if node == "%s#%s" % [fid, input_id] and v.get("kind") == "input":
			return true
		match str(v.get("kind")):
			"line":
				s.panel.advanced.emit()
			"choice":
				var pick := 0
				var nodes: Dictionary = s.runner._dialogue.get("_nodes", {})
				var here: Dictionary = nodes.get(node.get_slice("#", 1), {})
				var opts: Array = here.get("options", [])
				for k in opts.size():
					if str(opts[k].get("next", "")) == input_id:
						pick = k
				var shown: Array = v["options"]
				var idx := int(shown[0]["index"])
				for o in shown:
					if int(o["index"]) == pick:
						idx = pick
				s.panel.chosen.emit(idx)
			_:
				return false
	return false


## Batch 04 (HQ 7600142676), tester switch OFF, default English menus: everything the player
## sees on the US home map (wrapper and called fragment lines, choices, the notice view and the
## optional inspectable) is English and offers no gloss; the first Spanish interaction on the
## street (B03) offers English meaning (D-052) on its first Spanish line and before its first
## choice; encounter lines carry English meaning. Reports counts and IDs only.
func test_d052_home_english_then_first_spanish_has_meaning() -> String:
	if not available:
		return ""
	TesterLanguage.english = false
	TesterLanguage.menus_spanish = false
	var s := _spawn()
	var reg: ContentRegistry = s.registry
	var msg := ""
	var en_values := {}
	for v in reg.strings.get("en", {}).values():
		en_values[str(v)] = true
	s.travel("sl1.map.casa_us", "inicio")
	s.state.update_quests()
	var seen := {"line": 0, "choice": 0, "view": 0}
	var bad := []
	for d in ["sl1.dlg.d003", "sl1.dlg.w02", "sl1.dlg.w01"]:
		s.start_interaction(d, "", [s.player])
		for i in 80:
			await _frames(2)
			if s.staging:
				continue
			if s.map_id != "sl1.map.casa_us":
				break
			if not s.runner.is_active():
				break
			var v: Dictionary = s.runner.view
			var k := str(v.get("kind"))
			if k in seen:
				seen[k] += 1
				var texts := [str(v.get("text", ""))]
				for o in v.get("options", []):
					texts.append(str(o.get("text", "")))
					if str(o.get("text_en", "")) != "":
						bad.append("%s gloss" % v["node"])
				if k != "view" and str(v.get("text_en", "")) != "":
					bad.append("%s gloss" % v["node"])
				for t in texts:
					if t != "" and not en_values.has(t):
						bad.append("%s not en" % v["node"])
			match k:
				"line": s.panel.advanced.emit()
				"view": s.readable.advanced.emit()
				"choice": s.panel.chosen.emit(int(v["options"][0]["index"]))
				_: break
		if s.runner.is_active() and s.map_id == "sl1.map.casa_us":
			s.end_conversation()
	print("  home views %s" % seen)
	if seen["line"] == 0 or seen["choice"] == 0 or seen["view"] == 0:
		msg += "home route coverage %s; " % seen
	if not bad.is_empty():
		msg += "home not English: %s; " % ", ".join(bad.slice(0, 5))
	if s.map_id != "sl1.map.calle":
		msg += "w01 did not reach the street (%s); " % s.map_id
	# First Spanish interaction on the street.
	await _frames(4)
	if s.runner.is_active():
		s.end_conversation()
	s.player.controllable = true
	s.start_interaction("sl1.dlg.w03", "", [s.player])
	var first_spanish := ""
	var choice_ok := false
	for i in 60:
		await _frames(2)
		if s.staging:
			continue
		if not s.runner.is_active():
			break
		var v: Dictionary = s.runner.view
		var k := str(v.get("kind"))
		if k == "line" and first_spanish == "" and str(v.get("text_en", "")) != "":
			first_spanish = str(v["node"])
			if not s.panel.has_gloss():
				msg += "panel offers no English at %s; " % v["node"]
		if k == "choice":
			var all_glossed := true
			for o in v.get("options", []):
				if str(o.get("text_en", "")) == "" and en_values.has(str(o.get("text", ""))) == false:
					all_glossed = false
			choice_ok = s.panel.has_gloss() and all_glossed
			break
		match k:
			"line": s.panel.advanced.emit()
			"view": s.readable.advanced.emit()
			_: break
	if first_spanish == "":
		msg += "no Spanish line with English meaning before the first B03 choice; "
	elif not choice_ok:
		msg += "first B03 choice lacks English meaning; "
	if s.runner.is_active():
		s.end_conversation()
	# Encounter lines (nonverbal cues included) carry English meaning.
	var r: EncounterRunner = s.encounter_runner
	r.start("sl1.enc.e001")
	if r.view.get("kind") == "line" and str(r.view.get("text_en", "")) == "":
		msg += "e001 first line has no English meaning; "
	r.abort()
	s.queue_free()
	return msg


func _object_visible(s: Node, id: String) -> int:
	for o in s.map_objects:
		if str(s.object_of[o].get("id", "")) == id:
			return 1 if o.visible else 0
	return -1


## Plays the open conversation with an explicit pick per choice node key ("<dialogue>#<node>":
## option index); other choices take the first option. Stops when `stop_at` (a node key prefix)
## is entered. Returns the node keys seen.
func _play(s: Node, picks: Dictionary, stop_at := "") -> PackedStringArray:
	var seen := PackedStringArray()
	for i in 80:
		await _frames(2)
		if s.staging:
			continue
		if not s.runner.is_active() or not (s.panel.is_open() or s.readable.visible):
			await _frames(2)
			if not s.runner.is_active() and not s.staging:
				break
			continue
		var v: Dictionary = s.runner.view
		var node := str(v.get("node", ""))
		seen.append(node)
		if stop_at != "" and node.begins_with(stop_at):
			break
		match str(v.get("kind")):
			"line": s.panel.advanced.emit()
			"view": s.readable.advanced.emit()
			"choice":
				var want: int = picks.get(node, int(v["options"][0]["index"]))
				var shown := false
				for o in v["options"]:
					shown = shown or int(o["index"]) == want
				s.panel.chosen.emit(want if shown else int(v["options"][0]["index"]))
			_: break
	return seen


## Batch 04 integration (DB-004 TD section, HQ 7601326985): w17's positive option calls the B10
## fragment d007 before the existing commit. Leaving inside d007 or declining at w17 leaves f07
## unset; every complete d007 route (both handovers, inaccurate report then recap, voluntary
## recap, repeated recap) returns to w17, sets f07 once, swaps the props, and the ack sets f08;
## re-talking replays the ack without the fragment or a new grant; the state survives save and
## load. Every Spanish line and option of d007 offers English meaning (D-052).
func test_b10_d007_wiring_cancel_commit_once() -> String:
	if not available:
		return ""
	# Canonical packs only, so saves are allowed (no mixed canonical and sandbox content).
	var s := _spawn(true)
	var reg: ContentRegistry = s.registry
	if not reg.dialogues.has("sl1.dlg.d007"):
		s.queue_free()
		print("  (skipped: d007 not in this content checkout)")
		return ""
	var msg := ""
	const W := "sl1.dlg.w17"
	const D := "sl1.dlg.d007"
	var calls := false
	for n in reg.dialogues[W].get("nodes", []):
		if n.get("type") == "call" and n.get("dialogue") == D and n.get("next") == "commit":
			calls = true
	if not calls:
		msg += "w17 does not call d007 before commit; "
	for n in range(1, 7):
		s.state.flags["sl1.flag.f%02d" % n] = true
	s.travel("sl1.map.bosque", "llegada")
	s.state.update_quests()
	await _frames(3)
	var props_before := [_object_visible(s, "preparado"), _object_visible(s, "sin_preparar")]
	# Leave inside the fragment.
	s.start_interaction(W, "", [s.player])
	var seen := await _play(s, {}, D + "#")
	s.end_conversation()
	await _frames(3)
	if not Array(seen).any(func(k): return k.begins_with(D + "#")):
		msg += "positive option did not enter d007; "
	if _f(s, 7) or _f(s, 8):
		msg += "leaving d007 committed; "
	# Decline at w17.
	s.start_interaction(W, "", [s.player])
	seen = await _play(s, {W + "#pide": 1})
	if _f(s, 7) or Array(seen).any(func(k): return k.begins_with(D + "#")):
		msg += "declining committed or entered d007; "
	# Each complete route through d007, on a fresh state each time.
	var d7: Dictionary = reg.dialogues[D]
	var choice_node := ""
	for n in d7.get("nodes", []):
		if n.get("type") == "choice":
			choice_node = "%s#%s" % [D, n["id"]]
	var routes := [[0], [1], [2, 0], [3, 1], [3, 2, 0]]
	var grants_once := -1
	for route in routes:
		s.state.flags["sl1.flag.f07"] = false
		s.state.flags["sl1.flag.f08"] = false
		var before: int = s.state.grants.size()
		var queue: Array = route.duplicate()
		s.start_interaction(W, "", [s.player])
		for i in 80:
			await _frames(2)
			if s.staging:
				continue
			if not s.runner.is_active() or not (s.panel.is_open() or s.readable.visible):
				await _frames(2)
				if not s.runner.is_active() and not s.staging:
					break
				continue
			var v: Dictionary = s.runner.view
			var node := str(v.get("node", ""))
			if node.begins_with(D + "#") and v.get("kind") in ["line", "choice"]:
				if str(v.get("text_en", "")) == "" and str(v.get("text", "")) != "":
					msg += "%s no English meaning; " % node
				for o in v.get("options", []):
					if str(o.get("text_en", "")) == "":
						msg += "%s option %d no English meaning; " % [node, o["index"]]
			match str(v.get("kind")):
				"line": s.panel.advanced.emit()
				"view": s.readable.advanced.emit()
				"choice":
					var pick := int(v["options"][0]["index"])
					if node == choice_node and not queue.is_empty():
						pick = queue.pop_front()
					s.panel.chosen.emit(pick)
				_: break
		await _frames(3)
		if not _f(s, 7) or not _f(s, 8):
			msg += "route %s: f07 %s f08 %s; " % [route, _f(s, 7), _f(s, 8)]
		if not queue.is_empty():
			msg += "route %s not fully taken; " % [route]
		var added: int = s.state.grants.size() - before
		if grants_once < 0:
			grants_once = added
		elif added != grants_once:
			msg += "route %s granted %d, first route %d; " % [route, added, grants_once]
	var props_after := [_object_visible(s, "preparado"), _object_visible(s, "sin_preparar")]
	if props_after == props_before or -1 in props_after:
		msg += "props did not swap (%s -> %s); " % [props_before, props_after]
	# Re-talk: ack only, no fragment, no new grant.
	var grants: int = s.state.grants.size()
	s.start_interaction(W, "", [s.player])
	seen = await _play(s, {})
	if Array(seen).any(func(k): return k.begins_with(D + "#")) or s.state.grants.size() != grants:
		msg += "re-talk after commit replayed d007 or granted; "
	# Save and load keep it.
	if not s.save_game("2"):
		msg += "save failed; "
	s.state.flags["sl1.flag.f07"] = false
	s.state.flags["sl1.flag.f08"] = false
	if not s.load_game("2") or not _f(s, 7) or not _f(s, 8):
		msg += "save/load lost f07/f08; "
	await _frames(3)
	if [_object_visible(s, "preparado"), _object_visible(s, "sin_preparar")] != props_after:
		msg += "props after reload differ; "
	print("  B10: %d complete d007 routes, grants per commit %d" % [routes.size(), grants_once])
	s.queue_free()
	return msg


## Snapshot of the state a fragment must not change: flags, quest stage, grants, Guide parts.
func _fingerprint(s: Node) -> String:
	return JSON.stringify([s.state.flags, s.state.quests, s.state.grants.size(), s.state.guide, s.state.counters], "", true)


## Plays `wid` with picks and reports whether it entered `fid` and whether state other than
## `allowed` flags changed. Also runs the D-052 per-text check on what it shows.
func _visit(s: Node, wid: String, fid: String, picks: Dictionary) -> Dictionary:
	gloss_missing.clear()
	var before := _fingerprint(s)
	s.start_interaction(wid, "", [s.player])
	var seen := PackedStringArray()
	for i in 80:
		await _frames(2)
		if s.staging:
			continue
		if not s.runner.is_active() or not (s.panel.is_open() or s.readable.visible):
			await _frames(2)
			if not s.runner.is_active() and not s.staging:
				break
			continue
		var v: Dictionary = s.runner.view
		var node := str(v.get("node", ""))
		seen.append(node)
		_check_gloss(s, v)
		match str(v.get("kind")):
			"line": s.panel.advanced.emit()
			"view": s.readable.advanced.emit()
			"choice":
				var want := int(v["options"][0]["index"])
				var p = picks.get(node)
				if p is Array:
					if not p.is_empty():
						want = int(p.pop_front())
				elif p != null:
					want = int(p)
				s.panel.chosen.emit(want)
			_: break
	await _frames(3)
	var entered := Array(seen).any(func(k): return k.begins_with(fid + "#"))
	return {"entered": entered, "same": _fingerprint(s) == before, "seen": seen, "missing": gloss_missing.duplicate()}


## Batch 05 wiring (DB-005 TD section, HQ 7601326985): B13 d008 after the waking status in
## w11, matching the quiet Guide parts the player has (both, one, the other, neither), with the
## original readable optional; B14 d009 offered from w06 only after the first dream, never
## before, effect-free on every route; B15 X01 d010 readable on its own inspectable beside the
## sign (the sign still sets f03); X12 d011 on a revisit to P24 after delivery and ack, never on
## the first ack; refusal paths stay. Every Spanish text shown offers English meaning (D-052).
func test_b13_b16_wiring_optional_and_effect_free() -> String:
	if not available:
		return ""
	var s := _spawn(true)
	var reg: ContentRegistry = s.registry
	for d in ["sl1.dlg.d008", "sl1.dlg.d009", "sl1.dlg.d010", "sl1.dlg.d011"]:
		if not reg.dialogues.has(d):
			s.queue_free()
			print("  (skipped: %s not in this content checkout)" % d)
			return ""
	var msg := ""
	var r: Dictionary
	# B14 before the first dream: no offer.
	for n in [1, 2, 3, 4]:
		s.state.flags["sl1.flag.f%02d" % n] = true
	s.travel("sl1.map.calle", "llegada")
	s.state.update_quests()
	await _frames(3)
	if _stage(s) != "active:s05":
		msg += "setup stage %s; " % _stage(s)
	r = await _visit(s, "sl1.dlg.w06", "sl1.dlg.d009", {})
	if r["entered"] or Array(r["seen"]).has("sl1.dlg.w06#ayuda") or not Array(r["seen"]).has("sl1.dlg.w06#bien") or not r["same"]:
		msg += "before the first dream w06 must skip the offer and say the neutral farewell; "
	# Offered at every post-dream stage and after completion.
	for st in [{"status": "active", "stage": "s06"}, {"status": "active", "stage": "s09"}, {"status": "completed", "stage": "s10"}]:
		s.state.quests["sl1.qst.q01"] = st
		r = await _visit(s, "sl1.dlg.w06", "sl1.dlg.d009", {})
		if not r["entered"] or not r["same"]:
			msg += "q01 %s: d009 entered %s same %s; " % [st["stage"], r["entered"], r["same"]]
	# After the first dream (s07, awake on the street): offered, effect-free, all routes end.
	s.state.flags["sl1.flag.f05"] = true
	s.state.quests["sl1.qst.q01"] = {"status": "active", "stage": "s07"}
	var routes := [[0], [1, 0], [2, 1, 0], [3, 0]]
	for route in routes:
		var picks := {"sl1.dlg.d009#n02": route[0], "sl1.dlg.d009#n06": route.slice(1)}
		r = await _visit(s, "sl1.dlg.w06", "sl1.dlg.d009", picks)
		if not r["entered"] or not r["same"]:
			msg += "d009 route %s entered %s same %s; " % [route, r["entered"], r["same"]]
		if not Array(r["seen"]).any(func(k): return k == "sl1.dlg.w06#gracias"):
			msg += "d009 route %s did not return to the thanks line; " % [route]
		if not r["missing"].is_empty():
			msg += "no English meaning at %s; " % r["missing"][0]
	r = await _visit(s, "sl1.dlg.w06", "sl1.dlg.d009", {"sl1.dlg.w06#ayuda": 1})
	if r["entered"]:
		msg += "second w06 option entered d009; "
	# X01: own inspectable beside the sign, readable plus line, no state change; sign still works.
	var has_obj := false
	for o in s.map_objects:
		if str(s.object_of[o].get("id", "")) == "aviso_transporte":
			has_obj = true
	if not has_obj:
		msg += "d010 inspectable missing on the street; "
	r = await _visit(s, "sl1.dlg.d010", "sl1.dlg.d010", {})
	if not r["same"] or r["seen"].size() < 2:
		msg += "d010 changed state or showed %d views; " % r["seen"].size()
	s.state.flags["sl1.flag.f03"] = false
	await _visit(s, "sl1.dlg.w04", "", {})
	if not _f(s, 3):
		msg += "sign no longer sets f03; "
	# B13: w11 status then d008, by Guide parts.
	s.travel("sl1.map.casa", "cama")
	await _frames(3)
	for parts in [[], ["p02"], ["p03"], ["p02", "p03"]]:
		s.state.guide.erase("sl1.fg.f01")
		for p in parts:
			s.state.apply([{"op": "unlock_guide", "entry": "sl1.fg.f01", "part": p, "quiet": true}])
		var want: String = {0: "n05", 1: ("n03" if parts == ["p02"] else "n04"), 2: "n02"}[parts.size()]
		for pick in [0, 1]:
			s.state.flags["sl1.flag.f09"] = true
			var before_guide := JSON.stringify(s.state.guide)
			r = await _visit(s, "sl1.dlg.w11", "sl1.dlg.d008", {"sl1.dlg.d008#n06": pick})
			if _f(s, 9):
				msg += "w11 did not clear f09; "
			if not r["entered"] or not Array(r["seen"]).has("sl1.dlg.d008#" + want):
				msg += "d008 with parts %s missed %s; " % [parts, want]
			if Array(r["seen"]).has("sl1.dlg.d008#n07") != (pick == 0):
				msg += "d008 readable shown %s for pick %d; " % [Array(r["seen"]).has("sl1.dlg.d008#n07"), pick]
			if JSON.stringify(s.state.guide) != before_guide:
				msg += "d008 changed the Guide; "
			if not r["missing"].is_empty():
				msg += "no English meaning at %s; " % r["missing"][0]
	# X12: first ack plays ack, revisit plays d011 (all options end, no state change).
	s.travel("sl1.map.bosque", "llegada")
	await _frames(3)
	s.state.flags["sl1.flag.f07"] = false
	s.state.flags["sl1.flag.f08"] = false
	s.state.flags["sl1.flag.f05"] = true
	r = await _visit(s, "sl1.dlg.w17", "sl1.dlg.d011", {})
	if r["entered"] or not _f(s, 8):
		msg += "first delivery chained d011 or missed the ack; "
	for pick in [0, 1, 2]:
		r = await _visit(s, "sl1.dlg.w17", "sl1.dlg.d011", {"sl1.dlg.d011#n02": pick})
		if not r["entered"] or not r["same"]:
			msg += "d011 option %d entered %s same %s; " % [pick, r["entered"], r["same"]]
		if not r["missing"].is_empty():
			msg += "no English meaning at %s; " % r["missing"][0]
	# Refusal at w17 still commits nothing and never reaches d011.
	s.state.flags["sl1.flag.f07"] = false
	s.state.flags["sl1.flag.f08"] = false
	r = await _visit(s, "sl1.dlg.w17", "sl1.dlg.d011", {"sl1.dlg.w17#pide": 1})
	if r["entered"] or _f(s, 7):
		msg += "w17 refusal committed or reached d011; "
	print("  B13-B16: d009 %d routes, d008 4 evidence states x 2, d011 3 options" % routes.size())
	s.queue_free()
	return msg


# --- Full-route acceptance (HQ 7601326985, Batch 05) ------------------------------------

## Route statistics for the diagnostic report: views and words actually shown.
var route_stats := {}


## A typed answer the pilot accepts: the first visible match test case whose intent is
## accepted at this input without slot or condition routing. "" when there is none.
func _typed_answer(s: Node, v: Dictionary) -> String:
	var key := str(v.get("node", ""))
	var d: Dictionary = s.registry.dialogues.get(key.get_slice("#", 0), {})
	var n: Dictionary = d.get("_nodes", {}).get(key.get_slice("#", 1), {})
	for a in n.get("accept", []):
		if a.has("slots") or a.has("conditions"):
			continue
		for doc in s.registry.match_tests:
			for c in doc["cases"]:
				if str(c["expect"].get("result", "intent")) == "intent" and str(c["expect"].get("intent", "")) == str(a.get("intent")):
					return str(c["input"])
	return ""


## Plays whatever runs now (dialogue, encounter, staging, triggered scenes) to its end.
## picks: {node key: option index or [indices]}; typed: answer canonical inputs by typing an
## accepted surface (else "Elegir"). Counts what is shown into route_stats and runs the D-052
## check. Returns the node keys seen.
func _run_route(s: Node, picks: Dictionary = {}, typed := false) -> PackedStringArray:
	var seen := PackedStringArray()
	var idle := 0
	for i in 400:
		await _frames(2)
		if s.staging:
			idle = 0
			continue
		var r: RefCounted = s.active if s.active != null else s.runner
		var open: bool = s.panel.is_open() or s.readable.visible
		if not open or r == null or not r.is_active():
			idle += 1
			if idle > 3:
				break
			continue
		idle = 0
		var v: Dictionary = r.view
		var node := str(v.get("node", ""))
		var kind := str(v.get("kind"))
		seen.append(node)
		route_stats[kind] = int(route_stats.get(kind, 0)) + 1
		route_stats["words"] = int(route_stats.get("words", 0)) + str(v.get("text", "")).split(" ", false).size()
		for o in v.get("options", []):
			route_stats["words"] += str(o.get("text", "")).split(" ", false).size()
		if r == s.runner:
			_check_gloss(s, v)
		match kind:
			"line": s.panel.advanced.emit()
			"view": s.readable.advanced.emit()
			"choice":
				var want := int(v["options"][0]["index"])
				var p = picks.get(node)
				if p is Array:
					if not p.is_empty():
						want = int(p.pop_front())
				elif p != null:
					want = int(p)
				elif typed and r == s.runner:
					# Typed route: take the option that opens a typed input, when one does.
					var nodes: Dictionary = s.runner._dialogue.get("_nodes", {})
					var here: Dictionary = nodes.get(node.get_slice("#", 1), {})
					for o in v["options"]:
						var nxt := str(here.get("options", [])[int(o["index"])].get("next", ""))
						if str(nodes.get(nxt, {}).get("type", "")) == "input":
							want = int(o["index"])
				s.panel.chosen.emit(want)
			"input":
				var ans := _typed_answer(s, v) if typed and r == s.runner else ""
				if ans != "":
					route_stats["typed"] = int(route_stats.get("typed", 0)) + 1
					s.panel.submitted.emit(ans)
				elif not s.choose_instead():
					break
			_:
				break
	await _frames(3)
	return seen


func _talk_route(s: Node, did: String, picks: Dictionary = {}, typed := false) -> PackedStringArray:
	s.start_interaction(did, "", [s.player])
	return await _run_route(s, picks, typed)


## Every optional interaction, the typed pilot answered by typing, the observation encounter
## completed, a save and reload in the dream, an early-wake-free main line, the B13/B14/X01/X12
## options, reentry and completion; then save and reload after completion. Checks stage order,
## flags, persistent props, Guide parts and that no commit ran twice. Prints a diagnostic route
## size (views, words, choices) and a reading-and-decision time estimate, never a pass bar.
func test_full_route_everything_typed_save_reload() -> String:
	if not available:
		return ""
	var s := _spawn(true)
	if not s.registry.dialogues.has("sl1.dlg.d011"):
		s.queue_free()
		return ""
	var msg := ""
	route_stats = {}
	gloss_checked = 0
	gloss_missing.clear()
	var stages := PackedStringArray()
	var note := func():
		var st := _stage(s)
		if stages.is_empty() or stages[-1] != st:
			stages.append(st)
	s.travel("sl1.map.casa_us", "inicio")
	s.state.update_quests()
	await _frames(3)
	note.call()
	await _talk_route(s, "sl1.dlg.d003")
	await _talk_route(s, "sl1.dlg.w01")
	await _run_route(s)
	note.call()
	if s.map_id != "sl1.map.calle":
		msg += "home did not reach the street (%s); " % s.map_id
	# Street: optional notice and sign first, then the typed pilot route, then directions.
	await _talk_route(s, "sl1.dlg.d010")
	var seen := await _talk_route(s, "sl1.dlg.w03", {}, true)
	if int(route_stats.get("typed", 0)) == 0:
		msg += "typed pilot not reached; "
	note.call()
	await _talk_route(s, "sl1.dlg.w04")
	await _talk_route(s, "sl1.dlg.w06")
	note.call()
	if not _f(s, 3) or not _f(s, 4):
		msg += "street flags f03 %s f04 %s; " % [_f(s, 3), _f(s, 4)]
	s.travel("sl1.map.casa", "puerta")
	await _run_route(s)
	await _talk_route(s, "sl1.dlg.w08")
	await _talk_route(s, "sl1.dlg.w09")
	await _run_route(s)
	note.call()
	if s.map_id != "sl1.map.bosque":
		return msg + "first sleep did not reach the dream (%s)" % s.map_id
	# Save in the dream, change things, reload: state and place come back.
	if not s.save_game("3"):
		msg += "dream save failed; "
	var snap := _fingerprint(s)
	await _talk_route(s, "sl1.dlg.w12")
	if not s.load_game("3") or _fingerprint(s) != snap or s.map_id != "sl1.map.bosque":
		msg += "dream reload did not restore state; "
	await _run_route(s)
	await _talk_route(s, "sl1.dlg.w12")
	note.call()
	# Observation encounter to completion (observe until resolved), then the second clue.
	for k in 4:
		await _talk_route(s, "sl1.dlg.w14")
		if s.encounter_runner.outcome == "r01" or s.state.encounter_outcomes.get("sl1.enc.e001", "") == "r01":
			break
	if not (s.guide.is_unlocked("sl1.fg.f01", "p02") and s.guide.is_unlocked("sl1.fg.f01", "p03")):
		msg += "observation did not unlock p02 and p03; "
	await _talk_route(s, "sl1.dlg.w16")
	var grants_before: int = s.state.grants.size()
	await _talk_route(s, "sl1.dlg.w17")
	note.call()
	await _talk_route(s, "sl1.dlg.w18")
	await _talk_route(s, "sl1.dlg.w17")  # revisit: d011
	if s.state.grants.size() != grants_before:
		msg += "delivery or revisit added grants; "
	if not _f(s, 7) or not _f(s, 8):
		msg += "delivery f07 %s f08 %s; " % [_f(s, 7), _f(s, 8)]
	# Wake (B12), status + B13 reflection with evidence, readable chosen.
	seen = await _talk_route(s, "sl1.dlg.w20", {"sl1.dlg.d008#n06": 0})
	seen.append_array(await _run_route(s, {"sl1.dlg.d008#n06": 0}))
	note.call()
	if s.map_id != "sl1.map.casa":
		msg += "wake did not reach home (%s); " % s.map_id
	if not Array(seen).has("sl1.dlg.d008#n02"):
		msg += "B13 reflection did not use both evidence parts; "
	# B14 on the street after the dream, then rest and reentry.
	s.travel("sl1.map.calle", "puerta")
	await _run_route(s)
	seen = await _talk_route(s, "sl1.dlg.w06")
	if not Array(seen).any(func(k): return k.begins_with("sl1.dlg.d009#")):
		msg += "B14 not offered after the dream; "
	s.travel("sl1.map.casa", "puerta")
	await _run_route(s)
	var rests := 0
	while not s.world.can_dream() and rests < 8:
		await _talk_route(s, "sl1.dlg.w10")
		rests += 1
	await _talk_route(s, "sl1.dlg.w09")
	await _run_route(s)
	note.call()
	if s.map_id != "sl1.map.bosque" or _stage(s) != "completed:s10" or not _f(s, 10):
		msg += "reentry: map %s stage %s f10 %s; " % [s.map_id, _stage(s), _f(s, 10)]
	var props := [_object_visible(s, "preparado"), _object_visible(s, "sin_preparar")]
	if props != [1, 0]:
		msg += "prepared props after reentry %s; " % [props]
	# Completed state survives save and load.
	if not s.save_game("3"):
		msg += "final save failed; "
	snap = _fingerprint(s)
	s.state.flags["sl1.flag.f10"] = false
	if not s.load_game("3") or _fingerprint(s) != snap:
		msg += "final reload did not restore state; "
	var want := PackedStringArray(["active:s01", "active:s03", "active:s04", "active:s05", "active:s06", "active:s07", "active:s08", "active:s09", "completed:s10"])
	var order_ok := true
	var last := -1
	for st in stages:
		var at := want.find(st)
		if at < last:
			order_ok = false
		last = maxi(last, at)
	if not order_ok:
		msg += "stage order %s; " % ", ".join(stages)
	if not gloss_missing.is_empty():
		msg += "no English meaning at %s; " % ", ".join(gloss_missing.slice(0, 5))
	var lines := int(route_stats.get("line", 0)) + int(route_stats.get("view", 0))
	var choices := int(route_stats.get("choice", 0))
	var words := int(route_stats.get("words", 0))
	# Diagnostic only: reading at 60 words a minute (beginner, Spanish plus English help), 5 s
	# per decision, 2 s per line advance. Walking and exploration are not included.
	var est := words / 60.0 + (choices * 5.0 + lines * 2.0) / 60.0
	print("  Full route: stages %s; %d lines/views, %d choices, %d typed, %d words, %d texts checked for English; est. %.0f min reading and deciding (walking not included)" % [
		" > ".join(stages), lines, choices, int(route_stats.get("typed", 0)), words, gloss_checked, est])
	s.queue_free()
	return msg


## Early voluntary wake before the delivery (B12 before B10), then recovery: the unfinished
## status at home, rest until ready, the dream again from its arrival (not reentry), delivery
## once, a second wake, then reentry and completion. Also a voluntary wake straight after
## arriving. Nothing is lost, nothing commits twice, and the quest never goes backwards.
func test_full_route_early_wake_and_recovery() -> String:
	if not available:
		return ""
	var s := _spawn(true)
	if not s.registry.dialogues.has("sl1.dlg.d011"):
		s.queue_free()
		return ""
	var msg := ""
	for n in [1, 2, 3, 4]:
		s.state.flags["sl1.flag.f%02d" % n] = true
	s.travel("sl1.map.casa", "puerta")
	s.state.update_quests()
	await _run_route(s)
	await _talk_route(s, "sl1.dlg.w09")
	await _run_route(s)
	if s.map_id != "sl1.map.bosque":
		return "first sleep did not reach the dream"
	# Wake at once (before any errand).
	var seen := await _talk_route(s, "sl1.dlg.w20", {"sl1.dlg.d008#n06": 1})
	seen.append_array(await _run_route(s, {"sl1.dlg.d008#n06": 1}))
	if s.map_id != "sl1.map.casa" or not Array(seen).has("sl1.dlg.w11#pendiente") or _f(s, 9):
		msg += "first early wake: map %s; " % s.map_id
	if not Array(seen).has("sl1.dlg.d008#n05"):
		msg += "B13 without evidence should take the no-evidence line; "
	var rests := 0
	while not s.world.can_dream() and rests < 8:
		await _talk_route(s, "sl1.dlg.w10")
		rests += 1
	await _talk_route(s, "sl1.dlg.w09")
	await _run_route(s)
	if s.map_id != "sl1.map.bosque" or s.state.quests["sl1.qst.q01"].get("stage") == "s09":
		msg += "second sleep: map %s stage %s; " % [s.map_id, _stage(s)]
	await _talk_route(s, "sl1.dlg.w12")
	# Wake again after the errand was taken but before delivery.
	await _talk_route(s, "sl1.dlg.w20")
	await _run_route(s)
	if _f(s, 7) or _stage(s) != "active:s07":
		msg += "wake before delivery: f07 %s stage %s; " % [_f(s, 7), _stage(s)]
	rests = 0
	while not s.world.can_dream() and rests < 8:
		await _talk_route(s, "sl1.dlg.w10")
		rests += 1
	await _talk_route(s, "sl1.dlg.w09")
	await _run_route(s)
	if not _f(s, 5):
		msg += "errand lost across wakes; "
	await _talk_route(s, "sl1.dlg.w17")
	seen = await _talk_route(s, "sl1.dlg.w20")
	seen.append_array(await _run_route(s))
	if not Array(seen).has("sl1.dlg.w11#hecho") or _stage(s) != "active:s09":
		msg += "wake after delivery: stage %s; " % _stage(s)
	rests = 0
	while not s.world.can_dream() and rests < 8:
		await _talk_route(s, "sl1.dlg.w10")
		rests += 1
	await _talk_route(s, "sl1.dlg.w09")
	await _run_route(s)
	if _stage(s) != "completed:s10" or [_object_visible(s, "preparado"), _object_visible(s, "sin_preparar")] != [1, 0]:
		msg += "reentry after early wakes: stage %s; " % _stage(s)
	print("  Early wake: 2 wakes before delivery, 1 after; rests per recovery up to %d" % rests)
	s.queue_free()
	return msg
