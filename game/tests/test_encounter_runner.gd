extends RefCounted
## EncounterRunner on the Pueblo de Pruebas encounters (known sandbox solutions,
## docs/sample-pack.md), the dialogue hand-off, and the creature encounter in the scene.

const PROFILES := {
	"default": {"start": {"tension": 1, "mutual_understanding": 0, "lucidity": 0}, "max": 5, "dream": false},
	"observation": {"start": {"tension": 0, "mutual_understanding": 0, "lucidity": 0}, "max": 5, "dream": false},
	"sueno": {"start": {"tension": 0, "mutual_understanding": 0, "lucidity": 1}, "max": 5, "dream": true},
}

var reg: ContentRegistry
var tree: SceneTree


func setup(t: SceneTree) -> void:
	tree = t
	reg = ContentRegistry.new()
	reg.load_pack(ProjectSettings.globalize_path("res://").path_join("../content/pueblo_de_pruebas").simplify_path())


func _runner(st: GameState = null) -> EncounterRunner:
	return EncounterRunner.new(reg, st if st != null else GameState.new(reg), null, PROFILES)


func _cmd(r: EncounterRunner, command: String) -> Dictionary:
	return r.choose(r.enc["commands"].find(command))


func _say(r: EncounterRunner, text: String, uncertain := false) -> Dictionary:
	_cmd(r, "hablar")
	return r.submit(text, uncertain)


## Reads lines until the next menu or the end. Returns the texts read.
func _read(r: EncounterRunner) -> Array:
	var out: Array = []
	while r.view["kind"] == "line":
		out.append(r.view["text"])
		r.advance()
	return out


func test_bridge_observe_then_talk_to_pass() -> String:
	var st := GameState.new(reg)
	var r := _runner(st)
	var msg := ""
	r.start("pdp.enc.puente")
	if r.view["kind"] != "line" or r.view["text"] != reg.text("pdp.str.puente_intro"):
		msg += "intro %s; " % r.view
	_read(r)
	if r.view["kind"] != "choice" or r.view["options"].size() != 6:
		msg += "menu %s; " % r.view.get("options")
	if not st.check({"op": "meter", "meter": "tension", "cmp": "==", "value": 1}):
		msg += "meters not visible to conditions; "
	_cmd(r, "observar")
	if _read(r) != [reg.text("pdp.str.puente_obs_postura")]:
		msg += "observation text; "
	if not st.check({"op": "guide_unlocked", "entry": "pdp.fg.criatura_a", "part": "ev1"}):
		msg += "observation effect; "
	_cmd(r, "calmar")
	_read(r)
	if r.meters["tension"] != 0:
		msg += "calm after observing: tension %d; " % r.meters["tension"]
	_say(r, "¡Hola!")
	if _read(r) != [reg.text("pdp.str.puente_r_saludo")] or r.meters["mutual_understanding"] != 1:
		msg += "greeting response; "
	_say(r, "todo esta bien")
	var lines := _read(r)
	if lines != [reg.text("pdp.str.puente_r_tranquilo"), reg.text("pdp.str.puente_paso")]:
		msg += "pass lines %s; " % [lines]
	if r.view["kind"] != "end" or r.view["outcome"] != "paso":
		msg += "ended %s; " % r.view
	if st.encounter_outcomes.get("pdp.enc.puente") != "paso" or not st.encounter.is_empty():
		msg += "outcome not recorded or encounter context left over; "
	for part in ["ev2", "rev1"]:
		if not st.check({"op": "guide_unlocked", "entry": "pdp.fg.criatura_a", "part": part}):
			msg += "evidence %s; " % part
	# Revisit: rewards and relationship apply once.
	r.start("pdp.enc.puente")
	_read(r)
	_say(r, "Hola"); _read(r)
	_say(r, "Calma"); _read(r)
	if st.relationships.get("pdp.chr.criatura_a") != 1 or st.understanding.get("expresion") != 1:
		msg += "rewards repeated %s %s; " % [st.relationships, st.understanding]
	return msg


func test_calm_before_observing_and_unclear_cost_nothing() -> String:
	var r := _runner()
	r.start("pdp.enc.puente")
	_read(r)
	_cmd(r, "calmar")
	var msg := "" if _read(r) == [TesterLanguage.ui(EncounterRunner.TXT_NO_EFFECT)] and r.meters["tension"] == 1 else "calm without observing changed something; "
	_say(r, "Hola", true)
	if _read(r) != [reg.text("pdp.str.puente_unclear")] or r.meters["tension"] != 1 or r.meters["mutual_understanding"] != 0:
		msg += "uncertain recognition cost something; "
	_say(r, "tranquilp")  # typo: near miss, clarification only
	if r.last_match["result"] != "unclear" or r.meters["tension"] != 1:
		msg += "typo was not free clarification; "
	_read(r)
	_cmd(r, "observar"); _read(r)
	_cmd(r, "observar")
	if _read(r) != [TesterLanguage.ui(EncounterRunner.TXT_NOTHING_NEW)]:
		msg += "observing twice did not say nothing new; "
	_cmd(r, "escuchar")
	if _read(r) != [reg.text("pdp.str.puente_obs_sonido")]:
		msg += "listen observation; "
	return msg


func test_bridge_escalation_and_withdrawal() -> String:
	var st := GameState.new(reg)
	var r := _runner(st)
	r.start("pdp.enc.puente")
	_read(r)
	_say(r, "quiero el pan"); _read(r)
	var msg := "" if r.view["kind"] == "choice" and r.meters["tension"] == 2 else "first miss: %s %d; " % [r.view["kind"], r.meters["tension"]]
	_say(r, "quiero el agua")
	var lines := _read(r)
	if r.view.get("outcome") != "escalada" or lines.back() != TesterLanguage.ui(EncounterRunner.TXT_ESCALATED):
		msg += "escalation %s %s; " % [r.view, lines]
	r.start("pdp.enc.puente")
	_read(r)
	_cmd(r, "retirarse")
	lines = _read(r)
	if r.view.get("outcome") != "retirada" or lines != [TesterLanguage.ui(EncounterRunner.TXT_WITHDREW)]:
		msg += "withdrawal %s %s; " % [r.view, lines]
	if not st.check({"op": "encounter_outcome", "encounter": "pdp.enc.puente", "outcome": "retirada"}):
		msg += "most recent outcome not retirada; "
	return msg


func test_clearing_nonverbal_identification() -> String:
	var st := GameState.new(reg)
	var r := _runner(st)
	r.start("pdp.enc.claro")
	_read(r)
	var msg := ""
	if r.status_text() != "" or r.can_speak():
		msg += "nonverbal shows speech meters or allows speech; "
	_cmd(r, "escuchar")
	if _read(r) != [reg.text("pdp.str.claro_obs_canto")]:
		msg += "listen; "
	_cmd(r, "objeto")
	if _read(r) != [TesterLanguage.ui(EncounterRunner.TXT_NO_EFFECT)]:
		msg += "object without response; "
	_cmd(r, "observar"); _read(r)
	if r.view["kind"] != "choice":
		msg += "ended after one observation; "
	_cmd(r, "observar")
	_read(r)
	if r.view.get("outcome") != "identificada" or st.understanding.get("observacion") != 1:
		msg += "identification %s; " % r.view
	if not st.check({"op": "guide_unlocked", "entry": "pdp.fg.criatura_b", "part": "rev1"}):
		msg += "revised part; "
	return msg


func _mini_registry() -> ContentRegistry:
	var g := ContentRegistry.new()
	g.strings["es-MX"] = {"t.str.a": "A", "t.str.b": "B"}
	g._add_all("t", [{"id": "t.enc.e", "mode": "nonverbal", "tuning_profile": "sueno",
		"commands": ["observar", "retirarse"],
		"observations": [{"id": "o1", "text": "t.str.a", "deltas": {"lucidity": -1}}],
		"outcomes": [{"id": "fuera", "result": {"communication": "not_attempted", "objective": "not_achieved", "safety": "withdrew", "revisitable": true}}]}],
		g.encounters)
	g._add_all("t", [{"id": "t.dlg.d", "start": "e", "nodes": [
		{"id": "e", "type": "encounter", "encounter": "t.enc.e", "next": "l"},
		{"id": "l", "type": "line", "text": "t.str.b", "next": "f"},
		{"id": "f", "type": "end"}]}], g.dialogues)
	return g


func test_withdraw_fallback_dream_wake_and_dialogue_handoff() -> String:
	var g := _mini_registry()
	var st := GameState.new(g)
	var r := EncounterRunner.new(g, st, null, PROFILES)
	var msg := ""
	r.start("t.enc.e")
	if r.status_text() != TesterLanguage.ui("Lucidez") + " 1":
		msg += "dream status '%s'; " % r.status_text()
	_cmd(r, "retirarse")
	_read(r)
	if r.view.get("outcome") != "fuera":
		msg += "retirarse without a response did not use the withdrew outcome; "
	r.start("t.enc.e")
	_cmd(r, "observar")
	var lines := _read(r)
	if lines.back() != TesterLanguage.ui(EncounterRunner.TXT_WOKE) or r.view.get("outcome") != "":
		msg += "lucidity 0 did not wake: %s %s; " % [lines, r.view]
	var d := DialogueRunner.new(g, st)
	d.start("t.dlg.d")
	if d.view["kind"] != "encounter" or d.view["encounter"] != "t.enc.e":
		msg += "dialogue did not hand over: %s; " % d.view
	d.resume()
	if d.view.get("node") != "t.dlg.d#l":
		msg += "dialogue did not resume after the encounter; "
	return msg


func test_creature_encounter_in_scene() -> String:
	var s: Node = load("res://scenes/testing_village/movement_test.tscn").instantiate()
	var repo := ProjectSettings.globalize_path("res://").path_join("..").simplify_path()
	s.content_roots = PackedStringArray([repo.path_join("tests/fixtures/packs"), repo.path_join("content")])
	s.settings_path = ""
	tree.root.add_child(s)
	await tree.process_frame
	var npc: PlayerController = null
	for n in s.npcs:
		if s.cast_of[n]["character"] == "pdp.chr.criatura_b":
			npc = n
	var msg := ""
	if npc == null:
		s.queue_free()
		return "creature B not placed"
	s.player.position = npc.position + Vector2(40, 0)
	s.camera.snap_now()
	var fr: Dictionary = s.toggle_conversation()
	var p: DialoguePanel = s.panel
	if fr.is_empty() or not fr["fits"] or not p.is_open() or s.active != s.encounter_runner:
		s.queue_free()
		return "encounter did not open: %s" % [fr]
	var guard := 0
	while s.panel.is_open() and guard < 20:
		guard += 1
		if p.view["kind"] == "line":
			p.advanced.emit()
		elif p.view["kind"] == "choice":
			var i := -1
			for k in p.view["options"].size():
				if p.view["options"][k]["text"] == TesterLanguage.ui("Observar"):
					i = k
			p.select(i)
			p.chosen.emit(p.view["options"][i]["index"])
	if p.is_open() or s.camera.is_holding():
		msg += "encounter did not close; "
	if s.state.encounter_outcomes.get("pdp.enc.claro") != "identificada":
		msg += "outcome %s; " % s.state.encounter_outcomes
	s.queue_free()
	return msg


func test_dream_encounter_uses_and_returns_world_lucidity() -> String:
	var g := _mini_registry()
	var st := GameState.new(g)
	var w := WorldCycle.new(st, {}, {"lucidity_start": 3, "lucidity_max": 5}, {"start": 10, "threshold": 6, "cost": 6, "after_forced_wake": 0})
	st.world = w
	var r := EncounterRunner.new(g, st, null, PROFILES)
	var msg := ""
	w.sleep()
	r.start("t.enc.e")
	if int(r.meters["lucidity"]) != 3:
		msg += "encounter lucidity %d, want the dream's 3; " % r.meters["lucidity"]
	r.meters["lucidity"] = 2
	r.abort()
	if w.lucidity != 2 or not w.is_dreaming():
		msg += "aborted encounter did not hand back lucidity: %d %s; " % [w.lucidity, w.mode]
	w.lucidity = 1
	r.start("t.enc.e")
	_cmd(r, "observar")
	_read(r)
	if w.is_dreaming() or w.last_wake != "forced" or w.readiness() != 0:
		msg += "lucidity 0 did not force a wake: %s %s %d; " % [w.mode, w.last_wake, w.readiness()]
	# Awake: a dream profile falls back to its own start value.
	r.start("t.enc.e")
	if int(r.meters["lucidity"]) != 1:
		msg += "awake dream encounter lucidity %d; " % r.meters["lucidity"]
	r.abort()
	return msg
