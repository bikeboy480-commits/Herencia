## Testing village sandbox (noncanonical, development only).
## Walk the protagonist around the testing village map (pack tileset) and talk to the Pueblo de Pruebas cast:
## E near a character frames the conversation (docs/framing.md) and plays its dialogue
## through DialogueRunner and DialoguePanel. Typed replies are matched to authored intents.
## The two test creatures start encounters (EncounterRunner) in the same panel.
## Controls: arrows or WASD move, E talks and continues, Up/Down pick a reply, Enter says a
## typed reply, Esc leaves a conversation (or quits), F1 toggles hints, G opens the Field
## Guide, F4 resets the village state, F2 toggles camera smoothing, F3 toggles the debug overlay, 1/2/3 set the
## window to 1x/2x/3x. M and N step the music and SFX volume, J steps through the music cues.
## Sound: AudioDirector plays placeholder cues from config/audio.json (D-020).
## Touch (phones; D-022): floating stick on the left, "Hablar" button, tap a character to
## talk, tap the panel to read and reply, menu button top right, Android back leaves a
## conversation or opens the menu. Tab opens the menu on desktop.
extends Node2D

const PLAYER_SPRITE := "coreart.spr.protagonist"
const TALK_RANGE := 64.0
## Area ID for the music (contexts.areas in config/audio.json). Save files use MAP_ID.
const AREA_ID := "testing_village"
## Walk sheet columns where a foot lands (art contract: step A and step B).
const STEP_COLUMNS := [1, 2]
## The map this scene plays (Pueblo de Pruebas map content, T-11d). Characters, their
## dialogue or encounter, and the player's start come from it.
const MAP_ID := "pdp.map.village"
## Tints that tell placeholder sheets apart when a character's sprite is missing (real
## sprites draw untinted), by placement order.
const PLACEHOLDER_TINTS := [Color("#ffc8b4"), Color("#b4c8ff"), Color("#fff0a0"), Color("#c8a0ff"), Color("#a0ffc8")]

## Art review (D-027): creature sprites no character uses (in practice, a sealed art pack in
## the art review build) walk loops starting at these tiles, east of the river. In other
## builds there are none and nothing is placed.
const REVIEW_TILES := [Vector2i(23, 13), Vector2i(28, 13), Vector2i(33, 13)]
## Start tiles of the loops that the village pack's unused villager sprites walk.
const VILLAGER_TILES := [Vector2i(7, 4), Vector2i(13, 11), Vector2i(13, 18)]

## Save slot the menu uses. The sandbox has one slot in its own namespace (D-023).
const SAVE_SLOT := "1"
## Canonical saves (D-042, Matt 2026-12-07): three manual slots plus an autosave slot.
const CANONICAL_SLOTS := ["1", "2", "3"]
const AUTOSAVE_SLOT := "auto"
## How close the player's feet must be to an object's cells to inspect it (pixels).
const INSPECT_RANGE := 40.0

## Extra content roots, mainly for tests. Empty uses ContentRegistry.default_roots().
var content_roots: PackedStringArray = []
## Interface settings file. Empty: defaults only, nothing saved (tests and captures).
var settings_path := UiSettings.PATH
var registry: ContentRegistry
var builder: GridMapBuilder
var map_def: Dictionary = {}
var player: PlayerController
var npcs: Array[PlayerController] = []
## Art review walkers and walking villagers (not talkable).
var review_walkers: Array[PatrolWalker] = []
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
var audio: AudioDirector
var _last_step_index := -1
var _last_coins := 0
var _enc_sounded := false
## Music of the dialogue in progress, to return to after an encounter it hands over to.
var _dialogue_music := ""
var _notice := ""
var _notice_until := 0
var settings: UiSettings
var saves: SaveSystem
var learner: LearnerModel
var guide: FieldGuide
var world: WorldCycle
var guide_screen: FieldGuideScreen
## Saves folder. Tests point it at a temp folder.
var saves_root := SaveSystem.ROOT
var touch: TouchControls
var menu: PauseMenu
## Map the player is on and its built node (exits and travel replace them, D-032).
var map_id := MAP_ID
## The map a new game starts on (grey-box scenes set their own).
var start_map := MAP_ID
var map_node: Node2D
var movement_tuning: Dictionary = {}
var _exit_armed := false
## Inspectable map objects (D-037): marker node at the object's base cell -> object entry.
var map_objects: Array[Node2D] = []
var object_of: Dictionary = {}
## marker -> {node: Node2D or null, body: StaticBody2D or null, cells: Array[Vector2i], detail: tile id}
var object_parts: Dictionary = {}
## The object being inspected, or null.
var inspecting: Node2D
## Scene triggers (D-038): "<map>.<trigger>" -> false while a repeating trigger waits for its
## conditions to fail before it can fire again.
var _trigger_armed: Dictionary = {}
var _last_cell := Vector2i(-1, -1)
## Staging (D-039): actions run instantly (tests and captures) instead of animating.
var staging_instant := false
var staging := false
var readable: ReadableView
var fade: ColorRect
## Manual save slots the menu offers and whether the autosave slot is written (D-042).
## Canonical: three slots plus autosave; the sandbox keeps its single slot.
var save_slots: PackedStringArray = [SAVE_SLOT]
var autosave_enabled := false
## "" (main menu), "save" or "load": the menu is listing slots.
var _menu_mode := ""
var _encounter_finished := false
## The next trigger check counts as an arrival (after a load or reset).
var _arrived_pending := false


func _ready() -> void:
	PlayerController.ensure_input_actions()
	settings = UiSettings.new().load_file(settings_path)
	registry = ContentRegistry.new()
	registry.load_roots(content_roots if not content_roots.is_empty() else ContentRegistry.default_roots())
	print(registry.summary())
	var def := registry.get_sprite_or_placeholder(PLAYER_SPRITE)
	if def.is_placeholder:
		push_warning("%s not loaded; using the placeholder sheet. Check out herencia-content beside this repo." % PLAYER_SPRITE)
	var movement := Tuning.load_section("movement")
	movement_tuning = movement
	state = GameState.new(registry)
	runner = DialogueRunner.new(registry, state)
	encounter_runner = EncounterRunner.new(registry, state, runner.matcher)
	saves = SaveSystem.new(state)
	saves.root = saves_root
	FirstLook.register(saves)
	learner = LearnerModel.new(registry, Tuning.load_section("learner"))
	learner.clock = func() -> float: return saves.play_time_s
	state.learner = learner
	saves.register_system(LearnerModel.SYSTEM_ID, learner.to_dict, learner.load_dict)
	guide = FieldGuide.new(registry, state)
	world = WorldCycle.new(state, Tuning.load_section("day"), Tuning.load_section("dream"), Tuning.load_section("reentry"))
	state.world = world
	saves.register_system(WorldCycle.SYSTEM_ID, world.to_dict, world.load_dict)
	saves.register_system(FieldGuide.SYSTEM_ID, guide.to_dict, guide.load_dict)
	audio = AudioDirector.new()
	add_child(audio)
	audio.set_area(AREA_ID)

	player = PlayerController.new()
	player.name = "Player"
	player.setup(def, movement)
	_build_area(start_map, "")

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
	panel.advanced.connect(func():
		audio.play_sfx("sfx.ui.confirm")
		_show(active.advance()))
	panel.chosen.connect(func(i: int):
		audio.play_sfx("sfx.ui.confirm")
		_show(active.choose(i)))
	panel.submitted.connect(_on_submitted)
	panel.page_turned.connect(func(): audio.play_sfx("sfx.ui.cursor"))
	panel.cursor_moved.connect(func(): audio.play_sfx("sfx.ui.cursor"))
	panel.typed.connect(func(ch: String): audio.play_typing(ch))
	panel.exit_requested.connect(end_conversation)
	panel.menu_requested.connect(choose_instead)
	panel.hints_toggled.connect(func(on: bool): settings.set_flag("hints", on))
	panel.english_toggled.connect(func(on: bool): settings.set_flag("english_help", on))
	touch = TouchControls.new()
	touch.interact_pressed.connect(func(): toggle_conversation())
	touch.menu_pressed.connect(open_menu)
	touch.world_tapped.connect(_on_world_tapped)
	ui.add_child(touch)
	fade = ColorRect.new()
	fade.name = "Fade"
	fade.color = Color(0, 0, 0, 0)
	fade.size = Vector2(ScreenMetrics.MAX_WIDTH, 360)
	fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	ui.add_child(fade)
	ui.add_child(panel)
	readable = ReadableView.new()
	readable.advanced.connect(func():
		audio.play_sfx("sfx.ui.confirm")
		readable.close()
		_show(active.advance()))
	ui.add_child(readable)
	menu = PauseMenu.new()
	menu.activated.connect(_on_menu)
	var menu_layer := CanvasLayer.new()
	menu_layer.layer = 20
	add_child(menu_layer)
	menu_layer.add_child(menu)
	guide_screen = FieldGuideScreen.new(guide)
	guide_screen.closed.connect(func():
		audio.play_sfx("sfx.ui.cancel")
		_sync_touch())
	menu_layer.add_child(guide_screen)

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
	if state.save_namespace == "canonical":
		save_slots = PackedStringArray(CANONICAL_SLOTS)
		autosave_enabled = true
	apply_settings()
	run_triggers(true)


## Builds map `id` (T-11d content) with the player at spawn `spawn` (or the map's start) and
## its placements. Replaces the current map. The village gets the art review walkers.
func _build_area(id: String, spawn: String) -> void:
	if map_node != null:
		builder.objects.remove_child(player)
		map_node.queue_free()
		remove_child(map_node)
	npcs.clear()
	cast_of.clear()
	review_walkers.clear()
	map_objects.clear()
	object_of.clear()
	object_parts.clear()
	inspecting = null
	_trigger_armed.clear()
	_last_cell = Vector2i(-1, -1)
	_exit_armed = false
	map_id = id
	builder = GridMapBuilder.new()
	map_def = registry.maps.get(id, {})
	if map_def.is_empty():
		push_warning("%s not loaded; the area is empty." % id)
		map_def = {"terrain": ["#####", "#...#", "#####"], "spawns": [{"id": "inicio", "cell": [2, 1]}], "start": "inicio"}
	var ts := registry.get_tileset(str(map_def.get("tileset", "")))
	if ts == null and map_def.has("tileset"):
		push_warning("%s not loaded; using placeholder terrain." % map_def["tileset"])
	map_node = builder.build_map(map_def, ts)
	add_child(map_node)
	move_child(map_node, 0)
	player.position = builder.spawns.get(spawn, builder.player_start)
	builder.objects.add_child(player)
	var movement := movement_tuning
	var placements: Array = map_def.get("placements", [])
	for i in placements.size():
		var entry: Dictionary = placements[i].duplicate()
		entry["facing"] = str(entry.get("facing", "down"))
		var cdef: Dictionary = registry.characters.get(entry["character"], {})
		var npc := PlayerController.new()
		npc.name = str(entry["id"]).capitalize()
		npc.setup(registry.get_sprite_or_placeholder(str(cdef.get("sprite", ""))), movement)
		if npc.sprite_def.is_placeholder:
			npc.sprite.modulate = PLACEHOLDER_TINTS[i % PLACEHOLDER_TINTS.size()]
		npc.controllable = false
		npc.collision_layer = 2
		npc.collision_mask = 0
		npc.position = builder.placement_cells[entry["id"]]
		npc.facing = entry["facing"]
		npc.step(Vector2.ZERO, 0.0)
		builder.objects.add_child(npc)
		npcs.append(npc)
		cast_of[npc] = entry
		if cdef.is_empty():
			push_warning("%s not loaded; its spot stays silent." % entry["character"])
	_build_objects()
	refresh_placements()
	if id == MAP_ID:
		_place_review_sprites(movement)
	if camera != null:
		camera.bounds = builder.bounds()
		camera.snap_now()


## Realm of a map: "waking" (default) or "dream".
func realm_of(id: String) -> String:
	return str(registry.maps.get(id, {}).get("realm", WorldCycle.WAKING))


## Moves the player to spawn `spawn` of map `to` (exits, travel, sleep, wake, end of story).
func travel(to: String, spawn: String) -> bool:
	if not registry.maps.has(to):
		push_warning("travel: %s not loaded" % to)
		return false
	_build_area(to, spawn)
	audio.play_sfx("sfx.ui.confirm")
	autosave()
	run_triggers(true)
	return true


## A map change content asked for, taken after a conversation or encounter ends.
func take_pending_travel() -> bool:
	var t := state.take_travel()
	if t.is_empty():
		return false
	return travel(str(t.get("map", "")), str(t.get("spawn", "")))


## The exit under the player's feet whose conditions hold, or {}. Exits only lead to maps of
## the same realm (the validator checks it; this guards old saves and test content).
func exit_here() -> Dictionary:
	var c := builder.cell_of(player.position)
	for e in map_def.get("exits", []):
		var size: Array = e.get("size", [1, 1])
		var r := Rect2i(Vector2i(int(e["cell"][0]), int(e["cell"][1])), Vector2i(int(size[0]), int(size[1])))
		if r.has_point(c) and state.check(e.get("conditions")) and realm_of(str(e.get("to"))) == realm_of(map_id):
			return e
	return {}


## The exit under the player's feet whose conditions fail and that has a `closed_dialogue`
## (a known closed route, D-037), or {}.
func closed_exit_here() -> Dictionary:
	var c := builder.cell_of(player.position)
	for e in map_def.get("exits", []):
		var size: Array = e.get("size", [1, 1])
		var r := Rect2i(Vector2i(int(e["cell"][0]), int(e["cell"][1])), Vector2i(int(size[0]), int(size[1])))
		if r.has_point(c) and e.has("closed_dialogue") and not state.check(e.get("conditions")):
			return e
	return {}


func _busy() -> bool:
	return not player.controllable or panel.is_open() or menu.visible or guide_screen.visible \
		or readable.visible or staging


func _check_exits() -> void:
	if _busy():
		return
	var e := exit_here()
	var closed := closed_exit_here() if e.is_empty() else {}
	if e.is_empty() and closed.is_empty():
		_exit_armed = true  # arriving on an exit cell does not bounce the player back
	elif _exit_armed and not e.is_empty():
		travel(str(e["to"]), str(e["spawn"]))
	elif _exit_armed:
		_exit_armed = false  # tell once per visit to the closed exit
		start_interaction(str(closed["closed_dialogue"]), "", [player])


## Applies saved interface settings to the panel, touch controls and debug overlay.
func apply_settings() -> void:
	panel.touch_mode = settings.get_flag("touch_controls") or OS.has_feature("mobile")
	panel.set_large_text(settings.get_flag("large_text"))
	panel.hints_enabled = settings.get_flag("hints")
	panel.english_help = settings.get_flag("english_help")
	panel.set_no_autocorrect(settings.get_flag("no_autocorrect"))
	panel.queue_redraw()
	touch.show_controls = settings.get_flag("touch_controls")
	touch.safe = ScreenMetrics.safe_view_rect()
	touch.queue_redraw()
	hud.visible = settings.get_flag("debug")
	TesterLanguage.english = settings.get_flag("tester_english") and TesterLanguage.available()
	TesterLanguage.menus_spanish = settings.get_flag("menus_spanish")
	panel.input.placeholder_text = TesterLanguage.ui("Escribe en español...")


func _process(delta: float) -> void:
	saves.play_time_s += delta
	_footsteps()
	_check_exits()
	_check_step_triggers()
	var safe := ScreenMetrics.safe_view_rect()
	if safe != touch.safe:
		touch.safe = safe
		touch.queue_redraw()
	_sync_touch()
	var in_range := nearest_in_range() != null or nearest_object() != null
	if in_range != touch.talk_ready:
		touch.talk_ready = in_range
		touch.queue_redraw()
	var coins := int(state.counters.get("pdp.ctr.coins", 0))
	if coins > _last_coins:
		audio.play_sfx("sfx.coin")
	_last_coins = coins
	if hud.visible:
		var src := "placeholder" if player.sprite_def.is_placeholder else registry.pack_of(PLAYER_SPRITE)
		hud.text = "%s [%s]  pos %d,%d  %s col %d  smooth %s  %d fps\nArrows/WASD move  E talk  F2 smooth  F3 hide  1/2/3 scale" % [
			PLAYER_SPRITE, src, roundi(player.position.x), roundi(player.position.y), player.facing,
			player.current_column(), "on" if camera.smoothing_speed > 0 else "off", Engine.get_frames_per_second()]
		hud.text += "\nM music %d%%  N sfx %d%%  J cue: %s" % [roundi(audio.volumes.get("music", 0) * 100),
			roundi(audio.volumes.get("sfx", 0) * 100), audio.current_cue if audio.current_cue != "" else audio.stinger_cue]
		hud.text += "\nE talk  F1 hints %s  F4 reset  coins %d  pan %s  last reply: %s  puente %s  claro %s  learned %d" % [
			"on" if panel.hints_enabled else "off", int(state.counters.get("pdp.ctr.coins", 0)),
			state.quest_status("pdp.qst.pan"), _match_summary(),
			state.encounter_outcomes.get("pdp.enc.puente", "-"), state.encounter_outcomes.get("pdp.enc.claro", "-"), learner.count()]
		hud.text += "\n" + world.summary()
		if Time.get_ticks_msec() < _notice_until:
			hud.text += "\n" + _notice


func _match_summary() -> String:
	var m: Dictionary = active.last_match if active != null else runner.last_match
	if m.is_empty():
		return "-"
	return str(m["intent"]) if m["result"] == "intent" else str(m["result"])


## Esc and F1 work even while the reply field has focus, so they are read before the GUI.
## The menu takes keys first while it is open.
func _input(event: InputEvent) -> void:
	if readable.visible and event is InputEventKey:
		if event.pressed and event.physical_keycode == KEY_ESCAPE:
			end_conversation()
		else:
			readable.handle_key(event)
		get_viewport().set_input_as_handled()
		return
	if guide_screen.visible and (event is InputEventKey or event is InputEventMouseButton):
		if guide_screen.handle_key(event):
			get_viewport().set_input_as_handled()
		return
	if menu.visible and event is InputEventKey:
		if menu.handle_key(event):
			get_viewport().set_input_as_handled()
		return
	if not (event is InputEventKey and event.pressed and not event.echo) or not panel.is_open():
		return
	match event.physical_keycode:
		KEY_ESCAPE:
			end_conversation()
			get_viewport().set_input_as_handled()
		KEY_F1:
			panel.hints_enabled = not panel.hints_enabled
			settings.set_flag("hints", panel.hints_enabled)
			panel.queue_redraw()
			get_viewport().set_input_as_handled()
		KEY_F2:
			if panel.has_gloss():
				panel.toggle_english()
				get_viewport().set_input_as_handled()
		KEY_TAB:
			if choose_instead():
				get_viewport().set_input_as_handled()


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch or event is InputEventScreenDrag:
		if route_touch(event):
			get_viewport().set_input_as_handled()
		return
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
			settings.set_flag("debug", hud.visible)
		KEY_F1:
			panel.hints_enabled = not panel.hints_enabled
			settings.set_flag("hints", panel.hints_enabled)
			_set_notice("Hints %s" % ("on" if panel.hints_enabled else "off"), 2000)
		KEY_TAB:
			open_menu()
		KEY_G:
			open_guide()
		KEY_F4:
			state.reset()
			learner.reset()
			guide.reset()
			world.reset()
			_go_home()
			_last_coins = int(state.counters.get("pdp.ctr.coins", 0))
			_set_notice("Village state reset (%s namespace)" % state.save_namespace, 2000)
		KEY_M:
			_set_notice("Music volume %d%%" % roundi(audio.cycle_volume("music") * 100), 2000)
		KEY_N:
			_set_notice("SFX volume %d%%" % roundi(audio.cycle_volume("sfx") * 100), 2000)
		KEY_J:
			var cue := audio.jukebox_next()
			_set_notice("Music: %s" % (cue if cue != "" else "follow the scene"), 2000)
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


## Opens a conversation with the nearest cast member in range (or inspects the nearest map
## object, D-037), or closes the open one. Returns the framing result ({} when nothing is in
## range). The panel opens only when both frames fit above it (AC-ART-12) and the character
## or object has a dialogue or encounter that can start.
func toggle_conversation() -> Dictionary:
	if panel.is_open() or readable.visible or camera.is_holding():
		end_conversation()
		return {}
	var nearest := nearest_in_range()
	if nearest == null:
		var obj := nearest_object()
		if obj == null:
			return {}
		var oe: Dictionary = object_of[obj]
		var r0 := start_interaction(str(oe.get("dialogue", "")), str(oe.get("encounter", "")), [player, obj])
		if not r0.is_empty():
			inspecting = obj
		return r0
	var entry: Dictionary = cast_of.get(nearest, {})
	var r := start_interaction(str(entry.get("dialogue", "")), str(entry.get("encounter", "")), [player, nearest], nearest)
	return r


## Starts a dialogue (or, without one, an encounter) framed on `focus` (Node2D list). `npc`
## turns to face the player. Used by talking, inspecting, closed exits and scene triggers.
## Returns the framing result, or {} when neither can start.
func start_interaction(dialogue_id: String, encounter_id: String, focus: Array, npc: PlayerController = null) -> Dictionary:
	if not (runner.can_start(dialogue_id) or encounter_runner.can_start(encounter_id)):
		return {}
	var r := camera.begin_conversation(focus)
	if not r["fits"]:
		camera.end_conversation()
		return r
	player.controllable = false
	player.step(Vector2.ZERO, 0.0)
	if focus.size() > 1:
		player.face_toward((focus[1] as Node2D).global_position)
	if npc != null:
		npc.face_toward(player.global_position)
		talking_to = npc
	_encounter_finished = false
	audio.play_sfx("sfx.ui.confirm")
	if runner.can_start(dialogue_id):
		active = runner
		_dialogue_music = audio.dialogue_cue(dialogue_id)
		audio.set_override(_dialogue_music)
		_show(runner.start(dialogue_id))
	else:
		active = encounter_runner
		_show(encounter_runner.start(encounter_id))
	_sync_touch()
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
	_encounter_sounds()
	if v.get("kind") == "stage":
		panel.visible = false
		staging = true
		_play_stage.call_deferred(v.get("actions", []))
		return
	if v.get("kind") == "view":
		panel.visible = false
		readable.large_text = settings.get_flag("large_text")
		readable.show_view(v)
		_sync_touch()
		return
	if not panel.show_view(v):
		end_conversation()


func _on_submitted(text: String) -> void:
	var r: RefCounted = active
	r.hint_visible = not panel.current_hint().is_empty() or panel.english_shown()
	var v: Dictionary = r.submit(text)
	match str(r.last_match.get("result", "")):
		"intent": audio.play_sfx("sfx.answer.correct")
		"unclear": audio.play_sfx("sfx.answer.unclear")
		"": pass
		_: audio.play_sfx("sfx.answer.wrong")
	_show(v)


## Encounter music while one runs; a victory or failure stinger as soon as its outcome is
## decided, then the dialogue that handed over (or the area) gets the music back.
func _encounter_sounds() -> void:
	if encounter_runner.is_active() and encounter_runner.outcome == "" and not _enc_sounded:
		_enc_sounded = true
		audio.play_sfx("sfx.encounter.start")
		audio.set_override(audio.context_cue("encounter"))
	elif _enc_sounded and encounter_runner.outcome != "":
		_enc_sounded = false
		_encounter_finished = true
		var result: Dictionary = {}
		for oc in encounter_runner.enc.get("outcomes", []):
			if oc.get("id") == encounter_runner.outcome:
				result = oc.get("result", {})
		audio.set_override(_dialogue_music if runner.is_active() else "")
		audio.play_stinger(audio.stinger_for_result(result))


## One footstep each time the walk cycle lands on a step frame.
func _footsteps() -> void:
	var anim := player.animator
	if not anim.walking:
		_last_step_index = -1
		return
	if anim.index != _last_step_index and int(anim.sequence[anim.index]) in STEP_COLUMNS:
		audio.play_footstep(builder.surface_at(builder.cell_of(player.global_position)))
	_last_step_index = anim.index


func _sync_touch() -> void:
	touch.set_active(not panel.is_open() and not menu.visible and not guide_screen.visible and not camera.is_holding()
		and not readable.visible and not staging)


## The closest cast member within TALK_RANGE of the player, or null.
func nearest_in_range() -> PlayerController:
	var nearest: PlayerController = null
	for n in npcs:
		if n.visible and n.position.distance_to(player.position) <= TALK_RANGE and (nearest == null
				or n.position.distance_to(player.position) < nearest.position.distance_to(player.position)):
			nearest = n
	return nearest


## Touch routing: menu first, then the dialogue panel, then the field controls.
func route_touch(event: InputEvent) -> bool:
	if readable.visible:
		return readable.handle_touch(event)
	if staging:
		return true
	if guide_screen.visible:
		return guide_screen.handle_touch(event)
	if menu.visible:
		return menu.handle_touch(event)
	if panel.is_open() and panel.handle_touch(event):
		return true
	return touch.handle_touch(event)


## A tap on a character (its 48x64 frame) talks to it when it is in range.
func _on_world_tapped(pos: Vector2) -> void:
	var world := get_viewport().get_canvas_transform().affine_inverse() * pos
	for n in npcs:
		if n.visible and Rect2(n.global_position - Vector2(24, 60), Vector2(48, 64)).has_point(world):
			if n == nearest_in_range():
				toggle_conversation()
			else:
				_set_notice(TesterLanguage.ui("Acércate para hablar"), 1500)
			return
	for o in map_objects:
		if o.visible and Rect2(_object_rect(o)).has_point(world):
			if o == nearest_object():
				toggle_conversation()
			else:
				_set_notice(TesterLanguage.ui("Acércate para mirar"), 1500)
			return


func open_menu() -> void:
	if menu.visible:
		menu.close()
		return
	_menu_mode = ""
	_refresh_menu()
	menu.open()
	_sync_touch()
	audio.play_sfx("sfx.ui.confirm")


## Main pause menu rows: PauseMenu.ITEMS, plus the tester English switch in test builds.
static func main_menu_items() -> Array:
	var items: Array = PauseMenu.ITEMS.duplicate()
	if TesterLanguage.available():
		items.insert(items.find("debug") + 1, PauseMenu.TESTER_ITEM)
	return items


## Label for a save slot row: its name and whether it holds a save.
func _slot_label(slot: String) -> String:
	var name := TesterLanguage.ui("Autoguardado") if slot == AUTOSAVE_SLOT else TesterLanguage.ui("Ranura %s") % slot
	return name + ("" if saves.has_slot(slot) else TesterLanguage.ui(" (vacía)"))


func _refresh_menu() -> void:
	if _menu_mode != "":
		menu.items = []
		menu.labels = {}
		var slots: Array = Array(save_slots)
		if _menu_mode == "load" and autosave_enabled:
			slots.append(AUTOSAVE_SLOT)
		for slot in slots:
			var row := "%s_%s" % [_menu_mode, slot]
			menu.items.append(row)
			menu.labels[row] = _slot_label(slot)
		menu.items.append("back")
		menu.labels["back"] = TesterLanguage.ui("Volver")
		menu.info = TesterLanguage.ui("Guardar partida") if _menu_mode == "save" else TesterLanguage.ui("Cargar partida")
		menu.queue_redraw()
		return
	menu.items = main_menu_items()
	var yes := func(k: String) -> String: return TesterLanguage.ui("sí") if settings.get_flag(k) else TesterLanguage.ui("no")
	menu.labels = {
		"hints": TesterLanguage.ui("Pistas: %s") % yes.call("hints"),
		"large_text": TesterLanguage.ui("Letra grande: %s") % yes.call("large_text"),
		"no_autocorrect": TesterLanguage.ui("Autocorrección del teclado: %s") % (TesterLanguage.ui("no") if settings.get_flag("no_autocorrect") else TesterLanguage.ui("sí")),
		"music": TesterLanguage.ui("Música: %d%%") % roundi(audio.volumes.get("music", 0) * 100),
		"sfx": TesterLanguage.ui("Efectos: %d%%") % roundi(audio.volumes.get("sfx", 0) * 100),
		"touch_controls": TesterLanguage.ui("Controles táctiles: %s") % yes.call("touch_controls"),
		"debug": TesterLanguage.ui("Datos de prueba: %s") % yes.call("debug"),
		PauseMenu.TESTER_ITEM: TesterLanguage.menu_label(),
		"menus_spanish": TesterLanguage.menu_language_label(),
		"guide": TesterLanguage.ui("Guía de campo") + (TesterLanguage.ui(" (%d con novedades)") % guide.new_count() if guide.new_count() > 0 else ""),
		"save": TesterLanguage.ui("Guardar partida"),
		"load": TesterLanguage.ui("Cargar partida") if saves.has_slot(SAVE_SLOT) else TesterLanguage.ui("Cargar partida (vacío)"),
		"reset": TesterLanguage.ui("Reiniciar el pueblo"),
		"close": TesterLanguage.ui("Volver"),
	}
	menu.info = "%s\nHerencia %s, Pueblo de Pruebas" % [ScreenMetrics.report(),
		ProjectSettings.get_setting("application/config/version", "dev")]
	menu.queue_redraw()


func _on_menu(id: String) -> void:
	audio.play_sfx("sfx.ui.confirm")
	if id.begins_with("save_") or id.begins_with("load_"):
		var slot := id.substr(5)
		if id.begins_with("save_"):
			_set_notice(TesterLanguage.ui("Partida guardada") if save_game(slot) else TesterLanguage.ui("No se pudo guardar"), 2000)
		elif saves.has_slot(slot):
			_set_notice(TesterLanguage.ui("Partida cargada") if load_game(slot) else TesterLanguage.ui("No se pudo cargar"), 2000)
		else:
			return
		_menu_mode = ""
		menu.close()
		return
	match id:
		"back":
			_menu_mode = ""
			menu.selected = 0
			_refresh_menu()
			return
		"hints", "large_text", "touch_controls", "debug", PauseMenu.TESTER_ITEM, "menus_spanish":
			settings.set_flag(id, not settings.get_flag(id))
			apply_settings()
		"no_autocorrect":
			settings.set_flag(id, not settings.get_flag(id))
			apply_settings()
		"music", "sfx":
			audio.cycle_volume(id)
		"guide":
			open_guide()
			return
		"save":
			if save_slots.size() > 1:
				_menu_mode = "save"
				menu.selected = 0
				_refresh_menu()
				return
			_set_notice(TesterLanguage.ui("Partida guardada") if save_game() else TesterLanguage.ui("No se pudo guardar"), 2000)
			menu.close()
			return
		"load":
			if save_slots.size() > 1 or autosave_enabled:
				_menu_mode = "load"
				menu.selected = 0
				_refresh_menu()
				return
			if saves.has_slot(SAVE_SLOT):
				_set_notice(TesterLanguage.ui("Partida cargada") if load_game() else TesterLanguage.ui("No se pudo cargar"), 2000)
				menu.close()
				return
		"reset":
			end_conversation()
			state.reset()
			learner.reset()
			guide.reset()
			world.reset()
			_go_home()
			_last_coins = int(state.counters.get("pdp.ctr.coins", 0))
			_set_notice("Village state reset (%s namespace)" % state.save_namespace, 2000)
			menu.close()
			return
		"close":
			_menu_mode = ""
			menu.close()
			return
	_refresh_menu()


## Shows the characters whose placement conditions hold and hides the rest (hidden ones
## cannot be talked to and do not block). Runs after conversations, loads and resets.
## After a reset: back to the village (if elsewhere) with placements re-checked.
func _go_home() -> void:
	_arrived_pending = true
	run_triggers.call_deferred(false)
	if map_id != start_map:
		_build_area(start_map, "")
	else:
		refresh_placements()


func refresh_placements() -> void:
	for n in npcs:
		var on := state.check(cast_of[n].get("conditions"))
		n.visible = on
		n.collision_layer = 2 if on else 0
	for o in map_objects:
		var on := state.check(object_of[o].get("conditions"))
		o.visible = on
		var parts: Dictionary = object_parts[o]
		if parts["node"] != null:
			(parts["node"] as Node2D).visible = on
			if parts["node"] is CollisionObject2D:
				(parts["node"] as CollisionObject2D).collision_layer = 1 if on else 0
		if parts["body"] != null:
			(parts["body"] as StaticBody2D).collision_layer = 1 if on else 0
		if parts["detail"] != "":
			var c: Vector2i = parts["cells"][0]
			if on:
				builder.ground_detail.set_cell(c, PackTileset.SOURCE, builder.tileset.tile_coords(parts["detail"]))
			else:
				builder.ground_detail.erase_cell(c)


# --- Map objects (D-037) ----------------------------------------------------------------

## Builds the map's inspectable objects: a marker at the base cell, the optional tile and a
## solid body over the object's cells.
func _build_objects() -> void:
	for entry in map_def.get("objects", []):
		var cell := Vector2i(int(entry["cell"][0]), int(entry["cell"][1]))
		var size: Array = entry.get("size", [1, 1])
		var cells: Array[Vector2i] = []
		for y in int(size[1]):
			for x in int(size[0]):
				cells.append(cell + Vector2i(x, y))
		var marker := Node2D.new()
		marker.name = "Object_%s" % entry["id"]
		marker.position = Vector2(cell.x * GridMapBuilder.TILE + int(size[0]) * GridMapBuilder.TILE / 2.0,
			(cell.y + int(size[1])) * GridMapBuilder.TILE - 6)
		map_node.add_child(marker)
		var parts := {"node": null, "body": null, "cells": cells, "detail": ""}
		var tile := str(entry.get("tile", ""))
		if tile != "" and builder.tileset != null and builder.tileset.tiles.has(tile):
			if str(builder.tileset.tiles[tile].get("layer", "")) == "ground_detail":
				parts["detail"] = tile
			else:
				parts["node"] = builder.place_tile(tile, Vector2i(cell.x, cell.y + int(size[1]) - 1))
		elif entry.has("sprite"):
			parts["node"] = _object_sprite(entry, marker)
		if bool(entry.get("solid", false)):
			var body := StaticBody2D.new()
			body.name = "Solid"
			body.collision_layer = 1
			body.collision_mask = 0
			var cs := CollisionShape2D.new()
			var rs := RectangleShape2D.new()
			rs.size = Vector2(int(size[0]), int(size[1])) * GridMapBuilder.TILE
			cs.shape = rs
			body.position = Vector2(cell * GridMapBuilder.TILE) + rs.size / 2.0
			body.add_child(cs)
			map_node.add_child(body)
			parts["body"] = body
		map_objects.append(marker)
		object_of[marker] = entry
		object_parts[marker] = parts


## Draws a map object's pack sprite (D-054) on the y-sorted Objects layer: anchor on the bottom
## edge of the object's cells, centered, first frame of `animation` (default `idle`). The
## marker gets the sprite's frame rectangle so conversation framing keeps all of it on screen.
## An unknown sprite draws nothing (the validator reports it).
func _object_sprite(entry: Dictionary, marker: Node2D) -> Sprite2D:
	var sid := str(entry["sprite"])
	if not registry.has_sprite(sid):
		return null
	var def := registry.get_sprite(sid)
	if def == null or def.texture == null:
		return null
	var anim: Dictionary = def.animations.get(str(entry.get("animation", "idle")), {})
	var seq: Array = anim.get("sequence", [0])
	var row := int(anim.get("row", 0))
	var size: Array = entry.get("size", [1, 1])
	var spr := Sprite2D.new()
	spr.name = "ObjectSprite_%s" % entry["id"]
	spr.centered = false
	spr.texture = def.texture
	var g := def.grid()
	spr.hframes = g.x
	spr.vframes = g.y
	spr.frame_coords = Vector2i(int(seq[0]) if not seq.is_empty() else 0, row)
	spr.offset = -Vector2(def.anchor)
	spr.position = Vector2(int(entry["cell"][0]) * GridMapBuilder.TILE + int(size[0]) * GridMapBuilder.TILE / 2,
		(int(entry["cell"][1]) + int(size[1])) * GridMapBuilder.TILE)
	builder.objects.add_child(spr)
	var rel := Vector2i((spr.position - marker.position).round())
	marker.set_meta("frame_rect", Rect2i(rel - def.anchor, def.frame_size))
	return spr


## Pixel rectangle covered by an object's cells.
func _object_rect(o: Node2D) -> Rect2i:
	var entry: Dictionary = object_of[o]
	var size: Array = entry.get("size", [1, 1])
	return Rect2i(Vector2i(int(entry["cell"][0]), int(entry["cell"][1])) * GridMapBuilder.TILE,
		Vector2i(int(size[0]), int(size[1])) * GridMapBuilder.TILE)


## The closest present object (with a dialogue or encounter) whose cells are within
## INSPECT_RANGE of the player's feet, or null. Characters in range take precedence.
func nearest_object() -> Node2D:
	var best: Node2D = null
	var best_d := INF
	for o in map_objects:
		var entry: Dictionary = object_of[o]
		if not o.visible or not (entry.has("dialogue") or entry.has("encounter")):
			continue
		var r := Rect2(_object_rect(o))
		var p := player.position
		var q := Vector2(clampf(p.x, r.position.x, r.end.x), clampf(p.y, r.position.y, r.end.y))
		var d := p.distance_to(q)
		if d <= INSPECT_RANGE and d < best_d:
			best = o
			best_d = d
	return best


# --- Scene triggers (D-038) -------------------------------------------------------------

func _trigger_key(t: Dictionary) -> String:
	return "%s.%s" % [map_id, t.get("id", "")]


## True when trigger `t` may fire now: conditions hold, a `once` trigger has not started
## before, a repeating one has seen its conditions fail since it last fired, and its
## dialogue or encounter can start.
func trigger_ready(t: Dictionary) -> bool:
	var key := _trigger_key(t)
	var holds := state.check(t.get("conditions"))
	if not holds:
		_trigger_armed.erase(key)
		return false
	if bool(t.get("once", true)) and state.grants.has(key):
		return false
	if _trigger_armed.get(key, true) == false:
		return false
	return runner.can_start(str(t.get("dialogue", ""))) or encounter_runner.can_start(str(t.get("encounter", "")))


## Starts trigger `t`. A `once` trigger is recorded as started in the state's grants (saved),
## so it never plays again, even if the player leaves the scene early.
func fire_trigger(t: Dictionary) -> bool:
	var key := _trigger_key(t)
	var r := start_interaction(str(t.get("dialogue", "")), str(t.get("encounter", "")), [player])
	if not r.get("fits", false):
		return false
	if bool(t.get("once", true)):
		state.grants[key] = true
	else:
		_trigger_armed[key] = false
	return true


## Plays the first ready trigger: `enter` ones only on arrival, then `ready` ones. Returns
## true when one started. Nothing starts while the player is busy.
func run_triggers(arrived: bool) -> bool:
	if panel == null or _busy() or camera.is_holding():
		return false
	if _arrived_pending:
		arrived = true
		_arrived_pending = false
	for kind in (["enter", "ready"] if arrived else ["ready"]):
		for t in map_def.get("triggers", []):
			if str(t.get("on", "")) == kind and trigger_ready(t):
				return fire_trigger(t)
	return false


## `step` triggers fire when the player walks into their cells.
func _check_step_triggers() -> void:
	if _busy():
		return
	var c := builder.cell_of(player.position)
	if c == _last_cell:
		return
	_last_cell = c
	for t in map_def.get("triggers", []):
		if str(t.get("on", "")) != "step":
			continue
		var size: Array = t.get("size", [1, 1])
		var r := Rect2i(Vector2i(int(t["cell"][0]), int(t["cell"][1])), Vector2i(int(size[0]), int(size[1])))
		if not r.has_point(c):
			# A repeating step trigger rearms once the player is off its cells (D-044), so a
			# known hazard or wrong turn answers every time it is tried.
			if not bool(t.get("once", true)):
				_trigger_armed.erase(_trigger_key(t))
			continue
		if trigger_ready(t):
			fire_trigger(t)
			return


# --- Staging (D-039) --------------------------------------------------------------------

## The node a staging action moves: the player or a character placement on this map.
func stage_actor(who: String) -> PlayerController:
	if who == "player":
		return player
	for n in npcs:
		if str(cast_of[n].get("id", "")) == who:
			return n
	return null


## Plays staging actions in order, then continues the dialogue. With staging_instant every
## action jumps to its end state (tests).
func _play_stage(actions: Array) -> void:
	staging = true
	_sync_touch()
	for a in actions:
		if not staging:
			return  # the conversation ended meanwhile
		await _stage_action(a)
		# A fade hides the change: state set earlier in the scene (prepared props, a character
		# leaving) shows when the screen is dark, not only when the conversation ends (D-044).
		if str(a.get("do", "")) == "fade" and staging:
			refresh_placements()
	if not staging:
		return
	refresh_placements()
	staging = false
	if runner.view.get("kind") == "stage":
		_show(runner.resume())


func _stage_action(a: Dictionary) -> void:
	var what := str(a.get("do", ""))
	var actor: PlayerController = null
	if a.has("who"):
		actor = stage_actor(str(a["who"]))
		if actor == null:
			push_warning("W_STAGE_WHO %s" % a["who"])
			return
	match what:
		"face":
			actor.facing = str(a.get("facing", "down"))
			actor.step(Vector2.ZERO, 0.0)
		"place":
			actor.position = GridMapBuilder.feet_of(Vector2i(int(a["to"][0]), int(a["to"][1])))
			actor.step(Vector2.ZERO, 0.0)
		"move":
			var goal := GridMapBuilder.feet_of(Vector2i(int(a["to"][0]), int(a["to"][1])))
			var corner := Vector2(goal.x, actor.position.y)
			for leg in [corner, goal]:
				var d: Vector2 = leg - actor.position
				if d.length() < 0.5:
					continue
				actor.facing = ("right" if d.x > 0 else "left") if absf(d.x) > absf(d.y) else ("down" if d.y > 0 else "up")
				actor.step(Vector2.ZERO, 0.0)
				if staging_instant:
					actor.position = leg
				else:
					var tw := create_tween()
					tw.tween_property(actor, "position", leg, d.length() / maxf(actor.walk_speed, 1.0))
					await tw.finished
			actor.step(Vector2.ZERO, 0.0)
		"fade":
			var target := 1.0 if str(a.get("color", "black")) == "black" else 0.0
			var secs := float(a.get("seconds", 0.5))
			if staging_instant or secs <= 0.0:
				fade.color.a = target
			else:
				var tw := create_tween()
				tw.tween_property(fade, "color:a", target, secs)
				await tw.finished
		"wait":
			if not staging_instant:
				await get_tree().create_timer(float(a.get("seconds", 0.0))).timeout


## Opens the Field Guide screen (menu row, or G on desktop).
func open_guide() -> void:
	menu.close()
	if panel.is_open():
		return
	guide_screen.open()
	_sync_touch()
	audio.play_sfx("sfx.ui.confirm")


## Writes the autosave slot (D-042) when autosave is on: after an area change and after an
## encounter ends. Never while a conversation or scene is running.
func autosave() -> bool:
	if not autosave_enabled or panel == null or panel.is_open() or readable.visible or staging:
		return false
	return save_game(AUTOSAVE_SLOT)


## Saves the state and where the player stands to `slot` (the sandbox slot by default).
func save_game(slot: String = SAVE_SLOT) -> bool:
	saves.location = {"area": map_id, "x": roundi(player.position.x), "y": roundi(player.position.y),
		"facing": player.facing}
	var ok := saves.save(slot)
	if not ok:
		push_warning("save: %s" % ", ".join(saves.errors))
	return ok


## Loads `slot` (the sandbox slot by default): state, then the saved map and the player's spot on it.
func load_game(slot: String = SAVE_SLOT) -> bool:
	end_conversation()
	_arrived_pending = true
	if not saves.load_slot(slot):
		push_warning("load: %s" % ", ".join(saves.errors))
		return false
	if not saves.warnings.is_empty():
		push_warning("load: %s" % ", ".join(saves.warnings))
	var loc := saves.location
	var area := str(loc.get("area", ""))
	if area != map_id and registry.maps.has(area):
		_build_area(area, "")
	if area == map_id and loc.has("x") and loc.has("y"):
		player.position = Vector2(int(loc["x"]), int(loc["y"]))
		player.facing = str(loc.get("facing", "down"))
		player.step(Vector2.ZERO, 0.0)
		camera.snap_now()
	_last_coins = int(state.counters.get("pdp.ctr.coins", 0))
	refresh_placements()
	return true


## Android back: leaves a conversation, closes the menu, or opens it.
func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_GO_BACK_REQUEST:
		if guide_screen != null and guide_screen.visible:
			guide_screen.close()
		elif menu != null and menu.visible:
			menu.close()
		elif panel != null and panel.is_open():
			end_conversation()
		elif menu != null:
			open_menu()
	elif what == NOTIFICATION_APPLICATION_FOCUS_OUT and touch != null:
		touch.release_all()


## "Elegir" (D-045): leave typing for the input's choice menu. False when the current view
## is not an input with a menu.
func choose_instead() -> bool:
	if not runner.is_active() or runner.view.get("kind") != "input" or not runner.view.get("menu", false):
		return false
	audio.play_sfx("sfx.ui.confirm")
	_show(runner.choose_instead())
	return true


func end_conversation() -> void:
	if encounter_runner.is_active():
		encounter_runner.abort()
	if runner.is_active():
		runner.abort()
	if panel.is_open() or readable.visible:
		audio.play_sfx("sfx.ui.cancel")
	_enc_sounded = false
	audio.set_override("")
	panel.close()
	readable.close()
	staging = false
	fade.color.a = 0.0
	inspecting = null
	refresh_placements()
	camera.end_conversation()
	player.controllable = true
	_sync_touch()
	if talking_to != null:
		var entry: Dictionary = cast_of.get(talking_to, {})
		talking_to.facing = entry.get("facing", "down")
		talking_to.step(Vector2.ZERO, 0.0)
		talking_to = null
	var finished := _encounter_finished
	_encounter_finished = false
	if not take_pending_travel():
		if finished:
			autosave()
		# After the current handler (load, reset) settles, scenes that are now ready may start.
		run_triggers.call_deferred(false)


## Creature sprites that no loaded character or crowd uses, sorted by ID (spoiler-safe: IDs only).
func review_sprite_ids() -> PackedStringArray:
	var used := {}
	for cdef in registry.characters.values():
		used[str(cdef.get("sprite", ""))] = true
	for crowd in registry.crowds.values():
		for p in (crowd as Dictionary).get("people", []):
			used[str(p.get("sprite", ""))] = true
	var ids: Array = []
	for sid in registry.sprite_ids():
		if registry.sprite_class(sid) == "creature" and not used.has(sid):
			ids.append(sid)
	ids.sort()
	return PackedStringArray(ids)


## Character sprites of the village's own pack that no character uses, sorted by ID. Other
## packs are left out, so unused canonical or sealed characters never show up here.
func villager_sprite_ids() -> PackedStringArray:
	var used := {}
	for cdef in registry.characters.values():
		used[str(cdef.get("sprite", ""))] = true
	var prefix := MAP_ID.get_slice(".", 0) + "."
	var ids: Array = []
	for sid in registry.sprite_ids():
		if str(sid).begins_with(prefix) and registry.sprite_class(sid) == "character" and not used.has(sid):
			ids.append(sid)
	ids.sort()
	return PackedStringArray(ids)


func _place_review_sprites(movement: Dictionary) -> void:
	_place_walkers(review_sprite_ids(), REVIEW_TILES, "Review", movement)
	_place_walkers(villager_sprite_ids(), VILLAGER_TILES, "Villager", movement)


func _place_walkers(ids: PackedStringArray, tiles: Array, label: String, movement: Dictionary) -> void:
	for i in mini(ids.size(), tiles.size()):
		var def := registry.get_sprite(ids[i])
		if def == null:
			continue
		var w := PatrolWalker.new()
		w.name = "%s%d" % [label, i + 1]
		w.setup(def, movement)
		w.walk_speed = minf(w.walk_speed, 48.0)
		var t: Vector2i = tiles[i]
		w.position = GridMapBuilder.feet_of(t)
		builder.objects.add_child(w)
		review_walkers.append(w)
	if ids.size() > tiles.size():
		push_warning("%s walkers: %d sprites, %d placed" % [label, ids.size(), tiles.size()])
