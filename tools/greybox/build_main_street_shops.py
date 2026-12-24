"""Grey-box plans of three main street shop interiors: gate 1, D-061; doors D-062. Zero generations.

Matt (2026-12-16): "the more opportunity for interaction the better". Three shops on the main
street open, each a different kind of exchange (Curriculum fills the Spanish):

- panaderia (b2_panaderia, row B west): self-service. Take a tray and tongs by the door, pick
  bread from open racks and a glass island, pay at the till. L footprint: the bakery (obrador)
  sits behind a half wall at the back right, oven glowing, baker at work.
- farmacia (a4_house, row A east): everything behind the counter, so you have to say what you
  need. Waiting nook on the left with a bench, a coin scale and the doctor's consulting room door.
- tlapaleria (t03_tin_shop, row B west): the whole front is a raised shutter; a shallow strip for
  customers in front of a long counter, the stock packed behind it, so you have to ask for (or
  describe) the thing you want. Buckets, brooms and hoses hang over your head.

Each changes 3+ of the seven variety axes (docs/painted/doors.md) from the café and the grocery;
the axes are listed in each room's docstring. Cutaway 3/4 at 26 px/m, wall faces 90 px.
Writes content/village_greybox/assets/painted/<room>/ground.png, overhead.png and a front cutout.
Run from the repo root:

    python tools/greybox/build_main_street_shops.py [--force] [--plans OUTDIR]

Refuses to overwrite a room whose ground.png is no longer the grey-box (a finished painting)
unless --force. --plans also writes labelled plan pictures (3x) for review.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "art"))
from build_square import _dump  # noqa: E402  (the plan file's own layout)

ROOT = Path("content/village_greybox/assets/painted")
MARK = "greybox"                      # PNG text chunk that tells a grey-box from a painting

INK, INK2, CAP, CAP_LIGHT = "#1b1725", "#3d3445", "#6e5f63", "#8c7a72"
WOOD_D, WOOD, WOOD_L = "#3f2a22", "#5f3f2d", "#83593b"
GLASS, METAL, METAL_D = "#9cc6cf", "#bab5aa", "#7a7a80"
CREAM = "#f7f1e3"
BREAD = ["#e0a92f", "#c45a24", "#f4d36a", "#ad4e36", "#e48e62"]
GOODS = ["#e0a92f", "#b8322e", "#2a9c98", "#4f8644", "#3452a8", "#f4d36a", "#c4336f", "#f1e6d2"]


def palette() -> list[tuple[int, int, int]]:
    plan = json.loads((ROOT.parents[1] / "world_plan" / "main_village.json").read_text(encoding="utf-8"))
    pal = next(p for p in plan["palettes"] if p["id"] == "vgb.palette.village")
    return [tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for r in pal["ramps"] for c in r["colors"]]


def snap(img: Image.Image) -> Image.Image:
    """Every opaque pixel to its nearest palette colour (plain RGB distance; grey-box only)."""
    pal = palette()
    px = img.load()
    cache: dict = {}
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            c = cache.get((r, g, b))
            if c is None:
                c = cache[(r, g, b)] = min(pal, key=lambda q: (q[0] - r) ** 2 + (q[1] - g) ** 2 + (q[2] - b) ** 2)
            px[x, y] = (*c, 255)
    return img


class Room:
    """One interior: ground, overhead and a front cutout, plus plan labels."""

    def __init__(self, name: str, w: int, h: int):
        self.name, self.W, self.H = name, w, h
        self.ground = Image.new("RGB", (w, h), INK)
        self.g = ImageDraw.Draw(self.ground)
        self.cuts: list[tuple[str, Image.Image, int]] = []
        self.over = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        self.o = ImageDraw.Draw(self.over)
        self.labels: list[tuple[int, int, str]] = []
        self.walk: list[tuple[int, int, int, int]] = []         # walkable rects [x0, y0, x1, y1)
        self.solids: list[tuple[int, int, int, int]] = []       # x, y, w, h
        self.spots: list[tuple[str, int, int]] = []             # exchange spots (Curriculum fills them)
        self.people: list[tuple[str, str, int, int, str]] = []  # id, sprite, x, y, facing
        self.lights: list[tuple[int, int, int]] = []            # x, y, radius
        self.backs: list[tuple[str, tuple, list]] = []           # ledger: id, wall face (x, y, w, h), shut doors
        self.spawn: tuple[int, int] = (0, 0)
        self.exit: tuple[int, int, int, int] = (0, 0, 0, 0)
        self.street: tuple[str, str] = ("", "")                 # street screen, its spawn

    def cut(self, name: str, base_y: int) -> ImageDraw.ImageDraw:
        """A walk-behind layer: people whose feet are above base_y are drawn behind it."""
        layer = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        self.cuts.append((name, layer, base_y))
        return ImageDraw.Draw(layer)

    def label(self, x: int, y: int, text: str) -> None:
        self.labels.append((x, y, text))

    # -- shared pieces ---------------------------------------------------------------------
    def wall_face(self, rect, upper: str, lower: str, band_y: int = 50, d=None) -> None:
        d = d or self.g
        x, y, w, h = rect
        d.rectangle([x, y - 8, x + w - 1, y - 1], fill=CAP)
        d.line([x, y - 1, x + w - 1, y - 1], fill=INK2)
        d.rectangle([x, y, x + w - 1, y + h - 1], fill=upper)
        d.rectangle([x, y + band_y, x + w - 1, y + h - 1], fill=lower)
        d.line([x, y + band_y - 1, x + w - 1, y + band_y - 1], fill=INK2)
        d.line([x, y + h - 1, x + w - 1, y + h - 1], fill=INK2)

    def side_walls(self, side: int = 16) -> None:
        d = self.g
        for x0 in (0, self.W - side):
            d.rectangle([x0, 0, x0 + side - 1, self.H - 1], fill=CAP)
            d.rectangle([x0 + 3, 0, x0 + side - 4, self.H - 1], fill=CAP_LIGHT)
            d.line([x0, 0, x0, self.H - 1], fill=INK2)
            d.line([x0 + side - 1, 0, x0 + side - 1, self.H - 1], fill=INK2)

    def front_wall(self, front: int, gap: tuple[int, int], rails: bool = False) -> None:
        d = self.g
        for x0, x1 in ((0, gap[0] - 1), (gap[1], self.W - 1)):
            if x1 <= x0:
                continue
            d.rectangle([x0, front, x1, self.H - 1], fill=CAP)
            d.rectangle([x0, front + 3, x1, self.H - 4], fill=CAP_LIGHT)
            d.line([x0, front, x1, front], fill=INK2)
        if rails:
            for jx in (gap[0] - 4, gap[1]):
                d.rectangle([jx, front - 2, jx + 3, self.H - 1], fill=METAL)
            d.rectangle([gap[0] - 4, front - 3, gap[1] + 3, front], fill=METAL)

    def tiles(self, box, size: int, a: str, b: str, grout: str | None = None) -> None:
        x0, y0, x1, y1 = box
        d = self.g
        for ty in range(y0, y1, size):
            for tx in range(x0, x1, size):
                c = a if ((tx - x0) // size + (ty - y0) // size) % 2 == 0 else b
                d.rectangle([tx, ty, min(tx + size, x1) - 1, min(ty + size, y1) - 1], fill=c)
        if grout:
            for ty in range(y0, y1, size):
                d.line([x0, ty, x1 - 1, ty], fill=grout)
            for tx in range(x0, x1, size):
                d.line([tx, y0, tx, y1 - 1], fill=grout)

    def person(self, x: int, y: int, colour: str) -> None:
        """A placeholder figure (feet at x, y) for the plan pictures only."""

    def save(self, force: bool) -> Path:
        """Writes the layers, each snapped to the area palette (vgb.palette.village)."""
        out = ROOT / self.name
        g = out / "ground.png"
        if g.exists() and "--force" not in sys.argv and not force:
            if Image.open(g).text.get("herencia") != MARK:
                sys.exit(f"{g} is a finished painting; pass --force to overwrite it")
        out.mkdir(parents=True, exist_ok=True)
        from PIL.PngImagePlugin import PngInfo
        info = PngInfo()
        info.add_text("herencia", MARK)
        self.ground = snap(self.ground.convert("RGBA")).convert("RGB")
        self.cuts = [(n, snap(layer), b) for n, layer, b in self.cuts]
        self.over = snap(self.over)
        img = self.ground.convert("RGBA")
        for _, layer, _ in self.cuts:
            img.alpha_composite(layer)
        img.save(g, pnginfo=info)
        for old in out.glob("front_*.png"):
            old.unlink()
        for name, layer, _ in self.cuts:
            layer.save(out / f"front_{name}.png")
        self.over.save(out / "overhead.png")
        return out

    def plan(self, path: Path, notes: list[str]) -> None:
        """Ground + front + overhead (half see-through) with labels, 3x, for review."""
        s = 3
        img = self.ground.convert("RGBA")
        for _, layer, _ in self.cuts:
            img.alpha_composite(layer)
        o = self.over.copy()
        o.putalpha(o.getchannel("A").point(lambda a: a * 2 // 3))
        img.alpha_composite(o)
        big = img.resize((self.W * s, self.H * s), Image.NEAREST)
        pad = 18 * (len(notes) + 1)
        sheet = Image.new("RGB", (big.width, big.height + pad), "#1b1725")
        sheet.paste(big, (0, 0))
        d = ImageDraw.Draw(sheet)
        for x, y, t in self.labels:
            tw = d.textlength(t)
            d.rectangle([x * s - 2, y * s - 2, x * s + tw + 2, y * s + 11], fill="#1b1725")
            d.text((x * s, y * s), t, fill="#ffe27a")
        for k, n in enumerate(notes):
            d.text((8, big.height + 6 + 18 * k), n, fill="#f7f1e3")
        sheet.save(path)


# ---------------------------------------------------------------------------------------------
def panaderia() -> tuple[Room, list[str]]:
    """Self-service bakery, L footprint.

    Axes changed vs café and grocery: footprint (L: shop plus bakery wing), entry (front right
    side), exchange (self-service: tray and tongs, glass island you walk round, till at the front
    left), depth (bakery behind a half wall, oven glow), overhead (gable beams and a ceiling fan),
    materials (terracotta tile, warm yellow over green like the facade), life (baker, radio).
    """
    r = Room("panaderia", 336, 256)
    W, H, FRONT, GAP = r.W, r.H, 240, (252, 300)
    YEL, GRN, TERR, TERR_D = "#f4d36a", "#4f8644", "#c45a24", "#ad4e36"
    FLOUR, FLOUR_D = "#e8ddc6", "#cfc2a7"
    d = r.g
    r.tiles((16, 98, W - 16, FRONT), 12, TERR, TERR_D, grout="#83593b")
    # bakery wing floor (behind the half wall), pale and floury
    d.rectangle([216, 98, W - 17, 160], fill=FLOUR)
    for y in range(104, 160, 8):
        d.line([216, y, W - 17, y], fill=FLOUR_D)
    # shop back wall: open bread racks floor to ceiling
    r.wall_face((16, 8, 196, 90), YEL, GRN)
    for sx in (22, 84, 146):
        d.rectangle([sx, 14, sx + 56, 94], fill=WOOD)
        for k, sy in enumerate(range(18, 90, 14)):
            d.rectangle([sx + 3, sy + 9, sx + 53, sy + 11], fill=WOOD_L)
            for j, bx in enumerate(range(sx + 5, sx + 50, 9)):
                d.ellipse([bx, sy + 2, bx + 7, sy + 9], fill=BREAD[(j + k * 2 + sx) % len(BREAD)])
    r.label(60, 20, "open bread racks")
    # bakery wing back wall with the oven, set further back (stepped)
    r.wall_face((212, 8, 108, 90), CREAM, "#d6c9b0")
    d.rectangle([236, 26, 300, 92], fill="#7a3b2a", outline=INK2)              # brick oven
    d.rectangle([248, 50, 288, 80], fill="#2a1a16")
    d.rectangle([252, 56, 284, 76], fill="#ffb84a")                            # glow
    d.rectangle([258, 62, 278, 72], fill="#fff2c8")
    r.label(236, 14, "oven (glow)")
    # wall stub between the racks and the bakery
    d.rectangle([206, 0, 215, 160], fill=CAP)
    d.line([206, 0, 206, 160], fill=INK2)
    d.line([215, 0, 215, 160], fill=INK2)
    # rolling tray rack in the bakery
    d.rectangle([222, 104, 240, 140], fill=METAL, outline=INK2)
    for y in range(108, 138, 6):
        d.line([224, y, 238, y], fill=BREAD[y % 5])
    r.label(250, 130, "baker")
    r.side_walls()
    r.front_wall(FRONT, GAP)
    # the display window in the front wall (seen from inside: a bread shelf against it)
    d.rectangle([28, FRONT - 10, 130, FRONT - 1], fill=WOOD_L, outline=INK2)
    for bx in range(32, 126, 10):
        d.ellipse([bx, FRONT - 9, bx + 7, FRONT - 3], fill=BREAD[bx % 5])
    r.label(30, 214, "window display shelf")
    # half wall + pass shelf between shop and bakery (cutout: baker stands behind it)
    f = r.cut("half_wall", 182)
    f.rectangle([216, 160, W - 17, 168], fill=CAP)
    f.rectangle([216, 168, W - 17, 182], fill=YEL)
    f.rectangle([216, 176, W - 17, 182], fill=GRN)
    f.line([216, 182, W - 17, 182], fill=INK2)
    f.rectangle([290, 156, 304, 164], fill=INK2)                               # radio on the shelf
    f.rectangle([292, 158, 296, 162], fill=METAL)
    r.label(268, 170, "radio")
    # glass island in the middle: walk all round it
    f = r.cut("island", 166)
    f.rectangle([104, 136, 184, 152], fill=GLASS, outline=INK2)                # glass top
    for bx in range(108, 180, 9):
        f.ellipse([bx, 139, bx + 7, 147], fill=BREAD[(bx // 9) % 5])
    f.rectangle([104, 152, 184, 166], fill=WOOD, outline=INK2)                 # front face
    r.label(106, 124, "glass island")
    # till at the front left, cashier behind it
    f = r.cut("till", 186)
    f.rectangle([24, 160, 96, 172], fill=WOOD_L, outline=INK2)
    f.rectangle([24, 172, 96, 186], fill=WOOD, outline=INK2)
    f.rectangle([66, 154, 82, 162], fill=INK2)                                 # register
    f.rectangle([30, 162, 50, 170], fill=CREAM)                                # paper bags
    r.label(24, 132, "till (cashier)")
    # tray and tongs stand by the door
    f = r.cut("trays", 212)
    f.rectangle([304, 196, 318, 212], fill=METAL_D, outline=INK2)
    for y in (198, 202, 206):
        f.rectangle([305, y, 317, y + 2], fill=METAL)
    r.label(262, 184, "trays+tongs")
    # overhead: gable tie beams and a ceiling fan
    o = r.o
    for by in (116,):
        o.rectangle([16, by, W - 17, by + 5], fill=WOOD_D)
        o.line([16, by + 5, W - 17, by + 5], fill=INK)
    o.line([150, 121, 150, 128], fill=INK2)
    o.ellipse([144, 126, 156, 132], fill=METAL_D)
    o.rectangle([126, 128, 174, 130], fill=WOOD)
    r.label(176, 120, "fan, beams (overhead)")
    r.walk = [(16, 98, 206, FRONT), (206, 183, W - 16, FRONT), (GAP[0], FRONT, GAP[1], H)]
    r.backs = [("back_racks", (16, 8, 196, 90), []), ("back_bakery", (212, 8, 108, 90), [])]
    r.solids = [(104, 140, 81, 27), (24, 160, 73, 27), (302, 198, 17, 15)]
    r.spots = [("cajera", 60, 150), ("panadero", 262, 164)]
    r.people = [("cajera", "vgb.spr.mujer_3", 60, 150, "right"), ("panadero", "vgb.spr.res_food", 262, 164, "down"),
                ("cliente", "vgb.spr.hombre_1", 146, 196, "up")]
    r.lights = [(266, 74, 70)]
    r.spawn, r.exit = (276, 230), (GAP[0], H - 10, GAP[1] - GAP[0], 10)
    r.street = ("vgb.screen.main_street_02", "from_panaderia")
    notes = [
        "PANADERIA 336x256  door: front right  footprint: L (shop + bakery wing)",
        "exchange: self-service. tray+tongs by the door, racks + glass island, pay at the till",
        "people: cajera at till, panadero in the bakery, 1 customer  |  terracotta tile, yellow/green",
    ]
    return r, notes


def farmacia() -> tuple[Room, list[str]]:
    """Counter-service pharmacy with a waiting nook.

    Axes changed vs café and grocery: footprint (wide and shallow with a side nook), entry (front
    left), depth (consulting-room door in the nook, a partition), overhead (fluorescent tubes and
    a wall TV), materials (white glossy tile, mint walls), life (coin scale, waiting bench,
    calendar).
    """
    r = Room("farmacia", 304, 224)
    W, H, FRONT, GAP = r.W, r.H, 208, (36, 80)
    MINT, MINT_D, WHITE, TILE_G = "#a9c46a", "#79a653", "#f7f1e3", "#d6dcd0"
    d = r.g
    r.tiles((16, 98, W - 16, FRONT), 16, WHITE, TILE_G, grout="#bab5aa")
    # nook back wall with the consulting-room door
    r.wall_face((16, 8, 96, 90), WHITE, MINT)
    d.rectangle([44, 42, 74, 97], fill=WOOD, outline=INK2)
    d.rectangle([48, 30, 70, 38], fill=CREAM, outline=INK2)                     # sign card spot
    r.label(20, 14, "consultorio door (shut, sign)")
    d.rectangle([84, 26, 104, 42], fill=CREAM, outline=INK2)                    # calendar
    d.rectangle([84, 26, 104, 30], fill="#b8322e")
    # shop back wall: shelves of boxes behind the counter, green cross
    r.wall_face((120, 8, 168, 90), WHITE, MINT)
    for sy in range(18, 92, 12):
        d.rectangle([126, sy + 8, 282, sy + 10], fill=METAL)
        for k, bx in enumerate(range(128, 280, 6)):
            if (k + sy) % 7:
                d.rectangle([bx, sy + 1, bx + 4, sy + 8], fill=[WHITE, "#3452a8", "#b8322e", MINT_D, "#f4d36a"][(k * 3 + sy) % 5])
    d.rectangle([196, 2, 212, 18], fill="#2f7a46")                               # green cross plate
    d.rectangle([202, 4, 206, 16], fill=WHITE)
    d.rectangle([198, 8, 210, 12], fill=WHITE)
    r.label(130, 14, "medicine shelves (behind counter)")
    # partition between nook and shop (a short wall top)
    d.rectangle([112, 0, 119, 140], fill=CAP)
    d.line([112, 0, 112, 140], fill=INK2)
    d.line([119, 0, 119, 140], fill=INK2)
    r.side_walls()
    r.front_wall(FRONT, GAP)
    # waiting bench along the left wall, coin scale by the partition
    d.rectangle([18, 120, 30, 186], fill=WOOD_L, outline=INK2)
    r.label(32, 150, "bench")
    d.rectangle([90, 110, 106, 118], fill=METAL_D, outline=INK2)               # scale platform
    d.rectangle([94, 96, 102, 110], fill="#b8322e", outline=INK2)              # scale head
    r.label(60, 118, "coin scale")
    # counter across, glass fronted (cutout: the pharmacist stands behind it)
    f = r.cut("counter", 156)
    f.rectangle([128, 134, 288, 142], fill=WOOD_L, outline=INK2)
    f.rectangle([128, 142, 288, 156], fill=GLASS, outline=INK2)
    for bx in range(134, 282, 10):
        f.rectangle([bx, 145, bx + 6, 152], fill=[WHITE, "#c4336f", "#3452a8"][bx % 3])
    f.rectangle([150, 126, 164, 136], fill=INK2)                                # register
    r.label(200, 160, "glass counter")
    r.label(180, 104, "pharmacist")
    o = r.o
    for tx in (150, 230):                                                        # tube lights
        o.rectangle([tx, 104, tx + 40, 107], fill="#eef6f2", outline=METAL_D)
    o.rectangle([20, 50, 44, 66], fill=INK, outline=METAL_D)                    # TV on a bracket
    o.rectangle([23, 53, 41, 63], fill="#3452a8")
    r.label(150, 96, "tube lights (overhead)")
    r.walk = [(16, 98, 112, FRONT), (112, 157, W - 16, FRONT), (GAP[0], FRONT, GAP[1], H)]
    r.backs = [("back_nook", (16, 8, 96, 90), [(44, 42, 31, 56)]), ("back_shelves", (120, 8, 168, 90), [])]
    r.solids = [(18, 120, 13, 67), (90, 106, 17, 13)]
    r.spots = [("farmaceutica", 200, 138)]
    r.people = [("farmaceutica", "vgb.spr.mujer_1", 200, 138, "down"), ("paciente", "vgb.spr.abuela_2", 42, 150, "left")]
    r.lights = []
    r.spawn, r.exit = (58, 200), (GAP[0], H - 10, GAP[1] - GAP[0], 10)
    r.street = ("vgb.screen.main_street_01", "from_farmacia")
    notes = [
        "FARMACIA 304x224  door: front left  footprint: wide + waiting nook",
        "exchange: everything behind the glass counter, so you say what you need / how you feel",
        "people: farmaceutica behind counter, 1 waiting on bench  |  white tile, mint walls, tubes",
    ]
    return r, notes


def tlapaleria() -> tuple[Room, list[str]]:
    """Hardware shop: shutter-wide front, customer strip, stock behind a long counter.

    Axes changed vs café and grocery: footprint (wide shallow customer strip in front of a deep
    stock room you can't enter), entry (the whole raised shutter), exchange (you ask, they fetch),
    depth (two shelving aisles and an open back door to a yard with lumber), overhead (buckets,
    brooms, hoses hanging over the strip), materials (raw block walls, pegboard, red-oxide
    concrete), life (sleeping dog, neighbour on an upturned bucket).
    """
    r = Room("tlapaleria", 288, 272)
    W, H, FRONT, GAP = r.W, r.H, 256, (56, 232)
    BLOCK, BLOCK_D, OXIDE, OXIDE_D, CONC = "#9a9893", "#7a7a80", "#ad4e36", "#8e3f2e", "#8c8a86"
    PEG = "#c8a27a"
    d = r.g
    d.rectangle([16, 98, W - 17, 160], fill=CONC)                               # back: bare concrete
    d.rectangle([16, 160, W - 17, FRONT], fill=OXIDE)                           # customer strip
    for y in range(166, FRONT, 10):
        d.line([16, y, W - 17, y], fill=OXIDE_D)
    # back wall: raw block with pegboard of tools, open back door to the yard
    r.wall_face((16, 8, W - 32, 90), BLOCK, BLOCK_D, band_y=70)
    for y in range(12, 78, 8):
        d.line([16, y, W - 17, y], fill=BLOCK_D)
    d.rectangle([24, 14, 196, 76], fill=PEG, outline=WOOD)
    for k, (tx, ty) in enumerate((x, y) for y in range(20, 72, 14) for x in range(30, 190, 12)):
        d.rectangle([tx, ty, tx + 6 + k % 3, ty + 8], fill=GOODS[k % len(GOODS)] if k % 4 else METAL_D)
    r.label(40, 18, "pegboard of tools")
    d.rectangle([226, 40, 256, 97], fill="#e8ddc6", outline=INK2)               # back door, yard light
    d.rectangle([230, 44, 252, 97], fill="#d4ae80")
    for lx in (233, 239, 245):
        d.rectangle([lx, 50, lx + 3, 97], fill=WOOD_L)                           # lumber leaning
    r.label(214, 26, "back door: yard + lumber")
    # two shelving aisles running front to back behind the counter
    for ax in (52, 132):
        d.rectangle([ax, 104, ax + 44, 142], fill=WOOD, outline=INK2)
        for sy in range(106, 140, 8):
            for k, bx in enumerate(range(ax + 3, ax + 41, 6)):
                d.rectangle([bx, sy, bx + 4, sy + 5], fill=GOODS[(k + sy + ax) % len(GOODS)])
    d.rectangle([208, 100, 214, 146], fill=WOOD_L)                               # ladder
    for y in range(104, 146, 6):
        d.line([208, y, 220, y - 4], fill=WOOD_L)
    r.label(56, 146, "stock aisles (staff only)")
    r.side_walls()
    r.front_wall(FRONT, GAP, rails=True)
    r.label(110, 260, "raised shutter = whole front open")
    # sleeping dog and the neighbour's bucket stool in the customer strip
    d.ellipse([30, 228, 50, 238], fill="#c69a70", outline=INK2)
    r.label(18, 240, "dog")
    d.rectangle([244, 214, 256, 226], fill="#3452a8", outline=INK2)
    r.label(214, 230, "neighbour on bucket")
    # long counter across, glass case of screws and fittings in front
    f = r.cut("counter", 182)
    f.rectangle([24, 156, W - 25, 166], fill=WOOD_L, outline=INK2)
    f.rectangle([24, 166, W - 25, 182], fill=WOOD, outline=INK2)
    f.rectangle([72, 168, 200, 180], fill=GLASS, outline=INK2)
    for bx in range(76, 196, 5):
        f.rectangle([bx, 172, bx + 2, 176], fill=METAL_D if bx % 2 else "#e0a92f")
    f.rectangle([220, 148, 236, 158], fill=METAL, outline=INK2)                 # key-cutting machine
    f.rectangle([40, 150, 50, 157], fill=INK2)                                  # radio
    r.label(96, 186, "counter + screw case")
    r.label(150, 134, "owner")
    o = r.o
    o.line([16, 186, W - 17, 186], fill=INK2)                                    # hanging bar
    for k, hx in enumerate(range(28, W - 30, 22)):
        kind = k % 4
        if kind == 0:                                                            # bucket
            o.line([hx + 5, 186, hx + 5, 192], fill=INK2)
            o.rectangle([hx, 192, hx + 10, 204], fill=["#3452a8", "#b8322e", "#e0a92f"][k % 3], outline=INK2)
        elif kind == 1:                                                          # broom
            o.line([hx + 4, 186, hx + 4, 200], fill=WOOD_L)
            o.rectangle([hx, 200, hx + 8, 208], fill="#e0a92f")
        elif kind == 2:                                                          # hose coil
            o.ellipse([hx, 188, hx + 12, 200], outline="#4f8644", width=3)
        else:                                                                    # rope
            o.ellipse([hx, 188, hx + 10, 198], outline="#d4ae80", width=2)
    r.label(200, 176, "hanging goods (overhead)")
    r.walk = [(16, 183, W - 16, FRONT), (GAP[0], FRONT, GAP[1], H)]
    r.backs = [("back_wall", (16, 8, W - 32, 90), [(226, 40, 31, 58)])]
    r.solids = [(30, 228, 21, 11), (244, 214, 13, 13)]
    r.spots = [("tlapalero", 144, 164)]
    r.people = [("tlapalero", "vgb.spr.res_repair", 144, 164, "down"), ("vecino", "vgb.spr.hombre_4", 236, 224, "left")]
    r.lights = []
    r.spawn, r.exit = (144, 248), (100, H - 10, 88, 10)
    r.street = ("vgb.screen.main_street_02", "from_tlapaleria")
    notes = [
        "TLAPALERIA 288x272  door: whole front (shutter up)  footprint: shallow strip + deep stock",
        "exchange: you can't reach the goods, so you ask (or describe) and the owner fetches",
        "people: tlapalero at counter, vecino on bucket, dog  |  raw block, pegboard, red-oxide floor",
    ]
    return r, notes


def write_data(name: str, r: Room, over: bool = True, links: list | None = None,
               extra: dict | None = None) -> None:
    """painted/<room>.json, routines/<room>.json and the world plan entry. over: the room has an overhead layer.
    extra: more screen keys."""
    pack = ROOT.parents[1]
    scr, sec = f"vgb.screen.{name}_01", f"vgb.section.{name}"
    ex, ey, ew, eh = r.exit
    screen = {
        "id": scr, "section": sec, "origin": [0, 0], "size": [r.W, r.H],
        "image": f"assets/painted/{name}/ground.png", "overhead": f"assets/painted/{name}/overhead.png",
        "cutouts": [{"image": f"assets/painted/{name}/front_{n}.png", "base_y": b} for n, _, b in r.cuts],
        "lights": [{"at": [x, y], "radius": rad, "strength": 0.45} for x, y, rad in r.lights],
        "ground": [[[x0, y0], [x1 - 1, y0], [x1 - 1, y1 - 1], [x0, y1 - 1]] for x0, y0, x1, y1 in r.walk],
        "solids": [{"x": x, "y": y, "w": w, "h": h} for x, y, w, h in r.solids],
        "spots": [{"id": i, "at": [x, y], "solid": True} for i, x, y in r.spots],
        "spawns": [{"id": "from_street", "at": list(r.spawn), "facing": "up"}],
        "exits": [{"id": "to_street", "rect": {"x": ex, "y": ey, "w": ew, "h": eh}, "to": r.street[0],
                   "spawn": r.street[1]}],
        "buildings": [{"id": i, "wall": {"x": x, "y": y, "w": w, "h": h}, "storeys": 1,
                       "doors": [{"x": dx, "y": dy, "w": dw, "h": dh} for dx, dy, dw, dh in doors],
                       "windows": [], "roof_kind": "flat"} for i, (x, y, w, h), doors in r.backs],
        "tags": ["sandbox", "interior"],
    }
    if not over:
        del screen["overhead"]
    screen.update(extra or {})
    doc = {"$schema": "../../../schemas/painted.schema.json", "kind": "painted", "schema_version": "0.1",
           "screens": [screen]}
    (pack / "painted" / f"{name}.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    crowd = {"id": f"vgb.crowd.{name}", "section": sec, "clock": "vgb.clock.square", "people": [
        {"id": i, "sprite": spr, "speed": 0, "start": [x, y], "routine": {"day": [["look", f], ["wait", 600]]}}
        for i, spr, x, y, f in r.people]}
    doc = {"$schema": "../../../schemas/routines.schema.json", "kind": "routines", "schema_version": "0.1",
           "crowds": [crowd]}
    (pack / "routines" / f"{name}.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    plan_path = pack / "world_plan" / "main_village.json"
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    entry = {"id": sec, "area": "vgb.area.main_village", "status": "data", "links": links or ["vgb.section.main_street"],
             "screens_estimate": 1, "tags": ["sandbox"], "screens": [{"id": scr, "origin": [0, 0], "size": [r.W, r.H]}]}
    ids = [x["id"] for x in plan["sections"]]
    if sec in ids:
        plan["sections"][ids.index(sec)] = entry
    else:
        plan["sections"].append(entry)
    plan_path.write_text(_dump(plan), encoding="utf-8")


ROOMS = {"panaderia": panaderia, "farmacia": farmacia, "tlapaleria": tlapaleria}


def main() -> None:
    plans = None
    if "--plans" in sys.argv:
        plans = Path(sys.argv[sys.argv.index("--plans") + 1])
        plans.mkdir(parents=True, exist_ok=True)
    for name, make in ROOMS.items():
        room, notes = make()
        out = room.save(force=False)
        write_data(name, room)
        print(f"wrote {out}: ground, {len(room.cuts)} cutouts, overhead {room.W}x{room.H}")
        if plans:
            room.plan(plans / f"{name}-plan-3x.png", notes)


if __name__ == "__main__":
    main()
