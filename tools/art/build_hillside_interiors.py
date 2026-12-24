"""The hillside homes interiors from Chat's layered paintings: the teal house, the tin-roof block house and the chapel.

Each kit in art/painted/<room>/ is a background plus standing props with placements.json (top-left positions). Props become
cut-outs, sorted by the row they stand on (their placed bottom edge); solids are their footprints, traced by hand. Pixels are
never changed: 2x kits are exact 2x blocks and are read back at 1x.
Writes content/village_greybox/assets/painted/<room>/, painted/<room>.json, routines/<room>.json and the plan entry.
Run from the repo root:

    python tools/art/build_hillside_interiors.py [room ...]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "greybox"))
from build_main_street_shops import Room, write_data  # noqa: E402

LOWER, UPPER = "vgb.section.hillside_lower", "vgb.section.hillside_upper"
# solids: x, y, w, h. people: id, sprite, x, y, facing. lights: x, y, radius.
ROOMS = {
    "casa_teal": dict(
        kit="chat_v1", scale=2, size=(352, 224), gap=(232, 270), street=LOWER,
        solids=[(18, 98, 62, 8), (80, 98, 88, 7), (168, 98, 27, 7), (195, 98, 141, 9),       # desk, sofa, plant, kitchen
                (38, 136, 21, 10), (105, 121, 47, 14), (58, 142, 41, 19),                    # lamp, coffee table, armchair
                (263, 128, 21, 10), (234, 143, 25, 12), (293, 143, 22, 11), (246, 146, 58, 15), (260, 157, 23, 10),
                (24, 190, 28, 16), (43, 196, 28, 12)],
        people=[("senora", "vgb.spr.mujer_2", 228, 119, "up")],
        lights=[(48, 112, 80), (232, 92, 110), (130, 96, 100)]),
    "casa_lamina": dict(
        kit="chat_v1", scale=1, size=(256, 216), gap=(140, 176), street=UPPER,
        solids=[(16, 98, 48, 11), (66, 98, 53, 10), (194, 98, 46, 65), (74, 164, 65, 15),    # stove, sink, bed, table set
                (20, 182, 21, 10), (39, 188, 22, 10)],
        people=[("vecino", "vgb.spr.hombre_1", 156, 122, "down")],
        lights=[(46, 92, 70), (120, 96, 100), (190, 120, 90)]),
    "capilla": dict(
        kit="chat_v3", scale=1, size=(208, 312), gap=(84, 124), street=LOWER, daylight="capilla_sunlight.png",
        solids=[(66, 98, 78, 10), (28, 98, 19, 9), (16, 166, 68, 11), (124, 166, 68, 11), (16, 234, 68, 11),
                (124, 234, 68, 11), (23, 279, 37, 10), (147, 283, 24, 8), (173, 285, 15, 7)],
        people=[("rezando", "vgb.spr.abuela_3", 134, 142, "up")],
        lights=[(104, 84, 100), (41, 266, 70), (104, 200, 120)]),
}


def native(path: Path, scale: int) -> Image.Image:
    img = np.asarray(Image.open(path).convert("RGBA"))
    small = img[::scale, ::scale]
    if not (np.kron(small, np.ones((scale, scale, 1), np.uint8)) == img).all():
        raise SystemExit(f"{path} is not made of {scale}x{scale} blocks")
    return Image.fromarray(small.copy())


def build(name: str) -> None:
    k = ROOMS[name]
    src, (w, h), n = ROOT / "art/painted" / name / k["kit"], k["size"], k["scale"]
    out = ROOT / "content/village_greybox/assets/painted" / name
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    ground = native(src / f"{name}_background.png", n)
    if ground.size != (w, h):
        raise SystemExit(f"{name}: background is {ground.size}, expected {(w, h)}")
    ground.save(out / "ground.png")
    placed = json.loads((src / "placements.json").read_text(encoding="utf-8"))
    if isinstance(placed, dict):
        placed = [{"file": f, **at} for f, at in placed.items()]
    r = Room(name, w, h)
    for p in placed:
        img = native(src / p["file"], n)
        piece, layer = Path(p["file"]).stem, Image.new("RGBA", (w, h), (0, 0, 0, 0))
        layer.paste(img, (p["x"] // n, p["y"] // n))
        layer.save(out / f"front_{piece}.png")
        r.cuts.append((piece, None, layer.getchannel("A").getbbox()[3] - 1))
    extra = {}
    if "daylight" in k:
        native(src / k["daylight"], n).save(out / "daylight.png")
        extra["daylight"] = f"assets/painted/{name}/daylight.png"
    x0, x1 = k["gap"]
    r.walk = [(16, 98, w - 16, h - 16), (x0, h - 16, x1, h)]
    r.solids, r.people, r.lights = k["solids"], k["people"], k["lights"]
    r.spots = [(i, x, y) for i, _, x, y, _ in r.people]
    r.backs = [("back_wall", (16, 8, w - 32, 90), [])]
    r.spawn, r.exit = ((x0 + x1) // 2, h - 24), (x0, h - 10, x1 - x0, 10)
    r.street = (k["street"].replace("section", "screen") + "_01", f"from_{name}")
    write_data(name, r, over=False, links=[k["street"]], extra=extra)
    print("wrote", name, w, h, "pieces", len(placed))


if __name__ == "__main__":
    for room in sys.argv[1:] or ROOMS:
        build(room)
