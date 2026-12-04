extends RefCounted
## Testing village movement scene: layer stack (AC-ART-06), camera hookup, conversation framing.

const SCENE := "res://scenes/testing_village/movement_test.tscn"

var tree: SceneTree


func setup(t: SceneTree) -> void:
	tree = t


func _spawn() -> Node:
	var s: Node = load(SCENE).instantiate()
	var repo := ProjectSettings.globalize_path("res://").path_join("..").simplify_path()
	s.content_roots = PackedStringArray([repo.path_join("tests/fixtures/packs"), repo.path_join("content")])
	tree.root.add_child(s)
	return s


func test_layer_stack_and_y_sort() -> String:
	var s := _spawn()
	var b: GridMapBuilder = s.builder
	var msg := ""
	if b.ground.z_index != -20 or b.objects.z_index != 0 or b.overhead.z_index != 20:
		msg += "z order %d/%d/%d; " % [b.ground.z_index, b.objects.z_index, b.overhead.z_index]
	if not b.objects.y_sort_enabled:
		msg += "Objects not y-sorted; "
	if s.player.get_parent() != b.objects:
		msg += "player not in Objects; "
	for t in b.trees:
		if t.get_parent() != b.objects or int(t.position.y) % 32 != 0:
			msg += "tree %s not sorted by its base row; " % t.name
	for n in s.npcs:
		if n.get_parent() != b.objects:
			msg += "npc not in Objects; "
	if b.arches.is_empty():
		msg += "no Overhead piece in the test map; "
	s.queue_free()
	return msg


func test_y_sort_order_around_tree() -> String:
	# A y-sorted parent draws children by global y: feet above a tree base draw behind it,
	# feet below draw in front. The player's y is its feet anchor.
	var s := _spawn()
	await tree.physics_frame
	await tree.physics_frame
	var t: Node2D = s.builder.trees[0]
	var p: PlayerController = s.player
	p.position = Vector2(t.position.x + 16, t.position.y - 30)
	var behind := p.global_position.y < t.global_position.y
	p.position = Vector2(t.position.x + 16, t.position.y + 20)
	var front := p.global_position.y > t.global_position.y
	# The sprite draws upward from the feet, so its whole frame belongs to that sort key.
	var frame_bottom := p.sprite.offset.y + 64
	s.queue_free()
	if not behind or not front:
		return "sort keys behind=%s front=%s" % [behind, front]
	return "" if frame_bottom == 4.0 else "frame extends %.0f px below the anchor, want 4" % frame_bottom


func test_overhead_covers_arch_doorway() -> String:
	var s := _spawn()
	var b: GridMapBuilder = s.builder
	var arch: Sprite2D = b.arches[0]
	var cell := Vector2i(arch.position / 32) + Vector2i(0, 1)
	var walkable: bool = b.ground.get_cell_atlas_coords(cell) != GridMapBuilder.WALL
	var covers := Rect2(arch.position, Vector2(32, 64)).has_point(b.cell_center(cell))
	s.queue_free()
	return "" if walkable and covers else "arch walkable=%s covers=%s" % [walkable, covers]


func test_camera_follows_within_bounds() -> String:
	var s := _spawn()
	await tree.process_frame
	var cam: PixelCamera2D = s.camera
	var msg := ""
	if cam.bounds != Rect2i(0, 0, 40 * 32, 26 * 32):
		msg += "bounds %s; " % cam.bounds
	if cam.target != s.player:
		msg += "camera target; "
	s.player.position = Vector2(600.4, 400.6)
	cam.snap_now()
	if cam.global_position != Vector2(600, 385):
		msg += "camera %s, want (600, 385); " % cam.global_position
	s.queue_free()
	return msg


func test_conversation_framing_with_npc() -> String:
	var s := _spawn()
	await tree.process_frame
	var npc: PlayerController = s.npcs[0]
	s.player.position = npc.position + Vector2(40, 0)
	s.camera.snap_now()
	var r: Dictionary = s.toggle_conversation()
	var msg := ""
	if r.is_empty() or not r["fits"]:
		msg += "framing %s; " % r
	elif not s.camera.is_holding() or not s.panel.visible or s.player.controllable:
		msg += "conversation state not held; "
	s.toggle_conversation()
	if s.camera.is_holding() or s.panel.visible or not s.player.controllable:
		msg += "conversation did not release; "
	s.queue_free()
	return msg
