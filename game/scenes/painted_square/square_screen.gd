## Painted square, screen 1 (painted-area standard, step 2): the first painted screen of the main
## village square, walkable on the phone by day and by night. The ground is one painting made by
## PixelLab over the approved layout sketch, held to the village palette. Feet stay inside a
## free-form outline, a few pieces of the painting pass in front of people, villagers go about a
## short round, and at night the windows, the shop front and the street lamp glow.
##
## A trial scene for Matt to judge the look and the Pixel 9 frame rate, not the content format:
## painted maps move into the map schema once the joined-screen test passes (step 3). Built from
## the painted gorge benchmark (branch prototype/benchmark-greybox), which stays unmerged.
extends Node2D

const DIR := "res://assets/painted_square/"
const SIZE := Vector2i(688, 384)
const PLAYER_SPRITE := "coreart.spr.protagonist"
## Where feet may go: the sidewalk along the house fronts, the side walk past the orange shop,
## and the cobbles, minus the two stalls.
const GROUND := [[4, 200], [132, 202], [134, 208], [186, 210], [192, 201], [404, 201], [406, 224], [458, 224],
	[460, 205], [640, 205], [684, 208], [684, 380], [572, 380], [572, 336], [324, 336], [324, 380],
	[244, 380], [244, 252], [4, 248]]
## Day, dusk, night and dawn, in seconds. One loop is under two minutes so both are easy to see.
const PHASES := [["day", 35.0], ["dusk", 15.0], ["night", 45.0], ["dawn", 15.0]]
const NIGHT := Color("#3c4374")
## Pieces cut from the painting that pass in front of people: file, sort line (y of the base).
const FRONT := [["front_pole.png", 384.0], ["front_lamp.png", 212.0], ["front_stalls.png", 384.0]]
## Warm lights at night: position, radius in px, strength.
const LIGHTS := [[Vector2(682, 132), 150.0, 1.1], [Vector2(282, 168), 190.0, 0.9], [Vector2(136, 372), 170.0, 0.8],
	[Vector2(588, 132), 90.0, 0.5], [Vector2(32, 132), 90.0, 0.5]]
## Villagers on their rounds: sprite, tint, speed, then stops [x, y, seconds there].
const ROUNDS := [
	["pdp.spr.vendedora", Color.WHITE, 0.0, [[282, 206, 999.0]]],
	["pdp.spr.herrera", Color("#ffe0c8"), 0.0, [[446, 318, 999.0]]],
	["pdp.spr.vecino", Color("#d8e8ff"), 40.0, [[40, 222, 3.0], [300, 216, 4.0], [520, 214, 2.0], [670, 240, 0.0], [600, 300, 3.0], [280, 300, 0.0], [270, 370, 0.0], [260, 260, 0.0]]],
	["pdp.spr.anciana", Color("#fff0d0"), 26.0, [[600, 270, 5.0], [400, 290, 3.0], [330, 270, 0.0], [490, 222, 6.0], [650, 330, 4.0]]],
	["pdp.spr.muchacho", Color("#e0ffe0"), 52.0, [[150, 230, 1.0], [640, 225, 0.0], [660, 360, 2.0], [300, 320, 0.0], [255, 240, 0.0]]],
	["pdp.spr.guia", Color("#ffd8f0"), 34.0, [[520, 300, 4.0], [620, 260, 2.0], [380, 230, 5.0], [300, 290, 0.0]]],
]

var outline := PackedVector2Array()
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
var _lights: Array[PointLight2D] = []
var _frame_times: Array[float] = []


func _ready() -> void:
	PlayerController.ensure_input_actions()
	for p in GROUND:
		outline.append(Vector2(p[0], p[1]))
	_tint = CanvasModulate.new()
	add_child(_tint)
	_sprite(load(DIR + "screen_01.png"), 0, self)
	var registry := ContentRegistry.new()
	registry.load_roots(ContentRegistry.default_roots())
	actors = Node2D.new()
	actors.y_sort_enabled = true
	actors.z_index = 5
	add_child(actors)
	for f in FRONT:
		var s := _sprite(load(DIR + f[0]), 0, actors)
		s.position.y = f[1]
		s.offset.y = -f[1]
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
	return who


## The night layer: window and lamp glow drawn over the painting but under people (its color is
## raised against the night tint so it stays bright), and warm lights that brighten the ground
## and walls around them.
func _night() -> void:
	_glow = _sprite(load(DIR + "night_glow.png"), 1, self)
	var add := CanvasItemMaterial.new()
	add.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	_glow.material = add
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
	_glow.self_modulate = Color(1.0 / t.r, 1.0 / t.g, 1.0 / t.b, on)
	_glow.visible = on > 0.01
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


## Moves `who` and keeps the feet inside the outline. Pushing against the edge slides along it.
func _walk(who: PlayerController, input: Vector2, delta: float) -> void:
	who.step(input, delta)
	if not Geometry2D.is_point_in_polygon(who.position, outline):
		who.position = nearest_ground(who.position)


func nearest_ground(p: Vector2) -> Vector2:
	var best := outline[0]
	var best_d := INF
	for i in outline.size():
		var q := Geometry2D.get_closest_point_to_segment(p, outline[i], outline[(i + 1) % outline.size()])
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
