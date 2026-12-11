## An animal with its own business (grey-box trial, docs/village-greybox.md). It feeds and
## wanders around its home, notices the player, and reacts by kind:
##   flock   lifts off when the player comes close, lands elsewhere, comes back
##   grazer  keeps its distance inside its range
##   hunter  stalks the grazer and gives up; slinks away from people
##   thief   waits in its den for dropped food, grabs it and runs home
##   shy     comes out between `out_from` and `out_until`; hides if you approach while moving,
##           carries on if you keep still
## Creatures never talk and never block the player.
class_name CreatureActor
extends RoutineActor

var kind := "flock"
var home := Vector2i.ZERO
var spots: Array[Vector2i] = []
var notice_px := 80.0
var prey := ""
## The hour (0 to 1 of the evening) this creature first comes out.
var out_from := 0.0
var out_until := 1.0
var run_speed := 150.0
var calm_speed := 34.0
var mode := "feed"
## Times the creature has fled, hidden or taken food; for tests.
var fled := 0
var meals := 0
var _calm_s := 0.0
var _air := 0.0
var _land := Vector2.ZERO


func tick(delta: float) -> void:
	if sprite_def == null:
		return
	unchanged_s += delta
	collision_layer = 0
	_calm_s = _calm_s + delta if not _threatened() else 0.0
	match kind:
		"flock": _flock(delta)
		"grazer": _grazer(delta)
		"hunter": _hunter(delta)
		"thief": _thief(delta)
		"shy": _shy(delta)
	cell = world.builder.cell_of(position)
	_item.visible = carrying != ""
	_item.position = Vector2(-5, -14)
	_item.size = Vector2(8, 6)
	z_index = 25 if _air > 0.0 else 0
	sprite.position.y = -roundf(_air)


func _mode(m: String) -> void:
	if mode != m:
		mode = m
		_started = false
	_set_activity(m)


## The player is close enough to matter. Only the shy creature forgives a player who stands still.
func _threatened() -> bool:
	if world.player.position.distance_to(position) > notice_px:
		return false
	return kind != "shy" or world.player_moving() or world.player.position.distance_to(position) < 30.0


func _random_spot() -> Vector2i:
	return spots[world.rng.randi_range(0, spots.size() - 1)]


## Feeds in place (a small nod), then strolls to another spot.
func _potter(delta: float) -> void:
	if not _started:
		_started = true
		_left = world.rng.randf_range(2.0, 5.0)
		_path = []
	if _path.is_empty():
		_left -= delta
		step(Vector2.ZERO, delta)
		_set_activity("feed")
		if _left <= 0.0:
			_left = world.rng.randf_range(2.5, 6.0)
			walk_speed = calm_speed
			walk_to(_random_spot())
			_set_activity("wander")
	else:
		walk_speed = calm_speed
		_walk(delta)


## Runs to the spot that takes it farthest from `from`.
func _bolt(from: Vector2) -> void:
	var best := spots[0]
	var best_d := -1.0
	for s in spots:
		var d := GridMapBuilder.feet_of(s).distance_to(from)
		if d > best_d:
			best_d = d
			best = s
	walk_speed = run_speed
	walk_to(best)
	fled += 1


func _flock(delta: float) -> void:
	if mode == "fly":
		_air = move_toward(_air, 40.0 if position.distance_to(_land) > 60.0 else 0.0, delta * 70.0)
		var d := _land - position
		if d.length() <= 130.0 * delta:
			_stride(_land)
			if _air <= 0.0:
				_mode("feed")
		else:
			_stride(position + d.normalized() * 130.0 * delta)
		return
	if _threatened():
		fled += 1
		_mode("fly")
		var best := _random_spot()
		for s in spots:
			if GridMapBuilder.feet_of(s).distance_to(world.player.position) > 170.0:
				best = s
				if world.rng.randf() < 0.5:
					break
		_land = GridMapBuilder.feet_of(best) + Vector2(world.rng.randf_range(-22, 22), world.rng.randf_range(-12, 6))
		_air = 1.0
		return
	if not _started:
		_started = true
		_left = world.rng.randf_range(0.4, 2.0)
	_left -= delta
	step(Vector2.ZERO, delta)
	if _left <= 0.0:  # hop and peck
		_left = world.rng.randf_range(0.5, 2.5)
		var to := position + Vector2(world.rng.randf_range(-9, 9), world.rng.randf_range(-5, 5))
		if not world.is_blocked(world.builder.cell_of(to)):
			_stride(to)
		_set_activity("hop" if activity == "peck" else "peck")


func _grazer(delta: float) -> void:
	if mode == "flee":
		if _walk(delta):
			_mode("watch")
			_left = 3.0
		return
	if _threatened():
		_mode("flee")
		_bolt(world.player.position)
		return
	if mode == "watch":
		_left -= delta
		step(Vector2.ZERO, delta)
		face_toward(world.player.position)
		if _left <= 0.0:
			_mode("feed")
		return
	_potter(delta)


## Frightened by something other than the player (the hunter's pounce).
func startle(from: Vector2) -> void:
	if mode != "flee":
		_mode("flee")
		_bolt(from)


func _hunter(delta: float) -> void:
	var target: CreatureActor = world.actor(prey)
	if mode != "slink" and _threatened():
		_mode("slink")
		walk_speed = run_speed
		walk_to(home)
		fled += 1
	match mode:
		"slink":
			if _walk(delta) and _calm_s > 5.0:
				_mode("feed")
		"stalk":
			walk_speed = calm_speed * 0.8
			if target.position.distance_to(position) < 70.0:
				_mode("pounce")
				walk_speed = run_speed
				walk_to(target.cell)
				target.startle(position)
			elif _walk(delta):
				walk_to(target.cell)
				if _path.is_empty():
					_mode("feed")
		"pounce":
			if _walk(delta):
				_mode("rest")
				_left = 4.0
		"rest":
			_left -= delta
			step(Vector2.ZERO, delta)
			if _left <= 0.0:
				_mode("slink")
				walk_speed = calm_speed * 2.0
				walk_to(home)
		_:
			if not _started:
				_started = true
				_left = world.rng.randf_range(6.0, 12.0)
			_left -= delta
			step(Vector2.ZERO, delta)
			if _left <= 0.0 and target != null:
				_mode("stalk")
				walk_to(target.cell)


func _thief(delta: float) -> void:
	match mode:
		"dash":
			if not world.has_food():
				_mode("home")
				walk_to(home)
			elif _threatened():
				fled += 1
				_mode("home")
				walk_to(home)
			elif _walk(delta):
				if position.distance_to(world.food_position()) < 40.0:
					world.take_food()
					carrying = "food"
					_item.color = Color("#c66f54")
					meals += 1
				_mode("home")
				walk_to(home)
		"home":
			walk_speed = run_speed
			if _walk(delta):
				_mode("eat" if carrying != "" else "hide")
				_left = 6.0
		"eat":
			_left -= delta
			step(Vector2.ZERO, delta)
			if _left <= 0.0:
				carrying = ""
				_mode("hide")
		_:
			# Waiting by the den: look out, pace, look again.
			if world.has_food() and _calm_s > 2.0:
				_mode("dash")
				walk_speed = run_speed
				walk_to(world.builder.cell_of(world.food_position()))
			else:
				_potter(delta)


func _shy(delta: float) -> void:
	if world.hour < out_from or world.hour >= out_until:
		if not indoors:
			position = GridMapBuilder.feet_of(home)
			_path = []
		_set_indoors(true)
		_set_activity("asleep")
		mode = "feed"
		return
	match mode:
		"flee":
			walk_speed = run_speed
			if _walk(delta):
				_mode("hidden")
				_set_indoors(true)
				world.on_creature_hid(self)
		"hidden":
			if _calm_s > 5.0:
				_set_indoors(false)
				_mode("feed")
		_:
			if indoors:
				_set_indoors(false)
			if _threatened():
				fled += 1
				_mode("flee")
				walk_speed = run_speed
				walk_to(home)
			else:
				_potter(delta)


func snapshot() -> Dictionary:
	var s := super()
	s["mode"] = mode
	return s


func restore(s: Dictionary) -> void:
	super(s)
	mode = "feed" if s["mode"] in ["fly", "flee", "dash", "pounce", "stalk"] else s["mode"]
	_started = false
