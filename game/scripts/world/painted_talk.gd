## Talking to people on painted sections (D-069): a crowd person with a `dialogue` (routines
## content) can be talked to. Standing within RANGE of their feet, E (or the talk button) frames
## both people above the panel and plays the dialogue through the same DialogueRunner and
## DialoguePanel as the tile-map village, with the same help: hints (F1 or the panel's hint
## button) and the English meaning (F2 or the panel's English button), both saved as interface
## settings. Range is measured feet to feet, so a person behind a counter is reached from its
## front (the café barista: 24 px across the bar).
##
## Line, choice and input views are supported. Encounter, stage and full-screen view nodes are
## not on painted sections yet: the conversation ends there with a warning.
class_name PaintedTalk
extends Node

## How close (px, feet to feet) the player must be to talk, unless the person sets `reach`.
const RANGE := 44.0

var registry: ContentRegistry
var state: GameState
var runner: DialogueRunner
var panel: DialoguePanel
var settings: UiSettings
var player: PlayerController
var camera: PixelCamera2D
## Talkable people: [{id, who: PlayerController, dialogue, facing}].
var people: Array[Dictionary] = []
## The person being talked to, or {}.
var partner: Dictionary = {}
## Unsupported node kinds met, for tests and the debug readout. IDs only.
var warnings: PackedStringArray = []


func setup(reg: ContentRegistry, ui: CanvasLayer, who: PlayerController, cam: PixelCamera2D,
		settings_path: String = UiSettings.PATH) -> void:
	registry = reg
	player = who
	camera = cam
	state = GameState.new(registry)
	runner = DialogueRunner.new(registry, state)
	settings = UiSettings.new().load_file(settings_path)
	camera.panel_top = DialoguePanel.PANEL.position.y
	panel = DialoguePanel.new()
	panel.advanced.connect(func(): _show(runner.advance()))
	panel.chosen.connect(func(i: int): _show(runner.choose(i)))
	panel.submitted.connect(_on_submitted)
	panel.exit_requested.connect(end)
	panel.menu_requested.connect(choose_instead)
	panel.hints_toggled.connect(func(on: bool): settings.set_flag("hints", on))
	panel.english_toggled.connect(func(on: bool): settings.set_flag("english_help", on))
	ui.add_child(panel)
	panel.touch_mode = settings.get_flag("touch_controls") or OS.has_feature("mobile")
	panel.set_large_text(settings.get_flag("large_text"))
	panel.hints_enabled = settings.get_flag("hints")
	panel.english_help = settings.get_flag("english_help")


## Adds a crowd person when their entry names a dialogue that can start.
func add_person(id: String, who: PlayerController, entry: Dictionary) -> bool:
	var dlg := str(entry.get("dialogue", ""))
	if dlg == "" or not runner.can_start(dlg):
		return false
	people.append({"id": id, "who": who, "dialogue": dlg, "facing": who.facing,
		"reach": float(entry.get("reach", RANGE))})
	return true


func is_open() -> bool:
	return panel.is_open()


## The talkable person nearest the player within their reach (RANGE unless the routine sets
## `reach`, for a shopkeeper behind a deep counter), or {}.
func in_reach() -> Dictionary:
	var best: Dictionary = {}
	var best_d := INF
	for p in people:
		var who: PlayerController = p["who"]
		if not who.visible:
			continue
		var d := who.position.distance_to(player.position)
		if d <= float(p.get("reach", RANGE)) and d < best_d:
			best = p
			best_d = d
	return best


## Starts talking to the person in reach. Returns true when a conversation opened.
func start() -> bool:
	var p := in_reach()
	if p.is_empty():
		return false
	var who: PlayerController = p["who"]
	var r := camera.begin_conversation([player, who])
	if not r["fits"]:
		camera.end_conversation()
		return false
	partner = p
	p["facing"] = who.facing
	player.step(Vector2.ZERO, 0.0)
	player.face_toward(who.position)
	who.face_toward(player.position)
	_show(runner.start(str(p["dialogue"])))
	return panel.is_open()


func end() -> void:
	if runner.is_active():
		runner.abort()
	panel.close()
	camera.end_conversation()
	if not partner.is_empty():
		var who: PlayerController = partner["who"]
		who.facing = str(partner["facing"])
		who.step(Vector2.ZERO, 0.0)
		partner = {}


func choose_instead() -> bool:
	if not runner.is_active() or runner.view.get("kind") != "input" or not runner.view.get("menu", false):
		return false
	_show(runner.choose_instead())
	return true


func toggle_hints() -> void:
	panel.hints_enabled = not panel.hints_enabled
	settings.set_flag("hints", panel.hints_enabled)
	panel.queue_redraw()


func toggle_english() -> bool:
	if not panel.has_gloss():
		return false
	panel.toggle_english()
	return true


func _on_submitted(text: String) -> void:
	runner.hint_visible = not panel.current_hint().is_empty() or panel.english_shown()
	_show(runner.submit(text))


func _show(v: Dictionary) -> void:
	var kind := str(v.get("kind", ""))
	if kind in ["encounter", "stage", "view"]:
		warnings.append("%s node not supported on painted sections: %s" % [kind, v.get("node", "")])
		push_warning(warnings[-1])
		end()
		return
	if not panel.show_view(v):
		end()
