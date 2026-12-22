"""Grey-box plans of three hillside homes interiors, modelled in Blender at the game camera (gate 1, D-061; doors D-062).

Matt (2026-12-22): a few of the hillside buildings open, "even if nothing happens in them".

- casa_teal (hillside lower, the teal house): a front room with sofa, television, family photos and the table everyone
  eats at, open over a half wall to a gas kitchen; its back door shows the yard. Wide and shallow, two rooms.
- casa_lamina (hillside upper, block house with the tin roof): one bare block room. Wood stove, table, bed behind a
  curtain, maize drying from the beams. Small, everything in one place.
- capilla (hillside lower, the chapel): a narrow nave, benches either side of an aisle, flowers and candles at the front.

    /tmp/bpyenv/bin/python tools/greybox/build_hillside_rooms.py [--force] [--plans=OUTDIR] [room ...]

Needs bpy, numpy and pillow. Writes ground.png and a front_<piece>.png per standing piece in
content/village_greybox/assets/painted/<room>/, painted/<room>.json, routines/<room>.json and the world plan entry. A room
whose ground.png is no longer the grey-box is refused without --force. --plans also saves the plain 2x render, a labelled
3x plan and the .blend.
Room pixels are screen pixels: x to the right, y down the floor (13 px a metre), heights in metres (26 px a metre).
"""
from __future__ import annotations

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw, PngImagePlugin

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1] / "art")]
from build_main_street_shops import CAP, CAP_LIGHT, INK, INK2, MARK, ROOT, Room, snap, write_data  # noqa: E402
from guide_kit import Scene  # noqa: E402

SIDE, BACK = 16, 98                                     # side wall strips; foot of the back wall (its face is 90 px)
WALL_M = 90 / 26
WOOD, WOOD_L, DARK, WHITE, STEEL = (122, 78, 50), (168, 118, 76), (52, 40, 40), (238, 234, 224), (150, 152, 156)
CLOTH, LEAF, FLAME, BLOCK, SOOT = (206, 70, 62), (78, 128, 66), (250, 190, 80), (160, 158, 152), (70, 62, 60)
PINK, GOLD, BLUE, CREAM, CLAY = (214, 92, 132), (214, 166, 70), (74, 110, 170), (232, 214, 178), (178, 92, 58)


class Model(Scene):
    """A cut-away room: fixed parts in one group, every standing piece in its own, so each can be a cut-out."""

    def __init__(self, w: int, h: int, gap: tuple[int, int], floor, wall, band):
        super().__init__()
        self.W, self.H, self.gap, self.floor_y = w, h, gap, h - SIDE
        self.shell, self.groups, self.bases, self.feet = self.parts, {}, {}, []
        self.px(floor, 0, w, h, (h - BACK) / 13, -0.2, 0)
        self.px(wall, 0, w, BACK, 0.4, 1.15, WALL_M)
        self.px(band, 0, w, BACK, 0.43, 0, 1.15)

    def px(self, col, x0, x1, y, depth, z0, z1):
        """Box whose front bottom edge is at row y; depth in metres going back."""
        self.box(col, x0 / 26, x1 / 26, -y / 13, -y / 13 + depth, z0, z1)

    def ball(self, col, x, y, z, r):
        self.sphere(col, (x / 26, -y / 13, z), r)

    def pot(self, col, x, y, r, z0, z1):
        self.cyl(col, (x / 26, -y / 13), r, z0, z1)

    def piece(self, name, base_y, foot=None):
        """Start a standing piece. base_y: row its feet stand on; foot: solid x, y, w, h."""
        self.parts = self.groups[name] = {}
        self.bases[name] = base_y
        if foot:
            self.feet.append(foot)

    def fixed(self, foot=None):
        self.parts = self.shell
        if foot:
            self.feet.append(foot)

    # ------------------------------------------------------------ furniture
    def table(self, name, x0, x1, y, depth, cloth):
        self.piece(name, y, (x0, round(y - depth * 13), x1 - x0, round(depth * 13)))
        for x in (x0 + 2, x1 - 4):
            for d in (0.05, depth - 0.12):
                self.px(WOOD, x, x + 2, y - d * 13, 0.08, 0, 0.72)
        self.px(cloth, x0, x1, y, depth, 0.72, 0.78)
        self.px(cloth, x0, x1, y, 0.03, 0.5, 0.74)

    def chair(self, name, x, y, col, back="far"):
        self.piece(name, y, (x, y - 5, 11, 5))
        for a in (x, x + 9):
            for d in (0.02, 0.36):
                self.px(col, a, a + 2, y - d * 13, 0.06, 0, 0.45)
        self.px(col, x, x + 11, y, 0.42, 0.42, 0.5)
        self.px(col, x, x + 11, y - (4.8 if back == "far" else 0), 0.06, 0.5, 1.0)

    def bench(self, name, x0, x1, y):
        self.piece(name, y, (x0, y - 7, x1 - x0, 7))
        for x in (x0 + 1, x1 - 4):
            self.px(WOOD, x, x + 3, y, 0.5, 0, 0.45)
        self.px(WOOD_L, x0, x1, y, 0.42, 0.42, 0.5)
        self.px(WOOD_L, x0, x1, y, 0.07, 0.5, 0.95)

    def picture(self, x0, x1, z0, z1, frame, inside):
        self.px(frame, x0, x1, BACK + 1, 0.1, z0, z1)
        self.px(inside, x0 + 2, x1 - 2, BACK + 1.5, 0.1, z0 + 0.08, z1 - 0.08)

    def flowers(self, x, y, z, col, jar=WHITE):
        self.pot(jar, x, y, 0.09, z, z + 0.22)
        for dx, dz in ((-2.5, 0.32), (2.5, 0.32), (0, 0.42)):
            self.ball(col, x + dx, y, z + dz, 0.11)

    def candle(self, x, y, z):
        self.pot(WHITE, x, y, 0.045, z, z + 0.2); self.ball(FLAME, x, y, z + 0.27, 0.05)


def casa_teal():
    W, H, gap = 352, 224, (232, 270)
    m = Model(W, H, gap, (196, 110, 84), (246, 214, 150), (92, 158, 150))
    r = Room("casa_teal", W, H)
    # kitchen, left: a run of counter against the back wall, yard door, half wall to the front room
    m.px((150, 190, 120), 24, 52, BACK + 0.6, 0.1, 0, 2.2)                      # open yard door: daylight and leaves
    for x, z in ((29, 0.7), (45, 1.1), (36, 1.6)):
        m.ball(LEAF, x, BACK + 0.6, z, 0.2)
    m.px((226, 190, 140), 24, 52, BACK + 0.8, 0.1, 0, 0.35)
    m.px(WHITE, 58, 76, BACK + 9, 0.7, 0, 1.75); m.px(STEEL, 59, 61, BACK + 9.3, 0.03, 1.0, 1.5)           # fridge
    m.px((228, 222, 210), 77, 94, BACK + 9, 0.7, 0, 0.9); m.px(DARK, 78, 93, BACK + 9, 0.66, 0.9, 0.94)     # gas stove
    m.px(DARK, 80, 91, BACK + 9.3, 0.03, 0.2, 0.6); m.pot((70, 100, 170), 85, BACK + 4, 0.2, 0.94, 1.25)
    m.px(BLOCK, 95, 126, BACK + 9, 0.7, 0, 0.86); m.px(WHITE, 95, 126, BACK + 9, 0.72, 0.86, 0.94)          # sink counter
    m.px(STEEL, 100, 112, BACK + 7, 0.4, 0.94, 0.97); m.pot(CLAY, 120, BACK + 5, 0.13, 0.94, 1.2)
    m.px(WOOD_L, 80, 124, BACK + 3, 0.25, 1.9, 1.97)                                                     # shelf of mugs
    for i, x in enumerate(range(84, 124, 7)):
        m.pot((CLOTH, BLUE, WHITE, GOLD)[i % 4], x, BACK + 1.5, 0.08, 1.97, 2.15)
    m.fixed((24, 98, 104, 10))
    m.piece("half_wall", 160, (127, 98, 9, 62))
    m.px((246, 214, 150), 127, 136, 160, (160 - BACK) / 13, 0, 1.0); m.px(WOOD_L, 125, 138, 161, (161 - BACK) / 13, 1.0, 1.07)
    m.flowers(131, 156, 1.07, LEAF, CLAY); m.pot(WHITE, 131, 138, 0.16, 1.07, 1.2)
    # front room: sofa under the photos, television, saint's corner
    m.px((186, 86, 78), 148, 202, BACK + 11, 0.85, 0, 0.42); m.px((206, 104, 92), 148, 202, BACK + 3, 0.25, 0.42, 0.9)
    for x in (148, 197):
        m.px((186, 86, 78), x, x + 5, BACK + 11, 0.85, 0.42, 0.62)
    m.px(CREAM, 156, 194, BACK + 2.6, 0.26, 0.6, 0.93)                                                   # crochet cover
    m.fixed((148, 98, 54, 12))
    for i, (x0, x1, z0, z1) in enumerate([(150, 164, 1.7, 2.35), (168, 180, 1.95, 2.45), (184, 200, 1.7, 2.35), (168, 180, 1.35, 1.85)]):
        m.picture(x0, x1, z0, z1, WOOD if i % 2 else GOLD, (150, 160, 170) if i % 2 else CREAM)
    m.px((200, 224, 236), 212, 240, BACK + 0.6, 0.1, 1.2, 2.3)                                            # window
    m.px(DARK, 225.4, 226.6, BACK + 0.9, 0.1, 1.2, 2.3); m.px(PINK, 208, 215, BACK + 1.2, 0.1, 1.1, 2.45); m.px(PINK, 237, 244, BACK + 1.2, 0.1, 1.1, 2.45)
    m.px(WOOD, 252, 288, BACK + 8, 0.55, 0, 0.55); m.px(DARK, 255, 285, BACK + 5, 0.08, 0.6, 1.3)            # television
    m.px((90, 130, 160), 257, 283, BACK + 5.4, 0.08, 0.66, 1.24); m.fixed((252, 98, 36, 9))
    m.px(WOOD_L, 304, 330, BACK + 7, 0.5, 0, 0.85); m.px(WHITE, 303, 331, BACK + 7.2, 0.52, 0.85, 0.9)     # altar
    m.picture(309, 325, 1.3, 2.2, GOLD, (90, 150, 140)); m.flowers(307, BACK + 4, 0.9, PINK); m.flowers(327, BACK + 4, 0.9, GOLD)
    m.candle(314, BACK + 5, 0.9); m.candle(320, BACK + 5, 0.9); m.fixed((304, 98, 26, 8))
    # the table everyone eats at
    m.chair("chair_back_left", 164, 146, BLUE); m.chair("chair_back_right", 186, 146, BLUE)
    m.table("table", 156, 206, 165, 1.35, (244, 214, 110))
    m.pot(CLAY, 172, 158, 0.17, 0.78, 0.95); m.pot(WHITE, 190, 160, 0.12, 0.78, 0.88)
    m.chair("chair_front", 175, 176, BLUE, "near")
    m.piece("plant", 196, (312, 188, 14, 8)); m.pot(CLAY, 319, 192, 0.28, 0, 0.5)
    for dx, dz in ((-5, 0.8), (5, 0.8), (0, 1.15)):
        m.ball(LEAF, 319 + dx, 192, dz, 0.3)
    m.piece("kitchen_table", 194, (36, 180, 44, 14)); m.px(WHITE, 36, 80, 194, 1.05, 0.72, 0.78)
    for x in (38, 76):
        m.px(STEEL, x, x + 2, 194, 0.08, 0, 0.72); m.px(STEEL, x, x + 2, 182, 0.08, 0, 0.72)
    m.pot(GOLD, 50, 188, 0.2, 0.78, 0.9); m.ball(CLOTH, 66, 188, 0.85, 0.09); m.ball(LEAF, 70, 189, 0.85, 0.08)
    r.people = [("senora", "vgb.spr.mujer_2", 88, 122, "up")]
    r.spots = [("senora", 88, 122)]
    r.lights = [(88, 120, 100), (236, 130, 130)]
    r.street = ("vgb.screen.hillside_lower_01", "from_casa_teal")
    r.labels = [(38, 88, "door to the yard (glimpse)"), (92, 70, "kitchen: fridge, gas stove, sink"), (131, 130, "half wall"),
                (175, 60, "family photos, sofa"), (270, 84, "TV"), (317, 60, "home altar"), (181, 156, "table"), (251, 206, "street door")]
    return m, r


def casa_lamina():
    W, H, gap = 256, 216, (140, 176)
    m = Model(W, H, gap, (150, 134, 116), BLOCK, (148, 146, 140))
    r = Room("casa_lamina", W, H)
    for k in range(1, 9):                                                       # block courses
        m.px((132, 130, 126), 0, W, BACK + 0.2, 0.06, k * 0.4, k * 0.4 + 0.035)
    # wood stove built of block and clay, smoke-dark wall behind
    m.px(SOOT, 24, 66, BACK + 0.4, 0.06, 0.8, 2.6)
    m.px((186, 128, 92), 20, 70, BACK + 14, 1.05, 0, 0.8); m.px(DARK, 32, 46, BACK + 14.3, 0.05, 0.1, 0.5); m.px(FLAME, 35, 43, BACK + 14.6, 0.05, 0.1, 0.25)
    m.pot(DARK, 38, BACK + 7, 0.33, 0.8, 0.84); m.pot(CLAY, 58, BACK + 7, 0.22, 0.8, 1.15); m.pot(DARK, 25, BACK + 5, 0.12, 0.8, 1.05)
    m.fixed((20, 98, 50, 15))
    for i in range(4):                                                          # firewood
        m.px(WOOD_L if i % 2 else WOOD, 74, 90, BACK + 6 - (i % 2), 0.4, i * 0.15, i * 0.15 + 0.13)
    m.fixed((74, 98, 16, 6))
    m.px((210, 226, 210), 96, 118, BACK + 0.6, 0.1, 1.2, 2.1); m.px(WOOD, 94, 120, BACK + 0.8, 0.1, 1.12, 1.2); m.px(WOOD, 106.4, 107.6, BACK + 0.9, 0.1, 1.2, 2.1)
    m.px(WOOD_L, 92, 122, BACK + 3, 0.22, 2.35, 2.42)
    for i, x in enumerate(range(96, 122, 6)):
        m.pot((CLAY, GOLD, CLOTH)[i % 3], x, BACK + 1.5, 0.09, 2.42, 2.62)
    m.px(WOOD, 128, 148, BACK + 7, 0.5, 0, 0.7); m.px((70, 70, 78), 131, 145, BACK + 5, 0.3, 0.7, 1.12); m.px((110, 140, 150), 133, 141, BACK + 5.4, 0.3, 0.76, 1.06)
    m.fixed((128, 98, 20, 8))
    # bed behind its curtain
    m.px(WOOD, 172, 236, BACK + 26, 1.95, 0, 0.3); m.px(WHITE, 173, 235, BACK + 25.5, 1.9, 0.3, 0.5)
    m.px((190, 80, 96), 173, 216, BACK + 26, 1.95, 0.5, 0.56)
    for x in (178, 190, 202):
        m.px((236, 190, 90), x, x + 4, BACK + 26.2, 1.97, 0.5, 0.57)
    m.px(CREAM, 220, 233, BACK + 20, 1.2, 0.5, 0.68); m.fixed((166, 98, 72, 27))
    m.px(STEEL, 162, 238, BACK + 28, 0.05, 2.25, 2.29)
    m.piece("curtain", 126); m.px((96, 140, 150), 162, 176, 126, 0.08, 0.1, 2.25)
    for x in (165, 170):
        m.px((76, 118, 130), x, x + 1.5, 126.3, 0.08, 0.1, 2.25)
    m.table("table", 54, 92, 164, 1.1, (120, 170, 120)); m.pot(BLUE, 66, 158, 0.12, 0.78, 0.95); m.px(CREAM, 74, 84, 161, 0.4, 0.78, 0.86)
    m.chair("chair_left", 38, 162, WHITE); m.chair("chair_right", 97, 162, CLOTH)
    m.piece("sacks", 192, (206, 178, 30, 14))
    for x, y in ((213, 186), (227, 188)):
        m.pot((206, 184, 142), x, y, 0.28, 0, 0.6); m.ball((206, 184, 142), x, y, 0.62, 0.24)
    m.piece("buckets", 192, (24, 182, 26, 10)); m.pot(BLUE, 31, 188, 0.22, 0, 0.5); m.pot(GOLD, 44, 188, 0.2, 0, 0.42)
    r.people = [("vecino", "vgb.spr.hombre_1", 112, 124, "down")]
    r.spots = [("vecino", 112, 124)]
    r.lights = [(60, 116, 90), (150, 140, 110)]
    r.street = ("vgb.screen.hillside_upper_01", "from_casa_lamina")
    r.labels = [(45, 66, "wood stove, smoky wall"), (107, 44, "window, shelf"), (138, 78, "small TV"), (204, 84, "bed behind a curtain"),
                (73, 156, "table"), (221, 178, "maize sacks"), (158, 202, "street door"), (120, 14, "bare block, tin roof")]
    return m, r


def capilla():
    W, H, gap = 208, 312, (84, 124)
    m = Model(W, H, gap, (186, 172, 150), (244, 238, 222), (120, 150, 176))
    r = Room("capilla", W, H)
    # niche, altar, flowers
    m.px(GOLD, 82, 126, BACK + 0.5, 0.06, 1.2, 3.0); m.px((90, 126, 170), 86, 122, BACK + 0.9, 0.06, 1.25, 2.9)
    m.pot((96, 150, 130), 104, BACK + 2, 0.22, 1.25, 2.2); m.ball((214, 170, 130), 104, BACK + 2, 2.35, 0.15)
    m.px((206, 194, 172), 60, 148, BACK + 22, 1.8, 0, 0.18)                                                # step
    m.px(WHITE, 74, 134, BACK + 14, 0.75, 0.18, 1.1); m.px(GOLD, 74, 134, BACK + 14.3, 0.05, 1.0, 1.06)
    for x, c in ((79, PINK), (129, PINK), (88, GOLD), (120, GOLD)):
        m.flowers(x, BACK + 9, 1.1, c)
    for x in (97, 104, 111):
        m.candle(x, BACK + 11, 1.1)
    m.fixed((60, 98, 88, 22))
    for x in (30, 160):                                                         # small high windows
        m.px((200, 226, 238), x, x + 18, BACK + 0.6, 0.1, 1.9, 2.8); m.px(WOOD, x + 8.4, x + 9.6, BACK + 0.9, 0.1, 1.9, 2.8)
    m.piece("candle_stand", 132, (24, 122, 26, 10)); m.px(DARK, 24, 50, 132, 0.6, 0.7, 0.76)
    for x in (25, 47):
        m.px(DARK, x, x + 2, 132, 0.08, 0, 0.7)
    for i in range(8):
        m.candle(28 + (i % 4) * 6, 126 + (i // 4) * 4, 0.76)
    m.piece("flower_stand", 130, (164, 122, 18, 8)); m.pot(WHITE, 173, 126, 0.25, 0, 0.75)
    for dx, dz in ((-6, 1.0), (6, 1.0), (0, 1.3), (-3, 1.2), (4, 1.25)):
        m.ball(PINK if dx % 2 else WHITE, 173 + dx, 126, dz, 0.2)
    for i, y in enumerate((172, 204, 236)):
        m.bench(f"bench_left_{i + 1}", 26, 80, y); m.bench(f"bench_right_{i + 1}", 128, 182, y)
    m.piece("alms_box", 276, (150, 268, 14, 8)); m.px(WOOD, 150, 164, 276, 0.45, 0, 0.95); m.px(WOOD_L, 149, 165, 276.3, 0.48, 0.95, 1.05)
    r.people = [("rezando", "vgb.spr.abuela_3", 128, 146, "up")]
    r.spots = [("rezando", 128, 146)]
    r.lights = [(104, 120, 110), (38, 126, 50), (104, 230, 110)]
    r.street = ("vgb.screen.hillside_lower_01", "from_capilla")
    r.labels = [(104, 40, "saint in a niche"), (104, 90, "altar, flowers, candles"), (37, 108, "candle stand"), (54, 190, "benches"),
                (157, 256, "alms box"), (104, 300, "street door")]
    return m, r


ROOMS = {"casa_teal": casa_teal, "casa_lamina": casa_lamina, "capilla": capilla}


def shoot(m: Model, path: Path, visible: list, clear: bool) -> Image.Image:
    """Render with only `visible` groups seen by the camera; the rest still throw their shadows."""
    for name, objs in m.objs.items():
        for o in objs:
            o.visible_camera = name in visible
            o.hide_render = clear and name not in visible
    m.scn.render.film_transparent = clear
    m.scn.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    return Image.open(path).convert("RGBA")


def frame(m: Model, img: Image.Image, k: int) -> None:
    """Tops of the cut side and front walls, the street door left open."""
    d = ImageDraw.Draw(img)
    for x0, y0, x1, y1 in ((0, 0, m.W, 8), (0, 0, SIDE, m.H), (m.W - SIDE, 0, m.W, m.H), (0, m.floor_y, m.gap[0], m.H),
                           (m.gap[1], m.floor_y, m.W, m.H)):
        d.rectangle([x0 * k, y0 * k, x1 * k - 1, y1 * k - 1], fill=INK2)
        d.rectangle([(x0 + 1) * k, (y0 + 1) * k, (x1 - 1) * k - 1, (y1 - 1) * k - 1], fill=CAP)
        if x1 - x0 > 8 and y1 - y0 > 8:
            d.rectangle([(x0 + 4) * k, (y0 + 4) * k, (x1 - 4) * k - 1, (y1 - 4) * k - 1], fill=CAP_LIGHT)


def build(name: str, force: bool, plans: Path | None) -> None:
    out = ROOT / name
    ground = out / "ground.png"
    if ground.exists() and MARK not in Image.open(ground).info and not force:
        raise SystemExit(f"{ground} is a finished painting; --force to overwrite")
    out.mkdir(parents=True, exist_ok=True)
    m, r = ROOMS[name]()
    m.objs = {"shell": m.objects(m.shell), **{n: m.objects(p) for n, p in m.groups.items()}}
    m.stage((0, 0, m.W, m.H), 2, 24)
    bpy.data.lights["sun"].energy = 3.6
    bpy.data.objects['sun'].rotation_euler = Vector((-0.45, -0.5, 1.1)).to_track_quat('Z', 'Y').to_euler()     # from the open side
    tmp = Path(bpy.app.tempdir)
    info = PngImagePlugin.PngInfo(); info.add_text(MARK, "1")
    shell = shoot(m, tmp / "shell.png", ["shell"], False)
    frame(m, shell, 2)
    snap(shell.resize((m.W, m.H), Image.NEAREST)).save(ground, pnginfo=info)
    for old in out.glob("front_*.png"):
        old.unlink()
    full = shell.copy()
    for piece in sorted(m.groups, key=m.bases.get):
        layer = shoot(m, tmp / "piece.png", [piece], True)
        full.alpha_composite(layer)
        small = np.asarray(layer.resize((m.W, m.H), Image.BOX)).copy()
        small[..., 3] = np.where(small[..., 3] > 127, 255, 0)
        small[small[..., 3] == 0] = 0
        snap(Image.fromarray(small).copy()).save(out / f"front_{piece}.png")
        r.cuts.append((piece, None, m.bases[piece]))
    r.walk = [(SIDE, BACK, m.W - SIDE, m.floor_y), (m.gap[0], m.floor_y, m.gap[1], m.H)]
    r.solids = m.feet
    r.backs = [("back_wall", (SIDE, 8, m.W - 2 * SIDE, 90), [])]
    mid = sum(m.gap) // 2
    r.spawn, r.exit = (mid, m.floor_y - 8), (m.gap[0], m.H - 10, m.gap[1] - m.gap[0], 10)
    write_data(name, r, over=False, links=[r.street[0].replace("screen", "section").removesuffix("_01")])
    if plans:
        plans.mkdir(parents=True, exist_ok=True)
        full.convert("RGB").save(plans / f"{name}-model-2x.png")
        for objs in m.objs.values():
            for o in objs:
                o.visible_camera, o.hide_render = True, False
        bpy.ops.wm.save_as_mainfile(filepath=str((plans / f"{name}.blend").resolve()))
        big = full.convert("RGB").resize((m.W * 3, m.H * 3), Image.LANCZOS); d = ImageDraw.Draw(big)
        for x, y, text in r.labels:
            w = d.textlength(text, font_size=15)
            x0 = min(max(x * 3 - w / 2, 4), big.width - w - 4)
            d.rectangle([x0 - 4, y * 3 - 10, x0 + w + 4, y * 3 + 11], fill=INK); d.text((x0, y * 3 - 8), text, fill="#f7f1e3", font_size=15)
        big.save(plans / f"{name}-labelled-3x.png")
    print("wrote", name, m.W, m.H, "pieces", len(r.cuts))


def main() -> None:
    plans = next((Path(a.split("=")[1]) for a in sys.argv if a.startswith("--plans=")), None)
    names = [a for a in sys.argv[1:] if not a.startswith("--")] or list(ROOMS)
    for name in names:
        build(name, "--force" in sys.argv, plans)


if __name__ == "__main__":
    main()
