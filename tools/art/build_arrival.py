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
- night.json      windows that glow at night (their dark pixels: glass, doorways, shutter gaps) and warm
                  light pools; this script draws night_glow_NN.png from it and adds each screen's lights

Screens: 01 farm and tiendita, 02 bus stop and fonda, 03 road in and orchard. The fourth cell (agave
edge and pasture) is not painted yet. Until the main street is in the game, a test link joins the
road's north end to the square's main street mouth (square screen 08).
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
    1: {"spawns": [{"id": "from_square", "at": [346, 24], "facing": "down"}],
        "exits": [{"id": "to_square", "rect": {"x": 296, "y": 0, "w": 100, "h": 6},
                   "to": "vgb.screen.square_08", "spawn": "from_arrival"}]},
    2: {"spawns": [{"id": "bus_stop", "at": [204, 200], "facing": "down"}]},
}


# window glow: warm lamplight, how bright the glass core is, and the soft halo round it
GLOW = (255, 156, 64)
GLOW_CORE = 0.75
GLOW_HALO = 0.3
GLOW_DARK = 0.45


def night_glow(g: np.ndarray, windows: list) -> Image.Image:
    """Additive glow layer (section sized): each window's dark pixels, lit in proportion to their own
    shading so the painted glazing bars and shutter boards still read, plus a soft halo."""
    rgb = g[..., :3].astype(np.float32) / 255
    lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    core = np.zeros(lum.shape, np.float32)
    for w in windows:
        x0, y0, x1, y1 = w["rect"]
        dark = lum[y0:y1, x0:x1] < GLOW_DARK
        core[y0:y1, x0:x1] = np.maximum(core[y0:y1, x0:x1], dark * (0.55 + lum[y0:y1, x0:x1]) * w.get("strength", 1.0))
    halo_img = Image.fromarray((np.clip(core, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4))
    halo = np.asarray(halo_img).astype(np.float32) / 255
    a = np.clip(np.maximum(core * GLOW_CORE, halo * GLOW_HALO * 2), 0, 1)
    out = np.zeros(g.shape[:2] + (4,), np.uint8)
    out[..., :3] = GLOW
    out[..., 3] = (a * 255).astype(np.uint8)
    out[a == 0] = 0
    return Image.fromarray(out)


def screen_id(n: int) -> str:
    return f"vgb.screen.arrival_{n:02d}"


def main() -> None:
    ground = Image.open(SRC / "ground.png").convert("RGBA")
    overhead = Image.open(SRC / "overhead.png").convert("RGBA")
    walk = np.asarray(Image.open(SRC / "walk.png").convert("L")) > 127
    bases = json.loads((SRC / "cutouts" / "bases.json").read_text(encoding="utf-8"))
    g = np.asarray(ground)
    night = json.loads((SRC / "night.json").read_text(encoding="utf-8"))
    glow = night_glow(g, night["windows"])
    lit = set()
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
        gl = glow.crop(box)
        if gl.getbbox():
            gl.save(OUT / f"night_glow_{n:02d}.png")
            sc["night_glow"] = f"assets/painted/arrival/night_glow_{n:02d}.png"
        # each light belongs to the first screen holding it, so overlaps do not light twice
        lights = [{"at": [l["at"][0] - ox, l["at"][1] - oy], "radius": l["radius"], "strength": l["strength"]}
                  for l in night["lights"] if l["id"] not in lit
                  and ox <= l["at"][0] < ox + SIZE[0] and oy <= l["at"][1] < oy + SIZE[1]]
        lit |= {l["id"] for l in night["lights"] if ox <= l["at"][0] < ox + SIZE[0] and oy <= l["at"][1] < oy + SIZE[1]}
        if lights:
            sc["lights"] = lights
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
    (PACK / "painted" / "arrival.json").write_text(_dump(doc), encoding="utf-8")

    plan_path = PACK / "world_plan" / "main_village.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    entry = {"id": SECTION, "area": "vgb.area.main_village", "status": "painted", "screens_estimate": 4,
             "links": ["vgb.section.square"], "palette": PALETTE,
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
