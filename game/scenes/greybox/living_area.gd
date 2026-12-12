## Grey-box living area (docs/village-greybox.md): a map where people and animals follow
## routines, the day turns to dusk and night and back, lamps come on by schedule, tall things
## turn see-through when you walk behind them, and ground can slow you or be hopped down
## (map legend `speed`, `cover`, `drop`, D-059).
## Extends the testing scene, so talking, menus, touch and saves are the real ones.
##
## Routines are content (docs/routines.md, D-057): the clock named by `clock_id` and the crowd
## that lives on each map, from the pack's routines/ documents, checked by the validator.
## Started from the benchmark prototype (branch prototype/benchmark-greybox), which stays unmerged.
extends "res://scenes/testing_village/movement_test.gd"

const FONT := "res://assets/fonts/departure_mono/DepartureMono-Regular.otf"
const HEAR_PX := 190.0
## Sky tint over the day: [hour, color]. Overcast day, long blue dusk, blue night, dawn.
const SKY := [[0.0, Color("#f4efe6")], [0.5, Color("#f4efe6")], [0.62, Color("#c9b8c8")],
	[0.72, Color("#7f86b8")], [0.94, Color("#6c74a8")], [1.0, Color("#f4efe6")]]

## Set by the scene that extends this one.
var clock_id := ""
var area_id := "testing_village"

## The clock: day length, parts of the day, lamps.
var life: Dictionary = {}
## The crowd on the current map: places, people and creatures.
var crowd: Dictionary = {}
var rng := RandomNumberGenerator.new()
## Seconds since the area started, and the hour of the day from 0 to 1 (it loops).
var clock := 0.0
var hour := 0.0
var phase := ""
var actors: Array[RoutineActor] = []
var by_id: Dictionary = {}
var lit: Dictionary = {}

var _grid: AStarGrid2D
var _blocked: Dictionary = {}
var _left_behind: Dictionary = {}  # map id -> actor id -> snapshot
var _signals: Dictionary = {}
var _food: ColorRect
var _tint: CanvasModulate
var _glows: Dictionary = {}
var _speech: Dictionary = {}  # actor -> {label, left}
var _greeting: Dictionary = {}  # actor -> seconds left
var _tall: Array = []  # [{node, rect, base}]
var _still_s := 0.0
var _font: Font
var _base_speed := 120.0
var _hop := {}  # {from, to, t, dur, height} while the player is in the air
var _push_s := 0.0
var _covers: Dictionary = {}  # character -> ColorRect over its feet
## See-through props and hop timing (tuning `living`, D-059).
var living := {}


func _init() -> void:
	rng.randomize()
	living = Tuning.load_section("living")


## Reads the clock from content, once the registry is loaded.
func _load_clock() -> void:
	life = registry.clocks.get(clock_id, {})
	if life.is_empty():
		push_error("living area: clock %s is not defined" % clock_id)
	clock = float(life.get("start_hour", 0.0)) * cycle_s()


func _ready() -> void:
	_font = load(FONT)
	_tint = CanvasModulate.new()
	add_child(_tint)
	super()
	audio.set_area(area_id)
	autosave_enabled = false  # a playtest: every visit starts fresh
	_base_speed = player.walk_speed
	player.walk_speed = _base_speed
	_update_hour()
	_apply_sky()


func cycle_s() -> float:
	return float(life.get("day_s", 360))


func _process(delta: float) -> void:
	move_over_terrain(PlayerController.read_input() if player.controllable else Vector2.ZERO, delta)
	super(delta)
	if not menu.visible and not guide_screen.visible:
		simulate(minf(delta, 0.1))


## One slice of life. Tests call it directly to run minutes in seconds.
func simulate(delta: float) -> void:
	clock += delta
	_update_hour()
	_still_s = 0.0 if player_moving() else _still_s + delta
	for a in actors:
		if not a.talking and a.phase != phase:
			a.set_phase(phase)
	for a in actors:
		a.tick(delta)
	for a in _greeting.keys():
		_greeting[a] -= delta
		if _greeting[a] <= 0.0:
			_greeting.erase(a)
			a.talking = false
	_tick_lamps()
	_tick_speech(delta)
	_tick_tall(delta)
	_tick_covers()
	_apply_sky()


func _update_hour() -> void:
	hour = fmod(clock / cycle_s(), 1.0)
	phase = phase_at(hour)


## Name of the phase at `h`: the last one in `phases` that has started.
func phase_at(h: float) -> String:
	var out := "day"
	for p in life.get("phases", []):
		if h >= float(p["at"]):
			out = str(p["name"])
	return out


# --- The map and who is on it -------------------------------------------------------------

func _build_area(id: String, spawn: String) -> void:
	if not actors.is_empty():
		var kept := {}
		for a in actors:
			kept[a.id] = a.snapshot()
		_left_behind[map_id] = kept
	actors.clear()
	by_id.clear()
	_speech.clear()
	_greeting.clear()
	_glows.clear()
	_tall.clear()
	_covers.clear()
	_hop = {}
	_food = null
	if life.is_empty():
		_load_clock()
	super(id, spawn)
	_paint_plain()
	_build_grid()
	_find_tall()
	crowd = registry.crowd_for(id)
	for d in crowd.get("people", []):
		_add_actor(RoutineActor.new(), d)
	for d in crowd.get("creatures", []):
		_add_actor(CreatureActor.new(), d)
	for a in actors:
		var old: Dictionary = _left_behind.get(id, {}).get(a.id, {})
		if not old.is_empty():
			a.restore(old)
	for i in lit:
		_draw_glow(i)


## Draws every cell as its own terrain. The legend painter (D-049) blends shared corners, which
## hides features one cell wide.
func _paint_plain() -> void:
	for y in builder.size_cells.y:
		for x in builder.size_cells.x:
			var c := Vector2i(x, y)
			builder.ground.set_cell(c, PackTileset.SOURCE, builder._terrain_full(str(builder.legend[builder.char_at(c)]["terrain"])))


func _add_actor(a: RoutineActor, d: Dictionary) -> void:
	a.world = self
	a.id = str(d["id"])
	a.name = a.id.to_pascal_case()
	var cdef: Dictionary = registry.characters.get(d["character"], {})
	a.setup(registry.get_sprite_or_placeholder(str(d.get("sprite", cdef.get("sprite", "")))), movement_tuning)
	a.walk_speed = float(d.get("speed", 50))
	a.sprite.modulate = Color(str(d.get("tint", "#ffffff")))
	a.scale = Vector2.ONE * float(d.get("scale", 1.0))
	a.position = GridMapBuilder.feet_of(_cell(d["start"]))
	a.required = bool(d.get("required", false))
	cast_of[a] = {"id": a.id, "character": d["character"], "dialogue": d.get("dialogue", ""), "greet": d.get("greet", "")}
	if a is CreatureActor:
		a.kind = str(d["kind"])
		a.home = _cell(d["start"])
		for s in d["spots"]:
			a.spots.append(_cell(s))
		a.notice_px = float(d.get("notice", 80))
		a.prey = str(d.get("prey", ""))
		a.out_from = float(d.get("out", 0.0))
		a.out_until = float(d.get("until", 1.0))
		a.run_speed = float(d.get("run", a.run_speed))
	else:
		a.routines = (d["routine"] as Dictionary).duplicate()
		npcs.append(a)
	builder.objects.add_child(a)
	actors.append(a)
	by_id[a.id] = a


func actor(id: String) -> RoutineActor:
	return by_id.get(id)


## Cells people can stand on, from the solid terrain and every prop's collision. Grass costs
## more than paths, so people keep to the paths.
func _build_grid() -> void:
	_blocked.clear()
	var rects: Array[Rect2] = []
	for body in builder.objects.get_children():
		if body is StaticBody2D:
			for cs in body.get_children():
				if cs is CollisionShape2D:
					var s: Vector2 = (cs.shape as RectangleShape2D).size
					rects.append(Rect2(body.position + cs.position - s / 2.0, s))
	for r in rects:
		var from := builder.cell_of(r.position) - Vector2i.ONE
		var to := builder.cell_of(r.end) + Vector2i.ONE
		for y in range(from.y, to.y + 1):
			for x in range(from.x, to.x + 1):
				var c := Vector2i(x, y)
				if Rect2(GridMapBuilder.feet_of(c) + RoutineActor.BODY.position, RoutineActor.BODY.size).intersects(r):
					_blocked[c] = true
	_grid = AStarGrid2D.new()
	_grid.region = Rect2i(Vector2i.ZERO, builder.size_cells)
	_grid.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_NEVER
	_grid.update()
	for y in builder.size_cells.y:
		for x in builder.size_cells.x:
			var c := Vector2i(x, y)
			if builder.is_solid(c):
				_blocked[c] = true
			if _blocked.has(c):
				_grid.set_point_solid(c)
			elif builder.surface_at(c) == "grass" and builder.char_at(c) in [".", "d", "u", "t"]:
				_grid.set_point_weight_scale(c, 1.6)


func is_blocked(c: Vector2i) -> bool:
	return _blocked.has(c) or not _grid.region.has_point(c)


## Cells to walk from `from` to `to`, or [] when there is no way. With `around_player` the
## player's cell counts as blocked.
func find_path(from: Vector2i, to: Vector2i, around_player: bool) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	if not _grid.region.has_point(from) or is_blocked(to):
		return out
	var closed: Array[Vector2i] = []
	if around_player:
		var p := builder.cell_of(player.position)
		if p != from and p != to and not is_blocked(p):
			closed.append(p)
			_grid.set_point_solid(p, true)
	out = _grid.get_id_path(from, to)
	for c in closed:
		_grid.set_point_solid(c, false)
	if out.size() > 1:
		out.pop_front()
	return out


## A place in a routine: a cell, or the name of a list of cells in `places` (one at random).
func place(p) -> Vector2i:
	if p is Array:
		return _cell(p)
	var list: Array = crowd["places"][str(p)]
	return _cell(list[rng.randi_range(0, list.size() - 1)])


static func _cell(v) -> Vector2i:
	return Vector2i(int(v[0]), int(v[1]))


func player_moving() -> bool:
	return player.last_moved_px > 0.05


# --- Signals and dropped food (used by routines and the thief creature kind) ---------------

func send(n: String) -> void:
	_signals[n] = true


func clear(n: String) -> void:
	_signals.erase(n)


func heard(n: String) -> bool:
	return _signals.has(n)


func drop_food(at: Vector2) -> void:
	if _food == null:
		_food = ColorRect.new()
		_food.size = Vector2(7, 7)
		_food.color = Color("#c66f54")
		_food.mouse_filter = Control.MOUSE_FILTER_IGNORE
		map_node.add_child(_food)
	_food.position = at - Vector2(3, 7)
	_food.visible = true


func has_food() -> bool:
	return _food != null and _food.visible


func food_position() -> Vector2:
	return _food.position + Vector2(3, 7)


func take_food() -> void:
	_food.visible = false


# --- Talking --------------------------------------------------------------------------------

func start_interaction(dialogue_id: String, encounter_id: String, focus: Array, npc: PlayerController = null) -> Dictionary:
	var r := super(dialogue_id, encounter_id, focus, npc)
	if r.get("fits", false) and npc is RoutineActor:
		npc.talking = true
	return r


func end_conversation() -> void:
	var who := talking_to
	super()
	if who is RoutineActor:
		who.talking = false


## People without a conversation answer with a short line and get on with it.
func toggle_conversation() -> Dictionary:
	if not _hop.is_empty():
		return {}
	if not (panel.is_open() or readable.visible or camera.is_holding()):
		var n := nearest_in_range()
		if n is RoutineActor and str(cast_of[n]["dialogue"]) == "":
			if str(cast_of[n]["greet"]) == "":
				return {}
			n.face_toward(player.position)
			player.face_toward(n.position)
			n.talking = true
			_greeting[n] = 1.8
			say(n, str(cast_of[n]["greet"]))
			return {}
	return super()


## Creatures never answer, so they are left out of talking range.
func nearest_in_range() -> PlayerController:
	var nearest: PlayerController = null
	for n in npcs:
		if n is CreatureActor or not n.visible:
			continue
		var d := n.position.distance_to(player.position)
		if d <= TALK_RANGE and (nearest == null or d < nearest.position.distance_to(player.position)):
			nearest = n
	return nearest


func talkable(a: RoutineActor) -> bool:
	return not a is CreatureActor and str(cast_of.get(a, {}).get("dialogue", "")) != ""


func refresh_placements() -> void:
	super()
	for a in actors:
		a.visible = not a.indoors
		a.collision_layer = 0


func _make_label(size: int) -> Label:
	var l := Label.new()
	l.add_theme_font_override("font", _font)
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", Color("#f8ebc5"))
	l.add_theme_color_override("font_outline_color", Color("#191d27"))
	l.add_theme_constant_override("outline_size", 4)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


## Speech above a head, when the player is near enough to overhear it.
func say(who: RoutineActor, key: String) -> void:
	if who.indoors or who.position.distance_to(player.position) > HEAR_PX:
		return
	if _speech.has(who):
		_speech[who]["label"].queue_free()
	var l := _make_label(11)
	l.z_index = 60
	l.text = registry.text(key)
	map_node.add_child(l)
	_speech[who] = {"label": l, "left": 2.2 + l.text.length() * 0.05}


func _tick_speech(delta: float) -> void:
	var view := get_viewport_rect().size
	for who in _speech.keys():
		var s: Dictionary = _speech[who]
		s["left"] -= delta
		if s["left"] <= 0.0 or who.indoors:
			s["label"].queue_free()
			_speech.erase(who)
			continue
		var w: float = s["label"].get_minimum_size().x
		var at: Vector2 = who.position + Vector2(-w / 2.0, -74.0 * who.scale.y)
		# Keep the words on screen while the speaker is near its edge.
		var left := camera.global_position.x - view.x / 2.0 + 4.0 if camera != null else at.x
		at.x = clampf(at.x, left, maxf(left, left + view.x - 8.0 - w))
		s["label"].position = at.round()
		s["label"].visible = not panel.is_open()


# --- Day, dusk and lamps --------------------------------------------------------------------

func _apply_sky() -> void:
	var c: Color = SKY[-1][1]
	for i in range(1, SKY.size()):
		if hour <= SKY[i][0]:
			c = SKY[i - 1][1].lerp(SKY[i][1], inverse_lerp(SKY[i - 1][0], SKY[i][0], hour))
			break
	_tint.color = c


func lamp_cells() -> Array:
	var out := []
	for t in map_def.get("tiles", []):
		if t["tile"] == "lamp":
			out.append_array(t["cells"])
	return out


## Lamps are scheduled, not lit by a person: they come on one by one from `lamps_on`, and go
## out at `lamps_off`.
func _tick_lamps() -> void:
	var on := float(life.get("lamps", {}).get("on", 0.6))
	var off := float(life.get("lamps", {}).get("off", 0.96))
	var cells := lamp_cells()
	if hour < on or hour >= off:
		if not lit.is_empty():
			lit.clear()
			for g in _glows.values():
				g.queue_free()
			_glows.clear()
		return
	for i in cells.size():
		if hour >= on + 0.002 * i:
			light_lamp(i)


func light_lamp(i: int) -> void:
	if not lit.has(i):
		lit[i] = true
		_draw_glow(i)


func _draw_glow(i: int) -> void:
	var cells := lamp_cells()
	if i >= cells.size() or _glows.has(i):
		return
	var g := Node2D.new()
	g.position = Vector2(cells[i][0] * 32 + 16, (cells[i][1] - 1) * 32 + 13)
	g.z_index = 35
	var m := CanvasItemMaterial.new()
	m.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	g.material = m
	g.draw.connect(func():
		for r in [84.0, 58.0, 34.0]:
			g.draw_circle(Vector2(0, 14), r, Color(1.0, 0.72, 0.32, 0.13))
		g.draw_circle(Vector2.ZERO, 6.0, Color(1.0, 0.9, 0.6, 0.9)))
	map_node.add_child(g)
	_glows[i] = g


# --- Walking behind things --------------------------------------------------------------------

func _find_tall() -> void:
	for n in builder.objects.get_children() + builder.overhead.get_children():
		var spr: Sprite2D = n if n is Sprite2D else n.get_node_or_null("Sprite") as Sprite2D
		if spr == null or n is PlayerController or spr.texture == null:
			continue
		var size := spr.texture.get_size()
		var over := n is Sprite2D
		if size.y < float(living["see_through_overhead_px"] if over else living["see_through_prop_px"]):
			continue
		_tall.append({"node": spr, "rect": Rect2(n.position + spr.offset, size), "base": INF if over else n.position.y})


func _tick_tall(delta: float) -> void:
	var body := Rect2(player.position + Vector2(-9, -42), Vector2(18, 40))
	for t in _tall:
		var hidden: bool = player.position.y < t["base"] and t["rect"].intersects(body)
		t["node"].modulate.a = move_toward(t["node"].modulate.a, float(living["see_through_alpha"]) if hidden else 1.0,
			delta * 4.0)


# --- Crossing the land ------------------------------------------------------------------------

## Speed by ground, and hops. There is no jump button: pushing on against a drop for a moment
## makes the player hop down it.
func move_over_terrain(input: Vector2, delta: float) -> void:
	if not _hop.is_empty():
		_tick_hop(delta)
		return
	var c := builder.cell_of(player.position)
	player.walk_speed = _base_speed * builder.speed_at(c)
	if input.length() < 0.3 or not player.controllable or staging or menu.visible:
		_push_s = 0.0
		return
	var dir := Vector2i(int(signf(input.x)), 0) if absf(input.x) > absf(input.y) else Vector2i(0, int(signf(input.y)))
	var to := hop_target(c, dir)
	if to == c or player.last_moved_px > 0.4 * player.walk_speed * delta:
		_push_s = 0.0
		return
	_push_s += delta
	if _push_s >= float(living["hop_after_s"]):
		_push_s = 0.0
		start_hop(to)


## Where a hop from cell `c` toward `dir` lands, or `c` when there is nothing to hop. Drops go
## down only.
func hop_target(c: Vector2i, dir: Vector2i) -> Vector2i:
	var next := c + dir
	var to := c
	if builder.drop_at(next) == "down" and dir == Vector2i.DOWN:
		to = next
		while builder.drop_at(to) == "down":
			to += dir
	return c if to == c or is_blocked(to) else to


func start_hop(to: Vector2i) -> void:
	var end := GridMapBuilder.feet_of(to)
	var far := player.position.distance_to(end)
	_hop = {"from": player.position, "to": end, "t": 0.0, "dur": clampf(far / 210.0, 0.28, 0.6), "height": 14.0}
	player.controllable = false
	player.collision_layer = 0
	player.z_index = 15  # in front of the wall on the way down
	audio.play_footstep("grass")


func _tick_hop(delta: float) -> void:
	_hop["t"] += delta / float(_hop["dur"])
	var t := minf(_hop["t"], 1.0)
	player.position = (_hop["from"] as Vector2).lerp(_hop["to"], t)
	player.sprite.position.y = -roundf(sin(t * PI) * float(_hop["height"]))
	if t >= 1.0:
		_hop = {}
		player.sprite.position.y = 0.0
		player.controllable = true
		player.collision_layer = 2
		player.z_index = 0
		audio.play_footstep(builder.surface_at(builder.cell_of(player.position)))


## Grass drawn over the feet of anyone standing in it.
func _tick_covers() -> void:
	for who in [player] + actors:
		var spec: Dictionary = builder.cover_at(builder.cell_of(who.position))
		var on: bool = not spec.is_empty() and who.visible and (who != player or _hop.is_empty())
		if not on:
			if _covers.has(who):
				_covers[who].visible = false
			continue
		if not _covers.has(who):
			var r := ColorRect.new()
			r.mouse_filter = Control.MOUSE_FILTER_IGNORE
			who.add_child(r)
			_covers[who] = r
		var cover: ColorRect = _covers[who]
		var h := minf(float(spec["height"]), 6.0) if who is CreatureActor else float(spec["height"])
		cover.visible = true
		cover.color = Color(str(spec["color"]))
		cover.size = Vector2(14 if who is CreatureActor else 24, h)
		cover.position = Vector2(-cover.size.x / 2.0, 1.0 - h)


## A creature has hidden (hook for scenes that react).
func on_creature_hid(_who: CreatureActor) -> void:
	pass


## Reset (F4 or the menu): the day starts over.
func _go_home() -> void:
	clock = float(life.get("start_hour", 0.0)) * cycle_s()
	_update_hour()
	lit.clear()
	_signals.clear()
	actors.clear()
	_left_behind.clear()
	_build_area(start_map, "")
	super()
