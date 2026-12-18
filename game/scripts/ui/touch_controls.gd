## On-screen touch controls for the field (viewport pixels, inside the display safe area):
## - floating stick: touch anywhere in the left part of the screen and drag; it drives the
##   move_* input actions with analog strength, so PlayerController needs no changes
## - "Hablar" button (bottom right, inset from the corner): talks to the nearest character in
##   range by voice (or reads a sign); with a person in range an "Escribir" button beside it
##   starts the same conversation with the keyboard instead
## - menu button (top right), drawn even when the touch controls are hidden; buttons act on release
## - a short tap elsewhere is reported as world_tapped (tap a character to talk)
## The owner routes InputEventScreenTouch / InputEventScreenDrag to handle_touch().
class_name TouchControls
extends Control

signal interact_pressed
## The "Escribir" button: talk to the person in range by typing.
signal type_pressed
signal menu_pressed

const MENU_SIZE := Vector2(52, 24)
const MENU_INSET := Vector2(16, 10)
signal world_tapped(pos: Vector2)

const FONT_PATH := "res://assets/fonts/departure_mono/DepartureMono-Regular.otf"
const STICK_RADIUS := 38.0
const KNOB_RADIUS := 15.0
## The idle stick rests this far in from the left and bottom of the safe area.
const STICK_INSET := Vector2(44, 30)
const TALK_RADIUS := 27.0
## Width of the stick zone from the left edge of the safe area.
const STICK_ZONE_W := 300
const TAP_SLOP := 10.0
const MARGIN := 14.0
## Talk buttons sit this far in from the right and bottom of the safe area (thumb reach, clear
## of the rounded corner and the gesture bar).
const TALK_INSET := Vector2(44, 30)
const TALK_GAP := 10.0
const C_FILL := Color("#f8ebc5")
const C_INK := Color("#50392c")

var font: Font
## Display safe area in viewport pixels.
var safe := Rect2i(0, 0, 640, 360)
## Stick and talk button shown and accepting touches.
var show_controls := true
## False while a conversation or the menu is open: no stick, no talk button, no world taps.
var active := true
## Someone is in range: the talk button lights up.
var talk_ready := false
## A person (not a sign) is in range: the "Escribir" button is shown beside "Hablar".
var type_ready := false

var stick_index := -1
var stick_center := Vector2.ZERO
var stick_vec := Vector2.ZERO
var _talk_index := -1
var _type_index := -1
var _menu_index := -1
## touch index -> press position, for taps.
var _taps: Dictionary = {}


func _init() -> void:
	name = "TouchControls"
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	size = Vector2(640, 360)
	font = load(FONT_PATH)


func _enter_tree() -> void:
	size = get_viewport_rect().size


func talk_center() -> Vector2:
	return Vector2(safe.end.x - TALK_INSET.x - TALK_RADIUS, safe.end.y - TALK_INSET.y - TALK_RADIUS)


func type_center() -> Vector2:
	return talk_center() - Vector2(2 * TALK_RADIUS + TALK_GAP, 0)


## Menu button: kept well inside the safe area so rounded phone corners never clip it.
func menu_rect() -> Rect2:
	return Rect2(safe.end.x - MENU_INSET.x - MENU_SIZE.x, safe.position.y + MENU_INSET.y, MENU_SIZE.x, MENU_SIZE.y)


## Where the stick rests when idle (drawn faintly as a hint).
func stick_home() -> Vector2:
	return Vector2(safe.position.x + STICK_INSET.x + STICK_RADIUS, safe.end.y - STICK_INSET.y - STICK_RADIUS)


func set_active(on: bool) -> void:
	if active == on:
		return
	active = on
	if not on:
		release_all()
	queue_redraw()


func release_all() -> void:
	stick_index = -1
	_talk_index = -1
	_type_index = -1
	_menu_index = -1
	_taps.clear()
	_set_stick(Vector2.ZERO)


## Returns true when the event was used.
func handle_touch(event: InputEvent) -> bool:
	if event is InputEventScreenTouch:
		var pos: Vector2 = event.position
		var idx: int = event.index
		if event.pressed:
			if menu_rect().grow(4).has_point(pos):
				_menu_index = idx
				return true
			if not active:
				return false
			if show_controls and pos.distance_to(talk_center()) <= TALK_RADIUS + 6:
				_talk_index = idx
				queue_redraw()
				return true
			if show_controls and type_ready and pos.distance_to(type_center()) <= TALK_RADIUS + 4:
				_type_index = idx
				queue_redraw()
				return true
			if show_controls and stick_index < 0 and pos.x < safe.position.x + STICK_ZONE_W and safe.has_point(Vector2i(pos)):
				stick_index = idx
				stick_center = Vector2(
					clampf(pos.x, safe.position.x + STICK_RADIUS + 4, safe.end.x - STICK_RADIUS - 4),
					clampf(pos.y, safe.position.y + STICK_RADIUS + 4, safe.end.y - STICK_RADIUS - 4))
				_set_stick(Vector2.ZERO)
				_taps[idx] = pos
				return true
			_taps[idx] = pos
			return true
		# release
		if idx == _menu_index:
			_menu_index = -1
			if menu_rect().grow(8).has_point(pos):
				menu_pressed.emit()
			return true
		if idx == _talk_index:
			_talk_index = -1
			queue_redraw()
			if pos.distance_to(talk_center()) <= TALK_RADIUS + 10:
				interact_pressed.emit()
			return true
		if idx == _type_index:
			_type_index = -1
			queue_redraw()
			if pos.distance_to(type_center()) <= TALK_RADIUS + 10:
				type_pressed.emit()
			return true
		var was_stick := idx == stick_index
		if was_stick:
			stick_index = -1
			_set_stick(Vector2.ZERO)
		if _taps.has(idx):
			var from: Vector2 = _taps[idx]
			_taps.erase(idx)
			if active and from.distance_to(pos) <= TAP_SLOP:
				world_tapped.emit(pos)
			return true
		return was_stick
	if event is InputEventScreenDrag:
		var pos: Vector2 = event.position
		if _taps.has(event.index) and (_taps[event.index] as Vector2).distance_to(pos) > TAP_SLOP:
			_taps.erase(event.index)
		if event.index == stick_index:
			var d: Vector2 = (pos - stick_center) / STICK_RADIUS
			_set_stick(d.limit_length(1.0))
			return true
	return false


func _set_stick(v: Vector2) -> void:
	stick_vec = v
	var strengths := {
		"move_left": maxf(0.0, -v.x), "move_right": maxf(0.0, v.x),
		"move_up": maxf(0.0, -v.y), "move_down": maxf(0.0, v.y),
	}
	for action in strengths:
		if not InputMap.has_action(action):
			continue
		if strengths[action] > 0.0:
			Input.action_press(action, strengths[action])
		else:
			Input.action_release(action)
	queue_redraw()


func _draw() -> void:
	var m := menu_rect()
	draw_rect(m, Color(C_FILL, 0.95 if _menu_index >= 0 else 0.85))
	draw_rect(m, C_INK, false, 2.0)
	for i in 3:
		draw_rect(Rect2(m.position.x + 6, m.position.y + 7 + i * 4, 10, 2), C_INK)
	draw_string(font, Vector2(m.position.x + 19, m.position.y + 16), TesterLanguage.ui("Menú"),
		HORIZONTAL_ALIGNMENT_LEFT, -1, 11, C_INK)
	if not (show_controls and active):
		return
	# Stick
	var c := stick_center if stick_index >= 0 else stick_home()
	var a := 0.55 if stick_index >= 0 else 0.25
	draw_circle(c, STICK_RADIUS, Color(C_FILL, a * 0.5))
	draw_circle(c, STICK_RADIUS, Color(C_INK, a), false, 2.0)
	draw_circle(c + stick_vec * STICK_RADIUS, KNOB_RADIUS, Color(C_FILL, a + 0.2))
	draw_circle(c + stick_vec * STICK_RADIUS, KNOB_RADIUS, Color(C_INK, a + 0.2), false, 1.0)
	# Talk (and type) buttons
	_round_button(talk_center(), TesterLanguage.ui("Hablar"), talk_ready, _talk_index >= 0)
	if type_ready:
		_round_button(type_center(), TesterLanguage.ui("Escribir"), true, _type_index >= 0)


func _round_button(t: Vector2, label: String, ready: bool, held: bool) -> void:
	var ta := 1.0 if held else (0.85 if ready else 0.3)
	draw_circle(t, TALK_RADIUS, Color(C_FILL, ta * 0.8))
	draw_circle(t, TALK_RADIUS, Color(C_INK, ta), false, 2.0)
	var w := font.get_string_size(label, HORIZONTAL_ALIGNMENT_LEFT, -1, 11).x
	draw_string(font, t + Vector2(-w / 2.0, 4), label, HORIZONTAL_ALIGNMENT_LEFT, -1, 11, Color(C_INK, ta))
