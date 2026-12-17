## Main village grey-box (docs/village-greybox.md): the village and its approach road in plain
## shapes, with neutral stand-in people and animals on routines from content (D-057). A reversible layout
## trial for Matt to play; no story content. Layout: tools/greybox/build_village.py.
##
## Adds to the living area: a small always-on readout (frame rate, its low point over the last
## five seconds, and how many people and talkable people are on screen), so a phone test can be
## read off the screen, and a marker over people who have a conversation.
extends "res://scenes/greybox/living_area.gd"

const VILLAGE_MAP := "vgb.map.village"
const MARK_PX := 150.0
## Trial crowd limit for the center from the area sheet, for the tests. The talkable limit is
## tuning (crowds.max_talkable_per_screen, D-057).
const CENTER_PEOPLE := 8

var readout: Label
var low_fps := 60
var _frame_times: Array[float] = []
var _marks: Dictionary = {}  # actor -> Polygon2D


func _init() -> void:
	super()
	clock_id = "vgb.clock.village"
	area_id = "main_village"
	start_map = VILLAGE_MAP
	map_id = VILLAGE_MAP


func _ready() -> void:
	super()
	var layer := CanvasLayer.new()
	layer.layer = 9
	add_child(layer)
	readout = _make_label(11)
	readout.horizontal_alignment = HORIZONTAL_ALIGNMENT_LEFT
	readout.position = Vector2(6, 4)
	readout.size = Vector2(334, 16)
	layer.add_child(readout)


func _process(delta: float) -> void:
	super(delta)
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
	var seen := on_screen()
	readout.text = "%d fps  low %d  people %d  talk %d" % [Engine.get_frames_per_second(), low_fps,
		seen["people"], seen["talkable"]]


func simulate(delta: float) -> void:
	super(delta)
	_tick_marks()


## The part of the map on screen, in map pixels.
func view_rect() -> Rect2:
	var size := get_viewport_rect().size / (camera.zoom if camera != null else Vector2.ONE)
	var center := camera.global_position if camera != null else player.position
	return Rect2(center - size / 2.0, size)


## People (not animals) and talkable people whose feet are inside `rect` (default: the screen).
func on_screen(rect: Rect2 = Rect2()) -> Dictionary:
	var r := view_rect() if rect.size == Vector2.ZERO else rect
	var people := 0
	var talk := 0
	for a in actors:
		if a is CreatureActor or a.indoors or not r.has_point(a.position):
			continue
		people += 1
		if talkable(a):
			talk += 1
	return {"people": people, "talkable": talk}


## A small marker over people who have a conversation, while the player is near them.
func _tick_marks() -> void:
	for a in actors:
		if not talkable(a):
			continue
		var show: bool = not a.indoors and a.position.distance_to(player.position) < MARK_PX
		if not _marks.has(a):
			var m := Polygon2D.new()
			m.polygon = PackedVector2Array([Vector2(0, -5), Vector2(4, 0), Vector2(0, 5), Vector2(-4, 0)])
			m.color = Color("#f1d489")
			m.position = Vector2(0, -72)
			m.z_index = 50
			a.add_child(m)
			_marks[a] = m
		_marks[a].visible = show and not panel.is_open()


func _build_area(id: String, spawn: String) -> void:
	_marks.clear()
	super(id, spawn)
