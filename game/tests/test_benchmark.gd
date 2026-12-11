extends RefCounted
## Grey-box benchmark (docs/benchmark-scene.md, stage 1): ten minutes of village life, run in
## seconds. Nobody gets stuck or walks through walls, everyone keeps doing things, the player
## is never boxed in, the ledge can be reached without the clue, and the shy creature hides and
## comes back.

const SCENE := "res://scenes/benchmark/benchmark.tscn"
const STEP := 0.1

var tree: SceneTree


func setup(t: SceneTree) -> void:
	tree = t


func _spawn() -> Node:
	var s: Node = load(SCENE).instantiate()
	s.settings_path = ""
	s.saves_root = "user://test_benchmark_saves"
	s.rng.seed = 7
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


func test_every_place_in_the_routines_can_be_reached() -> String:
	var s := _spawn()
	var msg := ""
	for map in s.life["maps"]:
		s._build_area(map, "")
		var cells: Array = []
		for k in ["actors", "creatures"]:
			for d in s.life["maps"][map][k]:
				cells.append([d["id"], d["start"]])
				for c in d.get("spots", []):
					cells.append([d["id"], c])
				for p in ["day", "dusk", "trade", "night"]:
					for op in d.get(p, []):
						if op[0] == "go" and op[1] is Array:
							cells.append([d["id"], op[1]])
		if map == s.EVENING_MAP:
			for k in s.life["places"]:
				for c in s.life["places"][k]:
					cells.append([k, c])
		var from: Vector2i = s.builder.cell_of(s.builder.player_start)
		for e in cells:
			if s.find_path(from, s._cell(e[1]), false).is_empty():
				msg += "%s %s; " % [e[0], e[1]]
	s.free()
	return "" if msg == "" else "no way to: " + msg


func test_ten_minutes_of_village_life() -> String:
	var s := _spawn()
	_put(s, Vector2i(86, 21))  # clear of the alley, so the thief dares to come out
	var in_wall := {}
	var stuck := {}
	var still := {}
	var moved := {}  # id -> [position, time it last changed]
	for i in int(600.0 / STEP):
		s.simulate(STEP)
		for a in s.actors:
			if a is CreatureActor and a.kind == "flock":
				continue  # birds fly over things
			if not a.indoors and s.is_blocked(s.builder.cell_of(a.position)):
				in_wall[a.id] = s.builder.cell_of(a.position)
			if not moved.has(a.id) or moved[a.id][0] != a.position or a.indoors:
				moved[a.id] = [a.position, i]
			var idle_s: float = (i - moved[a.id][1]) * STEP
			if not a.indoors and a.unchanged_s > 45.0 and idle_s > 10.0:
				still[a.id] = a.activity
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
	if s.lit.size() != s._lamp_cells().size():
		msg += "%d of %d lamps lit; " % [s.lit.size(), s._lamp_cells().size()]
	if s.actor("ladron").meals == 0:
		msg += "the thief never ate; "
	if s.hour != 1.0:
		msg += "hour %s" % s.hour
	s.free()
	return msg


## Wherever the player stands in the square, nobody solid may close every way out.
func test_player_is_never_boxed_in() -> String:
	var s := _spawn()
	var msg := ""
	for c in [Vector2i(68, 16), Vector2i(74, 23), Vector2i(66, 22), Vector2i(90, 19), Vector2i(94, 28), Vector2i(81, 23)]:
		_put(s, c)
		for i in int(40.0 / STEP):
			s.simulate(STEP)
			var closed: Array[Vector2i] = []
			for a in s.actors:
				if a.collision_layer != 0:
					var ac: Vector2i = s.builder.cell_of(a.position)
					if ac == c:
						if Rect2(a.position + RoutineActor.BODY.position, RoutineActor.BODY.size).intersects(
								Rect2(s.player.position + RoutineActor.BODY.position, RoutineActor.BODY.size)):
							msg += "%s is solid on top of the player at %s; " % [a.id, c]
						continue
					if not s.is_blocked(ac):
						closed.append(ac)
						s._grid.set_point_solid(ac, true)
			if s._grid.get_id_path(c, Vector2i(68, 32)).is_empty():
				msg += "boxed in at %s; " % c
			for ac in closed:
				s._grid.set_point_solid(ac, false)
			if msg != "":
				s.free()
				return msg
	s.free()
	return msg


func test_shy_creature_hides_and_returns() -> String:
	var s := _spawn()
	_put(s, Vector2i(95, 8))
	_live(s, 60.0)
	var shy: CreatureActor = s.actor("timida")
	var msg := ""
	if shy.indoors:
		msg += "never came out; "
	# Walking up to it: it hides.
	_put(s, s.builder.cell_of(shy.position) + Vector2i(2, 0))
	for i in 80:
		if shy.indoors:
			break
		s.player.last_moved_px = 2.0
		s.simulate(STEP)
	if not shy.indoors or shy.fled != 1:
		msg += "did not hide (fled %d); " % shy.fled
	# Standing still: it comes back and feeds close by.
	s.player.last_moved_px = 0.0
	_live(s, 12.0)
	if shy.indoors:
		msg += "did not come back; "
	var before := shy.fled
	_live(s, 20.0)
	if shy.fled != before:
		msg += "fled from a player who stood still; "
	s.free()
	return msg


func test_villagers_stop_to_talk_and_carry_on() -> String:
	var s := _spawn()
	_put(s, Vector2i(77, 26))
	_live(s, 1.0)
	var baker: RoutineActor = s.actor("panadera")
	_put(s, s.builder.cell_of(baker.position) + Vector2i(0, 2))
	s.player.facing = "up"
	var msg := ""
	var r: Dictionary = s.start_interaction("bmk.dlg.panadera", "", [s.player, baker], baker)
	if not r.get("fits", false) or not baker.talking:
		msg += "no conversation %s; " % r
	var at := baker.position
	_live(s, 20.0)
	if baker.position != at:
		msg += "walked off while talking; "
	s.end_conversation()
	_live(s, 60.0)
	if baker.talking or baker.finished_loops == 0:
		msg += "did not go back to work; "
	s.free()
	return msg


func test_visiting_the_bakery_keeps_the_evening() -> String:
	var s := _spawn()
	_put(s, Vector2i(68, 22))
	_live(s, 200.0)
	var lamps: int = s.lit.size()
	var trader: Vector2 = s.actor("recolectora").position
	s.travel("bmk.map.bakery", "puerta")
	_live(s, 20.0)
	s.travel("bmk.map.evening", "panaderia")
	var msg := ""
	if lamps == 0 or s.lit.size() != lamps or s._glows.size() != lamps:
		msg += "lamps %d, then %d; " % [lamps, s.lit.size()]
	if s.actor("recolectora").position != trader:
		msg += "the forager jumped; "
	if s.clock < 219.0:
		msg += "clock %s" % s.clock
	s.free()
	return msg


## Three ways from the start to the village: the shelf path, the valley floor and the ridge.
## Cells to pass; consecutive cells that are not joined on foot are hops.
const ROUTES := {
	"shelf": [Vector2i(15, 20), Vector2i(26, 18), Vector2i(34, 25), Vector2i(44, 26), Vector2i(67, 31)],
	"valley": [Vector2i(6, 34), Vector2i(18, 34), Vector2i(20, 34), Vector2i(22, 34), Vector2i(24, 34), Vector2i(32, 39), Vector2i(44, 33), Vector2i(67, 31)],
	"ridge": [Vector2i(5, 8), Vector2i(26, 5), Vector2i(34, 6), Vector2i(42, 8), Vector2i(42, 12), Vector2i(44, 26), Vector2i(67, 31)],
}


## Walks the real player body, by real input and collisions, through `legs`, hopping where the
## ground asks for it. Returns {error, seconds, empty, where}: `empty` is the longest stretch
## with nothing alive on screen.
func _walk_route(s: Node, legs: Array) -> Dictionary:
	var view := Vector2(640, 360)
	var dt := 1.0 / 30.0
	var out := {"error": "", "seconds": 0.0, "empty": 0.0, "where": Vector2i.ZERO}
	var empty := 0.0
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
			s.move_over_terrain(input, dt)
			if s._hop.is_empty() and s.player.controllable:
				s.player.step(input, dt)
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


func test_three_routes_to_the_village_are_walkable_and_have_company() -> String:
	var msg := ""
	for name in ROUTES:
		var s := _spawn()
		var r: Dictionary = await _walk_route(s, ROUTES[name])
		print("  benchmark %s route: %.0f s to the market steps; longest stretch with nothing alive on screen %.1f s (near %s)" % [
			name, r["seconds"], r["empty"], r["where"]])
		if r["error"] != "":
			msg += "%s: %s; " % [name, r["error"]]
		if r["empty"] > 5.0:
			msg += "%s: empty for %.1f s near %s; " % [name, r["empty"], r["where"]]
		s.free()
	return msg


func test_hops_go_one_way_down_and_stone_to_stone() -> String:
	var s := _spawn()
	var msg := ""
	if s.hop_target(Vector2i(42, 8), Vector2i.DOWN).y <= 9:
		msg += "no hop down off the ridge; "
	if s.hop_target(Vector2i(42, 11), Vector2i.UP) != Vector2i(42, 11):
		msg += "hopped up a cliff; "
	if s.hop_target(Vector2i(18, 34), Vector2i.RIGHT) != Vector2i(20, 34) or s.hop_target(Vector2i(20, 34), Vector2i.RIGHT) != Vector2i(22, 34):
		msg += "stepping stones do not work; "
	var stone: Vector2i = s.builder.tileset.tile_coords("stone_full")
	if s.builder.ground.get_cell_atlas_coords(Vector2i(20, 34)) != stone or s.builder.ground.get_cell_atlas_coords(Vector2i(21, 34)) == stone:
		msg += "the gap between stepping stones does not show; "
	if s.hop_target(Vector2i(18, 33), Vector2i.RIGHT) != Vector2i(18, 33):
		msg += "hopped into the river; "
	if s.hop_target(Vector2i(62, 9), Vector2i.DOWN) != Vector2i(62, 13):
		msg += "no way back down from the ledge; "
	s.free()
	return msg


## The real player body, pushed by real input through real collisions, from the start to the
## market, the alley, the ledge and the bakery door, with the village alive.
func test_the_player_can_physically_walk_the_route() -> String:
	var s := _spawn()
	await tree.physics_frame
	await tree.physics_frame
	for leg in [Vector2i(44, 26), Vector2i(67, 31), Vector2i(67, 20), Vector2i(79, 13), Vector2i(62, 7),
			Vector2i(79, 13), Vector2i(67, 19), Vector2i(73, 20)]:
		var path: Array = _way_around_people(s, leg)
		var tries := 0
		while not path.is_empty():
			var to := GridMapBuilder.feet_of(path[0])
			if s.player.position.distance_to(to) <= 3.0:
				path.pop_front()
				continue
			s.player.step((to - s.player.position).normalized(), 1.0 / 60.0)
			s.simulate(1.0 / 60.0)
			tries += 1
			if tries % 30 == 0:
				await tree.physics_frame
			if tries % 90 == 0:
				path = _way_around_people(s, leg)  # someone may be standing in the way
			if tries > 60 * 90:
				var at: Vector2i = s.builder.cell_of(s.player.position)
				s.free()
				return "stuck at %s on the way to %s" % [at, leg]
	# Up into the bakery door, and only when walking up.
	var msg := ""
	s.player.facing = "left"
	s.player.position = GridMapBuilder.feet_of(Vector2i(73, 19))
	if not s.exit_here().is_empty():
		msg += "the door opens for passers-by; "
	s.player.facing = "up"
	if str(s.exit_here().get("to", "")) != "bmk.map.bakery":
		msg += "the bakery door does not open; "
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
