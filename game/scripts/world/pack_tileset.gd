## A pack `tilesets` definition turned into Godot data (AC-ART-08).
## Contract: docs/art-asset-contract.md sections 4 (corner16 blocks), 5 (layers) and 9 (format).
##
## - `tile_set` holds one atlas source (id 0) with every corner16 block (Match Corners
##   terrain set 0, peering bits from CornerTerrain) and every 1x1 ground and ground_detail
##   tile. Animated tiles get Godot atlas animation (frames to the right of the origin).
## - Full cells of a `solid` terrain (water by default) carry a full-cell collision polygon on
##   physics layer 1 (world); its edge tiles are solid in each quadrant that shows water.
## - Multi-cell `objects` tiles (trees) and `overhead` tiles are not TileSet tiles: maps place
##   them as sprites with region(), so they y-sort as one piece.
class_name PackTileset
extends RefCounted

const SOURCE := 0
const SOLID_TERRAINS := ["water"]
## corner16 art fills the whole quadrant of each corner that shows the upper terrain (a
## quarter circle when only one corner does), so edge tiles of a solid terrain are solid in
## those quadrants and feet stop at the drawn shoreline.

var id := ""
var tile := 32
var texture: Texture2D
var terrains: PackedStringArray = []
## block id -> definition
var blocks: Dictionary = {}
## tile id -> definition
var tiles: Dictionary = {}
var tile_set: TileSet
## Atlas coords of tiles that are solid over the whole cell.
var _full_solid: Dictionary = {}


static func from_dict(d: Dictionary, tex: Texture2D) -> PackTileset:
	var t := PackTileset.new()
	t.id = str(d.get("id", ""))
	t.tile = int(d.get("tile_size", 32))
	t.texture = tex
	t.terrains = PackedStringArray(d.get("terrains", []))
	for b in d.get("blocks", []):
		t.blocks[str(b["id"])] = b
	for e in d.get("tiles", []):
		t.tiles[str(e["id"])] = e
	t._build()
	return t


## The corner16 block that draws `upper` over `lower`, or {}.
func block_for(lower: String, upper: String) -> Dictionary:
	for b in blocks.values():
		if b.get("lower") == lower and b.get("upper") == upper:
			return b
	return {}


## Atlas coords of the tile for `mask` (NW 1, NE 2, SW 4, SE 8) in a block.
func block_coords(block: Dictionary, mask: int) -> Vector2i:
	return _origin(block) + CornerTerrain.mask_to_coords(mask)


## The first 1x1 ground tile whose terrain is `terrain`, or {}.
func full_tile(terrain: String) -> Dictionary:
	for e in tiles.values():
		if e.get("terrain") == terrain and e.get("layer") == "ground":
			return e
	return {}


## Full-cell ground tiles of `terrain` to pick from: the first one (weight 1 unless it sets
## one) plus every other tile of that terrain that sets `weight`. [{coords, weight}].
func full_variants(terrain: String) -> Array:
	var out: Array = []
	for e in tiles.values():
		if e.get("terrain") != terrain or e.get("layer") != "ground":
			continue
		if out.is_empty() or e.has("weight"):
			out.append({"coords": _origin(e), "weight": float(e.get("weight", 1.0))})
	return out


func tile_coords(tile_id: String) -> Vector2i:
	return _origin(tiles.get(tile_id, {}))


## Pixel rectangle of a tile (all its cells; first animation frame).
func region(tile_id: String) -> Rect2i:
	var e: Dictionary = tiles.get(tile_id, {})
	var size: Array = e.get("size", [1, 1])
	return Rect2i(_origin(e) * tile, Vector2i(int(size[0]), int(size[1])) * tile)


func atlas_texture(tile_id: String) -> AtlasTexture:
	var a := AtlasTexture.new()
	a.atlas = texture
	a.region = Rect2(region(tile_id))
	return a


## Collision rectangles of a tile, in pixels inside its region.
func collision_rects(tile_id: String) -> Array[Rect2i]:
	var out: Array[Rect2i] = []
	for c in tiles.get(tile_id, {}).get("collision", []):
		out.append(Rect2i(int(c["x"]), int(c["y"]), int(c["w"]), int(c["h"])))
	return out


func ids_on_layer(layer: String) -> PackedStringArray:
	var out := PackedStringArray()
	for k in tiles:
		if tiles[k].get("layer") == layer:
			out.append(k)
	out.sort()
	return out


## True when the tile at `coords` is solid over the whole cell (open water).
func is_solid_coords(coords: Vector2i) -> bool:
	return _full_solid.has(coords)


## True when the tile has any collision (open water or a shoreline corner).
func has_collision(coords: Vector2i) -> bool:
	var src: TileSetAtlasSource = tile_set.get_source(SOURCE)
	return src.has_tile(coords) and src.get_tile_data(coords, 0).get_collision_polygons_count(0) > 0


func _origin(e: Dictionary) -> Vector2i:
	var o: Array = e.get("origin", [0, 0])
	return Vector2i(int(o[0]), int(o[1]))


func _build() -> void:
	tile_set = TileSet.new()
	tile_set.tile_size = Vector2i(tile, tile)
	tile_set.add_physics_layer()
	tile_set.set_physics_layer_collision_layer(0, 1)
	tile_set.set_physics_layer_collision_mask(0, 0)
	tile_set.add_terrain_set()
	tile_set.set_terrain_set_mode(0, TileSet.TERRAIN_MODE_MATCH_CORNERS)
	for i in terrains.size():
		tile_set.add_terrain(0)
		tile_set.set_terrain_name(0, i, terrains[i])
	var src := TileSetAtlasSource.new()
	src.texture = texture
	src.texture_region_size = Vector2i(tile, tile)
	tile_set.add_source(src, SOURCE)
	for b in blocks.values():
		CornerTerrain.apply_block(src, _origin(b), 0, terrains.find(str(b["lower"])), terrains.find(str(b["upper"])))
	for k in tiles:
		var e: Dictionary = tiles[k]
		if not e.get("layer") in ["ground", "ground_detail"]:
			continue
		var c := _origin(e)
		if not src.has_tile(c):
			src.create_tile(c)
		var anim: Dictionary = e.get("animation", {})
		if not anim.is_empty():
			var frames := int(anim.get("frames", 1))
			src.set_tile_animation_columns(c, frames)
			src.set_tile_animation_frames_count(c, frames)
			for f in frames:
				src.set_tile_animation_frame_duration(c, f, float(anim.get("frame_ms", 200)) / 1000.0)
		var data := src.get_tile_data(c, 0)
		if e.has("terrain"):
			data.terrain_set = 0
			data.terrain = terrains.find(str(e["terrain"]))
			if str(e["terrain"]) in SOLID_TERRAINS:
				_add_full_collision(data)
				_full_solid[c] = true
	# The plain upper tile of a block (mask 15) of a solid terrain is solid; edge tiles are
	# solid in the corners that show it.
	for b in blocks.values():
		if not str(b["upper"]) in SOLID_TERRAINS:
			continue
		_add_full_collision(src.get_tile_data(block_coords(b, 15), 0))
		_full_solid[block_coords(b, 15)] = true
		for mask in range(1, 15):
			_add_corner_collision(src.get_tile_data(block_coords(b, mask), 0), mask)


func _add_corner_collision(data: TileData, mask: int) -> void:
	var h := tile / 2.0
	var corners := {CornerTerrain.NW: Vector2(-1, -1), CornerTerrain.NE: Vector2(1, -1),
		CornerTerrain.SW: Vector2(-1, 1), CornerTerrain.SE: Vector2(1, 1)}
	var single := mask in [CornerTerrain.NW, CornerTerrain.NE, CornerTerrain.SW, CornerTerrain.SE]
	for bit in corners:
		if not mask & bit:
			continue
		var d: Vector2 = corners[bit]
		var corner := d * h
		var pts := PackedVector2Array([corner, Vector2(0, corner.y), Vector2.ZERO, Vector2(corner.x, 0)])
		if single:
			# Quarter circle: a triangle from the tile corner along its two edges.
			pts = PackedVector2Array([corner, Vector2(0, corner.y), Vector2(corner.x, 0)])
		var i := data.get_collision_polygons_count(0)
		data.add_collision_polygon(0)
		data.set_collision_polygon_points(0, i, pts)


func _add_full_collision(data: TileData) -> void:
	if data.get_collision_polygons_count(0) > 0:
		return
	data.add_collision_polygon(0)
	var h := tile / 2.0
	data.set_collision_polygon_points(0, 0, PackedVector2Array([Vector2(-h, -h), Vector2(h, -h), Vector2(h, h), Vector2(-h, h)]))
