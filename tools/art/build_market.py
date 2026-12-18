"""Small market (terrace at the climbing lane foot): ChatGPT's layered painting wired as a painted section.

Design: ChatGPT over Claude's Blender guide (tools/art/market_blender.py, guide approved by Matt 2026-12-18). Matt
told Chat to keep the approved render's stair and parapet over the brief's coordinates. Zero generations.

Source (art/painted/market/chat_v2/): Chat's 2x game delivery, every layer full canvas 1760x1088, binary alpha,
manifest.json gives the stack order, collision footprints and the locked bottom strip. Unlike the riverside pack the
2x art is not in exact 2x2 blocks, so it is halved with a box filter (alpha by nearest).

Window: world x -320..560, y -512..32 (880x544 at 1x). The bottom 32 rows from x 320 overlap the painted square's top
rows (locked-bottom-reference.png); see PASTE_STRIP for why they are not pasted in game.

Palette (vgb.palette.market, base vgb.palette.village): village locked ramps (+ the strip's colours if pasted) + Chat's own colours
fitted as in build_riverside_west.py, up to 80 (D-066). Every pixel takes its nearest palette colour (Lab).

Layers: the three square-row houses sit below the parapet where nobody walks, so they are flattened into the ground;
the hall, lane shop, rear house, lane stair, stalls, lamps, tap, props and the tree trunk are cut-outs at their base
lines; the tree crown and hung things are the overhead. Feet: Chat's walk mask (his collision rectangles already cut
out), plus the footprints as solids. The hall's sign band is blank for engine signs (D-058); slot noted in SIGN_SLOT.

    python tools/art/build_market.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_riverside_west import _dump, _hex, _lab, fit_palette, rects, snap  # noqa: E402  shared converters

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "art/painted/market/chat_v2"
OUT = ROOT / "content/village_greybox/assets/painted/market"
DATA = ROOT / "content/village_greybox/painted/market.json"
PLAN = ROOT / "content/village_greybox/world_plan/main_village.json"
REL = "assets/painted/market"
W, H = 880, 544
GRID = 4
SECTION = "vgb.section.market"
SCREEN = "vgb.screen.market_01"
PALETTE = "vgb.palette.market"
LOCKED = ("shadow", "stone", "ground", "structure")
MAX_PAL = 80

GROUND = {"objects/square-house-west.png", "objects/square-house-center.png", "objects/square-house-east.png"}
# The square's top rows are the tops of its facades seen head on; under Chat's back-yard roofs they read as a cut
# stripe. The two sections never share the camera (no walk between them over the wall), so the market keeps Chat's
# own bottom edge; set True to paste the exact strip (e.g. for a town-map compose).
PASTE_STRIP = False
SIGN_SLOT = (357, 119, 173, 18)               # hall sign band, 1x (x, y, w, h), for when the market gets its sign

SPAWNS = [
    {"id": "from_atrio", "at": [868, 287], "facing": "left"},
    {"id": "from_lane", "at": [610, 310], "facing": "left"},
    {"id": "start", "at": [560, 300], "facing": "down"},
]
# Up the lane stair: the market shows the lane's first flights; their top (world y -512) is lane-local y 832.
# The atrio (east edge) and the garden path (west steps) join once those sections are rebuilt.
EXITS = [
    {"id": "to_lane", "rect": {"x": 804, "y": 0, "w": 72, "h": 6}, "to": "vgb.screen.climbing_lane_01",
     "spawn": "from_market"},
]


def box_half(path: Path) -> np.ndarray:
    im = Image.open(path)
    if im.mode == "L":
        return np.asarray(im)[::2, ::2].copy()
    a = np.asarray(im.convert("RGBA"))
    rgb = np.asarray(Image.fromarray(a[..., :3]).reduce(2))
    alpha = a[::2, ::2, 3]
    return np.dstack([rgb, alpha]).copy()


def flights(mask: np.ndarray) -> list[dict]:
    from build_riverside_west import flights as _f
    out = _f(mask)
    names = ["west_steps", "lane_stair"] if len(out) == 2 else [f"steps_{i}" for i in range(len(out))]
    for f, nm in zip(out, names):
        f["id"] = nm
    return out


def main() -> None:
    man = json.loads((SRC / "manifest.json").read_text(encoding="utf-8"))
    assert tuple(man["canvas_2x"]) == (2 * W, 2 * H)
    order = ["ground.png"] + man["layer_order"] + ["overhead.png"]
    layers = {f: box_half(SRC / f) for f in order}
    strip = np.asarray(Image.open(SRC / man["bottom_strip"]["file"]).convert("RGBA"))[::2, ::2].copy()
    sx, sy = (v // 2 for v in man["bottom_strip"]["xy"])

    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    village = next(p for p in plan["palettes"] if p["id"] == "vgb.palette.village")
    locked_ramps = [r for r in village["ramps"] if r["group"] in LOCKED]
    locked = [[int(c[i:i + 2], 16) for i in (1, 3, 5)] for r in locked_ramps for c in r["colors"]]
    have = {tuple(c) for c in locked}
    strip_extra = sorted({tuple(int(v) for v in c) for c in strip[..., :3].reshape(-1, 3)} - have) if PASTE_STRIP else []
    locked = np.array(locked + [list(c) for c in strip_extra])
    comp = Image.new("RGBA", (W, H))
    for a in layers.values():
        comp.alpha_composite(Image.fromarray(a))
    seen = [np.asarray(comp)[..., :3].reshape(-1, 3)]
    for f, a in layers.items():
        if f != "ground.png":
            seen.append(a[a[..., 3] > 0][:, :3])
    u, cnt = np.unique(np.vstack(seen), axis=0, return_counts=True)
    free = fit_palette(u, cnt.astype(float), locked, MAX_PAL - len(locked))
    pal = np.vstack([locked, free]); pal_lab = _lab(pal)

    OUT.mkdir(parents=True, exist_ok=True)
    ground = Image.new("RGBA", (W, H))
    cutouts, cut_px = [], {}
    assets = {a["file"]: a for a in man["assets"]}
    solids = []
    for f in order:
        a = snap(layers[f], pal, pal_lab)
        if f == "ground.png" or f in GROUND:
            ground.alpha_composite(Image.fromarray(a))
            continue
        name = Path(f).stem.replace("-", "_")
        if f == "overhead.png":
            Image.fromarray(a).save(OUT / "overhead.png")
            continue
        base = int(assets[f]["base"][1]) // 2
        cut_px[f] = a
        cutouts.append({"image": f"{REL}/{name}.png", "base_y": min(base, H), "_f": f})
        r = assets[f].get("collision_footprint_2x", {}).get("rect")
        if r:
            x0, y0, x1, y1 = (v // 2 for v in r)
            solids.append({"x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0})
    g = np.asarray(ground).copy()
    assert g[..., 3].min() == 255, "ground has holes"
    if PASTE_STRIP:
        g[sy:sy + strip.shape[0], sx:sx + strip.shape[1]] = strip   # the square's own top rows, exact
    Image.fromarray(g).save(OUT / "ground.png")
    cutouts.sort(key=lambda c: (c["base_y"], c["image"]))
    # Where the game's base-line sort draws a cut-out over one Chat painted on top of it, give the overlap to the
    # one Chat put in front (it is drawn underneath in game, so its pixels show through the hole).
    rank = {c["_f"]: i for i, c in enumerate(cutouts)}
    stack = [f for f in order if f in cut_px]
    for i, under in enumerate(stack):
        for over in stack[i + 1:]:
            if rank[under] > rank[over]:
                cut_px[under][cut_px[over][..., 3] > 0, 3] = 0
    for c in cutouts:
        Image.fromarray(cut_px[c["_f"]]).save(OUT / Path(c["image"]).name)
        del c["_f"]
    walk = box_half(SRC / "walk-mask.png") > 127
    stairs = box_half(SRC / "stairs-mask.png") > 127
    walk_rects = rects(walk)

    screen = {
        "id": SCREEN, "section": SECTION, "origin": [0, 0], "size": [W, H],
        "image": f"{REL}/ground.png",
        "overhead": f"{REL}/overhead.png",
        "cutouts": cutouts,
        "ground": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1]] for x0, y0, x1, y1 in walk_rects],
        "solids": solids,
        "stairs": flights(stairs),
        "spawns": SPAWNS,
        "exits": EXITS,
        "tags": ["sandbox"],
    }
    import night_kit  # windows and lamps that light up at night (art/painted/market/night.json)
    screen = night_kit._order(night_kit.light(screen, "market"))
    doc = {"$schema": "../../../schemas/painted.schema.json", "kind": "painted", "schema_version": "0.1",
           "screens": [screen]}
    DATA.write_text(_dump(doc), encoding="utf-8")

    ramps = [dict(r) for r in locked_ramps]
    for i in range(0, len(strip_extra), 12):
        ramps.append({"group": "accent", "colors": [_hex(c) for c in strip_extra[i:i + 12]]})
    lab = _lab(free)
    hue = np.degrees(np.arctan2(lab[:, 2], lab[:, 1])) % 360
    idx = list(np.lexsort((lab[:, 0], hue)))
    for i in range(0, len(idx), 12):
        ramps.append({"group": "accent", "colors": [_hex(free[j]) for j in idx[i:i + 12]]})
    pentry = {"id": PALETTE, "base": "vgb.palette.village", "ramps": ramps}
    ids = [p["id"] for p in plan["palettes"]]
    if PALETTE in ids:
        plan["palettes"][ids.index(PALETTE)] = pentry
    else:   # before the arrival palette: build_arrival.py moves its own palette to the end
        at = ids.index("vgb.palette.arrival") if "vgb.palette.arrival" in ids else len(ids)
        plan["palettes"].insert(at, pentry)
    entry = {"id": SECTION, "area": "vgb.area.main_village", "status": "painted", "screens_estimate": 1,
             "links": ["vgb.section.church_terrace", "vgb.section.climbing_lane"], "palette": PALETTE, "tags": ["sandbox"],
             "screens": [{"id": SCREEN, "origin": [0, 0], "size": [W, H]}]}
    ids = [s["id"] for s in plan["sections"]]
    if SECTION in ids:
        plan["sections"][ids.index(SECTION)] = entry
    else:
        plan["sections"].append(entry)
    PLAN.write_text(_dump(plan), encoding="utf-8")
    print("wrote", DATA.relative_to(ROOT), "palette", len(pal), "(strip extra", len(strip_extra), ") cutouts",
          len(cutouts), "solids", len(solids), "walk rects", len(walk_rects), "stairs", len(screen["stairs"]))


if __name__ == "__main__":
    main()
