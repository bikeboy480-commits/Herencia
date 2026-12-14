extends RefCounted
## Doors between painted sections (D-062, docs/painted/doors.md): an exit only fires once the feet
## have left every exit, taking it hands the target section, spawn and time of day to the next
## scene, arriving places and turns the player at that spawn, a room smaller than the view is
## centred, and door states and the closed door's sign board come from the building ledger.

const SCENE := "res://scenes/painted_square/square_screen.tscn"
const STORE := "vgb.section.test_store"
const STORE_SCREEN := "vgb.screen.test_store_01"

var tree: SceneTree


func setup(t: SceneTree) -> void:
	tree = t


func _spawn() -> Node:
	var s: Node = load(SCENE).instantiate()
	tree.root.add_child(s)
	s.set_process(false)
	return s


func _exit(s: Node, id: String) -> Dictionary:
	for e in s.exits:
		if e["id"] == id:
			return e
	return {}


func test_square_has_the_store_door_exit() -> String:
	PaintedTravel.pending = {}
	var s := _spawn()
	var e := _exit(s, "to_store")
	var section: String = s.section_id
	s.queue_free()
	if section != "vgb.section.square":
		return "opened directly, expected the square, got %s" % section
	if e.is_empty():
		return "square has no to_store exit"
	return "" if e["to"] == STORE_SCREEN and e["spawn"] == "from_street" else "to_store leads to %s/%s" % [e["to"], e["spawn"]]


func test_exit_fires_only_after_stepping_off() -> String:
	PaintedTravel.pending = {}
	var s := _spawn()
	var e := _exit(s, "to_store")
	var inside: Vector2 = (e["rect"] as Rect2).get_center()
	s.player.position = inside
	s.armed = false
	var on_arrival: Dictionary = s.exit_underfoot()
	s.player.position = inside + Vector2(0, 40)
	var off: Dictionary = s.exit_underfoot()
	s.player.position = inside
	var back_on: Dictionary = s.exit_underfoot()
	s.queue_free()
	if not on_arrival.is_empty():
		return "exit fired while standing on it before stepping off"
	if not off.is_empty():
		return "exit fired away from its rect"
	return "" if back_on.get("id", "") == "to_store" else "exit did not fire after stepping back on"


func test_taking_an_exit_hands_over_section_spawn_and_clock() -> String:
	PaintedTravel.pending = {}
	var s := _spawn()
	s.clock = 42.5
	var ok: bool = s.take_exit(_exit(s, "to_store"))
	var travelling: bool = s.travelling
	var again: bool = s.take_exit(_exit(s, "to_store"))
	s.queue_free()  # also stops the fade before it changes scene
	var trip := PaintedTravel.take()
	if not ok or not travelling:
		return "take_exit did not start the trip"
	if again:
		return "a second exit started while travelling"
	var want := {"section": STORE, "screen": STORE_SCREEN, "spawn": "from_street", "clock": 42.5}
	return "" if trip == want else "trip %s, expected %s" % [trip, want]


func test_arriving_in_a_small_room() -> String:
	PaintedTravel.go(STORE, STORE_SCREEN, "from_street", 30.0)
	var s := _spawn()
	var msg := ""
	if s.section_id != STORE:
		msg = "arrived in %s" % s.section_id
	elif not PaintedTravel.pending.is_empty():
		msg = "trip was not cleared on arrival"
	elif s.player.position != Vector2(160, 204) or s.player.facing != "up":
		msg = "player at %s facing %s, expected (160, 204) up" % [s.player.position, s.player.facing]
	elif not is_equal_approx(s.clock, 30.0):
		msg = "clock %s, expected the street's 30" % s.clock
	elif s.size != Vector2i(320, 240):
		msg = "room is %s, expected 320x240" % s.size
	elif s.walkers.size() != 0:
		msg = "the street crowd followed you in"
	else:
		var c := PixelCamera2D.compute_center(s.player.position, s.camera.follow_offset, s.camera.bounds, Vector2i(640, 360))
		if c != Vector2i(160, 120):
			msg = "small room not centred: camera at %s" % c
	var back := _exit(s, "to_street")
	s.queue_free()
	if msg != "":
		return msg
	return "" if back.get("to", "") == "vgb.screen.square_02" and back.get("spawn", "") == "from_store" else "no way back to the square"


func test_closed_door_state_and_sign_board() -> String:
	PaintedTravel.go(STORE, STORE_SCREEN, "from_street", 0.0)
	var s := _spawn()
	var msg := ""
	if s.doors.size() != 1:
		msg = "expected 1 ledger door, got %d" % s.doors.size()
	else:
		var d: Dictionary = s.doors[0]
		if d["state"] != "closed_sign" or d["sign"] != "back_sign" or d["exit"] != "":
			msg = "door read as %s" % d
		var sign: PaintedSign = null
		for sg in s.signs:
			if sg.id == "back_sign":
				sign = sg
		if sign == null:
			msg = "closed door's sign not drawn"
		elif sign.board.size() != 2 or sign.board_rect() != Rect2i(240, 52, 52, 14):
			msg = "sign board %s at %s" % [sign.board, sign.board_rect()]
		else:
			s.player.position = Vector2(266, 108)
			if s.sign_in_reach() != sign:
				msg = "closed door's sign cannot be read from its reading spot"
	s.queue_free()
	return msg


func test_back_on_the_square_at_the_store_door() -> String:
	PaintedTravel.go("vgb.section.square", "vgb.screen.square_02", "from_store", 10.0)
	var s := _spawn()
	var pos: Vector2 = s.player.position
	var facing: String = s.player.facing
	var under: Dictionary = s.exit_underfoot()
	var crowd: int = s.walkers.size()
	s.queue_free()
	if pos != Vector2(1313, 252) or facing != "down":
		return "arrived at %s facing %s" % [pos, facing]
	if not under.is_empty():
		return "arrival spot is on an exit"
	return "" if crowd > 0 else "square crowd missing after coming back"
