"""Grotto v3: the shrine garden, the passage behind the church and the cave mouth, ChatGPT's layers as a painted section.

Guide: tools/art/grotto_blender.py (Blender, terrace v8 base; Matt 2026-12-21: much deeper, wraps behind the church,
ends at a real cave; the church is not drawn inside, only its plinth with dark beyond). Chat's pack is exact 2x,
840x1540, 16 full-canvas layers in registration.json order (art/painted/grotto/chat_v3/), binary alpha.

Window: 420x770 at 1x, real scale (26 px/m). Tagged "closeup", so it is drawn at room zoom with soft dark edges, which
also swallow the dark area where the church would be.

Palette (vgb.palette.grotto, base vgb.palette.village): village locked ramps + Chat's colours fitted up to 80 (D-066).

Layers: ground and the lane wall's water channel are the ground; the two rear trees (back corner, left fig) are
cut-outs that fade while the player is behind them; the canopy is the overhead; everything else people pass in front
of or behind is a cut-out at its base line. The cave grate is its own cut-out (cave_grate.png) so a story flag can
later lift it and add an exit into the cave; until then the cave mouth is not walkable.

    python tools/art/build_grotto.py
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
SRC = ROOT / "art/painted/grotto/chat_v3"
OUT = ROOT / "content/village_greybox/assets/painted/grotto"
DATA = ROOT / "content/village_greybox/painted/grotto.json"
PLAN = ROOT / "content/village_greybox/world_plan/main_village.json"
REL = "assets/painted/grotto"
W, H = 420, 770
SECTION = "vgb.section.grotto"
SCREEN = "vgb.screen.grotto_01"
PALETTE = "vgb.palette.grotto"
LOCKED = ("shadow", "stone", "ground", "structure")
MAX_PAL = 80
GROUND = {"layers/ground.png", "layers/lane-water-channel.png"}
OVERHEAD = "layers/overhead.png"
FADE = {"layers/tree-back-corner.png", "layers/tree-left-fig.png", "layers/amate-trunk-and-roots.png"}
FOOT = 6                                      # cut-out footprint depth (1x px) kept out of the walk area

# Walk, 1x, traced by hand on the painting (Chat's mask left out the paving on the right and ran over the wheelbarrow).
WALK = [
    [(216, 344), (290, 344), (302, 358), (334, 360), (332, 398), (350, 406), (280, 406), (280, 462), (258, 468),
     (256, 500), (258, 560), (264, 604), (240, 606), (236, 626), (222, 650), (222, 769), (184, 769), (184, 668),
     (132, 672), (128, 664), (128, 640), (176, 640), (176, 584), (174, 578), (174, 500), (150, 500), (152, 476),
     (164, 452), (186, 424), (196, 400), (212, 372)],
]

SPAWNS = [{"id": "from_terrace", "at": [200, 752], "facing": "up"}]
EXITS = [{"id": "to_terrace", "rect": {"x": 184, "y": 764, "w": 37, "h": 6}, "to": "vgb.screen.church_terrace_01",
          "spawn": "from_grotto"}]
# Where a visitor stops to look (Chat's review feet positions, halved).
SPOTS = [{"id": "shrine", "at": [139, 644]}, {"id": "cave_mouth", "at": [259, 352]}]
# Night: the shrine's candles, the votive rack and the candle stubs at the grate glow (rects 1x).
NIGHT = {"lanterns": [[84, 584, 124, 606], [150, 594, 180, 616], [224, 326, 252, 344]],
         "lights": [{"id": "shrine_candles", "at": [104, 596], "radius": 60, "strength": 0.8, "height": 12},
                    {"id": "votive_rack", "at": [165, 604], "radius": 44, "strength": 0.7, "height": 14},
                    {"id": "cave_candles", "at": [238, 336], "radius": 40, "strength": 0.6, "height": 6}]}


def half(path: Path) -> np.ndarray:
    a = np.asarray(Image.open(path))
    return a[::2, ::2].copy()


def main() -> None:
    reg = json.loads((SRC / "registration.json").read_text(encoding="utf-8"))
    assert tuple(reg["canvas"]) == (2 * W, 2 * H)
    order = [e["file"] for e in reg["assembly_back_to_front"]]
    layers = {f: np.asarray(Image.fromarray(half(SRC / f)).convert("RGBA")) for f in order}

    plan = json.loads(PLAN.read_text(encoding="utf-8"))
    village = next(p for p in plan["palettes"] if p["id"] == "vgb.palette.village")
    locked_ramps = [r for r in village["ramps"] if r["group"] in LOCKED]
    locked = np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for r in locked_ramps for c in r["colors"]])
    seen = np.vstack([a[a[..., 3] > 0][:, :3] for a in layers.values()])
    u, cnt = np.unique(seen, axis=0, return_counts=True)
    free = fit_palette(u, cnt.astype(float), locked, MAX_PAL - len(locked))
    pal = np.vstack([locked, free]); pal_lab = _lab(pal)

    OUT.mkdir(parents=True, exist_ok=True)
    ground = Image.new("RGBA", (W, H))
    cutouts = []
    trace = Image.new("L", (W, H), 0)
    for poly in WALK:
        ImageDraw.Draw(trace).polygon(poly, fill=255)
    walk = np.asarray(trace) > 0
    for f in order:
        a = snap(layers[f], pal, pal_lab)
        if f in GROUND:
            ground.alpha_composite(Image.fromarray(a))
            continue
        name = Path(f).stem.replace("-", "_")
        Image.fromarray(a).save(OUT / f"{name}.png")
        if f == OVERHEAD:
            continue
        alpha = a[..., 3] > 0
        base = int(np.nonzero(alpha)[0].max())
        c = {"image": f"{REL}/{name}.png", "base_y": base}
        if f in FADE:
            c["fade_behind"] = True
        cutouts.append(c)
        foot = alpha.copy(); foot[: max(0, base - FOOT)] = False
        walk &= ~foot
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
        "spawns": SPAWNS,
        "spots": SPOTS,
        "exits": EXITS,
        "tags": ["sandbox", "closeup"],
    }
    screen = night_kit._order(night_kit.light(screen, "grotto", NIGHT))
    doc = {"$schema": "../../../schemas/painted.schema.json", "kind": "painted", "schema_version": "0.1",
           "screens": [screen]}
    DATA.write_text(_dump(doc), encoding="utf-8")

    ramps = [dict(r) for r in locked_ramps]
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
             "links": ["vgb.section.church_terrace"], "palette": PALETTE, "tags": ["sandbox"],
             "screens": [{"id": SCREEN, "origin": [0, 0], "size": [W, H]}]}
    ids = [s["id"] for s in plan["sections"]]
    if SECTION in ids:
        plan["sections"][ids.index(SECTION)] = entry
    else:
        plan["sections"].insert(ids.index("vgb.section.church_terrace") + 1, entry)
    PLAN.write_text(_dump(plan), encoding="utf-8")
    print("wrote", DATA.relative_to(ROOT), "palette", len(pal), "cutouts", len(cutouts), "walk rects", len(walk_rects))


if __name__ == "__main__":
    main()
