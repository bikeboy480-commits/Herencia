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

## Save slot the menu uses. The sandbox has one slot in its own namespace (D-023).
const SAVE_SLOT := "1"

## Extra content roots, mainly for tests. Empty uses ContentRegistry.default_roots().
var content_roots: PackedStringArray = []
## Interface settings file. Empty: defaults only, nothing saved (tests and captures).
var settings_path := UiSettings.PATH
var registry: ContentRegistry
var builder: GridMapBuilder
var map_def: Dictionary = {}
var player: PlayerController
var npcs: Array[PlayerController] = []
## Art review walkers (not talkable).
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
var map_node: Node2D
var movement_tuning: Dictionary = {}
var _exit_armed := false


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
	_build_area(MAP_ID, "")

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
	panel.hints_toggled.connect(func(on: bool): settings.set_flag("hints", on))
	touch = TouchControls.new()
	touch.interact_pressed.connect(func(): toggle_conversation())
	touch.menu_pressed.connect(open_menu)
	touch.world_tapped.connect(_on_world_tapped)
	ui.add_child(touch)
	ui.add_child(panel)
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
	apply_settings()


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


func _check_exits() -> void:
	if not player.controllable or panel.is_open() or menu.visible or guide_screen.visible:
		return
	var e := exit_here()
	if e.is_empty():
		_exit_armed = true  # arriving on an exit cell does not bounce the player back
	elif _exit_armed:
		travel(str(e["to"]), str(e["spawn"]))


## Applies saved interface settings to the panel, touch controls and debug overlay.
func apply_settings() -> void:
	panel.touch_mode = settings.get_flag("touch_controls") or OS.has_feature("mobile")
	panel.set_large_text(settings.get_flag("large_text"))
	panel.hints_enabled = settings.get_flag("hints")
	panel.set_no_autocorrect(settings.get_flag("no_autocorrect"))
	panel.queue_redraw()
	touch.show_controls = settings.get_flag("touch_controls")
	touch.safe = ScreenMetrics.safe_view_rect()
	touch.queue_redraw()
	hud.visible = settings.get_flag("debug")


func _process(delta: float) -> void:
	saves.play_time_s += delta
	_footsteps()
	_check_exits()
	var safe := ScreenMetrics.safe_view_rect()
	if safe != touch.safe:
		touch.safe = safe
		touch.queue_redraw()
	_sync_touch()
	var in_range := nearest_in_range() != null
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


## Opens a conversation with the nearest cast member in range, or closes the open one.
## Returns the framing result ({} when nobody is in range). The panel opens only when both
## frames fit above it (AC-ART-12) and the character has a dialogue that can start.
func toggle_conversation() -> Dictionary:
	if panel.is_open() or camera.is_holding():
		end_conversation()
		return {}
	var nearest := nearest_in_range()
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
	if not panel.show_view(v):
		end_conversation()


func _on_submitted(text: String) -> void:
	var r: RefCounted = active
	r.hint_visible = not panel.current_hint().is_empty()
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
	touch.set_active(not panel.is_open() and not menu.visible and not guide_screen.visible and not camera.is_holding())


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
				_set_notice("Acércate para hablar", 1500)
			return


func open_menu() -> void:
	if menu.visible:
		menu.close()
		return
	_refresh_menu()
	menu.open()
	_sync_touch()
	audio.play_sfx("sfx.ui.confirm")


func _refresh_menu() -> void:
	var yes := func(k: String) -> String: return "sí" if settings.get_flag(k) else "no"
	menu.labels = {
		"hints": "Pistas: %s" % yes.call("hints"),
		"large_text": "Letra grande: %s" % yes.call("large_text"),
		"no_autocorrect": "Autocorrección del teclado: %s" % ("no" if settings.get_flag("no_autocorrect") else "sí"),
		"music": "Música: %d%%" % roundi(audio.volumes.get("music", 0) * 100),
		"sfx": "Efectos: %d%%" % roundi(audio.volumes.get("sfx", 0) * 100),
		"touch_controls": "Controles táctiles: %s" % yes.call("touch_controls"),
		"debug": "Datos de prueba: %s" % yes.call("debug"),
		"guide": "Guía de campo" + (" (%d con novedades)" % guide.new_count() if guide.new_count() > 0 else ""),
		"save": "Guardar partida",
		"load": "Cargar partida" if saves.has_slot(SAVE_SLOT) else "Cargar partida (vacío)",
		"reset": "Reiniciar el pueblo",
		"close": "Volver",
	}
	menu.info = "%s\nHerencia %s, Pueblo de Pruebas" % [ScreenMetrics.report(),
		ProjectSettings.get_setting("application/config/version", "dev")]
	menu.queue_redraw()


func _on_menu(id: String) -> void:
	audio.play_sfx("sfx.ui.confirm")
	match id:
		"hints", "large_text", "touch_controls", "debug":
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
			_set_notice("Partida guardada" if save_game() else "No se pudo guardar", 2000)
			menu.close()
			return
		"load":
			if saves.has_slot(SAVE_SLOT):
				_set_notice("Partida cargada" if load_game() else "No se pudo cargar", 2000)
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
			menu.close()
			return
	_refresh_menu()


## Shows the characters whose placement conditions hold and hides the rest (hidden ones
## cannot be talked to and do not block). Runs after conversations, loads and resets.
## After a reset: back to the village (if elsewhere) with placements re-checked.
func _go_home() -> void:
	if map_id != MAP_ID:
		_build_area(MAP_ID, "")
	else:
		refresh_placements()


func refresh_placements() -> void:
	for n in npcs:
		var on := state.check(cast_of[n].get("conditions"))
		n.visible = on
		n.collision_layer = 2 if on else 0


## Opens the Field Guide screen (menu row, or G on desktop).
func open_guide() -> void:
	menu.close()
	if panel.is_open():
		return
	guide_screen.open()
	_sync_touch()
	audio.play_sfx("sfx.ui.confirm")


## Saves the village state and where the player stands to the sandbox slot.
func save_game() -> bool:
	saves.location = {"area": map_id, "x": roundi(player.position.x), "y": roundi(player.position.y),
		"facing": player.facing}
	var ok := saves.save(SAVE_SLOT)
	if not ok:
		push_warning("save: %s" % ", ".join(saves.errors))
	return ok


## Loads the sandbox slot: state, then the saved map and the player's spot on it.
func load_game() -> bool:
	end_conversation()
	if not saves.load_slot(SAVE_SLOT):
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


func end_conversation() -> void:
	if encounter_runner.is_active():
		encounter_runner.abort()
	if runner.is_active():
		runner.abort()
	if panel.is_open():
		audio.play_sfx("sfx.ui.cancel")
	_enc_sounded = false
	audio.set_override("")
	panel.close()
	refresh_placements()
	camera.end_conversation()
	player.controllable = true
	_sync_touch()
	if talking_to != null:
		var entry: Dictionary = cast_of.get(talking_to, {})
		talking_to.facing = entry.get("facing", "down")
		talking_to.step(Vector2.ZERO, 0.0)
		talking_to = null
	take_pending_travel()


## Creature sprites that no loaded character uses, sorted by ID (spoiler-safe: IDs only).
func review_sprite_ids() -> PackedStringArray:
	var used := {}
	for cdef in registry.characters.values():
		used[str(cdef.get("sprite", ""))] = true
	var ids: Array = []
	for sid in registry.sprite_ids():
		if registry.sprite_class(sid) == "creature" and not used.has(sid):
			ids.append(sid)
	ids.sort()
	return PackedStringArray(ids)


func _place_review_sprites(movement: Dictionary) -> void:
	var ids := review_sprite_ids()
	for i in mini(ids.size(), REVIEW_TILES.size()):
		var def := registry.get_sprite(ids[i])
		if def == null:
			continue
		var w := PatrolWalker.new()
		w.name = "Review%d" % (i + 1)
		w.setup(def, movement)
		w.walk_speed = minf(w.walk_speed, 48.0)
		var t: Vector2i = REVIEW_TILES[i]
		w.position = GridMapBuilder.feet_of(t)
		builder.objects.add_child(w)
		review_walkers.append(w)
	if ids.size() > REVIEW_TILES.size():
		push_warning("art review: %d sprites, %d placed" % [ids.size(), REVIEW_TILES.size()])
