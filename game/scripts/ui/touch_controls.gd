## On-screen touch controls for the field (viewport pixels, inside the display safe area):
## - floating stick: touch anywhere in the left part of the screen and drag; it drives the
##   move_* input actions with analog strength, so PlayerController needs no changes
## - "Hablar" button (bottom right): talks to the nearest character in range
## - menu button (top right), drawn even when the touch controls are hidden; buttons act on release
## - a short tap elsewhere is reported as world_tapped (tap a character to talk)
## The owner routes InputEventScreenTouch / InputEventScreenDrag to handle_touch().
class_name TouchControls
extends Control

signal interact_pressed
signal menu_pressed
signal world_tapped(pos: Vector2)

const FONT_PATH := "res://assets/fonts/departure_mono/DepartureMono-Regular.otf"
const STICK_RADIUS := 30.0
const KNOB_RADIUS := 12.0
const TALK_RADIUS := 27.0
## Width of the stick zone from the left edge of the safe area.
const STICK_ZONE_W := 300
const TAP_SLOP := 10.0
const MARGIN := 14.0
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

var stick_index := -1
var stick_center := Vector2.ZERO
var stick_vec := Vector2.ZERO
var _talk_index := -1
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
	return Vector2(safe.end.x - MARGIN - TALK_RADIUS, safe.end.y - MARGIN - TALK_RADIUS)


func menu_rect() -> Rect2:
	return Rect2(safe.end.x - 6 - 30, safe.position.y + 6, 30, 22)


## Where the stick rests when idle (drawn faintly as a hint).
func stick_home() -> Vector2:
	return Vector2(safe.position.x + MARGIN + STICK_RADIUS + 6, safe.end.y - MARGIN - STICK_RADIUS - 6)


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
	draw_rect(m, Color(C_FILL, 0.7))
	draw_rect(m, C_INK, false, 1.0)
	for i in 3:
		draw_rect(Rect2(m.position.x + 8, m.position.y + 6 + i * 4, 14, 2), C_INK)
	if not (show_controls and active):
		return
	# Stick
	var c := stick_center if stick_index >= 0 else stick_home()
	var a := 0.55 if stick_index >= 0 else 0.25
	draw_circle(c, STICK_RADIUS, Color(C_FILL, a * 0.5))
	draw_circle(c, STICK_RADIUS, Color(C_INK, a), false, 2.0)
	draw_circle(c + stick_vec * STICK_RADIUS, KNOB_RADIUS, Color(C_FILL, a + 0.2))
	draw_circle(c + stick_vec * STICK_RADIUS, KNOB_RADIUS, Color(C_INK, a + 0.2), false, 1.0)
	# Talk button
	var t := talk_center()
	var ta := 0.85 if talk_ready else 0.3
	if _talk_index >= 0:
		ta = 1.0
	draw_circle(t, TALK_RADIUS, Color(C_FILL, ta * 0.8))
	draw_circle(t, TALK_RADIUS, Color(C_INK, ta), false, 2.0)
	var label := TesterLanguage.ui("Hablar")
	var w := font.get_string_size(label, HORIZONTAL_ALIGNMENT_LEFT, -1, 11).x
	draw_string(font, t + Vector2(-w / 2.0, 4), label, HORIZONTAL_ALIGNMENT_LEFT, -1, 11, Color(C_INK, ta))
