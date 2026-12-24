extends RefCounted
## Painted square (game/scenes/painted_square), nine screens loaded from painted-screen data: the
## painting and its layers line up, the placed props stand at their bases among the people,
## everyone stays inside the walk outline through a whole day and night, and the night lighting
## comes on and goes off again.

const SCENE := "res://scenes/painted_square/square_screen.tscn"
const STEP := 0.1

var tree: SceneTree


func setup(t: SceneTree) -> void:
	tree = t


func _spawn() -> Node:
	var s: Node = load(SCENE).instantiate()
	tree.root.add_child(s)
	s.set_process(false)
	return s


func test_screens_load_from_data_and_layers_share_one_size() -> String:
	var s := _spawn()
	var msg := ""
	if s.screens.size() != 9:
		msg = "expected 9 painted screens, got %d" % s.screens.size()
	for sc in s.screens:
		var want := Vector2i(sc["size"][0], sc["size"][1])
		var rels: Array = [sc["image"], sc["overhead"]]
		if sc.has("night_glow"):   # a screen without a light has no glow layer
			rels.append(sc["night_glow"])
		for c in sc.get("cutouts", []):
			rels.append(c["image"])
		for rel in rels:
			var tex: Texture2D = s.registry.pack_texture(sc["_pack"], rel)
			if tex == null or Vector2i(tex.get_size()) != want:
				msg = "%s is missing or not %s" % [rel.get_file(), want]
	var size: Vector2i = s.size
	var lights: int = s._lights.size()
	s.queue_free()
	if msg != "":
		return msg
	if size != Vector2i(2000, 1088):
		return "section is %s, expected 2000x1088" % size
	return "" if lights == 46 else "expected 46 lights (lamps, shops, open doors), got %d" % lights


func test_props_stand_at_their_base_among_the_people() -> String:
	var s := _spawn()
	var data: Array = s.registry.section_props(s.SECTION)
	var msg := ""
	if data.size() < 60 or s.props.size() != data.size():
		msg = "expected every placed prop drawn, got %d of %d" % [s.props.size(), data.size()]
	for i in mini(data.size(), s.props.size()):
		var sp: Sprite2D = s.props[i]
		var box: Rect2i = sp.texture.get_image().get_used_rect()
		var left := sp.position.x + sp.offset.x + (sp.texture.get_width() - box.end.x if sp.flip_h else box.position.x)
		var foot := Vector2(left + box.size.x / 2.0, sp.position.y + sp.offset.y + box.end.y)
		var at := Vector2(data[i]["at"][0], data[i]["at"][1])
		if foot.distance_to(at) > 1.0:
			msg = "%s art base %s, placed at %s" % [data[i]["id"], foot, at]
		elif sp.get_parent() != s.actors:
			msg = "%s is not depth sorted with the people" % data[i]["id"]
	s.queue_free()
	return msg


func test_everyone_stays_on_the_ground_for_a_whole_day() -> String:
	var s := _spawn()
	var msg := ""
	var moved := 0
	var starts := {}
	for w in s.walkers:
		starts[w["who"]] = w["who"].position
	for i in int(s.loop_s() / STEP):
		s.live(STEP)
		for w in s.walkers:
			var p: Vector2 = w["who"].position
			if not s.on_ground(p) and s.nearest_ground(p).distance_to(p) > 0.5:
				msg = "%s left the ground at %s" % [w["who"].sprite_def.id, p]
	for w in s.walkers:
		if w["who"].position.distance_to(starts[w["who"]]) > 1.0:
			moved += 1
	s.queue_free()
	if msg != "":
		return msg
	return "" if moved >= 3 else "only %d villagers moved" % moved


func test_player_is_held_inside_the_outline() -> String:
	var s := _spawn()
	s.player.position = Vector2(330, 222)
	for i in 60:
		s._walk(s.player, Vector2.UP, STEP)
	var p: Vector2 = s.player.position
	s.queue_free()
	return "" if p.y >= 195.0 and p.y <= 230.0 else "walked into the houses to %s" % p


func test_night_comes_and_goes() -> String:
	var s := _spawn()
	var seen_night := false
	var lit := false
	for i in int(s.loop_s() / STEP):
		s.live(STEP)
		if s.dark >= 1.0:
			seen_night = true
			lit = lit or s._glow.visible
	var day_again: bool = s.darkness(s.loop_s() + 1.0) == 0.0
	s.queue_free()
	if not seen_night or not lit:
		return "no night, or the windows stayed dark"
	return "" if day_again else "day did not come back"


func test_dusk_and_night_grade_painted_light() -> String:
	# D-068: by day the paintings show untouched; at night painted sun light is flattened and the
	# colour graded, and every painting, cutout and overhead layer carries the shader.
	var day := _grade(0.0)
	if day["flatten"] != 0.0 or day["sat"] != 1.0 or day["colour"] != Color(1, 1, 1):
		return "day is not left as painted: %s" % day
	var night := _grade(1.0)
	if night["flatten"] <= 0.0 or night["sat"] >= 1.0:
		return "night does not flatten or grade: %s" % night
	var s := _spawn()
	var bare := 0
	for c in s.get_children() + s.actors.get_children():
		if c is Sprite2D and c.texture != null and c.material == null:
			bare += 1
	s.queue_free()
	return "" if bare == 0 else "%d painted sprites without the dusk and night shader" % bare


func test_rooms_skip_the_night_grade() -> String:
	var reg := ContentRegistry.new()
	reg.load_roots(ContentRegistry.default_roots())
	var script = load("res://scenes/painted_square/square_screen.gd")
	for room in ["vgb.section.cafe", "vgb.section.church"]:
		if not script.is_interior(reg, room):
			return "%s is not seen as a room" % room
	if script.is_interior(reg, "vgb.section.square") or script.is_interior(reg, "vgb.section.arrival"):
		return "a street is seen as a room"
	return ""


func test_night_glow_is_light_itself() -> String:
	# D-073: one shader draws every lit window and lamp; it fades in with the dark and is never tinted.
	var s := _spawn()
	s.clock = 0.0
	for i in int(s.loop_s() / STEP):
		s.live(STEP)
		if s.dark >= 1.0:
			break
	var msg := ""
	if s._glow_mats.is_empty():
		msg = "no night layer"
	for m in s._glow_mats:
		if m.get_shader_parameter("on") != 1.0:
			msg = "glow not fully on at night"
	for g in s._glows:
		if not g.material in s._glow_mats:
			msg = "a glow layer without the night shader"
	s.queue_free()
	return msg


func test_daylight_fades_with_the_dark() -> String:
	# D-077: a room's painted sunlight is there by day and gone at night.
	PaintedTravel.go("vgb.section.capilla", "vgb.screen.capilla_01", "from_street", 0.0)
	var s := _spawn()
	var msg := ""
	if s._daylight.size() != 1:
		msg = "the chapel has no daylight layer"
	else:
		s.clock = 0.0
		s.live(STEP)
		if s._daylight[0].self_modulate.a < 0.99:
			msg = "sunlight not full by day"
		for i in int(s.loop_s() / STEP):
			s.live(STEP)
			if s.dark >= 1.0:
				break
		if s._daylight[0].self_modulate.a > 0.01:
			msg = "sunlight still on the floor at night"
	s.queue_free()
	return msg


func test_electric_light_is_steady() -> String:
	# D-073: only candles flicker.
	var s := _spawn()
	s.clock = 0.0
	for i in int(s.loop_s() / STEP):
		s.live(STEP)
		if s.dark >= 1.0:
			break
	var before: Array = s._lights.map(func(l: PointLight2D) -> float: return l.energy)
	s.live(0.2)
	var moved := 0
	for i in s._lights.size():
		if s.dark >= 1.0 and not s._lights[i].get_meta("flicker") and not is_equal_approx(before[i], s._lights[i].energy):
			moved += 1
	s.queue_free()
	return "" if moved == 0 else "%d electric lights flicker" % moved


func _grade(d: float) -> Dictionary:
	return load("res://scenes/painted_square/square_screen.gd").grade_at(d)


func test_walkers_animate_their_steps() -> String:
	var s := _spawn()
	# Each person's own idle step would reset the walk every frame (the phone build's "floating").
	for who in [s.player] + s.walkers.map(func(x): return x["who"]):
		if who.is_processing():
			s.queue_free()
			return "a person still runs its own idle step"
	var w: Dictionary = s.walkers[2]
	w["wait"] = 0.0
	var columns := {}
	for i in 160:
		s.live(0.05)
		columns[w["who"].current_column()] = true
	s.queue_free()
	return "" if columns.size() >= 2 else "a walking villager shows only one frame"


func test_you_cannot_walk_behind_the_shopkeeper_or_into_pots() -> String:
	var s := _spawn()
	var keeper: Node2D = s.walkers[0]["who"]
	s.player.position = keeper.position + Vector2(-30, -3)
	for i in 40:
		s._walk(s.player, Vector2.RIGHT, 0.02)
	var passed: bool = s.player.position.x > keeper.position.x + 10.0
	s.player.position = Vector2(160, 230)
	for i in 40:
		s._walk(s.player, Vector2.UP, 0.05)
	var in_pot: bool = s.solids[2].has_point(s.player.position)
	s.queue_free()
	if passed:
		return "walked behind the shopkeeper"
	return "walked into the agave pot" if in_pot else ""


func test_player_walks_across_the_join_into_screen_two() -> String:
	var s := _spawn()
	s.player.position = Vector2(600, 300)
	for i in 120:
		s._walk(s.player, Vector2.RIGHT, STEP)
	var p: Vector2 = s.player.position
	s.queue_free()
	return "" if p.x > 1200.0 and s.on_ground(p) else "stuck at the join at %s" % p


func test_crowd_and_day_come_from_routines_data() -> String:
	var s := _spawn()
	var crowd: Dictionary = s.registry.crowd_for(s.SECTION)
	var n: int = s.walkers.size()
	var loop: float = s.loop_s()
	var dusk: String = s.phase_at(loop * 0.4)[0]
	s.queue_free()
	if crowd.is_empty() or n != (crowd["people"] as Array).size() or n < 10:
		return "expected the square's people from routines data, got %d" % n
	return "" if is_equal_approx(loop, 110.0) and dusk == "dusk" else "clock not read: %s s, %s" % [loop, dusk]


func test_people_say_lines_and_go_indoors() -> String:
	var s := _spawn()
	var w: Dictionary = s.walkers[2]
	var who: Node2D = w["who"]
	s.player.position = who.position + Vector2(20, 0)
	w["steps"] = [["say", "vgb.str.voz_cafe"], ["enter", 3], ["wait", 1]]
	w["i"] = 0
	w["wait"] = 0.0
	s.live(0.05)
	var said: bool = w.get("speech") != null and (w["speech"] as Label).text != ""
	s.live(0.05)
	var gone: bool = not who.visible
	var back := false
	for i in 100:
		s.live(0.05)
		back = back or who.visible
	s.queue_free()
	if not said:
		return "no line above the speaker"
	return "" if gone and back else "did not go indoors and come back (gone %s, back %s)" % [gone, back]


func test_people_follow_the_part_of_the_day() -> String:
	var s := _spawn()
	var loop: float = s.loop_s()
	var w: Dictionary = s.walkers[2]
	var who: Node2D = w["who"]
	var d: Dictionary = (w["entry"] as Dictionary).duplicate(true)
	d["routine"] = {"day": d["routine"]["day"], "dusk": [["enter", 600]]}
	w["entry"] = d
	var msg := ""
	if s.routine_for(d, "night") != d["routine"]["dusk"]:
		msg = "night does not keep the dusk list"
	elif s.routine_for(d, "day") != d["routine"]["day"]:
		msg = "day list lost"
	s.clock = loop * 0.35
	for i in 140:
		s.live(0.05)
	if msg == "" and (w["phase"] != "dusk" or who.visible):
		msg = "did not go indoors at dusk (%s, visible %s)" % [w["phase"], who.visible]
	s.clock = loop * 0.999
	var back := false
	for i in 160:
		s.live(0.05)
		back = back or who.visible
	if msg == "" and not back:
		msg = "did not come back out by day"
	s.queue_free()
	return msg


func test_room_zoom_lands_on_whole_screen_pixels() -> String:
	var script = load("res://scenes/painted_square/square_screen.gd")
	for c in [[3, 4.0 / 3.0, 4.0 / 3.0], [2, 4.0 / 3.0, 1.5], [1, 4.0 / 3.0, 2.0], [3, 2.0, 2.0], [3, 1.0, 1.0],
			[2, 1.1, 1.5]]:
		var z: float = script.room_zoom(c[0], c[1])
		if not is_equal_approx(z, c[2]):
			return "scale %d want %s: zoom %s, expected %s" % [c[0], c[1], z, c[2]]
		if not is_equal_approx(z * c[0], roundf(z * c[0])):
			return "scale %d: world pixel is %s screen px" % [c[0], z * c[0]]
	return ""


func test_rooms_fade_into_the_backdrop() -> String:
	PaintedTravel.go("vgb.section.cafe", "vgb.screen.cafe_01", "from_portal", 0.0)
	var s := _spawn()
	var edge: ColorRect = null
	for c in s.get_children():
		if c is ColorRect and c.material is ShaderMaterial:
			edge = c
	var msg := ""
	if edge == null:
		msg = "no soft edge round the room"
	elif not Rect2(edge.position, edge.size).encloses(Rect2(Vector2.ZERO, Vector2(s.size))):
		msg = "soft edge does not cover the room"
	elif s.camera.zoom.x <= 1.0:
		msg = "room is not drawn closer (zoom %s)" % s.camera.zoom
	s.queue_free()
	_reset_window()
	return msg


func _reset_window() -> void:
	tree.root.content_scale_mode = Window.CONTENT_SCALE_MODE_VIEWPORT


func test_people_find_a_way_round_buildings() -> String:
	var s := _spawn()
	# Square: from the west sidewalk to a door on the south row, past the west houses and the garden.
	var a := Vector2(270, 230)
	var b := Vector2(1290, 1072)
	var msg := ""
	if not s.on_ground(a) or not s.on_ground(b):
		msg = "test points are not open ground"
	elif s.clear_line(a, b):
		msg = "expected the straight line to be blocked"
	else:
		var legs: PackedVector2Array = s.route(a, b)
		var at := a
		for p in legs:
			if not s.clear_line(at, p):
				msg = "leg %s to %s crosses blocked ground" % [at, p]
				break
			at = p
		if msg == "" and legs[legs.size() - 1] != b:
			msg = "route does not end at the goal"
	s.queue_free()
	return msg


func test_a_house_fades_while_the_player_is_behind_it() -> String:
	PaintedTravel.go("vgb.section.climbing_lane", "vgb.screen.climbing_lane_01", "from_terrace", 0.0)
	var s := _spawn()
	var msg := ""
	if s._fade_cutouts.size() != 3:
		msg = "expected 3 houses that fade, got %d" % s._fade_cutouts.size()
	# In front of the tortilleria (playtest flag 194) and on the stair beside a corner house nothing fades.
	for front_of: Vector2 in [Vector2(512, 380), Vector2(760, 640)]:
		for fc in s._fade_cutouts:
			if s.hides(fc[1], front_of, fc[3]):
				msg = "a house fades for a player in front of it at %s" % front_of
	# The lower side lane leaves the stair behind the coral corner house.
	var coral: Array = []
	for fc in s._fade_cutouts:
		if s.hides(fc[1], Vector2(500, 712), fc[3]):
			coral = fc
	if msg == "" and coral.is_empty():
		msg = "coral corner house is not a fading cutout"
	if msg == "":
		var behind := Vector2(500, 712)
		var front := Vector2(626, 1072)
		if not s.hides(coral[1], behind, coral[3]):
			msg = "player on the side lane at %s is not hidden by the coral house" % behind
		elif s.hides(coral[1], front, coral[3]):
			msg = "player at the lane foot counts as behind the coral house"
		else:
			s.player.position = behind
			for i in 20:
				s._fade_behind(STEP)
			if (coral[0] as Sprite2D).modulate.a > s.BEHIND_ALPHA + 0.01:
				msg = "coral house did not fade (alpha %.2f)" % (coral[0] as Sprite2D).modulate.a
			s.player.position = front
			for i in 20:
				s._fade_behind(STEP)
			if msg == "" and (coral[0] as Sprite2D).modulate.a < 0.99:
				msg = "coral house did not come back solid"
	s.queue_free()
	return msg


## Behind a solid house the player shows faintly through it (the house stays solid); in the open not.
func test_player_shows_faintly_behind_a_house() -> String:
	PaintedTravel.go("vgb.section.main_street", "", "", 0.3)
	var s := _spawn()
	var msg := ""
	var spots := [[Vector2(860, 395), true], [Vector2(740, 215), true], [Vector2(600, 500), false]]
	for spot in spots:
		s.player.position = spot[0]
		for i in 20:
			s._update_ghost(STEP)
		if msg == "" and s.ghost.visible != spot[1]:
			msg = "faint player at %s: %s, covered %.2f" % [spot[0], s.ghost.visible, s.covered(spot[0])]
	for c in s._covers:
		if msg == "" and (c[0] as Sprite2D).modulate.a < 1.0:
			msg = "a house went see-through"
	s.queue_free()
	return msg


## The menu button opens a settings menu in the painted village (it used to drop the player into the
## old test village); the player stands still while it is open, and Escape closes it.
func test_menu_opens_settings_and_stays_in_the_village() -> String:
	var s := _spawn()
	s.touch.menu_pressed.emit()
	var msg := ""
	if not s.menu.visible:
		msg = "menu button did not open the menu; "
	elif s.menu.items.has("load") or s.menu.items.has("reset"):
		msg = "painted menu offers old test village rows %s; " % [s.menu.items]
	if s.is_queued_for_deletion() or not s.is_inside_tree():
		msg += "menu left the painted village; "
	var esc := InputEventKey.new()
	esc.physical_keycode = KEY_ESCAPE
	esc.pressed = true
	s._input(esc)
	if s.menu.visible:
		msg += "Escape did not close the menu; "
	s._unhandled_input(esc)
	if not s.menu.visible:
		msg += "Escape did not open the menu; "
	s.queue_free()
	return msg
