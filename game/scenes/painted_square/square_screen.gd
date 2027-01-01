## The painted village square: nine screens cut from one section canvas (docs/ART_STANDARDS.md),
## walkable on the phone by day and night. Ground materials are laid by script, buildings are
## painted, and the market stalls, trees, kiosk, benches, lamps, carts and pots are placed props
## from the prop library, drawn in depth order with the people. Feet stay inside the walk outline,
## a few painted pieces pass in front of people, villagers go about their rounds, and at night the
## windows, shop fronts and street lamps glow.
##
## Everything about the screens comes from content data (painted screens of SECTION, in
## content/village_greybox/painted/, checked by the validator): paintings, layers, walk outline,
## solids, lights, spawn and spots. Screen coordinates are local; each screen's origin places it in
## the section. The crowd and the length of the day come from the section's routines
## (docs/routines.md, D-057): people walk straight between section points, wait, work, turn,
## say a line aloud when the player is near enough to hear, and go indoors for a while.
## Signs (D-058): the screens' `signs` write Spanish on the blank painted boards; standing at a
## sign's reading spot, E (or the talk button) opens it up close with an English toggle.
## Doors and exits (D-062, docs/painted/doors.md): walking into a screen exit fades out, loads the
## target screen's section (an interior, or the street again) and places the player at its spawn.
## A section smaller than the view (a small room) is centred on a dark backdrop. Rooms are drawn
## closer than the street (room view, indoor_zoom) and their walls sink into soft shade, so the
## room does not sit as a small box on an empty screen. Open doors show
## their open doorway; a closed door's sign hangs on its own board and can be read.
## Stairs (docs/painted/stairs.md): on a screen's stair flights the player slows, bobs with each
## stride and the steps sound on stone.
## First look (D-065, docs/painted/first-look.md): arriving on a screen with a `first_look` for the
## first time plays its establishing shot over the scene; the player waits until it blends away.
extends Node2D

## The section shown when the scene is opened directly.
const SECTION := "vgb.section.square"
## Seconds for each half of the fade between sections.
const FADE_S := 0.25
const BACKDROP := Color("#1b1725")
const PLAYER_SPRITE := "coreart.spr.protagonist"
## How close (px) the feet must be to a sign's reading spot to read it.
const READ_RANGE := 28.0
## Room each person takes on the ground (half width, half depth), so you walk round people.
const PERSON := Vector2(12, 7)
const NIGHT := Color("#3c4374")
const LIGHT_SHADER := preload("res://scenes/painted_square/painted_light.gdshader")
## The same grade, lit by shape, for screens that carry a `normal` layer (main street).
const GLOW_SHADER := preload("res://scenes/painted_square/night_glow.gdshader")
## The one colour of lamp light on walls, ground and people (D-073).
const LAMP_COLOUR := Color("#ffbe6e")
const NORMAL_SHADER := preload("res://scenes/painted_square/painted_light_normal.gdshader")
## The grade at day, mid dusk (and mid dawn) and night (D-068): how much painted sun light is
## flattened, saturation, colour, gamma and lift. Night colour stays the old NIGHT tint.
const GRADES := {
	"day": {"flatten": 0.0, "sat": 1.0, "colour": Color(1, 1, 1), "gamma": 1.0, "lift": Color(0, 0, 0)},
	"dusk": {"flatten": 0.3, "sat": 0.9, "colour": Color(0.90, 0.76, 0.70), "gamma": 1.05,
		"lift": Color(0.012, 0.0, 0.024)},
	"night": {"flatten": 0.4, "sat": 0.75, "colour": NIGHT, "gamma": 1.2, "lift": Color(0.006, 0.008, 0.02)},
	# Rooms at night (interior tag): lamp-lit evening, dim and warm, never the blue street night. The
	# screen's `lights` make the bright pools; the day's painted sun is flattened a little.
	"indoor_night": {"flatten": 0.25, "sat": 0.85, "colour": Color(0.50, 0.40, 0.36), "gamma": 1.1,
		"lift": Color(0.01, 0.006, 0.004)},
}
## Painted screens are blurred down this many times (each halves) for the flattening.
const SOFT_HALVINGS := 4
## How long a step that takes time can stretch or shrink, so people drift out of step.
const VARY := Vector2(0.8, 1.25)
## People start the new part of the day's routine up to this long apart, so a street does not move as one.
const SWITCH_STAGGER_S := 4.0
## Grid cell (px) for finding a way round buildings when a straight walk is blocked (D-072).
const NAV_CELL := 4
## Way-finding keeps this far (px) from solids such as lamp posts, so walks do not graze them.
const NAV_SOLID_PAD := 3.0
## A walker held in place this long looks for a new way; this long, gives up on the step.
const STUCK_REROUTE_S := 0.8
const STUCK_GIVE_UP_S := 4.0
## How near the player must be to overhear a line said aloud.
const HEAR_PX := 190.0
## A talkable person notices the player this near (px), or this much beyond their own `reach`: they
## stop, turn to the player and say their `greet` line.
const NOTICE_PX := 64.0
const NOTICE_PAST_REACH := 16.0
## The player must be this much further away before the person notices them again.
const NOTICE_LEAVE_PX := 24.0
## A walker waits this long (s) for the player to start talking, and this long after a talk.
const MEET_WAIT_S := 6.0
const AFTER_TALK_S := 2.5
## A person greets again only after this long (s).
const GREET_AGAIN_S := 30.0
## How far (px) nearest_ground looks pixel by pixel before falling back to the outline edges.
const NEAR_SEARCH := 24
## Room view (docs/painted/doors.md "Room view"): how much closer than the street a room is drawn.
## Matt picked 2x (2026-12-17): the room fills the screen and scrolls as you walk. Any zoom is
## rounded so every world pixel covers a whole number of screen pixels (e.g. 4/3 at the
## phone's 3x scale draws world pixels 4 screen pixels wide); 1 keeps the street scale.
static var indoor_zoom := 2.0
## How far the soft shade reaches in from a room's walls (left, top, right, front), world px.
static var room_fade := Vector4(22, 22, 22, 10)
const ROOM_BACKDROP := Color("#0c0a0f")
const GHOST_SHADER := preload("res://scenes/painted_square/ghost.gdshader")
const ROOM_EDGE_SHADER := preload("res://scenes/painted_square/room_edge.gdshader")
## Margin of backdrop drawn round a room (covers the view at any zoom).
const ROOM_MARGIN := 1024


## Built from the screen data, in section coordinates. `walkable` is the walk outline as one
## bitmap, so a foot test is one lookup however many rectangles the outline has.
var outlines: Array[PackedVector2Array] = []
var walkable: BitMap
var solids: Array[Rect2] = []
var size := Vector2i.ZERO
var start := Vector2.ZERO
var screens: Array = []
## The section on show: SECTION, or where the last exit led (PaintedTravel).
var section_id := SECTION
## Facing given by the arrival spawn.
var start_facing := "down"
## Exits in section pixels: [{id, rect: Rect2, to, spawn}]. `armed` stays false until the feet have
## been outside every exit rect, so arriving on a door does not send you straight back.
var exits: Array[Dictionary] = []
var armed := false
## Set while fading out to another section; input and exits stop.
var travelling := false
## Door states from the building ledgers: [{id, screen, rect: Rect2 (section px), state, exit, sign}].
var doors: Array[Dictionary] = []
var _fade: ColorRect
var registry: ContentRegistry
var player: PlayerController
var camera: PixelCamera2D
var touch: TouchControls
var actors: Node2D
var walkers: Array[Dictionary] = []
var _nav: AStarGrid2D
## The section's crowd and its clock (routines content).
var crowd: Dictionary = {}
var day: Dictionary = {}
var rng := RandomNumberGenerator.new()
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
## Dusk and night materials by screen id ("" for props and doors).
var _light_mats: Dictionary = {}
## True in a room (a screen tagged "interior"): rooms are lamp-lit, so the night grade stays off.
var indoors := false
## True in a small outdoor place drawn like a room (a screen tagged "closeup", e.g. the grotto garden):
## room zoom and soft dark edges, but the outdoor day and night.
var closeup := false
## [screen id, sprite, base_y] for every painted cutout, so the night glow can be drawn on them too.
var _cutout_sprites: Array = []
## [sprite, exit id]: cutouts drawn only while that exit is closed (a shutter pulled down).
var _closed_cutouts: Array = []
## Cutouts that light up at night (lit signs), drawn like the night glow.
var _night_cutouts: Array = []
## Sunlight painted on its own layer over a room's floor (D-077): full by day, gone at night.
var _daylight: Array[Sprite2D] = []
## [sprite, image, screen origin, base_y] for cutouts marked fade_behind: they turn see-through while
## the player stands behind them (a lane passing behind a corner house).
var _fade_cutouts: Array = []
## How see-through a fade_behind cutout gets with the player behind it, and how fast (per second). The same
## house is painted on the ground below, so the house itself stays solid and the player shows through it.
const BEHIND_ALPHA := 0.15
const BEHIND_FADE_RATE := 4.0
## The player drawn again, faintly, over whatever stands in front (houses, stalls, roofs), so nobody
## loses them behind it while the house stays solid. Same picture on the same spot, with a light edge.
const GHOST_ALPHA := 0.6
## How much of the body (share of the points sampled) must be covered first: a lamp post or a flower pot is not enough.
const GHOST_COVERED := 0.6
## Covers are kept as small shapes, one bit per GHOST_CELL x GHOST_CELL pixels.
const GHOST_CELL := 4
var ghost: Sprite2D
var ghost_show := 0.0
## [sprite, shape, shape's top left, base line (INF for overhead), both in section pixels] for all that can cover the player.
var _covers: Array = []
var _glow: Sprite2D
var _glow_mats: Array[ShaderMaterial] = []
var _glows: Array[Sprite2D] = []
var _lights: Array[PointLight2D] = []
var _frame_times: Array[float] = []
## The placed prop sprites.
var props: Array[Sprite2D] = []
## Talking to crowd people who have a dialogue (D-069).
var talk: PaintedTalk
## The pause menu (settings). The painted village has no way back to the old test village.
var menu: PauseMenu
## The establishing shot on show, or null.
var first_look: FirstLook
## Footsteps on stairs and first-look audio cues.
var audio: AudioDirector
## The section's stair flights, and the player's walk speed off them.
var stairs := PaintedStairs.new()
var base_speed := 120.0
## The playtest flag button and sheet (test builds only, PlaytestFlags.enabled()), or null.
var flag_sheet: FlagSheet
## What the "Copy setup code" menu row says after a tap.
var invite_note := ""


func _ready() -> void:
	PlayerController.ensure_input_actions()
	registry = ContentRegistry.new()
	registry.load_roots(ContentRegistry.default_roots())
	var trip := PaintedTravel.take()
	if trip.is_empty():
		trip = start_trip()
	if not trip.is_empty():
		section_id = str(trip["section"])
	screens = registry.section_screens(section_id)
	_read_screens()
	stairs.build(screens, size, func(sc: Dictionary, path: String) -> Image:
		var tex := registry.pack_texture(sc["_pack"], path)
		return tex.get_image() if tex != null else null)
	_arrive_at(trip)
	_tint = CanvasModulate.new()
	add_child(_tint)
	indoors = is_interior(registry, section_id)
	closeup = indoors or has_tag(registry, section_id, "closeup")
	_backdrop()
	for sc in screens:
		_light(_layer(sc, "image", 0, self), sc)
		var sun := _layer(sc, "daylight", 0, self)
		if sun != null:
			_light(sun, sc)
			_daylight.append(sun)
	_doors()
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
			if c.has("while_closed"):
				_closed_cutouts.append([piece, str(c["while_closed"])])
			if c.get("fade_behind", false) and piece.texture != null:
				_fade_cutouts.append([piece, piece.texture.get_image(), _origin(sc), base])
			elif not c.get("night", false):
				_cover(piece, _origin(sc).y + base)
			if c.get("night", false):
				# a lit sign: light itself, faded in with the night like the window glow
				_night_cutouts.append(piece)
				continue
			_light(piece, sc)
			_cutout_sprites.append([str(sc["id"]), piece, base])
	_lift_signs()
	_props()
	for sc in screens:
		var above := _layer(sc, "overhead", 20, self)
		_light(above, sc)
		_cover(above, INF)
	_read_exits()
	var movement := Tuning.load_section("movement")
	player = _person(registry, PLAYER_SPRITE, start, Color.WHITE)
	player.setup(player.sprite_def, movement)
	base_speed = player.walk_speed
	player.facing = start_facing
	player._apply_frame()
	_add_ghost()
	rng.randomize()
	crowd = registry.crowd_for(section_id)
	if crowd.is_empty():
		# A room without its own crowd keeps the street's clock, so the day goes on indoors.
		crowd = {"clock": str(registry.crowd_for(SECTION).get("clock", ""))}
	day = registry.clocks.get(str(crowd.get("clock", "")), {"day_s": 110.0, "phases": []})
	clock = float(trip["clock"]) if trip.has("clock") else float(day.get("start_hour", 0.0)) * loop_s()
	_update_hours()
	for d in crowd.get("people", []):
		_add_walker(d)
	if not walkers.is_empty():
		_build_nav()
	_night()
	audio = AudioDirector.new()
	add_child(audio)
	camera = PixelCamera2D.new()
	camera.target = player
	camera.bounds = Rect2i(Vector2i.ZERO, size)
	camera.process_priority = 10
	add_child(camera)
	_room_view()
	camera.make_current()
	var ui := CanvasLayer.new()
	ui.layer = 10
	add_child(ui)
	touch = TouchControls.new()
	touch.safe = ScreenMetrics.safe_view_rect()
	touch.show_controls = OS.has_feature("mobile")
	touch.menu_pressed.connect(open_menu)
	touch.interact_pressed.connect(interact)
	touch.type_pressed.connect(func(): interact(true))
	ui.add_child(touch)
	readable = ReadableView.new()
	readable.advanced.connect(close_reading)
	ui.add_child(readable)
	talk = PaintedTalk.new()
	add_child(talk)
	talk.setup(registry, ui, player, camera)
	menu = PauseMenu.new()
	menu.activated.connect(_on_menu)
	var menu_layer := CanvasLayer.new()
	menu_layer.layer = 20
	add_child(menu_layer)
	menu_layer.add_child(menu)
	_apply_settings()
	for w in walkers:
		make_talkable(w)
	readout = Label.new()
	readout.add_theme_font_override("font", load("res://assets/fonts/departure_mono/DepartureMono-Regular.otf"))
	readout.add_theme_font_size_override("font_size", 11)
	readout.add_theme_color_override("font_outline_color", Color("#1b1725"))
	readout.add_theme_constant_override("outline_size", 3)
	readout.position = Vector2(6, 4)
	ui.add_child(readout)
	if PlaytestFlags.enabled():
		var flag_layer := CanvasLayer.new()
		flag_layer.layer = 30
		add_child(flag_layer)
		flag_sheet = FlagSheet.new()
		flag_sheet.menu_rect = touch.menu_rect()
		flag_sheet.context_provider = flag_context
		flag_sheet.opened.connect(func(): touch.release_all(); touch.set_active(false))
		flag_sheet.closed.connect(func(): touch.set_active(not (talk.is_open() or menu.visible or reading != null)))
		flag_sheet.english_chosen.connect(func(on: bool): talk.panel.set_english_help(on))
		flag_sheet.voice_key_saved.connect(func(): talk.speech.api_key = SpeechInput.load_key(talk.speech.key_path))
		flag_layer.add_child(flag_sheet)
		if OS.has_feature("village") and flag_sheet.needs_setup():
			flag_sheet.open_setup.call_deferred()
	var veil := CanvasLayer.new()
	veil.layer = 50
	add_child(veil)
	_fade = ColorRect.new()
	_fade.color = Color(0, 0, 0, 1.0 if not trip.is_empty() else 0.0)
	_fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_fade.set_anchors_preset(Control.PRESET_FULL_RECT)
	veil.add_child(_fade)
	if not trip.is_empty():
		create_tween().tween_property(_fade, "color:a", 0.0, FADE_S)
	_start_first_look(trip)


## The screen the player arrives on: the trip's screen, else the screen of the first spawn.
func arrival_screen(trip: Dictionary) -> Dictionary:
	for sc in screens:
		if not trip.is_empty():
			if str(sc["id"]) == str(trip["screen"]):
				return sc
		elif not (sc.get("spawns", []) as Array).is_empty():
			return sc
	return {}


## Plays the arrival screen's first look if it has one the player has not seen.
func _start_first_look(trip: Dictionary) -> void:
	var sc := arrival_screen(trip)
	if sc.is_empty() or not FirstLook.wants(sc):
		return
	var spec: Dictionary = sc["first_look"]
	var tex := registry.pack_texture(sc["_pack"], str(spec["image"]))
	if tex == null:
		return
	var glow: Texture2D = null
	if spec.has("light"):
		glow = registry.pack_texture(sc["_pack"], str(spec["light"]))
	first_look = FirstLook.new()
	first_look.setup(sc, tex, glow)
	first_look.cue.connect(_first_look_cue)
	first_look.finished.connect(func(_id): first_look = null)
	add_child(first_look)


func _first_look_cue(cue_id: String) -> void:
	if audio != null and audio.has_cue(cue_id):
		audio.play_stinger(cue_id)


## The arrival spawn (screen and spawn id of the trip), or the first spawn of the section.
## Where a fresh run starts when no trip is pending: herencia/painted/start in project.godot,
## "section|screen|spawn" (the village app starts at the arrival bus stop). Empty = this section's first spawn.
static func start_trip() -> Dictionary:
	var parts := str(ProjectSettings.get_setting("herencia/painted/start", "")).split("|")
	if parts.size() != 3:
		return {}
	return {"section": parts[0], "screen": parts[1], "spawn": parts[2]}


func _arrive_at(trip: Dictionary) -> void:
	for sc in screens:
		if not trip.is_empty() and str(sc["id"]) != str(trip["screen"]):
			continue
		for sp in sc.get("spawns", []):
			if trip.is_empty() or str(sp["id"]) == str(trip["spawn"]):
				start = _origin(sc) + Vector2(sp["at"][0], sp["at"][1])
				start_facing = str(sp.get("facing", "down"))
				return
	if not trip.is_empty():
		push_warning("painted: spawn %s of %s not found" % [trip["spawn"], trip["screen"]])


## Dark ground round a section smaller than the view (a small room, centred by the camera). In a
## room it is one rectangle that is solid outside the walls and fades in over them (room_edge).
func _backdrop() -> void:
	if closeup:
		var edge := ColorRect.new()
		var mat := ShaderMaterial.new()
		mat.shader = ROOM_EDGE_SHADER
		var whole := Vector2(size) + Vector2(2, 2) * ROOM_MARGIN
		mat.set_shader_parameter("rect_size", whole)
		mat.set_shader_parameter("room_pos", Vector2(ROOM_MARGIN, ROOM_MARGIN))
		mat.set_shader_parameter("room_size", Vector2(size))
		var reach := room_fade
		if _views().any(func(v): return (v["show"] as Rect2i).position.y <= 0):
			reach.y = 0.0  # a view shows the back wall to its top: keep it clear of the shade
		mat.set_shader_parameter("reach", reach)
		mat.set_shader_parameter("shade", ROOM_BACKDROP)
		edge.material = mat
		edge.position = -Vector2(ROOM_MARGIN, ROOM_MARGIN)
		edge.size = whole
		# over the room, its overhead layer and the people, under the night glow and the UI
		edge.z_index = 30
		edge.mouse_filter = Control.MOUSE_FILTER_IGNORE
		edge.light_mask = 0
		add_child(edge)
		return
	var back := ColorRect.new()
	back.color = BACKDROP
	back.position = Vector2(-1024, -1024)
	back.size = Vector2(size) + Vector2(2048, 2048)
	back.z_index = -100
	back.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(back)


## Room view: a room is drawn closer (indoor_zoom, rounded to whole screen pixels per world pixel at
## the window's integer scale). A zoom that is not whole needs the window to draw at screen
## resolution (canvas items stretch); the street keeps the plain 640x360 viewport stretch.
func _room_view() -> void:
	var win := get_window()
	var z := room_zoom(ScreenMetrics.integer_scale(win.size), indoor_zoom if closeup else 1.0)
	camera.set_views(_views(), z)
	win.content_scale_mode = (Window.CONTENT_SCALE_MODE_VIEWPORT if is_equal_approx(z, roundf(z))
			else Window.CONTENT_SCALE_MODE_CANVAS_ITEMS)


## The screens' camera views (docs/painted/doors.md "Views") in section pixels.
func _views() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	for sc in screens:
		for v in sc.get("views", []):
			var a: Dictionary = v["area"]
			var s: Dictionary = v["show"]
			out.append({"id": str(v["id"]),
				"area": Rect2(_origin(sc) + Vector2(a["x"], a["y"]), Vector2(a["w"], a["h"])),
				"show": Rect2i(Vector2i(_origin(sc)) + Vector2i(s["x"], s["y"]), Vector2i(s["w"], s["h"]))})
	return out


## The zoom for `want` at integer window scale `scale`: world pixels cover a whole number of
## screen pixels, at least one step closer than the street when `want` is above 1.
static func room_zoom(scale: int, want: float) -> float:
	if want <= 1.0:
		return 1.0
	var px := maxi(scale + 1, roundi(scale * want))
	return float(px) / scale


func _exit_tree() -> void:
	# Other scenes expect the plain viewport stretch.
	get_window().content_scale_mode = Window.CONTENT_SCALE_MODE_VIEWPORT


## Door states from each screen's building ledger; open doors with an open doorway image show it.
func _doors() -> void:
	for sc in screens:
		for b in sc.get("buildings", []):
			for d in b.get("doors", []):
				if not (d as Dictionary).has("rect"):
					continue
				var r: Dictionary = d["rect"]
				var rect := Rect2(_origin(sc) + Vector2(r["x"], r["y"]), Vector2(r["w"], r["h"]))
				doors.append({"id": str(b["id"]), "screen": str(sc["id"]), "rect": rect, "state": str(d["state"]),
					"exit": str(d.get("exit", "")), "sign": str(d.get("sign", ""))})
				if str(d["state"]) == "open" and d.has("open_image"):
					var s := _sprite(registry.pack_texture(sc["_pack"], str(d["open_image"])), 0, self)
					_light(s, {})
					s.position = rect.position
					s.name = "door_open_" + str(b["id"])


## Every screen exit, in section pixels.
func _read_exits() -> void:
	for sc in screens:
		for e in sc.get("exits", []):
			var r: Dictionary = e["rect"]
			var entry := {"id": str(e["id"]), "rect": Rect2(_origin(sc) + Vector2(r["x"], r["y"]), Vector2(r["w"], r["h"])),
				"to": str(e["to"]), "spawn": str(e["spawn"])}
			if e.has("hours"):
				entry["hours"] = [float(e["hours"]["open"]), float(e["hours"]["close"])]
				entry["sign"] = _sign_named(str(sc["id"]), str(e.get("closed_sign", "")))
			exits.append(entry)


func _sign_named(screen_id: String, sign_id: String) -> PaintedSign:
	for sg in signs:
		if sg.id == sign_id and str(sg.get_meta("screen", "")) == screen_id:
			return sg
	return null


## Store hours (D-070, docs/painted/doors.md): the game hour at `t` seconds, from the clock's
## `first_hour` (the hour when the looping day starts, default 9).
func hour_at(t: float) -> float:
	return fmod(float(day.get("first_hour", 9.0)) + 24.0 * fmod(t, loop_s()) / loop_s(), 24.0)


## Whether an exit is open at `t`: always, unless it has hours. Hours may run past midnight.
func exit_open(e: Dictionary, t: float) -> bool:
	if not e.has("hours"):
		return true
	var h := hour_at(t)
	var o: float = e["hours"][0]
	var c: float = e["hours"][1]
	return (h >= o and h < c) if o < c else (h >= o or h < c)


## Shows each closed entrance's sign while it is closed, and hides it while open.
func _update_hours() -> void:
	for e in exits:
		if e.get("sign") != null:
			(e["sign"] as PaintedSign).visible = not exit_open(e, clock)
	for cc in _closed_cutouts:
		var e := _exit_named(str(cc[1]))
		(cc[0] as Sprite2D).visible = not e.is_empty() and not exit_open(e, clock)


func _exit_named(id: String) -> Dictionary:
	for e in exits:
		if e["id"] == id:
			return e
	return {}


## The exit under the player's feet, or {}. Arms the exits once the feet are clear of all of them.
func exit_underfoot() -> Dictionary:
	var hit := {}
	for e in exits:
		if (e["rect"] as Rect2).has_point(player.position):
			hit = e
			break
	if hit.is_empty():
		armed = true
		return {}
	return hit if armed else {}


## Takes the exit: fade out, then load its target section with the player at the spawn. Exits to
## tile maps are not joined to painted sections yet and are ignored.
func take_exit(e: Dictionary) -> bool:
	var target = registry.painted_screens.get(str(e["to"]))
	if target == null or travelling:
		if target == null:
			push_warning("painted: exit %s leads to %s, which is not a painted screen" % [e["id"], e["to"]])
		return false
	travelling = true
	touch.release_all()
	PaintedTravel.go(str(target["section"]), str(e["to"]), str(e["spawn"]), clock)
	var tw := create_tween()
	tw.tween_property(_fade, "color:a", 1.0, FADE_S)
	tw.tween_callback(func(): get_tree().change_scene_to_file(scene_file_path))
	return true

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
			sign.set_meta("screen", str(sc["id"]))
			if d.has("board"):
				sign.set_meta("board", true)
			sign.z_index = 0
			add_child(sign)
			signs.append(sign)


## A card hung on a door (a board sign) over a piece people walk behind moves into the depth-sorted
## layer at that piece's base line (after it, so it draws on top), or the piece would hide it.
func _lift_signs() -> void:
	for sg in signs:
		if not sg.has_meta("board"):
			continue
		var centre: Vector2 = sg.position + Vector2(sg.rect.get_center())
		var base := -1.0
		for cs in _cutout_sprites:
			if cs[0] != str(sg.get_meta("screen")):
				continue
			var piece: Sprite2D = cs[1]
			var local := centre - piece.position - piece.offset
			var img := piece.texture.get_image()
			if Rect2(Vector2.ZERO, img.get_size()).has_point(local) and img.get_pixelv(Vector2i(local)).a > 0.5:
				base = maxf(base, piece.position.y)
		if base < 0.0:
			sg.z_index = 2 # over the night glow (a card hung in a lit arch)
			continue
		var at: Vector2 = sg.position
		var holder := Node2D.new()
		holder.position = Vector2(0, base)
		actors.add_child(holder)
		sg.reparent(holder, false)
		sg.position = at - holder.position
		sg.set_meta("section_position", at)


## Where a sign sits in section pixels (signs lifted onto a piece keep theirs as meta).
static func sign_origin(sg: PaintedSign) -> Vector2:
	return sg.get_meta("section_position", sg.position)


## The readable sign whose reading spot is nearest the player's feet within READ_RANGE, or null.
func sign_in_reach() -> PaintedSign:
	var best: PaintedSign = null
	var best_d := READ_RANGE
	for sg in signs:
		if sg.read_at == null or not sg.visible:
			continue
		var d := player.position.distance_to(sign_origin(sg) + (sg.read_at as Vector2))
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
	walkable = BitMap.new()
	walkable.create(size)
	for poly in outlines:
		var box := Rect2i(Vector2i(poly[0]), Vector2i.ZERO)
		for q in poly:
			box = box.expand(Vector2i(q))
		var corners := PackedVector2Array([Vector2(box.position), Vector2(box.end.x, box.position.y),
			Vector2(box.end), Vector2(box.position.x, box.end.y)])
		var is_rect := poly.size() == 4
		for q in poly:
			is_rect = is_rect and corners.has(q)
		# outline corners are pixel centres, inclusive, as the validator draws them
		var cells := Rect2i(box.position, box.size + Vector2i.ONE).intersection(Rect2i(Vector2i.ZERO, size))
		if is_rect:
			walkable.set_bit_rect(cells, true)
			continue
		for y in range(cells.position.y, cells.end.y):
			for x in range(cells.position.x, cells.end.x):
				if Geometry2D.is_point_in_polygon(Vector2(x, y), poly):
					walkable.set_bit(x, y, true)


## The section's placed props: ground props stand in depth order with the people, at their base
## (the bottom centre of the art); overhead props hang above everyone.
func _props() -> void:
	var boxes := {}
	for pr in registry.section_props(section_id):
		var tex := registry.pack_texture(pr["_pack"], str(pr["image"]))
		if tex == null:
			continue
		var key := str(pr["_pack"]) + ":" + str(pr["image"])
		if not boxes.has(key):
			boxes[key] = tex.get_image().get_used_rect()
		var box: Rect2i = boxes[key]
		var overhead := str(pr.get("layer", "ground")) == "overhead"
		var s := _sprite(tex, 20 if overhead else 0, self if overhead else actors)
		s.flip_h = bool(pr.get("flip", false))
		var cx := box.position.x + box.size.x / 2.0
		if s.flip_h:
			cx = tex.get_width() - cx
		s.position = Vector2(pr["at"][0], pr["at"][1])
		s.offset = Vector2(-floorf(cx), -(box.position.y + box.size.y))
		s.name = "prop_" + str(pr["id"])
		_light(s, {})
		props.append(s)
		_cover(s, INF if overhead else s.position.y)


func _layer(sc: Dictionary, key: String, z: int, parent: Node) -> Sprite2D:
	if not sc.has(key):
		return null
	var s := _sprite(registry.pack_texture(sc["_pack"], str(sc[key])), z, parent)
	s.position = _origin(sc)
	return s


## Gives a painted sprite the dusk and night shader. Layers of a screen (painting, cutouts,
## overhead: all screen sized, at the screen origin) share the screen's material, which flattens
## painted light against the blurred painting; anything else (`sc` empty) is only graded.
func _light(s: Sprite2D, sc: Dictionary) -> void:
	if s == null:
		return
	var key := str(sc.get("id", ""))
	if not _light_mats.has(key):
		var m := ShaderMaterial.new()
		m.shader = LIGHT_SHADER
		if not sc.is_empty():
			var tex := registry.pack_texture(sc["_pack"], str(sc["image"]))
			if tex != null:
				m.set_shader_parameter("soft", soft_copy(tex.get_image()))
				m.set_shader_parameter("has_soft", true)
				m.set_shader_parameter("soft_size", Vector2(tex.get_size()))
			var normal: Texture2D = registry.pack_texture(sc["_pack"], str(sc["normal"])) if sc.has("normal") else null
			if normal != null:
				m.shader = NORMAL_SHADER
				m.set_shader_parameter("normal_tex", normal)
		_light_mats[key] = m
	s.material = _light_mats[key]


## The painting blurred: alpha premultiplied, halved SOFT_HALVINGS times (each a 2x2 average),
## drawn back up with linear filtering in the shader.
static func soft_copy(img: Image) -> ImageTexture:
	var im := img.duplicate() as Image
	if im.is_compressed():
		im.decompress()
	im.convert(Image.FORMAT_RGBA8)
	im.premultiply_alpha()
	for i in SOFT_HALVINGS:
		im.resize(maxi(1, im.get_width() / 2), maxi(1, im.get_height() / 2), Image.INTERPOLATE_BILINEAR)
	return ImageTexture.create_from_image(im)


## Whether `section` is a room (a screen tagged "interior": cafe, grocery, church, test store).
static func is_interior(reg: ContentRegistry, section: String) -> bool:
	return has_tag(reg, section, "interior")


static func has_tag(reg: ContentRegistry, section: String, tag: String) -> bool:
	for sc in reg.section_screens(section):
		if tag in sc.get("tags", []):
			return true
	return false


## The grade for darkness `d`: day to dusk over the first half, dusk to night over the second.
static func grade_at(d: float) -> Dictionary:
	var a: Dictionary = GRADES["day"] if d < 0.5 else GRADES["dusk"]
	var b: Dictionary = GRADES["dusk"] if d < 0.5 else GRADES["night"]
	var t := smoothstep(0.0, 1.0, d * 2.0 if d < 0.5 else d * 2.0 - 1.0)
	var g := {}
	for k in a:
		g[k] = lerpf(a[k], b[k], t) if a[k] is float else (a[k] as Color).lerp(b[k], t)
	return g


## The grade in a room for darkness `d`: day to lamp-lit evening.
static func grade_indoor(d: float) -> Dictionary:
	var a: Dictionary = GRADES["day"]
	var b: Dictionary = GRADES["indoor_night"]
	var t := smoothstep(0.0, 1.0, d)
	var g := {}
	for k in a:
		g[k] = lerpf(a[k], b[k], t) if a[k] is float else (a[k] as Color).lerp(b[k], t)
	return g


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


## The night layer (D-073, docs/night-light-standard.md): lit windows and lamps drawn over the
## painting but under people, and warm lights that brighten the ground and walls around them.
func _night() -> void:
	var add := CanvasItemMaterial.new()
	add.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	# a lit sign is light itself: lamps must not light it again
	add.light_mode = CanvasItemMaterial.LIGHT_MODE_UNSHADED
	for sc in screens:
		var tex_all := registry.pack_texture(sc["_pack"], str(sc["night_glow"])) if sc.has("night_glow") else null
		if tex_all == null:
			continue
		# A window belongs to the piece it is painted on (the front-most one there). It is drawn on that
		# piece, clipped to its shape, so it sorts with it (over someone behind the house, under someone
		# in front) and fades with it: no windows left hanging in the air when a house turns see-through.
		# `owner` holds, for each pixel, which piece that is: 0 the painting, else its place in `pieces`.
		var pieces: Array = _cutout_sprites.filter(func(cs: Array) -> bool:
			# a closed shop's door is drawn over its lit doorway: no light on it
			return cs[0] == str(sc["id"]) and (cs[1] as Sprite2D).texture != null \
				and not _closed_cutouts.any(func(c: Array) -> bool: return c[0] == cs[1]))
		var order := range(pieces.size())
		order.sort_custom(func(a: int, b: int) -> bool:
			return a < b if pieces[a][2] == pieces[b][2] else pieces[a][2] < pieces[b][2])
		var whole := Rect2i(Vector2i.ZERO, Vector2i(tex_all.get_size()))
		var owner_img := Image.create_empty(whole.size.x, whole.size.y, false, Image.FORMAT_R8)
		var paint := owner_img.duplicate() as Image
		for i in order:
			var shape: Image = (pieces[i][1] as Sprite2D).texture.get_image()
			if shape.is_compressed():
				shape.decompress()
			paint.fill(Color(float(i + 1) / 255.0, 0, 0))
			owner_img.blit_rect_mask(paint, shape, whole, Vector2i.ZERO)
		var mat := ShaderMaterial.new()
		mat.shader = GLOW_SHADER
		mat.set_shader_parameter("owner", ImageTexture.create_from_image(owner_img))
		_glow_mats.append(mat)
		var g := _sprite(tex_all, 1, self)
		g.position = _origin(sc)
		_glow_on(g, mat, 0)
		for i in pieces.size():
			var piece: Sprite2D = pieces[i][1]
			piece.clip_children = CanvasItem.CLIP_CHILDREN_AND_DRAW
			var on_piece := _sprite(tex_all, 0, piece)
			on_piece.position = Vector2(0, -float(pieces[i][2]))
			_glow_on(on_piece, mat, i + 1)
	for piece in _night_cutouts:
		piece.material = add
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
			light.color = LAMP_COLOUR
			light.position = _origin(sc) + Vector2(l["at"][0], l["at"][1])
			# how high the lamp hangs, for screens lit by shape (a normal layer); 0 keeps the flat pool
			light.height = float(l.get("height", 0))
			light.set_meta("strength", float(l.get("strength", 1.0)))
			light.set_meta("flicker", bool(l.get("flicker", false)))
			light.set_meta("piece", _fading_piece_at(light.position))
			add_child(light)
			_lights.append(light)


## A sprite of the glow layer showing only what belongs to piece `number` (night_glow.gdshader reads
## the number from the red of self_modulate, and how far the piece has faded from its alpha).
func _glow_on(s: Sprite2D, mat: ShaderMaterial, number: int) -> void:
	s.material = mat
	s.self_modulate = Color(float(number) / 255.0, 1, 1, 1)
	_glows.append(s)


## The front-most see-through piece whose art covers a point (section pixels), or null.
func _fading_piece_at(at: Vector2) -> Sprite2D:
	var found: Sprite2D = null
	var front := -INF
	for fc in _fade_cutouts:
		var img: Image = fc[1]
		var px := Vector2i(at - fc[2])
		if Rect2i(Vector2i.ZERO, img.get_size()).has_point(px) and img.get_pixelv(px).a > 0.5 and float(fc[3]) > front:
			front = float(fc[3])
			found = fc[0]
	return found


func _process(delta: float) -> void:
	live(delta)
	var held := reading != null or travelling or first_look != null or talk.is_open() or menu.visible \
		or (flag_sheet != null and flag_sheet.is_open)
	_walk(player, Vector2.ZERO if held else PlayerController.read_input(), delta)
	_fade_behind(delta)
	_update_ghost(delta)
	var person := not held and not talk.in_reach().is_empty()
	var ready := person or (not held and sign_in_reach() != null)
	if ready != touch.talk_ready or person != touch.type_ready:
		touch.talk_ready = ready
		touch.type_ready = person
		touch.queue_redraw()
	if not travelling and first_look == null:
		_update_hours()
		var e := exit_underfoot()
		if not e.is_empty():
			if exit_open(e, clock):
				take_exit(e)
			else:
				# Closed: show its sign up close once, then wait for the feet to leave.
				armed = false
				if reading == null and e.get("sign") != null:
					reading = e["sign"]
					readable.show_view(reading.readable_view(registry))
					touch.release_all()
					touch.set_active(false)
	_measure(delta)


## Eases each fade_behind cutout toward see-through while the player is behind it, back to solid after.
func _fade_behind(delta: float) -> void:
	for fc in _fade_cutouts:
		var piece: Sprite2D = fc[0]
		var want := BEHIND_ALPHA if hides(fc[1], player.position - fc[2], fc[3]) else 1.0
		piece.modulate.a = move_toward(piece.modulate.a, want, BEHIND_FADE_RATE * delta)
		# its lit windows go out first: glass is so bright it would hang in the air by itself
		for g in piece.get_children():
			if g in _glows:
				g.self_modulate.a = inverse_lerp(BEHIND_ALPHA, 1.0, piece.modulate.a)


## True when someone with feet at [param feet] (screen px) is behind the cutout and its art covers
## them: feet above the base line, and the art opaque at the feet, waist or head.
static func hides(img: Image, feet: Vector2, base: float) -> bool:
	if img == null or feet.y >= base:
		return false
	for dy in [-2, -20, -40]:
		for dx in [-6, 0, 6]:
			var px := Vector2i(int(feet.x) + dx, int(feet.y) + dy)
			if px.x >= 0 and px.y >= 0 and px.x < img.get_width() and px.y < img.get_height() \
					and img.get_pixelv(px).a > 0.5:
				return true
	return false


func _add_ghost() -> void:
	ghost = _sprite(player.sprite.texture, 0, player.sprite)
	ghost.name = "Ghost"
	ghost.z_as_relative = false
	ghost.z_index = 21  # over the overhead layer (20)
	ghost.hframes = player.sprite.hframes
	ghost.vframes = player.sprite.vframes
	var mat := ShaderMaterial.new()
	mat.shader = GHOST_SHADER
	ghost.material = mat
	ghost.visible = false


## Remembers a sprite that can stand in front of the player.
func _cover(s: Sprite2D, base: float) -> void:
	if s == null or s.texture == null:
		return
	var img := s.texture.get_image().duplicate() as Image  # it may be the texture's own copy
	if img.is_compressed():
		img.decompress()
	if s.flip_h:
		img.flip_x()
	img.resize(maxi(1, img.get_width() / GHOST_CELL), maxi(1, img.get_height() / GHOST_CELL), Image.INTERPOLATE_NEAREST)
	var shape := BitMap.new()
	shape.create_from_image_alpha(img, 0.5)
	_covers.append([s, shape, s.position + s.offset, base])


## The share (0 to 1) of someone with feet at [param feet] that things in front of them cover.
func covered(feet: Vector2) -> float:
	var near: Array = _covers.filter(func(c: Array) -> bool: return feet.y < c[3] and (c[0] as Sprite2D).visible)
	var hit := 0
	var all := 0
	for dy in range(-44, 0, 8):
		for dx in [-8, 0, 8]:
			all += 1
			for c in near:
				var cell := Vector2i(((feet + Vector2(dx, dy) - c[2]) / GHOST_CELL).floor())
				if Rect2i(Vector2i.ZERO, (c[1] as BitMap).get_size()).has_point(cell) and (c[1] as BitMap).get_bitv(cell):
					hit += 1
					break
	return float(hit) / all


## Eases the faint player in while something hides them, and out after.
func _update_ghost(delta: float) -> void:
	var want := GHOST_ALPHA if covered(player.position) >= GHOST_COVERED else 0.0
	ghost_show = move_toward(ghost_show, want, BEHIND_FADE_RATE * delta)
	(ghost.material as ShaderMaterial).set_shader_parameter("show", ghost_show)
	ghost.visible = ghost_show > 0.0
	ghost.frame = player.sprite.frame
	ghost.offset = player.sprite.offset
	ghost.flip_h = player.sprite.flip_h


## Everything that happens without the player: the time of day and the villagers' rounds.
func live(delta: float) -> void:
	clock += delta
	dark = darkness(clock)
	var gr := grade_indoor(dark) if indoors else grade_at(dark)
	_tint.color = gr["colour"]
	var rs := RenderingServer
	rs.global_shader_parameter_set("light_flatten", gr["flatten"])
	rs.global_shader_parameter_set("light_saturation", gr["sat"])
	rs.global_shader_parameter_set("light_colour", _v3(gr["colour"]))
	rs.global_shader_parameter_set("light_gamma", gr["gamma"])
	rs.global_shader_parameter_set("light_lift", _v3(gr["lift"]))
	rs.global_shader_parameter_set("light_tint", _v3(gr["colour"]))
	var on := smoothstep(0.35, 0.8, dark)
	# The glow layer is light itself (unshaded, not darkened by the CanvasModulate): it keeps its own
	# colours and only fades in and out with the dark.
	for m in _glow_mats:
		m.set_shader_parameter("on", on)
	for g in _glows:
		g.visible = on > 0.01
	for g in _night_cutouts:
		g.self_modulate = Color(1, 1, 1, on)
		g.visible = on > 0.01
	for sun in _daylight:
		sun.self_modulate.a = 1.0 - dark
	for l in _lights:
		# electric light is steady; only candle flames move, slowly and a little
		var sway := 1.0
		if l.get_meta("flicker"):
			sway += 0.05 * sin(clock * 2.3 + l.position.x) + 0.03 * sin(clock * 5.1 + l.position.y)
		# a lamp on a house that turns see-through dims with it, or its pool would lie on bare grass
		var piece: Sprite2D = l.get_meta("piece") if l.has_meta("piece") else null
		var seen := 1.0 if piece == null else inverse_lerp(BEHIND_ALPHA, 1.0, piece.modulate.a)
		l.energy = float(l.get_meta("strength")) * on * sway * seen
		l.enabled = l.energy > 0.01
	var part := str(phase_at(clock)[0])
	for w in walkers:
		if w["phase"] != part and (talk == null or talk.partner.is_empty() or talk.partner["who"] != w["who"]):
			_switch_routine(w, part)
		if not _meet(w, delta):
			_round(w, delta)
		_tick_speech(w, delta)


static func _v3(c: Color) -> Vector3:
	return Vector3(c.r, c.g, c.b)


func loop_s() -> float:
	return float(day.get("day_s", 110.0))


## Name of the part of the day at `t` seconds, and how far through it (0 to 1).
func phase_at(t: float) -> Array:
	var h := fmod(t, loop_s()) / loop_s()
	var name := "day"
	var from := 0.0
	var to := 1.0
	var phases: Array = day.get("phases", [])
	for i in phases.size():
		if h >= float(phases[i]["at"]):
			name = str(phases[i]["name"])
			from = float(phases[i]["at"])
			to = float(phases[i + 1]["at"]) if i + 1 < phases.size() else 1.0
	return [name, (h - from) / maxf(to - from, 0.0001)]


## 0 by day, rising through dusk to 1 at night, falling through dawn.
func darkness(t: float) -> float:
	var p := phase_at(t)
	match p[0]:
		"dusk":
			return p[1]
		"night":
			return 1.0
		"dawn":
			return 1.0 - p[1]
	return 0.0


## A person from the crowd data, standing at their start, with the routine for the part of the day.
func _add_walker(d: Dictionary) -> void:
	var at := _point(d["start"])
	var tint := Color(str(d.get("tint", "#ffffff")))
	var who := _person(registry, str(d.get("sprite", "")), at, tint)
	who.scale = Vector2.ONE * float(d.get("scale", 1.0))
	var part := str(phase_at(clock)[0])
	var steps: Array = routine_for(d, part)
	var w := {"id": str(d["id"]), "who": who, "speed": float(d.get("speed", 50.0)), "steps": steps, "i": 0,
		"wait": 0.0, "to": null, "entry": d, "phase": part}
	# Start part way through the first wait, so people do not all set off together.
	if str(steps[0][0]) in ["wait", "work"]:
		w["wait"] = float(steps[0][1]) * rng.randf()
		w["i"] = 1 % steps.size()
	walkers.append(w)


## The steps a person follows in part of the day `part`: their own list for it, else the list of the
## latest earlier part they have one for (`day` at the latest), so a person without a `night` list
## keeps doing what they did at dusk (D-057; the grey-box village behaves the same).
func routine_for(d: Dictionary, part: String) -> Array:
	var routine: Dictionary = d["routine"]
	var order: Array = ["day"]
	for ph in day.get("phases", []):
		order.append(str(ph["name"]))
	var k := order.rfind(part)
	while k > 0 and not routine.has(order[k]):
		k -= 1
	return routine.get(order[maxi(k, 0)], routine["day"])


## The part of the day changed: start that part's list from the top, a moment apart, from wherever
## the person is. Someone indoors comes out when their new list moves them (or goes on waiting
## inside when it starts with `enter`).
func _switch_routine(w: Dictionary, part: String) -> void:
	w["phase"] = part
	var steps := routine_for(w["entry"], part)
	if steps == w["steps"]:
		return
	w["steps"] = steps
	w["i"] = 0
	w["to"] = null
	w["wait"] = rng.randf_range(0.0, SWITCH_STAGGER_S)


## The way from `a` to `b` as points to walk to in turn: straight when the line is open ground,
## otherwise round buildings and solids on a coarse grid (D-072), so someone sent home mid-walk
## when the part of the day changes does not slide along a wall. No way found: straight.
func route(a: Vector2, b: Vector2) -> PackedVector2Array:
	if clear_line(a, b):
		return PackedVector2Array([b])
	if _nav == null:
		_build_nav()
	var ca := _nav_cell(a)
	var cb := _nav_cell(b)
	if ca.x < 0 or cb.x < 0:
		return PackedVector2Array([b])
	var cells := _nav.get_id_path(ca, cb)
	if cells.is_empty():
		return PackedVector2Array([b])
	# Keep only the cells where the path turns, then skip every corner a straight line can cut.
	var half := Vector2.ONE * NAV_CELL * 0.5
	var pts: Array[Vector2] = [a]
	for k in cells.size():
		var turn := k == 0 or k == cells.size() - 1 or cells[k] - cells[k - 1] != cells[k + 1] - cells[k]
		if turn:
			pts.append(Vector2(cells[k]) * NAV_CELL + half)
	pts.append(b)
	var out := PackedVector2Array()
	var i := 0
	while i < pts.size() - 1:
		var j := pts.size() - 1
		while j > i + 1 and not _grid_clear(pts[i], pts[j]):
			j -= 1
		out.append(pts[j])
		i = j
	return out


## Like clear_line, read from the way-finding grid (cheap enough to test many corners).
func _grid_clear(a: Vector2, b: Vector2) -> bool:
	var n := maxi(1, ceili(a.distance_to(b) / 2.0))
	for k in n + 1:
		var c := Vector2i((a.lerp(b, float(k) / n) / NAV_CELL).floor())
		if not _nav.is_in_boundsv(c) or _nav.is_point_solid(c):
			if k > 0 and k < n:
				return false
	return true


## Someone pushing against an edge without moving looks for a new way from where they stand; if
## they are still held after a few seconds they give up on that step.
func _unstick(w: Dictionary, held: bool, delta: float) -> void:
	w["stuck"] = float(w.get("stuck", 0.0)) + delta if held else 0.0
	if w["stuck"] > STUCK_GIVE_UP_S:
		w["to"] = null
		w["stuck"] = 0.0
		_next(w)
	elif w["stuck"] > STUCK_REROUTE_S and not w.get("rerouted", false):
		w["legs"] = route((w["who"] as Node2D).position, w["to"])
		w["rerouted"] = true
	elif w["stuck"] == 0.0:
		w["rerouted"] = false


## Every point every 2 px along a to b is open ground outside the solids.
func clear_line(a: Vector2, b: Vector2) -> bool:
	var n := maxi(1, ceili(a.distance_to(b) / 2.0))
	for k in n + 1:
		var p := a.lerp(b, float(k) / n)
		if not on_ground(p) or _in_solid(p):
			return false
	return true


func _in_solid(p: Vector2) -> bool:
	for r: Rect2 in solids:
		if r.grow(NAV_SOLID_PAD).has_point(p):
			return true
	return false


func _build_nav() -> void:
	_nav = AStarGrid2D.new()
	_nav.region = Rect2i(0, 0, ceili(size.x / float(NAV_CELL)), ceili(size.y / float(NAV_CELL)))
	_nav.cell_size = Vector2.ONE * NAV_CELL
	_nav.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	_nav.update()
	# A cell is open only when its corners and centre are all open ground, so a path never runs
	# through a gap narrower than a cell (people would snag there).
	var probes: Array[Vector2] = [Vector2(0.5, 0.5), Vector2(NAV_CELL - 0.5, 0.5), Vector2(0.5, NAV_CELL - 0.5),
		Vector2(NAV_CELL - 0.5, NAV_CELL - 0.5), Vector2.ONE * NAV_CELL * 0.5]
	for cy in _nav.region.size.y:
		for cx in _nav.region.size.x:
			for q in probes:
				if not on_ground(Vector2(cx, cy) * NAV_CELL + q):
					_nav.set_point_solid(Vector2i(cx, cy))
					break
	for solid: Rect2 in solids:
		var r := solid.grow(NAV_SOLID_PAD)
		var c0 := Vector2i(floori(r.position.x / NAV_CELL), floori(r.position.y / NAV_CELL))
		var c1 := Vector2i(ceili(r.end.x / NAV_CELL), ceili(r.end.y / NAV_CELL)) - Vector2i.ONE
		_nav.fill_solid_region(Rect2i(c0, c1 - c0 + Vector2i.ONE).intersection(_nav.region))


## The open grid cell at p, or the nearest open one within a few cells; (-1, -1) if none.
func _nav_cell(p: Vector2) -> Vector2i:
	var c := Vector2i(floori(p.x / NAV_CELL), floori(p.y / NAV_CELL))
	for r in 6:
		for dy in range(-r, r + 1):
			for dx in range(-r, r + 1):
				var q := c + Vector2i(dx, dy)
				if _nav.is_in_boundsv(q) and not _nav.is_point_solid(q):
					return q
	return Vector2i(-1, -1)


## A section point, or one point of a named place at random.
func _point(where) -> Vector2:
	if where is Array:
		return Vector2(where[0], where[1])
	var list: Array = crowd.get("places", {}).get(str(where), [])
	if list.is_empty():
		return Vector2.ZERO
	var p: Array = list[rng.randi_range(0, list.size() - 1)]
	return Vector2(p[0], p[1])


## Lets the player talk to a crowd person whose entry has a dialogue that can start.
func make_talkable(w: Dictionary) -> bool:
	w["talks"] = talk.add_person(str(w["id"]), w["who"], w["entry"])
	return w["talks"]


## A talkable person waits for the player who comes near: they stop, turn and greet. True while
## their routine is held. A walker goes on after MEET_WAIT_S, so nobody is pinned for good; someone
## standing keeps looking at the player, and turns back when the player leaves.
func _meet(w: Dictionary, delta: float) -> bool:
	if not w.get("talks", false):
		return false
	w["greet_in"] = maxf(0.0, float(w.get("greet_in", 0.0)) - delta)
	var who: PlayerController = w["who"]
	if talk.is_open():
		if talk.partner.get("who") == who:
			w["meet"] = AFTER_TALK_S
			w["speech_left"] = 0.0  # the greeting has done its job
		return false
	var far := who.position.distance_to(player.position)
	var near := maxf(NOTICE_PX, float(w["entry"].get("reach", 0.0)) + NOTICE_PAST_REACH)
	if not w.has("meet"):
		if first_look != null or not who.visible or far > near:
			return false
		w["meet"] = MEET_WAIT_S
		w["faced"] = who.facing
		if w["greet_in"] <= 0.0 and w["entry"].has("greet"):
			w["greet_in"] = GREET_AGAIN_S
			say(w, str(w["entry"]["greet"]))
	elif not who.visible or far > near + NOTICE_LEAVE_PX:
		if w["wait"] > 0.0:
			who.facing = str(w["faced"])
			who.step(Vector2.ZERO, delta)
		w.erase("meet")
		return false
	w["meet"] = maxf(0.0, float(w["meet"]) - delta)
	if w["meet"] <= 0.0 and w["wait"] <= 0.0:
		return false
	who.step(Vector2.ZERO, delta)
	who.face_toward(player.position)
	return w["meet"] > 0.0


## One person's routine: go walks straight there (sliding along edges), wait and work stand
## still, look turns. The list loops.
func _round(w: Dictionary, delta: float) -> void:
	var who: PlayerController = w["who"]
	if talk != null and not talk.partner.is_empty() and talk.partner["who"] == who:
		who.step(Vector2.ZERO, delta)
		return
	if w["wait"] > 0.0:
		w["wait"] -= delta
		who.step(Vector2.ZERO, delta)
		return
	if w.get("indoors", false):
		w["indoors"] = false
		who.visible = true
	var steps: Array = w["steps"]
	var op: Array = steps[w["i"]]
	match str(op[0]):
		"go":
			if w["to"] == null:
				w["to"] = _point(op[1])
				w["legs"] = route(who.position, w["to"])
			var legs: PackedVector2Array = w["legs"]
			var reach := maxf(1.5, float(w["speed"]) * delta)
			while legs.size() > 1 and who.position.distance_to(legs[0]) < reach:
				legs.remove_at(0)
			w["legs"] = legs
			var to: Vector2 = legs[0] if not legs.is_empty() else w["to"]
			if who.position.distance_to(w["to"]) < 2.0 or float(w["speed"]) <= 0.0:
				w["to"] = null
				w["stuck"] = 0.0
				_next(w)
				return
			who.walk_speed = w["speed"]
			var was := who.position
			_walk(who, (to - who.position).normalized(), delta)
			_unstick(w, was.distance_to(who.position) < float(w["speed"]) * delta * 0.2, delta)
			return
		"wait", "work":
			w["wait"] = float(op[1]) * rng.randf_range(VARY.x, VARY.y)
		"look":
			if PlayerController.DIR_VECTORS.has(str(op[1])):
				who.facing = str(op[1])
				who._apply_frame()
		"say":
			say(w, str(op[1]))
		"enter":
			w["indoors"] = true
			who.visible = false
			w["wait"] = float(op[1]) * rng.randf_range(VARY.x, VARY.y)
	who.step(Vector2.ZERO, delta)
	_next(w)


## A line said aloud above the speaker's head, when the player is near enough to hear it.
func say(w: Dictionary, key: String) -> void:
	var who: Node2D = w["who"]
	if not who.visible or who.position.distance_to(player.position) > HEAR_PX:
		return
	if w.get("speech") != null:
		(w["speech"] as Label).queue_free()
	var l := Label.new()
	l.add_theme_font_override("font", load("res://assets/fonts/departure_mono/DepartureMono-Regular.otf"))
	l.add_theme_font_size_override("font_size", 11)
	l.add_theme_color_override("font_color", Color("#f8ebc5"))
	l.add_theme_color_override("font_outline_color", Color("#191d27"))
	l.add_theme_constant_override("outline_size", 4)
	l.z_index = 60
	l.text = registry.text(key)
	add_child(l)
	w["speech"] = l
	w["speech_left"] = 2.2 + l.text.length() * 0.05


func _tick_speech(w: Dictionary, delta: float) -> void:
	var l = w.get("speech")
	if l == null:
		return
	w["speech_left"] -= delta
	var who: Node2D = w["who"]
	if w["speech_left"] <= 0.0 or not who.visible:
		(l as Label).queue_free()
		w["speech"] = null
		return
	var width: float = (l as Label).get_minimum_size().x
	(l as Label).position = (who.position + Vector2(-width / 2.0, -74.0)).round()


func _next(w: Dictionary) -> void:
	w["i"] = (int(w["i"]) + 1) % (w["steps"] as Array).size()


## Moves `who` and keeps the feet on open ground: inside the outline, out of pots and posts, and
## (for the player) out of other people. Pushing against an edge slides along it.
func _walk(who: PlayerController, input: Vector2, delta: float) -> void:
	if who == player:
		stairs.before_step(who, base_speed, input, delta)
	who.step(input, delta)
	var p := keep_out(who.position)
	if who == player:
		for w in walkers:
			if (w["who"] as Node2D).visible:
				p = _round_person(p, (w["who"] as Node2D).position)
		p = keep_out(p)
	who.position = p
	if who == player:
		var surface := stairs.after_step(who, input)
		if surface != "" and audio != null:
			audio.play_footstep(surface)


func on_ground(p: Vector2) -> bool:
	var x := floori(p.x)
	var y := floori(p.y)
	return x >= 0 and y >= 0 and x < size.x and y < size.y and walkable.get_bit(x, y)


## The nearest place feet may stand: on open ground, pushed sideways out of any solid. Out of the
## nearest side that is open ground and not inside another solid, so stacked solids (a counter drawn in steps)
## hold as one and nobody slips along the line where two of them touch.
func keep_out(p: Vector2) -> Vector2:
	if not on_ground(p):
		p = nearest_ground(p)
	for r: Rect2 in solids:
		if r.has_point(p):
			p = _push_out(p, r)
	return p


func _push_out(p: Vector2, r: Rect2) -> Vector2:
	var ways: Array[Vector2] = [Vector2(r.position.x - 0.5, p.y), Vector2(r.end.x + 0.5, p.y),
		Vector2(p.x, r.position.y - 0.5), Vector2(p.x, r.end.y + 0.5)]
	var best := Vector2.INF
	var near := Vector2.INF
	for q in ways:
		if p.distance_squared_to(q) < p.distance_squared_to(near):
			near = q
		if p.distance_squared_to(q) < p.distance_squared_to(best) and on_ground(q) and not _touches_solid(q):
			best = q
	return best if best != Vector2.INF else near


func _touches_solid(p: Vector2) -> bool:
	for r: Rect2 in solids:
		if r.has_point(p):
			return true
	return false


func _round_person(p: Vector2, q: Vector2) -> Vector2:
	var v := p - q
	var d := Vector2(v.x / PERSON.x, v.y / PERSON.y).length()
	if d >= 1.0:
		return p
	if d < 0.001:
		return q + Vector2(0, PERSON.y)
	return q + v / d


## The nearest walkable pixel centre, searched in growing squares round p (feet only ever step a
## few pixels off the outline); far off, the nearest point on any outline edge.
func nearest_ground(p: Vector2) -> Vector2:
	var cx := floori(p.x)
	var cy := floori(p.y)
	for r in range(1, NEAR_SEARCH + 1):
		var best_d := INF
		var best := Vector2.ZERO
		for i in range(-r, r + 1):
			for q in [Vector2i(cx + i, cy - r), Vector2i(cx + i, cy + r), Vector2i(cx - r, cy + i), Vector2i(cx + r, cy + i)]:
				if q.x >= 0 and q.y >= 0 and q.x < size.x and q.y < size.y and walkable.get_bit(q.x, q.y):
					var c := Vector2(q) + Vector2(0.5, 0.5)
					var d := c.distance_squared_to(p)
					if d < best_d:
						best_d = d
						best = c
		if best_d < INF:
			return best
	return _nearest_edge(p)


func _nearest_edge(p: Vector2) -> Vector2:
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


## Where the player is, for a playtest flag: IDs and numbers only (no dialogue text).
func flag_context() -> Dictionary:
	var at := player.position
	var screen := ""
	for sc in screens:
		var o := _origin(sc)
		if Rect2(o, Vector2(sc["size"][0], sc["size"][1])).has_point(at):
			screen = str(sc["id"])
			break
	var h := hour_at(clock)
	var ctx := {
		"build": PlaytestFlags.build_version(),
		"section": section_id,
		"screen": screen,
		"position": "%d, %d" % [roundi(at.x), roundi(at.y)],
		"facing": player.facing,
		"game_time": "%02d:%02d" % [int(h), int(fmod(h, 1.0) * 60.0)],
		"day_part": str(phase_at(clock)[0]),
		"indoors": indoors,
		"fps_low": low_fps,
		"device": "%s, %s %s" % [OS.get_model_name(), OS.get_name(), OS.get_version()],
		"view": "%dx%d" % [int(get_viewport_rect().size.x), int(get_viewport_rect().size.y)],
	}
	if talk.is_open():
		ctx["talking_to"] = str(talk.partner.get("id", ""))
		ctx["dialogue_node"] = str(talk.runner.view.get("node", ""))
	if reading != null:
		ctx["reading_sign"] = reading.id
	return ctx


## The menu button opens the grey-box village.
## Menu rows in the painted village: sound, text and language settings only.
static func menu_items() -> Array:
	var items: Array = ["music", "sfx", "large_text", "menus_spanish"]
	if TesterLanguage.available():
		items.append(PauseMenu.TESTER_ITEM)
	if PlaytestFlags.enabled():
		items.append_array(["tester_setup", "tester_invite"])
	items.append("close")
	return items


func open_menu() -> void:
	if menu.visible or talk.is_open() or travelling:
		return
	if reading != null:
		close_reading()
	touch.release_all()
	touch.set_active(false)
	menu.items = menu_items()
	invite_note = ""
	_refresh_menu()
	menu.open()


func close_menu() -> void:
	menu.close()
	touch.set_active(true)


func _refresh_menu() -> void:
	var yes := func(k: String) -> String: return TesterLanguage.ui("sí") if talk.settings.get_flag(k) else TesterLanguage.ui("no")
	menu.labels = {
		"music": TesterLanguage.ui("Música: %d%%") % roundi(audio.volumes.get("music", 0) * 100),
		"sfx": TesterLanguage.ui("Efectos: %d%%") % roundi(audio.volumes.get("sfx", 0) * 100),
		"large_text": TesterLanguage.ui("Letra grande: %s") % yes.call("large_text"),
		"menus_spanish": TesterLanguage.menu_language_label(),
		PauseMenu.TESTER_ITEM: TesterLanguage.menu_label(),
		"tester_setup": "Tester setup (code and name)",
		"tester_invite": invite_note if invite_note != "" else "Copy setup code for another phone",
		"close": TesterLanguage.ui("Volver"),
	}
	menu.info = "%s\nHerencia %s" % [ScreenMetrics.report(), PlaytestFlags.build_version()]
	menu.queue_redraw()


func _on_menu(id: String) -> void:
	match id:
		"music", "sfx":
			audio.cycle_volume(id)
		"large_text", "menus_spanish", PauseMenu.TESTER_ITEM:
			talk.settings.set_flag(id, not talk.settings.get_flag(id))
			_apply_settings()
		"tester_setup":
			close_menu()
			flag_sheet.open_setup()
			return
		"tester_invite":
			var text := flag_sheet.invite()
			if text != "":
				DisplayServer.clipboard_set(text)
			invite_note = "Copied: paste it in a text message" if text != "" else "Do Tester setup on this phone first"
		"close":
			close_menu()
			return
	_refresh_menu()


func _apply_settings() -> void:
	var s: UiSettings = talk.settings
	TesterLanguage.english = s.get_flag("tester_english") and TesterLanguage.available()
	TesterLanguage.menus_spanish = s.get_flag("menus_spanish")
	talk.panel.set_large_text(s.get_flag("large_text"))
	touch.queue_redraw()


## E or the talk button: talk to the person in reach (spoken replies), else read the sign in
## reach. The "Escribir" button (`typing`) starts the conversation with the keyboard instead.
func interact(typing: bool = false) -> void:
	if talk.is_open():
		return
	if reading == null and talk.start(typing):
		touch.release_all()
		touch.set_active(false)
		return
	toggle_reading()


## Ends the conversation and gives the field controls back.
func end_talk() -> void:
	talk.end()
	touch.set_active(true)


## While a sign is open it takes every key and touch: Esc closes it, T switches language.
## While a conversation is open: Esc ends it, F1 hints, F2 English, Tab chooses from a list,
## F3 / F4 hear the line again (normal / slow), F5 (hold) records a spoken reply;
## other keys and touches go to the panel.
func _input(event: InputEvent) -> void:
	if flag_sheet != null and not travelling:
		var used := false
		if event is InputEventScreenTouch or event is InputEventScreenDrag:
			used = flag_sheet.handle_touch(event)
		elif event is InputEventKey:
			used = flag_sheet.handle_key(event)
			# while the sheet is open, keys go to its note field, not the world
			used = used or (flag_sheet.is_open and not flag_sheet.note.has_focus())
		if used:
			get_viewport().set_input_as_handled()
			return
		if flag_sheet.is_open:
			return
	if menu != null and menu.visible:
		if event is InputEventKey:
			menu.handle_key(event)
			get_viewport().set_input_as_handled()
		elif event is InputEventScreenTouch or event is InputEventScreenDrag:
			menu.handle_touch(event)
			get_viewport().set_input_as_handled()
		return
	if talk != null and talk.is_open():
		if event is InputEventKey and event.pressed and not event.echo:
			match event.physical_keycode:
				KEY_ESCAPE:
					end_talk()
					get_viewport().set_input_as_handled()
				KEY_F1:
					talk.toggle_hints()
					get_viewport().set_input_as_handled()
				KEY_F2:
					if talk.toggle_english():
						get_viewport().set_input_as_handled()
				KEY_TAB:
					if talk.choose_instead():
						get_viewport().set_input_as_handled()
				KEY_F3, KEY_F4:
					talk.replay(event.physical_keycode == KEY_F4)
					get_viewport().set_input_as_handled()
				KEY_F5:
					talk.talk_down()
					get_viewport().set_input_as_handled()
		elif event is InputEventKey and not event.pressed and event.physical_keycode == KEY_F5:
			talk.talk_up()
			get_viewport().set_input_as_handled()
		return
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
	if talk.is_open():
		var used := false
		if event is InputEventScreenTouch or event is InputEventScreenDrag:
			used = talk.panel.handle_touch(event)
		elif event is InputEventKey and event.pressed:
			used = talk.panel.handle_key(event)
		if used:
			get_viewport().set_input_as_handled()
		if not talk.is_open():
			touch.set_active(true)
		return
	if event is InputEventScreenTouch or event is InputEventScreenDrag:
		touch.handle_touch(event)
	elif event is InputEventKey and event.pressed and not event.echo and event.physical_keycode in [KEY_E, KEY_ENTER, KEY_KP_ENTER, KEY_SPACE]:
		interact()
	elif event is InputEventKey and event.pressed and not event.echo and event.physical_keycode in [KEY_ESCAPE, KEY_TAB]:
		open_menu()
