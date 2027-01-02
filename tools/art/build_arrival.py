"""Builds the painted arrival area (vgb.section.arrival) from its one section canvas.

    python tools/art/build_arrival.py

The arrival area (bus stop, farm, tiendita, fonda, road in, milpa, orchard, pasture) is painted one screen at a
time by ChatGPT over a 3D blockout guide at the game camera, each painting continuing its neighbours'
locked edge pixels, then converted to 1x in the arrival palette (herencia-content
art-src/main_village/arrival/). art/painted/arrival/ holds the section layers (1344 x 736; row 0 is
row 1056 of the main street section canvas):

- ground.png      the paintings, joined (shared strips are pixel identical)
- overhead.png    pieces always drawn over people (the welcome arch's band)
- walk.png        where feet may go (white), on a 4 px grid
- cutouts/*.png   masks of painted things people walk behind; cutouts/bases.json gives each base row
- normal_model.png  surface normals (x right, y up, z out) rendered from the 3D blockout at the game camera
                  (herencia-content art-src/main_village/arrival/blockout/normals.py), without tree canopies;
                  this script shapes trees from their painted cutouts and writes normal_NN.png (D-068 step 2)
- night.json      what lights up at night (night_kit.py draws the glow and places the lights)

Screens: 01 farm and tiendita, 02 bus stop and fonda, 03 road in and orchard. The fourth cell (agave
edge and pasture) is screen 04. The road's north end leads up the main street (tools/art/build_main_street.py).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools" / "art"))
from build_square import rects, _spans, _dump  # noqa: E402

SRC = REPO / "art" / "painted" / "arrival"
PACK = REPO / "content" / "village_greybox"
OUT = PACK / "assets" / "painted" / "arrival"
SECTION = "vgb.section.arrival"
PALETTE = "vgb.palette.arrival"
SIZE = (688, 384)
OVERLAP = 32
# screen number -> origin in the section canvas
CELLS = {1: (0, 0), 2: (656, 0), 3: (0, 352), 4: (656, 352)}
# which screen holds each cutout (by mask name prefix = guide screen id)
CUT_SCREEN = {"c3r7": 1, "c4r7": 2, "c3r8": 3, "c4r8": 4}

EXTRA = {
    1: {"spawns": [{"id": "from_main_street", "at": [346, 24], "facing": "down"},
                   {"id": "from_fields", "at": [14, 88], "facing": "right"}],
        "exits": [{"id": "to_main_street", "rect": {"x": 296, "y": 0, "w": 100, "h": 6},
                   "to": "vgb.screen.main_street_03", "spawn": "from_arrival"},
                  # the grass behind the farmhouse goes on west to the maize fields
                  {"id": "to_fields", "rect": {"x": 0, "y": 20, "w": 6, "h": 180},
                   "to": "vgb.screen.maize_fields_01", "spawn": "from_arrival"}]},
    # so does the footpath through the farm's own maize
    3: {"spawns": [{"id": "from_fields", "at": [18, 120], "facing": "right"},
                   {"id": "from_road_south", "at": [346, 358], "facing": "up"}],
        "exits": [{"id": "to_fields", "rect": {"x": 0, "y": 112, "w": 6, "h": 16},
                   "to": "vgb.screen.maize_fields_01", "spawn": "from_arrival_low"},
                  # the road and the orange trees go on south to the highway
                  {"id": "to_road_south", "rect": {"x": 260, "y": 378, "w": 396, "h": 6},
                   "to": "vgb.screen.road_south_01", "spawn": "from_arrival"}]},
    # and the cart track goes on down through the pasture
    4: {"spawns": [{"id": "from_road_south", "at": [382, 358], "facing": "up"}],
        "exits": [{"id": "to_road_south", "rect": {"x": 56, "y": 378, "w": 602, "h": 6},
                   "to": "vgb.screen.road_south_01", "spawn": "from_pasture"}]},
    2: {"spawns": [{"id": "bus_stop", "at": [204, 200], "facing": "down"}]},
}


# normals (D-068 step 2), as in build_main_street: walls face the camera and a little down the screen
N_WALL = (0.0, -0.447, 0.894)
# painted pieces that stand upright whatever the blockout says (thin, or moved by the painter)
UPRIGHT = {"c3r7_pole", "c3r7_cross", "c3r8_arch_pier_w", "c3r8_arch_pier_e", "c4r7_ramada_post",
           "c3r8_maize_south"}
# tree cutouts: canopy shaped as a dome over the painted crown, trunk upright
TREES = {"c3r7_jacaranda", "c3r8_tree1", "c3r8_tree2", "c3r8_tree3", "c3r8_tree4", "c3r8_tree5", "c4r8_huizache"}
TRUNK_SHARE = 0.25          # bottom share of a tree cutout's height that is trunk


def encode_normal(n) -> np.ndarray:
    return np.round((np.asarray(n, np.float32) + 1) / 2 * 255).astype(np.uint8)


def normal_map(masks: dict) -> Image.Image:
    """The blockout's normals, with upright pieces facing the camera and tree crowns as domes over the
    painted crown (ChatGPT moved some trees off the guide)."""
    n = np.asarray(Image.open(SRC / "normal_model.png").convert("RGB")).copy()
    for name, m in masks.items():
        if name in UPRIGHT:
            n[m] = encode_normal(N_WALL)
        elif name in TREES:
            ys, xs = np.nonzero(m)
            y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            trunk = y1 - (y1 - y0) * TRUNK_SHARE
            crown = m & (np.arange(m.shape[0])[:, None] < trunk)
            cy = (y0 + trunk) / 2
            ry, rx = max((trunk - y0) / 2, 1), max((x1 - x0) / 2, 1)
            cx = (x0 + x1) / 2
            yy, xx = np.nonzero(crown)
            u, v = (xx + 0.5 - cx) / rx, (yy + 0.5 - cy) / ry
            w = np.sqrt(np.clip(1 - u * u - v * v, 0, 1)) + 0.3
            vec = np.stack([u, -v, w], -1)
            vec /= np.linalg.norm(vec, axis=-1, keepdims=True)
            n[m & ~crown] = encode_normal(N_WALL)
            n[yy, xx] = np.round((vec + 1) / 2 * 255).astype(np.uint8)
    out = np.dstack([n, np.full(n.shape[:2], 255, np.uint8)])
    return Image.fromarray(out)


def screen_id(n: int) -> str:
    return f"vgb.screen.arrival_{n:02d}"


def main() -> None:
    ground = Image.open(SRC / "ground.png").convert("RGBA")
    overhead = Image.open(SRC / "overhead.png").convert("RGBA")
    walk = np.asarray(Image.open(SRC / "walk.png").convert("L")) > 127
    bases = json.loads((SRC / "cutouts" / "bases.json").read_text(encoding="utf-8"))
    g = np.asarray(ground)
    normal = normal_map({name: np.asarray(Image.open(SRC / "cutouts" / f"{name}.png").convert("RGBA"))[..., 3] > 0
                         for name in bases})
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.png"):
        old.unlink()

    screens = []
    for n, (ox, oy) in CELLS.items():
        box = (ox, oy, ox + SIZE[0], oy + SIZE[1])
        ground.crop(box).save(OUT / f"screen_{n:02d}.png")
        sc = {"id": screen_id(n), "section": SECTION, "origin": [ox, oy], "size": list(SIZE),
              "image": f"assets/painted/arrival/screen_{n:02d}.png"}
        ov = overhead.crop(box)
        # every screen gets an overhead layer (empty is fine) so the seam check compares like with like
        ov.save(OUT / f"overhead_{n:02d}.png")
        sc["overhead"] = f"assets/painted/arrival/overhead_{n:02d}.png"
        normal.crop(box).save(OUT / f"normal_{n:02d}.png")
        sc["normal"] = f"assets/painted/arrival/normal_{n:02d}.png"
        cutouts = []
        for name, base in sorted(bases.items(), key=lambda kv: kv[1]):
            if CUT_SCREEN[name.split("_")[0]] != n:
                continue
            m = np.asarray(Image.open(SRC / "cutouts" / f"{name}.png").convert("RGBA"))[..., 3] > 0
            sub = m[oy:oy + SIZE[1], ox:ox + SIZE[0]]
            local = np.zeros((SIZE[1], SIZE[0], 4), np.uint8)
            local[sub] = g[oy:oy + SIZE[1], ox:ox + SIZE[0]][sub]
            Image.fromarray(local).save(OUT / f"front_{name}.png")
            cutouts.append({"image": f"assets/painted/arrival/front_{name}.png", "base_y": base - oy})
        if cutouts:
            sc["cutouts"] = cutouts
        sc["ground"] = [[[x0, y0], [x1 - 1, y0], [x1 - 1, y1 - 1], [x0, y1 - 1]]
                        for x0, y0, x1, y1 in rects(walk[oy:oy + SIZE[1], ox:ox + SIZE[0]])]
        sc.update(EXTRA.get(n, {}))
        screens.append(sc)

    doc = {"$schema": "../../../schemas/painted.schema.json", "kind": "painted", "schema_version": "0.1",
           "screens": screens}
    import night_kit  # lit windows and lamps (art/painted/arrival/night.json)
    night_kit.light_doc(doc, "arrival")
    (PACK / "painted" / "arrival.json").write_text(_dump(doc), encoding="utf-8")

    plan_path = PACK / "world_plan" / "main_village.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    entry = {"id": SECTION, "area": "vgb.area.main_village", "status": "painted", "screens_estimate": 4,
             "links": ["vgb.section.main_street", "vgb.section.maize_fields", "vgb.section.road_south"], "palette": PALETTE,
             "screens": [{"id": s["id"], "origin": s["origin"]} for s in screens]}
    # replaced where it stands, so rebuilding one section never reorders the plan
    ids = [s["id"] for s in plan["sections"]]
    if SECTION in ids:
        plan["sections"][ids.index(SECTION)] = entry
    else:
        plan["sections"].append(entry)
    village = next(p for p in plan["palettes"] if p["id"] == "vgb.palette.village")
    extra = json.loads((SRC / "palette-extra.json").read_text(encoding="utf-8"))["ramps"]
    plan["palettes"] = [p for p in plan["palettes"] if p["id"] != PALETTE] + [
        {"id": PALETTE, "base": village["id"], "ramps": village["ramps"] + extra}]
    joins = [j for j in plan.get("joins", []) if not j["id"].startswith("vgb.join.arrival_")]
    by = {n: s for n, s in zip(CELLS, screens)}
    for a, b, edge in ((1, 2, "east"), (1, 3, "south"), (2, 4, "south"), (3, 4, "east")):
        sa = by[a]
        ax, ay = sa["origin"]
        prof = walk[ay:ay + SIZE[1], ax + SIZE[0] - OVERLAP // 2] if edge == "east" \
            else walk[ay + SIZE[1] - OVERLAP // 2, ax:ax + SIZE[0]]
        joins.append({"id": f"vgb.join.arrival_{a:02d}_{b:02d}", "a": sa["id"], "b": by[b]["id"], "edge": edge,
                      "overlap": OVERLAP, "first": "a", "walk": _spans(prof)})
    plan["joins"] = sorted(joins, key=lambda j: j["id"])  # id order, so every builder writes the same file
    plan_path.write_text(_dump(plan), encoding="utf-8")
    print(f"{len(screens)} screens, {sum(len(s['ground']) for s in screens)} walk rects, "
          f"{sum(len(s.get('cutouts', [])) for s in screens)} cutouts, {len(joins)} joins in plan")


if __name__ == "__main__":
    main()
