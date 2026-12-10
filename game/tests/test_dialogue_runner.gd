extends RefCounted
## DialogueRunner on the Pueblo de Pruebas pack (known sandbox solutions, docs/sample-pack.md)
## and on small in-memory graphs for node types the pack does not use.

var reg: ContentRegistry


func setup(_t: SceneTree) -> void:
	reg = ContentRegistry.new()
	reg.load_pack(ProjectSettings.globalize_path("res://").path_join("../content/pueblo_de_pruebas").simplify_path())


func _runner(st: GameState = null) -> DialogueRunner:
	var r := DialogueRunner.new(reg, st if st != null else GameState.new(reg))
	r.rng.seed = 7
	return r


func _expect(r: DialogueRunner, kind: String, node: String) -> String:
	if r.view.get("kind") != kind or r.view.get("node") != node:
		return "at %s/%s, want %s/%s (warnings %s); " % [r.view.get("kind"), r.view.get("node"), kind, node, r.warnings]
	return ""


func test_shop_full_path_with_repair() -> String:
	var r := _runner()
	var msg := ""
	r.start("pdp.dlg.tienda")
	msg += _expect(r, "line", "pdp.dlg.tienda#saludo")
	if r.view["speaker_name"] != reg.text("pdp.str.chr_vendedora") or r.view["text"] != reg.text("pdp.str.tienda_saludo_1"):
		msg += "first line speaker or text; "
	r.advance()
	msg += _expect(r, "input", "pdp.dlg.tienda#espera_saludo")
	if r.view["text"] != reg.text("pdp.str.tienda_saludo_1"):
		msg += "input does not keep the question on screen; "
	# Typo of a greeting: clarification fragment, then back to the same input, no cost.
	r.submit("buenas tarde")
	msg += _expect(r, "line", "pdp.dlg.aclarar#repite")
	r.advance()
	msg += _expect(r, "input", "pdp.dlg.tienda#espera_saludo")
	if r.view["attempts"] != 1:
		msg += "attempts %d; " % r.view["attempts"]
	# Clear but unaccepted: on_unmatched line, then retry.
	r.submit("Quiero tortillas")
	msg += _expect(r, "line", "pdp.dlg.tienda#mande_saludo")
	r.advance()
	r.submit("¡Buenos días!")
	msg += _expect(r, "line", "pdp.dlg.tienda#pregunta")
	if not r.state.flags["pdp.flag.met_vendor"]:
		msg += "accept effect not applied; "
	r.advance()
	r.submit("cuanto cuesta")
	msg += _expect(r, "line", "pdp.dlg.tienda#precio")
	r.advance()
	r.submit("Quiero el pan, por favor")
	msg += _expect(r, "line", "pdp.dlg.tienda#entrega")
	if r.state.counters["pdp.ctr.coins"] != 8 or not r.state.flags["pdp.flag.bought_bread"]:
		msg += "purchase effects; "
	r.advance()
	r.submit("Muchas gracias")
	msg += _expect(r, "line", "pdp.dlg.tienda#de_nada")
	r.advance()
	msg += _expect(r, "end", "pdp.dlg.tienda#fin")
	return msg


## Batch 03: the shop's typed prompts offer the D-045 "Elegir" menu with the same meanings, so
## the spoiler-free phone build exercises the compact fallback (D-048) and the same contract as
## the first canonical typed pilot: menu reaches the same outcome, records nothing, no commit
## before the choice.
func test_shop_menu_fallback_same_meanings() -> String:
	var st := GameState.new(reg)
	st.learner = LearnerModel.new(reg)
	var r := _runner(st)
	var msg := ""
	r.start("pdp.dlg.tienda")
	r.advance()
	msg += _expect(r, "input", "pdp.dlg.tienda#espera_saludo")
	r.choose_instead()
	msg += _expect(r, "choice", "pdp.dlg.tienda#elegir_saludo")
	if not st.learner.items.is_empty():
		msg += "Elegir recorded evidence; "
	r.choose(0)
	if not st.flags.get("pdp.flag.met_vendor", false):
		msg += "menu greeting did not set met_vendor; "
	msg += _expect(r, "line", "pdp.dlg.tienda#pregunta")
	r.advance()
	msg += _expect(r, "input", "pdp.dlg.tienda#espera_pedido")
	r.choose_instead()
	msg += _expect(r, "choice", "pdp.dlg.tienda#elegir_pedido")
	if st.flags.get("pdp.flag.bought_bread", false):
		msg += "bought before choosing; "
	r.choose(0)
	msg += _expect(r, "line", "pdp.dlg.tienda#entrega")
	if not st.flags.get("pdp.flag.bought_bread", false):
		msg += "menu purchase did not commit; "
	return msg


func test_purchase_is_idempotent_on_replay_and_variants_cycle() -> String:
	var st := GameState.new(reg)
	var r := _runner(st)
	var seen: Array = []
	for i in 3:
		r.start("pdp.dlg.tienda")
		seen.append(r.view["variant"])
		r.advance()
		r.submit("hola")
		r.advance()
		r.submit("me da el pan por favor")
	var msg := "" if seen == [0, 1, 0] else "variants %s; " % [seen]
	return msg + ("" if st.counters["pdp.ctr.coins"] == 8 else "coins %d after 3 purchases" % st.counters["pdp.ctr.coins"])


func test_refuse_and_uncertain_recognition() -> String:
	var r := _runner()
	r.start("pdp.dlg.tienda")
	r.advance()
	# Low-confidence recognition always clarifies, even for a perfect phrase.
	r.submit("Hola", true)
	var msg := _expect(r, "line", "pdp.dlg.aclarar#repite")
	r.advance()
	r.submit("No, gracias")
	msg += _expect(r, "line", "pdp.dlg.tienda#adios")
	r.submit("ignored")  # not an input view
	r.advance()
	return msg + _expect(r, "end", "pdp.dlg.tienda#fin")


func test_neighbor_branch_quest_and_random_variants() -> String:
	var st := GameState.new(reg)
	var r := _runner(st)
	r.start("pdp.dlg.vecino")
	var msg := _expect(r, "line", "pdp.dlg.vecino#antes")
	r.advance()
	msg += _expect(r, "end", "pdp.dlg.vecino#fin")
	if st.quest_status("pdp.qst.pan") != "active" or not st.guide.has("pdp.fg.criatura_b"):
		msg += "errand effects; "
	st.apply([{"op": "set_flag", "flag": "pdp.flag.bought_bread", "value": true}])
	if st.quest_status("pdp.qst.pan") != "completed":
		msg += "quest did not complete; "
	var last := -1
	for i in 6:
		r.start("pdp.dlg.vecino")
		msg += _expect(r, "line", "pdp.dlg.vecino#despues")
		if r.view["variant"] == last:
			msg += "random_no_repeat repeated; "
		last = r.view["variant"]
	return msg


func _graph_registry() -> ContentRegistry:
	var g := ContentRegistry.new()
	g.strings["es-MX"] = {"t.str.a": "A", "t.str.b": "B", "t.str.c": "C", "t.str.q": "Q"}
	g.flags["t.flag.x"] = {"id": "t.flag.x"}
	g._add_all("t", [
		{"id": "t.dlg.main", "start": "q", "nodes": [
			{"id": "q", "type": "choice", "prompt": "t.str.q", "options": [
				{"text": "t.str.a", "next": "frag", "effects": [{"op": "set_flag", "flag": "t.flag.x", "value": true}]},
				{"text": "t.str.b", "next": "end", "conditions": {"op": "flag", "flag": "t.flag.x", "value": true}},
				{"text": "t.str.c", "next": "go"}]},
			{"id": "frag", "type": "call", "dialogue": "t.dlg.frag", "next": "q"},
			{"id": "go", "type": "jump", "dialogue": "t.dlg.other"},
			{"id": "end", "type": "end"}]},
		{"id": "t.dlg.frag", "fragment": true, "start": "b", "nodes": [
			{"id": "b", "type": "branch", "branches": [{"if": {"op": "flag", "flag": "t.flag.x", "value": true}, "next": "l"}], "else": "e"},
			{"id": "l", "type": "line", "text": "t.str.b", "next": "e"},
			{"id": "e", "type": "end"}]},
		{"id": "t.dlg.other", "start": "l", "conditions": {"op": "flag", "flag": "t.flag.x", "value": true}, "nodes": [
			{"id": "l", "type": "line", "text": "t.str.c", "next": "e"},
			{"id": "e", "type": "end"}]},
		{"id": "t.dlg.loop", "start": "a", "nodes": [{"id": "a", "type": "branch", "branches": [], "else": "a"}]},
	], g.dialogues)
	return g


func test_choice_conditions_call_return_and_jump() -> String:
	var g := _graph_registry()
	var st := GameState.new(g)
	var r := DialogueRunner.new(g, st)
	var msg := ""
	if r.can_start("t.dlg.other") or r.can_start("t.dlg.frag"):
		msg += "start conditions or fragment start not enforced; "
	r.start("t.dlg.main")
	if r.view["kind"] != "choice" or r.view["text"] != "Q" or r.view["options"].map(func(o): return o["index"]) != [0, 2]:
		msg += "choice view %s; " % r.view
	r.choose(1)  # hidden option: ignored
	r.choose(0)
	msg += _expect(r, "line", "t.dlg.frag#l")
	r.advance()
	if r.view["kind"] != "choice" or r.view["options"].size() != 3:
		msg += "fragment did not return to the choice with option B visible; "
	r.choose(2)
	msg += _expect(r, "line", "t.dlg.other#l")
	r.advance()
	return msg + _expect(r, "end", "t.dlg.other#e")


func test_loop_guard_and_missing_dialogue() -> String:
	var g := _graph_registry()
	var r := DialogueRunner.new(g, GameState.new(g))
	r.start("t.dlg.loop")
	var msg := "" if r.view["kind"] == "end" and r.warnings.size() == 1 and r.warnings[0].begins_with("E_AUTO_LOOP") else "loop: %s; " % [r.warnings]
	r.start("t.dlg.nope")
	return msg + ("" if r.view["kind"] == "end" and not r.is_active() else "missing dialogue started")
