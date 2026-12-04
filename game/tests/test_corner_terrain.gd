extends RefCounted

const Corner := preload("res://scripts/art/corner_terrain.gd")
const GRASS := 0
const DIRT := 1

var tree: SceneTree


func setup(t: SceneTree) -> void:
	tree = t


func _make_layer() -> TileMapLayer:
	var ts := TileSet.new()
	ts.tile_size = Vector2i(32, 32)
	ts.add_terrain_set()
	ts.set_terrain_set_mode(0, TileSet.TERRAIN_MODE_MATCH_CORNERS)
	ts.add_terrain(0)
	ts.add_terrain(0)
	var img := Image.create(128, 128, false, Image.FORMAT_RGBA8)
	img.fill(Color.WHITE)
	var src := TileSetAtlasSource.new()
	src.texture = ImageTexture.create_from_image(img)
	src.texture_region_size = Vector2i(32, 32)
	ts.add_source(src, 0)
	Corner.apply_block(src, Vector2i.ZERO, 0, GRASS, DIRT)
	var layer := TileMapLayer.new()
	layer.tile_set = ts
	return layer


func test_mask_layout_round_trip() -> String:
	for m in 16:
		if Corner.coords_to_mask(Corner.mask_to_coords(m)) != m:
			return "mask %d does not round trip" % m
	if Corner.mask_to_coords(10) != Vector2i(2, 2):
		return "mask 10 should sit at (2, 2)"
	return ""


func test_godot_terrain_painting_picks_expected_masks() -> String:
	var layer := _make_layer()
	tree.root.add_child(layer)
	var cells: Array[Vector2i] = []
	for y in 7:
		for x in 7:
			cells.append(Vector2i(x, y))
	# ignore_empty_terrains = false so cells on the edge of the painted area still resolve.
	layer.set_cells_terrain_connect(cells, 0, GRASS, false)
	layer.set_cells_terrain_connect([Vector2i(2, 2), Vector2i(4, 4)], 0, DIRT, false)
	# Painting a cell sets its four corners to dirt. Neighbors share those corners.
	var expect := {
		Vector2i(2, 2): 15,
		Vector2i(1, 2): Corner.NE | Corner.SE,
		Vector2i(3, 2): Corner.NW | Corner.SW,
		Vector2i(2, 1): Corner.SW | Corner.SE,
		Vector2i(2, 3): Corner.NW | Corner.NE,
		Vector2i(1, 1): Corner.SE,
		Vector2i(3, 3): Corner.NW | Corner.SE,
		Vector2i(4, 4): 15,
		Vector2i(4, 3): Corner.SW | Corner.SE,
		Vector2i(0, 0): 0,
		Vector2i(6, 6): 0,
		Vector2i(0, 6): 0,
	}
	var msg := ""
	for cell in expect:
		var got := Corner.coords_to_mask(layer.get_cell_atlas_coords(cell))
		if got != expect[cell]:
			msg += "cell %s mask %d want %d; " % [cell, got, expect[cell]]
	layer.queue_free()
	return msg
