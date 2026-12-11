#!/usr/bin/env python3
"""Draws and lays out the grey-box benchmark (docs/benchmark-scene.md, stage 1).

Writes the generated parts of the noncanonical pack content/benchmark_01: the labelled
block tileset, the creature block sprites and the two maps. Edit the layout here and rerun:

    python tools/benchmark/build_greybox.py            (writes the pack, prints a check)
    python tools/benchmark/build_greybox.py --picture out.png   (also draws an overview)

Everything is a placeholder: flat Herencia-48 colors, hard edges, names written on blocks.
"""
from __future__ import annotations

import json
import math
import sys
from collections import deque
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[2]
PACK = REPO / "content" / "benchmark_01"
T = 32
W, H = 112, 44
FOOT = (-10, -10, 20, 10)  # character footprint around the feet anchor
INK, PALE = "#191d27", "#f8ebc5"

# --- Terrain: char -> (name, fill, speck, solid, surface) -----------------------------------
TERRAIN = {
    ".": ("grass", "#70904e", "#a0b66a", False, "grass"),
    ",": ("path", "#c69a70", "#a17450", False, "path"),
    "p": ("plaza", "#acb1ad", "#737d83", False, "path"),
    "s": ("stairs", "#e1ded1", "#737d83", False, "path"),
    "b": ("bridge", "#8e6638", "#5c442d", False, "path"),
    "#": ("water", "#327d80", "#52a6a0", True, "path"),
    "c": ("cliff", "#48515b", "#2c323e", True, "path"),
    "v": ("valley", "#433759", "#65517e", True, "path"),
    "f": ("forest", "#1c382f", "#2d5140", True, "grass"),
    "w": ("wall", "#51332d", "#80513d", True, "path"),
    "i": ("floor", "#ad7656", "#80513d", False, "path"),
    # Heights read by color: the higher the ground, the lighter the grass.
    "d": ("low_grass", "#466d43", "#70904e", False, "grass"),
    "u": ("high_grass", "#a0b66a", "#d1d99d", False, "grass"),
    # Ground that changes how you move (benchmark.gd: TERRAIN_SPEED and hops).
    "t": ("tall_grass", "#466d43", "#a0b66a", False, "grass"),
    "l": ("vines", "#2d5140", "#a0b66a", False, "grass"),
    "h": ("drop", "#737d83", "#e1ded1", True, "path"),
    "o": ("stone", "#327d80", "#e1ded1", False, "path"),
    "r": ("shallows", "#8ccdc0", "#c8ebdd", False, "path"),
    "n": ("sand", "#e5c6a0", "#f1c1a0", False, "path"),
    "k": ("cave", "#342820", "#50392c", False, "path"),
    "q": ("waterfall", "#c8ebdd", "#52a6a0", True, "path"),
}

# --- Props: id -> (cols, rows, layer, fill, label, collision px or None) --------------------
def rects_of(col):
    """Collision as a list of rectangles (a prop gives one tuple, several, or None)."""
    return [] if col is None else (col if isinstance(col, list) else [col])


def base(cols, rows, depth):
    """Solid over the bottom `depth` rows, full width."""
    return (0, (rows - depth) * T, cols * T, depth * T)


PROPS = {
    "tree": (2, 3, "objects", "#2d5140", "", (22, 76, 20, 16)),
    "house": (6, 5, "objects", "#80513d", "HOUSE", base(6, 5, 3)),
    "store": (8, 6, "objects", "#235461", "GENERAL STORE", base(8, 6, 4)),
    "bakery": (8, 6, "objects", "#a34d42", "BAKERY", [(0, 64, 256, 96), (0, 160, 128, 32), (160, 160, 96, 32)]),
    "granary": (6, 8, "objects", "#8e6638", "GRANARY", base(6, 8, 4)),
    "stall_red": (3, 1, "objects", "#c66f54", "STALL", (0, 4, 96, 24)),
    "stall_blue": (3, 1, "objects", "#52a6a0", "STALL", (0, 4, 96, 24)),
    "awning_red": (3, 3, "overhead", "#e39778", "", None),
    "awning_blue": (3, 3, "overhead", "#8ccdc0", "", None),
    "well": (2, 2, "objects", "#737d83", "WELL", (2, 26, 60, 36)),
    "bench": (2, 1, "objects", "#76513b", "GAME", (4, 10, 56, 16)),
    "crates": (1, 1, "objects", "#bd9149", "BOX", (1, 4, 30, 27)),
    "cart": (3, 2, "objects", "#8e6638", "CART", (4, 34, 88, 26)),
    "lamp": (1, 2, "objects", "#2c323e", "", (11, 52, 10, 10)),
    "arch": (6, 2, "overhead", "#65517e", "MARKET ARCH", None),
    "bunting": (6, 1, "overhead", "#deb65f", "FLAGS", None),
    "laundry": (4, 1, "overhead", "#dfd4e9", "LAUNDRY", None),
    "canopy": (5, 3, "overhead", "#2d5140", "", None),
    "campfire": (1, 1, "objects", "#c66f54", "FIRE", (4, 10, 24, 18)),
    "shrine": (1, 2, "objects", "#8b77a3", "SHRINE", (2, 36, 28, 26)),
    "washtub": (2, 1, "objects", "#8ccdc0", "WASH", (2, 6, 60, 22)),
    "sign": (1, 1, "objects", "#ca9470", "SIGN", (10, 20, 12, 10)),
    "den": (2, 1, "objects", "#342820", "DEN", (0, 2, 64, 20)),
    "shrub": (1, 1, "objects", "#466d43", "", (3, 14, 26, 16)),
    "oven": (2, 2, "objects", "#743b3b", "OVEN", (0, 24, 64, 38)),
    "counter": (3, 1, "objects", "#a17450", "COUNTER", (0, 6, 96, 22)),
    "find": (1, 1, "objects", "#deb65f", "FIND", (6, 14, 20, 14)),
    "tracks": (1, 1, "ground_detail", "#50392c", "", None),
    "flowers": (1, 1, "ground_detail", "#f1c1a0", "", None),
    "mat": (1, 1, "ground_detail", "#743b3b", "IN", None),
    "cave_roof": (7, 3, "overhead", "#48515b", "CAVE", None),
    "chewed": (1, 1, "ground_detail", "#d1d99d", "", None),
}

# Creature blocks: name -> (body color, accent, body w, body h)
CREATURES = {
    "ave": ("#e1ded1", "#c66f54", 12, 9),
    "pastador": ("#ad7656", "#f4d2b0", 24, 17),
    "cazador": ("#433759", "#deb65f", 22, 12),
    "ladron": ("#737d83", "#191d27", 16, 11),
    "timida": ("#8ccdc0", "#29253f", 20, 14),
}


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
    elif name == "vines":
        for x in (6, 22):
            d.rectangle((ox + x, oy, ox + x + 2, oy + 31), fill=speck)
        for y in range(3, 32, 8):
            d.rectangle((ox + 6, oy + y, ox + 24, oy + y + 2), fill=speck)
    elif name == "drop":
        for y in (6, 20):
            for i in range(6):
                d.line((ox + 10 + i, oy + y + i, ox + 21 - i, oy + y + i), fill=speck)
    elif name == "stone":
        d.ellipse((ox + 3, oy + 6, ox + 28, oy + 27), fill=speck, outline=INK)
    elif name == "waterfall":
        for x in range(2, 32, 6):
            d.line((ox + x, oy, ox + x, oy + 31), fill=speck, width=2)
    elif name == "tall_grass":
        for x, y in ((2, 4), (10, 10), (19, 3), (26, 12), (5, 20), (14, 22), (23, 21)):
            d.line((ox + x, oy + y + 8, ox + x + 2, oy + y), fill=speck)
            d.line((ox + x + 4, oy + y + 8, ox + x + 3, oy + y + 1), fill=speck)
    elif name == "bridge":
        for x in range(0, 32, 8):
            d.line((ox + x, oy, ox + x, oy + 31), fill=speck)
    elif name == "plaza":
        d.line((ox, oy + 15, ox + 31, oy + 15), fill=speck)
        d.line((ox + 15, oy, ox + 15, oy + 15), fill=speck)
        d.line((ox + 31, oy + 16, ox + 31, oy + 31), fill=speck)
    else:
        for x, y in ((4, 6), (19, 3), (11, 20), (26, 25)):
            d.rectangle((ox + x, oy + y, ox + x + 2, oy + y + 1), fill=speck)


def draw_prop(d, ox, oy, pid, cols, rows, fill, text):
    w, h = cols * T, rows * T
    if pid in ("tree", "canopy"):
        if pid == "tree":
            d.rectangle((ox + 27, oy + 56, ox + 36, oy + 92), fill="#50392c")
            d.ellipse((ox + 2, oy + 2, ox + 61, oy + 66), fill=fill, outline=INK)
            d.ellipse((ox + 12, oy + 8, ox + 40, oy + 34), fill="#466d43")
        else:
            d.ellipse((ox, oy, ox + w - 1, oy + h - 1), fill=fill, outline=INK)
            d.ellipse((ox + 20, oy + 10, ox + w // 2, oy + h // 2), fill="#466d43")
    elif pid in ("house", "store", "bakery", "granary"):
        roof = oy + h - 3 * T - 8
        d.rectangle((ox, oy, ox + w - 1, oy + h - 1), fill=fill, outline=INK)
        d.rectangle((ox + 1, roof, ox + w - 2, oy + h - 2), fill="#f1c1a0" if pid != "granary" else "#f1d489")
        mid = ox + (cols // 2) * T
        d.rectangle((mid + 4, oy + h - 46, mid + 27, oy + h - 2), fill="#342820")
        for wx in (ox + 14, ox + w - 38):
            d.rectangle((wx, oy + h - 62, wx + 23, oy + h - 40), fill="#f1d489", outline=INK)
        if pid in ("store", "bakery"):  # open front
            d.rectangle((ox + 48, oy + h - 40, ox + 108, oy + h - 14), fill="#5c442d", outline=INK)
        label(d, (ox, oy, ox + w, roof), text)
    elif pid == "lamp":
        d.rectangle((ox + 14, oy + 18, ox + 17, oy + 61), fill=fill)
        d.rectangle((ox + 9, oy + 6, ox + 22, oy + 19), fill="#48515b", outline=INK)
    elif pid == "arch":
        d.rectangle((ox, oy, ox + w - 1, oy + 33), fill=fill, outline=INK)
        for px in (ox, ox + w - 12):
            d.rectangle((px, oy + 33, px + 11, oy + h - 1), fill=fill, outline=INK)
        label(d, (ox, oy, ox + w, oy + 33), text)
    elif pid.startswith("awning"):
        for px in (ox + 2, ox + w - 5):
            d.rectangle((px, oy + 20, px + 2, oy + h - 1), fill="#50392c")
        d.rectangle((ox, oy, ox + w - 1, oy + 25), fill=fill, outline=INK)
        for x in range(0, w, 24):
            d.rectangle((ox + x, oy + 1, ox + x + 11, oy + 24), fill=PALE)
    elif pid in ("bunting", "laundry"):
        d.line((ox, oy + 6, ox + w - 1, oy + 6), fill=INK)
        for x in range(4, w - 14, 18):
            d.rectangle((ox + x, oy + 7, ox + x + 11, oy + 21), fill=fill, outline=INK)
    elif pid == "tracks":
        for x, y in ((6, 8), (13, 4), (17, 20), (24, 16)):
            d.ellipse((ox + x, oy + y, ox + x + 4, oy + y + 5), fill=fill)
    elif pid in ("flowers", "chewed"):
        for x, y in ((5, 7), (20, 5), (12, 18), (25, 22), (4, 25)):
            d.rectangle((ox + x, oy + y, ox + x + 3, oy + y + 3), fill=fill)
            d.rectangle((ox + x + 1, oy + y + 4, ox + x + 1, oy + y + 6), fill="#2d5140")
    else:
        top = 8 if rows == 1 else 12
        d.rectangle((ox + 1, oy + top, ox + w - 2, oy + h - 2), fill=fill, outline=INK)
        label(d, (ox, oy + top, ox + w, oy + h - 1), text, INK if pid in ("find", "washtub") else PALE)


def build_tileset():
    cols = 24
    spots, tiles = [], []
    x = 0
    for ch, (name, *_rest) in TERRAIN.items():
        spots.append((name, x, 0))
        x += 1
    rows_used = 1
    # Shelf packing, tallest first.
    cx, cy, shelf = 0, 1, 0
    place = {}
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
        sx = next(s for s in spots if s[0] == name)[1]
        draw_terrain(d, sx * T, 0, name, fill, speck)
        tiles.append({"id": f"{name}_full", "origin": [sx, 0], "layer": "ground", "terrain": name})
    for pid, (c, r, layer, fill, text, col) in PROPS.items():
        px, py = place[pid]
        one = Image.new("RGBA", (c * T, r * T), (0, 0, 0, 0))  # its own canvas, so labels cannot spill
        draw_prop(ImageDraw.Draw(one), 0, 0, pid, c, r, fill, text)
        im.paste(one, (px * T, py * T))
        e = {"id": pid, "origin": [px, py], "layer": layer}
        if (c, r) != (1, 1):
            e["size"] = [c, r]
        if col:
            e["collision"] = [dict(zip("xywh", c4)) for c4 in rects_of(col)]
        tiles.append(e)
    out = PACK / "assets/tilesets/greybox.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out)
    write("tilesets/greybox.json", {"kind": "tilesets", "schema_version": "0.1", "tilesets": [{
        "id": "bmk.ts.greybox", "image": "assets/tilesets/greybox.png", "tile_size": T,
        "terrains": [v[0] for v in TERRAIN.values()], "tiles": tiles}]})
    return im, place


def build_creatures():
    defs = []
    for name, (body, accent, bw, bh) in CREATURES.items():
        im = Image.new("RGBA", (96, 128), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for row, facing in enumerate(("down", "left", "right", "up")):
            for col in range(3):
                ox, oy, foot = col * 32, row * 32, 27
                w = bw if facing in ("left", "right") else max(8, bw * 2 // 3)
                x0, y0 = ox + 16 - w // 2, oy + foot - bh - 3
                for i, lx in enumerate((x0 + 2, x0 + w - 4)):
                    lift = 2 if col == i + 1 else 0
                    d.rectangle((lx, oy + foot - 4, lx + 1, oy + foot - lift), fill=INK)
                d.ellipse((x0, y0, x0 + w - 1, y0 + bh), fill=body, outline=INK)
                hx = {"left": x0 - 2, "right": x0 + w - 6}.get(facing, ox + 12)
                hy = y0 - 3 if facing != "down" else y0 + 1
                d.ellipse((hx, hy, hx + 8, hy + 8), fill=accent, outline=INK)
                if facing != "up":
                    d.point((hx + (2 if facing == "left" else 5), hy + 4), fill=INK)
                # Idle frames must touch the baseline row.
                if col == 0:
                    d.rectangle((x0 + 2, oy + foot, x0 + 3, oy + foot), fill=INK)
        p = PACK / f"assets/sprites/creatures/{name}.png"
        p.parent.mkdir(parents=True, exist_ok=True)
        im.save(p)
        rows = {"down": 0, "left": 1, "right": 2, "up": 3}
        defs.append({"id": f"bmk.spr.{name}", "class": "creature", "image": f"assets/sprites/creatures/{name}.png",
            "frame_size": [32, 32], "anchor": [16, 28], "footprint": {"x": -8, "y": -8, "w": 16, "h": 8},
            "animations": {"idle": {"rows": rows, "sequence": [0], "frame_ms": 1000, "loop": True},
                "walk": {"rows": rows, "sequence": [1, 0, 2, 0], "frame_ms": 110, "advance_px": 10, "loop": True}}})
    write("sprites/creatures.json", {"kind": "sprites", "schema_version": "0.1", "sprites": defs})


# --- Layout ---------------------------------------------------------------------------------
class Grid:
    def __init__(self, w, h, fill):
        self.w, self.h = w, h
        self.rows = [[fill] * w for _ in range(h)]
        self.props: list[tuple[str, int, int]] = []

    def rect(self, ch, x0, y0, x1, y1):
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            for x in range(max(0, x0), min(self.w, x1 + 1)):
                self.rows[y][x] = ch

    def trail(self, pts, width=2, ch=","):
        """A path through corner points; only paints over grass."""
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            n = max(abs(bx - ax), abs(by - ay), 1)
            for i in range(n + 1):
                x, y = round(ax + (bx - ax) * i / n), round(ay + (by - ay) * i / n)
                for dy in range(width):
                    for dx in range(width):
                        if self.rows[y + dy][x + dx] in ".du":
                            self.rows[y + dy][x + dx] = ch

    def put(self, pid, *cells):
        """Base cell is the prop's bottom-left cell."""
        for x, y in cells:
            self.props.append((pid, x, y))

    def blocked(self):
        solid = {(x, y) for y in range(self.h) for x in range(self.w) if TERRAIN[self.rows[y][x]][3]}
        rects = []
        for pid, x, y in self.props:
            c, r, _l, _f, _t, col = PROPS[pid]
            for q in rects_of(col):
                rects.append((x * T + q[0], (y - r + 1) * T + q[1], q[2], q[3]))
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


def bump(x, at, width, height):
    return height * math.exp(-(((x - at) / width) ** 2))


def ridge_edge(x):
    """First row below the high ridge: two spurs of rock reach south and turn the path."""
    return round(8.5 + 1.2 * math.sin(x / 3.1) + bump(x, 11, 2.7, 14) + bump(x, 31, 2.9, 13))


def shelf_edge(x):
    """First row below the middle shelf: two bays of low ground bite into it."""
    return round(29.5 + 0.8 * math.sin(x / 2.3) - bump(x, 18, 3.4, 8) - bump(x, 38, 2.6, 6))


def wild(g):
    """Columns 0 to 47: a ridge (2), a shelf (1) and a valley floor (0), joined by stairs,
    vines, one-way drops, stepping stones, a log, a cave and a ford."""
    right = 47
    level = [[0] * (right + 1) for _ in range(H)]
    for x in range(right + 1):
        for y in range(H):
            level[y][x] = 2 if y < ridge_edge(x) else (1 if y < (28 if x > 41 else shelf_edge(x)) else 0)
            if 18 <= x <= 24 and y >= 9:      # the gorge the stream has cut
                level[y][x] = 0
    for x in range(1, right + 1):
        for y in range(H):
            here = level[y][x]
            g.rows[y][x] = "d.u"[here]
            above = [level[y - n][x] for n in (1, 2) if y - n >= 0]
            side = [level[y][x + n] for n in (-1, 1) if 0 <= x + n <= right]
            below = [level[y + 1][x]] if y + 1 < H else []
            if any(v > here for v in above + side + below):
                g.rows[y][x] = "c"

    def face(x, edge):
        """Rows of the cliff face under an edge at column x."""
        y, out = edge(x), []
        while g.rows[y][x] == "c":
            out.append(y)
            y += 1
        return out

    def join(ch, edge, *cols):
        for x in cols:
            for y in face(x, edge):
                g.rows[y][x] = ch

    g.rect("f", 0, 0, right, 2)
    g.rect("f", 0, 0, 0, 41)
    g.rect("f", 48, 8, 50, 27)
    g.rect("c", 48, 0, 50, 7)
    g.rect("v", 0, 42, 47, 43)
    # Water: a stream over the ridge, a fall into the gorge, and the river to the village.
    g.rect("#", 19, 0, 23, 8)
    g.rect("q", 19, 9, 23, 11)
    g.rect("#", 19, 12, 23, 36)
    g.rect("#", 1, 37, 47, 41)
    # Ways between the heights. Vines go both ways, drops only down.
    join("l", ridge_edge, 5, 27)
    join("h", ridge_edge, 15, 36, 42)
    join("s", shelf_edge, 6, 7)
    join("l", shelf_edge, 29)
    join("h", shelf_edge, 13, 26, 34)
    # Ways across the water.
    g.rect("b", 17, 5, 25, 5)        # fallen log on the ridge
    g.rect("b", 17, 14, 25, 15)      # bridge on the shelf
    for x in (20, 22):               # stepping stones on the valley floor
        g.rect("o", x, 34, x, 34)
    g.rect("r", 30, 37, 35, 38)      # ford to a sandbank
    g.rect("n", 29, 39, 36, 40)
    # A cave through the second spur.
    g.rect("k", 27, 15, 35, 16)
    for x in (27, 28, 34, 35):       # open both mouths onto the shelf
        for y in (15, 16):
            if level[y][x] == 1:
                g.rows[y][x] = "."
    # Tall grass.
    for x0, y0, x1, y1 in ((14, 18, 16, 20), (25, 18, 27, 21), (8, 33, 14, 35), (33, 4, 37, 6), (37, 33, 40, 35), (3, 13, 5, 15)):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if g.rows[y][x] in ".du":
                    g.rows[y][x] = "t"
    g.trail([(1, 24), (5, 25), (11, 27), (15, 25), (15, 15), (17, 14)])
    g.trail([(26, 14), (26, 22), (30, 26), (34, 25), (37, 18), (40, 15), (44, 18), (44, 27)])
    g.trail([(6, 32), (12, 35), (18, 34)], 1)
    g.trail([(24, 34), (32, 35), (42, 33)], 1)
    g.put("tree", (2, 20), (7, 16), (13, 13), (39, 11), (44, 13), (46, 22), (2, 29), (40, 22), (34, 12), (28, 34), (15, 33), (2, 35), (9, 6),
          (30, 7), (45, 6), (12, 9), (40, 5))
    g.put("shrub", (8, 14), (3, 27), (17, 18), (33, 29), (36, 14), (46, 16), (26, 36), (14, 6), (4, 5), (24, 30), (41, 25))
    g.put("campfire", (16, 12))
    g.put("crates", (17, 12))
    g.put("shrine", (25, 28))
    g.put("flowers", (27, 28), (26, 27), (3, 22), (14, 23), (43, 20), (31, 34), (8, 5))
    g.put("tracks", (26, 13), (27, 13), (28, 7), (30, 5), (31, 4))
    g.put("cave_roof", (28, 16))
    g.put("find", (33, 3))
    g.put("crates", (33, 40))


def evening_map():
    g = Grid(W, H, "f")
    wild(g)
    # ---- Steps down to the lower road, the lower road and the river.
    g.rect("c", 43, 28, 111, 30)
    g.rect("s", 43, 28, 46, 30)
    g.rect(",", 43, 31, 109, 34)
    g.rect(".", 43, 35, 109, 36)
    g.rect("#", 43, 37, 111, 41)
    g.rect("v", 43, 42, 111, 43)
    g.rect("c", 110, 28, 111, 36)
    g.rect("b", 52, 36, 55, 37)      # washing place
    # ---- The square (columns 51 to 101).
    g.rect("p", 51, 13, 101, 27)
    g.rect("c", 102, 8, 111, 27)
    g.rect("s", 66, 28, 69, 30)      # main steps under the arch
    g.rect("s", 94, 28, 95, 30)      # narrow steps at the far end
    # ---- The upper ledge.
    g.rect("c", 51, 3, 101, 12)
    g.rect(".", 56, 5, 99, 9)
    g.rect("s", 79, 10, 80, 12)      # the way up, behind the granary
    g.rect("h", 62, 10, 62, 12)      # and a quick way back down
    g.trail([(79, 8), (70, 7), (60, 7)], 1)
    # ---- Props: lower road.
    g.put("cart", (58, 34), (84, 33))
    g.put("washtub", (51, 35), (56, 35))
    g.put("laundry", (50, 33), (76, 33))
    g.put("crates", (62, 34), (63, 34), (81, 31), (100, 34), (101, 34), (101, 33))
    g.put("tree", (74, 36), (90, 36), (104, 35))
    # ---- Props: the square.
    g.put("house", (52, 17), (86, 17), (94, 17), (51, 25), (88, 24))
    g.put("store", (59, 18))
    g.put("bakery", (69, 18))
    g.put("granary", (77, 18))
    g.put("crates", (58, 17), (58, 14), (83, 18), (84, 18), (85, 17), (83, 14), (83, 13), (76, 19), (92, 16), (93, 16),
          (100, 16), (101, 16))
    g.put("sign", (68, 15))
    for x, c in ((58, "red"), (61, "blue"), (73, "red"), (76, "blue"), (83, "red")):
        g.put(f"stall_{c}", (x, 25))
        g.put(f"awning_{c}", (x, 24))
    for x, c in ((80, "blue"), (97, "red")):
        g.put(f"stall_{c}", (x, 22))
        g.put(f"awning_{c}", (x, 21))
    g.put("well", (70, 23))
    g.put("bench", (65, 21))
    g.put("lamp", (64, 26), (71, 26), (60, 21), (84, 20), (86, 24), (96, 19), (57, 20), (72, 32), (92, 32), (48, 32))
    g.put("arch", (65, 28))
    g.put("bunting", (58, 21), (78, 19), (88, 19))
    g.put("den", (74, 13))
    g.put("crates", (98, 25), (99, 25), (99, 24), (57, 26), (87, 26))
    g.put("tree", (100, 22))
    # ---- Props: the ledge.
    g.put("canopy", (77, 11))
    g.put("shrub", (57, 6), (58, 5), (64, 5), (67, 9), (73, 5), (76, 9), (85, 6), (90, 8), (97, 6), (62, 9))
    g.put("tree", (92, 7), (87, 9), (69, 6))
    g.put("chewed", (72, 7), (68, 7), (66, 8), (61, 6))
    g.put("tracks", (76, 7), (74, 8), (70, 8))
    return g


def bakery_map():
    g = Grid(14, 10, "w")
    g.rect("i", 1, 2, 12, 8)
    g.rect("i", 6, 9, 7, 9)
    g.put("oven", (2, 3), (4, 3))
    g.put("counter", (5, 6), (8, 6))
    g.put("crates", (11, 3), (12, 3), (12, 4), (1, 8))
    g.put("mat", (6, 9), (7, 9))
    return g


def write(rel, doc):
    p = PACK / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def legend():
    # Solid terrains first: the walkable one beside it then owns the shared corners (D-049).
    order = sorted(TERRAIN, key=lambda c: not TERRAIN[c][3])
    return [{"char": c, "terrain": TERRAIN[c][0], "surface": TERRAIN[c][4], **({"solid": True} if TERRAIN[c][3] else {})}
            for c in order]


def used(g):
    chars = {c for r in g.rows for c in r}
    return [e for e in legend() if e["char"] in chars]


def steps(g, a, b, closed=()):
    """Cells walked on the shortest route a -> b, or None."""
    bad = g.blocked() | set(closed)
    seen, q = {a: 0}, deque([a])
    while q:
        c = q.popleft()
        if c == b:
            return seen[c]
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (c[0] + dx, c[1] + dy)
            if n not in seen and n not in bad and 0 <= n[0] < g.w and 0 <= n[1] < g.h:
                seen[n] = seen[c] + 1
                q.append(n)
            # Hops (benchmark.gd hop_target): down a drop, or over one cell of water by a stone.
            over, m = (c[0] + dx, c[1] + dy), 1
            at = lambda p: g.rows[p[1]][p[0]] if 0 <= p[0] < g.w and 0 <= p[1] < g.h else "c"
            if at(over) == "h" and dy == 1:
                while at((c[0], c[1] + m)) == "h":
                    m += 1
            elif at(over) == "#":
                far = (c[0] + 2 * dx, c[1] + 2 * dy)
                m = 2 if "o" in (at(c), at(far)) else 0
            else:
                m = 0
            n = (c[0] + dx * m, c[1] + dy * m)
            if m and n not in seen and n not in bad:
                seen[n] = seen[c] + m
                q.append(n)
    return None


def picture(g, im, place, path):
    out = Image.new("RGBA", (g.w * T, g.h * T))
    names = list(TERRAIN)
    for y, r in enumerate(g.rows):
        for x, ch in enumerate(r):
            i = names.index(ch)
            out.paste(im.crop((i * T, 0, i * T + T, T)), (x * T, y * T))
    rank = {"ground_detail": 0, "objects": 1, "overhead": 2}
    for pid, x, y in sorted(g.props, key=lambda p: (rank[PROPS[p[0]][2]], p[2])):
        c, r = PROPS[pid][:2]
        px, py = place[pid]
        s = im.crop((px * T, py * T, (px + c) * T, (py + r) * T))
        out.alpha_composite(s, (x * T, max(0, (y - r + 1) * T)))
    out.resize((out.width // 2, out.height // 2)).save(path)


def main():
    im, place = build_tileset()
    build_creatures()
    g, b = evening_map(), bakery_map()
    start = (2, 24)
    maps = [{
        "id": "bmk.map.evening", "tileset": "bmk.ts.greybox", "auto_decals": False, "legend": used(g),
        "terrain": ["".join(r) for r in g.rows], "start": "inicio",
        "spawns": [{"id": "inicio", "cell": list(start), "facing": "right"},
                   {"id": "panaderia", "cell": [73, 20], "facing": "down"}],
        "exits": [{"id": "puerta_panaderia", "cell": [73, 18], "size": [1, 2], "to": "bmk.map.bakery", "spawn": "puerta"}],
        "objects": [{"id": "letrero", "cell": [68, 15], "dialogue": "bmk.dlg.letrero"},
                    {"id": "hallazgo", "cell": [33, 3], "dialogue": "bmk.dlg.hallazgo"},
                    {"id": "fogata", "cell": [16, 12], "dialogue": "bmk.dlg.fogata"},
                    {"id": "altar", "cell": [25, 28], "dialogue": "bmk.dlg.altar"}],
        "tiles": g.tiles()}, {
        "id": "bmk.map.bakery", "tileset": "bmk.ts.greybox", "auto_decals": False, "legend": used(b),
        "terrain": ["".join(r) for r in b.rows], "start": "puerta",
        "spawns": [{"id": "puerta", "cell": [6, 8], "facing": "up"}],
        "exits": [{"id": "salida", "cell": [6, 9], "size": [2, 1], "to": "bmk.map.evening", "spawn": "panaderia"}],
        "tiles": b.tiles()}]
    write("maps/benchmark.json", {"kind": "maps", "schema_version": "0.1", "maps": maps})

    speed = json.loads((REPO / "game/config/tuning.json").read_text()).get("movement", {}).get("walk_speed_px_s", 120) \
        if (REPO / "game/config/tuning.json").exists() else 120
    speed = json.loads((REPO / "game/scenes/benchmark/routines.json").read_text(encoding="utf-8")).get("walk_speed_px_s", speed)
    route = [("shelf: start to the steps", start, (44, 27)), ("shelf to the valley floor", start, (12, 35)),
             ("valley floor: to the village road", (12, 35), (44, 33)), ("ridge: start to the find", start, (32, 3)),
             ("ridge: find to the steps", (32, 3), (44, 27)), ("start to the sandbank", start, (31, 39)),
             ("start to the shrine", start, (26, 28)),
             ("steps to the market arch", (44, 31), (67, 30)), ("arch to the alley", (67, 27), (67, 19)),
             ("alley to the ledge", (67, 19), (79, 9)), ("ledge back down to the square", (62, 9), (67, 19))]
    ok = True
    for name, a, z in route:
        n = steps(g, a, z)
        ok &= n is not None
        print(f"{name:32s} {'NO ROUTE' if n is None else f'{n} tiles, {n * T / speed:.0f} s'}")
    if "--picture" in sys.argv:
        picture(g, im, place, sys.argv[sys.argv.index("--picture") + 1])
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
