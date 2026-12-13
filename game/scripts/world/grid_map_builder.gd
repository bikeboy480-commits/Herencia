## Builds a map from an ASCII layout: map content (build_map, T-11d) or a test layout
## (build). Used by the testing village scene and by headless tests.
## - With a PackTileset (the pack `tilesets` art, AC-ART-08): corner16 terrain from the
##   layout, animated water, decals, tileset trees and bushes.
## - Without one: generated placeholder art (headless movement tests use this).
##
## Node tree (docs/art-asset-contract.md section 5):
##   <root>
##     Ground        TileMapLayer, z -20, solid cells carry collision on physics layer 1 (world)
##     GroundDetail  TileMapLayer, z -10, decals (tileset maps only)
##     Objects       Node2D, y-sorted, z 0: trees, characters
##     Overhead      Node2D, z 20: pieces that always cover characters
##
## Legend (a map `legend` (D-049) repaints '#', '.', ',' and lowercase letters as tileset terrains):
##   #  solid: wall (placeholder) or water (tileset)     .  grass     ,  dirt path
##   T  1x2 tree: base collision at the bottom of the cell, crown on the cell above
##   O  placeholder: walkable cell under an Overhead arch; tileset: a solid bush prop
##   N  NPC spot (static character, footprint collision)
##   P  player start
##   Any letter passed in `spot_letters` records a named spot (feet position) in `spots`,
##   for scenes that place specific characters there.
class_name GridMapBuilder
extends RefCounted

const TILE := 32
const GRASS := Vector2i(0, 0)
const DIRT := Vector2i(1, 0)
const WALL := Vector2i(2, 0)
## Tree base collision inside its 32x64 region (art contract section 9 example).
const TREE_COLLISION := Rect2i(8, 40, 16, 24)
## Base collision of the tileset bush inside its 32x32 cell.
const BUSH_COLLISION := Rect2i(3, 14, 26, 16)

var root: Node2D
var ground: TileMapLayer
var ground_detail: TileMapLayer
var objects: Node2D
var overhead: Node2D
var size_cells := Vector2i.ZERO
var player_start := Vector2.ZERO
var npc_spots: Array[Vector2] = []
## letter -> feet position, for letters listed in build()'s `spot_letters`.
var spots: Dictionary = {}
## build_map(): spawn id -> feet position, placement id -> feet position.
var spawns: Dictionary = {}
var placement_cells: Dictionary = {}
var trees: Array[Node2D] = []
var arches: Array[Node2D] = []
var bushes: Array[Node2D] = []
var tileset: PackTileset
var layout_rows: PackedStringArray = []
## Cells whose corners touch both water and dirt (drawn as water over grass). Layouts keep
## dirt and water a cell apart, so this stays 0.
var terrain_conflicts := 0
## Decal tile id -> count placed.
var decals: Dictionary = {}
## Scatter tileset decals (maps turn it off with `auto_decals: false`).
var auto_decals := true
## Cells made solid by authored ground tiles (D-041).
var solid_cells: Dictionary = {}
## Authored tiles placed, by layer -> count (D-041).
var tiles_placed: Dictionary = {}
## Per-map terrain legend (D-049): char -> {terrain, solid, surface, rank}. Empty: the
## built-in grass, dirt and water painting.
var legend: Dictionary = {}


func build(layout: PackedStringArray, spot_letters: String = "", pack_tileset: PackTileset = null) -> Node2D:
	tileset = pack_tileset
	layout_rows = layout
	root = Node2D.new()
	root.name = "Map"
	ground = TileMapLayer.new()
	ground.name = "Ground"
	ground.z_index = -20
	ground.tile_set = tileset.tile_set if tileset != null else _make_tileset()
	root.add_child(ground)
	ground_detail = TileMapLayer.new()
	ground_detail.name = "GroundDetail"
	ground_detail.z_index = -10
	ground_detail.tile_set = ground.tile_set
	root.add_child(ground_detail)
	objects = Node2D.new()
	objects.name = "Objects"
	objects.y_sort_enabled = true
	root.add_child(objects)
	overhead = Node2D.new()
	overhead.name = "Overhead"
	overhead.z_index = 20
	root.add_child(overhead)

	size_cells = Vector2i(0, layout.size())
	for y in layout.size():
		var row := layout[y]
		size_cells.x = maxi(size_cells.x, row.length())
		for x in row.length():
			var c := Vector2i(x, y)
			var ch := row[x]
			if tileset == null:
				ground.set_cell(c, 0, WALL if ch == "#" else (DIRT if ch == "," else GRASS))
			var feet := feet_of(c)
			match ch:
				"T":
					trees.append(_add_tree(c))
				"O":
					var piece := _add_arch(c)
					if not piece in bushes:
						arches.append(piece)
				"N":
					npc_spots.append(feet)
				"P":
					player_start = feet
				_:
					if ch in spot_letters:
						spots[ch] = feet
	if tileset != null and not legend.is_empty():
		_paint_legend()
	elif tileset != null:
		_paint_terrain()
		if auto_decals:
			_scatter_decals()
	return root


## Builds a map from content (schemas/maps.schema.json): terrain rows, then `spawns` and
## `placement_cells` hold feet positions by local ID.
func build_map(map_def: Dictionary, pack_tileset: PackTileset = null) -> Node2D:
	var rows := PackedStringArray()
	for r in map_def.get("terrain", []):
		rows.append(str(r))
	auto_decals = bool(map_def.get("auto_decals", true))
	legend = {}
	var legend_list: Array = map_def.get("legend", [])
	for i in legend_list.size():
		var e: Dictionary = legend_list[i]
		legend[str(e.get("char", ""))] = {"terrain": str(e.get("terrain", "")), "rank": i,
			"solid": str(e.get("char", "")) == "#" or bool(e.get("solid", false)),
			"surface": str(e.get("surface", "path" if e.get("char") == "," else "grass")),
			"speed": float(e.get("speed", 1.0)), "cover": e.get("cover", {}), "drop": str(e.get("drop", ""))}
	var node := build(rows, "", pack_tileset)
	if tileset != null:
		for entry in map_def.get("tiles", []):
			for c in entry.get("cells", []):
				place_tile(str(entry.get("tile", "")), _cell(c), bool(entry.get("solid", false)))
	for s in map_def.get("spawns", []):
		spawns[str(s.get("id", ""))] = feet_of(_cell(s.get("cell")))
	var start := str(map_def.get("start", ""))
	if spawns.has(start):
		player_start = spawns[start]
	for p in map_def.get("placements", []):
		placement_cells[str(p.get("id", ""))] = feet_of(_cell(p.get("cell")))
	return node


## Feet position (bottom-center anchor, 6 px above the cell's bottom edge) of a cell.
static func feet_of(c: Vector2i) -> Vector2:
	return Vector2(c.x * TILE + TILE / 2, (c.y + 1) * TILE - 6)


static func _cell(v) -> Vector2i:
	return Vector2i(int(v[0]), int(v[1])) if v is Array and v.size() == 2 else Vector2i.ZERO


func char_at(c: Vector2i) -> String:
	if c.y < 0 or c.y >= layout_rows.size() or c.x < 0 or c.x >= layout_rows[c.y].length():
		return ""
	return layout_rows[c.y][c.x]


func is_solid(c: Vector2i) -> bool:
	var ch := char_at(c)
	return ch == "#" or solid_cells.has(c) or bool(legend.get(ch, {}).get("solid", false))


## Draws tileset tile `tile_id` with its base at cell `c`, on the tile's own layer (D-041):
## ground replaces the painted terrain (optionally solid), ground_detail is a decal, objects
## is a y-sorted prop with the tile's collision, overhead covers characters. Returns the node
## created for objects and overhead tiles (null for the tile layers or an unknown tile).
func place_tile(tile_id: String, c: Vector2i, solid := false) -> Node2D:
	if tileset == null or not tileset.tiles.has(tile_id):
		return null
	var layer := str(tileset.tiles[tile_id].get("layer", ""))
	tiles_placed[layer] = int(tiles_placed.get(layer, 0)) + 1
	match layer:
		"ground":
			ground.set_cell(c, PackTileset.SOURCE, tileset.tile_coords(tile_id))
			if solid and not solid_cells.has(c):
				solid_cells[c] = true
				root.add_child(_solid_body(c))
		"ground_detail":
			ground_detail.set_cell(c, PackTileset.SOURCE, tileset.tile_coords(tile_id))
		"objects":
			var r := tileset.region(tile_id)
			var body := StaticBody2D.new()
			body.name = "Prop_%s_%d_%d" % [tile_id, c.x, c.y]
			body.collision_layer = 1
			body.collision_mask = 0
			body.position = Vector2(c.x * TILE, (c.y + 1) * TILE)
			var spr := Sprite2D.new()
			spr.name = "Sprite"
			spr.centered = false
			spr.texture = tileset.atlas_texture(tile_id)
			spr.offset = Vector2(0, -r.size.y)
			body.add_child(spr)
			for rect in tileset.collision_rects(tile_id):
				var cs := CollisionShape2D.new()
				var rs := RectangleShape2D.new()
				rs.size = Vector2(rect.size)
				cs.shape = rs
				cs.position = Vector2(rect.position) + Vector2(rect.size) / 2.0 - Vector2(0, r.size.y)
				body.add_child(cs)
			objects.add_child(body)
			return body
		"overhead":
			var r := tileset.region(tile_id)
			var spr := Sprite2D.new()
			spr.name = "Over_%s_%d_%d" % [tile_id, c.x, c.y]
			spr.centered = false
			spr.texture = tileset.atlas_texture(tile_id)
			spr.position = Vector2(c.x * TILE, (c.y + 1) * TILE - r.size.y)
			overhead.add_child(spr)
			return spr
	return null


## Ground rules of a cell from the map legend (D-059): walking speed share, ground over the
## feet ({color, height} or {}), and drop direction ("" or "down").
func speed_at(c: Vector2i) -> float:
	return float(legend.get(char_at(c), {}).get("speed", 1.0))


func cover_at(c: Vector2i) -> Dictionary:
	return legend.get(char_at(c), {}).get("cover", {})


func drop_at(c: Vector2i) -> String:
	return str(legend.get(char_at(c), {}).get("drop", ""))


## Footstep surface of a cell: "path" on dirt, "grass" elsewhere.
func surface_at(c: Vector2i) -> String:
	var ch := char_at(c)
	if legend.has(ch):
		return str(legend[ch]["surface"])
	return "path" if ch == "," else "grass"


func cell_of(world_pos: Vector2) -> Vector2i:
	return ground.local_to_map(ground.to_local(world_pos))


## Terrain of a layout cell for the corner16 painter. Cells outside the map copy the nearest
## edge cell, so the border paints without a ring of extra cells.
func terrain_at(c: Vector2i) -> String:
	var cc := Vector2i(clampi(c.x, 0, size_cells.x - 1), clampi(c.y, 0, size_cells.y - 1))
	match char_at(cc):
		"#": return "water"
		",": return "dirt"
	return "grass"


## A grid vertex shows the upper terrain when any of its four cells has it; water wins.
func vertex_terrain(v: Vector2i) -> String:
	var found := "grass"
	for d in [Vector2i(-1, -1), Vector2i(0, -1), Vector2i(-1, 0), Vector2i(0, 0)]:
		var t := terrain_at(v + d)
		if t == "water":
			return "water"
		if t == "dirt":
			found = "dirt"
	return found


## The corner16 block and mask for a cell: {upper, mask, conflict}.
func corner_mask(c: Vector2i) -> Dictionary:
	var corners := [vertex_terrain(c), vertex_terrain(c + Vector2i(1, 0)),
		vertex_terrain(c + Vector2i(0, 1)), vertex_terrain(c + Vector2i(1, 1))]
	var upper := "water" if "water" in corners else ("dirt" if "dirt" in corners else "")
	var mask := 0
	for i in 4:
		if corners[i] == upper:
			mask |= 1 << i
	return {"upper": upper, "mask": mask, "conflict": upper == "water" and "dirt" in corners}


func _paint_terrain() -> void:
	for y in size_cells.y:
		for x in size_cells.x:
			var c := Vector2i(x, y)
			var m := corner_mask(c)
			if m["conflict"]:
				terrain_conflicts += 1
			var coords: Vector2i
			if m["upper"] == "" or m["mask"] == 0:
				coords = _full("grass", Vector2i.ZERO)
			else:
				var block := tileset.block_for("grass", str(m["upper"]))
				coords = tileset.block_coords(block, int(m["mask"]))
				if m["mask"] == 15:
					coords = _full(str(m["upper"]), coords)
			ground.set_cell(c, PackTileset.SOURCE, coords)


## D-049: paints the legend terrains. A grid vertex shows the terrain of the latest-listed
## legend entry among its four cells. A cell whose corners show one terrain gets that
## terrain's full tile; two terrains joined by a corner16 block (in either direction) get the
## block's tile; anything else gets the cell's own full tile, a hard edge. Solid characters
## get a full-cell collision body. Legend maps do not scatter decals.
func _paint_legend() -> void:
	var rank := {}  # terrain -> highest legend index naming it
	for ch in legend:
		var t := str(legend[ch]["terrain"])
		rank[t] = maxi(int(rank.get(t, -1)), int(legend[ch]["rank"]))
	for y in size_cells.y:
		for x in size_cells.x:
			var c := Vector2i(x, y)
			var own := _legend_at(c)
			var corners := [_legend_vertex(c), _legend_vertex(c + Vector2i(1, 0)),
				_legend_vertex(c + Vector2i(0, 1)), _legend_vertex(c + Vector2i(1, 1))]
			var kinds: Array = []
			for k in corners:
				if not k in kinds:
					kinds.append(k)
			var coords := _terrain_full(str(own.get("terrain", "")))
			if kinds.size() == 1:
				coords = _terrain_variant(kinds[0], c)
			elif kinds.size() == 2:
				var a: String = kinds[0]
				var b: String = kinds[1]
				var block := tileset.block_for(a, b)
				var upper := b
				if block.is_empty():
					block = tileset.block_for(b, a)
					upper = a
				if not block.is_empty():
					var mask := 0
					for i in 4:
						if corners[i] == upper:
							mask |= 1 << i
					coords = tileset.block_coords(block, mask)
			else:
				terrain_conflicts += 1
			ground.set_cell(c, PackTileset.SOURCE, coords)
			if bool(own.get("solid", false)) and not solid_cells.has(c):
				solid_cells[c] = true
				root.add_child(_solid_body(c))


## Full-cell tile of a terrain: its full ground tile, else the all-corners tile of a block
## that draws it as the upper terrain.
func _terrain_full(terrain: String) -> Vector2i:
	var t := tileset.full_tile(terrain)
	if not t.is_empty():
		return tileset.tile_coords(str(t["id"]))
	for b in tileset.blocks.values():
		if b.get("upper") == terrain:
			return tileset.block_coords(b, 15)
	return Vector2i.ZERO


## A full tile of `terrain` for cell `c`: weighted variants (tiles that set `weight`) are
## picked deterministically per cell; otherwise the first full tile.
func _terrain_variant(terrain: String, c: Vector2i) -> Vector2i:
	var vs := tileset.full_variants(terrain)
	if vs.size() < 2:
		return _terrain_full(terrain)
	var total := 0.0
	for v in vs:
		total += float(v["weight"])
	var roll := float(_hash(c) % 1000) / 1000.0 * total
	for v in vs:
		roll -= float(v["weight"])
		if roll < 0.0:
			return v["coords"]
	return vs[-1]["coords"]


## Legend char of a cell (edge cells extend past the map), "" when it has none.
func _legend_char(c: Vector2i) -> String:
	var cc := Vector2i(clampi(c.x, 0, size_cells.x - 1), clampi(c.y, 0, size_cells.y - 1))
	var ch := char_at(cc)
	if legend.has(ch):
		return ch
	return _lowest_legend_char()


func _legend_at(c: Vector2i) -> Dictionary:
	return legend.get(_legend_char(c), {})


## The terrain a vertex shows: that of the highest-ranked legend char among its four cells.
func _legend_vertex(v: Vector2i) -> String:
	var best := ""
	for d in [Vector2i(-1, -1), Vector2i(0, -1), Vector2i(-1, 0), Vector2i(0, 0)]:
		var ch := _legend_char(v + d)
		if best == "" or int(legend[ch]["rank"]) > int(legend[best]["rank"]):
			best = ch
	return str(legend[best]["terrain"]) if best != "" else ""


## Props ('T', 'O') stand on the first legend entry's terrain.
func _lowest_legend_char() -> String:
	for ch in legend:
		if int(legend[ch]["rank"]) == 0:
			return ch
	return ""


func _solid_body(c: Vector2i) -> StaticBody2D:
	var body := StaticBody2D.new()
	body.name = "Solid_%d_%d" % [c.x, c.y]
	body.collision_layer = 1
	body.collision_mask = 0
	body.position = cell_center(c)
	var cs := CollisionShape2D.new()
	var rs := RectangleShape2D.new()
	rs.size = Vector2(TILE, TILE)
	cs.shape = rs
	body.add_child(cs)
	return body


func _full(terrain: String, fallback: Vector2i) -> Vector2i:
	var t := tileset.full_tile(terrain)
	return tileset.tile_coords(str(t["id"])) if not t.is_empty() else fallback


## Deterministic decals on the GroundDetail layer: flowers and tufts on open grass, stones on
## the path, reeds on shorelines. Never on spots, trees or overhead cells.
func _scatter_decals() -> void:
	var by_id := {}
	for k in tileset.ids_on_layer("ground_detail"):
		by_id[k] = tileset.tile_coords(k)
	for y in size_cells.y:
		for x in size_cells.x:
			var c := Vector2i(x, y)
			var ch := char_at(c)
			if not ch in [".", ","]:
				continue
			var m := corner_mask(c)
			var roll := _hash(c) % 100
			var pick := ""
			if m["upper"] == "water":
				pick = "reeds" if roll < 30 else ""
			elif ch == "," and m["mask"] == 15:
				pick = "trail_stones" if roll < 12 else ""
			elif m["mask"] == 0:
				pick = "wildflowers" if roll < 5 else ("tuft" if roll < 11 else "")
			if pick != "" and by_id.has(pick):
				ground_detail.set_cell(c, PackTileset.SOURCE, by_id[pick])
				decals[pick] = int(decals.get(pick, 0)) + 1


static func _hash(c: Vector2i) -> int:
	return absi((c.x * 73856093) ^ (c.y * 19349663) ^ 0x5bd1e995) / 7


## Map rectangle in pixels, for the camera.
func bounds() -> Rect2i:
	return Rect2i(Vector2i.ZERO, size_cells * TILE)


func cell_center(c: Vector2i) -> Vector2:
	return Vector2(c * TILE) + Vector2(TILE, TILE) / 2.0


func _make_tileset() -> TileSet:
	var img := Image.create(TILE * 3, TILE, false, Image.FORMAT_RGBA8)
	img.fill_rect(Rect2i(0, 0, TILE, TILE), Color("#70904e"))
	img.fill_rect(Rect2i(2, 3, 2, 2), Color("#a0b66a"))
	img.fill_rect(Rect2i(20, 17, 2, 2), Color("#a0b66a"))
	img.fill_rect(Rect2i(TILE, 0, TILE, TILE), Color("#c69a70"))
	img.fill_rect(Rect2i(TILE + 9, 22, 3, 2), Color("#a17450"))
	img.fill_rect(Rect2i(TILE * 2, 0, TILE, TILE), Color("#737d83"))
	img.fill_rect(Rect2i(TILE * 2, 0, TILE, 3), Color("#acb1ad"))
	img.fill_rect(Rect2i(TILE * 2, TILE - 3, TILE, 3), Color("#48515b"))
	var ts := TileSet.new()
	ts.tile_size = Vector2i(TILE, TILE)
	ts.add_physics_layer()
	ts.set_physics_layer_collision_layer(0, 1)
	ts.set_physics_layer_collision_mask(0, 0)
	var src := TileSetAtlasSource.new()
	src.texture = ImageTexture.create_from_image(img)
	src.texture_region_size = Vector2i(TILE, TILE)
	ts.add_source(src, 0)
	for c in [GRASS, DIRT, WALL]:
		src.create_tile(c)
	var td := src.get_tile_data(WALL, 0)
	td.add_collision_polygon(0)
	var h := TILE / 2.0
	td.set_collision_polygon_points(0, 0, PackedVector2Array([Vector2(-h, -h), Vector2(h, -h), Vector2(h, h), Vector2(-h, h)]))
	return ts


func _add_tree(c: Vector2i) -> Node2D:
	# Origin at the bottom edge of the cell so it y-sorts by its base, like a 1x2 object tile.
	var body := StaticBody2D.new()
	body.name = "Tree_%d_%d" % [c.x, c.y]
	body.collision_layer = 1
	body.collision_mask = 0
	body.position = Vector2(c.x * TILE, (c.y + 1) * TILE)
	var objs := tileset.ids_on_layer("objects") if tileset != null else PackedStringArray()
	if not objs.is_empty():
		var tid := objs[0]
		var r := tileset.region(tid)
		var tspr := Sprite2D.new()
		tspr.name = "Sprite"
		tspr.centered = false
		tspr.texture = tileset.atlas_texture(tid)
		tspr.offset = Vector2(0, -r.size.y)
		body.add_child(tspr)
		for rect in tileset.collision_rects(tid):
			var cs := CollisionShape2D.new()
			var rs := RectangleShape2D.new()
			rs.size = Vector2(rect.size)
			cs.shape = rs
			cs.position = Vector2(rect.position) + Vector2(rect.size) / 2.0 - Vector2(0, r.size.y)
			body.add_child(cs)
		objects.add_child(body)
		return body
	var img := Image.create(TILE, TILE * 2, false, Image.FORMAT_RGBA8)
	img.fill_rect(Rect2i(12, 36, 8, 28), Color("#50392c"))
	img.fill_rect(Rect2i(2, 2, 28, 38), Color("#2d5140"))
	img.fill_rect(Rect2i(6, 6, 10, 10), Color("#466d43"))
	var spr := Sprite2D.new()
	spr.name = "Sprite"
	spr.centered = false
	spr.texture = ImageTexture.create_from_image(img)
	spr.offset = Vector2(0, -TILE * 2)
	body.add_child(spr)
	var shape := CollisionShape2D.new()
	var rect := RectangleShape2D.new()
	rect.size = Vector2(TREE_COLLISION.size)
	shape.shape = rect
	shape.position = Vector2(TREE_COLLISION.position) + Vector2(TREE_COLLISION.size) / 2.0 - Vector2(0, TILE * 2)
	body.add_child(shape)
	objects.add_child(body)
	return body


func _add_arch(c: Vector2i) -> Node2D:
	var over := tileset.ids_on_layer("overhead") if tileset != null else PackedStringArray()
	if not over.is_empty():
		# The release's canopy tile reads as a bush on the ground, so it stands in the cell as
		# a solid, y-sorted prop (playtest 2026-12-05); a true overhead piece needs new art.
		var body := StaticBody2D.new()
		body.name = "Bush_%d_%d" % [c.x, c.y]
		body.collision_layer = 1
		body.collision_mask = 0
		body.position = Vector2(c.x * TILE, (c.y + 1) * TILE)
		var bspr := Sprite2D.new()
		bspr.name = "Sprite"
		bspr.centered = false
		bspr.texture = tileset.atlas_texture(over[0])
		bspr.offset = Vector2(0, -TILE)
		body.add_child(bspr)
		var cs := CollisionShape2D.new()
		var rs := RectangleShape2D.new()
		rs.size = Vector2(BUSH_COLLISION.size)
		cs.shape = rs
		cs.position = Vector2(BUSH_COLLISION.position) + Vector2(BUSH_COLLISION.size) / 2.0 - Vector2(0, TILE)
		body.add_child(cs)
		objects.add_child(body)
		bushes.append(body)
		return body
	var img := Image.create(TILE, TILE * 2, false, Image.FORMAT_RGBA8)
	img.fill_rect(Rect2i(0, 0, TILE, 40), Color("#743b3b"))
	img.fill_rect(Rect2i(0, 36, TILE, 4), Color("#49282d"))
	img.fill_rect(Rect2i(0, 40, 4, 24), Color("#743b3b"))
	img.fill_rect(Rect2i(TILE - 4, 40, 4, 24), Color("#743b3b"))
	var spr := Sprite2D.new()
	spr.name = "Arch_%d_%d" % [c.x, c.y]
	spr.centered = false
	spr.texture = ImageTexture.create_from_image(img)
	spr.position = Vector2(c.x * TILE, (c.y - 1) * TILE)
	overhead.add_child(spr)
	return spr
