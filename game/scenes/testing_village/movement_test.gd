## Testing village sandbox (noncanonical, development only).
## Walk the protagonist around a placeholder map and talk to the Pueblo de Pruebas cast:
## E near a character frames the conversation (docs/framing.md) and plays its dialogue
## through DialogueRunner and DialoguePanel. Typed replies are matched to authored intents.
## The two test creatures start encounters (EncounterRunner) in the same panel.
## Controls: arrows or WASD move, E talks and continues, Up/Down pick a reply, Enter says a
## typed reply, Esc leaves a conversation (or quits), F1 toggles hints, F4 resets the
## village state, F2 toggles camera smoothing, F3 toggles the debug overlay, 1/2/3 set the
## window to 1x/2x/3x.
extends Node2D

const PLAYER_SPRITE := "coreart.spr.protagonist"
const TALK_RANGE := 64.0
## Who stands where. Map placement has no content schema yet (characters carry no position),
## so the sandbox scene owns it. Letters match LAYOUT. Tint tells placeholder sheets apart
## until the characters have sprites.
const CAST := {
	"V": {"character": "pdp.chr.vendedora", "dialogue": "pdp.dlg.tienda", "tint": Color("#ffc8b4"), "facing": "down"},
	"C": {"character": "pdp.chr.vecino", "dialogue": "pdp.dlg.vecino", "tint": Color("#b4c8ff"), "facing": "left"},
	"G": {"character": "pdp.chr.guia", "dialogue": "pdp.dlg.guia", "tint": Color("#fff0a0"), "facing": "down"},
	"A": {"character": "pdp.chr.criatura_a", "encounter": "pdp.enc.puente", "tint": Color("#c8a0ff"), "facing": "down"},
	"B": {"character": "pdp.chr.criatura_b", "encounter": "pdp.enc.claro", "tint": Color("#a0ffc8"), "facing": "left"},
}
const LAYOUT := [
	"########################################",
	"#...................#..................#",
	"#...................#..................#",
	"#...................#...........#####..#",
	"#....T..............#...........#......#",
	"#.............G.....#...........#......#",
	"#...........T.......#.....A.....#......#",
	"#...................#...........#......#",
	"#...................O..............T...#",
	"#.,,,,,,,,,,,,,,,,,.#..................#",
	"#...P.....,....T....#..................#",
	"#.....V...,.........#..................#",
	"#.........,.........#...###########....#",
	"#.........,.........#..................#",
	"#.......TT,.........#...###########....#",
	"#.........,.........#..................#",
	"#.........,.........#......C...........#",
	"#.........,.........#..................#",
	"#.........,...................T........#",
	"#.........,.........#..................#",
	"#...................#.....T...B........#",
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
## npc node -> CAST entry
var cast_of: Dictionary = {}
var camera: PixelCamera2D
var hud: Label
var panel: DialoguePanel
var state: GameState
var runner: DialogueRunner
var encounter_runner: EncounterRunner
## The runner the panel is showing: `runner` or `encounter_runner`.
var active: RefCounted
var talking_to: PlayerController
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
	add_child(builder.build(PackedStringArray(LAYOUT), "".join(CAST.keys())))
	state = GameState.new(registry)
	runner = DialogueRunner.new(registry, state)
	encounter_runner = EncounterRunner.new(registry, state, runner.matcher)

	player = PlayerController.new()
	player.name = "Player"
	player.setup(def, movement)
	player.position = builder.player_start
	builder.objects.add_child(player)

	for letter in CAST:
		if not builder.spots.has(letter):
			continue
		var entry: Dictionary = CAST[letter]
		var cdef: Dictionary = registry.characters.get(entry["character"], {})
		var npc := PlayerController.new()
		npc.name = str(entry["character"]).get_slice(".", 2).capitalize()
		npc.setup(registry.get_sprite_or_placeholder(str(cdef.get("sprite", ""))), movement)
		npc.sprite.modulate = entry["tint"]
		npc.controllable = false
		npc.collision_layer = 2
		npc.collision_mask = 0
		npc.position = builder.spots[letter]
		npc.facing = entry["facing"]
		npc.step(Vector2.ZERO, 0.0)
		builder.objects.add_child(npc)
		npcs.append(npc)
		cast_of[npc] = entry
		if cdef.is_empty():
			push_warning("%s not loaded; its spot stays silent." % entry["character"])

	camera = PixelCamera2D.new()
	camera.name = "Camera"
	camera.target = player
	camera.bounds = builder.bounds()
	camera.process_priority = 10  # after the player moves this frame
	camera.panel_top = DialoguePanel.PANEL.position.y
	add_child(camera)
	camera.make_current()
	camera.snap_now()

	var ui := CanvasLayer.new()
	ui.layer = 10
	add_child(ui)
	panel = DialoguePanel.new()
	panel.advanced.connect(func(): _show(active.advance()))
	panel.chosen.connect(func(i: int): _show(active.choose(i)))
	panel.submitted.connect(func(t: String): _show(active.submit(t)))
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
		hud.text += "\nE talk  F1 hints %s  F4 reset  coins %d  pan %s  last reply: %s  puente %s  claro %s" % [
			"on" if panel.hints_enabled else "off", int(state.counters.get("pdp.ctr.coins", 0)),
			state.quest_status("pdp.qst.pan"), _match_summary(),
			state.encounter_outcomes.get("pdp.enc.puente", "-"), state.encounter_outcomes.get("pdp.enc.claro", "-")]
		if Time.get_ticks_msec() < _notice_until:
			hud.text += "\n" + _notice


func _match_summary() -> String:
	var m: Dictionary = active.last_match if active != null else runner.last_match
	if m.is_empty():
		return "-"
	return str(m["intent"]) if m["result"] == "intent" else str(m["result"])


## Esc and F1 work even while the reply field has focus, so they are read before the GUI.
func _input(event: InputEvent) -> void:
	if not (event is InputEventKey and event.pressed and not event.echo) or not panel.is_open():
		return
	match event.physical_keycode:
		KEY_ESCAPE:
			end_conversation()
			get_viewport().set_input_as_handled()
		KEY_F1:
			panel.hints_enabled = not panel.hints_enabled
			panel.queue_redraw()
			get_viewport().set_input_as_handled()


func _unhandled_input(event: InputEvent) -> void:
	if not (event is InputEventKey and event.pressed):
		return
	if panel.is_open():
		if panel.handle_key(event):
			get_viewport().set_input_as_handled()
		return
	if event.echo:
		return
	match event.physical_keycode:
		KEY_E:
			toggle_conversation()
		KEY_F2:
			camera.smoothing_speed = 0.0 if camera.smoothing_speed > 0 else 8.0
		KEY_F3:
			hud.visible = not hud.visible
		KEY_F1:
			panel.hints_enabled = not panel.hints_enabled
			_set_notice("Hints %s" % ("on" if panel.hints_enabled else "off"), 2000)
		KEY_F4:
			state.reset()
			_set_notice("Village state reset (%s namespace)" % state.save_namespace, 2000)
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


func _set_notice(text: String, ms: int) -> void:
	_notice = text
	_notice_until = Time.get_ticks_msec() + ms


## Opens a conversation with the nearest cast member in range, or closes the open one.
## Returns the framing result ({} when nobody is in range). The panel opens only when both
## frames fit above it (AC-ART-12) and the character has a dialogue that can start.
func toggle_conversation() -> Dictionary:
	if panel.is_open() or camera.is_holding():
		end_conversation()
		return {}
	var nearest: PlayerController = null
	for n in npcs:
		if n.position.distance_to(player.position) <= TALK_RANGE and (nearest == null
				or n.position.distance_to(player.position) < nearest.position.distance_to(player.position)):
			nearest = n
	if nearest == null:
		return {}
	var entry: Dictionary = cast_of.get(nearest, {})
	var dialogue_id := str(entry.get("dialogue", ""))
	var encounter_id := str(entry.get("encounter", ""))
	if not (runner.can_start(dialogue_id) or encounter_runner.can_start(encounter_id)):
		return {}
	var r := camera.begin_conversation([player, nearest])
	if not r["fits"]:
		camera.end_conversation()
		return r
	player.controllable = false
	player.step(Vector2.ZERO, 0.0)
	player.face_toward(nearest.global_position)
	nearest.face_toward(player.global_position)
	talking_to = nearest
	if runner.can_start(dialogue_id):
		active = runner
		_show(runner.start(dialogue_id))
	else:
		active = encounter_runner
		_show(encounter_runner.start(encounter_id))
	return r


## Shows a view from the active runner. A dialogue `encounter` node hands over to the
## EncounterRunner; when the encounter ends the dialogue resumes after that node.
func _show(v: Dictionary) -> void:
	if v.get("kind") == "encounter":
		active = encounter_runner
		v = encounter_runner.start(str(v["encounter"]))
	if v.get("kind") == "end" and active == encounter_runner and runner.view.get("kind") == "encounter":
		active = runner
		v = runner.resume()
	if not panel.show_view(v):
		end_conversation()


func end_conversation() -> void:
	if encounter_runner.is_active():
		encounter_runner.abort()
	if runner.is_active():
		runner.abort()
	panel.close()
	camera.end_conversation()
	player.controllable = true
	if talking_to != null:
		var entry: Dictionary = cast_of.get(talking_to, {})
		talking_to.facing = entry.get("facing", "down")
		talking_to.step(Vector2.ZERO, 0.0)
		talking_to = null
