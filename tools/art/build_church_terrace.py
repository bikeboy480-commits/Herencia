"""Church terrace (atrio) in front of the parish church: ChatGPT's layered painting wired as a painted section.

Design: ChatGPT over Claude's 3D blockout guide, Matt's church (take 2) and the square's top rows locked pixel for
pixel (Matt approved 2026-12-17). Zero generations.

Sources (art/painted/church_terrace/chat_v1/), all 1x (Chat's 2x pack halved exactly, nearest):
- layers/*.png: every layer of the pack; full-canvas layers (backdrop, ground, surface-registration, shadows,
  overhead) and cropped pieces placed by placement.json (2x numbers, halved here).
- walk.png: Chat's walk mask (white = feet may go), halved.

Layers people never pass behind (backdrop, terrain, side walls along the stairs, the stairs) are flattened into the
ground image. Everything people can stand behind is a cut-out at its own base line.

Writes content/village_greybox/assets/painted/church_terrace/ and content/village_greybox/painted/church_terrace.json.

    python tools/art/build_church_terrace.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "art/painted/church_terrace/chat_v1"
OUT = ROOT / "content/village_greybox/assets/painted/church_terrace"
DATA = ROOT / "content/village_greybox/painted/church_terrace.json"
REL = "assets/painted/church_terrace"
W, H = 688, 736
GRID = 4

# Flattened into the ground: things beside the walk lines (side walls, stairs, far scenery) that a person
# overlapping them must stay in front of, plus the locked square strip.
GROUND_LAYERS = {
    "backdrop", "ground", "surface-registration", "shadows",
    "west-banana-foliage", "west-upper-residence", "west-cream-residence", "west-pink-residence-edge",
    "rear-rectory", "church-side-gardens", "east-terrace-retaining-wall", "west-side-stairs", "east-side-stairs",
    "west-atrio-boundary-wall", "square-edge-west-locked", "square-edge-east-locked",
}
SKIP = {"overhead"}  # empty in this pack
# Stair flights (docs/painted/stairs.md): each stair layer's box becomes a flight area, so the player
# slows, bobs and is heard on exactly the painted steps.
STAIR_LAYERS = {"west-side-stairs": "west_stairs", "east-side-stairs": "east_stairs"}

SCREEN = "vgb.screen.church_terrace_01"
SPAWNS = [
    {"id": "from_square", "at": [324, 712], "facing": "up"},
    {"id": "from_church", "at": [327, 532], "facing": "down"},
]
EXITS = [
    {"id": "to_square", "rect": {"x": 236, "y": 728, "w": 178, "h": 8}, "to": "vgb.screen.square_02", "spawn": "from_church"},
    {"id": "to_church", "rect": {"x": 300, "y": 520, "w": 54, "h": 6}, "to": "vgb.screen.church_01", "spawn": "from_square"},
]


def arrival_palette() -> np.ndarray:
    plan = json.loads((ROOT / "content/village_greybox/world_plan/main_village.json").read_text(encoding="utf-8"))
    pal = next(p for p in plan["palettes"] if p["id"] == "vgb.palette.arrival")
    return np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for r in pal["ramps"] for c in r["colors"]])


def snap(im: Image.Image, pal: np.ndarray) -> Image.Image:
    """Matt's church (take 2) has 5 colours outside the arrival palette (about 3,700 px, mostly one highlight,
    nearest match 11 RGB away). The section is at the 80-colour cap, so those pixels take the nearest colour."""
    a = np.array(im)
    rgb = a[:, :, :3].reshape(-1, 3).astype(int)
    known = {tuple(c) for c in pal}
    for c in {tuple(x) for x in np.unique(rgb[a[:, :, 3].reshape(-1) > 0], axis=0)} - known:
        m = np.all(rgb == c, axis=1)
        rgb[m] = pal[((pal - np.array(c)) ** 2).sum(1).argmin()]
    a[:, :, :3] = rgb.reshape(a.shape[0], a.shape[1], 3)
    return Image.fromarray(a)


def rects(mask: np.ndarray) -> list[list[int]]:
    """Walkable 4 px cells merged into rectangles (row runs, then equal runs stacked)."""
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


def main() -> None:
    place = json.loads((SRC / "placement.json").read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    ground = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    whole = Image.new("RGBA", (W, H), (0, 0, 0, 0))   # every layer: fills the ground under cut-outs
    pal = arrival_palette()
    cutouts = []
    stairs = []
    for layer in sorted(place["layers"], key=lambda l: l["z"]):
        lid = layer["id"]
        if lid in SKIP:
            continue
        im = Image.open(SRC / "layers" / f"{Path(layer['file']).name}").convert("RGBA")
        x, y = layer["x"] // 2, layer["y"] // 2
        assert im.size == (layer["width"] // 2, layer["height"] // 2), lid
        if lid in STAIR_LAYERS:
            bx0, by0, bx1, by1 = im.getchannel("A").getbbox()
            x0, y0, x1, y1 = x + bx0, y + by0, min(W, x + bx1) - 1, min(H, y + by1) - 1
            stairs.append({"id": STAIR_LAYERS[lid], "area": [[x0, y0], [x1, y0], [x1, y1], [x0, y1]]})
        if lid == "parish-church-locked":
            im = snap(im, pal)
        whole.alpha_composite(im, (x, y))
        if lid in GROUND_LAYERS:
            ground.alpha_composite(im, (x, y))
            continue
        full = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        full.alpha_composite(im, (x, y))
        name = lid.replace("-", "_")
        full.save(OUT / f"{name}.png")
        cutouts.append({"image": f"{REL}/{name}.png", "base_y": layer["base_y"] // 2})
    filled = whole.copy()
    filled.alpha_composite(ground)
    ground = filled
    assert np.array(ground)[:, :, 3].min() == 255, "ground has holes"
    ground.save(OUT / "ground.png")
    cutouts.sort(key=lambda c: (c["base_y"], c["image"]))

    walk = np.asarray(Image.open(SRC / "walk.png").convert("L")) > 127
    walk_rects = rects(walk)
    screen = {
        "id": SCREEN,
        "section": "vgb.section.church_terrace",
        "origin": [0, 0],
        "size": [W, H],
        "image": f"{REL}/ground.png",
        "cutouts": cutouts,
        "ground": [[[x0, y0], [x1, y0], [x1, y1], [x0, y1]] for x0, y0, x1, y1 in walk_rects],
        "stairs": sorted(stairs, key=lambda f: f["id"]),
        "spawns": SPAWNS,
        "exits": EXITS,
        "tags": ["sandbox"],
    }
    doc = {"$schema": "../../../schemas/painted.schema.json", "kind": "painted", "schema_version": "0.1",
           "screens": [screen]}
    DATA.write_text(_dump(doc), encoding="utf-8")

    plan_path = ROOT / "content/village_greybox/world_plan/main_village.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    entry = {"id": "vgb.section.church_terrace", "area": "vgb.area.main_village", "status": "painted",
             "screens_estimate": 1, "links": ["vgb.section.square", "vgb.section.church"],
             "palette": "vgb.palette.arrival", "tags": ["sandbox"],
             "screens": [{"id": SCREEN, "origin": [0, 0], "size": [W, H]}]}
    ids = [s["id"] for s in plan["sections"]]
    if entry["id"] in ids:  # replaced where it stands, so rebuilding never reorders the plan
        plan["sections"][ids.index(entry["id"])] = entry
    else:
        plan["sections"].insert(ids.index("vgb.section.church") + 1, entry)
    for sec in plan["sections"]:
        if sec["id"] == "vgb.section.church":  # the church is entered from the terrace now
            sec["links"] = ["vgb.section.church_terrace"]
    plan_path.write_text(_dump(plan), encoding="utf-8")
    print("wrote", DATA.relative_to(ROOT), "cutouts", len(cutouts), "walk rects", len(walk_rects))


def _dump(doc) -> str:
    """Same layout as the other builders: short number pairs on one line."""
    text = json.dumps(doc, indent=1, ensure_ascii=False)
    return re.sub(r"\[\s+(-?\d+(?:\.\d+)?),\s+(-?\d+(?:\.\d+)?)\s+\]", r"[\1, \2]", text) + "\n"


if __name__ == "__main__":
    main()
