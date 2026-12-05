extends RefCounted
## PackTileset: the pack `tilesets` definition as Godot data (AC-ART-08).


func _tileset() -> PackTileset:
	var reg := ContentRegistry.new()
	var repo := ProjectSettings.globalize_path("res://").path_join("..").simplify_path()
	reg.load_roots(PackedStringArray([repo.path_join("content")]))
	return reg.get_tileset("pdp.ts.village")


func test_blocks_and_tiles() -> String:
	var t := _tileset()
	if t == null:
		return "pdp.ts.village not loaded"
	var msg := ""
	var src: TileSetAtlasSource = t.tile_set.get_source(PackTileset.SOURCE)
	for b in t.blocks.values():
		for mask in 16:
			if not src.has_tile(t.block_coords(b, mask)):
				msg += "%s mask %d missing; " % [b["id"], mask]
	var water := t.full_tile("water")
	var wc := t.tile_coords(str(water.get("id", "")))
	if src.get_tile_animation_frames_count(wc) != 3:
		msg += "water frames %d, want 3; " % src.get_tile_animation_frames_count(wc)
	if not is_equal_approx(src.get_tile_animation_frame_duration(wc, 0), 0.22):
		msg += "water frame time; "
	if not t.is_solid_coords(wc):
		msg += "open water not solid; "
	if t.is_solid_coords(t.tile_coords("grass_a")) or t.is_solid_coords(t.tile_coords("dirt_a")):
		msg += "grass or dirt solid; "
	var shore := t.block_coords(t.block_for("grass", "water"), CornerTerrain.NW | CornerTerrain.NE)
	if t.is_solid_coords(shore) or not t.has_collision(shore):
		msg += "shoreline edge should be partly solid; "
	if t.region("tree_a").size != Vector2i(32, 64):
		msg += "tree region %s; " % t.region("tree_a").size
	if t.collision_rects("tree_a").is_empty():
		msg += "tree has no base collision; "
	if t.ids_on_layer("overhead").is_empty() or t.ids_on_layer("ground_detail").size() < 4:
		msg += "overhead or decal tiles missing; "
	return msg


func test_corner_peering_matches_mask() -> String:
	var t := _tileset()
	var src: TileSetAtlasSource = t.tile_set.get_source(PackTileset.SOURCE)
	var b := t.block_for("grass", "water")
	var water := t.terrains.find("water")
	var data := src.get_tile_data(t.block_coords(b, CornerTerrain.NW | CornerTerrain.SE), 0)
	var nw := data.get_terrain_peering_bit(TileSet.CELL_NEIGHBOR_TOP_LEFT_CORNER)
	var ne := data.get_terrain_peering_bit(TileSet.CELL_NEIGHBOR_TOP_RIGHT_CORNER)
	return "" if nw == water and ne != water else "peering bits nw=%d ne=%d" % [nw, ne]
