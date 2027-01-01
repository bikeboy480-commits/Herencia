extends RefCounted
## Talking on painted sections (D-069, docs/painted/talk.md): the café barista, behind the bar,
## is reached from the bar's front, the conversation runs through the shared DialogueRunner and
## DialoguePanel, typed replies match intents, the list of replies (choose instead) works, and
## the dialogue help (hints, English meaning) is offered. Shop content: vgb.dlg.shop_barista (first-pass café exchange).

const SCENE := "res://scenes/painted_square/square_screen.tscn"
const CAFE := "vgb.section.cafe"
const CAFE_SCREEN := "vgb.screen.cafe_01"
## Feet in front of the bar, facing the barista (barista feet at 110,146; bar front face to y 162).
const AT_BAR := Vector2(110, 170)

var tree: SceneTree


func setup(t: SceneTree) -> void:
	tree = t


func _cafe() -> Node:
	PaintedTravel.go(CAFE, CAFE_SCREEN, "from_portal", 0.0)
	var s: Node = load(SCENE).instantiate()
	tree.root.add_child(s)
	s.set_process(false)
	s.talk.settings = UiSettings.new().load_file("")
	s.player.position = AT_BAR
	return s


func test_barista_is_talkable_from_the_bar() -> String:
	var s := _cafe()
	var near: Dictionary = s.talk.in_reach()
	s.player.position = Vector2(110, 230)
	var far: Dictionary = s.talk.in_reach()
	s.queue_free()
	if near.is_empty() or near["id"] != "barista":
		return "barista not in reach from the bar front"
	return "" if far.is_empty() else "barista in reach from the middle of the room"


func test_bar_front_is_walkable() -> String:
	var s := _cafe()
	var ok: bool = s.keep_out(AT_BAR) == AT_BAR
	s.queue_free()
	return "" if ok else "the bar front spot is not walkable"


func test_conversation_opens_and_ends() -> String:
	var s := _cafe()
	var opened: bool = s.talk.start()
	var kind := str(s.talk.runner.view.get("kind", ""))
	var speaker := str(s.talk.runner.view.get("speaker", ""))
	var node := str(s.talk.runner.view.get("node", ""))
	var key := str(s.talk.runner.view.get("text_key", ""))
	var barista_faces: String = s.talk.partner["who"].facing if opened else ""
	s.end_talk()
	var closed: bool = not s.talk.is_open()
	s.queue_free()
	if not opened:
		return "conversation did not open"
	# The greeting ends with the order question, so it opens as the order prompt itself (folded).
	if kind != "input" or speaker != "vgb.chr.test_barista" or node != "vgb.dlg.shop_barista#n04" \
			or key != "vgb.str.cafe_01_01":
		return "first view %s by %s at %s (%s)" % [kind, speaker, node, key]
	if barista_faces != "down":
		return "barista faces %s, not the player" % barista_faces
	return "" if closed else "conversation still open after end_talk"


## The greeting advances straight to the typed order prompt.
func _to_order_prompt(s: Node) -> Dictionary:
	s.talk.start()
	var v: Dictionary = s.talk.runner.advance()
	s.talk._show(v)
	return v


func _node(s: Node) -> String:
	return str(s.talk.runner.view.get("node", "")).get_slice("#", 1)


func test_menu_order_and_small_talk() -> String:
	var s := _cafe()
	var prompt := _to_order_prompt(s)
	if prompt.get("kind") != "input" or _node_of(prompt) != "n04" or not s.talk.choose_instead():
		s.end_talk()
		s.queue_free()
		return "the greeting did not open a typed prompt with a fallback"
	var menu: Dictionary = s.talk.runner.view
	var n_opts := (menu.get("options", []) as Array).size()
	if menu.get("kind") != "choice" or n_opts != 5:
		s.end_talk()
		s.queue_free()
		return "fallback: %s with %d options" % [menu.get("kind"), n_opts]
	var path := PackedStringArray()
	s.talk._show(s.talk.runner.choose(1))
	path.append(_node(s))
	# n07 (small talk question) folds into its reply list n08.
	s.talk._show(s.talk.runner.advance())
	path.append(_node(s))
	s.talk._show(s.talk.runner.choose(0))
	path.append(_node(s))
	s.talk._show(s.talk.runner.advance())
	var done: bool = not s.talk.runner.is_active()
	s.end_talk()
	s.queue_free()
	if "/".join(path) != "r02/n08/n09":
		return "order by list went %s" % "/".join(path)
	return "" if done else "conversation did not end after small talk"


func test_typed_order_is_understood() -> String:
	var s := _cafe()
	var orders := {
		"un americano": "r02",
		"americano": "r02",
		"quiero un americano": "r02",
		"me da un americano": "r02",
		"me regala un americano": "r02",
		"un café": "r02",
		"un cafecito": "r02",
		"espresso por favor": "r01",
		"pan dulce": "r03",
		"un pan dulce": "r03",
		"una concha": "r03",
	}
	var errors := PackedStringArray()
	for order in orders:
		var prompt := _to_order_prompt(s)
		if prompt.get("kind") != "input" or _node_of(prompt) != "n04":
			errors.append("greeting advanced to %s at %s" % [prompt.get("kind"), _node_of(prompt)])
			s.end_talk()
			break
		s.talk._on_submitted(order)
		var result := str(s.talk.runner.last_match.get("result", ""))
		var node := _node(s)
		if result != "intent" or node != orders[order]:
			errors.append("%s matched as %s and went to %s" % [order, result, node])
		s.end_talk()
	s.queue_free()
	return "; ".join(errors)


func test_unclear_reply_asks_again() -> String:
	var s := _cafe()
	_to_order_prompt(s)
	s.talk._on_submitted("americnao")
	var result := str(s.talk.runner.last_match.get("result", ""))
	var mande := _node(s)
	s.talk._show(s.talk.runner.choose(0))
	var retry := _node(s)
	s.talk._on_submitted("Un pan dulce, por favor")
	var served := _node(s)
	s.end_talk()
	s.queue_free()
	# The "¿Mande?" line n05 folds into its try-again list n06.
	if result != "unclear" or mande != "n06":
		return "a near miss matched as %s and went to %s" % [result, mande]
	if retry != "n04":
		return "try again went to %s" % retry
	return "" if served == "r03" else "retry order went to %s" % served


func test_goodbye_and_decline() -> String:
	var s := _cafe()
	_to_order_prompt(s)
	s.talk._on_submitted("nada gracias")
	var typed := _node(s)
	s.end_talk()
	_to_order_prompt(s)
	if not s.talk.choose_instead():
		s.end_talk()
		s.queue_free()
		return "no fallback at the order prompt"
	s.talk._show(s.talk.runner.choose(4))
	var listed := _node(s)
	s.talk._show(s.talk.runner.advance())
	var done: bool = not s.talk.runner.is_active()
	s.end_talk()
	s.queue_free()
	if typed != "n10":
		return "typed decline went to %s" % typed
	if listed != "n10":
		return "listed goodbye went to %s" % listed
	return "" if done else "conversation did not end after goodbye"


func test_choose_instead_offers_the_list() -> String:
	var s := _cafe()
	_to_order_prompt(s)
	var ok: bool = s.talk.choose_instead()
	var v: Dictionary = s.talk.runner.view
	s.end_talk()
	s.queue_free()
	if not ok:
		return "choose instead refused at the order prompt"
	return "" if v.get("kind") == "choice" and _node_of(v) == "n03" else "list view %s" % v.get("kind")


func _node_of(v: Dictionary) -> String:
	return str(v.get("node", "")).get_slice("#", 1)


func test_walking_away_cancels() -> String:
	var s := _cafe()
	_to_order_prompt(s)
	s.end_talk()
	var closed: bool = not s.talk.is_open() and not s.talk.runner.is_active()
	var reopened: bool = s.talk.start()
	var first := _node(s)
	s.end_talk()
	s.queue_free()
	if not closed:
		return "conversation still running after cancel"
	return "" if reopened and first == "n04" else "reopening started at %s" % first


func test_help_hints_and_english() -> String:
	var s := _cafe()
	s.talk.start()
	var gloss_on_line: bool = s.talk.panel.has_gloss()
	s.talk.end()
	var v := _to_order_prompt(s)
	var hints: Array = v.get("hints", [])
	s.talk.panel.hints_enabled = false
	s.talk.toggle_hints()
	var hint_on: bool = s.talk.panel.hints_enabled
	var hint_en := str(hints[0].get("text_en", "")) if not hints.is_empty() else ""
	var english: bool = s.talk.toggle_english()
	var shown: bool = s.talk.panel.english_shown()
	s.end_talk()
	s.queue_free()
	if not gloss_on_line:
		return "no English meaning offered on the barista's line"
	if hints.is_empty() or hint_en == "":
		return "order prompt has no hint with English"
	if not hint_on:
		return "hints did not switch on"
	return "" if english and shown else "English meaning did not show at the prompt"


# --- Grocery: the tendero behind the long front-to-back counter (vgb.dlg.shop_tendero) ---

const GROCERY := "vgb.section.grocery"
const GROCERY_SCREEN := "vgb.screen.grocery_01"
## Customer side of the counter, level with the till (tendero feet at 334,240).
const AT_GROCERY_COUNTER := Vector2(250, 240)


func _grocery() -> Node:
	PaintedTravel.go(GROCERY, GROCERY_SCREEN, "from_street", 0.0)
	var s: Node = load(SCENE).instantiate()
	tree.root.add_child(s)
	s.set_process(false)
	s.talk.settings = UiSettings.new().load_file("")
	s.player.position = s.keep_out(AT_GROCERY_COUNTER)
	return s


func test_tendero_is_talkable_from_the_counter() -> String:
	var s := _grocery()
	var at: Vector2 = s.player.position
	var near: Dictionary = s.talk.in_reach()
	s.player.position = Vector2(176, 380)
	var aisle: Dictionary = s.talk.in_reach()
	s.player.position = Vector2(232, 300)
	var island: Dictionary = s.talk.in_reach()
	s.queue_free()
	if at.distance_to(AT_GROCERY_COUNTER) > 6.0:
		return "counter front spot is blocked (moved to %s)" % at
	if near.is_empty() or near["id"] != "tendero":
		return "tendero not in reach from the counter"
	if not aisle.is_empty() or not island.is_empty():
		return "tendero in reach from the aisle or the island"
	return ""


func test_tendero_conversation_and_typed_order() -> String:
	var s := _grocery()
	var opened: bool = s.talk.start()
	var speaker := str(s.talk.runner.view.get("speaker", ""))
	var input: Dictionary = s.talk.runner.advance()
	s.talk._show(input)
	s.talk._on_submitted("Un refresco, por favor")
	var result := str(s.talk.runner.last_match.get("result", ""))
	var node := _node(s)
	s.end_talk()
	var closed: bool = not s.talk.is_open()
	s.queue_free()
	if not opened or speaker != "vgb.chr.shop_tendero":
		return "conversation opened=%s speaker %s" % [opened, speaker]
	if input.get("kind") != "input" or not input.get("menu", false):
		return "after the greeting: %s (typing first, list as fallback expected)" % input.get("kind")
	if result != "intent" or node != "r01":
		return "typed order matched %s, went to %s" % [result, node]
	return "" if closed else "conversation still open after end_talk"


## A street person given a conversation, with the player far away.
func _street(id: String) -> Array:
	PaintedTravel.go("vgb.section.main_street", "vgb.screen.main_street_01", "", 0.0)
	var s: Node = load(SCENE).instantiate()
	tree.root.add_child(s)
	s.set_process(false)
	s.talk.settings = UiSettings.new().load_file("")
	for w in s.walkers:
		if w["id"] == id:
			w["entry"] = (w["entry"] as Dictionary).duplicate()
			w["entry"]["dialogue"] = "vgb.dlg.shop_barista"
			w["entry"]["greet"] = "vgb.str.cafe_01_01"
			# only this person talks, whoever else on the street has a conversation in content
			s.talk.people.clear()
			for other in s.walkers:
				other["talks"] = false
			s.make_talkable(w)
			s.player.position = w["who"].position + Vector2(0, 300)
			return [s, w]
	return [s, {}]


func test_walker_stops_turns_and_greets() -> String:
	var got := _street("mujer_calle")
	var s: Node = got[0]
	var w: Dictionary = got[1]
	var who: PlayerController = w["who"]
	w["wait"] = 0.0
	for i in 30:
		s.live(0.05)
	var walked := who.position
	s.player.position = who.position + Vector2(40, 0)
	for i in 40:
		s.live(0.05)
	var held: bool = who.position == walked
	var faces := who.facing
	var greeted: bool = w.get("speech") != null
	var opened: bool = s.talk.start()
	for i in 200:
		s.live(0.05)
	var stayed: bool = who.position == walked and w.get("speech") == null
	s.end_talk()
	for i in 200:
		s.live(0.05)
	var went_on: bool = who.position != walked
	s.queue_free()
	if not held or faces != "right" or not greeted:
		return "held %s, faces %s, greeted %s" % [held, faces, greeted]
	if not opened or not stayed:
		return "opened %s, stayed while talking %s" % [opened, stayed]
	return "" if went_on else "the walker never went on"


func test_standing_person_turns_back_when_the_player_leaves() -> String:
	var got := _street("vecina_platica")
	var s: Node = got[0]
	var w: Dictionary = got[1]
	var who: PlayerController = w["who"]
	for i in 10:
		s.live(0.05)
	var before := who.facing
	s.player.position = who.position + Vector2(40, 0)
	for i in 200:
		s.live(0.05)
	var near := who.facing
	s.player.position = who.position + Vector2(0, 300)
	for i in 3:
		s.live(0.05)
	var after := who.facing
	s.queue_free()
	return "" if [before, near, after] == ["left", "right", "left"] else "faced %s, %s, %s" % [before, near, after]


## Content check: everyone with a dialogue on a painted section can be walked up to, has a name to
## show, and their conversation opens with both people in view.
func test_every_talkable_person_opens() -> String:
	var reg := ContentRegistry.new()
	reg.load_roots(ContentRegistry.default_roots())
	var errors := PackedStringArray()
	var checked := 0
	for cid in reg.crowds:
		var section := str(reg.crowds[cid].get("section", ""))
		var folk: Array = reg.crowds[cid].get("people", []).filter(func(p): return p.has("dialogue"))
		if section == "" or folk.is_empty():
			continue
		PaintedTravel.go(section, str(reg.section_screens(section)[0]["id"]), "", 0.0)
		var s: Node = load(SCENE).instantiate()
		tree.root.add_child(s)
		s.set_process(false)
		s.talk.settings = UiSettings.new().load_file("")
		for p in folk:
			checked += 1
			var problem := _opens(s, p)
			if problem != "":
				errors.append("%s/%s %s" % [cid, p["id"], problem])
		s.queue_free()
	if checked < 6:
		errors.append("only %d talkable people found" % checked)
	return "; ".join(errors)


## "" when the player can stand near person `p` and open their conversation.
func _opens(s: Node, p: Dictionary) -> String:
	var found: Array = s.talk.people.filter(func(x): return x["id"] == p["id"])
	if found.is_empty():
		return "is not talkable"
	if s.registry.character_name(str(p.get("character", ""))) == "":
		return "has no name"
	var who: PlayerController = found[0]["who"]
	who.visible = true
	for d: float in [18, 26, 34, 42, 60, 80]:
		for a: int in 16:
			var at: Vector2 = who.position + Vector2.from_angle(TAU * a / 16.0) * d
			if s.keep_out(at) != at:
				continue
			s.player.position = at
			if s.talk.in_reach().get("id", "") != p["id"]:
				continue
			var ok: bool = s.talk.start()
			s.end_talk()
			return "" if ok else "does not open"
	return "cannot be reached"


## Matt's flag 225: the talk button lit at the bakery till and did nothing, because a room at 2x is too
## low for two whole frames. Every open spot where the button lights must open the talk, on a phone-wide
## and on a plain view, and the room's zoom comes back after.
func test_talk_opens_wherever_the_button_lights() -> String:
	var errors := PackedStringArray()
	for sec: String in ["panaderia", "grocery", "farmacia", "tlapaleria", "cafe"]:
		PaintedTravel.go("vgb.section." + sec, "vgb.screen.%s_01" % sec, "from_street", 0.0)
		var s: Node = load(SCENE).instantiate()
		tree.root.add_child(s)
		s.set_process(false)
		s.camera.set_views([] as Array[Dictionary], 2.0)
		for p in s.talk.people:
			var who: PlayerController = p["who"]
			var reach := int(p["reach"])
			var spots := 0
			for dx in range(-reach, reach + 1, 4):
				for dy in range(-reach, reach + 1, 4):
					var at := who.position + Vector2(dx, dy)
					if s.keep_out(at) != at:
						continue
					s.player.position = at
					if s.talk.in_reach() != p:
						continue
					spots += 1
					var r: Dictionary = s.camera.begin_talk([s.player, who])
					s.camera.end_conversation()
					if not r["fits"] or s.camera.zoom != Vector2(2, 2):
						errors.append("%s at %s fits %s, zoom after %s" % [p["id"], at, r["fits"], s.camera.zoom])
			if spots < 20:
				errors.append("%s: only %d spots" % [p["id"], spots])
		if sec == "panaderia":
			s.player.position = Vector2(59, 188)
			if not s.talk.start() or s.talk.partner["id"] != "cajera" or s.camera.zoom != Vector2(2, 2):
				errors.append("the till itself does not open at 2x")
			s.end_talk()
		s.queue_free()
	return "; ".join(errors.slice(0, 5))


## Matt's flag 224: the grocery counter is drawn in steps, and feet slipped along the lines between them.
func test_nobody_walks_onto_the_grocery_counter() -> String:
	var s := _grocery()
	var errors := PackedStringArray()
	for y in range(160, 345):
		s.player.position = s.keep_out(Vector2(236, y + 0.5))
		for dir: Vector2 in [Vector2(1, 0), Vector2(1, 0.4), Vector2(1, -0.4)]:
			for i in 60:
				s._walk(s.player, dir, 1.0 / 60)
				if s._touches_solid(s.player.position) or (s.player.position.x > 275 and s.player.position.y < 345):
					errors.append("from y %d reached %s" % [y, s.player.position])
					break
	s.queue_free()
	return "; ".join(errors.slice(0, 5))
