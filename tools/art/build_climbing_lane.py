"""Climbing lane: the stair street up the hill west of the church, ChatGPT's layered painting wired as a painted section.

Design: Claude's Blender model of the straight lane (tools/art/climbing_lane_straight_blender.py, head 15, framed to
the village draft 2 section) > ChatGPT's whole-scene painting and layer split (Matt OK'd 2026-12-18; fewer houses
than the model, kept on purpose: more open ground).

Sources (art/painted/climbing_lane/chat_v1/, Chat's pack at 2x, 2112x2176):
- ground.png (opaque: terrain, retaining wall, stream, both side lanes, grotto slot), church-context.png (the church's
  west flank and tower beyond the wall), houses/NN-*.png (one house each), overhead.png (laundry, cables),
  walk-mask.png, stairs-mask.png (the nine flights).

Conversion to 1x (the painting is a smooth render, not 2x pixel blocks; see to_1x): snap at 2x, majority per 2x2
block, smooth ramps hardened. The section palette is the village palette plus LANE_COLOURS, 18
colours picked greedily from the painting's own k-means centres to cut the snap error (warm stair stone, rose and
coral walls, leaf greens, bougainvillea). Low-chroma candidates were left out, so stone and cobble stay village.

Every house is flattened into the ground, so none of them ever disappears (Matt's flags 193 and 194: houses went
see-through while he stood in FRONT of them). Only the roofs the two side lanes pass behind (BEHIND) are also
cut-outs, just the part that can cover a walker. The same roof is on the ground below, so when that part fades the
house still looks solid and the player shows through it.

Writes content/village_greybox/assets/painted/climbing_lane/, content/village_greybox/painted/climbing_lane.json and
the section + palette in the world plan.

    python tools/art/build_climbing_lane.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from greens import greener  # noqa: E402
from build_church_terrace import (
    _dump,
    rects,
)

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "art/painted/climbing_lane/chat_v1"
OUT = ROOT / "content/village_greybox/assets/painted/climbing_lane"
DATA = ROOT / "content/village_greybox/painted/climbing_lane.json"
PLAN = ROOT / "content/village_greybox/world_plan/main_village.json"
REL = "assets/painted/climbing_lane"
W, H = 1056, 1088
SECTION = "vgb.section.climbing_lane"
SCREEN = "vgb.screen.climbing_lane_01"
PALETTE = "vgb.palette.climbing_lane"
LANE_COLOURS = [
    ("foliage", "lane leaf greens", ["#27382d", "#404a2e", "#41582f", "#5f742d", "#829229", "#b7b924"]),
    ("accent", "lane warm walls", ["#f37445", "#f7a46c", "#ee7b74", "#edbf9d", "#d1a68f", "#edc21b"]),
    ("accent", "lane stair stone and bougainvillea", ["#776980", "#aa908b", "#8488c8", "#a25575", "#dd84a7",
                                                      "#ed3493"]),
]
# Registration points of Chat's pack (README), halved.
FOOT = (626, 1068)
TOP = (940, 160)
SPAWNS = [
    {"id": "from_terrace", "at": [626, 1072], "facing": "up"},
    {"id": "from_market", "at": [696, 850], "facing": "up"},      # top of the market's view of the lane stair
]
EXITS = [
    {"id": "to_terrace", "rect": {"x": 600, "y": 1080, "w": 56, "h": 8}, "to": "vgb.screen.church_terrace_01",
     "spawn": "from_lane"},
    # the lane's foot opens west onto the market plaza (the market painting owns that ground)
    {"id": "to_market", "rect": {"x": 444, "y": 1040, "w": 8, "h": 48}, "to": "vgb.screen.market_01",
     "spawn": "from_lane"},
]


def lab(rgb: np.ndarray) -> np.ndarray:
    c = rgb / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    m = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ m.T / np.array([0.9505, 1, 1.089])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def palette_entry(plan: dict) -> dict:
    village = next(p for p in plan["palettes"] if p["id"] == "vgb.palette.village")
    ramps = [dict(r) for r in village["ramps"]]
    ramps += [{"group": g, "label": label, "colors": cols} for g, label, cols in LANE_COLOURS]
    return {"id": PALETTE, "base": "vgb.palette.village", "ramps": ramps}


def to_1x(path: Path, pal: np.ndarray, pal_lab: np.ndarray, opaque: bool) -> Image.Image:
    """2x layer -> 1x palette layer. Every 2x pixel snaps (CIELAB nearest) to the palette, each 2x2 block takes its
    most common colour (a pixel is kept where at least 2 of its 4 are opaque), then the middle pixel of any smooth
    3-pixel ramp left by the render takes the nearer end, so edges are hard (edge standard, ART_STANDARDS s9)."""
    src = greener(np.asarray(Image.open(path).convert("RGBA"))[:H * 2, :W * 2])
    solid = np.ones(src.shape[:2], bool) if opaque else src[..., 3] >= 128
    idx = np.full(src.shape[:2], -1)
    px = lab(src[..., :3][solid].astype(float))
    idx[solid] = np.concatenate([((px[i:i + 50000, None, :] - pal_lab) ** 2).sum(-1).argmin(-1)
                                 for i in range(0, len(px), 50000)]) if len(px) else []
    blk = idx.reshape(H, 2, W, 2).transpose(0, 2, 1, 3).reshape(H, W, 4)
    out = np.full((H, W), -1)
    best = np.zeros((H, W), int)
    for k in range(4):
        cnt = (blk == blk[..., k:k + 1]).sum(-1)
        take = (blk[..., k] >= 0) & (cnt > best)
        out[take], best[take] = blk[..., k][take], cnt[take]
    out[(blk >= 0).sum(-1) < 2] = -1
    lab_of = np.vstack([pal_lab, [[0.0, 0.0, 0.0]]])  # index -1 reads the last row; transparent never moves
    for ax in (1, 0):
        a, b = np.roll(out, 1, ax), np.roll(out, -1, ax)
        ca, cb, cc = lab_of[a], lab_of[b], lab_of[out]
        dab, dac, dbc = (((x - y) ** 2).sum(-1) for x, y in ((ca, cb), (ca, cc), (cb, cc)))
        mid = (out >= 0) & (a >= 0) & (b >= 0) & (dab > dac) & (dab > dbc) & (dac > 4) & (dbc > 4) & (dab > 200)
        out = np.where(mid & (dac <= dbc), a, np.where(mid, b, out))
    rgba = np.zeros((H, W, 4), np.uint8)
    keep = out >= 0
    rgba[..., :3][keep] = pal[out[keep]]
    rgba[..., 3][keep] = 255
    return Image.fromarray(rgba)


def mask(path: Path) -> np.ndarray:
    m = np.asarray(Image.open(path).convert("L"), float)[:H * 2, :W * 2]
    return m.reshape(H, 2, W, 2).mean(axis=(1, 3)) >= 128


# Chat's walk mask runs both side lanes as slanted bands that sit low (on the wall cap and face) while the
# painted paving is nearly level, so its upper half (in front of the houses) was off the walk and people
# got stuck. Each lane's walk now reaches up to the painted kerb line (x, y) below, down to the mask's own
# bottom edge (the wall cap). Measured on the 1x ground, 3 px inside the kerb.
SIDE_LANE_KERBS = (
    [(0, 641), (150, 650), (300, 655), (450, 663), (600, 678), (690, 685)],               # side lane 1
    [(0, 341), (150, 343), (300, 348), (450, 355), (600, 365), (700, 375), (770, 381)],   # side lane 2
)

# The other edge (Matt's flag 229: feet too low): the mask's lower edge ran over the cap stones of the retaining wall.
# The walk ends where the paving meets the caps, traced the same way. Behind the roofs at the right the mask's own edge stays.
SIDE_LANE_CAPS = (
    [(0, 686), (50, 689), (115, 694), (175, 699), (240, 704), (300, 709), (350, 713), (419, 717)],                # side lane 1
    [(0, 364), (60, 378), (140, 385), (180, 387), (250, 391), (287, 400), (350, 404), (400, 406), (450, 408), (500, 411),
     (545, 414)],                                                                                                  # side lane 2
)


def widen_side_lanes(walk: np.ndarray) -> np.ndarray:
    walk = walk.copy()
    for kerb in SIDE_LANE_KERBS:
        xs, ys = zip(*kerb)
        for x in range(xs[0], xs[-1] + 1):
            top = int(round(np.interp(x, xs, ys)))
            col = np.nonzero(walk[top:top + 90, x])[0]
            if len(col):
                walk[top:top + col[0], x] = True
    for caps in SIDE_LANE_CAPS:
        xs, ys = zip(*caps)
        for x in range(xs[0], xs[-1] + 1):
            y = int(round(np.interp(x, xs, ys)))
            walk[y:y + 24, x] = False
    return walk


# Above the flights Chat's mask ran over the bushes; the paving's left edge, traced (x, y) from the top down.
TOP_EDGE = [(1012, 0), (1006, 20), (990, 34), (975, 52), (962, 66), (955, 80), (940, 95), (925, 112), (910, 122),
            (897, 138), (895, 150), (888, 158), (882, 171)]
KERB = 10                # the raised kerb stones along both sides of the main lane, kept out of the walk
MOUTHS = ((360, 452), (664, 760), (1056, 1088))      # rows where a side lane or the foot opens on the left: no kerb there


def trim_main_lane(walk: np.ndarray) -> np.ndarray:
    """Feet stay on the steps: off the kerb stones and, at the top, off the bushes."""
    walk = walk.copy()
    ys = [y for _, y in TOP_EDGE]
    for y in range(H):
        xs = np.nonzero(walk[y])[0]
        if not len(xs):
            continue
        right = int(xs[-1])
        gaps = np.nonzero(~walk[y, :right + 1])[0]
        left = int(gaps[-1]) + 1 if len(gaps) else 0
        if y < 1056:
            walk[y, right - KERB + 1:right + 1] = False
        if y < ys[-1]:
            walk[y, :int(np.interp(y, ys, [x for x, _ in TOP_EDGE]))] = False
        elif not any(a <= y < b for a, b in MOUTHS):
            walk[y, left:left + KERB] = False
    return walk


# Houses a side lane passes behind -> (first, last) row of that lane's walk behind the house. The cut-out sorts at
# the last row: people on the stair further down are always in front.
BEHIND = {
    "10-stair-rose": (355, 440),
    "12-stair-turquoise": (655, 750),
    "13-stair-coral": (655, 750),
}
BODY = (14, 52)          # how far a walker's art reaches from the feet: to each side, and up (1x px)


def covering(art: np.ndarray, walk: np.ndarray, rows: tuple[int, int]) -> np.ndarray:
    """The part of a house's art that can cover someone walking the lane behind it."""
    y0, y1 = rows
    feet = art & walk
    feet[:y0] = feet[y1:] = False
    reach = np.zeros_like(art)
    side, up = BODY
    for y, x in zip(*np.nonzero(feet)):
        reach[max(0, y - up):y + 3, max(0, x - side):x + side + 1] = True
    return art & reach


def main() -> None:
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    pal_entry = palette_entry(plan)
    pal = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for r in pal_entry["ramps"] for c in r["colors"]])
    pal_lab = lab(pal.astype(float))
    OUT.mkdir(parents=True, exist_ok=True)

    ground = to_1x(SRC / "ground.png", pal, pal_lab, opaque=True)
    ground.alpha_composite(to_1x(SRC / "church-context.png", pal, pal_lab, opaque=False))
    walk = widen_side_lanes(mask(SRC / "walk-mask.png"))
    houses = []
    for f in sorted((SRC / "houses").glob("*.png")):
        im = to_1x(f, pal, pal_lab, opaque=False)
        box = im.getchannel("A").getbbox()
        if box is not None:
            houses.append((box[3], f.stem, im))
    houses.sort(key=lambda h: h[:2])
    for old in OUT.glob("house_*.png"):
        old.unlink()
    cutouts, front = [], np.zeros((H, W), bool)          # front: art of the houses already done, nearer the viewer
    for _, stem, im in reversed(houses):
        a = np.array(im)
        art = (a[..., 3] > 0) & ~front
        front |= art
        hidden = np.zeros((H, W), bool)
        if stem in BEHIND:
            hidden = covering(art, walk, BEHIND[stem])
            a[~hidden] = 0
            name = "house_" + stem.replace("-", "_")
            Image.fromarray(a).save(OUT / f"{name}.png")
            cutouts.append({"image": f"{REL}/{name}.png", "base_y": BEHIND[stem][1], "fade_behind": True})
        walk &= ~(art & ~hidden)                         # nobody stands on a wall, a doorstep pot or a basket
    walk = trim_main_lane(walk)
    for _, _, im in houses:
        ground.alpha_composite(im)
    ground.save(OUT / "ground.png")
    cutouts.sort(key=lambda c: (c["base_y"], c["image"]))

    to_1x(SRC / "overhead.png", pal, pal_lab, opaque=False).save(OUT / "overhead.png")

    stairs = mask(SRC / "stairs-mask.png") & walk
    st = np.zeros((H, W, 4), np.uint8)
    st[stairs] = (255, 255, 255, 255)
    Image.fromarray(st).save(OUT / "stairs.png")
    walk_rects = rects(walk)
    for name, (x, y) in (("foot", FOOT), ("top", TOP)):
        assert walk[y - 2, x], f"{name} anchor is not on the walk"

    screen = {
        "id": SCREEN,
        "section": SECTION,
        "origin": [0, 0],
        "size": [W, H],
        "image": f"{REL}/ground.png",
        "overhead": f"{REL}/overhead.png",
        "cutouts": cutouts,
        "ground": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1]] for x0, y0, x1, y1 in walk_rects],
        "stairs": [{"id": "lane_flights", "mask": f"{REL}/stairs.png", "rises": "up", "surface": "stone"}],
        "spawns": SPAWNS,
        "exits": EXITS,
        "tags": ["sandbox"],
    }
    import night_kit  # windows and lamps that light up at night (art/painted/climbing_lane/night.json)
    screen = night_kit.light_doc({"screens": [screen]}, "climbing_lane")["screens"][0]
    doc = {"$schema": "../../../schemas/painted.schema.json", "kind": "painted", "schema_version": "0.1",
           "screens": [screen]}
    DATA.write_text(_dump(doc), encoding="utf-8")

    ids = [p["id"] for p in plan["palettes"]]
    if PALETTE in ids:
        plan["palettes"][ids.index(PALETTE)] = pal_entry
    else:  # right after the village palette: build_arrival.py moves its own palette to the end on every run
        plan["palettes"].insert(ids.index("vgb.palette.village") + 1, pal_entry)
    entry = {"id": SECTION, "area": "vgb.area.main_village", "status": "painted", "screens_estimate": 1,
             "links": ["vgb.section.church_terrace", "vgb.section.market"], "palette": PALETTE, "tags": ["sandbox"],
             "screens": [{"id": SCREEN, "origin": [0, 0], "size": [W, H]}]}
    ids = [s["id"] for s in plan["sections"]]
    if SECTION in ids:
        plan["sections"][ids.index(SECTION)] = entry
    else:
        plan["sections"].insert(ids.index("vgb.section.church_terrace") + 1, entry)
    for sec in plan["sections"]:
        if sec["id"] == "vgb.section.church_terrace" and SECTION not in sec["links"]:
            sec["links"].append(SECTION)
    PLAN.write_text(_dump(plan), encoding="utf-8")
    print("wrote", DATA.relative_to(ROOT), "houses", len(cutouts), "walk rects", len(walk_rects),
          "palette", len(pal))


if __name__ == "__main__":
    main()
