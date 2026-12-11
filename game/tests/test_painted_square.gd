extends RefCounted
## Painted square, screen 1 (game/scenes/painted_square): the painting and its in-front pieces
## line up, everyone stays inside the walk outline through a whole day and night, and the night
## lighting comes on and goes off again.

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


func test_painting_and_front_pieces_share_one_size() -> String:
	for f in ["screen_01.png", "night_glow.png", "front_pole.png", "front_lamp.png", "front_stalls.png"]:
		var tex: Texture2D = load("res://assets/painted_square/" + f)
		if tex == null or Vector2i(tex.get_size()) != Vector2i(688, 384):
			return "%s is not 688x384" % f
	return ""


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
			if not Geometry2D.is_point_in_polygon(p, s.outline) and s.nearest_ground(p).distance_to(p) > 0.5:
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
