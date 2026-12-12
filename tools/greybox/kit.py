"""Shared grey-box kit (docs/village-greybox.md): labelled block terrain and props, a layout
grid, route checks and an overview picture. Plain shapes only, so layouts can be played
and changed cheaply before anything is painted (world production plan, step 2).

Started from the benchmark prototype (branch prototype/benchmark-greybox,
tools/benchmark/build_greybox.py), which stays unmerged.
"""
from __future__ import annotations

import json
from collections import deque
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

T = 32
FOOT = (-10, -10, 20, 10)  # character footprint around the feet anchor
INK, PALE = "#191d27", "#f8ebc5"

# --- Terrain: char -> (name, fill, speck, solid, surface) -----------------------------------
# surface picks the footstep sound: stone in the center, dirt and gravel at the edges.
TERRAIN = {
    ".": ("grass", "#70904e", "#a0b66a", False, "grass"),
    ",": ("dirt", "#c69a70", "#a17450", False, "grass"),
    "g": ("gravel", "#ca9470", "#e1ded1", False, "grass"),
    "a": ("road", "#737d83", "#acb1ad", False, "path"),
    "p": ("cobbles", "#acb1ad", "#737d83", False, "path"),
    "s": ("stairs", "#e1ded1", "#737d83", False, "path"),
    "b": ("bridge", "#8e6638", "#5c442d", False, "path"),
    "m": ("roof", "#a17450", "#743b3b", False, "path"),
    "#": ("water", "#327d80", "#52a6a0", True, "path"),
    "c": ("cliff", "#48515b", "#2c323e", True, "path"),
    "v": ("valley", "#433759", "#65517e", True, "path"),
    "f": ("forest", "#1c382f", "#2d5140", True, "grass"),
    "e": ("hedge", "#2d5140", "#466d43", True, "grass"),
    "w": ("wall", "#51332d", "#80513d", True, "path"),
    "i": ("floor", "#ad7656", "#80513d", False, "path"),
    "d": ("low_grass", "#466d43", "#70904e", False, "grass"),
    "u": ("high_grass", "#a0b66a", "#d1d99d", False, "grass"),
    "t": ("tall_grass", "#466d43", "#a0b66a", False, "grass"),
    "h": ("drop", "#737d83", "#e1ded1", True, "path"),
    "o": ("stone", "#327d80", "#e1ded1", False, "path"),
}
WALKABLE = {c for c, v in TERRAIN.items() if not v[3]}
# Ground rules written into the map legend (D-059): slows the player, covers feet, hops down.
GROUND = {
    "t": {"speed": 0.8, "cover": {"color": "#466d43", "height": 13}},
    "h": {"drop": "down"},
}


def rects_of(col):
    """Collision as a list of rectangles (a prop gives one tuple, several, or None)."""
    return [] if col is None else (col if isinstance(col, list) else [col])


def base(cols, rows, depth):
    """Solid over the bottom `depth` rows, full width."""
    return (0, (rows - depth) * T, cols * T, depth * T)


# --- Props: id -> (cols, rows, layer, fill, label, collision px or None) --------------------
# Shops are labelled by trade, never by a story place. Accent colors follow the area sheet:
# magenta, cobalt, mustard and coral fronts on weathered white and mint.
PROPS = {
    "tree": (2, 3, "objects", "#2d5140", "", (22, 76, 20, 16)),
    "fern": (2, 3, "objects", "#466d43", "", (24, 78, 16, 14)),
    "banana": (2, 3, "objects", "#70904e", "", (24, 78, 16, 14)),
    "bamboo": (1, 3, "objects", "#a0b66a", "", (8, 78, 16, 14)),
    "shrub": (1, 1, "objects", "#466d43", "", (3, 14, 26, 16)),
    "coffee": (1, 1, "objects", "#2d5140", "", (4, 14, 24, 16)),
    "church": (8, 8, "objects", "#e1ded1", "CHURCH", base(8, 8, 4)),
    "cafe": (4, 4, "objects", "#a34d42", "CAFE", base(4, 4, 2)),
    "produce": (4, 4, "objects", "#deb65f", "PRODUCE", base(4, 4, 2)),
    "store": (4, 4, "objects", "#235461", "STORE", base(4, 4, 2)),
    "print": (4, 4, "objects", "#c66f54", "SIGNS", base(4, 4, 2)),
    "pharmacy": (4, 4, "objects", "#52a6a0", "PHARMACY", base(4, 4, 2)),
    "bakery": (4, 4, "objects", "#8b77a3", "BAKERY", base(4, 4, 2)),
    "repair": (4, 4, "objects", "#737d83", "REPAIR", base(4, 4, 2)),
    "house": (4, 4, "objects", "#8ccdc0", "HOUSE", base(4, 4, 2)),
    "house_b": (4, 4, "objects", "#d1d99d", "HOUSE", base(4, 4, 2)),
    "home": (4, 4, "objects", "#f1d489", "HOME", base(4, 4, 2)),
    "plank_house": (4, 3, "objects", "#8e6638", "PLANKS", base(4, 3, 2)),
    "kiosk": (3, 3, "objects", "#65517e", "KIOSK", base(3, 3, 2)),
    "stop": (3, 2, "overhead", "#235461", "BUS STOP", None),
    "stop_bench": (2, 1, "objects", "#76513b", "", (2, 12, 60, 14)),
    "route_board": (1, 2, "objects", "#deb65f", "BUS", (8, 50, 16, 12)),
    "notices": (1, 2, "objects", "#ca9470", "NOTE", (4, 50, 24, 12)),
    "car": (3, 2, "objects", "#52a6a0", "CAR", (2, 14, 92, 46)),
    "car_red": (3, 2, "objects", "#a34d42", "CAR", (2, 14, 92, 46)),
    "awning": (4, 1, "objects", "#e39778", "", None),
    "awning_b": (4, 1, "objects", "#8ccdc0", "", None),
    "bench": (2, 1, "objects", "#76513b", "BENCH", (4, 10, 56, 16)),
    "table": (1, 1, "objects", "#a17450", "", (6, 12, 20, 16)),
    "planter": (1, 1, "objects", "#c66f54", "", (5, 12, 22, 18)),
    "crates": (1, 1, "objects", "#a34d42", "BOX", (1, 4, 30, 27)),
    "parcels": (1, 1, "objects", "#bd9149", "PKG", (1, 4, 30, 27)),
    "tank": (1, 1, "objects", "#191d27", "", (2, 6, 28, 24)),
    "posts": (1, 1, "objects", "#5c442d", "", (0, 22, 32, 6)),
    "lamp": (1, 2, "objects", "#2c323e", "", (11, 52, 10, 10)),
    "sign": (1, 1, "objects", "#ca9470", "SIGN", (10, 20, 12, 10)),
    "laundry": (4, 1, "overhead", "#dfd4e9", "LAUNDRY", None),
    "canopy": (5, 3, "overhead", "#2d5140", "", None),
    "find": (1, 1, "objects", "#deb65f", "FIND", (6, 14, 20, 14)),
    "tracks": (1, 1, "ground_detail", "#50392c", "", None),
    "flowers": (1, 1, "ground_detail", "#f1c1a0", "", None),
    "mat": (1, 1, "ground_detail", "#743b3b", "DOOR", None),
}

# Creature blocks: name -> (body color, accent, body w, body h)
CREATURES = {
    "colibri": ("#52a6a0", "#c66f54", 8, 6),
    "ave": ("#e1ded1", "#c66f54", 12, 9),
    "insecto": ("#d1d99d", "#191d27", 6, 4),
    "tlacuache": ("#acb1ad", "#f1c1a0", 20, 12),
}

HOUSES = {"church", "cafe", "produce", "store", "print", "pharmacy", "bakery", "repair", "house", "house_b",
          "home", "plank_house", "kiosk"}


def font():
    return ImageFont.load_default(10)


def label(d: ImageDraw.ImageDraw, box, text, fill=PALE):
    if not text:
        return
    d.fontmode = "1"
    f = font()
    l, t, r, b = d.textbbox((0, 0), text, font=f)
    x = box[0] + (box[2] - box[0] - (r - l)) // 2 - l
    y = box[1] + (box[3] - box[1] - (b - t)) // 2 - t
    d.text((x, y), text, font=f, fill=fill)


def draw_terrain(d, ox, oy, name, fill, speck):
    d.rectangle((ox, oy, ox + 31, oy + 31), fill=fill)
    if name == "stairs":
        for y in range(0, 32, 8):
            d.rectangle((ox, oy + y + 6, ox + 31, oy + y + 7), fill=speck)
    elif name == "cliff":
        for x in range(3, 32, 8):
            d.line((ox + x, oy, ox + x, oy + 31), fill=speck)
    elif name == "drop":
        for y in (6, 20):
            for i in range(6):
                d.line((ox + 10 + i, oy + y + i, ox + 21 - i, oy + y + i), fill=speck)
    elif name == "stone":
        d.ellipse((ox + 3, oy + 6, ox + 28, oy + 27), fill=speck, outline=INK)
    elif name == "tall_grass":
        for x, y in ((2, 4), (10, 10), (19, 3), (26, 12), (5, 20), (14, 22), (23, 21)):
            d.line((ox + x, oy + y + 8, ox + x + 2, oy + y), fill=speck)
            d.line((ox + x + 4, oy + y + 8, ox + x + 3, oy + y + 1), fill=speck)
    elif name == "bridge":
        for x in range(0, 32, 8):
            d.line((ox + x, oy, ox + x, oy + 31), fill=speck)
    elif name == "cobbles":
        for y0, off in ((0, 0), (8, 8), (16, 0), (24, 8)):
            d.line((ox, oy + y0, ox + 31, oy + y0), fill=speck)
            for x in range(off, 32, 16):
                d.line((ox + x, oy + y0, ox + x, oy + y0 + 7), fill=speck)
    elif name == "road":
        d.rectangle((ox + 14, oy + 2, ox + 17, oy + 12), fill=speck)
    elif name == "roof":
        for y in range(0, 32, 6):
            d.line((ox, oy + y, ox + 31, oy + y), fill=speck)
    elif name == "hedge":
        for x, y in ((2, 3), (14, 8), (24, 2), (6, 18), (19, 21), (27, 15)):
            d.ellipse((ox + x, oy + y, ox + x + 7, oy + y + 7), fill=speck)
    else:
        for x, y in ((4, 6), (19, 3), (11, 20), (26, 25)):
            d.rectangle((ox + x, oy + y, ox + x + 2, oy + y + 1), fill=speck)


def draw_prop(d, ox, oy, pid, cols, rows, fill, text):
    w, h = cols * T, rows * T
    if pid in ("tree", "canopy", "fern", "banana"):
        if pid == "canopy":
            d.ellipse((ox, oy, ox + w - 1, oy + h - 1), fill=fill, outline=INK)
            d.ellipse((ox + 20, oy + 10, ox + w // 2, oy + h // 2), fill="#466d43")
            return
        d.rectangle((ox + 27, oy + 56, ox + 36, oy + 92), fill="#50392c")
        if pid == "fern":  # a crown of fronds on a thin trunk
            for dx, dy in ((-24, 6), (24, 6), (-16, -8), (16, -8), (0, -12)):
                d.ellipse((ox + 20 + dx, oy + 30 + dy, ox + 44 + dx, oy + 44 + dy), fill=fill, outline=INK)
        elif pid == "banana":
            for dx in (-18, 0, 18):
                d.ellipse((ox + 22 + dx, oy + 8, ox + 42 + dx, oy + 64), fill=fill, outline=INK)
        else:
            d.ellipse((ox + 2, oy + 2, ox + 61, oy + 66), fill=fill, outline=INK)
            d.ellipse((ox + 12, oy + 8, ox + 40, oy + 34), fill="#466d43")
    elif pid == "bamboo":
        for x in (6, 14, 22):
            d.rectangle((ox + x, oy + 4, ox + x + 3, oy + h - 2), fill=fill, outline=INK)
    elif pid == "church":
        nave = oy + 2 * T
        d.rectangle((ox + 3 * T, oy, ox + 5 * T - 1, nave), fill=fill, outline=INK)  # tower
        d.rectangle((ox + 3 * T + 22, oy + 18, ox + 5 * T - 23, oy + 40), fill="#342820")
        d.rectangle((ox, nave, ox + w - 1, oy + h - 1), fill=fill, outline=INK)
        d.rectangle((ox + 1, nave + 1, ox + w - 2, oy + h - 4 * T), fill="#c66f54")  # tile roof
        d.rectangle((ox + 3 * T + 8, oy + h - 56, ox + 5 * T - 9, oy + h - 2), fill="#342820")
        label(d, (ox, oy + h - 4 * T, ox + w, oy + h - 56), text, INK)
    elif pid in HOUSES:
        roof = oy + h - 2 * T - 8
        d.rectangle((ox, oy, ox + w - 1, oy + h - 1), fill=fill, outline=INK)
        flat = pid in ("house", "house_b", "home")
        d.rectangle((ox + 1, oy + 1, ox + w - 2, roof), fill="#acb1ad" if flat else "#c66f54")
        if flat:  # water tank on the roof
            d.rectangle((ox + w - 30, oy + 6, ox + w - 10, oy + 26), fill="#191d27")
        if pid == "plank_house":  # patched metal roof
            d.rectangle((ox + 20, oy + 8, ox + 52, oy + 22), fill="#737d83")
        mid = ox + w // 2
        d.rectangle((mid - 12, oy + h - 46, mid + 11, oy + h - 2), fill="#342820")
        for wx in (ox + 6, ox + w - 26):
            d.rectangle((wx, oy + h - 54, wx + 19, oy + h - 36), fill="#f1d489", outline=INK)
        d.rectangle((ox + 1, oy + h - 8, ox + w - 2, oy + h - 2), fill=INK if flat else "#f8ebc5")  # painted band
        label(d, (ox, oy, ox + w, roof), text, INK if pid in ("home", "produce", "house_b") else PALE)
    elif pid == "lamp":
        d.rectangle((ox + 14, oy + 18, ox + 17, oy + 61), fill=fill)
        d.rectangle((ox + 9, oy + 6, ox + 22, oy + 19), fill="#48515b", outline=INK)
    elif pid in ("route_board", "notices"):
        d.rectangle((ox + 14, oy + 30, ox + 17, oy + 61), fill="#5c442d")
        d.rectangle((ox + 2, oy + 6, ox + 29, oy + 34), fill=fill, outline=INK)
        label(d, (ox + 2, oy + 6, ox + 30, oy + 34), text, INK)
    elif pid == "stop":
        for px in (ox + 2, ox + w - 6):
            d.rectangle((px, oy + 18, px + 3, oy + h - 1), fill="#2c323e")
        d.rectangle((ox, oy, ox + w - 1, oy + 22), fill=fill, outline=INK)
        label(d, (ox, oy, ox + w, oy + 22), text)
    elif pid.startswith("awning"):
        d.rectangle((ox, oy, ox + w - 1, oy + 25), fill=fill, outline=INK)
        for x in range(0, w, 24):
            d.rectangle((ox + x, oy + 1, ox + x + 11, oy + 24), fill=PALE)
    elif pid == "laundry":
        d.line((ox, oy + 6, ox + w - 1, oy + 6), fill=INK)
        for x in range(4, w - 14, 18):
            d.rectangle((ox + x, oy + 7, ox + x + 11, oy + 21), fill=fill, outline=INK)
    elif pid == "posts":
        d.line((ox, oy + 20, ox + 31, oy + 20), fill="#a17450", width=2)
        for x in (3, 18):
            d.rectangle((ox + x, oy + 10, ox + x + 4, oy + 28), fill=fill, outline=INK)
    elif pid == "tracks":
        for x, y in ((6, 8), (13, 4), (17, 20), (24, 16)):
            d.ellipse((ox + x, oy + y, ox + x + 4, oy + y + 5), fill=fill)
    elif pid == "flowers":
        for x, y in ((5, 7), (20, 5), (12, 18), (25, 22), (4, 25)):
            d.rectangle((ox + x, oy + y, ox + x + 3, oy + y + 3), fill="#c66f54" if x % 2 else fill)
            d.rectangle((ox + x + 1, oy + y + 4, ox + x + 1, oy + y + 6), fill="#2d5140")
    elif pid in ("coffee", "shrub"):
        d.ellipse((ox + 2, oy + 4, ox + 29, oy + 30), fill=fill, outline=INK)
        if pid == "coffee":
            for x, y in ((9, 12), (18, 18), (14, 9)):
                d.rectangle((ox + x, oy + y, ox + x + 2, oy + y + 2), fill="#a34d42")
    elif pid in ("table", "planter", "tank"):
        d.ellipse((ox + 5, oy + 10, ox + 26, oy + 30), fill=fill, outline=INK)
        if pid == "planter":
            d.ellipse((ox + 6, oy + 2, ox + 25, oy + 16), fill="#70904e", outline=INK)
    else:
        top = 8 if rows == 1 else 12
        d.rectangle((ox + 1, oy + top, ox + w - 2, oy + h - 2), fill=fill, outline=INK)
        label(d, (ox, oy + top, ox + w, oy + h - 1), text, INK if pid in ("find", "parcels") else PALE)


class Pack:
    """Writes the generated parts of one grey-box pack."""

    def __init__(self, root: Path, ns: str, tileset_id: str):
        self.root, self.ns, self.tileset_id = root, ns, tileset_id

    def write(self, rel, doc):
        p = self.root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")

    def build_tileset(self):
        cols = 24
        tiles, spots = [], {}
        for x, (ch, (name, *_r)) in enumerate(TERRAIN.items()):
            spots[name] = x
        cx, cy, shelf, rows_used, place = 0, 1, 0, 1, {}
        for pid in sorted(PROPS, key=lambda k: (-PROPS[k][1], -PROPS[k][0], k)):
            c, r = PROPS[pid][:2]
            if cx + c > cols:
                cx, cy, shelf = 0, cy + shelf, 0
            shelf = max(shelf, r)
            place[pid] = (cx, cy)
            cx += c
            rows_used = max(rows_used, cy + r)
        im = Image.new("RGBA", (cols * T, rows_used * T), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for ch, (name, fill, speck, solid, surf) in TERRAIN.items():
            draw_terrain(d, spots[name] * T, 0, name, fill, speck)
            tiles.append({"id": f"{name}_full", "origin": [spots[name], 0], "layer": "ground", "terrain": name})
        for pid, (c, r, layer, fill, text, col) in PROPS.items():
            px, py = place[pid]
            one = Image.new("RGBA", (c * T, r * T), (0, 0, 0, 0))  # own canvas, so labels cannot spill
            draw_prop(ImageDraw.Draw(one), 0, 0, pid, c, r, fill, text)
            im.paste(one, (px * T, py * T))
            e = {"id": pid, "origin": [px, py], "layer": layer}
            if (c, r) != (1, 1):
                e["size"] = [c, r]
            if col:
                e["collision"] = [dict(zip("xywh", c4)) for c4 in rects_of(col)]
            tiles.append(e)
        out = self.root / "assets/tilesets/greybox.png"
        out.parent.mkdir(parents=True, exist_ok=True)
        im.save(out)
        self.write("tilesets/greybox.json", {"kind": "tilesets", "schema_version": "0.1", "tilesets": [{
            "id": self.tileset_id, "image": "assets/tilesets/greybox.png", "tile_size": T,
            "terrains": [v[0] for v in TERRAIN.values()], "tiles": tiles}]})
        return im, place

    def build_creatures(self):
        defs = []
        for name, (body, accent, bw, bh) in CREATURES.items():
            im = Image.new("RGBA", (96, 128), (0, 0, 0, 0))
            d = ImageDraw.Draw(im)
            for row, facing in enumerate(("down", "left", "right", "up")):
                for col in range(3):
                    ox, oy, foot = col * 32, row * 32, 27
                    w = bw if facing in ("left", "right") else max(6, bw * 2 // 3)
                    x0, y0 = ox + 16 - w // 2, oy + foot - bh - 3
                    for i, lx in enumerate((x0 + 1, x0 + w - 3)):
                        lift = 2 if col == i + 1 else 0
                        d.rectangle((lx, oy + foot - 4, lx + 1, oy + foot - lift), fill=INK)
                    d.ellipse((x0, y0, x0 + w - 1, y0 + bh), fill=body, outline=INK)
                    hs = max(4, min(8, bh))
                    hx = {"left": x0 - 2, "right": x0 + w - hs + 2}.get(facing, ox + 16 - hs // 2)
                    hy = y0 - 3 if facing != "down" else y0 + 1
                    d.ellipse((hx, hy, hx + hs, hy + hs), fill=accent, outline=INK)
                    if col == 0:  # idle frames must touch the baseline row
                        d.rectangle((x0 + 1, oy + foot, x0 + 2, oy + foot), fill=INK)
            p = self.root / f"assets/sprites/creatures/{name}.png"
            p.parent.mkdir(parents=True, exist_ok=True)
            im.save(p)
            rows = {"down": 0, "left": 1, "right": 2, "up": 3}
            defs.append({"id": f"{self.ns}.spr.{name}", "class": "creature", "image": f"assets/sprites/creatures/{name}.png",
                "frame_size": [32, 32], "anchor": [16, 28], "footprint": {"x": -8, "y": -8, "w": 16, "h": 8},
                "animations": {"idle": {"rows": rows, "sequence": [0], "frame_ms": 1000, "loop": True},
                    "walk": {"rows": rows, "sequence": [1, 0, 2, 0], "frame_ms": 110, "advance_px": 10, "loop": True}}})
        self.write("sprites/creatures.json", {"kind": "sprites", "schema_version": "0.1", "sprites": defs})


class Grid:
    def __init__(self, w, h, fill):
        self.w, self.h = w, h
        self.rows = [[fill] * w for _ in range(h)]
        self.props: list[tuple[str, int, int]] = []

    def at(self, x, y):
        return self.rows[y][x] if 0 <= x < self.w and 0 <= y < self.h else "c"

    def rect(self, ch, x0, y0, x1, y1):
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            for x in range(max(0, x0), min(self.w, x1 + 1)):
                self.rows[y][x] = ch

    def trail(self, pts, width=2, ch=",", over=".dut"):
        """A path through corner points; only paints over the terrains in `over`."""
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            n = max(abs(bx - ax), abs(by - ay), 1)
            for i in range(n + 1):
                x, y = round(ax + (bx - ax) * i / n), round(ay + (by - ay) * i / n)
                for dy in range(width):
                    for dx in range(width):
                        if self.at(x + dx, y + dy) in over:
                            self.rows[y + dy][x + dx] = ch

    def put(self, pid, *cells):
        """Base cell is the prop's bottom-left cell."""
        for x, y in cells:
            self.props.append((pid, x, y))

    def prop_rects(self):
        out = []
        for pid, x, y in self.props:
            c, r, _l, _f, _t, col = PROPS[pid]
            for q in rects_of(col):
                out.append((x * T + q[0], (y - r + 1) * T + q[1], q[2], q[3]))
        return out

    def blocked(self):
        """Cells a character's feet cannot stand on: solid terrain or touching a prop."""
        solid = {(x, y) for y in range(self.h) for x in range(self.w) if TERRAIN[self.rows[y][x]][3]}
        rects = self.prop_rects()
        for y in range(self.h):
            for x in range(self.w):
                fx, fy = x * T + 16 + FOOT[0], (y + 1) * T - 6 + FOOT[1]
                if any(fx < a + w and a < fx + FOOT[2] and fy < b + h and b < fy + FOOT[3] for a, b, w, h in rects):
                    solid.add((x, y))
        return solid

    def tiles(self):
        out = {}
        for pid, x, y in self.props:
            out.setdefault(pid, []).append([x, y])
        return [{"tile": k, "cells": v} for k, v in out.items()]

    def legend(self):
        # Solid terrains first: the walkable one beside it then owns the shared corners (D-049).
        order = sorted(TERRAIN, key=lambda c: not TERRAIN[c][3])
        chars = {c for r in self.rows for c in r}
        return [{"char": c, "terrain": TERRAIN[c][0], "surface": TERRAIN[c][4], **({"solid": True} if TERRAIN[c][3] else {}),
                 **GROUND.get(c, {})} for c in order if c in chars]

    def route(self, a, b, closed=(), blocked=None):
        """Cells walked on the shortest route a -> b (drops hop down), or None."""
        bad = (self.blocked() if blocked is None else blocked) | set(closed)
        seen, q = {a: 0}, deque([a])
        while q:
            c = q.popleft()
            if c == b:
                return seen[c]
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                n, m = (c[0] + dx, c[1] + dy), 1
                if self.at(*n) == "h" and dy == 1:
                    while self.at(c[0], c[1] + m) == "h":
                        m += 1
                    n = (c[0], c[1] + m)
                elif n in bad:
                    continue
                if n not in seen and n not in bad and 0 <= n[0] < self.w and 0 <= n[1] < self.h:
                    seen[n] = seen[c] + m
                    q.append(n)
        return None

    def clear_width(self, cells, axis, blocked=None):
        """Narrowest clear run, in cells, across a lane at each of `cells`. `axis` is the
        direction you walk: "x" measures the vertical run, "y" the horizontal one."""
        bad = self.blocked() if blocked is None else blocked
        narrowest = 999
        for x, y in cells:
            dx, dy = (0, 1) if axis == "x" else (1, 0)
            if (x, y) in bad:
                return 0
            n, (a, b) = 1, (x, y)
            while (a - dx, b - dy) not in bad and self.at(a - dx, b - dy) in WALKABLE:
                a, b, n = a - dx, b - dy, n + 1
            a, b = x, y
            while (a + dx, b + dy) not in bad and self.at(a + dx, b + dy) in WALKABLE:
                a, b, n = a + dx, b + dy, n + 1
            narrowest = min(narrowest, n)
        return narrowest

    def picture(self, im, place, path, scale=2):
        out = Image.new("RGBA", (self.w * T, self.h * T))
        names = list(TERRAIN)
        for y, r in enumerate(self.rows):
            for x, ch in enumerate(r):
                i = names.index(ch)
                out.paste(im.crop((i * T, 0, i * T + T, T)), (x * T, y * T))
        rank = {"ground_detail": 0, "objects": 1, "overhead": 2}
        for pid, x, y in sorted(self.props, key=lambda p: (rank[PROPS[p[0]][2]], p[2])):
            c, r = PROPS[pid][:2]
            px, py = place[pid]
            s = im.crop((px * T, py * T, (px + c) * T, (py + r) * T))
            out.alpha_composite(s, (x * T, max(0, (y - r + 1) * T)))
        out.resize((out.width // scale, out.height // scale), Image.NEAREST).save(path)
        return out
