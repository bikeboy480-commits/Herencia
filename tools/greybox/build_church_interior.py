"""Church interior (vgb.section.church): ChatGPT's draft 3 painting over the 3D blockout, wired as a
painted section (D-062). Zero generations.

Sources (art/painted/church/):
- room_chat_draft3.png: the room, 688 x 736, 1x, village palette, painted over the blockout render.
- pieces/*.png: free-standing furniture people can walk behind (edge-fixed, ART_STANDARDS sec 9).
- blockout/layout.json: the 3D blockout (blockout/build_church_blockout.py). Its boxes give the
  walls people pass behind, so the cut-out masks follow the real geometry, not a guess.

Writes content/village_greybox/assets/painted/church/ (ground.png + cut-out layers) and
content/village_greybox/painted/church.json. Run from the repo root:

    python tools/greybox/build_church_interior.py
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image

SRC = Path("art/painted/church")
OUT = Path("content/village_greybox/assets/painted/church")
DATA = Path("content/village_greybox/painted/church.json")
W, H = 688, 736
BACKDROP = (27, 23, 37, 255)

# Free-standing pieces: bottom centre in the room (feet line = base_y), and the floor they block.
PIECES = {
    "pulpit": (515, 416),
    "wardrobe": (578, 543),
    "vestment_rack": (586, 600),
    "font": (110, 654),
    "candle_stand": (116, 262),
}

# Walls people pass behind, grouped by their front (feet) line. Names are blockout box prefixes.
# The arcades (x 148-160 / 528-540, piers included) stay in the ground layer and are solid:
# from this camera they are edge-on strips painted as one wall, so nobody walks through them.
WALL_LAYERS = {
    "walls_736": ("west_wall", "west_door_head", "east_wall", "pilaster_", "front_cap"),
    "walls_713": ("bapt_east", "sacr_west", "sacr_door"),
    "walls_528": ("bapt_north", "sacr_north"),
    "piers_350": ("crossing_pier",),
}

# Walkable floor (feet), section pixels. The altar steps and platform are open (flag 198).
GROUND = [
    [[34, 244], [200, 244], [200, 304], [488, 304], [488, 244], [654, 244], [654, 338], [34, 338]],
    [[214, 226], [474, 226], [474, 306], [214, 306]],   # up the altar steps to the platform, in front of the vases
    [[84, 338], [604, 338], [604, 708], [84, 708]],
    [[300, 708], [376, 708], [376, 735], [300, 735]],
]
# Lamps, candles and window light after dark.
LIGHTS = [
    {"at": [340, 150], "radius": 200, "strength": 1.0, "height": 60},
    {"at": [115, 228], "radius": 70, "strength": 1.0, "height": 15},
    {"at": [122, 150], "radius": 60, "strength": 0.6, "height": 40},
    {"at": [568, 150], "radius": 60, "strength": 0.6, "height": 40},
    {"at": [560, 232], "radius": 50, "strength": 0.6, "height": 20},
    {"at": [250, 430], "radius": 140, "strength": 0.6, "height": 120},
    {"at": [430, 430], "radius": 140, "strength": 0.6, "height": 120},
    {"at": [250, 600], "radius": 130, "strength": 0.5, "height": 120},
    {"at": [430, 600], "radius": 130, "strength": 0.5, "height": 120},
    {"at": [110, 630], "radius": 60, "strength": 0.6, "height": 20},
    {"at": [580, 610], "radius": 60, "strength": 0.6, "height": 20},
]
SOLIDS = [
    (294, 226, 102, 16),          # altar table
    (204, 345, 104, 320),         # west pew block
    (380, 345, 104, 320),         # east pew block
    (142, 332, 24, 20), (522, 332, 24, 20),          # crossing piers
    (144, 338, 20, 182), (524, 338, 20, 182),        # arcade lines, piers included
    (80, 518, 70, 12),            # baptistery north wall
    (138, 528, 12, 52), (138, 650, 12, 60),          # baptistery partition (open arch 580-650)
    (538, 518, 70, 12),           # sacristy north wall
    (538, 528, 12, 182),          # sacristy partition, door shut (staff only)
    (543, 244, 26, 12),           # marigold pot
    (550, 658, 56, 20),           # sacristy table (painted in)
]


def piece_rect(name: str) -> tuple[int, int, Image.Image]:
    im = Image.open(SRC / "pieces" / f"{name}.png").convert("RGBA")
    x, y = PIECES[name]
    return x - im.width // 2, y - im.height + 1, im


def piece_solid(name: str) -> tuple[int, int, int, int]:
    x, y = PIECES[name]
    im = Image.open(SRC / "pieces" / f"{name}.png")
    w = im.width - 4
    return (x - w // 2, y - 12, w, 13)


def render_ids(boxes):
    """Which blockout box is seen at each pixel (game camera: screen = (x, z - h))."""
    depth = np.full((H, W), -1e9, np.float32)
    fid = np.full((H, W), -1, np.int32)
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32) + 0.5
    for i, b in enumerate(boxes):
        faces = [("top", b["z0"] - b["h1"], b["z1"] - b["h1"])]
        if b["h1"] > b["h0"]:
            faces.append(("front", b["z1"] - b["h1"], b["z1"] - b["h0"]))
        for kind, y0, y1 in faces:
            x0, x1 = max(0, math.floor(b["x0"])), min(W, math.ceil(b["x1"]))
            r0, r1 = max(0, math.floor(y0)), min(H, math.ceil(y1))
            if r0 >= r1 or x0 >= x1:
                continue
            sy, sx = ys[r0:r1, x0:x1], xs[r0:r1, x0:x1]
            inside = (sy >= y0) & (sy < y1) & (sx >= b["x0"]) & (sx < b["x1"])
            d = (sy + 2 * b["h1"]) if kind == "top" else (2 * b["z1"] - sy)  # z + h along the view ray
            sub = depth[r0:r1, x0:x1]
            win = inside & (d > sub)
            sub[win] = d[win]
            fid[r0:r1, x0:x1][win] = i
    return fid


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    room = Image.open(SRC / "room_chat_draft3.png").convert("RGBA")
    assert room.size == (W, H), room.size
    ground = Image.new("RGBA", (W, H), BACKDROP)
    ground.alpha_composite(room)
    ground.save(OUT / "ground.png")
    rgba = np.array(ground)

    layout = json.loads((SRC / "blockout" / "layout.json").read_text())
    boxes = [b for b in layout["boxes"] if b["group"] == "shell"]  # furniture comes from its own pieces
    fid = render_ids(boxes)
    cutouts = []
    for name, prefixes in WALL_LAYERS.items():
        ids = [i for i, b in enumerate(boxes) if b["name"].startswith(prefixes)]
        mask = np.isin(fid, ids)
        layer = np.zeros_like(rgba)
        layer[mask] = rgba[mask]
        Image.fromarray(layer).save(OUT / f"{name}.png")
        cutouts.append({"image": f"assets/painted/church/{name}.png", "base_y": int(name.rsplit("_", 1)[1])})
    for name in PIECES:
        x, y, im = piece_rect(name)
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        layer.alpha_composite(im, (x, y))
        layer.save(OUT / f"piece_{name}.png")
        cutouts.append({"image": f"assets/painted/church/piece_{name}.png", "base_y": PIECES[name][1]})
    cutouts.sort(key=lambda c: c["base_y"])

    # First-look ceiling sweep (D-065), Matt approved 2026-12-15: Chat's painting reduced to the
    # village palette; light layer computed from the vault geometry (first_look/make_light.py).
    fl_src = SRC / "first_look"
    Image.open(fl_src / "church_first_look.png").convert("RGBA").save(OUT / "first_look.png")
    Image.open(fl_src / "church_first_look_light.png").convert("RGBA").save(OUT / "first_look_light.png")
    first_look = json.loads((fl_src / "first_look-data.json").read_text())

    solids = [dict(zip("xywh", r)) for r in SOLIDS] + [dict(zip("xywh", piece_solid(n))) for n in PIECES]
    screen = {
        "id": "vgb.screen.church_01",
        "section": "vgb.section.church",
        "origin": [0, 0],
        "size": [W, H],
        "image": "assets/painted/church/ground.png",
        "lights": LIGHTS,
        "cutouts": cutouts,
        "ground": GROUND,
        "solids": solids,
        "stairs": [{"id": "altar_steps", "area": [[214, 250], [474, 250], [474, 301], [214, 301]]}],
        # In front of the pews the camera steps back and up, so the whole back wall is in sight (D-075).
        "views": [{"id": "altar_wall", "area": {"x": 30, "y": 220, "w": 628, "h": 126},
                   "show": {"x": 24, "y": 0, "w": 640, "h": 360}}],
        "first_look": first_look,
        "spawns": [{"id": "from_square", "at": [338, 700], "facing": "up"}],
        "exits": [{"id": "to_square", "rect": {"x": 300, "y": 726, "w": 76, "h": 10},
                   "to": "vgb.screen.church_terrace_01", "spawn": "from_church"}],
        "buildings": [{
            # the back (north) wall face: a nave about 9 m high, read as 3 storeys of 80 px
            "id": "north_wall", "wall": {"x": 30, "y": 0, "w": 630, "h": 240}, "storeys": 3,
            "doors": [], "windows": [], "roof_kind": "flat",
        }],
        "tags": ["sandbox", "interior"],
    }
    doc = {"$schema": "../../../schemas/painted.schema.json", "kind": "painted", "schema_version": "0.1",
           "screens": [screen]}
    DATA.write_text(json.dumps(doc, indent=1) + "\n")
    print("wrote", DATA, "cutouts", len(cutouts))


if __name__ == "__main__":
    main()
