## Builds Godot terrain data from the corner16 atlas layout.
##
## Contract: docs/art-asset-contract.md section "Terrain atlas and autotiling".
## A corner16 block is 4x4 tiles. Tile mask = NW*1 + NE*2 + SW*4 + SE*8, where a set bit
## means that corner shows the upper terrain. The tile for mask m sits at (m % 4, m / 4)
## inside the block.
class_name CornerTerrain
extends RefCounted

const NW := 1
const NE := 2
const SW := 4
const SE := 8


static func mask_to_coords(mask: int) -> Vector2i:
	return Vector2i(mask % 4, mask / 4)


static func coords_to_mask(local: Vector2i) -> int:
	return local.y * 4 + local.x


## Creates the 16 tiles of a block in `source` and assigns terrain peering bits.
## `terrain_set` must use TileSet.TERRAIN_MODE_MATCH_CORNERS.
static func apply_block(source: TileSetAtlasSource, origin: Vector2i, terrain_set: int, lower: int, upper: int) -> void:
	for mask in 16:
		var coords := origin + mask_to_coords(mask)
		if not source.has_tile(coords):
			source.create_tile(coords)
		var data := source.get_tile_data(coords, 0)
		data.terrain_set = terrain_set
		data.terrain = upper if mask == 15 else lower
		data.set_terrain_peering_bit(TileSet.CELL_NEIGHBOR_TOP_LEFT_CORNER, upper if mask & NW else lower)
		data.set_terrain_peering_bit(TileSet.CELL_NEIGHBOR_TOP_RIGHT_CORNER, upper if mask & NE else lower)
		data.set_terrain_peering_bit(TileSet.CELL_NEIGHBOR_BOTTOM_LEFT_CORNER, upper if mask & SW else lower)
		data.set_terrain_peering_bit(TileSet.CELL_NEIGHBOR_BOTTOM_RIGHT_CORNER, upper if mask & SE else lower)
