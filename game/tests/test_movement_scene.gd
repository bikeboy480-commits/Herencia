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
	s.settings_path = ""
	s.saves_root = "user://test_scene_saves"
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
	if b.arches.is_empty() and b.bushes.is_empty():
		msg += "no arch or bush in the test map; "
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


func test_bush_is_solid_and_sorted() -> String:
	# The tileset bush stands in its cell: y-sorted in Objects, base collision blocks walking.
	var s := _spawn()
	await tree.physics_frame
	var b: GridMapBuilder = s.builder
	if b.bushes.is_empty():
		s.queue_free()
		return "no bush in the village"
	var bush: Node2D = b.bushes[0]
	var msg := ""
	if bush.get_parent() != b.objects or int(bush.position.y) % 32 != 0:
		msg += "bush not sorted by its base row; "
	var p: PlayerController = s.player
	p.position = bush.position + Vector2(16, 40)
	for i in 60:
		p.step(Vector2.UP, 1.0 / 60.0)
		await tree.physics_frame
	if p.position.y < bush.position.y - 4:
		msg += "walked through the bush (feet y %.0f, base %.0f); " % [p.position.y, bush.position.y]
	s.queue_free()
	return msg


func test_shoreline_stops_feet_at_drawn_water() -> String:
	# Walking down toward the bottom lake: feet stop where the edge tile's water half starts.
	var s := _spawn()
	await tree.physics_frame
	var p: PlayerController = s.player
	p.position = Vector2(6 * 32 + 16, 22 * 32)
	for i in 120:
		p.step(Vector2.DOWN, 1.0 / 60.0)
		await tree.physics_frame
	var limit := 24 * 32 + 16  # top of the water half of row 24's edge tiles
	var msg := "" if p.position.y <= limit + 1 else "feet at y %.0f, past the shoreline at %d" % [p.position.y, limit]
	s.queue_free()
	return msg


func test_village_uses_pack_tileset() -> String:
	var s := _spawn()
	var b: GridMapBuilder = s.builder
	var msg := ""
	if b.tileset == null or b.tileset.id != "pdp.ts.village":
		return "village tileset not loaded"
	if b.terrain_conflicts != 0:
		msg += "%d cells touch both water and dirt; " % b.terrain_conflicts
	var solid_ok := true
	for y in b.size_cells.y:
		for x in b.size_cells.x:
			var c := Vector2i(x, y)
			var solid_tile := b.tileset.is_solid_coords(b.ground.get_cell_atlas_coords(c))
			if solid_tile != b.is_solid(c):
				solid_ok = false
	if not solid_ok:
		msg += "ground collision does not match the layout; "
	for k in ["reeds", "wildflowers", "tuft", "trail_stones"]:
		if int(b.decals.get(k, 0)) == 0:
			msg += "no %s decals; " % k
	for t in b.trees:
		var spr: Sprite2D = t.get_node("Sprite")
		if not spr.texture is AtlasTexture or spr.texture.get_size() != Vector2(32, 64):
			msg += "tree %s not drawn from the tileset; " % t.name
			break
	for n in s.npcs:
		if not n.sprite_def.is_placeholder and n.sprite.modulate != Color.WHITE:
			msg += "%s tinted; " % n.name
		if n.sprite_def.is_placeholder:
			msg += "%s uses the placeholder sheet; " % n.name
	s.queue_free()
	return msg


func test_water_blocks_and_crossing_is_open() -> String:
	var s := _spawn()
	await tree.physics_frame
	var p: PlayerController = s.player
	var msg := ""
	# Walk right along row 4 into the river (columns 19-20): blocked before it.
	p.position = Vector2(17 * 32 + 16, 5 * 32 - 6)
	for i in 60:
		p.step(Vector2.RIGHT, 1.0 / 60.0)
		await tree.physics_frame
	if p.position.x > 19 * 32:
		msg += "walked into the river (x %.0f); " % p.position.x
	# Row 8 crosses it.
	p.position = Vector2(17 * 32 + 16, 9 * 32 - 6)
	for i in 60:
		p.step(Vector2.RIGHT, 1.0 / 60.0)
		await tree.physics_frame
	if p.position.x < 21 * 32:
		msg += "crossing blocked (x %.0f); " % p.position.x
	s.queue_free()
	return msg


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


func test_menu_save_and_load() -> String:
	var s := _spawn()
	s.saves.delete_slot(s.SAVE_SLOT)
	var msg := ""
	s.player.position = Vector2(200, 300)
	s.player.facing = "left"
	s.state.apply([{"op": "set_counter", "counter": "pdp.ctr.coins", "value": 4}])
	s._on_menu("save")
	if not s.saves.has_slot(s.SAVE_SLOT):
		msg += "menu save wrote nothing %s; " % s.saves.errors
	s.player.position = Vector2(400, 100)
	s.state.reset()
	s._on_menu("load")
	if s.player.position != Vector2(200, 300) or s.player.facing != "left":
		msg += "player at %s %s; " % [s.player.position, s.player.facing]
	if s.state.counters.get("pdp.ctr.coins") != 4:
		msg += "coins %s; " % s.state.counters.get("pdp.ctr.coins")
	s.saves.delete_slot(s.SAVE_SLOT)
	s.queue_free()
	return msg


func test_cast_comes_from_map_content() -> String:
	var s := _spawn()
	var m: Dictionary = s.registry.maps.get(s.MAP_ID, {})
	var msg := ""
	if m.is_empty():
		s.queue_free()
		return "map not loaded"
	if s.npcs.size() != m.get("placements", []).size():
		msg += "npcs %d placements %d; " % [s.npcs.size(), m["placements"].size()]
	for n in s.npcs:
		var p: Dictionary = s.cast_of[n]
		if n.position != GridMapBuilder.feet_of(Vector2i(p["cell"][0], p["cell"][1])):
			msg += "%s at %s; " % [p["id"], n.position]
	var spawn: Array = m["spawns"][0]["cell"]
	if s.player.position != GridMapBuilder.feet_of(Vector2i(spawn[0], spawn[1])):
		msg += "player start %s; " % s.player.position
	# A placement whose conditions fail is hidden, cannot be talked to and does not block.
	var npc: PlayerController = s.npcs[0]
	s.cast_of[npc]["conditions"] = {"op": "flag", "flag": "pdp.flag.bought_bread", "value": true}
	s.refresh_placements()
	s.player.position = npc.position + Vector2(40, 0)
	if npc.visible or npc.collision_layer != 0 or s.nearest_in_range() == npc:
		msg += "conditional placement still present; "
	s.state.apply([{"op": "set_flag", "flag": "pdp.flag.bought_bread", "value": true}])
	s.refresh_placements()
	if not npc.visible or s.nearest_in_range() != npc:
		msg += "placement did not appear when its condition held; "
	s.queue_free()
	return msg


func _spawn_with(roots: Array) -> Node:
	var s: Node = load(SCENE).instantiate()
	var repo := ProjectSettings.globalize_path("res://").path_join("..").simplify_path()
	var r := PackedStringArray()
	for x in roots:
		r.append(repo.path_join(x))
	s.content_roots = r
	s.settings_path = ""
	s.saves_root = "user://test_scene_saves"
	tree.root.add_child(s)
	return s


func _walkers(s: Node, label: String) -> Array:
	return s.review_walkers.filter(func(w): return str(w.name).begins_with(label))


func test_unused_village_sprites_walk_as_villagers() -> String:
	var s := _spawn()
	var msg := ""
	var ids: PackedStringArray = s.villager_sprite_ids()
	if ids != PackedStringArray(["pdp.spr.anciana", "pdp.spr.herrera", "pdp.spr.muchacho"]):
		msg += "villager ids %s; " % [ids]
	var ws := _walkers(s, "Villager")
	if ws.size() != ids.size():
		msg += "%d villagers; " % ws.size()
	for w in ws:
		if w in s.npcs:
			msg += "%s is talkable; " % w.name
		var start: Vector2 = w.position
		var facings := {}
		for i in 900:
			w.tick(1.0 / 60.0)
			facings[w.facing] = true
			if not s.builder.bounds().has_point(w.position) or w.position.distance_to(start) > 100.0:
				msg += "%s left its loop; " % w.name
				break
		if facings.size() != 4:
			msg += "%s facings %s; " % [w.name, facings.keys()]
	s.queue_free()
	return msg


func test_no_review_walkers_without_review_art() -> String:
	# Creatures that characters use are cast members, not review sprites (D-027).
	var s := _spawn()
	var n: int = _walkers(s, "Review").size()
	s.queue_free()
	return "" if n == 0 else "%d review walkers in a normal build" % n


func test_review_sprites_walk_loops() -> String:
	var s := _spawn_with(["tests/fixtures/packs", "content", "tests/fixtures/review_packs"])
	var msg := ""
	if s.review_sprite_ids() != PackedStringArray(["rev.spr.r01"]):
		msg += "review ids %s; " % [s.review_sprite_ids()]
	var found := _walkers(s, "Review")
	if found.size() != 1:
		s.queue_free()
		return msg + "%d walkers" % found.size()
	var w: PatrolWalker = found[0]
	if w.get_parent() != s.builder.objects:
		msg += "walker not in Objects; "
	if w in s.npcs:
		msg += "walker is talkable; "
	var start := w.position
	var facings := {}
	for i in 600:
		w.tick(1.0 / 60.0)
		facings[w.facing] = true
	if facings.size() != 4:
		msg += "facings seen %s; " % [facings.keys()]
	for i in 1200:
		w.tick(1.0 / 60.0)
	if w.position.distance_to(start) > 100.0:
		msg += "walker left its loop; "
	s.queue_free()
	return msg
