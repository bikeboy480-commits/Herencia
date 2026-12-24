extends RefCounted
## Orchards and east river walk (vgb.section.orchards) and the school's side of the join: the four flights and their
## landings in both directions, the way past the crates, walls and trunks, both joins, and who stands in front of whom.

const SCENE := "res://scenes/painted_square/square_screen.tscn"
const ORCHARDS := ["vgb.section.orchards", "vgb.screen.orchards_01"]
const SCHOOL := ["vgb.section.school_court", "vgb.screen.school_court_01"]
## Flight: a spot on the landing above it and one on the landing below.
const FLIGHTS := {
	"orange_gate": [Vector2(352, 236), Vector2(352, 312)],
	"peach_lane_gate": [Vector2(506, 312), Vector2(506, 362)],
	"peach_river_gate": [Vector2(502, 528), Vector2(502, 607)],
	"beach_steps": [Vector2(437, 612), Vector2(437, 718)],
}
const WAYS := [Vector2.UP, Vector2.DOWN, Vector2.LEFT, Vector2.RIGHT, Vector2(-1, -1), Vector2(1, -1), Vector2(-1, 1), Vector2(1, 1)]

var tree: SceneTree


func setup(t: SceneTree) -> void:
	tree = t


func _open(place: Array, spawn := "start") -> Node:
	PaintedTravel.go(place[0], place[1], spawn, 0.4)
	var s: Node = load(SCENE).instantiate()
	tree.root.add_child(s)
	s.set_process(false)
	s.walkers.clear()  # nobody in the way
	return s


func _step(s: Node, input: Vector2) -> void:
	s._walk(s.player, input, 1.0 / 60.0)


## Walks from where the player stands to [param to] the way the stick does.
## Returns the flights that were climbed on the way, or ["stuck at ..."].
func _go(s: Node, to: Vector2) -> Array:
	var on: Array = []
	for leg: Vector2 in s.route(s.player.position, to):
		var frames := 0
		while s.player.position.distance_to(leg) > 3.0:
			var d: Vector2 = leg - s.player.position
			_step(s, d.normalized())
			var id := str(s.stairs.flight_at(s.player.position).get("id", ""))
			if id != "" and id not in on:
				on.append(id)
			frames += 1
			if frames > 1500:
				return ["stuck at %s on the way to %s" % [s.player.position, to]]
	return on


func _tour(s: Node, points: Array) -> String:
	s.player.position = points[0]
	s.stairs.reset(s.player, s.base_speed)
	for p: Vector2 in points:
		if not s.on_ground(p):
			return "%s is not open ground" % p
	for i in range(1, points.size()):
		var on := _go(s, points[i])
		if not on.is_empty() and str(on[0]).begins_with("stuck"):
			return on[0]
	return ""


func test_four_flights_both_ways_with_their_landings() -> String:
	var s := _open(ORCHARDS)
	var bad := ""
	for id: String in FLIGHTS:
		var top: Vector2 = FLIGHTS[id][0]
		var foot: Vector2 = FLIGHTS[id][1]
		for trip in [[top, foot, Vector2.DOWN], [foot, top, Vector2.UP]]:
			s.player.position = trip[0]
			s.stairs.reset(s.player, s.base_speed)
			var met := false
			var frames := 0
			while (trip[1].y - s.player.position.y) * trip[2].y > 0.0 and frames < 900:
				_step(s, trip[2])
				met = met or s.stairs.flight_at(s.player.position).get("id", "") == id
				frames += 1
			for i in 20:  # the bob settles on the landing
				_step(s, Vector2.ZERO)
			if frames >= 900 or not met or absf(s.player.position.x - trip[0].x) > 1.0:
				bad += "%s %s stopped at %s (on stairs: %s). " % [id, trip[2], s.player.position, met]
			elif not s.stairs.flight_at(s.player.position).is_empty() or s.player.sprite.position.y != 0.0:
				bad += "%s %s does not end on a flat landing. " % [id, trip[2]]
		# along both edges of the flight as well: nobody slips off the side
		var r := Rect2(s.stairs.flights.filter(func(f): return f["id"] == id)[0].get("rect", Rect2()))
		if r.has_area():
			for x in [r.position.x + 1.0, r.end.x - 1.0]:
				s.player.position = Vector2(x, r.get_center().y)
				for i in 30:
					_step(s, Vector2.LEFT if x < r.get_center().x else Vector2.RIGHT)
				if absf(s.player.position.x - x) > 2.0:
					bad += "%s can be left sideways at x %d. " % [id, x]
	s.queue_free()
	return bad


func test_ways_through_the_section() -> String:
	var s := _open(ORCHARDS)
	var bad := ""
	var tours := {
		"past the crates between the rows": [Vector2(352, 240), Vector2(250, 200), Vector2(230, 150), Vector2(120, 210), Vector2(200, 230), Vector2(352, 240)],
		"round every orange row": [Vector2(60, 60), Vector2(320, 60), Vector2(530, 60), Vector2(470, 160), Vector2(60, 150), Vector2(60, 280), Vector2(480, 235)],
		"round the peach rows": [Vector2(506, 362), Vector2(560, 480), Vector2(420, 440), Vector2(180, 430), Vector2(160, 520), Vector2(420, 480), Vector2(502, 528)],
		"the loop": [Vector2(18, 402), Vector2(300, 311), Vector2(560, 312), Vector2(700, 300), Vector2(930, 370), Vector2(985, 440), Vector2(915, 600), Vector2(500, 607), Vector2(18, 603)],
		"to the doors and seats": [Vector2(679, 284), Vector2(585, 312), Vector2(860, 280), Vector2(700, 545), Vector2(720, 610), Vector2(860, 600), Vector2(1000, 616)],
		"behind the house": [Vector2(630, 480), Vector2(650, 390), Vector2(780, 390), Vector2(800, 500), Vector2(700, 560), Vector2(630, 480)],
		"down to the beach and back": [Vector2(437, 612), Vector2(437, 716), Vector2(560, 710), Vector2(480, 735), Vector2(437, 612)],
	}
	for name: String in tours:
		var problem := _tour(s, tours[name])
		if problem != "":
			bad += "%s: %s. " % [name, problem]
	s.queue_free()
	return bad


## From spots all over both sections, pushes in all eight directions: feet stay on open ground, never jump, and can
## always come away again.
func test_nobody_sticks_or_slips_through() -> String:
	var bad := ""
	for place in [ORCHARDS, SCHOOL]:
		var s := _open(place)
		var x0 := 0 if place == ORCHARDS else 1040
		for y in range(40, 760, 24):
			for x in range(x0 + 12, int(s.size.x), 24):
				var at := Vector2(x, y)
				if not s.on_ground(at) or s._in_solid(at):
					continue
				for way: Vector2 in WAYS:
					s.player.position = at
					for i in 12:
						var was: Vector2 = s.player.position
						_step(s, way)
						if not s.on_ground(s.player.position) or s.player.position.distance_to(was) > 7.0:
							bad += "%s pushed %s jumps to %s. " % [was, way, s.player.position]
							break
					var held: Vector2 = s.player.position
					var free := false
					for back: Vector2 in WAYS:
						s.player.position = held
						for i in 6:
							_step(s, back)
						free = free or s.player.position.distance_to(held) > 5.0
						if free:
							break
					if not free:
						bad += "stuck at %s. " % held
		s.queue_free()
	return bad.left(600)


func test_walls_trunks_and_water_hold() -> String:
	var s := _open(ORCHARDS)
	var bad := ""
	# trunks, crates, walls, house, tank, table, benches, river
	for p: Vector2 in [Vector2(126, 122), Vector2(270, 116), Vector2(430, 204), Vector2(190, 205), Vector2(230, 200), Vector2(200, 285),
			Vector2(420, 280), Vector2(605, 450), Vector2(300, 570), Vector2(700, 480), Vector2(690, 520), Vector2(850, 490),
			Vector2(850, 575), Vector2(670, 594), Vector2(960, 594), Vector2(50, 640), Vector2(160, 660), Vector2(550, 770), Vector2(300, 690), Vector2(700, 660)]:
		if s.on_ground(p):
			bad += "%s is open. " % p
	s.queue_free()
	return bad


## Both sides open at the same rows, every row at the edge is a way through, the arrival spot is close to where the
## feet left and is not itself a way out, and there is no other way out of the orchards.
func test_school_join_both_ways() -> String:
	var bad := ""
	var a := _open(ORCHARDS)
	var b := _open(SCHOOL)
	for pair in [[a, b, 3.0, 1309.0, Vector2.LEFT], [b, a, 1309.0, 3.0, Vector2.RIGHT]]:
		var from: Node = pair[0]
		var to: Node = pair[1]
		var used := {}
		for y in range(375, 625):
			var at := Vector2(pair[2], y + 0.5)
			if not from.on_ground(at):
				continue
			if not to.on_ground(Vector2(pair[3], y + 0.5)):
				bad += "row %d is open on one side only. " % y
			from.player.position = at
			from.armed = true
			var e: Dictionary = from.exit_underfoot()
			if e.is_empty():
				bad += "row %d is an invisible wall. " % y
				continue
			used[e["id"]] = true
			var there: Vector2 = Vector2.INF
			for sp in to.registry.painted_screens[str(e["to"])]["spawns"]:
				if sp["id"] == e["spawn"]:
					there = Vector2(sp["at"][0], sp["at"][1])
			if absf(there.y - y) > 48.0:
				bad += "row %d arrives at %s. " % [y, there]
			to.player.position = there
			to.armed = true
			if not to.on_ground(there) or not to.exit_underfoot().is_empty():
				bad += "arrival %s is shut or a way out. " % there
		if used.size() != 4:
			bad += "%d ways used, not 4. " % used.size()
	if a.exits.size() != 4:
		bad += "the orchards have %d ways out. " % a.exits.size()
	# from the loop path of the school over the lot to both trails and back
	b.set_process(false)
	var problem := _tour(b, [Vector2(1050, 440), Vector2(1150, 400), Vector2(1294, 402), Vector2(1200, 500), Vector2(1294, 603), Vector2(1130, 630), Vector2(1050, 646), Vector2(1080, 540)])
	if problem != "":
		bad += "school side: " + problem
	a.queue_free()
	b.queue_free()
	return bad.left(600)


## Feet above a tree's base row stand behind it, feet below it in front. The river tree hides people on both sides of
## the join, and the swing, which is its own picture, hangs in front of it.
func test_in_front_and_behind() -> String:
	var bad := ""
	var s := _open(ORCHARDS)
	for spot in [
			[Vector2(430, 170), true, "behind an orange tree"], [Vector2(430, 218), false, "in front of an orange tree"],
			[Vector2(270, 95), true, "behind an upper orange tree"], [Vector2(230, 232), false, "in front of the crates"],
			[Vector2(230, 500), true, "behind a peach tree"], [Vector2(850, 440), true, "behind the guava"], [Vector2(850, 510), false, "in front of the guava"],
			[Vector2(50, 500), true, "under the river tree"], [Vector2(50, 603), true, "behind its trunk"], [Vector2(162, 606), true, "under the swing branch"],
			[Vector2(700, 395), true, "behind the pink house"], [Vector2(700, 552), false, "in front of the pink house"]]:
		if not s.on_ground(spot[0]):
			bad += "%s (%s) is shut. " % [spot[2], spot[0]]
		elif (s.covered(spot[0]) >= 0.4) != spot[1]:
			bad += "%s: %.0f%% covered. " % [spot[2], 100.0 * s.covered(spot[0])]
	s.queue_free()
	var b := _open(SCHOOL)
	if b.covered(Vector2(1300, 500)) < 0.4:
		bad += "the river tree stops at the join (%.0f%%). " % (100.0 * b.covered(Vector2(1300, 500)))
	b.queue_free()
	return bad
