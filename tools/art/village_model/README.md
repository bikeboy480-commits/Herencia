# Whole-village massing model (rough)

One Blender model of the whole main village: ground heights, roads and lanes, building boxes, the screen grid,
area joins, open lots and the ways out. Built areas are traced from their painted screens (the square is kept as built).
Not art: a layout check before new content.

- `village_data.py`: all geometry (edit this). Screen px of the square canvas + height in metres.
- `village_blender.py`: builds the scene, saves `village.blend`, renders game camera + top-down plan.
- `village_compose.py`: grid, area outlines, levels, numbered findings, open lots; optional painted overlay.

```
python3 -m venv /tmp/bpyenv && /tmp/bpyenv/bin/pip install bpy numpy scipy pillow
/tmp/bpyenv/bin/python tools/art/village_model/village_blender.py --scale=0.5 --samples=16 OUT   # ~75 s
python3 tools/art/village_model/village_compose.py OUT [world_raw.png]
```
`world_raw.png` comes from the town-map compose script (painted sections stitched, origin -1200,-760).
