## Painted square, screens 1 and 2 (painted-area standard, steps 2 and 3): the first painted
## screens of the main village square, joined side by side, walkable on the phone by day and night.
## The ground is one painting made by PixelLab over the approved layout sketch, held to the village
## palette. Feet stay inside a free-form outline, a few pieces of the painting pass in front of
## people, villagers go about a short round, and at night the windows, the shop front and the
## street lamp glow.
##
## Everything about the screens comes from content data (painted screens of SECTION, in
## content/village_greybox/painted/, checked by the validator): paintings, layers, walk outline,
## solids, lights, spawn and spots. Screen coordinates are local; each screen's origin places it in
## the section. The villagers' trial rounds stay here until routines get their schema (T-34).
## Signs (D-058): the screens' `signs` write Spanish on the blank painted boards; standing at a
## sign's reading spot, E (or the talk button) opens it up close with an English toggle.
extends Node2D

const SECTION := "vgb.section.square"
const PLAYER_SPRITE := "coreart.spr.protagonist"
## How close (px) the feet must be to a sign's reading spot to read it.
const READ_RANGE := 28.0
## Room each person takes on the ground (half width, half depth), so you walk round people.
const PERSON := Vector2(12, 7)
## Day, dusk, night and dawn, in seconds. One loop is under two minutes so both are easy to see.
const PHASES := [["day", 35.0], ["dusk", 15.0], ["night", 45.0], ["dawn", 15.0]]
const NIGHT := Color("#3c4374")
## Villagers on their rounds: sprite, tint, speed, then stops [x, y, seconds there].
const ROUNDS := [
	["vgb.spr.mujer_0", Color.WHITE, 0.0, [[282, 204, 999.0]]],
	["vgb.spr.hombre_3", Color.WHITE, 0.0, [[446, 318, 999.0]]],
	["vgb.spr.hombre_1", Color.WHITE, 40.0, [[40, 222, 3.0], [300, 216, 4.0], [520, 214, 2.0], [670, 240, 0.0], [600, 300, 3.0], [280, 300, 0.0], [270, 370, 0.0], [260, 260, 0.0]]],
	["vgb.spr.abuela_0", Color.WHITE, 26.0, [[600, 270, 5.0], [400, 290, 3.0], [330, 270, 0.0], [470, 244, 6.0], [650, 330, 4.0]]],
	["vgb.spr.nino_0", Color.WHITE, 52.0, [[150, 230, 1.0], [640, 225, 0.0], [660, 360, 2.0], [300, 320, 0.0], [255, 240, 0.0]]],
	["vgb.spr.mujer_1", Color.WHITE, 34.0, [[520, 300, 4.0], [620, 260, 2.0], [380, 230, 5.0], [300, 290, 0.0]]],
	["vgb.spr.hombre_2", Color.WHITE, 36.0, [[1000, 250, 4.0], [1200, 320, 2.0], [760, 300, 3.0], [560, 240, 2.0], [900, 340, 0.0]]],
	["vgb.spr.abuela_2", Color.WHITE, 22.0, [[1180, 244, 8.0], [1310, 300, 3.0], [1100, 280, 0.0]]],
	["vgb.spr.nino_2", Color.WHITE, 48.0, [[700, 260, 1.0], [1320, 260, 0.0], [1300, 370, 2.0], [720, 360, 0.0]]],
	["vgb.spr.mujer_3", Color.WHITE, 30.0, [[1240, 330, 3.0], [820, 280, 2.0], [600, 230, 4.0], [1000, 230, 0.0]]],
	["vgb.spr.abuela_4", Color.WHITE, 24.0, [[60, 232, 6.0], [230, 240, 4.0], [140, 236, 3.0]]],
	["vgb.spr.hombre_4", Color.WHITE, 38.0, [[620, 340, 2.0], [900, 290, 0.0], [1260, 290, 3.0], [780, 340, 0.0]]],
	["vgb.spr.nino_3", Color.WHITE, 50.0, [[340, 300, 1.0], [560, 330, 0.0], [640, 300, 1.0], [420, 340, 0.0]]],
	["vgb.spr.mujer_2", Color.WHITE, 32.0, [[960, 300, 5.0], [1150, 250, 2.0], [880, 260, 0.0]]],
]


## Built from the screen data, in section coordinates.
var outlines: Array[PackedVector2Array] = []
var solids: Array[Rect2] = []
var size := Vector2i.ZERO
var start := Vector2.ZERO
var screens: Array = []
var registry: ContentRegistry
var player: PlayerController
var camera: PixelCamera2D
var touch: TouchControls
var actors: Node2D
var walkers: Array[Dictionary] = []
var readout: Label
var signs: Array[PaintedSign] = []
var readable: ReadableView
## The sign open up close, or null.
var reading: PaintedSign
## Seconds since start, and how dark it is (0 day, 1 night).
var clock := 0.0
var dark := 0.0
var low_fps := 60
var _tint: CanvasModulate
var _glow: Sprite2D
var _glows: Array[Sprite2D] = []
var _lights: Array[PointLight2D] = []
var _frame_times: Array[float] = []


func _ready() -> void:
	PlayerController.ensure_input_actions()
	registry = ContentRegistry.new()
	registry.load_roots(ContentRegistry.default_roots())
	screens = registry.section_screens(SECTION)
	_read_screens()
	_tint = CanvasModulate.new()
	add_child(_tint)
	for sc in screens:
		_layer(sc, "image", 0, self)
	_signs()
	actors = Node2D.new()
	actors.y_sort_enabled = true
	actors.z_index = 5
	add_child(actors)
	for sc in screens:
		for c in sc.get("cutouts", []):
			var piece := _sprite(registry.pack_texture(sc["_pack"], str(c["image"])), 0, actors)
			var base := float(c["base_y"])
			piece.position = _origin(sc) + Vector2(0, base)
			piece.offset.y = -base
	for sc in screens:
		_layer(sc, "overhead", 20, self)
	var movement := Tuning.load_section("movement")
	player = _person(registry, PLAYER_SPRITE, start, Color.WHITE)
	player.setup(player.sprite_def, movement)
	player.facing = "down"
	for r in ROUNDS:
		var who := _person(registry, r[0], Vector2(r[3][0][0], r[3][0][1]), r[1])
		walkers.append({"who": who, "speed": r[2], "stops": r[3], "next": 0, "wait": float(r[3][0][2]) * randf()})
	_night()
	camera = PixelCamera2D.new()
	camera.target = player
	camera.bounds = Rect2i(Vector2i.ZERO, size)
	camera.process_priority = 10
	add_child(camera)
	camera.make_current()
	var ui := CanvasLayer.new()
	ui.layer = 10
	add_child(ui)
	touch = TouchControls.new()
	touch.safe = ScreenMetrics.safe_view_rect()
	touch.show_controls = OS.has_feature("mobile")
	touch.menu_pressed.connect(leave)
	touch.interact_pressed.connect(toggle_reading)
	ui.add_child(touch)
	readable = ReadableView.new()
	readable.advanced.connect(close_reading)
	ui.add_child(readable)
	readout = Label.new()
	readout.add_theme_font_override("font", load("res://assets/fonts/departure_mono/DepartureMono-Regular.otf"))
	readout.add_theme_font_size_override("font_size", 11)
	readout.add_theme_color_override("font_outline_color", Color("#1b1725"))
	readout.add_theme_constant_override("outline_size", 3)
	readout.position = Vector2(6, 4)
	ui.add_child(readout)


## Writes each screen's sign text onto its painting (D-058), just above the ground layer.
func _signs() -> void:
	var es: Dictionary = registry.strings.get(ContentRegistry.LOCALE, {})
	for sc in screens:
		var defs: Array = sc.get("signs", [])
		if defs.is_empty():
			continue
		var ground := registry.pack_texture(sc["_pack"], str(sc["image"]))
		for d in defs:
			var sign := PaintedSign.new()
			sign.setup(d, str(es.get(str(d["text"]), "[%s]" % d["text"])), ground)
			sign.position = _origin(sc)
			sign.z_index = 0
			add_child(sign)
			signs.append(sign)


## The readable sign whose reading spot is nearest the player's feet within READ_RANGE, or null.
func sign_in_reach() -> PaintedSign:
	var best: PaintedSign = null
	var best_d := READ_RANGE
	for sg in signs:
		if sg.read_at == null:
			continue
		var d := player.position.distance_to(sg.position + (sg.read_at as Vector2))
		if d <= best_d:
			best = sg
			best_d = d
	return best


## Opens the sign in reach up close, or closes the open one. Returns the sign opened, or null.
func toggle_reading() -> PaintedSign:
	if reading != null:
		close_reading()
		return null
	var sg := sign_in_reach()
	if sg == null:
		return null
	reading = sg
	readable.show_view(sg.readable_view(registry))
	touch.release_all()
	touch.set_active(false)
	return sg


func close_reading() -> void:
	reading = null
	readable.close()
	touch.set_active(true)


static func _origin(sc: Dictionary) -> Vector2:
	return Vector2(sc["origin"][0], sc["origin"][1])


## Walk outline, solids, size and start, in section coordinates. Someone standing on a solid spot
## takes the room of a person (24 x 14), as the validator counts it.
func _read_screens() -> void:
	for sc in screens:
		var o := _origin(sc)
		for g in sc["ground"]:
			var poly := PackedVector2Array()
			for p in g:
				poly.append(o + Vector2(p[0], p[1]))
			outlines.append(poly)
		for r in sc.get("solids", []):
			solids.append(Rect2(o.x + r["x"], o.y + r["y"], r["w"], r["h"]))
		for sp in sc.get("spots", []):
			if sp.get("solid", false):
				solids.append(Rect2(o.x + sp["at"][0] - 12, o.y + sp["at"][1] - 7, 24, 14))
		var end := Vector2i(o) + Vector2i(sc["size"][0], sc["size"][1])
		size = Vector2i(maxi(size.x, end.x), maxi(size.y, end.y))
	for sc in screens:
		if not sc.get("spawns", []).is_empty():
			start = _origin(sc) + Vector2(sc["spawns"][0]["at"][0], sc["spawns"][0]["at"][1])
			break


func _layer(sc: Dictionary, key: String, z: int, parent: Node) -> Sprite2D:
	if not sc.has(key):
		return null
	var s := _sprite(registry.pack_texture(sc["_pack"], str(sc[key])), z, parent)
	s.position = _origin(sc)
	return s


func _sprite(tex: Texture2D, z: int, parent: Node) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = tex
	s.centered = false
	s.z_index = z
	parent.add_child(s)
	return s


func _person(registry: ContentRegistry, sprite: String, at: Vector2, tint: Color) -> PlayerController:
	var who := PlayerController.new()
	who.setup(registry.get_sprite_or_placeholder(sprite))
	who.collision_mask = 0
	who.collision_layer = 0
	who.controllable = false
	who.position = at
	who.sprite.self_modulate = tint
	var shadow := Node2D.new()
	shadow.show_behind_parent = true
	shadow.draw.connect(func():
		shadow.draw_set_transform(Vector2(4, -1), 0.0, Vector2(1.0, 0.34))
		shadow.draw_circle(Vector2.ZERO, 15.0, Color(0.10, 0.07, 0.16, 0.38)))
	who.add_child(shadow)
	who.move_child(shadow, 0)
	actors.add_child(who)
	# Moved only by this scene. Its own per-frame idle step (switched on in its _ready) reset the
	# walk every frame, so people slid without stepping.
	who.set_process(false)
	return who


## The night layer: window and lamp glow drawn over the painting but under people (its color is
## raised against the night tint so it stays bright), and warm lights that brighten the ground
## and walls around them.
func _night() -> void:
	var add := CanvasItemMaterial.new()
	add.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	for sc in screens:
		var g := _layer(sc, "night_glow", 1, self)
		if g == null:
			continue
		g.material = add
		_glows.append(g)
	_glow = _glows[0] if not _glows.is_empty() else null
	var tex := GradientTexture2D.new()
	tex.width = 256
	tex.height = 256
	tex.fill = GradientTexture2D.FILL_RADIAL
	tex.fill_from = Vector2(0.5, 0.5)
	tex.fill_to = Vector2(1.0, 0.5)
	tex.gradient = Gradient.new()
	tex.gradient.set_color(0, Color(1, 1, 1, 1))
	tex.gradient.set_color(1, Color(0, 0, 0, 1))
	for sc in screens:
		for l in sc.get("lights", []):
			var light := PointLight2D.new()
			light.texture = tex
			light.texture_scale = float(l["radius"]) / 128.0
			light.color = Color("#ffb84a")
			light.position = _origin(sc) + Vector2(l["at"][0], l["at"][1])
			light.set_meta("strength", float(l.get("strength", 1.0)))
			add_child(light)
			_lights.append(light)


func _process(delta: float) -> void:
	live(delta)
	_walk(player, Vector2.ZERO if reading != null else PlayerController.read_input(), delta)
	_measure(delta)


## Everything that happens without the player: the time of day and the villagers' rounds.
func live(delta: float) -> void:
	clock += delta
	dark = darkness(clock)
	_tint.color = Color.WHITE.lerp(NIGHT, smoothstep(0.0, 1.0, dark))
	var on := smoothstep(0.35, 0.8, dark)
	var t := _tint.color
	for g in _glows:
		g.self_modulate = Color(1.0 / t.r, 1.0 / t.g, 1.0 / t.b, on)
		g.visible = on > 0.01
	for l in _lights:
		l.energy = float(l.get_meta("strength")) * on * (1.0 + 0.03 * sin(clock * 9.0 + l.position.x))
		l.enabled = l.energy > 0.01
	for w in walkers:
		_round(w, delta)


static func loop_s() -> float:
	var total := 0.0
	for p in PHASES:
		total += float(p[1])
	return total


## 0 by day, rising through dusk to 1 at night, falling through dawn.
static func darkness(t: float) -> float:
	var x := fmod(t, loop_s())
	var day: float = PHASES[0][1]
	var dusk: float = PHASES[1][1]
	var night: float = PHASES[2][1]
	if x < day:
		return 0.0
	if x < day + dusk:
		return (x - day) / dusk
	if x < day + dusk + night:
		return 1.0
	return 1.0 - (x - day - dusk - night) / float(PHASES[3][1])


func _round(w: Dictionary, delta: float) -> void:
	var who: PlayerController = w["who"]
	var stops: Array = w["stops"]
	if w["wait"] > 0.0:
		w["wait"] -= delta
		who.step(Vector2.ZERO, delta)
		return
	if float(w["speed"]) <= 0.0:
		w["wait"] = 999.0
		return
	var stop: Array = stops[w["next"]]
	var to := Vector2(stop[0], stop[1])
	if who.position.distance_to(to) < 2.0:
		w["wait"] = float(stop[2])
		w["next"] = (int(w["next"]) + 1) % stops.size()
		return
	who.walk_speed = w["speed"]
	_walk(who, (to - who.position).normalized(), delta)


## Moves `who` and keeps the feet on open ground: inside the outline, out of pots and posts, and
## (for the player) out of other people. Pushing against an edge slides along it.
func _walk(who: PlayerController, input: Vector2, delta: float) -> void:
	who.step(input, delta)
	var p := keep_out(who.position)
	if who == player:
		for w in walkers:
			p = _round_person(p, (w["who"] as Node2D).position)
		p = keep_out(p)
	who.position = p


func on_ground(p: Vector2) -> bool:
	for o in outlines:
		if Geometry2D.is_point_in_polygon(p, o):
			return true
	return false


func keep_out(p: Vector2) -> Vector2:
	if not on_ground(p):
		p = nearest_ground(p)
	for r: Rect2 in solids:
		if r.has_point(p):
			var left := p.x - r.position.x
			var right := r.end.x - p.x
			var up := p.y - r.position.y
			var down := r.end.y - p.y
			var m := minf(minf(left, right), minf(up, down))
			if m == left:
				p.x = r.position.x - 0.5
			elif m == right:
				p.x = r.end.x + 0.5
			elif m == up:
				p.y = r.position.y - 0.5
			else:
				p.y = r.end.y + 0.5
	return p


func _round_person(p: Vector2, q: Vector2) -> Vector2:
	var v := p - q
	var d := Vector2(v.x / PERSON.x, v.y / PERSON.y).length()
	if d >= 1.0:
		return p
	if d < 0.001:
		return q + Vector2(0, PERSON.y)
	return q + v / d


func nearest_ground(p: Vector2) -> Vector2:
	var best := outlines[0][0]
	var best_d := INF
	for o in outlines:
		for i in o.size():
			var q := Geometry2D.get_closest_point_to_segment(p, o[i], o[(i + 1) % o.size()])
			var d := q.distance_squared_to(p)
			if d < best_d:
				best_d = d
				best = q
	return best


## Frame rate now and its low point over the last five seconds, for the phone test.
func _measure(delta: float) -> void:
	_frame_times.append(delta)
	var total := 0.0
	var worst := 0.0
	for i in range(_frame_times.size() - 1, -1, -1):
		total += _frame_times[i]
		if total > 5.0:
			_frame_times = _frame_times.slice(i + 1)
			break
		worst = maxf(worst, _frame_times[i])
	low_fps = roundi(1.0 / worst) if worst > 0.0 else 60
	readout.text = "%d fps  low %d" % [Engine.get_frames_per_second(), low_fps]


## The menu button opens the grey-box village.
func leave() -> void:
	touch.release_all()
	get_tree().change_scene_to_file("res://scenes/village_greybox/village_greybox.tscn")


## While a sign is open it takes every key and touch: Esc closes it, T switches language.
func _input(event: InputEvent) -> void:
	if reading == null:
		return
	if event is InputEventKey:
		if event.pressed and event.physical_keycode == KEY_ESCAPE:
			close_reading()
		else:
			readable.handle_key(event)
		get_viewport().set_input_as_handled()
	elif event is InputEventScreenTouch or event is InputEventScreenDrag:
		readable.handle_touch(event)
		get_viewport().set_input_as_handled()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch or event is InputEventScreenDrag:
		touch.handle_touch(event)
	elif event is InputEventKey and event.pressed and not event.echo and event.physical_keycode in [KEY_E, KEY_ENTER, KEY_KP_ENTER, KEY_SPACE]:
		toggle_reading()
	elif event is InputEventKey and event.pressed and event.physical_keycode == KEY_ESCAPE:
		leave()
