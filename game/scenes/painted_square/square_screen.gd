## Painted square, screens 1 and 2 (painted-area standard, steps 2 and 3): the first painted
## screens of the main village square, joined side by side, walkable on the phone by day and night. The ground is one painting made by
## PixelLab over the approved layout sketch, held to the village palette. Feet stay inside a
## free-form outline, a few pieces of the painting pass in front of people, villagers go about a
## short round, and at night the windows, the shop front and the street lamp glow.
##
## A trial scene for Matt to judge the look and the Pixel 9 frame rate, not the content format:
## painted maps move into the map schema once the joined-screen test passes (step 3). Screen 2
## sits 656 px to the east: the two paintings share a 32 px strip, painted once and copied, and
## the join was repainted with PixelLab inpaint so no seam shows. Built from
## the painted gorge benchmark (branch prototype/benchmark-greybox), which stays unmerged.
extends Node2D

const DIR := "res://assets/painted_square/"
const SIZE := Vector2i(1344, 384)
## Each painting, where it sits, its night glow and its overhead layer (wires, papel picado).
const SCREENS := [["screen_01.png", 0, "night_glow.png", "overhead_wires.png"],
	["screen_02.png", 656, "s2_night_glow.png", "s2_overhead.png"]]
const PLAYER_SPRITE := "coreart.spr.protagonist"
## Where feet may go: the sidewalk right up to the house fronts, the side walk past the orange
## shop, and the cobbles, minus the two stalls. The west sidewalk runs a little under the roof
## of the house below it, so feet tuck behind that roof (front_roof, base 272).
## Screen 2: the sidewalk below the church forecourt and the turquoise house, and its cobbles.
## Feet may be in either outline; they overlap across the join.
const GROUND := [
	[[4, 182], [186, 182], [188, 199], [366, 199], [368, 203], [640, 205], [684, 207],
		[684, 380], [572, 380], [572, 336], [324, 336], [324, 380], [244, 380], [244, 266], [4, 266]],
	[[656, 207], [692, 207], [716, 212], [756, 226], [806, 234], [1340, 238], [1340, 380], [656, 380]],
]
## Things on the ground that feet cannot stand in: pots and planters, pole and lamp bases, and the
## shopkeeper's spot between her crates and the sidewalk (first, so tests can find it).
const SOLID := [Rect2(270, 190, 24, 18), Rect2(0, 176, 64, 36), Rect2(134, 176, 52, 37), Rect2(370, 190, 34, 14), Rect2(406, 196, 56, 28),
	Rect2(640, 196, 30, 16), Rect2(272, 368, 14, 14), Rect2(106, 240, 12, 12), Rect2(674, 200, 14, 12),
	Rect2(656, 232, 46, 30), Rect2(822, 240, 12, 12), Rect2(1140, 240, 12, 12), Rect2(1244, 266, 52, 22), Rect2(1203, 372, 14, 12)]
## Room each person takes on the ground (half width, half depth), so you walk round people.
const PERSON := Vector2(12, 7)
## Day, dusk, night and dawn, in seconds. One loop is under two minutes so both are easy to see.
const PHASES := [["day", 35.0], ["dusk", 15.0], ["night", 45.0], ["dawn", 15.0]]
const NIGHT := Color("#3c4374")
## Pieces cut from the paintings that stand on the ground and sort with people: file, y of the
## base, x of the painting.
## Wires and papel picado hang overhead and are always drawn over people (overhead_wires.png).
const FRONT := [["front_pole.png", 376.0, 0], ["front_pole_w.png", 248.0, 0], ["front_lamp.png", 210.0, 0],
	["front_stalls.png", 384.0, 0], ["front_roof.png", 272.0, 0], ["s2_front_posts.png", 251.0, 656],
	["s2_front_bench.png", 288.0, 656], ["s2_front_rod.png", 384.0, 656]]
## Warm lights at night: position, radius in px, strength.
const LIGHTS := [[Vector2(682, 132), 150.0, 1.1], [Vector2(282, 168), 190.0, 0.9], [Vector2(136, 372), 170.0, 0.8],
	[Vector2(588, 132), 90.0, 0.5], [Vector2(32, 132), 90.0, 0.5], [Vector2(865, 92), 160.0, 1.0],
	[Vector2(1097, 92), 160.0, 1.0], [Vector2(828, 198), 70.0, 0.6], [Vector2(1300, 200), 150.0, 0.8],
	[Vector2(733, 120), 90.0, 0.6]]
## Villagers on their rounds: sprite, tint, speed, then stops [x, y, seconds there].
const ROUNDS := [
	["pdp.spr.vendedora", Color.WHITE, 0.0, [[282, 204, 999.0]]],
	["pdp.spr.herrera", Color("#ffe0c8"), 0.0, [[446, 318, 999.0]]],
	["pdp.spr.vecino", Color("#d8e8ff"), 40.0, [[40, 222, 3.0], [300, 216, 4.0], [520, 214, 2.0], [670, 240, 0.0], [600, 300, 3.0], [280, 300, 0.0], [270, 370, 0.0], [260, 260, 0.0]]],
	["pdp.spr.anciana", Color("#fff0d0"), 26.0, [[600, 270, 5.0], [400, 290, 3.0], [330, 270, 0.0], [490, 222, 6.0], [650, 330, 4.0]]],
	["pdp.spr.muchacho", Color("#e0ffe0"), 52.0, [[150, 230, 1.0], [640, 225, 0.0], [660, 360, 2.0], [300, 320, 0.0], [255, 240, 0.0]]],
	["pdp.spr.guia", Color("#ffd8f0"), 34.0, [[520, 300, 4.0], [620, 260, 2.0], [380, 230, 5.0], [300, 290, 0.0]]],
	["pdp.spr.vecino", Color("#ffe8c0"), 36.0, [[1000, 250, 4.0], [1200, 320, 2.0], [760, 300, 3.0], [560, 240, 2.0], [900, 340, 0.0]]],
	["pdp.spr.anciana", Color("#e8d8ff"), 22.0, [[1180, 244, 8.0], [1310, 300, 3.0], [1100, 280, 0.0]]],
	["pdp.spr.muchacho", Color("#ffd0d0"), 48.0, [[700, 260, 1.0], [1320, 260, 0.0], [1300, 370, 2.0], [720, 360, 0.0]]],
]

var outlines: Array[PackedVector2Array] = []
var player: PlayerController
var camera: PixelCamera2D
var touch: TouchControls
var actors: Node2D
var walkers: Array[Dictionary] = []
var readout: Label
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
	for g in GROUND:
		var poly := PackedVector2Array()
		for p in g:
			poly.append(Vector2(p[0], p[1]))
		outlines.append(poly)
	_tint = CanvasModulate.new()
	add_child(_tint)
	for sc in SCREENS:
		_sprite(load(DIR + sc[0]), 0, self).position.x = sc[1]
	var registry := ContentRegistry.new()
	registry.load_roots(ContentRegistry.default_roots())
	actors = Node2D.new()
	actors.y_sort_enabled = true
	actors.z_index = 5
	add_child(actors)
	for f in FRONT:
		var s := _sprite(load(DIR + f[0]), 0, actors)
		s.position = Vector2(f[2], f[1])
		s.offset.y = -f[1]
	for sc in SCREENS:
		_sprite(load(DIR + sc[3]), 20, self).position.x = sc[1]
	var movement := Tuning.load_section("movement")
	player = _person(registry, PLAYER_SPRITE, Vector2(330, 222), Color.WHITE)
	player.setup(player.sprite_def, movement)
	player.facing = "down"
	for r in ROUNDS:
		var who := _person(registry, r[0], Vector2(r[3][0][0], r[3][0][1]), r[1])
		walkers.append({"who": who, "speed": r[2], "stops": r[3], "next": 0, "wait": float(r[3][0][2]) * randf()})
	_night()
	camera = PixelCamera2D.new()
	camera.target = player
	camera.bounds = Rect2i(Vector2i.ZERO, SIZE)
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
	ui.add_child(touch)
	readout = Label.new()
	readout.add_theme_font_override("font", load("res://assets/fonts/departure_mono/DepartureMono-Regular.otf"))
	readout.add_theme_font_size_override("font_size", 11)
	readout.add_theme_color_override("font_outline_color", Color("#1b1725"))
	readout.add_theme_constant_override("outline_size", 3)
	readout.position = Vector2(6, 4)
	ui.add_child(readout)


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
	for sc in SCREENS:
		var g := _sprite(load(DIR + sc[2]), 1, self)
		g.position.x = sc[1]
		g.material = add
		_glows.append(g)
	_glow = _glows[0]
	var tex := GradientTexture2D.new()
	tex.width = 256
	tex.height = 256
	tex.fill = GradientTexture2D.FILL_RADIAL
	tex.fill_from = Vector2(0.5, 0.5)
	tex.fill_to = Vector2(1.0, 0.5)
	tex.gradient = Gradient.new()
	tex.gradient.set_color(0, Color(1, 1, 1, 1))
	tex.gradient.set_color(1, Color(0, 0, 0, 1))
	for l in LIGHTS:
		var light := PointLight2D.new()
		light.texture = tex
		light.texture_scale = float(l[1]) / 128.0
		light.color = Color("#ffb84a")
		light.position = l[0]
		light.set_meta("strength", l[2])
		add_child(light)
		_lights.append(light)


func _process(delta: float) -> void:
	live(delta)
	_walk(player, PlayerController.read_input(), delta)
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
	for r: Rect2 in SOLID:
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


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch or event is InputEventScreenDrag:
		touch.handle_touch(event)
	elif event is InputEventKey and event.pressed and event.physical_keycode == KEY_ESCAPE:
		leave()
