## The painted gorge (docs/benchmark-scene.md, stage 2): one finished screen, to find out whether
## we can reach the look of the references. The land is a painting made over our own layout, not
## tiles. The player walks inside a free-form outline, behind the near rope of the bridge, past
## moving water and mist, from golden dusk into a night lit by a lantern that shapes the rock.
extends Node2D

const DIR := "res://assets/benchmark/gorge/"
const SIZE := Vector2i(688, 384)
const PLAYER_SPRITE := "coreart.spr.protagonist"
const FORAGER_SPRITE := "pdp.spr.vendedora"
## Where feet may go: the left ledge, the bridge and the right ledge, as one outline.
const GROUND := [[4, 192], [60, 184], [100, 177], [170, 177], [204, 190], [236, 196], [266, 202], [300, 202], [322, 198], [340, 195],
	[360, 189], [380, 184], [400, 177], [418, 171], [432, 165], [470, 162], [500, 163], [540, 177], [600, 174], [684, 170], [684, 191], [640, 194],
	[600, 206], [530, 210], [500, 193], [460, 186], [430, 182], [418, 183], [400, 189], [380, 195], [360, 200], [340, 205], [322, 210], [300, 214],
	[268, 217], [262, 223], [240, 229], [170, 229], [154, 211], [104, 209], [80, 214], [4, 208]]
const WALK_PX_S := 72.0
const DUSK_S := 35.0
const NIGHTFALL_S := 25.0
const NIGHT_S := 45.0
const NIGHT := Color("#4a5490")
## The forager's round: where she goes and how long she gathers there.
const ROUND := [[120, 206, 5.0], [262, 210, 0.0], [380, 189, 2.5], [440, 174, 0.0], [520, 200, 6.0], [610, 180, 4.0], [440, 174, 0.0], [300, 207, 0.0], [200, 222, 5.0]]

var outline := PackedVector2Array()
var player: PlayerController
var forager: PlayerController
var camera: PixelCamera2D
var touch: TouchControls
var actors: Node2D
## 0 at dusk, 1 at night.
var dark := 0.0
var clock := 0.0
var _tint: CanvasModulate
var _shafts: Node2D
var _lantern: PointLight2D
var _flies: CPUParticles2D
var _stop := 0
var _gather_s := 0.0


func _ready() -> void:
	PlayerController.ensure_input_actions()
	for p in GROUND:
		outline.append(Vector2(p[0], p[1]))
	_tint = CanvasModulate.new()
	add_child(_tint)
	_paint()
	var registry := ContentRegistry.new()
	registry.load_roots(ContentRegistry.default_roots())
	actors = Node2D.new()
	actors.y_sort_enabled = true
	actors.z_index = 5
	add_child(actors)
	player = _person(registry, PLAYER_SPRITE, Vector2(60, 200))
	player.walk_speed = WALK_PX_S
	player.facing = "right"
	player.step(Vector2.ZERO, 0.0)
	player.set_process(false)
	forager = _person(registry, FORAGER_SPRITE, Vector2(440, 174))
	forager.walk_speed = 44.0
	forager.set_process(false)
	_stop = 4
	_near_pieces()
	_air()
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


## The painting, and the water that moves over it.
func _paint() -> void:
	var lit := CanvasTexture.new()
	lit.diffuse_texture = load(DIR + "gorge.png")
	lit.normal_texture = load(DIR + "gorge_n.png")
	_sprite(lit, 0)
	var fall := _sprite(load(DIR + "waterfall.png"), 1)
	fall.material = _water(0)
	(fall.material as ShaderMaterial).set_shader_parameter("strip", load(DIR + "fall_strip.png"))
	_sprite(load(DIR + "ripples.png"), 1).material = _water(1)


func _water(mode: int) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://scenes/benchmark/water.gdshader")
	m.set_shader_parameter("mode", mode)
	return m


func _sprite(tex: Texture2D, z: int) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = tex
	s.centered = false
	s.z_index = z
	add_child(s)
	return s


## Pieces of the painting that pass in front of people: the near rope always (it hangs on the
## near side of the planks), the near posts while someone stands behind them.
func _near_pieces() -> void:
	_sprite(load(DIR + "near_rope.png"), 6)
	for p in [["near_post_0.png", 222.0], ["near_post_1.png", 180.0]]:
		var s := Sprite2D.new()
		s.texture = load(DIR + p[0])
		s.centered = false
		s.position.y = p[1]
		s.offset.y = -p[1]
		actors.add_child(s)


func _person(registry: ContentRegistry, sprite: String, at: Vector2) -> PlayerController:
	var who := PlayerController.new()
	who.setup(registry.get_sprite_or_placeholder(sprite))
	who.collision_mask = 0
	who.collision_layer = 0
	who.controllable = false
	who.position = at
	var shadow := Node2D.new()
	shadow.show_behind_parent = true
	shadow.draw.connect(func():
		shadow.draw_set_transform(Vector2(5, -1), 0.0, Vector2(1.0, 0.34))
		shadow.draw_circle(Vector2.ZERO, 15.0, Color(0.06, 0.04, 0.12, 0.42)))
	who.add_child(shadow)
	who.move_child(shadow, 0)
	actors.add_child(who)
	return who


## Light shafts, mist, drifting seeds, fireflies and the player's lantern.
func _air() -> void:
	var add := CanvasItemMaterial.new()
	add.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	add.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	_shafts = Node2D.new()
	_shafts.material = add
	_shafts.z_index = 12
	_shafts.draw.connect(func():
		for s in [[30.0, 26.0, 0.10], [95.0, 14.0, 0.07], [150.0, 34.0, 0.09], [250.0, 16.0, 0.05]]:
			var sway := sin(clock * 0.35 + s[0]) * 5.0
			var x: float = s[0] + sway
			var c := Color(1.0, 0.74, 0.42, s[2] * (1.0 - dark) * (0.8 + 0.2 * sin(clock * 0.6 + s[0])))
			_shafts.draw_polygon(PackedVector2Array([Vector2(x - 70, -10), Vector2(x - 70 + s[1], -10), Vector2(x + 130 + s[1] * 2.2, 260), Vector2(x + 130, 260)]),
				PackedColorArray([c, c, Color(c, 0.0), Color(c, 0.0)])))
	add_child(_shafts)
	var puff := GradientTexture2D.new()
	puff.width = 64
	puff.height = 40
	puff.fill = GradientTexture2D.FILL_RADIAL
	puff.fill_from = Vector2(0.5, 0.5)
	puff.fill_to = Vector2(1.0, 0.5)
	puff.gradient = Gradient.new()
	puff.gradient.set_color(0, Color(1, 1, 1, 1))
	puff.gradient.set_color(1, Color(1, 1, 1, 0))
	_particles(puff, Vector2(345, 285), Vector2(62, 10), 16, 6.0, Vector2(4, -13), Color(1.0, 0.93, 0.86, 0.17), 2, Vector2(0.7, 1.5))
	_particles(puff, Vector2(344, 340), Vector2(330, 16), 14, 14.0, Vector2(7, -1), Color(0.75, 0.78, 0.95, 0.10), 4, Vector2(1.6, 3.0))
	var dot := GradientTexture2D.new()
	dot.width = 1
	dot.height = 1
	dot.gradient = Gradient.new()
	dot.gradient.set_color(0, Color.WHITE)
	_particles(dot, Vector2(344, 150), Vector2(344, 120), 34, 9.0, Vector2(9, 3), Color(1.0, 0.88, 0.6, 0.75), 13, Vector2(1, 1))
	_flies = _particles(dot, Vector2(344, 180), Vector2(340, 60), 30, 5.0, Vector2(2, -3), Color(0.95, 1.0, 0.45, 1.0), 13, Vector2(1, 2))
	_flies.material = add
	var glow := GradientTexture2D.new()
	glow.width = 256
	glow.height = 256
	glow.fill = GradientTexture2D.FILL_RADIAL
	glow.fill_from = Vector2(0.5, 0.5)
	glow.fill_to = Vector2(1.0, 0.5)
	glow.gradient = Gradient.new()
	glow.gradient.set_color(0, Color(1, 1, 1, 1))
	glow.gradient.set_color(1, Color(0, 0, 0, 1))
	_lantern = PointLight2D.new()
	_lantern.texture = glow
	_lantern.color = Color("#ffb45e")
	_lantern.height = 26.0
	_lantern.position = Vector2(9, -18)
	_lantern.range_z_min = -10
	_lantern.range_z_max = 11
	player.add_child(_lantern)


func _particles(tex: Texture2D, at: Vector2, extents: Vector2, amount: int, life: float, drift: Vector2, color: Color, z: int, sizes: Vector2) -> CPUParticles2D:
	var p := CPUParticles2D.new()
	p.texture = tex
	p.position = at
	p.emission_shape = CPUParticles2D.EMISSION_SHAPE_RECTANGLE
	p.emission_rect_extents = extents
	p.amount = amount
	p.lifetime = life
	p.preprocess = life
	p.gravity = Vector2.ZERO
	p.direction = drift.normalized()
	p.spread = 25.0
	p.initial_velocity_min = drift.length() * 0.6
	p.initial_velocity_max = drift.length() * 1.3
	p.scale_amount_min = sizes.x
	p.scale_amount_max = sizes.y
	p.color = color
	var fade := Gradient.new()
	fade.set_color(0, Color(1, 1, 1, 0))
	fade.set_color(1, Color(1, 1, 1, 0))
	fade.add_point(0.3, Color.WHITE)
	fade.add_point(0.7, Color.WHITE)
	p.color_ramp = fade
	p.z_index = z
	add_child(p)
	return p


func _process(delta: float) -> void:
	live(delta)
	walk(player, PlayerController.read_input(), delta)


## Everything that happens without the player.
func live(delta: float) -> void:
	clock += delta
	var t := fmod(clock, DUSK_S + NIGHTFALL_S + NIGHT_S + NIGHTFALL_S)
	if t < DUSK_S:
		dark = 0.0
	elif t < DUSK_S + NIGHTFALL_S:
		dark = (t - DUSK_S) / NIGHTFALL_S
	elif t < DUSK_S + NIGHTFALL_S + NIGHT_S:
		dark = 1.0
	else:
		dark = 1.0 - (t - DUSK_S - NIGHTFALL_S - NIGHT_S) / NIGHTFALL_S
	_tint.color = Color.WHITE.lerp(NIGHT, smoothstep(0.0, 1.0, dark))
	_lantern.energy = 1.5 * smoothstep(0.25, 0.8, dark) * (1.0 + 0.04 * sin(clock * 11.0) + 0.03 * sin(clock * 17.3))
	_lantern.enabled = _lantern.energy > 0.01
	_flies.modulate.a = smoothstep(0.5, 0.9, dark)
	_shafts.queue_redraw()
	_round(delta)


func _round(delta: float) -> void:
	var to := Vector2(ROUND[_stop][0], ROUND[_stop][1])
	if _gather_s > 0.0:
		_gather_s -= delta
		forager.facing = "down"
		forager.step(Vector2.ZERO, delta)
		forager.sprite.position.y = -roundf(absf(sin(_gather_s * 4.0)) * 2.0)
		return
	forager.sprite.position.y = 0.0
	if forager.position.distance_to(to) < 2.0:
		_gather_s = ROUND[_stop][2]
		_stop = (_stop + 1) % ROUND.size()
		return
	walk(forager, (to - forager.position).normalized(), delta)


## Moves `who` and keeps the feet inside the outline. Pushing against the edge slides along it.
func walk(who: PlayerController, input: Vector2, delta: float) -> void:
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


func leave() -> void:
	touch.release_all()
	get_tree().change_scene_to_file("res://scenes/benchmark/start.tscn")


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch or event is InputEventScreenDrag:
		touch.handle_touch(event)
	elif event is InputEventKey and event.pressed and event.physical_keycode == KEY_ESCAPE:
		leave()


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_GO_BACK_REQUEST:
		leave()
