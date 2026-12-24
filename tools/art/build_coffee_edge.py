"""Coffee edge: ChatGPT's layered painting wired as a painted section.

Design: ChatGPT over Claude's Blender guide (tools/art/coffee_blender.py). It sits straight east of the square and of
main street's top road, uphill from the school. The top path goes on to the cemetery, the bottom path to the log steps.

Source (art/painted/coffee_edge/chat_v1/): full canvas 2624x1664 layers with hard alpha; stack-order.txt gives the draw
order and rebuilds composition-2x.png; stairs-mask.png holds the two flights. walk.png (1x) is Chat's walk mask widened
to the painted edge of the roads, with the drying beds and the stairs' cheeks taken out.
Conversion, palette and layer rules are the hillside's (build_hillside_lower.py): what nobody can walk behind is painted
into the ground, the rest are cut-outs. The coffee rows and the low wall climb, so they are cut into short pieces with a
base row each (SLICED). The painting already has the village's greener greens (D-080); only the big fig was still
yellow, so its crown turns olive (FIG).

    python tools/art/build_coffee_edge.py
"""
from __future__ import annotations

import json

import numpy as np
from PIL import Image
from scipy import ndimage

import night_kit
from greens import greener
from build_hillside_lower import PLAN, half, over, section_palette, snap, write_plan
from build_riverside_west import ROOT, _dump, rects
from build_school_court import LAMP_GLASS

SRC = ROOT / "art/painted/coffee_edge/chat_v1"
WALK = ROOT / "art/painted/coffee_edge/walk.png"
LAMP = ROOT / "art/painted/school_court/chat_v1/lights/street-lamp.png"
PROPS = ROOT / "content/village_greybox/assets/painted/props"
REL = "assets/painted/coffee_edge"
OUT = ROOT / "content/village_greybox" / REL
DATA = ROOT / "content/village_greybox/painted/coffee_edge.json"
W, H = 1312, 832
SECTION = "vgb.section.coffee_edge"
SCREEN = "vgb.screen.coffee_edge_01"
PALETTE = "vgb.palette.coffee_edge"

# Cut-outs: layer -> base row (1x). Everything else is painted into the ground.
CUTOUTS = {
    "trunk-market-fig": 342, "trunk-guarumo": 178, "trunk-avocado": 299, "trunk-banana-corn": 520,
    "house-yellow-flowers-left": 375, "house-blue": 384, "bench": 362, "farmhouse-flower-pot": 266,
    "patio-rake-west": 570, "patio-harvest-basket": 627, "patio-sacks-front": 628, "washing-tank-east": 568,
    "mill-coffee": 600, "mill-rake": 584,
}
# Cut-outs on a slope: layer -> width of the pieces; each piece stands on its own lowest row.
SLICED = {"coffee-row-01": 36, "coffee-row-02": 36, "coffee-row-04": 48, "coffee-row-05": 48, "bank-wall": 64}
# The farmhouse porch can be walked: its wall is ground, the posts, the porch roof and what hangs there stand in front.
PORCH_ROOF, PORCH_BASE = 187, 264                       # rows, once level
PORCH_POSTS = [(884, 896), (970, 984), (1061, 1073)]    # columns
PORCH_HUNG = ("farmhouse-hammock", "farmhouse-vine")
# Chat painted the farmhouse running uphill to the right (10 px over its width). It is levelled here: every column of it
# and of the things on its porch moves down, the further right the more. Uprights stay upright.
LEVEL_FROM, LEVEL = 876, 0.055                          # column that stays, px down per px right
LEVELLED = ("farmhouse", *PORCH_HUNG, "farmhouse-chair-left", "farmhouse-chair-middle", "farmhouse-chair-right",
            "farmhouse-palm", "farmhouse-pot-right")

# Feet of posts and pots that stand on walkable ground: x0, y0, x1, y1.
STANDS = [(884, 256, 896, 266), (968, 255, 986, 268), (1061, 256, 1073, 266), (849, 258, 869, 268), (14, 366, 38, 377),
          (690, 590, 703, 604)]
FIG = (292, 72, 558, 262)                               # box round its crown

PICKUP = ("street_car_pickup_ochre_side", (876, 722))   # foot, on the bare earth by the vegetable patch
PICKUP_SIZE = 1.3                                       # drawn for main street, small beside these houses
LAMPS = {"lamp_square": ((198, 398), False), "lamp_steps": ((736, 240), False), "lamp_patio": ((602, 640), False),
         "lamp_bend": ((1244, 446), True)}              # foot, mirrored

SPAWNS = [
    {"id": "start", "at": [420, 400], "facing": "right"},
    {"id": "from_square", "at": [22, 450], "facing": "right"},
    {"id": "from_main_street", "at": [22, 736], "facing": "right"},
    {"id": "from_school", "at": [771, 804], "facing": "up"},
    {"id": "from_cemetery", "at": [740, 28], "facing": "down"},
]
EXITS = [
    {"id": "to_square", "rect": {"x": 0, "y": 368, "w": 6, "h": 152}, "to": "vgb.screen.square_09",
     "spawn": "from_coffee"},
    {"id": "to_main_street", "rect": {"x": 0, "y": 690, "w": 6, "h": 90}, "to": "vgb.screen.main_street_01",
     "spawn": "from_coffee"},
    {"id": "to_school", "rect": {"x": 744, "y": 826, "w": 54, "h": 6}, "to": "vgb.screen.school_court_01",
     "spawn": "from_coffee"},
    {"id": "to_cemetery", "rect": {"x": 714, "y": 0, "w": 54, "h": 6}, "to": "vgb.screen.cemetery_01",
     "spawn": "from_path"},
]


def flights() -> list[dict]:
    lab, _ = ndimage.label(np.asarray(Image.open(SRC / "stairs-mask.png").convert("L"))[::2, ::2] > 127)
    out = []
    for name, (ys, xs) in zip(("hill_steps", "patio_steps"), ndimage.find_objects(lab), strict=True):
        x0, y0, x1, y1 = xs.start, ys.start, xs.stop, ys.stop
        out.append({"id": name, "area": [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]})
    return out


def bigger(im: np.ndarray, by: float) -> np.ndarray:
    """A sprite enlarged with its edges kept: doubled twice by its own corners (EPX), then brought down to size."""
    a = np.pad(im, ((2, 2), (2, 2), (0, 0)))
    a[a[..., 3] < 128] = 0
    for _ in range(2):
        p = np.pad(a, ((1, 1), (1, 1), (0, 0)), mode="edge")
        up, down, left, right = p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]
        same = {k: (x == y).all(-1) for k, (x, y) in {
            "lu": (left, up), "ur": (up, right), "ld": (left, down), "rd": (right, down)}.items()}
        out = a.repeat(2, 0).repeat(2, 1)
        for (oy, ox), k, notk, src in (((0, 0), "lu", ("ld", "ur"), up), ((0, 1), "ur", ("lu", "rd"), right),
                                       ((1, 0), "ld", ("rd", "lu"), left), ((1, 1), "rd", ("ur", "ld"), down)):
            m = same[k] & ~same[notk[0]] & ~same[notk[1]]
            out[oy::2, ox::2][m] = src[m]
        a = out
    h, w = (round(n * by / 4) for n in a.shape[:2])
    ys, xs = (((np.arange(n) + 0.5) * m / n).astype(int) for n, m in zip((h, w), a.shape[:2]))
    return a[ys][:, xs]


def level(a: np.ndarray) -> np.ndarray:
    out = np.zeros_like(a)
    for x in range(W):
        d = max(0, round((x - LEVEL_FROM) * LEVEL))
        out[d:, x] = a[:H - d, x]
    return out


def fig_olive(a: np.ndarray) -> np.ndarray:
    x0, y0, x1, y1 = FIG
    out = a.copy()
    out[y0:y1, x0:x1] = greener(a[y0:y1, x0:x1], olive=[(-40, -40, x1 - x0 + 40, y1 - y0 + 40)])
    return out


def stood(im: np.ndarray, foot: tuple[int, int]) -> tuple[np.ndarray, int, int]:
    """A picture on the section canvas, the middle of its lowest rows at `foot`; and how far it moved."""
    ys, xs = np.nonzero(im[..., 3])
    low = xs[ys >= ys.max() - 1]
    dx, dy = foot[0] - int(round((low.min() + low.max()) / 2)), foot[1] - int(ys.max())
    a = np.zeros((H, W, 4), np.uint8)
    a[ys + dy, xs + dx] = im[ys, xs]
    return a, dx, dy


def main() -> None:
    order = [l.strip()[:-4] for l in (SRC / "stack-order.txt").read_text(encoding="utf-8").splitlines() if l.strip()]
    layers = {n: half(SRC / "layers" / f"{n}.png") for n in order}
    layers["vegetables"][700:724, 1014:] = 0            # a stray copy of the hen house's feet
    for n in LEVELLED:
        layers[n] = level(layers[n])
    layers["overhead"] = fig_olive(layers["overhead"])
    comp = np.zeros((H, W, 4), np.uint8)
    for a in layers.values():
        over(comp, a)
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    pal, ramps = section_palette(plan, comp, comp)

    ground = np.zeros((H, W, 4), np.uint8)
    cut: dict[str, np.ndarray] = {}
    overhead = None
    for n, a in layers.items():
        a = snap(a, pal)
        if n in CUTOUTS or n in SLICED:
            cut[n] = a
            continue
        if n == "overhead":
            overhead = a
            continue
        if n in PORCH_HUNG:
            over(cut["farmhouse-porch"], a)
            continue
        if n == "farmhouse":
            front = a.copy()
            keep = np.zeros((H, W), bool)
            keep[:PORCH_ROOF] = True
            for x0, x1 in PORCH_POSTS:
                keep[:PORCH_BASE + 2, x0:x1] = True
            front[~keep] = 0
            cut["farmhouse-porch"] = front
        for c in cut.values():                          # over a cut-out it goes onto the cut-out
            if n != "farmhouse":
                over(c, a, c[..., 3] > 0)
        over(ground, a)
    assert ground[..., 3].min() == 255, "ground has holes"

    pieces = []
    for n, a in cut.items():
        name = n.replace("-", "_")
        if n not in SLICED:
            pieces.append((name, a, CUTOUTS.get(n, PORCH_BASE)))
            continue
        xs = np.nonzero(a[..., 3].any(0))[0]
        for i, x in enumerate(range(int(xs.min()), int(xs.max()) + 1, SLICED[n])):
            p = np.zeros_like(a)
            p[:, x:x + SLICED[n]] = a[:, x:x + SLICED[n]]
            if p[..., 3].any():
                pieces.append((f"{name}_{i + 1}", p, int(np.nonzero(p[..., 3].any(1))[0].max())))

    walk_on = np.array(Image.open(WALK).convert("L")) > 127
    for x in range(LEVEL_FROM, 1077):                   # the porch, level like the house: free from the chairs to its edge
        floor = 252 + min(6, round((x - LEVEL_FROM) * LEVEL))
        walk_on[240:floor, x] = False
        walk_on[floor:276, x] = True
    truck = bigger(np.array(Image.open(PROPS / f"{PICKUP[0]}.png").convert("RGBA")), PICKUP_SIZE)
    truck, _, _ = stood(snap(truck, pal), PICKUP[1])
    pieces.append(("pickup", truck, PICKUP[1][1]))
    xs = np.nonzero(truck[..., 3].any(0))[0]
    walk_on[PICKUP[1][1] - 24:PICKUP[1][1] + 2, xs.min():xs.max() + 1] = False
    for x0, y0, x1, y1 in STANDS:
        walk_on[y0:y1, x0:x1] = False
    lights = []
    lamp = snap(half(LAMP), pal)
    for name, (foot, mirrored) in LAMPS.items():
        a, dx, dy = stood(lamp[:, ::-1] if mirrored else lamp, foot)
        pieces.append((name, a, foot[1]))
        x0, y0, x1, y1 = LAMP_GLASS
        if mirrored:
            x0, x1 = lamp.shape[1] - x1, lamp.shape[1] - x0
        lights.append({"id": name, "kind": "post", "rect": [x0 + dx, y0 + dy, x1 + dx, y1 + dy], "dark_glass": True})
        walk_on[foot[1] - 5:foot[1] + 3, foot[0] - 5:foot[0] + 6] = False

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
        "stairs": flights(), "spawns": SPAWNS, "exits": EXITS, "tags": ["sandbox"],
    }
    screen = night_kit.light_doc({"screens": [screen]}, "coffee_edge", lights)["screens"][0]
    doc = {"$schema": "../../../schemas/painted.schema.json", "kind": "painted", "schema_version": "0.1",
           "screens": [screen]}
    DATA.write_text(_dump(doc), encoding="utf-8")
    write_plan(plan, SECTION, SCREEN, (W, H), PALETTE, ramps,
               ["vgb.section.square", "vgb.section.main_street", "vgb.section.school_court", "vgb.section.cemetery"])
    print("wrote", DATA.relative_to(ROOT), "palette", len(pal), "cutouts", len(cutouts), "walk rects", len(walk))


if __name__ == "__main__":
    main()
