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


## D-049: a per-map legend paints tileset terrains by character. Full cells use the full tile,
## two terrains joined by a block use the block, solid legend characters block movement.
func test_map_legend_paints_terrains() -> String:
	var t := _tileset()
	if t == null:
		return "pdp.ts.village not loaded"
	var map := {"id": "tst.map.l", "start": "s", "spawns": [{"id": "s", "cell": [1, 1]}],
		"terrain": ["........", "........", "....,,,,", "....,,,,", "..x.,,,,", "########"],
		"legend": [{"char": ".", "terrain": "grass"}, {"char": "x", "terrain": "grass", "solid": true},
			{"char": ",", "terrain": "dirt"}, {"char": "#", "terrain": "water"}]}
	var b := GridMapBuilder.new()
	b.build_map(map, t)
	var msg := ""
	var full_grass := t.tile_coords(str(t.full_tile("grass")["id"]))
	if b.ground.get_cell_atlas_coords(Vector2i(1, 1)) != full_grass:
		msg += "open grass not the full grass tile; "
	if b.ground.get_cell_atlas_coords(Vector2i(6, 3)) != t.tile_coords(str(t.full_tile("dirt")["id"])):
		msg += "inner dirt not the full dirt tile; "
	var edge := b.ground.get_cell_atlas_coords(Vector2i(3, 2))
	var blk := t.block_for("grass", "dirt")
	var in_block := false
	for mask in 16:
		if t.block_coords(blk, mask) == edge:
			in_block = true
	if not in_block:
		msg += "grass/dirt edge not drawn from the block; "
	if not b.is_solid(Vector2i(2, 4)) or not b.is_solid(Vector2i(0, 5)) or b.is_solid(Vector2i(4, 4)):
		msg += "solid cells wrong; "
	if not b.root.has_node("Solid_2_4"):
		msg += "solid legend cell has no collision body; "
	if b.surface_at(Vector2i(5, 3)) != "path" or b.surface_at(Vector2i(1, 1)) != "grass":
		msg += "surfaces wrong; "
	if not b.decals.is_empty():
		msg += "legend map scattered decals; "
	b.root.free()
	return msg


## D-049: legend terrains with weighted variants mix them per cell, deterministically.
func test_legend_weighted_variants() -> String:
	var t := _tileset()
	if t == null:
		return "pdp.ts.village not loaded"
	var base: Dictionary = t.full_tile("grass")
	var extra := {"id": "grass_w", "origin": base["origin"].duplicate(), "layer": "ground", "terrain": "grass", "weight": 1.0}
	extra["origin"] = t.tiles.get("dirt_a", base)["origin"]  # any existing cell stands in as the variant
	t.tiles["grass_w"] = extra
	var map := {"id": "tst.map.v", "start": "s", "spawns": [{"id": "s", "cell": [0, 0]}],
		"terrain": ["..........", "..........", "..........", ".........."],
		"legend": [{"char": ".", "terrain": "grass"}]}
	var seen := {}
	var first := []
	for run in 2:
		var b := GridMapBuilder.new()
		b.build_map(map, t)
		var cells := []
		for y in 4:
			for x in 10:
				var cc := b.ground.get_cell_atlas_coords(Vector2i(x, y))
				seen[cc] = true
				cells.append(cc)
		if run == 0:
			first = cells
		elif cells != first:
			t.tiles.erase("grass_w")
			return "variant pick is not deterministic"
		b.root.free()
	t.tiles.erase("grass_w")
	return "" if seen.size() == 2 else "variants used: %d" % seen.size()
