extends RefCounted
## Store hours on painted exits (D-070, docs/painted/doors.md): the café's portal entrance is open
## 7:00 to 21:00 game time; outside those hours walking into it shows its closed sign up close
## instead of entering, and the sign is only shown while closed.

const SCENE := "res://scenes/painted_square/square_screen.tscn"

var tree: SceneTree


func setup(t: SceneTree) -> void:
	tree = t


func _square() -> Node:
	PaintedTravel.pending = {}
	var s: Node = load(SCENE).instantiate()
	tree.root.add_child(s)
	s.set_process(false)
	return s


func _cafe_exit(s: Node) -> Dictionary:
	for e in s.exits:
		if e["id"] == "to_cafe":
			return e
	return {}


## Seconds into the looping day at game hour `h`.
func _at(s: Node, h: float) -> float:
	return fposmod(h - float(s.day.get("first_hour", 9.0)), 24.0) / 24.0 * s.loop_s()


func test_hour_follows_the_clock() -> String:
	var s := _square()
	var start: float = s.hour_at(0.0)
	var half: float = s.hour_at(s.loop_s() / 2.0)
	s.queue_free()
	return "" if is_equal_approx(start, 9.0) and is_equal_approx(half, 21.0) else "hours %s, %s" % [start, half]


func test_cafe_open_by_day_closed_at_night() -> String:
	var s := _square()
	var e := _cafe_exit(s)
	var at10: bool = s.exit_open(e, _at(s, 10.0))
	var at22: bool = s.exit_open(e, _at(s, 22.0))
	var at3: bool = s.exit_open(e, _at(s, 3.0))
	var at7: bool = s.exit_open(e, _at(s, 7.0))
	s.queue_free()
	if e.is_empty() or not e.has("hours"):
		return "to_cafe has no hours"
	return "" if at10 and at7 and not at22 and not at3 else "open at 10/7/22/3: %s %s %s %s" % [at10, at7, at22, at3]


func test_overnight_hours() -> String:
	var s := _square()
	var e := {"hours": [18.0, 2.0]}
	var ok: bool = s.exit_open(e, _at(s, 23.0)) and s.exit_open(e, _at(s, 1.0)) and not s.exit_open(e, _at(s, 12.0))
	s.queue_free()
	return "" if ok else "18 to 2 not open across midnight"


func test_closed_sign_only_while_closed() -> String:
	var s := _square()
	var e := _cafe_exit(s)
	var sg: PaintedSign = e.get("sign")
	s.clock = _at(s, 12.0)
	s._update_hours()
	var day_seen: bool = sg.visible if sg else true
	s.clock = _at(s, 23.0)
	s._update_hours()
	var night_seen: bool = sg.visible if sg else false
	s.queue_free()
	if sg == null:
		return "to_cafe has no closed sign"
	return "" if not day_seen and night_seen else "sign visible by day %s, at night %s" % [day_seen, night_seen]


func test_closed_entrance_shows_sign_instead_of_entering() -> String:
	var s := _square()
	var e := _cafe_exit(s)
	s.clock = _at(s, 23.0)
	s.player.position = (e["rect"] as Rect2).get_center()
	s.armed = true
	s._process(0.0)
	var went: bool = s.travelling
	var read: bool = s.reading == e.get("sign")
	s.queue_free()
	if went:
		return "entered the café while closed"
	return "" if read else "closed sign not shown at the entrance"


func test_open_entrance_enters() -> String:
	var s := _square()
	var e := _cafe_exit(s)
	s.clock = _at(s, 12.0)
	s.player.position = (e["rect"] as Rect2).get_center()
	s.armed = true
	s._process(0.0)
	var went: bool = s.travelling
	PaintedTravel.pending = {}
	s.queue_free()
	return "" if went else "did not enter the café while open"
