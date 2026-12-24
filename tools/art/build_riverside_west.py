"""Riverside west: ChatGPT's layered painting wired as a painted section.

Design: ChatGPT over Claude's Blender guide (tools/art/riverside_blender.py, guide approved by Matt 2026-12-18;
public lavadero dropped for a riverside hangout). Zero generations.

Source (art/painted/riverside_west/chat_v1/): Chat's 2x pack, every PNG full canvas 2144x1408 with exact 2x2 blocks,
binary alpha, registration.json gives the stack order (it rebuilds composition-2x.png pixel for pixel). Halved here
with nearest.

Palette: the pack has 192 colours, none in the village palette. The section gets its own palette
(vgb.palette.riverside_west, base vgb.palette.village): the village's locked ramps (shadow, stone, ground, structure)
plus up to 50 of Chat's own colours, chosen by a weighted k-means in Lab with the locked colours held fixed and each
free centre then moved to the nearest colour Chat actually used. Every pixel takes its nearest palette colour (Lab).

Layers: the bank-side houses sit below the walk; their roofs rise into it on screen, so they are cut-outs that fade
while someone on the walk is behind them; the upper houses, the juice stand and the sabino trunk are cut-outs at their base lines; the sabino
crown is the overhead. Chat's illustrated people and dog (scene-figures.png) are left out: villagers come from routines.

Writes content/village_greybox/assets/painted/riverside_west/, content/village_greybox/painted/riverside_west.json and
the section + palette entries in content/village_greybox/world_plan/main_village.json.

    python tools/art/build_riverside_west.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from greens import greener, refit

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "art/painted/riverside_west/chat_v1"
OUT = ROOT / "content/village_greybox/assets/painted/riverside_west"
DATA = ROOT / "content/village_greybox/painted/riverside_west.json"
PLAN = ROOT / "content/village_greybox/world_plan/main_village.json"
REL = "assets/painted/riverside_west"
W, H = 1072, 704
GRID = 4
SECTION = "vgb.section.riverside_west"
SCREEN = "vgb.screen.riverside_west_01"
PALETTE = "vgb.palette.riverside_west"
LOCKED = ("shadow", "stone", "ground", "structure")
FREE = 50                                   # 80 per section palette (D-066) minus the 30 locked village colours

GROUND = {"ground.png"}
# The bank houses stand below the walk, but their roofs rise into it on screen: cut-outs, so people on the walk pass
# BEHIND their roofs (Matt: the walk went over them when they were flattened); the roof fades while someone is behind.
# The same house is on the ground below, so it still looks solid then and the walker shows through (flags 193, 194).
FADE_BEHIND = {"house-blue-bank.png", "house-ochre-bank.png"}
SKIP = {"scene-figures.png"}
OVERHEAD = "overhead.png"
FOOT = 10                                   # cut-out footprint depth (1x px) kept out of the walk area
# What blocks feet on the hangout platform: (x, y, w, h) in 1x px, from the stand's and the trunk's bases.
SOLID_LAYERS = {"sabino-tree.png": (22, 8), "bench.png": (46, 6)}   # (half width, depth) at the base centre

# Chat's house layers carry a strip of paving below the wall. As part of the cut-out it covered people walking past
# (Matt's flag 186), so everything below the wall's real foot goes to the ground: layer -> foot row.
WALL_FOOT = {"house-green-west.png": 311, "house-purple-middle-east.png": 308}
# Walk, 1x, traced by hand on the painting (Chat's walk-mask.png is offset: it ran over walls, roofs and hedges).
WALK = [
    [(0, 313), (1071, 313), (1071, 336), (0, 336)],                                       # the river walk
    [(420, 330), (654, 330), (656, 345), (660, 378), (672, 385), (674, 464), (634, 464),
     (633, 379), (630, 391), (420, 391)],                                                  # hangout and its steps
    [(820, 0), (846, 0), (843, 60), (835, 110), (826, 130), (827, 160), (830, 205), (836, 275), (846, 314),
     (802, 314), (802, 130), (810, 60)],                                                   # callejon 1
    [(227, 314), (217, 262), (206, 225), (202, 200), (203, 182), (222, 164), (226, 138), (230, 120), (230, 90),
     (244, 90), (244, 134), (250, 136), (244, 150),
     (240, 168), (238, 200), (237, 222), (246, 255), (258, 300), (260, 314)],               # callejon 2
]
FLIGHTS = {
    "callejon_2_steps": [[204, 224], [262, 224], [262, 303], [204, 303]],
    "hangout_steps": [[632, 379], [676, 379], [676, 464], [632, 464]],
    "callejon_1_steps": [[800, 0], [848, 0], [848, 279], [800, 279]],
}
# The two trees on the river bank stand in front of the walk but are painted into the ground and the houses: their
# leaves and trunk are copied out as cut-outs. name -> (base row, outline).
BANK_TREES = {
    "bank_tree_west": (425, [(0, 226), (50, 226), (76, 250), (76, 278), (92, 292), (128, 322), (128, 336), (56, 336),
                             (50, 344), (28, 344), (0, 330)]),
    "bank_tree_east": (405, [(1071, 250), (1050, 256), (1018, 275), (1010, 284), (1008, 304), (1008, 318), (1030, 330),
                             (1050, 344), (1071, 344)]),
}

JUICE_STAND = {"x": 420, "y": 346, "w": 86, "h": 46}     # counter, stools and planter
SPAWNS = [
    {"id": "from_main_street", "at": [1052, 334], "facing": "left"},
    {"id": "start", "at": [560, 330], "facing": "down"},
    {"id": "from_hillside_alley", "at": [832, 24], "facing": "down"},
    {"id": "from_hillside_path", "at": [237, 112], "facing": "down"},
]
# East edge: the river walk carries on east, past the west block, to main street's river walk.
EXITS = [
    {"id": "to_main_street", "rect": {"x": 1066, "y": 300, "w": 6, "h": 40}, "to": "vgb.screen.main_street_03",
     "spawn": "from_riverside"},
    # both callejones climb to the side street of the hillside homes
    {"id": "to_hillside_alley", "rect": {"x": 812, "y": 0, "w": 36, "h": 6}, "to": "vgb.screen.hillside_lower_01",
     "spawn": "from_riverside_alley"},
    {"id": "to_hillside_path", "rect": {"x": 230, "y": 90, "w": 14, "h": 6}, "to": "vgb.screen.hillside_lower_01",
     "spawn": "from_riverside_path"},
]


# ------------------------------------------------------------------ colour
OLIVE = [(-12, 470, 186, 604), (486, 28, 606, 104), (-20, 222, 122, 346)]     # crowns that turn olive (greens.py)


def _lab(rgb: np.ndarray) -> np.ndarray:
    c = rgb.astype(float) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    xyz = c @ np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]).T
    xyz /= np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]), 200 * (f[:, 1] - f[:, 2])], 1)


def _hex(c) -> str:
    return "#%02x%02x%02x" % tuple(int(v) for v in c)


def fit_palette(samples: np.ndarray, counts: np.ndarray, locked: np.ndarray, free: int, iters: int = 30):
    """Locked colours stay; `free` more are fitted to the weighted samples, then snapped to real sample colours."""
    L = _lab(samples); Lk = _lab(locked)
    rng = np.random.default_rng(7)
    # k-means++ seeding on the free part, away from what the locked colours already cover
    cent = []
    d = ((L[:, None, :] - Lk[None]) ** 2).sum(2).min(1)
    for _ in range(free):
        p = counts * d
        i = rng.choice(len(L), p=p / p.sum()) if p.sum() > 0 else rng.integers(len(L))
        cent.append(L[i]); d = np.minimum(d, ((L - L[i]) ** 2).sum(1))
    C = np.array(cent)
    for _ in range(iters):
        allc = np.vstack([Lk, C])
        a = ((L[:, None, :] - allc[None]) ** 2).sum(2).argmin(1)
        for k in range(free):
            m = a == len(Lk) + k
            if m.any():
                C[k] = (L[m] * counts[m, None]).sum(0) / counts[m].sum()
    snapped = []
    for c in C:                                  # each free centre becomes the nearest colour Chat used
        i = int(((L - c) ** 2).sum(1).argmin())
        if not any((samples[i] == s).all() for s in snapped) and not any((samples[i] == lk).all() for lk in locked):
            snapped.append(samples[i])
    return np.array(snapped, dtype=int)


def snap(a: np.ndarray, pal: np.ndarray, pal_lab: np.ndarray) -> np.ndarray:
    out = a.copy()
    vis = a[..., 3] > 0
    u, inv = np.unique(a[vis][:, :3], axis=0, return_inverse=True)
    near = ((_lab(u)[:, None, :] - pal_lab[None]) ** 2).sum(2).argmin(1)
    out[vis, :3] = pal[near][inv.reshape(-1)]
    return out


# ------------------------------------------------------------------ walk areas
def rects(mask: np.ndarray) -> list[list[int]]:
    """Walkable 4 px cells merged into rectangles (row runs, then equal runs stacked). Same as the terrace builder."""
    hh, ww = mask.shape[0] // GRID, mask.shape[1] // GRID
    cells = mask[:hh * GRID, :ww * GRID].reshape(hh, GRID, ww, GRID).mean(axis=(1, 3)) >= 0.5
    open_runs: dict[tuple[int, int], int] = {}
    out = []
    for y in range(hh + 1):
        runs = set()
        if y < hh:
            x = 0
            while x < ww:
                if cells[y, x]:
                    x0 = x
                    while x < ww and cells[y, x]:
                        x += 1
                    runs.add((x0, x))
                else:
                    x += 1
        for r in list(open_runs):
            if r not in runs:
                out.append([r[0] * GRID, open_runs.pop(r) * GRID, r[1] * GRID, y * GRID])
        for r in runs:
            open_runs.setdefault(r, y)
    out.sort(key=lambda r: (r[1], r[0]))
    return out


def flights(mask: np.ndarray) -> list[dict]:
    """Each connected white blob of the stairs mask becomes one flight (its bounding box)."""
    hh, ww = mask.shape[0] // GRID, mask.shape[1] // GRID
    cells = mask[:hh * GRID, :ww * GRID].reshape(hh, GRID, ww, GRID).any(axis=(1, 3))
    seen = np.zeros_like(cells)
    out = []
    for sy, sx in zip(*np.nonzero(cells)):
        if seen[sy, sx]:
            continue
        stack, box = [(sy, sx)], [sx, sy, sx, sy]
        seen[sy, sx] = True
        while stack:
            y, x = stack.pop()
            box = [min(box[0], x), min(box[1], y), max(box[2], x), max(box[3], y)]
            for ny, nx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= ny < hh and 0 <= nx < ww and cells[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    stack.append((ny, nx))
        out.append(tuple(int(v) for v in (box[0] * GRID, box[1] * GRID, box[2] * GRID + GRID - 1, box[3] * GRID + GRID - 1)))
    out.sort()
    names = ["callejon_2_steps", "hangout_steps", "callejon_1_steps"] if len(out) == 3 else [f"steps_{i}" for i in range(len(out))]
    return [{"id": nm, "area": [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]} for nm, (x0, y0, x1, y1) in zip(names, out)]


def tree_pixels(a: np.ndarray, outline) -> np.ndarray:
    """Leaf and bark pixels inside the outline (not the wall, paving or sky seen between the leaves)."""
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon(outline, fill=255)
    r, g, b = (a[..., i].astype(int) for i in range(3))
    lum = (3 * r + 6 * g + b) // 10
    leaf = (g >= r * 0.88) & (b < g * 0.72) | (g > r + 8) & (lum < 75)
    bark = (r > b + 12) & (lum < 100)
    return (np.asarray(m) > 0) & (leaf | bark | (lum < 45))


def half(path: Path) -> np.ndarray:
    im = Image.open(path)
    a = np.asarray(im.convert("RGBA") if im.mode != "L" else im)
    return a[::2, ::2].copy()


def pixels(layers: dict[str, np.ndarray]) -> np.ndarray:
    """Every colour the palette must serve: the whole picture, then each layer above the ground (n x 3)."""
    comp = Image.new("RGBA", layers["ground.png"].shape[1::-1])
    for a in layers.values():
        comp.alpha_composite(Image.fromarray(a))
    return np.vstack([np.asarray(comp)[..., :3].reshape(-1, 3)]
                     + [a[a[..., 3] > 0][:, :3] for f, a in layers.items() if f != "ground.png"])


def main() -> None:
    reg = json.loads((SRC / "registration.json").read_text(encoding="utf-8"))
    assert tuple(reg["canvas_2x"]) == (2 * W, 2 * H)
    raw = {f: half(SRC / f) for f in reg["assembly_order"] if f not in SKIP}
    layers = {f: greener(a, olive=OLIVE, all_leaves=f == OVERHEAD) for f, a in raw.items()}

    # palette: village locked ramps + Chat's own colours
    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    village = next(p for p in plan["palettes"] if p["id"] == "vgb.palette.village")
    locked_ramps = [r for r in village["ramps"] if r["group"] in LOCKED]
    locked = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for r in locked_ramps for c in r["colors"]])
    before, after = pixels(raw), pixels(layers)
    u, cnt = np.unique(before, axis=0, return_counts=True)
    free = refit(before, after, locked, fit_palette(u, cnt.astype(float), locked, FREE), fit_palette, _lab)
    pal = np.vstack([locked, free]); pal_lab = _lab(pal)

    OUT.mkdir(parents=True, exist_ok=True)
    ground = Image.new("RGBA", (W, H))
    cutouts, solids = [], [dict(JUICE_STAND)]
    walk_im = Image.new("L", (W, H), 0)
    for poly in WALK:
        ImageDraw.Draw(walk_im).polygon(poly, fill=255)
    walk = np.asarray(walk_im) > 0
    for f in reg["assembly_order"]:
        if f in SKIP:
            continue
        a = snap(layers[f], pal, pal_lab)
        if f in GROUND:
            ground.alpha_composite(Image.fromarray(a))
            continue
        if f in WALL_FOOT:
            strip = a.copy(); strip[:WALL_FOOT[f]] = 0
            ground.alpha_composite(Image.fromarray(strip))
            a[WALL_FOOT[f]:] = 0
        name = Path(f).stem.replace("-", "_")
        Image.fromarray(a).save(OUT / f"{name}.png")
        if f == OVERHEAD:
            continue
        alpha = a[..., 3] > 0
        ys, xs = np.nonzero(alpha)
        base = int(ys.max())
        cut = {"image": f"{REL}/{name}.png", "base_y": base}
        if f in FADE_BEHIND:
            cut["fade_behind"] = True
            ground.alpha_composite(Image.fromarray(a))
        cutouts.append(cut)
        foot = alpha.copy(); foot[: max(0, base - FOOT)] = False      # feet never stand inside a cut-out's footprint
        walk &= ~foot
        if f in SOLID_LAYERS:
            hw, dep = SOLID_LAYERS[f]
            cx = int(xs[ys >= base - 6].mean())
            solids.append({"x": cx - hw, "y": base - dep, "w": 2 * hw, "h": dep})
    for name, (base, outline) in BANK_TREES.items():
        pic = ground.copy()
        for f in WALL_FOOT:
            pic.alpha_composite(Image.open(OUT / (Path(f).stem.replace("-", "_") + ".png")))
        a = np.array(pic)
        a[~tree_pixels(a, outline)] = 0
        Image.fromarray(a).save(OUT / f"{name}.png")
        cutouts.append({"image": f"{REL}/{name}.png", "base_y": base})
    assert np.asarray(ground)[..., 3].min() == 255, "ground has holes"
    ground.save(OUT / "ground.png")
    cutouts.sort(key=lambda c: (c["base_y"], c["image"]))
    walk_rects = rects(walk)

    screen = {
        "id": SCREEN, "section": SECTION, "origin": [0, 0], "size": [W, H],
        "image": f"{REL}/ground.png",
        "overhead": f"{REL}/overhead.png",
        "cutouts": cutouts,
        "ground": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1]] for x0, y0, x1, y1 in walk_rects],
        "solids": solids,
        "stairs": [{"id": k, "area": v} for k, v in FLIGHTS.items()],
        "spawns": SPAWNS,
        "exits": EXITS,
        "tags": ["sandbox"],
    }
    import night_kit  # windows and lamps that light up at night (art/painted/riverside_west/night.json)
    screen = night_kit.light_doc({"screens": [screen]}, "riverside_west")["screens"][0]
    doc = {"$schema": "../../../schemas/painted.schema.json", "kind": "painted", "schema_version": "0.1",
           "screens": [screen]}
    DATA.write_text(_dump(doc), encoding="utf-8")

    # world plan: the section palette and the section
    ramps = [dict(r) for r in locked_ramps]
    # Chat's colours as accent ramps of at most 12, grouped by hue then lightness
    lab = _lab(free)
    hue = np.degrees(np.arctan2(lab[:, 2], lab[:, 1])) % 360
    order = list(np.lexsort((lab[:, 0], hue)))
    for i in range(0, len(order), 12):
        ramps.append({"group": "accent", "colors": [_hex(free[j]) for j in order[i:i + 12]]})
    pentry = {"id": PALETTE, "base": "vgb.palette.village", "ramps": ramps}
    ids = [p["id"] for p in plan["palettes"]]
    if PALETTE in ids:
        plan["palettes"][ids.index(PALETTE)] = pentry
    else:
        # before the arrival palette: build_arrival.py moves its own palette to the end
        at = ids.index("vgb.palette.arrival") if "vgb.palette.arrival" in ids else len(ids)
        plan["palettes"].insert(at, pentry)
    entry = {"id": SECTION, "area": "vgb.area.main_village", "status": "painted", "screens_estimate": 1,
             "links": ["vgb.section.main_street", "vgb.section.hillside_lower"], "palette": PALETTE, "tags": ["sandbox"],
             "screens": [{"id": SCREEN, "origin": [0, 0], "size": [W, H]}]}
    ids = [s["id"] for s in plan["sections"]]
    if SECTION in ids:
        plan["sections"][ids.index(SECTION)] = entry
    else:
        plan["sections"].append(entry)
    PLAN.write_text(_dump(plan), encoding="utf-8")
    print("wrote", DATA.relative_to(ROOT), "palette", len(pal), "cutouts", len(cutouts), "walk rects", len(walk_rects),
          "stairs", len(screen["stairs"]))


def _dump(doc) -> str:
    text = json.dumps(doc, indent=1, ensure_ascii=False)
    return re.sub(r"\[\s+(-?\d+(?:\.\d+)?),\s+(-?\d+(?:\.\d+)?)\s+\]", r"[\1, \2]", text) + "\n"


if __name__ == "__main__":
    main()
