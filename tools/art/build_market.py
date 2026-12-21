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
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import night_kit  # noqa: E402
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

GROUND = {"objects/square-house-west.png", "objects/square-house-center.png", "objects/square-house-east.png",
          "objects/climbing-lane.png"}   # the lane stair is ground: people climb ON it, never behind it
FIXED = {"objects/shade-tree-trunk.png"}   # its crown is in the overhead, so the trunk stays put
PIECES = ROOT / "art/painted/market/pieces.json"      # movable pieces, edited by hand or with the Placer
PIECE_REL = "art/painted/market/pieces"
PIECE_DIR = ROOT / PIECE_REL
PLACER = ROOT / "art/painted/market/placer"            # 1x canvas, overhead and walk for the Placer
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


def _rect(r) -> dict:
    x0, y0, x1, y1 = (v // 2 for v in r)
    return {"x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0}


def _piece_image(path: Path, pal, pal_lab) -> np.ndarray:
    """Chat's 2x stand-alone sprite at 1x: padded to even size, box-halved, palette snapped."""
    a = np.asarray(Image.open(path).convert("RGBA"))
    h, w = a.shape[:2]
    pad = np.zeros((h + h % 2, w + w % 2, 4), np.uint8)
    pad[:h, :w] = a
    rgb = np.asarray(Image.fromarray(pad[..., :3]).reduce(2))
    alpha = np.maximum.reduce([pad[0::2, 0::2, 3], pad[1::2, 0::2, 3], pad[0::2, 1::2, 3], pad[1::2, 1::2, 3]])
    out = snap(np.dstack([rgb, alpha]).copy(), pal, pal_lab)
    return out


def _initial_pieces(man: dict, pal, pal_lab) -> list[dict]:
    """First run: one piece per object Chat registered, where he painted it."""
    out = []
    for a in man["assets"]:
        if a["file"] in GROUND or a["file"] in FIXED:
            continue
        src = Path(a["standalone"]).name
        img = _piece_image(SRC / "standalone" / src, pal, pal_lab)
        h, w = img.shape[:2]
        left, top = a["xy"][0] // 2, a["xy"][1] // 2
        at = [left + (w - 1) // 2, top + h]
        pc = {"id": Path(src).stem.replace("-", "_"), "kind": a["kind"], "image": f"{PIECE_REL}/{Path(src).stem.replace('-', '_')}.png",
              "source": src, "at": at}
        r = a.get("collision_footprint_2x", {}).get("rect")
        if r:
            q = _rect(r)
            pc["footprint"] = [q["x"] - at[0], q["y"] - at[1], q["w"], q["h"]]
        out.append(pc)
    return out


# Walk, 1x, corrected by hand on the painting: Chat's mask ran over the hillside, the stair's walls and the inside of
# the mill, and left out half of the ramp's paving.
WEST_STAIR = [(138, 142), (158, 142), (170, 158), (200, 177), (225, 193), (246, 200), (246, 224), (236, 222),
              (200, 203), (170, 184), (158, 174), (138, 164)]          # treads between the two stair walls
WALK_CLOSED = [
    [(131, 92), (243, 92), (243, 228), (131, 228)],                    # hillside and stair walls (the stair is added back)
    [(236, 150), (236, 186), (246, 184), (262, 174), (290, 169), (330, 167), (330, 150)],     # kerb by the ramp
    [(327, 150), (693, 150), (693, 214), (327, 214)],                  # inside the mill, the stall kitchen and the house
    [(690, 150), (704, 168), (716, 174), (728, 184), (731, 202), (741, 214), (757, 221), (776, 224), (776, 150)],
    [(176, 372), (232, 372), (232, 400), (176, 400)],                  # flower tins on the slope
    [(135, 388), (879, 388), (879, 400), (135, 400)],                  # the parapet's face
]
WALK_OPEN = [
    WEST_STAIR,
    [(128, 142), (140, 142), (140, 164), (128, 164)],                  # from the lane through the gate
    [(162, 228), (252, 228), (252, 384), (244, 374), (226, 356), (196, 344), (178, 338), (170, 310), (162, 285)],
]


def trace(walk: np.ndarray) -> np.ndarray:
    for polys, value in ((WALK_CLOSED, False), (WALK_OPEN, True)):
        for poly in polys:
            im = Image.new("L", (W, H), 0)
            ImageDraw.Draw(im).polygon(poly, fill=255)
            walk[np.asarray(im) > 0] = value
    return walk


def flights(mask: np.ndarray) -> list[dict]:
    from build_riverside_west import flights as _f
    out = _f(mask)
    names = ["west_steps", "lane_stair"] if len(out) == 2 else [f"steps_{i}" for i in range(len(out))]
    for f, nm in zip(out, names):
        f["id"] = nm
        if nm == "west_steps":          # climbs to the left, and only the treads are stairs
            f["area"], f["rises"] = [list(p) for p in WEST_STAIR], "left"
    return out


# Night (night_kit): every piece carries its own lights, so they move (and copy) with it in the Placer.
# Local to the piece image's top-left: "glow" rects (windows, open fronts: their dark pixels glow; optional 5th value = strength 0-1),
# "lantern" rects (a lamp's lantern: its bright warm pixels glow), "light" {at, radius, strength, height}.
# Lamps (source lamp-*.png) light up by default, so a lamp copied in the Placer needs nothing more.
LAMP_NIGHT = {"lantern": [[2, 7, 15, 25]], "light": {"at": [9, 16], "radius": 120, "strength": 1.2, "height": 70}}


def night_from_pieces(pieces: list) -> dict:
    out = {"windows": [], "lights": [], "lanterns": []}
    for pc in pieces:
        spec = pc if ("glow" in pc or "light" in pc or "lantern" in pc) else (
            LAMP_NIGHT if pc["source"].startswith("lamp") else {})
        if not spec:
            continue
        w, h = Image.open(PIECE_DIR / f"{pc['id']}.png").size
        x0, y0 = pc["at"][0] - (w - 1) // 2, pc["at"][1] - h
        for i, g in enumerate(spec.get("glow", [])):   # [x0, y0, x1, y1] or [x0, y0, x1, y1, strength]
            a, b, c, d = g[:4]
            out["windows"].append({"id": f"{pc['id']}_{i}", "rect": [x0 + a, y0 + b, x0 + c, y0 + d],
                                   "strength": g[4] if len(g) > 4 else 1.0})
        for a, b, c, d in spec.get("lantern", []):
            out["lanterns"].append([x0 + a, y0 + b, x0 + c, y0 + d])
        lights = spec.get("light", [])
        for l in (lights if isinstance(lights, list) else [lights]):
            out["lights"].append({"id": pc["id"], "at": [x0 + l["at"][0], y0 + l["at"][1]], "radius": l["radius"],
                                  "strength": l.get("strength", 1.0), "height": l.get("height", 0)})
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
    PLACER.mkdir(parents=True, exist_ok=True)
    PIECE_DIR.mkdir(parents=True, exist_ok=True)
    ground = Image.new("RGBA", (W, H))
    cutouts, solids = [], []
    assets = {a["file"]: a for a in man["assets"]}
    walk = box_half(SRC / "walk-mask.png") > 127
    for f in order:
        if f == "ground.png" or f in GROUND:
            ground.alpha_composite(Image.fromarray(snap(layers[f], pal, pal_lab)))
        elif f == "overhead.png":
            ov = snap(layers[f], pal, pal_lab)
            Image.fromarray(ov).save(OUT / "overhead.png")
            Image.fromarray(ov).save(PLACER / "overhead.png")
        elif f in FIXED:
            a = snap(layers[f], pal, pal_lab)
            name = Path(f).stem.replace("-", "_")
            Image.fromarray(a).save(OUT / f"{name}.png")
            cutouts.append({"image": f"{REL}/{name}.png", "base_y": int(assets[f]["base"][1]) // 2})
            solids.append(_rect(assets[f]["collision_footprint_2x"]["rect"]))
        # every other object is a movable piece (below); its painted spot in Chat's walk mask is opened again
        r = assets.get(f, {}).get("collision_footprint_2x", {}).get("rect")
        if r and f not in FIXED:
            q = _rect(r)
            walk[q["y"]:q["y"] + q["h"], q["x"]:q["x"] + q["w"]] = True
    walk = trace(walk)
    g = np.asarray(ground).copy()
    assert g[..., 3].min() == 255, "ground has holes"
    if PASTE_STRIP:
        g[sy:sy + strip.shape[0], sx:sx + strip.shape[1]] = strip   # the square's own top rows, exact
    Image.fromarray(g).save(OUT / "ground.png")
    # the Placer shows ground + pieces + overhead only, so fixed cut-outs (the tree trunk) go on its canvas
    canvas = Image.fromarray(g)
    for c in cutouts:
        canvas.alpha_composite(Image.open(OUT / Path(c["image"]).name).convert("RGBA"))
    canvas.save(PLACER / "ground.png")

    # movable pieces (Placer): Chat's complete stand-alone sprites, placed by "at" = image bottom centre
    if not PIECES.exists():
        PIECES.write_text(_dump({"pieces": _initial_pieces(man, pal, pal_lab)}), encoding="utf-8")
    pieces = json.loads(PIECES.read_text(encoding="utf-8"))["pieces"]
    for pc in pieces:
        img = _piece_image(SRC / "standalone" / pc["source"], pal, pal_lab)
        Image.fromarray(img).save(PIECE_DIR / f"{pc['id']}.png")
        h, w = img.shape[:2]
        x0, y0 = pc["at"][0] - (w - 1) // 2, pc["at"][1] - h
        full = np.zeros((H, W, 4), np.uint8)
        sx0, sy0 = max(0, -x0), max(0, -y0)
        dx0, dy0 = max(0, x0), max(0, y0)
        cw, ch = min(w - sx0, W - dx0), min(h - sy0, H - dy0)
        if cw > 0 and ch > 0:
            full[dy0:dy0 + ch, dx0:dx0 + cw] = img[sy0:sy0 + ch, sx0:sx0 + cw]
        Image.fromarray(full).save(OUT / f"{pc['id']}.png")
        cutouts.append({"image": f"{REL}/{pc['id']}.png", "base_y": max(0, min(int(pc["at"][1]), H))})
        if pc.get("footprint"):
            fx, fy, fw, fh = pc["footprint"]
            q = {"x": pc["at"][0] + fx, "y": pc["at"][1] + fy, "w": fw, "h": fh}
            solids.append(q)
    cutouts.sort(key=lambda c: (c["base_y"], c["image"]))
    walk_img = Image.fromarray((walk * 255).astype(np.uint8))
    walk_img.save(PLACER / "walk.png")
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
    night_kit.light(screen, "market", night_from_pieces(pieces))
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
