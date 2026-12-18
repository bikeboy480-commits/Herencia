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
