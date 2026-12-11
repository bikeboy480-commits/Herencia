## Grey-box benchmark scene (docs/benchmark-scene.md, stage 1): a wild path into a market
## village at dusk, where every person and animal has something to do. Extends the testing
## scene, so talking, menus, touch and saves are the real ones. Adds what that scene lacks:
## routines (routines.json, RoutineActor, CreatureActor), speech above heads, a slow evening
## with lamps, and buildings that turn see-through when the player walks behind them.
extends "res://scenes/testing_village/movement_test.gd"

const ROUTINES := "res://scenes/benchmark/routines.json"
const EVENING_MAP := "bmk.map.evening"
const FONT := "res://assets/fonts/departure_mono/DepartureMono-Regular.otf"
const HEAR_PX := 190.0
const SKY := [[0.0, Color("#fff4e2")], [0.35, Color("#f0c4a8")], [0.65, Color("#a890b8")], [1.0, Color("#6c74a8")]]
const SEE_THROUGH := 0.35
## How fast the player moves on ground that slows them (share of walking speed).
const TERRAIN_SPEED := {"l": 0.45, "r": 0.6, "t": 0.8, "s": 0.85, "b": 0.95}
## Ground that covers the feet: tall grass and shallow water.
const COVER := {"t": [Color("#466d43"), 13], "r": [Color("#8ccdc0"), 7]}
const HOP_AFTER_S := 0.12

var life: Dictionary = {}
var rng := RandomNumberGenerator.new()
## Seconds of evening so far, and the same as 0 (late afternoon) to 1 (night, where it stays).
var clock := 0.0
var hour := 0.0
var actors: Array[RoutineActor] = []
var by_id: Dictionary = {}
var lit: Dictionary = {}
var captions_shown: Dictionary = {}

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
var _caption: Label
var _caption_left := 0.0
var _still_s := 0.0
var _font: Font
var _base_speed := 96.0
var _hop := {}  # {from, to, t, dur, height} while the player is in the air
var _push_s := 0.0
var _covers: Dictionary = {}  # character -> ColorRect over its feet


func _init() -> void:
	start_map = EVENING_MAP
	map_id = EVENING_MAP
	rng.randomize()
	var f := FileAccess.open(ROUTINES, FileAccess.READ)
	life = JSON.parse_string(f.get_as_text())


func _ready() -> void:
	_font = load(FONT)
	_tint = CanvasModulate.new()
	add_child(_tint)
	super()
	autosave_enabled = false  # a playtest: every visit starts the evening fresh
	_base_speed = float(life.get("walk_speed_px_s", player.walk_speed))
	player.walk_speed = _base_speed
	var layer := CanvasLayer.new()
	layer.layer = 9
	add_child(layer)
	_caption = _make_label(11)
	_caption.position = Vector2(20, 318)
	_caption.size = Vector2(600, 20)
	layer.add_child(_caption)
	_apply_sky()


func _process(delta: float) -> void:
	move_over_terrain(PlayerController.read_input() if player.controllable else Vector2.ZERO, delta)
	super(delta)
	if not menu.visible and not guide_screen.visible:
		simulate(minf(delta, 0.1))
	if hud.visible:
		hud.text = "%d fps  %d,%d  hour %.2f  %d lives" % [Engine.get_frames_per_second(),
			builder.cell_of(player.position).x, builder.cell_of(player.position).y, hour, actors.size()]


## One slice of village life. Tests call it directly to run minutes in seconds.
func simulate(delta: float) -> void:
	clock += delta
	hour = minf(clock / float(life.get("evening_s", 300)), 1.0)
	_still_s = 0.0 if player_moving() else _still_s + delta
	for p in life.get("phases", []):
		if hour >= float(p["at"]):
			for a in actors:
				if not a.talking and _rank(a.phase) < _rank(str(p["name"])):
					a.set_phase(str(p["name"]))
	for a in actors:
		a.tick(delta)
	for a in _greeting.keys():
		_greeting[a] -= delta
		if _greeting[a] <= 0.0:
			_greeting.erase(a)
			a.talking = false
	_tick_speech(delta)
	_tick_tall(delta)
	_tick_captions(delta)
	_tick_covers()
	_apply_sky()


func _rank(phase: String) -> int:
	var list: Array = life.get("phases", [])
	for i in list.size():
		if list[i]["name"] == phase:
			return i
	return -1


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
	super(id, spawn)
	_paint_plain()
	_build_grid()
	_find_tall()
	var here: Dictionary = life.get("maps", {}).get(id, {})
	for d in here.get("actors", []):
		_add_actor(RoutineActor.new(), d)
	for d in here.get("creatures", []):
		_add_actor(CreatureActor.new(), d)
	for a in actors:
		var old: Dictionary = _left_behind.get(id, {}).get(a.id, {})
		if not old.is_empty():
			a.restore(old)
	for i in lit:
		_draw_glow(i)


## Draws every cell as its own terrain. The legend painter (D-049) blends shared corners, which
## hides features one cell wide: thin trails, gaps between stepping stones, narrow cliffs.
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
	cast_of[a] = {"id": a.id, "character": d["character"], "dialogue": d.get("dialogue", ""), "greet": d.get("greet", "")}
	if a is CreatureActor:
		a.kind = str(d["kind"])
		a.home = _cell(d["start"])
		for s in d["spots"]:
			a.spots.append(_cell(s))
		a.notice_px = float(d.get("notice", 80))
		a.prey = str(d.get("prey", ""))
		a.out_from = float(d.get("out", 0.0))
		a.run_speed = float(d.get("run", a.run_speed))
	else:
		for p in ["day", "dusk", "trade", "night"]:
			if d.has(p):
				a.routines[p] = d[p]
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
			elif builder.char_at(c) in ["l", "o", "r"]:
				_grid.set_point_weight_scale(c, 12.0)  # villagers take the stairs and bridges
			elif builder.surface_at(c) == "grass":
				_grid.set_point_weight_scale(c, 1.6)


func is_blocked(c: Vector2i) -> bool:
	return _blocked.has(c) or not _grid.region.has_point(c)


## Cells to walk from `from` to `to`, or [] when there is no way. With `around_player` the
## player's cell and its neighbours count as blocked.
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


## A place in a routine: a cell, the name of a list of cells (one at random), or "@player"
## (beside the player while they are in the square, else a play spot).
func place(p) -> Vector2i:
	if p is Array:
		return _cell(p)
	if str(p) == "@player":
		var c := builder.cell_of(player.position) + Vector2i([-2, 2][rng.randi_range(0, 1)], rng.randi_range(-1, 1))
		if c.y in range(18, 28) and c.x in range(52, 101) and not is_blocked(c):
			return c
		p = "juego"
	var list: Array = life["places"][str(p)]
	return _cell(list[rng.randi_range(0, list.size() - 1)])


static func _cell(v) -> Vector2i:
	return Vector2i(int(v[0]), int(v[1]))


func player_moving() -> bool:
	return player.last_moved_px > 0.05


# --- Signals and dropped food ---------------------------------------------------------------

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
			n.face_toward(player.position)
			player.face_toward(n.position)
			n.talking = true
			_greeting[n] = 1.8
			say(n, str(cast_of[n]["greet"]))
			return {}
	return super()


func refresh_placements() -> void:
	super()
	for a in actors:
		a.visible = not a.indoors
		a.collision_layer = 0


## The bakery door opens when you walk up into it, not when you pass by.
func exit_here() -> Dictionary:
	var e := super()
	if e.get("id", "") == "puerta_panaderia" and player.facing != "up":
		return {}
	return e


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


# --- Evening --------------------------------------------------------------------------------

func _apply_sky() -> void:
	var c: Color = SKY[-1][1]
	for i in range(1, SKY.size()):
		if hour <= SKY[i][0]:
			c = SKY[i - 1][1].lerp(SKY[i][1], inverse_lerp(SKY[i - 1][0], SKY[i][0], hour))
			break
	_tint.color = c if map_id == EVENING_MAP else Color("#f1d9b8")


func _lamp_cells() -> Array:
	for t in map_def.get("tiles", []):
		if t["tile"] == "lamp":
			return t["cells"]
	return []


func light_lamp(i: int) -> void:
	if not lit.has(i):
		lit[i] = true
		_draw_glow(i)


func _draw_glow(i: int) -> void:
	var cells := _lamp_cells()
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
		if size.y < (64.0 if over else 96.0):
			continue
		_tall.append({"node": spr, "rect": Rect2(n.position + spr.offset, size), "base": INF if over else n.position.y})


func _tick_tall(delta: float) -> void:
	var body := Rect2(player.position + Vector2(-9, -42), Vector2(18, 40))
	for t in _tall:
		var hidden: bool = player.position.y < t["base"] and t["rect"].intersects(body)
		t["node"].modulate.a = move_toward(t["node"].modulate.a, SEE_THROUGH if hidden else 1.0, delta * 4.0)


# --- Crossing the land ------------------------------------------------------------------------

## Speed by ground, and hops. There is no jump button: pushing on against a drop or a gap
## between stepping stones for a moment makes the player hop it.
func move_over_terrain(input: Vector2, delta: float) -> void:
	if not _hop.is_empty():
		_tick_hop(delta)
		return
	var c := builder.cell_of(player.position)
	player.walk_speed = _base_speed * float(TERRAIN_SPEED.get(builder.char_at(c), 1.0))
	if input.length() < 0.3 or not player.controllable or staging or menu.visible:
		_push_s = 0.0
		return
	var dir := Vector2i(int(signf(input.x)), 0) if absf(input.x) > absf(input.y) else Vector2i(0, int(signf(input.y)))
	var to := hop_target(c, dir)
	if to == c or player.last_moved_px > 0.4 * player.walk_speed * delta:
		_push_s = 0.0
		return
	_push_s += delta
	if _push_s >= HOP_AFTER_S:
		_push_s = 0.0
		start_hop(to)


## Where a hop from cell `c` toward `dir` lands, or `c` when there is nothing to hop. Drops go
## down only; water is hopped one cell at a time, to or from a stepping stone.
func hop_target(c: Vector2i, dir: Vector2i) -> Vector2i:
	var next := c + dir
	var to := c
	if builder.char_at(next) == "h" and dir == Vector2i.DOWN:
		to = next
		while builder.char_at(to) == "h":
			to += dir
	elif builder.char_at(next) == "#" and "o" in [builder.char_at(c), builder.char_at(next + dir)]:
		to = next + dir
	return c if to == c or is_blocked(to) else to


func start_hop(to: Vector2i) -> void:
	var end := GridMapBuilder.feet_of(to)
	var far := player.position.distance_to(end)
	_hop = {"from": player.position, "to": end, "t": 0.0, "dur": clampf(far / 210.0, 0.28, 0.6), "height": 14.0}
	player.controllable = false
	player.collision_layer = 0
	player.z_index = 15  # in front of the cliff on the way down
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


## Grass or water drawn over the feet of anyone standing in it.
func _tick_covers() -> void:
	for who in [player] + actors:
		var spec: Array = COVER.get(builder.char_at(builder.cell_of(who.position)), [])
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
		var h := minf(float(spec[1]), 6.0) if who is CreatureActor else float(spec[1])
		cover.visible = true
		cover.color = spec[0]
		cover.size = Vector2(14 if who is CreatureActor else 24, h)
		cover.position = Vector2(-cover.size.x / 2.0, 1.0 - h)


# --- Discoveries --------------------------------------------------------------------------------

func _tick_captions(delta: float) -> void:
	if _caption == null:
		return
	_caption_left -= delta
	_caption.visible = _caption_left > 0.0 and not panel.is_open()
	if map_id != EVENING_MAP:
		return
	var c := builder.cell_of(player.position)
	if c.y in range(5, 10) and c.x in range(56, 100):
		caption("bmk.str.aviso_mirador")
	var shy: CreatureActor = actor("timida")
	if shy != null and not shy.indoors and shy.mode == "feed" and _still_s > 2.5 \
			and shy.position.distance_to(player.position) < 170.0:
		caption("bmk.str.aviso_timida")


func on_creature_hid(_who: CreatureActor) -> void:
	caption("bmk.str.aviso_huye")


## A line at the bottom of the screen, once per evening.
func caption(key: String) -> void:
	if captions_shown.has(key):
		return
	captions_shown[key] = true
	_caption.text = registry.text(key)
	_caption_left = 5.0


## Reset (F4): the evening starts over.
func _go_home() -> void:
	clock = 0.0
	lit.clear()
	captions_shown.clear()
	_signals.clear()
	actors.clear()
	_left_behind.clear()
	_build_area(start_map, "")
	super()
