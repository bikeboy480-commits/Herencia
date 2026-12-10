extends RefCounted
## LearnerModel: evidence rules, separation from other systems, runner hookup (T-11b).

var reg: ContentRegistry


func setup(_t: SceneTree) -> void:
	reg = ContentRegistry.new()
	reg.load_pack(ProjectSettings.globalize_path("res://").path_join("../content/pueblo_de_pruebas").simplify_path())


static func _hit(intent: String, formulation: String) -> Dictionary:
	return {"result": "intent", "intent": intent, "formulation": formulation}


func test_matcher_reports_formulation() -> String:
	var m := IntentMatcher.new(reg)
	var r := m.match_text("  buenos DIAS ")
	if r.get("result") != "intent" or r.get("formulation") != "pdp.frm.greet_buenos_dias":
		return "match %s" % r
	return ""


func test_independent_and_supported_recall() -> String:
	var l := LearnerModel.new(reg)
	l.observe_typed(_hit("pdp.int.greet", "pdp.frm.greet_hola"), ["pdp.int.greet"], "pdp.dlg.tienda", false)
	var msg := ""
	for t in ["pdp.int.greet", "pdp.frm.greet_hola", "pdp.lex.hola"]:
		if l.score(t, "independent_recall") != 0.25 or l.score(t, "supported_recall") != 0.25:
			msg += "%s %s; " % [t, l.items.get(t)]
	l.observe_typed(_hit("pdp.int.greet", "pdp.frm.greet_buenos_dias"), ["pdp.int.greet"], "pdp.dlg.tienda", true)
	if l.score("pdp.int.greet", "independent_recall") != 0.25:
		msg += "hinted answer raised independent recall; "
	if l.score("pdp.int.greet", "supported_recall") <= 0.25:
		msg += "hinted answer did not raise supported recall; "
	if l.score("pdp.int.greet", "recognition") != 0.0 or l.score("pdp.int.greet", "listening") != 0.0:
		msg += "recognition or listening moved without evidence; "
	return msg


func test_unclear_and_misses_never_lower() -> String:
	var l := LearnerModel.new(reg)
	l.observe_typed(_hit("pdp.int.greet", "pdp.frm.greet_hola"), [], "pdp.dlg.tienda", false)
	var before := l.score("pdp.int.greet", "independent_recall")
	var msg := ""
	l.observe_typed({"result": "unclear", "intent": "", "near": "pdp.int.greet"}, ["pdp.int.greet"], "pdp.dlg.tienda", false)
	if l.score("pdp.int.greet", "independent_recall") != before:
		msg += "unclear lowered the score; "
	l.observe_typed({"result": "no_match", "intent": ""}, ["pdp.int.greet", "pdp.int.thanks"], "pdp.dlg.tienda", false)
	if l.score("pdp.int.greet", "independent_recall") != before or l.items.has("pdp.int.thanks"):
		msg += "miss with two candidates changed something; "
	# D-045: a clear miss at a single-intent prompt is not evidence either (it may be a valid
	# answer the lexicon does not list).
	l.observe_typed({"result": "no_match", "intent": ""}, ["pdp.int.greet"], "pdp.dlg.tienda", false)
	if l.score("pdp.int.greet", "independent_recall") != before or int(l.items["pdp.int.greet"]["seen"]) != 1:
		msg += "single-intent miss changed the learner; "
	if l.score("pdp.frm.greet_hola", "independent_recall") != before:
		msg += "miss reached the formulation; "
	return msg


func test_transfer_and_retention_use_play_time() -> String:
	var l := LearnerModel.new(reg, {"retention_gap_s": 100})
	var now := [0.0]
	l.clock = func() -> float: return now[0]
	var greet := _hit("pdp.int.greet", "pdp.frm.greet_hola")
	l.observe_typed(greet, [], "pdp.dlg.tienda", false)
	var msg := ""
	if l.score("pdp.int.greet", "transfer") != 0.0:
		msg += "transfer on first success; "
	now[0] = 50.0
	l.observe_typed(greet, [], "pdp.dlg.tienda", false)
	if l.score("pdp.int.greet", "transfer") != 0.0 or l.score("pdp.int.greet", "retention") != 0.0:
		msg += "same context or short gap counted; "
	l.observe_typed(greet, [], "pdp.enc.puente", false)
	if l.score("pdp.int.greet", "transfer") <= 0.0:
		msg += "new context did not count as transfer; "
	now[0] = 200.0
	l.observe_typed(greet, [], "pdp.enc.puente", false)
	if l.score("pdp.int.greet", "retention") <= 0.0:
		msg += "gap did not count as retention; "
	return msg


func test_scores_stay_in_range() -> String:
	var l := LearnerModel.new(reg)
	for i in 60:
		l.observe_typed(_hit("pdp.int.greet", "pdp.frm.greet_hola"), [], "c.dlg.%d" % i, false)
	for i in 60:
		l.observe_typed({"result": "no_match"}, ["pdp.int.thanks"], "", false)
	var a := l.score("pdp.int.greet", "independent_recall")
	var b := l.score("pdp.int.thanks", "independent_recall")
	if a > 1.0 or a < 0.99 or b != 0.0 or l.items.has("pdp.int.thanks"):
		return "scores %s %s" % [a, b]
	if l.items["pdp.int.greet"]["contexts"].size() != 8:
		return "contexts not capped: %d" % l.items["pdp.int.greet"]["contexts"].size()
	return ""


func test_mastery_condition_and_separate_systems() -> String:
	var st := GameState.new(reg)
	var cond := {"op": "mastery", "target": "pdp.int.greet", "skill": "independent_recall", "at_least": 0.2}
	var msg := ""
	if st.check(cond):
		msg += "true without a learner; "
	st.learner = LearnerModel.new(reg)
	st.learner.observe_typed(_hit("pdp.int.greet", "pdp.frm.greet_hola"), [], "pdp.dlg.tienda", false)
	if not st.check(cond):
		msg += "condition did not read the learner; "
	if not st.understanding.is_empty() or st.reentry != 0:
		msg += "mastery touched other systems; "
	st.reset()
	if not st.check(cond):
		msg += "village state reset cleared mastery; "
	return msg


func test_dialogue_runner_reports_typed_answers() -> String:
	var st := GameState.new(reg)
	st.learner = LearnerModel.new(reg)
	var r := DialogueRunner.new(reg, st)
	var v := r.start("pdp.dlg.tienda")
	for i in 20:
		if v.get("kind") != "line":
			break
		v = r.advance()
	if v.get("kind") != "input":
		return "no input node reached (%s)" % v.get("kind")
	r.hint_visible = true
	r.submit("buenos días")
	var msg := ""
	if r.last_match.get("result") != "intent":
		return "first input did not accept a greeting: %s" % r.last_match
	var t: Dictionary = st.learner.items.get(r.last_match["intent"], {})
	if t.is_empty() or t["contexts"] != ["pdp.dlg.tienda"]:
		msg += "dialogue answer not recorded: %s; " % t
	if st.learner.score(r.last_match["intent"], "independent_recall") != 0.0:
		msg += "hint flag ignored; "
	return msg
