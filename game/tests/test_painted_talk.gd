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
	var barista_faces: String = s.talk.partner["who"].facing if opened else ""
	s.end_talk()
	var closed: bool = not s.talk.is_open()
	s.queue_free()
	if not opened:
		return "conversation did not open"
	if kind != "line" or speaker != "vgb.chr.test_barista" or not node.begins_with("vgb.dlg.shop_barista#"):
		return "first view %s by %s at %s" % [kind, speaker, node]
	if barista_faces != "down":
		return "barista faces %s, not the player" % barista_faces
	return "" if closed else "conversation still open after end_talk"


## Greeting, then the reply list; the last option opens typing.
func _to_order_prompt(s: Node) -> Dictionary:
	s.talk.start()
	var menu: Dictionary = s.talk.runner.advance()
	s.talk._show(menu)
	var opts: Array = menu.get("options", [])
	var v: Dictionary = s.talk.runner.choose(opts.size() - 1)
	s.talk._show(v)
	return v


func _node(s: Node) -> String:
	return str(s.talk.runner.view.get("node", "")).get_slice("#", 1)


func test_menu_order_and_small_talk() -> String:
	var s := _cafe()
	s.talk.start()
	var menu: Dictionary = s.talk.runner.advance()
	var n_opts := (menu.get("options", []) as Array).size()
	var path := PackedStringArray()
	s.talk._show(s.talk.runner.choose(1))
	path.append(_node(s))
	s.talk._show(s.talk.runner.advance())
	path.append(_node(s))
	s.talk._show(s.talk.runner.advance())
	path.append(_node(s))
	s.talk._show(s.talk.runner.choose(0))
	path.append(_node(s))
	s.talk._show(s.talk.runner.advance())
	var done: bool = not s.talk.runner.is_active()
	s.end_talk()
	s.queue_free()
	if menu.get("kind") != "choice" or n_opts != 6:
		return "after the greeting: %s with %d options" % [menu.get("kind"), n_opts]
	if "/".join(path) != "r02/n07/n08/n09":
		return "order by list went %s" % "/".join(path)
	return "" if done else "conversation did not end after small talk"


func test_typed_order_is_understood() -> String:
	var s := _cafe()
	var v := _to_order_prompt(s)
	s.talk._on_submitted("Quiero un americano, por favor")
	var result := str(s.talk.runner.last_match.get("result", ""))
	var node := _node(s)
	s.end_talk()
	s.queue_free()
	if v.get("kind") != "input":
		return "typing option opened %s, expected input" % v.get("kind")
	if result != "intent":
		return "order matched as %s" % result
	return "" if node == "r02" else "after the order the view is %s" % node


func test_unclear_reply_asks_again() -> String:
	var s := _cafe()
	_to_order_prompt(s)
	s.talk._on_submitted("zzz")
	var mande := _node(s)
	s.talk._show(s.talk.runner.advance())
	s.talk._show(s.talk.runner.choose(0))
	var retry := _node(s)
	s.talk._on_submitted("Un pan dulce, por favor")
	var served := _node(s)
	s.end_talk()
	s.queue_free()
	if mande != "n05":
		return "an unmatched reply went to %s" % mande
	if retry != "n04":
		return "try again went to %s" % retry
	return "" if served == "r03" else "retry order went to %s" % served


func test_goodbye_and_decline() -> String:
	var s := _cafe()
	_to_order_prompt(s)
	s.talk._on_submitted("No, gracias")
	var typed := _node(s)
	s.end_talk()
	s.talk.start()
	s.talk._show(s.talk.runner.advance())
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
	return "" if reopened and first == "n01" else "reopening started at %s" % first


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
