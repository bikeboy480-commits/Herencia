extends RefCounted
## Movement and collision, run through Godot physics headless.
## AC-ART-01 (no foot sliding), AC-ART-05 (doorways, corridors, wall sliding), tree bases.

const DT := 1.0 / 60.0
const DOOR := [
	"#########",
	"#.......#",
	"#.......#",
	"####.####",
	"#.......#",
	"#.......#",
	"#########",
]
const CORRIDORS := [
	"##############",
	"#............#",
	"#.##########.#",
	"#............#",
	"#.##########.#",
	"#............#",
	"#.####.#######",
	"#.####.#######",
	"#.####.#######",
	"#.####.#######",
	"#............#",
	"##############",
]
const FIELD := [
	"##########",
	"#........#",
	"#........#",
	"#....T...#",
	"#........#",
	"#........#",
	"##########",
]

var tree: SceneTree
var _roots: Array[Node] = []


func setup(t: SceneTree) -> void:
	tree = t


func _world(layout: Array) -> Dictionary:
	var b := GridMapBuilder.new()
	var map := b.build(PackedStringArray(layout))
	var p := PlayerController.new()
	p.setup(SpriteDef.placeholder(), Tuning.load_section("movement"))
	b.objects.add_child(p)
	tree.root.add_child(map)
	_roots.append(map)
	return {"b": b, "p": p, "map": map}


func _ready_physics() -> void:
	# Let the physics server register the new static shapes.
	await tree.physics_frame
	await tree.physics_frame


func _free() -> void:
	for n in _roots:
		n.queue_free()
	_roots.clear()


func _walk(p: PlayerController, input: Vector2, frames: int) -> void:
	for i in frames:
		p.step(input, DT)


func test_footprint_matches_sprite_data() -> String:
	var w := _world(FIELD)
	var p: PlayerController = w["p"]
	var shape: CollisionShape2D = p.get_node("Footprint")
	var size := (shape.shape as RectangleShape2D).size
	_free()
	if size != Vector2(20, 10) or shape.position != Vector2(0, -5):
		return "footprint %s at %s" % [size, shape.position]
	return ""


func test_sprite_anchor_is_feet() -> String:
	var w := _world(FIELD)
	var p: PlayerController = w["p"]
	var off := p.sprite.offset
	var centered := p.sprite.centered
	_free()
	return "" if off == Vector2(-24, -60) and not centered else "sprite offset %s centered %s" % [off, centered]


func test_open_field_speed_is_tuning_value() -> String:
	var w := _world(FIELD)
	await _ready_physics()
	var p: PlayerController = w["p"]
	p.position = Vector2(48, 60)
	_walk(p, Vector2.RIGHT, 60)
	var dx := p.position.x - 48
	p.position = Vector2(48, 60)
	_walk(p, Vector2(1, 1), 30)
	var dd := p.position.distance_to(Vector2(48, 60))
	_free()
	if absf(dx - 120.0) > 0.5:
		return "1 s right moved %.2f px, want 120" % dx
	return "" if absf(dd - 60.0) < 0.5 else "0.5 s diagonal moved %.2f px, want 60" % dd


func test_walk_cycle_tracks_distance_no_foot_sliding() -> String:
	# AC-ART-01: column changes every 16 px of real displacement; 64 px (2 tiles) per cycle.
	var w := _world(FIELD)
	await _ready_physics()
	var p: PlayerController = w["p"]
	p.position = Vector2(64, 60)
	var start := p.position.x
	# Step A shows from the first moving frame, so its stride starts at distance 0.
	p.step(Vector2.RIGHT, DT)
	var last := p.current_column()
	var changes: Array[float] = [0.0]
	var cols: Array[int] = [last]
	for i in 96:
		p.step(Vector2.RIGHT, DT)
		var c := p.current_column()
		if c != last:
			changes.append(p.position.x - start)
			cols.append(c)
			last = c
	p.step(Vector2.ZERO, DT)
	var stop_col := p.current_column()
	_free()
	if cols.slice(0, 5) != [1, 0, 2, 0, 1]:
		return "column order %s" % [cols]
	for i in range(1, changes.size()):
		if absf(changes[i] - changes[i - 1] - 16.0) > 0.01:
			return "stride %d = %.2f px" % [i, changes[i] - changes[i - 1]]
	if absf(changes[4] - changes[0] - 64.0) > 0.01:
		return "cycle %.2f px, want 64" % (changes[4] - changes[0])
	return "" if stop_col == 0 else "stop column %d" % stop_col


func test_doorway_passes_aligned_and_offset() -> String:
	# AC-ART-05: 20 px footprint through a 32 px doorway. Offsets beyond the 6 px clearance
	# use corner assist (up to corner_assist_px).
	var w := _world(DOOR)
	await _ready_physics()
	var b: GridMapBuilder = w["b"]
	var p: PlayerController = w["p"]
	var door_x := b.cell_center(Vector2i(4, 3)).x
	var msg := ""
	for off in [0, 6, -6, 9, -9, 14, -14]:
		p.position = Vector2(door_x + off, 5 * 32 + 20)
		_walk(p, Vector2.UP, 90)
		if p.position.y > 3 * 32:
			msg += "offset %d stuck at %s; " % [off, p.position]
	_free()
	return msg


func test_corridors_without_snagging() -> String:
	# One-tile corridors, horizontal and vertical. Speed must stay constant along the way.
	var w := _world(CORRIDORS)
	await _ready_physics()
	var b: GridMapBuilder = w["b"]
	var p: PlayerController = w["p"]
	var msg := ""
	# Horizontal corridor row 3, from x cell 1 to 12.
	p.position = Vector2(b.cell_center(Vector2i(1, 3)).x, 4 * 32 - 6)
	var slow := 0
	for i in 200:
		var x0 := p.position.x
		p.step(Vector2.RIGHT, DT)
		if p.position.x < 12 * 32 and p.position.x - x0 < 1.99:
			slow += 1
	if p.position.x < 12 * 32:
		msg += "horizontal corridor stopped at %s; " % p.position
	if slow:
		msg += "horizontal corridor slowed on %d frames; " % slow
	# Vertical corridor column 6, rows 6 to 9.
	p.position = Vector2(b.cell_center(Vector2i(6, 5)).x, 6 * 32 - 6)
	slow = 0
	for i in 90:
		var y0 := p.position.y
		p.step(Vector2.DOWN, DT)
		if p.position.y < 10 * 32 and p.position.y - y0 < 1.99:
			slow += 1
	if p.position.y < 10 * 32 + 10:
		msg += "vertical corridor stopped at %s; " % p.position
	if slow:
		msg += "vertical corridor slowed on %d frames; " % slow
	_free()
	return msg


func test_slides_along_walls() -> String:
	# Diagonal input into a wall keeps moving along it at the axis component of the speed,
	# with no stalls at tile seams.
	var w := _world(DOOR)
	await _ready_physics()
	var p: PlayerController = w["p"]
	p.position = Vector2(48, 32 + 20)  # just below the top wall
	_walk(p, Vector2.UP, 20)
	var y_wall := p.position.y
	var stalls := 0
	var x_start := p.position.x
	for i in 60:
		var x0 := p.position.x
		p.step(Vector2(1, -1), DT)
		if p.position.x - x0 < 1.3:
			stalls += 1
		if p.position.x > 7 * 32 - 20:
			break
	var dx := p.position.x - x_start
	var dy := absf(p.position.y - y_wall)
	_free()
	if dy > 0.1:
		return "moved into the wall by %.2f px" % dy
	if stalls:
		return "stalled on %d frames" % stalls
	return "" if dx > 80 else "slid only %.1f px" % dx


func test_tree_blocks_base_only() -> String:
	# Base collision stops the player below the trunk; the canopy cell above is walkable.
	var w := _world(FIELD)
	await _ready_physics()
	var b: GridMapBuilder = w["b"]
	var p: PlayerController = w["p"]
	var t: Node2D = b.trees[0]
	p.position = Vector2(t.position.x + 16, t.position.y + 40)
	_walk(p, Vector2.UP, 40)
	var blocked_at := p.position.y
	# Approach from above: the player can stand in the canopy area, behind the tree.
	p.position = Vector2(t.position.x + 16, t.position.y - 60)
	_walk(p, Vector2.DOWN, 40)
	var behind_at := p.position.y
	_free()
	if absf(blocked_at - (t.position.y + 10)) > 0.5:
		return "from below stopped at %.2f, want tree base + 10" % (blocked_at - t.position.y)
	if absf(behind_at - (t.position.y - 24)) > 0.5:
		return "from above stopped at %.2f, want tree base - 24" % (behind_at - t.position.y)
	return ""


func test_facing_rules() -> String:
	var cases := [
		[Vector2.ZERO, "left", "left"],
		[Vector2.UP, "down", "up"],
		[Vector2(1, -1).normalized(), "up", "up"],
		[Vector2(1, -1).normalized(), "right", "right"],
		[Vector2(1, -1).normalized(), "down", "right"],
		[Vector2(-0.3, 0.9), "up", "down"],
		# Analog stick: mostly left with a slight tilt must turn, not glide sideways.
		[Vector2(-0.95, -0.2), "up", "left"],
		[Vector2(-0.95, 0.2), "down", "left"],
		[Vector2(0.2, -0.95), "right", "up"],
		[Vector2(0.9, 0.3), "up", "right"],
		# Near the diagonal the current facing holds (no flicker).
		[Vector2(-0.8, -0.6), "up", "up"],
		[Vector2(-0.6, -0.8), "left", "left"],
	]
	for c in cases:
		var got := PlayerController.facing_for(c[0], c[1])
		if got != c[2]:
			return "%s from %s -> %s, want %s" % [c[0], c[1], got, c[2]]
	return ""


func test_look_rules() -> String:
	var cases := [
		[Vector2.ZERO, "up_left", "up_left"],
		[Vector2(1, 1).normalized(), "down", "down_right"],
		[Vector2(-1, -1).normalized(), "left", "up_left"],
		[Vector2(-1, 1).normalized(), "right", "down_left"],
		[Vector2(1, -1).normalized(), "up", "up_right"],
		[Vector2.LEFT, "up_left", "left"],
		# 30 degrees off left: still inside up_left's sector plus hysteresis.
		[Vector2.LEFT.rotated(deg_to_rad(30)), "up_left", "up_left"],
		[Vector2.LEFT.rotated(deg_to_rad(30)), "left", "left"],
		# Analog stick mostly left, slight tilt: plain left from a fresh facing.
		[Vector2(-0.95, -0.2), "down", "left"],
	]
	for c in cases:
		var got := PlayerController.look_for(c[0], c[1])
		if got != c[2]:
			return "%s from %s -> %s, want %s" % [c[0], c[1], got, c[2]]
	return ""


func test_diagonal_rows_drawn_when_present() -> String:
	var tex := ImageTexture.create_from_image(Image.create(144, 512, false, Image.FORMAT_RGBA8))
	var rows8 := {"down": 0, "left": 1, "right": 2, "up": 3, "down_left": 4, "down_right": 5, "up_left": 6, "up_right": 7}
	var d8 := SpriteDef.from_dict({"id": "t8", "animations": {
		"idle": {"rows": rows8, "sequence": [0], "frame_ms": 1000, "loop": true},
		"walk": {"rows": rows8, "sequence": [1, 0, 2, 0], "frame_ms": 133, "advance_px": 16, "loop": true}}}, tex)
	var d4 := SpriteDef.placeholder()
	var got8: Vector2i = d8.frame("walk", "up_right", 1, "up")["coords"]
	if got8 != Vector2i(1, 7):
		return "8-way sheet drew %s for up_right, want row 7" % got8
	var got4: Vector2i = d4.frame("walk", "up_right", 1, "right")["coords"]
	if got4 != Vector2i(1, 2):
		return "4-way sheet drew %s for up_right, want the fallback row 2 (right)" % got4
	var w := _world(FIELD)
	await _ready_physics()
	var p: PlayerController = w["p"]
	p.position = Vector2(100, 100)
	p.setup(d8, {})
	_walk(p, Vector2(1, 1).normalized(), 6)
	var row := p.sprite.frame_coords.y
	var look := p.look
	var facing := p.facing
	p.facing = "left"
	var reset := p.look
	_free()
	if look != "down_right" or row != 5:
		return "walking down-right drew row %d look %s, want row 5 down_right" % [row, look]
	if facing != "down" and facing != "right":
		return "four-way facing %s should stay cardinal" % facing
	return "" if reset == "left" else "setting facing should reset look, got %s" % reset


func test_turn_in_place_keeps_neutral_column() -> String:
	var w := _world(FIELD)
	await _ready_physics()
	var p: PlayerController = w["p"]
	p.turn_in_place_ms = 80.0
	p.position = Vector2(100, 100)
	p.step(Vector2.LEFT, DT)
	var turned := p.facing == "left" and p.current_column() == 0 and p.position == Vector2(100, 100)
	_walk(p, Vector2.LEFT, 6)
	var walked := p.position.x < 100
	_free()
	if not turned:
		return "tap should turn in place with column 0"
	return "" if walked else "holding should walk after turn_in_place_ms"
