"""Maize fields on the south bank: ChatGPT's layered painting wired as a painted section.

Design: ChatGPT over Claude's Blender guide (tools/art/maize_blender.py), final art approved by Matt 2026-12-24. It sits
straight west of the arrival area. The river path at the top comes from the bridge; the cart track and the footpath on
the right go on into the arrival's grass and maize. The field gate on the left is shut for good. The path beyond the
ditch will go on to the road south, which is not built yet: a works fence closes it until then.

Source (art/painted/maize_fields/chat_v1/): full canvas 2624x1664 layers in exact 2x2 blocks with hard alpha;
stack-order.txt gives the draw order and rebuilds composition-2x.png pixel for pixel. walk-mask.png is Chat's walk mask;
OPEN adds the grass that looks open and STANDS takes out what stands on it. Conversion, palette and layer rules are the
hillside's (build_hillside_lower.py): what nobody can walk behind is painted into the ground, the rest are cut-outs.
The painting already has the village's greener greens (D-080).

    python tools/art/build_maize_fields.py
"""
from __future__ import annotations

import json

import numpy as np
from PIL import Image, ImageDraw

import night_kit
from build_coffee_edge import LAMP, PROPS
from build_hillside_lower import PLAN, half, over, section_palette, snap, write_plan
from build_riverside_west import ROOT, _dump, rects
from build_school_court import LAMP_GLASS

SRC = ROOT / "art/painted/maize_fields/chat_v1"
REL = "assets/painted/maize_fields"
OUT = ROOT / "content/village_greybox" / REL
DATA = ROOT / "content/village_greybox/painted/maize_fields.json"
W, H = 1312, 832
SECTION = "vgb.section.maize_fields"
SCREEN = "vgb.screen.maize_fields_01"
PALETTE = "vgb.palette.maize_fields"

# Cut-outs: layer -> base row (1x). Everything else is painted into the ground.
CUTOUTS = {
    "trunk-mango": 712, "trunk-colorin": 132, "crate": 173, "feed-sack-lower": 182, "feed-sack-upper": 183,
    "washing-line": 164, "wash-basin": 170, "wash-bucket": 171, "scarecrow": 404,
    "maize-418-west-alley": 416, "maize-418-east-alley": 412, "maize-west-front": 494,
    "maize-956-west-alley": 381, "maize-956-east-alley": 381, "maize-east-front": 459,
    "maize-1375-west-alley": 382, "maize-1375-east-alley": 381,
}
CONES = [f"cut-maize-{i:02d}" for i in range(1, 15)]    # each stands on its own lowest row
# The porches can be walked: the walls are ground, the porch roof and its posts stand in front.
# layer -> boxes of the front piece, its base row
PORCHES = {
    "porch-house": ([(865, 86, 1054, 114), (870, 86, 880, 188), (1040, 86, 1048, 188)], 188),
    "sideways-house": ([(572, 40, 621, 90), (595, 40, 612, 158)], 158),
}

# Grass that looks open and is not in Chat's mask: polygons, 1x.
OPEN = [
    [(1086, 170), (1112, 146), (1200, 96), (1312, 88), (1312, 228), (1060, 228)],          # lawn by the arrival
    [(285, 126), (400, 138), (400, 200), (285, 200)],                                      # yard by the shed
    [(626, 108), (788, 108), (788, 200), (626, 200)],                                      # round the washing line
    [(1070, 112), (1108, 112), (1108, 190), (1070, 190)],                                  # along the river path
]
SHUT = [(165, 0, 285, 192), (0, 0, 34, H), (859, 14, 1056, 170)]                       # shed, gate, porch wall
# Feet of what stands on walkable ground: x0, y0, x1, y1.
STANDS = [(293, 160, 326, 175), (333, 168, 367, 185), (366, 124, 388, 134), (641, 158, 667, 172), (731, 158, 741, 167),
          (662, 152, 735, 172), (1060, 396, 1080, 408), (176, 694, 220, 716), (78, 690, 159, 708), (870, 176, 920, 190),
          (956, 168, 1048, 184), (595, 150, 612, 160)]

LAMPS = {"lamp_river": ((1112, 156), False), "lamp_yard": ((392, 196), False), "lamp_planks": ((818, 726), False)}
# The path beyond the ditch goes on to the road south. Until that is built the municipio's works fence closes it.
WORKS = [("street_fence_corrugated_patched", (1262, 800)), ("street_traffic_cone_faded", (1214, 802))]
WORKS_FROM = 1208

SPAWNS = [
    {"id": "start", "at": [700, 214], "facing": "down"},
    {"id": "from_river_path", "at": [1064, 28], "facing": "down"},
    {"id": "from_arrival", "at": [1292, 92], "facing": "left"},
    {"id": "from_arrival_low", "at": [1292, 472], "facing": "left"},
]
EXITS = [
    {"id": "to_river_path", "rect": {"x": 1018, "y": 0, "w": 45, "h": 6}, "to": "vgb.screen.main_street_03",
     "spawn": "from_fields"},
    {"id": "to_arrival", "rect": {"x": 1306, "y": 65, "w": 6, "h": 163}, "to": "vgb.screen.arrival_01",
     "spawn": "from_fields"},
    {"id": "to_arrival_low", "rect": {"x": 1306, "y": 464, "w": 6, "h": 16}, "to": "vgb.screen.arrival_03",
     "spawn": "from_fields"},
]


def stood(im: np.ndarray, foot: tuple[int, int]) -> tuple[np.ndarray, int, int]:
    """A picture on the section canvas, the middle of its lowest rows at `foot`; and how far it moved."""
    ys, xs = np.nonzero(im[..., 3])
    low = xs[ys >= ys.max() - 1]
    dx, dy = foot[0] - int(round((low.min() + low.max()) / 2)), foot[1] - int(ys.max())
    ys, xs, src = ys + dy, xs + dx, im[ys, xs]
    seen = (xs >= 0) & (xs < W) & (ys >= 0) & (ys < H)
    a = np.zeros((H, W, 4), np.uint8)
    a[ys[seen], xs[seen]] = src[seen]
    return a, dx, dy


def walk_mask(cones: list[np.ndarray]) -> np.ndarray:
    im = Image.fromarray(np.asarray(Image.open(SRC / "walk-mask.png").convert("L"))[::2, ::2]).copy()
    d = ImageDraw.Draw(im)
    for poly in OPEN:
        d.polygon(poly, fill=255)
    for x0, y0, x1, y1 in SHUT + STANDS + [(WORKS_FROM, 770, W, H)]:
        d.rectangle((x0, y0, x1 - 1, y1 - 1), fill=0)
    d.rectangle((921, 170, 945, 192), fill=255)         # up to the porch door
    for a in cones:
        ys, xs = np.nonzero(a[..., 3])
        d.rectangle((xs.min() + 6, ys.max() - 16, xs.max() - 6, ys.max()), fill=0)
    for (x, y), _ in LAMPS.values():
        d.rectangle((x - 5, y - 5, x + 5, y + 2), fill=0)
    return np.asarray(im) > 127


def main() -> None:
    order = [l.strip()[:-4] for l in (SRC / "stack-order.txt").read_text(encoding="utf-8-sig").splitlines() if l.strip()]
    layers = {n: half(SRC / "layers" / f"{n}.png") for n in order}
    comp = np.zeros((H, W, 4), np.uint8)
    for a in layers.values():
        over(comp, a)
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    pal, ramps = section_palette(plan, comp, comp)

    ground = np.zeros((H, W, 4), np.uint8)
    cut: dict[str, tuple[np.ndarray, int]] = {}
    overhead = None
    for n, a in layers.items():
        a = snap(a, pal)
        if n in CUTOUTS or n in CONES:
            cut[n] = (a, CUTOUTS.get(n, int(np.nonzero(a[..., 3].any(1))[0].max())))
            continue
        if n == "overhead":
            overhead = a
            continue
        for c, _ in cut.values():                       # over a cut-out it goes onto the cut-out
            over(c, a, c[..., 3] > 0)
        if n in PORCHES:
            boxes, base = PORCHES[n]
            front = np.zeros_like(a)
            for x0, y0, x1, y1 in boxes:
                front[y0:y1, x0:x1] = a[y0:y1, x0:x1]
            cut[f"{n}-front"] = (front, base)
        over(ground, a)
    assert ground[..., 3].min() == 255, "ground has holes"

    pieces = [(n.replace("-", "_"), a, base) for n, (a, base) in cut.items()]
    walk_on = walk_mask([cut[n][0] for n in CONES])
    for i, (name, foot) in enumerate(WORKS):
        im = np.array(Image.open(PROPS / f"{name}.png").convert("RGBA"))
        pieces.append((f"path_works_{i + 1}", stood(snap(im, pal), foot)[0], foot[1]))
    lights = []
    lamp = snap(half(LAMP), pal)
    for name, (foot, mirrored) in LAMPS.items():
        a, dx, dy = stood(lamp[:, ::-1] if mirrored else lamp, foot)
        pieces.append((name, a, foot[1]))
        x0, y0, x1, y1 = LAMP_GLASS
        if mirrored:
            x0, x1 = lamp.shape[1] - x1, lamp.shape[1] - x0
        lights.append({"id": name, "kind": "post", "rect": [x0 + dx, y0 + dy, x1 + dx, y1 + dy], "dark_glass": True})

    OUT.mkdir(parents=True, exist_ok=True)
    for f in OUT.glob("*.png"):
        f.unlink()
    Image.fromarray(ground).save(OUT / "ground.png")
    Image.fromarray(overhead).save(OUT / "overhead.png")
    for n, a, _ in pieces:
        Image.fromarray(a).save(OUT / f"{n}.png")
    cutouts = sorted(({"image": f"{REL}/{n}.png", "base_y": base} for n, _, base in pieces),
                     key=lambda c: (c["base_y"], c["image"]))
    walk = rects(walk_on)
    screen = {
        "id": SCREEN, "section": SECTION, "origin": [0, 0], "size": [W, H],
        "image": f"{REL}/ground.png", "overhead": f"{REL}/overhead.png", "cutouts": cutouts,
        "ground": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1]] for x0, y0, x1, y1 in walk],
        "spawns": SPAWNS, "exits": EXITS, "tags": ["sandbox"],
    }
    screen = night_kit.light_doc({"screens": [screen]}, "maize_fields", lights)["screens"][0]
    doc = {"$schema": "../../../schemas/painted.schema.json", "kind": "painted", "schema_version": "0.1",
           "screens": [screen]}
    DATA.write_text(_dump(doc), encoding="utf-8")
    write_plan(plan, SECTION, SCREEN, (W, H), PALETTE, ramps, ["vgb.section.main_street", "vgb.section.arrival"])
    print("wrote", DATA.relative_to(ROOT), "palette", len(pal), "cutouts", len(cutouts), "walk rects", len(walk))


if __name__ == "__main__":
    main()
