## Testing village movement sandbox (noncanonical, development only).
## Walk the protagonist around a placeholder map with collision, the bounded pixel camera and
## conversation framing. Controls: arrows or WASD move, E frames a conversation with the
## nearest NPC, F2 toggles camera smoothing, F3 toggles the debug overlay, 1/2/3 set the
## window to 1x/2x/3x, Esc quits.
extends Node2D

const PLAYER_SPRITE := "coreart.spr.protagonist"
const TALK_RANGE := 64.0
const LAYOUT := [
	"########################################",
	"#...................#..................#",
	"#...................#..................#",
	"#...................#...........#####..#",
	"#....T..............#...........#......#",
	"#...................#...........#......#",
	"#...........T.......#...........#......#",
	"#...................#...........#......#",
	"#...................O..............T...#",
	"#.,,,,,,,,,,,,,,,,,.#..................#",
	"#...P.....,....T....#..................#",
	"#.....N...,.........#..................#",
	"#.........,.........#...###########....#",
	"#.........,.........#..................#",
	"#.......TT,.........#...###########....#",
	"#.........,.........#..................#",
	"#.........,.........#......N...........#",
	"#.........,.........#..................#",
	"#.........,...................T........#",
	"#.........,.........#..................#",
	"#...................#.....T............#",
	"#...................#..................#",
	"#...................#..................#",
	"#...................#..................#",
	"#...................#..................#",
	"########################################",
]

## Extra content roots, mainly for tests. Empty uses ContentRegistry.default_roots().
var content_roots: PackedStringArray = []
var registry: ContentRegistry
var builder: GridMapBuilder
var player: PlayerController
var npcs: Array[PlayerController] = []
var camera: PixelCamera2D
var hud: Label
var panel: ColorRect
var _notice := ""
var _notice_until := 0


func _ready() -> void:
	PlayerController.ensure_input_actions()
	registry = ContentRegistry.new()
	registry.load_roots(content_roots if not content_roots.is_empty() else ContentRegistry.default_roots())
	print(registry.summary())
	var def := registry.get_sprite_or_placeholder(PLAYER_SPRITE)
	if def.is_placeholder:
		push_warning("%s not loaded; using the placeholder sheet. Check out herencia-content beside this repo." % PLAYER_SPRITE)
	var movement := Tuning.load_section("movement")

	builder = GridMapBuilder.new()
	add_child(builder.build(PackedStringArray(LAYOUT)))

	player = PlayerController.new()
	player.name = "Player"
	player.setup(def, movement)
	player.position = builder.player_start
	builder.objects.add_child(player)

	for i in builder.npc_spots.size():
		var npc := PlayerController.new()
		npc.name = "Npc%d" % i
		npc.setup(def, movement)
		npc.controllable = false
		npc.collision_layer = 2
		npc.collision_mask = 0
		npc.position = builder.npc_spots[i]
		builder.objects.add_child(npc)
		npcs.append(npc)

	camera = PixelCamera2D.new()
	camera.name = "Camera"
	camera.target = player
	camera.bounds = builder.bounds()
	camera.process_priority = 10  # after the player moves this frame
	add_child(camera)
	camera.make_current()
	camera.snap_now()

	var ui := CanvasLayer.new()
	ui.layer = 10
	add_child(ui)
	panel = ColorRect.new()
	panel.color = Color("#2c323e")
	panel.position = Vector2(0, camera.panel_top)
	panel.size = Vector2(640, 360 - camera.panel_top)
	panel.visible = false
	ui.add_child(panel)

	var dbg := CanvasLayer.new()
	dbg.layer = 100
	add_child(dbg)
	hud = Label.new()
	hud.position = Vector2(4, 2)
	hud.add_theme_font_size_override("font_size", 8)
	hud.add_theme_color_override("font_color", Color("#f8ebc5"))
	hud.add_theme_color_override("font_outline_color", Color("#191d27"))
	hud.add_theme_constant_override("outline_size", 2)
	dbg.add_child(hud)


func _process(_delta: float) -> void:
	if hud.visible:
		var src := "placeholder" if player.sprite_def.is_placeholder else registry.pack_of(PLAYER_SPRITE)
		hud.text = "%s [%s]  pos %d,%d  %s col %d  smooth %s  %d fps\nArrows/WASD move  E talk  F2 smooth  F3 hide  1/2/3 scale" % [
			PLAYER_SPRITE, src, roundi(player.position.x), roundi(player.position.y), player.facing,
			player.current_column(), "on" if camera.smoothing_speed > 0 else "off", Engine.get_frames_per_second()]
		if Time.get_ticks_msec() < _notice_until:
			hud.text += "\n" + _notice


func _unhandled_input(event: InputEvent) -> void:
	if not (event is InputEventKey and event.pressed and not event.echo):
		return
	match event.physical_keycode:
		KEY_E:
			toggle_conversation()
		KEY_F2:
			camera.smoothing_speed = 0.0 if camera.smoothing_speed > 0 else 8.0
		KEY_F3:
			hud.visible = not hud.visible
		KEY_1, KEY_2, KEY_3:
			set_window_scale(event.physical_keycode - KEY_0)
		KEY_KP_1, KEY_KP_2, KEY_KP_3:
			set_window_scale(event.physical_keycode - KEY_KP_0)
		KEY_ESCAPE:
			get_tree().quit()


## Sets the window to 640x360 times `factor`. Returns false when the game runs inside the
## editor's Game tab, which owns the window size (Godot 4.4+ embeds the game by default).
func set_window_scale(factor: int) -> bool:
	if Engine.is_embedded_in_editor():
		_notice = "Scale keys need a separate window: in the Game tab, turn off Embed Game on Next Play, then press F5 again."
		_notice_until = Time.get_ticks_msec() + 6000
		return false
	var w := get_window()
	if w.mode != Window.MODE_WINDOWED:
		w.mode = Window.MODE_WINDOWED
	w.size = Vector2i(640, 360) * factor
	w.move_to_center()
	_notice = "Window %dx (%dx%d)" % [factor, w.size.x, w.size.y]
	_notice_until = Time.get_ticks_msec() + 2000
	return true


## Frames the player and the nearest NPC in range, or releases the framing.
func toggle_conversation() -> Dictionary:
	if camera.is_holding():
		camera.end_conversation()
		panel.visible = false
		player.controllable = true
		return {}
	var nearest: PlayerController = null
	for n in npcs:
		if n.position.distance_to(player.position) <= TALK_RANGE and (nearest == null
				or n.position.distance_to(player.position) < nearest.position.distance_to(player.position)):
			nearest = n
	if nearest == null:
		return {}
	var r := camera.begin_conversation([player, nearest])
	if not r["fits"]:
		# Dialogue callers must never open the panel without full visibility (AC-ART-12).
		camera.end_conversation()
		return r
	player.controllable = false
	player.step(Vector2.ZERO, 0.0)
	panel.visible = true
	return r
