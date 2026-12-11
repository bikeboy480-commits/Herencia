extends RefCounted
## The painted gorge (docs/benchmark-scene.md, stage 2): the free-form ground holds the player in,
## the bridge can be crossed both ways, the forager keeps her round, and night comes and goes.

const SCENE := "res://scenes/benchmark/gorge.tscn"

var tree: SceneTree


func setup(t: SceneTree) -> void:
	tree = t


func _spawn() -> Node:
	var s: Node = load(SCENE).instantiate()
	tree.root.add_child(s)
	s.set_process(false)
	return s


func _on_ground(s: Node, p: Vector2) -> bool:
	return Geometry2D.is_point_in_polygon(p, s.outline) or s.nearest_ground(p).distance_to(p) < 0.5


func test_cross_the_bridge_both_ways_by_holding_one_direction() -> String:
	var s := _spawn()
	var msg := ""
	for way in [[Vector2.RIGHT, 660.0], [Vector2.LEFT, 30.0]]:
		var frames := 0
		while absf(s.player.position.x - way[1]) > 4.0 and frames < 60 * 25:
			s.walk(s.player, way[0], 1.0 / 60.0)
			frames += 1
			if not _on_ground(s, s.player.position):
				msg = "left the ground at %s" % s.player.position
		if frames >= 60 * 25:
			msg += "stuck at %s; " % s.player.position
	s.free()
	return msg


func test_nobody_can_walk_off_the_edge() -> String:
	var s := _spawn()
	var rng := RandomNumberGenerator.new()
	rng.seed = 3
	var dir := Vector2.DOWN
	for i in 6000:
		if i % 40 == 0:
			dir = Vector2.from_angle(rng.randf() * TAU)
		s.walk(s.player, dir, 1.0 / 30.0)
		if not _on_ground(s, s.player.position):
			var at: Vector2 = s.player.position
			s.free()
			return "off the edge at %s" % at
	s.free()
	return ""


func test_forager_keeps_her_round_and_night_comes() -> String:
	var s := _spawn()
	var visited := {}
	var darkest := 0.0
	var msg := ""
	for i in 260 * 20:
		s.live(0.05)
		visited[s._stop] = true
		darkest = maxf(darkest, s.dark)
		if not _on_ground(s, s.forager.position):
			msg = "the forager left the ground at %s; " % s.forager.position
	if visited.size() != s.ROUND.size():
		msg += "only %d of %d stops; " % [visited.size(), s.ROUND.size()]
	if darkest < 1.0:
		msg += "no night"
	s.free()
	return msg
