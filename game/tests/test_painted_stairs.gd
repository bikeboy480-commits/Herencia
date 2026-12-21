extends RefCounted
## Stairs on painted screens (docs/painted/stairs.md): flights come from screen data (area or mask),
## the player is slower climbing than on flat paving, lifts between footfalls and lands on each step
## frame with a stone footstep, and leaving the flight puts speed and sprite back.

const SCENE := "res://scenes/painted_square/square_screen.tscn"
const TERRACE := "vgb.section.church_terrace"
const EAST := Vector2(435, 1080)  # foot of the front stair up from the square (terrace v8, 2026-12-21)
const ATRIO := Vector2(600, 900)  # open paving between the front stair and the east climb

var tree: SceneTree


func setup(t: SceneTree) -> void:
	tree = t


func _terrace() -> Node:
	PaintedTravel.go(TERRACE, "vgb.screen.church_terrace_01", "from_square", 0.4)
	var s: Node = load(SCENE).instantiate()
	tree.root.add_child(s)
	s.set_process(false)
	s.walkers.clear()  # nobody in the way
	return s


## Walks the player with `input` for `frames` frames; returns {moved, max_lift, footfalls}.
func _drive(s: Node, at: Vector2, input: Vector2, frames: int) -> Dictionary:
	s.player.position = at
	s.stairs.reset(s.player, s.base_speed)
	s.player.step(Vector2.ZERO, 0.016)
	var lift := 0.0
	var falls := 0
	for i in frames:
		s.stairs.before_step(s.player, s.base_speed, input, 1.0 / 60.0)
		s.player.step(input, 1.0 / 60.0)
		s.player.position = s.keep_out(s.player.position)
		if s.stairs.after_step(s.player, input) != "":
			falls += 1
		lift = maxf(lift, -s.player.sprite.position.y)
	return {"moved": s.player.position.distance_to(at), "max_lift": lift, "footfalls": falls}


## Terrace v8 (2026-12-21): one stairs mask holds the lane's lower flights, the front stair and the east climb; the
## atrio is flat; the lane is walked up to its exit into the lane section and no further.
func test_terrace_has_its_flights_and_the_lane_exit() -> String:
	var s := _terrace()
	var ids: Array = s.stairs.flights.map(func(f): return f["id"])
	var front: Dictionary = s.stairs.flight_at(Vector2(435, 1040))
	var flat: Dictionary = s.stairs.flight_at(ATRIO)
	var above_exit: bool = s.on_ground(Vector2(60, 600))
	var lane: Dictionary = s._exit_named("to_lane")
	s.queue_free()
	if ids != ["terrace_flights"]:
		return "flights %s" % [ids]
	if front.get("id") != "terrace_flights":
		return "front stair is not a flight: %s" % front.get("id")
	if above_exit:
		return "the lane above its exit is still walkable here"
	if lane.is_empty() or lane["rect"].position.y < 780:
		return "the lane exit is missing or too high: %s" % [lane]
	return "" if flat.is_empty() else "atrio paving reads as stairs"


func test_climbing_is_slower_than_paving() -> String:
	var s := _terrace()
	var stairs: Dictionary = _drive(s, EAST, Vector2.UP, 60)
	var flat: float = s.base_speed  # one second at walk speed
	s.queue_free()
	var ratio: float = stairs["moved"] / flat
	# eased in over about a sixth of a second, then 0.35 of walk speed: about 0.4 over one second
	return "" if ratio > 0.33 and ratio < 0.47 else "stairs/flat distance ratio %.2f (%.0f / %.0f px)" % [ratio, stairs["moved"], flat]


func test_descending_is_quicker_than_climbing() -> String:
	var s := _terrace()
	var up: Dictionary = _drive(s, Vector2(435, 1085), Vector2.UP, 90)
	var down: Dictionary = _drive(s, Vector2(435, 985), Vector2.DOWN, 90)
	s.queue_free()
	return "" if down["moved"] > up["moved"] * 1.15 else "down %.0f px, up %.0f px" % [down["moved"], up["moved"]]


func test_bob_and_footfalls_on_stairs_only() -> String:
	var s := _terrace()
	var stairs: Dictionary = _drive(s, EAST, Vector2.UP, 120)
	var flat: Dictionary = _drive(s, ATRIO, Vector2.LEFT, 60)
	var rest_y: float = s.player.sprite.position.y
	s.queue_free()
	if stairs["max_lift"] < 1.0 or stairs["max_lift"] > 3.0:
		return "lift on stairs %.1f px, expected 1-3" % stairs["max_lift"]
	if stairs["footfalls"] < 3:
		return "only %d footfalls in two seconds of climbing" % stairs["footfalls"]
	if flat["max_lift"] != 0.0 or flat["footfalls"] != 0:
		return "flat paving bobbed %.1f px / %d footfalls" % [flat["max_lift"], flat["footfalls"]]
	return "" if rest_y == 0.0 else "sprite left lifted off the stairs"


func test_crossing_sideways_barely_slows() -> String:
	var f := {"rises": Vector2.UP, "climb_speed": 0.5, "descend_speed": 0.65}
	var side := PaintedStairs.target_pace(f, Vector2.RIGHT)
	var diag := PaintedStairs.target_pace(f, Vector2(1, -1))
	var down := PaintedStairs.target_pace(f, Vector2.DOWN)
	if not is_equal_approx(side, 1.0):
		return "sideways pace %.2f" % side
	if diag <= 0.5 or diag >= 1.0:
		return "diagonal pace %.2f" % diag
	return "" if is_equal_approx(down, 0.65) else "down pace %.2f" % down


func test_mask_marks_a_flight() -> String:
	var img := Image.create(40, 30, false, Image.FORMAT_RGBA8)
	img.fill_rect(Rect2i(10, 5, 8, 20), Color.WHITE)
	var sc := {"origin": [100, 50], "stairs": [{"id": "masked", "mask": "m.png", "rises": "left", "bob_px": 1}]}
	var st := PaintedStairs.new()
	st.build([sc], Vector2i(200, 100), func(_sc, _path): return img)
	var on := st.flight_at(Vector2(112, 60))
	var off := st.flight_at(Vector2(105, 60))
	if on.get("id") != "masked" or on["rises"] != Vector2.LEFT or int(on["bob_px"]) != 1:
		return "mask flight not read: %s" % [on]
	if float(on["climb_speed"]) != 0.35 or str(on["surface"]) != "stone":
		return "defaults not filled"
	return "" if off.is_empty() else "pixel outside the mask marked"
