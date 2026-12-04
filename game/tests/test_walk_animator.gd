extends RefCounted
## AC-ART-01 (timing part): strides follow ground distance, one cycle covers 2 tiles.

const WALK := {"sequence": [1, 0, 2, 0], "frame_ms": 133, "advance_px": 16}


func _anim() -> WalkAnimator:
	var a := WalkAnimator.new()
	a.configure(WALK, {"sequence": [0]})
	return a


func test_start_shows_step_a_and_stop_returns_to_neutral() -> String:
	var a := _anim()
	if a.update(true, 2.0, 1.0 / 60.0) != 1:
		return "first moving frame should be step A (column 1)"
	if a.update(false, 0.0, 1.0 / 60.0) != 0:
		return "stopping should show column 0"
	return ""


func test_one_step_per_16_px_and_cycle_is_two_tiles() -> String:
	# 120 px/s at 60 fps = 2 px per frame.
	var a := _anim()
	var dist := 0.0
	var changes: Array[float] = []
	var last := a.update(true, 2.0, 1.0 / 60.0)
	dist += 2.0
	for i in 200:
		var col := a.update(true, 2.0, 1.0 / 60.0)
		dist += 2.0
		if col != last:
			changes.append(dist)
			last = col
	for i in range(1, changes.size()):
		if not is_equal_approx(changes[i] - changes[i - 1], 16.0):
			return "stride %d is %.1f px, want 16" % [i, changes[i] - changes[i - 1]]
	# Columns 1,0,2,0 then back to 1: four strides of 16 px = 64 px = 2 tiles of 32 px.
	if not is_equal_approx(16.0 * WALK["sequence"].size(), 64.0):
		return "cycle length"
	return "" if changes.size() >= 20 else "too few steps: %d" % changes.size()


func test_step_time_at_default_speed_matches_frame_ms() -> String:
	# At 120 px/s, 16 px take 133 ms, so distance timing and the walk-in-place fallback agree.
	var ms := 16.0 / 120.0 * 1000.0
	return "" if absf(ms - WALK["frame_ms"]) < 1.0 else "16 px at 120 px/s = %.1f ms" % ms


func test_sequence_order() -> String:
	var a := _anim()
	var seen: Array[int] = [a.update(true, 0.5, 0.0)]
	for i in 4:
		seen.append(a.update(true, 16.0, 0.0))
	return "" if seen == [1, 0, 2, 0, 1] else "sequence %s" % [seen]


func test_walking_in_place_uses_frame_ms() -> String:
	var a := _anim()
	a.update(true, 0.0, 0.0)
	var col := a.update(true, 0.0, 0.132)
	if col != 1:
		return "advanced before frame_ms"
	col = a.update(true, 0.0, 0.002)
	return "" if col == 0 else "did not advance after frame_ms (col %d)" % col
