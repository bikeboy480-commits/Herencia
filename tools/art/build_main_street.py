"""Builds the painted main street (vgb.section.main_street) from its ground and movable pieces.

    python tools/art/build_main_street.py

The main street runs from the square's south mouth over the bridge to the arrival area. It was painted ground
first (Matt, 2026-12-15): one ChatGPT painting of the whole street ground, then the buildings on top of it, both
over a 3D blockout at the game camera (herencia-content art-src/main_village/main_street/). The buildings are
kept as movable pieces so they can be placed by hand. art/painted/main_street/ holds:

- ground.png      the ground painting (1200 x 1088, origin = square canvas (400, 1056)); rows 0-32 square,
                  760-1056 river + bridge, 1056-1088 arrival top. The painted street is x 256..944; the 256 px
                  wings each side (2026-12-18, tools/art/widen_main_street.py) carry the side streets on, quilted
                  from the painted ground (tools/art/main_street_wings_ground.py)
- pieces.json     {"pieces": [{id, kind, image, at, shadow?, shadow_offset?, footprint?}]}; at = bottom centre of
                  the image's box in section px. Kinds: yard (drawn on the ground), building, lamp, prop.
- pieces/*.png    trimmed RGBA images; *_shadow.png = masks darkening the ground under them
- wires           (in pieces.json) [{"a": "pole_1:0", "b": "a2_papeleria:0", "sag": 5}]: overhead wires between
                  hook points. A piece lists its hooks as "hook": [[dx, dy], ...] relative to its `at`, so wires
                  follow poles and houses when they are moved. A wire ending on a building gets a wall bracket.
- overhead.png    written by this script: overhead_base.png (if any) plus the wires
- night           (in pieces.json, D-068) a lamp piece lights: "light": {"at": [dx, dy] from `at`, "radius",
                  "strength"} (or the lantern is found in the image); a building's "wall_top" (local row where the
                  front wall begins under the roof; "gable": [apex_row, eave_row] for a gable end) says which of its
                  pixels face the street. Its "glow" rects (lit windows) and "open" rects (open doorways), local
                  [x0, y0, x1, y1], glow at night by their dark pixels; an open doorway spills light on the ground.
                  normal_NN.png (walls face the street, ground and roofs face
                  up) lets each lamp light the walls that face it.
- doors           (in pieces.json, D-062) a building's "door": {"rect": local [x0, y0, x1, y1], "to": room screen,
                  "exit": "to_<room>", "spawn": spawn id in the room}: an exit on the sidewalk at the door's foot and
                  a spawn "from_<room>" just in front of it, on the screen that holds them, so a shop door moves with
                  its building.

Composite order: ground, yards, shadows (ground x 0.74, snapped to the section palette), then buildings, lamps
and props by base row. Every non-yard piece becomes a walk-behind cutout and blocks a footprint at its base.
Re-running with nothing moved writes the same files.

Screens: 01 cross street and row A, 02 row B, 03 river walk and bridge. Exits: top to the square (screen 08),
bottom to the arrival area (screen 01).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tools" / "art"))
from build_square import rects, _spans, _dump  # noqa: E402

SRC = REPO / "art" / "painted" / "main_street"
PACK = REPO / "content" / "village_greybox"
OUT = PACK / "assets" / "painted" / "main_street"
SECTION = "vgb.section.main_street"
PALETTE = "vgb.palette.arrival"
SIZE = (1200, 384)
OVERLAP = 32
CELLS = {1: (0, 0), 2: (0, 352), 3: (0, 704)}
SHADOW = np.array([0.74, 0.74, 0.80])
DEFAULT_DEPTH = {"building": 40, "lamp": 4, "prop": 6}

# ground you can't walk on: river water and bank walls outside the bridge deck, bridge parapets
BLOCKED = [(0, 780, 526, 1000), (678, 780, 1200, 1000), (526, 780, 544, 1024), (659, 780, 678, 1024),
           (288, 1060, 472, 1088), (692, 1060, 856, 1088)]     # roofs of the first arrival houses, painted into the bottom edge

EXTRA = {
    1: {"spawns": [{"id": "from_square", "at": [602, 40], "facing": "down"}],
        "exits": [{"id": "to_square", "rect": {"x": 552, "y": 0, "w": 100, "h": 6},
                   "to": "vgb.screen.square_08", "spawn": "from_main_street"}]},
    3: {"spawns": [{"id": "from_arrival", "at": [602, 360], "facing": "up"},
                   {"id": "from_riverside", "at": [16, 38], "facing": "right"}],
        "exits": [{"id": "to_arrival", "rect": {"x": 552, "y": 378, "w": 100, "h": 6},
                   "to": "vgb.screen.arrival_01", "spawn": "from_main_street"},
                  # the river walk carries on west, past the west block, to riverside west
                  {"id": "to_riverside_west", "rect": {"x": 0, "y": 4, "w": 6, "h": 66},
                   "to": "vgb.screen.riverside_west_01", "spawn": "from_main_street"}]},
}


def door_links(pieces: list, imgs: dict) -> dict:
    """Exits and spawns of the shop doors, by screen number (the first screen holding both)."""
    out: dict = {}
    for p in pieces:
        door = p.get("door")
        if not door:
            continue
        bx, by = box_of(p, imgs[p["id"]])
        x0, _, x1, y1 = door["rect"]
        ex, ey, ew = bx + x0 + 2, by + y1 + 1, x1 - x0 - 4
        sx, sy = bx + (x0 + x1) // 2, ey + 18
        for n, (ox, oy) in CELLS.items():
            if ox <= ex and ex + ew <= ox + SIZE[0] and oy <= ey and sy < oy + SIZE[1]:
                room = door["exit"].removeprefix("to_")
                links = out.setdefault(n, {"spawns": [], "exits": []})
                exit_ = {"id": door["exit"], "rect": {"x": ex - ox, "y": ey - oy, "w": ew, "h": 8},
                         "to": door["to"], "spawn": door["spawn"]}
                links["exits"].append(exit_)
                links["spawns"].append({"id": f"from_{room}", "at": [sx - ox, sy - oy], "facing": "down"})
                if "hours" in door:
                    # store hours (D-070): a card hung on the door while closed, read from the doorstep
                    sign = door["closed_sign"]
                    rx0, ry0, rx1, ry1 = sign["rect"]
                    sid = f"{room}_closed"
                    exit_["hours"] = dict(door["hours"])
                    exit_["closed_sign"] = sid
                    links.setdefault("signs", []).append({
                        "id": sid, "rect": {"x": bx + rx0 - ox, "y": by + ry0 - oy, "w": rx1 - rx0, "h": ry1 - ry0},
                        "text": sign["text"], "ink": "#1b1725", "board": {"fill": "#f7f1e3", "edge": "#3f2a22"},
                        "case": "upper", "read_at": [sx - ox, sy - oy], "tags": ["test_only"]})
                break
        else:
            sys.exit(f"door of {p['id']} is on no screen")
    return out


def variant_cutouts(p: dict, img: Image.Image, n: int, origin: tuple[int, int], base: int) -> list:
    """Extra layers of a piece, on the screen at `origin`: `closed_image` (same size as the piece; only
    the pixels that differ are kept, drawn while the shop door is closed) and `night_image`
    ({image, at} local; a lit sign drawn as light at night)."""
    out = []
    bx, by = box_of(p, img)
    ox, oy = origin
    layers = []
    if "closed_image" in p:
        shut = np.array(Image.open(REPO / p["closed_image"]).convert("RGBA"))
        diff = (shut != np.array(img)).any(-1) & (shut[..., 3] > 0)
        shut[~diff] = 0
        layers.append(("closed", Image.fromarray(shut), (0, 0), {"while_closed": p["door"]["exit"]}))
    if "night_image" in p:
        ni = p["night_image"]
        layers.append(("night", Image.open(REPO / ni["image"]).convert("RGBA"), tuple(ni["at"]), {"night": True}))
    for tag, im, (dx, dy), extra in layers:
        layer = Image.new("RGBA", SIZE)
        layer.paste(im, (bx + dx - ox, by + dy - oy), im)
        if not layer.getchannel("A").getbbox():
            continue
        name = f"front_{n:02d}_{p['id']}_{tag}.png"
        layer.save(OUT / name)
        out.append({"image": f"assets/painted/main_street/{name}", "base_y": base, **extra})
    return out


def screen_id(n: int) -> str:
    return f"vgb.screen.main_street_{n:02d}"


def palette() -> np.ndarray:
    plan = json.loads((PACK / "world_plan" / "main_village.json").read_text(encoding="utf-8"))
    p = next(p for p in plan["palettes"] if p["id"] == PALETTE)
    cols = [c for r in p["ramps"] for c in r["colors"]]
    return np.array([[int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in cols])


def box_of(piece: dict, img: Image.Image) -> tuple[int, int]:
    """Top-left of a piece's image in section px (at = bottom centre)."""
    x, y = piece["at"]
    return x - (img.width - 1) // 2, y - img.height


def compose():
    ground = np.array(Image.open(SRC / "ground.png").convert("RGB"))
    H, W = ground.shape[:2]
    pieces = json.loads((SRC / "pieces.json").read_text(encoding="utf-8"))["pieces"]
    imgs = {p["id"]: Image.open(REPO / p["image"]).convert("RGBA") for p in pieces}
    canvas = Image.fromarray(ground).convert("RGBA")
    for p in (p for p in pieces if p["kind"] == "yard"):
        canvas.alpha_composite(imgs[p["id"]], box_of(p, imgs[p["id"]]))
    out = np.array(canvas.convert("RGB"))
    shadow = np.zeros((H, W), bool)
    for p in pieces:
        if "shadow" not in p:
            continue
        m = np.array(Image.open(REPO / p["shadow"]).convert("L")) > 127
        x0, y0 = box_of(p, imgs[p["id"]])
        dx, dy = p.get("shadow_offset", [0, 0])
        x0, y0 = x0 + dx, y0 + dy
        sx, sy = max(0, -x0), max(0, -y0)
        sub = shadow[y0 + sy:y0 + m.shape[0], x0 + sx:x0 + m.shape[1]]
        sub |= m[sy:sy + sub.shape[0], sx:sx + sub.shape[1]]
    if shadow.any():
        pal = palette()
        d = out[shadow].astype(float) * SHADOW
        out[shadow] = pal[np.argmin(((d[:, None, :] - pal[None]) ** 2).sum(-1), 1)]
    canvas = Image.fromarray(out).convert("RGBA")
    standing = sorted((p for p in pieces if p["kind"] != "yard"), key=lambda p: (p["at"][1], p["id"]))
    masks = []
    for p in standing:
        im = imgs[p["id"]]
        x0, y0 = box_of(p, im)
        canvas.alpha_composite(im, (x0, y0))
        layer = Image.new("RGBA", (W, H))
        layer.alpha_composite(im, (x0, y0))
        masks.append((p, np.array(layer)[..., 3] > 0))
    return np.array(canvas.convert("RGB")), masks, pieces, (W, H), imgs


def walk_mask(pieces, size, imgs):
    W, H = size
    walk = np.ones((H, W), bool)
    for x0, y0, x1, y1 in BLOCKED:
        walk[y0:y1, x0:x1] = False
    for p in pieces:
        if p["kind"] == "yard":
            continue
        w, d = p.get("footprint", [imgs[p["id"]].width, DEFAULT_DEPTH.get(p["kind"], 6)])
        x, y = p["at"]
        walk[max(0, y - d):y, max(0, x - w // 2):max(0, x - w // 2 + w)] = False
    return walk


WIRE = (61, 52, 69)          # darkest village ink
BRACKET_LIGHT = (154, 152, 147)


def hook_point(ref: str, by_id: dict) -> tuple[tuple[float, float], dict]:
    pid, _, idx = ref.partition(":")
    p = by_id[pid]
    dx, dy = p["hook"][int(idx or 0)]
    return (p["at"][0] + dx, p["at"][1] + dy), p


def draw_wires(pieces: list, size: tuple[int, int]) -> Image.Image:
    """Overhead layer: the optional painted base plus every wire in pieces.json, as 1 px hanging curves."""
    W, H = size
    base = SRC / "overhead_base.png"
    out = np.array(Image.open(base).convert("RGBA")) if base.exists() else np.zeros((H, W, 4), np.uint8)
    doc = json.loads((SRC / "pieces.json").read_text(encoding="utf-8"))
    by_id = {p["id"]: p for p in pieces}
    for w in doc.get("wires", []):
        (x0, y0), _ = hook_point(w["a"], by_id)
        (x1, y1), pb = hook_point(w["b"], by_id)
        sag = float(w.get("sag", 4))
        n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 2
        prev = None
        for t in np.linspace(0, 1, n):
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t + 4 * sag * t * (1 - t)
            px, py = int(round(x)), int(round(y))
            if (px, py) != prev and 0 <= px < W and 0 <= py < H:
                out[py, px] = WIRE + (255,)
            prev = (px, py)
        if pb["kind"] == "building":           # wall bracket where the service drop ends
            bx, by = int(round(x1)), int(round(y1))
            out[by:by + 2, bx - 1:bx + 1] = WIRE + (255,)
            out[by, bx - 1] = BRACKET_LIGHT + (255,)
    return Image.fromarray(out)


# --- night (D-068): lamp light, window and doorway glow, surface normals
GLOW = (255, 156, 64)
GLOW_CORE = 0.75
GLOW_HALO = 0.3
GLOW_DARK = 0.45            # openings: pixels darker than this inside a glow rect
SPILL_ROWS = 26             # how far an open doorway's light reaches down the sidewalk
SPILL_ALPHA = 0.5
LAMP_LIGHT = {"radius": 150, "strength": 1.5, "height": 100}
LANTERN = (7, 9)            # half size of the lantern box round the light point, lit on the glow layer
# normals as (x right, y up, z out of the screen): the street side of a wall faces the camera and a little
# down the screen; ground and roofs face up (the camera looks down at atan(0.5))
N_WALL = (0.0, -0.447, 0.894)
N_TOP = (0.0, 0.894, 0.447)


def encode_normal(n) -> tuple[int, int, int]:
    return tuple(int(round((c + 1) / 2 * 255)) for c in n)


def wall_mask(p: dict, img: Image.Image) -> np.ndarray:
    """Which pixels of a piece face the street: everything under wall_top (or under a gable's slopes); whole
    piece for lamps and props (vertical things)."""
    a = np.asarray(img)[..., 3] > 0
    h, w = a.shape
    if p["kind"] != "building":
        return a
    top = int(p.get("wall_top", round(h * 0.3)))
    ys, xs = np.mgrid[0:h, 0:w]
    wall = ys >= top
    if "gable" in p:
        apex, eave = p["gable"]
        cx = (w - 1) / 2
        wall = ys >= apex + np.abs(xs - cx) * (eave - apex) / max(cx, 1)
    return a & wall


def openings(p: dict, img: Image.Image) -> tuple[np.ndarray, list]:
    """Lit openings of a building: the dark pixels (glass, gaps between boards, the dark of a doorway) inside
    its "glow" and "open" rects (local [x0, y0, x1, y1]). Returns (mask, doorways): doorways are the (x0, x1)
    spans of the "open" rects, which also spill light on the ground."""
    a = np.asarray(img)
    lum = (a[..., :3].astype(np.float32) / 255) @ np.array([0.299, 0.587, 0.114], np.float32)
    keep = np.zeros(lum.shape, bool)
    for x0, y0, x1, y1 in p.get("glow", []) + p.get("open", []):
        keep[y0:y1, x0:x1] |= (lum[y0:y1, x0:x1] < GLOW_DARK) & (a[y0:y1, x0:x1, 3] > 0)
    return keep, [(x0, x1) for x0, _, x1, _ in p.get("open", [])]


def night_layers(pieces: list, imgs: dict, size: tuple[int, int]):
    """The glow layer (openings lit in proportion to their own shading, a soft halo, doorway spill on the
    ground), the lights (one per lamp) and the normal map, all section sized."""
    from PIL import ImageFilter
    W, H = size
    core = np.zeros((H, W), np.float32)
    spill = np.zeros((H, W), np.float32)
    normal = np.zeros((H, W, 4), np.uint8)
    normal[..., :3] = encode_normal(N_TOP)
    normal[..., 3] = 255
    lights = []
    standing = sorted((p for p in pieces if p["kind"] != "yard"), key=lambda p: (p["at"][1], p["id"]))
    for p in standing:
        img = imgs[p["id"]]
        x0, y0 = box_of(p, img)
        a = np.asarray(img)
        alpha = a[..., 3] > 0
        h, w = alpha.shape
        ys, xs = np.nonzero(alpha)
        wall = wall_mask(p, img)
        on = (ys + y0 >= 0) & (ys + y0 < H) & (xs + x0 >= 0) & (xs + x0 < W)
        ys, xs = ys[on], xs[on]
        normal[ys + y0, xs + x0, :3] = np.where(wall[ys, xs][:, None], encode_normal(N_WALL), encode_normal(N_TOP))
        if p["kind"] == "building":
            lit, doors = openings(p, img)
            lum = (a[..., :3].astype(np.float32) / 255) @ np.array([0.299, 0.587, 0.114], np.float32)
            ly, lx = np.nonzero(lit)
            on = (ly + y0 >= 0) & (ly + y0 < H) & (lx + x0 >= 0) & (lx + x0 < W)
            ly, lx = ly[on], lx[on]
            core[ly + y0, lx + x0] = np.maximum(core[ly + y0, lx + x0], 0.55 + lum[ly, lx])
            base = p["at"][1] - p.get("margin", 0) - 1
            for dx0, dx1 in doors:
                for r in range(SPILL_ROWS):
                    t = r / SPILL_ROWS
                    grow = int(r * 0.6)
                    row = base + 1 + r
                    if 0 <= row < H:
                        c0, c1 = max(0, x0 + dx0 - grow), min(W, x0 + dx1 + grow)
                        spill[row, c0:c1] = np.maximum(spill[row, c0:c1], SPILL_ALPHA * (1 - t) ** 1.6)
        elif p["kind"] == "lamp":
            spec = p.get("light", {})
            if "at" in spec:
                dx, dy = spec["at"]
            else:                      # the lantern: the widest run of pixels in the top third
                widths = alpha[:h // 3].sum(1)
                r = int(np.argmax(widths))
                cols = np.nonzero(alpha[r])[0]
                dx, dy = int(cols.mean()) - (w - 1) // 2, r + 3 - h
            lx0, ly0 = x0 + (w - 1) // 2 + dx, y0 + h + dy
            box = alpha.copy()
            box[:max(0, ly0 - y0 - LANTERN[1]), :] = False
            box[ly0 - y0 + LANTERN[1]:, :] = False
            box[:, :max(0, lx0 - x0 - LANTERN[0])] = False
            box[:, lx0 - x0 + LANTERN[0]:] = False
            by, bx = np.nonzero(box)
            on = (by + y0 >= 0) & (by + y0 < H) & (bx + x0 >= 0) & (bx + x0 < W)
            core[by[on] + y0, bx[on] + x0] = 1.0
            lights.append({"id": p["id"], "at": [p["at"][0] + dx, p["at"][1] + dy],
                           "radius": int(spec.get("radius", LAMP_LIGHT["radius"])),
                           "strength": float(spec.get("strength", LAMP_LIGHT["strength"])),
                           "height": int(spec.get("height", LAMP_LIGHT["height"]))})
    halo = np.asarray(Image.fromarray((np.clip(core, 0, 1) * 255).astype(np.uint8))
                      .filter(ImageFilter.GaussianBlur(4))).astype(np.float32) / 255
    soft_spill = np.asarray(Image.fromarray((np.clip(spill, 0, 1) * 255).astype(np.uint8))
                            .filter(ImageFilter.GaussianBlur(3))).astype(np.float32) / 255
    al = np.clip(np.maximum(np.maximum(core * GLOW_CORE, halo * GLOW_HALO * 2), soft_spill), 0, 1)
    glow = np.zeros((H, W, 4), np.uint8)
    glow[..., :3] = GLOW
    glow[..., 3] = (al * 255).astype(np.uint8)
    glow[al == 0] = 0
    return Image.fromarray(glow), lights, Image.fromarray(normal)


def main() -> None:
    g, masks, pieces, size, imgs = compose()
    glow, lights, normal = night_layers(pieces, imgs, size)
    lit = set()
    walk = walk_mask(pieces, size, imgs)
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.png"):
        old.unlink()
    Image.fromarray(g).save(SRC / "composite.png")
    overhead = draw_wires(pieces, size)
    overhead.save(SRC / "overhead.png")
    Image.fromarray((walk * 255).astype(np.uint8)).save(SRC / "walk.png")
    screens = []
    doors = door_links(pieces, imgs)
    for n, (ox, oy) in CELLS.items():
        Image.fromarray(g[oy:oy + SIZE[1], ox:ox + SIZE[0]]).convert("RGBA").save(OUT / f"screen_{n:02d}.png")
        sc = {"id": screen_id(n), "section": SECTION, "origin": [ox, oy], "size": list(SIZE),
              "image": f"assets/painted/main_street/screen_{n:02d}.png"}
        # every screen gets an overhead layer (empty until wires go in) so the seam check compares like with like
        overhead.crop((ox, oy, ox + SIZE[0], oy + SIZE[1])).save(OUT / f"overhead_{n:02d}.png")
        sc["overhead"] = f"assets/painted/main_street/overhead_{n:02d}.png"
        cutouts = []
        for p, m in masks:
            sub = m[oy:oy + SIZE[1], ox:ox + SIZE[0]]
            if not sub.any():
                continue
            local = np.zeros((SIZE[1], SIZE[0], 4), np.uint8)
            local[sub, :3] = g[oy:oy + SIZE[1], ox:ox + SIZE[0]][sub]
            local[sub, 3] = 255
            name = f"front_{n:02d}_{p['id']}.png"
            Image.fromarray(local).save(OUT / name)
            base = min(SIZE[1], max(0, p["at"][1] - oy))
            cutouts.append({"image": f"assets/painted/main_street/{name}", "base_y": base})
            cutouts += variant_cutouts(p, imgs[p["id"]], n, (ox, oy), base)
        if cutouts:
            sc["cutouts"] = cutouts
        box = (ox, oy, ox + SIZE[0], oy + SIZE[1])
        gl = glow.crop(box)
        if gl.getbbox():
            gl.save(OUT / f"night_glow_{n:02d}.png")
            sc["night_glow"] = f"assets/painted/main_street/night_glow_{n:02d}.png"
        normal.crop(box).save(OUT / f"normal_{n:02d}.png")
        sc["normal"] = f"assets/painted/main_street/normal_{n:02d}.png"
        # each light belongs to the first screen holding it, so overlaps do not light twice
        here = [l for l in lights if l["id"] not in lit and ox <= l["at"][0] < ox + SIZE[0] and oy <= l["at"][1] < oy + SIZE[1]]
        lit |= {l["id"] for l in here}
        if here:
            sc["lights"] = [{"at": [l["at"][0] - ox, l["at"][1] - oy], "radius": l["radius"], "strength": l["strength"],
                             "height": l["height"]} for l in here]
        sc["ground"] = [[[x0, y0], [x1 - 1, y0], [x1 - 1, y1 - 1], [x0, y1 - 1]]
                        for x0, y0, x1, y1 in rects(walk[oy:oy + SIZE[1], ox:ox + SIZE[0]])]
        extra = {k: list(v) for k, v in EXTRA.get(n, {}).items()}
        for k, v in doors.get(n, {}).items():
            extra[k] = extra.get(k, []) + v
        sc.update(extra)
        screens.append(sc)

    doc = {"$schema": "../../../schemas/painted.schema.json", "kind": "painted", "schema_version": "0.1",
           "screens": screens}
    import night_kit  # extra lit windows and lamps (art/painted/main_street/night_extra.json)
    night_kit.light_sections(doc, "main_street")
    (PACK / "painted" / "main_street.json").write_text(_dump(doc), encoding="utf-8")

    plan_path = PACK / "world_plan" / "main_village.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    entry = {"id": SECTION, "area": "vgb.area.main_village", "status": "painted", "screens_estimate": 3,
             "links": ["vgb.section.arrival", "vgb.section.square", "vgb.section.riverside_west"], "palette": PALETTE,
             "screens": [{"id": s["id"], "origin": s["origin"], "size": s["size"]} for s in screens]}
    # replaced where it stands, so rebuilding one section never reorders the plan
    ids = [s["id"] for s in plan["sections"]]
    if SECTION in ids:
        plan["sections"][ids.index(SECTION)] = entry
    else:
        plan["sections"].append(entry)
    joins = [j for j in plan.get("joins", []) if not j["id"].startswith("vgb.join.main_street_")]
    for a, b in ((1, 2), (2, 3)):
        ax, ay = CELLS[a]
        prof = walk[ay + SIZE[1] - OVERLAP // 2, ax:ax + SIZE[0]]
        joins.append({"id": f"vgb.join.main_street_{a:02d}_{b:02d}", "a": screen_id(a), "b": screen_id(b),
                      "edge": "south", "overlap": OVERLAP, "first": "a", "walk": _spans(prof)})
    plan["joins"] = sorted(joins, key=lambda j: j["id"])
    plan_path.write_text(_dump(plan), encoding="utf-8")
    print(f"{len(screens)} screens, {sum(len(s['ground']) for s in screens)} walk rects, "
          f"{sum(len(s.get('cutouts', [])) for s in screens)} cutouts")


if __name__ == "__main__":
    main()
