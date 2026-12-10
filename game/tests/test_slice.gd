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


func setup(t: SceneTree) -> void:
	tree = t
	var repo := ProjectSettings.globalize_path("res://").path_join("..").simplify_path()
	var content := repo.path_join("../herencia-content/content").simplify_path()
	available = DirAccess.dir_exists_absolute(content.path_join("sl1"))
	roots = PackedStringArray([content, repo.path_join("content")])


func _spawn() -> Node:
	var s: Node = load(SCENE).instantiate()
	s.content_roots = roots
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


func test_t01_critical_route_menu_only() -> String:
	if not available:
		print("  (skipped: herencia-content sl1 not checked out)")
		return ""
	var s := _spawn()
	var msg := ""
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


## T07 (Batch 02 wiring): leaving inside the called fragments (w03 -> d004, w06 -> d005)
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
	for pair in [["sl1.dlg.w03", "sl1.dlg.d004", 3], ["sl1.dlg.w06", "sl1.dlg.d005", 4]]:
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
