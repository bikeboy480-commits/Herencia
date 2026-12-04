## Builds a noncanonical test map from an ASCII layout with placeholder art.
## Used by the testing village movement scene and by headless tests. Real maps will use
## TileSets built from `tilesets` documents (AC-ART-08); this builder only stands in for them.
##
## Node tree (docs/art-asset-contract.md section 5):
##   <root>
##     Ground    TileMapLayer, z -20, walls carry collision on physics layer 1 (world)
##     Objects   Node2D, y-sorted, z 0: trees, characters
##     Overhead  Node2D, z 20: pieces that always cover characters
##
## Legend:
##   #  wall (solid)          .  grass         ,  dirt path
##   T  1x2 tree: base collision 16x24 at the bottom of the cell, canopy on the cell above
##   O  arch: walkable cell with an Overhead piece covering it and the cell above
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

var root: Node2D
var ground: TileMapLayer
var objects: Node2D
var overhead: Node2D
var size_cells := Vector2i.ZERO
var player_start := Vector2.ZERO
var npc_spots: Array[Vector2] = []
## letter -> feet position, for letters listed in build()'s `spot_letters`.
var spots: Dictionary = {}
var trees: Array[Node2D] = []
var arches: Array[Node2D] = []


func build(layout: PackedStringArray, spot_letters: String = "") -> Node2D:
	root = Node2D.new()
	root.name = "Map"
	ground = TileMapLayer.new()
	ground.name = "Ground"
	ground.z_index = -20
	ground.tile_set = _make_tileset()
	root.add_child(ground)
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
			ground.set_cell(c, 0, WALL if ch == "#" else (DIRT if ch == "," else GRASS))
			var feet := Vector2(x * TILE + TILE / 2, (y + 1) * TILE - 6)
			match ch:
				"T":
					trees.append(_add_tree(c))
				"O":
					arches.append(_add_arch(c))
				"N":
					npc_spots.append(feet)
				"P":
					player_start = feet
				_:
					if ch in spot_letters:
						spots[ch] = feet
	return root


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
