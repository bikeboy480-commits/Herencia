extends RefCounted
## Main village grey-box (docs/village-greybox.md): a day of village life run in seconds, the
## area sheet's trial crowd limits, the required contacts, walking the main line and both loops
## with the real player body, and the optional ways. Prints the measured numbers for the report.

const SCENE := "res://scenes/village_greybox/village_greybox.tscn"
const STEP := 0.1
const START := Vector2i(15, 30)
const CHURCH_DOOR := Vector2i(57, 23)

## Screens to count people on, by the cell the camera follows. Center: street and square.
const CENTER_VIEWS := [Vector2i(36, 31), Vector2i(45, 31), Vector2i(56, 30), Vector2i(58, 34), Vector2i(57, 22)]
const EDGE_VIEWS := [Vector2i(13, 30), Vector2i(9, 44), Vector2i(36, 21), Vector2i(50, 44), Vector2i(70, 44),
	Vector2i(74, 27), Vector2i(8, 17), Vector2i(84, 18)]
## Walking lanes: nobody may stand still in these (moving people can be walked through).
## Street frontage (row 30) is not lane; the street lane is rows 31 to 33.
const LANES := [Rect2i(25, 31, 23, 3), Rect2i(20, 30, 5, 4), Rect2i(8, 30, 12, 4), Rect2i(8, 34, 3, 20),
	Rect2i(33, 25, 2, 5), Rect2i(55, 24, 6, 2), Rect2i(57, 38, 2, 2), Rect2i(42, 36, 2, 2),
	Rect2i(42, 38, 2, 10), Rect2i(42, 47, 34, 2), Rect2i(74, 40, 2, 7), Rect2i(68, 26, 12, 2), Rect2i(78, 28, 2, 12),
	Rect2i(25, 23, 23, 2)]

var tree: SceneTree


func setup(t: SceneTree) -> void:
	tree = t


func _spawn(seed: int = 7) -> Node:
	var s: Node = load(SCENE).instantiate()
	s.settings_path = ""
	s.saves_root = "user://test_village_saves"
	s.rng.seed = seed
	tree.root.add_child(s)
	s.set_process(false)
	s.player.set_process(false)
	return s


func _put(s: Node, c: Vector2i) -> void:
	s.player.position = GridMapBuilder.feet_of(c)
	s.player.last_moved_px = 0.0


func _live(s: Node, seconds: float) -> void:
	for i in int(seconds / STEP):
		s.simulate(STEP)


## The screen the camera shows when following the player at cell `c`.
func _view(s: Node, c: Vector2i) -> Rect2:
	var size := Vector2(640, 360)
	var center := Vector2(PixelCamera2D.compute_center(GridMapBuilder.feet_of(c), Vector2i(0, -16), s.builder.bounds(), Vector2i(size)))
	return Rect2(center - size / 2.0, size)


func _in_lane(c: Vector2i) -> bool:
	for r in LANES:
		if r.has_point(c):
			return true
	return false


func test_every_place_in_the_routines_can_be_reached() -> String:
	var s := _spawn()
	var msg := ""
	var map: String = s.VILLAGE_MAP
	var cells: Array = []
	var crowd: Dictionary = s.registry.crowd_for(map)
	for k in ["people", "creatures"]:
		for d in crowd[k]:
			cells.append([d["id"], d["start"]])
			for c in d.get("spots", []):
				cells.append([d["id"], c])
			for steps in d.get("routine", {}).values():
				for op in steps:
					if op[0] == "go" and op[1] is Array:
						cells.append([d["id"], op[1]])
	for k in crowd["places"]:
		for c in crowd["places"][k]:
			cells.append([k, c])
	for e in cells:
		if s.find_path(START, s._cell(e[1]), false).is_empty():
			msg += "%s %s; " % [e[0], e[1]]
	s.free()
	return "" if msg == "" else "no way to: " + msg


## A whole day and a bit: dusk, night, and the next morning.
func test_a_day_of_village_life() -> String:
	var s := _spawn()
	_put(s, Vector2i(60, 36))
	var in_wall := {}
	var still := {}
	var standing_in_lane := {}
	var lane_s := {}
	var moved := {}  # id -> [position, step it last changed]
	var lamps_at_night := -1
	var lamps_by_day := -1
	var steps := int(1.15 * s.cycle_s() / STEP)
	for i in steps:
		s.simulate(STEP)
		if lamps_at_night < 0 and s.hour > 0.85:
			lamps_at_night = s.lit.size()
		if lamps_at_night >= 0 and lamps_by_day < 0 and s.hour > 0.1 and s.hour < 0.5:
			lamps_by_day = s.lit.size()
		for a in s.actors:
			if a is CreatureActor and a.kind == "flock":
				continue  # birds and insects fly over things
			var c: Vector2i = s.builder.cell_of(a.position)
			if not a.indoors and s.is_blocked(c):
				in_wall[a.id] = c
			if not moved.has(a.id) or moved[a.id][0] != a.position or a.indoors:
				moved[a.id] = [a.position, i]
			var idle_s: float = (i - moved[a.id][1]) * STEP
			if not a.indoors and a.unchanged_s > 45.0 and idle_s > 10.0:
				still[a.id] = a.activity
			if not a is CreatureActor and not a.indoors and idle_s > 0.0 and _in_lane(c):
				lane_s[a.id] = lane_s.get(a.id, 0.0) + STEP
				if lane_s[a.id] > 2.0:
					standing_in_lane[a.id] = c
			else:
				lane_s[a.id] = 0.0
	var stuck := {}
	for a in s.actors:
		if not a is CreatureActor and a.finished_loops == 0 and not a.indoors:
			stuck[a.id] = "%s %d" % [a.phase, a.index]
	var msg := ""
	if not in_wall.is_empty():
		msg += "in walls %s; " % in_wall
	if not stuck.is_empty():
		msg += "never finished a round %s; " % stuck
	if not still.is_empty():
		msg += "just standing there %s; " % still
	if not standing_in_lane.is_empty():
		msg += "standing in a walking lane %s; " % standing_in_lane
	if lamps_at_night != s.lamp_cells().size():
		msg += "%d of %d lamps lit at night; " % [lamps_at_night, s.lamp_cells().size()]
	if lamps_by_day != 0:
		msg += "%d lamps still lit next morning; " % lamps_by_day
	var back := 0
	for a in s.actors:
		if not a is CreatureActor and not a.indoors:
			back += 1
	if back < s.actors.filter(func(x): return not x is CreatureActor).size():
		msg += "only %d people came back out in the morning; " % back
	s.free()
	return msg


## The area sheet's trial limits: about 8 people on a center screen, 2 to 4 at the edges, at
## most 3 talkable people on any screen. Counted every 2 s over a whole day on fixed screens.
func test_crowding_stays_within_the_trial_limits() -> String:
	var s := _spawn()
	_put(s, Vector2i(86, 18))  # out of everyone's way
	var center: Array[int] = []
	var edge: Array[int] = []
	var edge_empty := 0
	var talk := 0
	for i in int(s.cycle_s() / 2.0):
		_live(s, 2.0)
		for c in CENTER_VIEWS:
			var n: Dictionary = s.on_screen(_view(s, c))
			center.append(n["people"])
			talk = maxi(talk, n["talkable"])
		for c in EDGE_VIEWS:
			var n: Dictionary = s.on_screen(_view(s, c))
			edge.append(n["people"])
			talk = maxi(talk, n["talkable"])
	center.sort()
	edge.sort()
	var p90 := func(a: Array[int]) -> int: return a[int(a.size() * 0.9)]
	print("  village crowding: center screens median %d, 90th pct %d, max %d; edge screens median %d, 90th pct %d, max %d; talkable max %d" % [
		center[center.size() / 2], p90.call(center), center[-1], edge[edge.size() / 2], p90.call(edge), edge[-1], talk])
	var msg := ""
	if p90.call(center) > s.CENTER_PEOPLE:
		msg += "center 90th percentile %d > %d; " % [p90.call(center), s.CENTER_PEOPLE]
	if center[-1] > s.CENTER_PEOPLE + 2:
		msg += "center max %d; " % center[-1]
	if p90.call(edge) > 4:
		msg += "edge 90th percentile %d > 4; " % p90.call(edge)
	var talk_cap: int = Tuning.load_section("crowds")["max_talkable_per_screen"]
	if talk > talk_cap:
		msg += "%d talkable on one screen; " % talk
	s.free()
	return msg


## The two required contacts are at their frontage at every hour, never indoors, and always
## have a free cell beside them that the player can walk to from the stop.
func test_required_contacts_are_always_there() -> String:
	var s := _spawn()
	_put(s, Vector2i(86, 18))
	var msg := ""
	var required: Array = s.actors.filter(func(a): return a.required)
	if required.size() != 2:
		return "%d required contacts, expected 2" % required.size()
	var homes := {}
	for a in required:
		homes[a] = s.builder.cell_of(a.position)
		if not s.talkable(a):
			msg += "%s has no conversation; " % a.id
	for i in int(1.1 * s.cycle_s() / 1.0):
		_live(s, 1.0)
		for a in required:
			var c: Vector2i = s.builder.cell_of(a.position)
			if a.indoors or not a.visible:
				msg += "%s gone at hour %.2f; " % [a.id, s.hour]
			elif absi(c.x - homes[a].x) + absi(c.y - homes[a].y) > 3:
				msg += "%s left its frontage at hour %.2f (%s); " % [a.id, s.hour, c]
			else:
				var ok := false
				for d in [Vector2i.UP, Vector2i.DOWN, Vector2i.LEFT, Vector2i.RIGHT, Vector2i(0, 2), Vector2i(2, 0), Vector2i(-2, 0)]:
					if not s.find_path(START, c + d, false).is_empty() or c + d == START:
						ok = true
						break
				if not ok:
					msg += "%s cannot be approached at hour %.2f; " % [a.id, s.hour]
		if msg != "":
			break
	s.free()
	return msg


func test_people_stop_to_talk_and_carry_on() -> String:
	var s := _spawn()
	_put(s, Vector2i(36, 23))
	_live(s, 1.0)
	var who: RoutineActor = s.actor("jardin")
	_put(s, s.builder.cell_of(who.position) + Vector2i(0, 2))
	s.player.facing = "up"
	var msg := ""
	var r: Dictionary = s.start_interaction("vgb.dlg.contacto", "", [s.player, who], who)
	if not r.get("fits", false) or not who.talking:
		msg += "no conversation %s; " % r
	var at := who.position
	_live(s, 20.0)
	if who.position != at:
		msg += "walked off while talking; "
	s.end_conversation()
	_live(s, 40.0)
	if who.talking or who.finished_loops == 0:
		msg += "did not go back to work; "
	# Someone without a conversation answers with a short line.
	var seller: RoutineActor = s.actor("verdulero")
	_put(s, s.builder.cell_of(seller.position) + Vector2i(0, 1))
	s.toggle_conversation()
	if not seller.talking or not s._speech.has(seller):
		msg += "no short answer; "
	s.free()
	return msg


func test_the_opossum_comes_out_at_dusk_hides_and_returns() -> String:
	var s := _spawn()
	_put(s, Vector2i(86, 21))
	var shy: CreatureActor = s.actor("tlacuache")
	var msg := ""
	s.simulate(STEP)
	if not shy.indoors:
		msg += "out in the day; "
	while s.hour < 0.66:
		s.simulate(STEP)
	if shy.indoors:
		msg += "never came out; "
	_put(s, s.builder.cell_of(shy.position) + Vector2i(2, 0))
	for i in 80:
		if shy.indoors:
			break
		s.player.last_moved_px = 2.0
		s.simulate(STEP)
	if not shy.indoors:
		msg += "did not hide; "
	s.player.last_moved_px = 0.0
	_live(s, 12.0)
	if shy.indoors:
		msg += "did not come back; "
	s.free()
	return msg


func test_drop_from_the_roofs_goes_one_way() -> String:
	var s := _spawn()
	var msg := ""
	if s.hop_target(Vector2i(72, 22), Vector2i.DOWN) != Vector2i(72, 26):
		msg += "no drop from the roofs (%s); " % s.hop_target(Vector2i(72, 22), Vector2i.DOWN)
	if s.hop_target(Vector2i(72, 26), Vector2i.UP) != Vector2i(72, 26):
		msg += "hopped up onto the roofs; "
	s.free()
	return msg


## Wherever the player stands on the main line, nobody solid may close every way on.
func test_player_is_never_boxed_in() -> String:
	var s := _spawn()
	var msg := ""
	for c in [Vector2i(16, 29), Vector2i(36, 31), Vector2i(51, 31), Vector2i(55, 32), Vector2i(36, 22), Vector2i(55, 29), Vector2i(54, 28)]:
		_put(s, c)
		for i in int(40.0 / STEP):
			s.simulate(STEP)
			var closed: Array[Vector2i] = []
			for a in s.actors:
				if a.collision_layer != 0:
					var ac: Vector2i = s.builder.cell_of(a.position)
					if ac != c and ac != CHURCH_DOOR and not s.is_blocked(ac):
						closed.append(ac)
						s._grid.set_point_solid(ac, true)
			if s._grid.get_id_path(c, CHURCH_DOOR).is_empty():
				msg += "boxed in at %s; " % c
			for ac in closed:
				s._grid.set_point_solid(ac, false)
			if msg != "":
				s.free()
				return msg
	s.free()
	return msg


## Walks: the main line from the stop to the church door, both loops back to the square, and
## the optional ways. Cells to pass in order.
const WALKS := {
	"main line: stop, bridge, street, square, church": [Vector2i(24, 31), Vector2i(47, 32), Vector2i(55, 30), CHURCH_DOOR],
	"hillside loop": [Vector2i(55, 30), Vector2i(48, 23), Vector2i(36, 23), Vector2i(34, 27), Vector2i(40, 32), Vector2i(55, 30)],
	"coffee loop": [Vector2i(55, 30), Vector2i(57, 40), Vector2i(74, 44), Vector2i(60, 47), Vector2i(42, 45), Vector2i(42, 36),
		Vector2i(47, 32), Vector2i(55, 30)],
	"road to the edge and back": [Vector2i(9, 34), Vector2i(9, 51), Vector2i(9, 34), START],
	"forest way to the clearing": [Vector2i(12, 26), Vector2i(12, 19), Vector2i(6, 16)],
	"back gardens to the footbridge": [Vector2i(30, 23), Vector2i(26, 23), Vector2i(26, 18), Vector2i(30, 15), Vector2i(26, 12), Vector2i(19, 10)],
	"roofs and the drop to the east path": [Vector2i(62, 18), Vector2i(68, 18), Vector2i(74, 17), Vector2i(72, 22), Vector2i(72, 26)],
	"east forest lookout": [Vector2i(70, 26), Vector2i(79, 26), Vector2i(85, 18)],
}


## Walks the real player body by real input and collisions through `legs`, hopping where the
## ground asks. Returns {error, seconds, empty, where, bumps}: `empty` is the longest stretch
## with nothing alive on screen; `bumps` counts times the player was held up by a person.
func _walk(s: Node, legs: Array) -> Dictionary:
	var view := Vector2(640, 360)
	var dt := 1.0 / 30.0
	var out := {"error": "", "seconds": 0.0, "empty": 0.0, "where": Vector2i.ZERO, "bumps": 0}
	var empty := 0.0
	var held := 0.0
	await tree.physics_frame
	await tree.physics_frame
	for leg in legs:
		var path: Array = _way_around_people(s, leg)
		var tries := 0
		while s.player.position.distance_to(GridMapBuilder.feet_of(leg)) > 4.0:
			tries += 1
			if tries > 30 * 60:
				out["error"] = "stuck at %s on the way to %s" % [s.builder.cell_of(s.player.position), leg]
				return out
			if tries % 45 == 0 and s._hop.is_empty():
				path = _way_around_people(s, leg)
			var to := GridMapBuilder.feet_of(leg)
			while not path.is_empty() and s.player.position.distance_to(GridMapBuilder.feet_of(path[0])) <= 4.0:
				path.pop_front()
			if not path.is_empty():
				to = GridMapBuilder.feet_of(path[0])
			var input: Vector2 = (to - s.player.position).normalized()
			var before: Vector2 = s.player.position
			s.move_over_terrain(input, dt)
			if s._hop.is_empty() and s.player.controllable:
				s.player.step(input, dt)
				var near_person := false
				for a in s.actors:
					near_person = near_person or (a.collision_layer != 0 and a.position.distance_to(s.player.position) < 30.0)
				if near_person and s.player.position.distance_to(before) < 0.3 * s.player.walk_speed * dt:
					held += dt
					if held >= 0.2 and held - dt < 0.2:
						out["bumps"] += 1
				else:
					held = 0.0
			s.simulate(dt)
			if tries % 15 == 0:
				await tree.physics_frame
			out["seconds"] += dt
			var center := Vector2(PixelCamera2D.compute_center(s.player.position, Vector2i(0, -16), s.builder.bounds(), Vector2i(view)))
			var seen := false
			for a in s.actors:
				seen = seen or (not a.indoors and Rect2(center - view / 2.0, view).has_point(a.position))
			empty = 0.0 if seen else empty + dt
			if empty > out["empty"]:
				out["empty"] = empty
				out["where"] = s.builder.cell_of(s.player.position)
	return out


func test_walks_are_walkable_with_company() -> String:
	var msg := ""
	for name in WALKS:
		var s := _spawn()
		var legs: Array = WALKS[name]
		_put(s, START if name.begins_with("main") or name.begins_with("road") or name.begins_with("forest") else legs[0])
		_live(s, 20.0)  # let the village get going
		var r: Dictionary = await _walk(s, legs)
		print("  village walk, %s: %.1f s, bumped by people %d, longest with nothing alive on screen %.1f s (near %s)" % [
			name, r["seconds"], r["bumps"], r["empty"], r["where"]])
		if r["error"] != "":
			msg += "%s: %s; " % [name, r["error"]]
		if name.begins_with("main") and r["bumps"] >= 2:
			msg += "main line: bumped %d times on the way to the church; " % r["bumps"]
		if not ("forest" in name or "roofs" in name) and r["empty"] > 5.0:
			msg += "%s: nothing alive for %.1f s near %s; " % [name, r["empty"], r["where"]]
		s.free()
	return msg


func _way_around_people(s: Node, to: Vector2i) -> Array:
	var here: Vector2i = s.builder.cell_of(s.player.position)
	var closed: Array[Vector2i] = []
	for a in s.actors:
		var c: Vector2i = s.builder.cell_of(a.position)
		if a.collision_layer != 0 and c != here and c != to and not s.is_blocked(c):
			closed.append(c)
			s._grid.set_point_solid(c, true)
	var path: Array = s.find_path(here, to, false)
	for c in closed:
		s._grid.set_point_solid(c, false)
	return path


func test_readout_counts_people_and_talkable_people_on_screen() -> String:
	var s := _spawn()
	_put(s, Vector2i(56, 30))
	s.camera.snap_now()
	_live(s, 5.0)
	var n: Dictionary = s.on_screen()
	var msg := ""
	if n["people"] < 3:
		msg += "only %d people on the square screen; " % n["people"]
	if n["talkable"] < 1:
		msg += "the cafe owner is not counted as talkable; "
	s._process(1.0 / 60.0)
	if not s.readout.text.contains("fps") or not s.readout.text.contains("people"):
		msg += "readout '%s'; " % s.readout.text
	s.free()
	return msg
