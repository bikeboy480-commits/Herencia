"""Night lighting for every painted section: one standard, one drawing (docs/night-light-standard.md, D-073).

A section lists its light SOURCES (lit windows, open shop fronts, lanterns, bulbs over doors, candles) in
art/painted/<name>/night.json, in section pixels; pieces placed in the Placer (main street, the market) carry
theirs in their own "night" list, local to the piece image, so the light moves with the piece. Everything
else is drawn from that list by this script, the same way everywhere:

- the lit shape itself: whole, opaque pixels in the standard lamp colours, inside the traced opening only.
  Leaves, flowers and pieces standing in front of it stay in front;
- a soft halo on the wall round it, and for shop fronts and open doors a soft spill on the ground;
- one engine light per source, its size set by the kind of source. No source, no light.

Each section builder calls light_doc(doc, name) just before it writes the section data. Run on its own to
relight the shipped section data without rebuilding:

    python tools/art/night_kit.py square main_street
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[2]
PACK = ROOT / "content/village_greybox"
sys.path.insert(0, str(ROOT / "tools" / "art"))

# --- the standard -----------------------------------------------------------------------------------------
WHITE = (255, 240, 204)     # flame, bulb, the heart of a lantern
HI = (255, 210, 136)        # lit glass
MID = (243, 174, 92)        # the edge of lit glass
ROOM = (222, 148, 74)       # a lit room seen through an open door
LOW = (194, 114, 54)        # its floor and the edges of the doorway
BAR = (84, 48, 32)          # glazing bars and grilles, dark against the light
HALO = (255, 156, 64)       # soft light on walls and ground
HALO_NEAR = (0.34, 3)       # strength, blur radius: tight round the opening
HALO_FAR = (0.30, 10)       # and the wide, faint one
HALO_MAX = 110              # alpha a halo never passes (the lit shapes are 255; nothing in between)
SPILL = (0.42, 24)          # strength at the sill and rows reached on the ground, for shop fronts and open doors
SHOP_GAIN = np.array([1.06, 0.90, 0.66], np.float32)     # a lit room: its own painted goods in lamp light
SHOP_LIFT = np.array([44, 27, 12], np.float32)
ROOM_DIM = 0.72             # "room": seen into, but nobody is trading there (the belfry)

# engine light per source: radius px, strength, height px. None = halo only.
LIGHTS = {
    "post": {"radius": 140, "strength": 0.95, "height": 70},       # street lamp
    "wall": {"radius": 90, "strength": 1.0, "height": 60},        # lantern on a wall or bracket
    "low": {"radius": 70, "strength": 0.8, "height": 40},         # lantern on a low pier or stair
    "bulb": {"radius": 60, "strength": 0.8, "height": 45},        # bulb over a door
    "shop": {"radius": 90, "strength": 0.9, "height": 45},
    "open": {"radius": 64, "strength": 0.8, "height": 40},
    "flood": {"radius": 170, "strength": 0.8, "height": 110},     # sports floodlight: lights what it is aimed at
    "candles": {"radius": 48, "strength": 0.7, "height": 14, "flicker": True},
}
SHAPED = 1.35               # screens lit by shape (a normal layer) take less light per lamp
LANTERNS = ("post", "wall", "low")
KINDS = ("window", "shop", "room", "open", "tracery", "tube", "bulb", "flood", "candles") + LANTERNS

LUMA = np.array([0.299, 0.587, 0.114], np.float32)


def lum_of(rgb: np.ndarray) -> np.ndarray:
    return (rgb[..., :3].astype(np.float32) / 255) @ LUMA


def drop_small(mask: np.ndarray, least: int) -> np.ndarray:
    lab, n = ndimage.label(mask)
    if n == 0:
        return mask
    size = np.bincount(lab.ravel())
    size[0] = 0
    return (size >= least)[lab]


def in_front(rgb: np.ndarray) -> np.ndarray:
    """Leaves and flowers painted over an opening: they stay in front of the light. Cleaned to whole clumps so
    no speck of leaf is left in the glass and no speck of glass in the leaves."""
    c = rgb[..., :3].astype(int)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    leaf = (g > r + 6) & (g > b + 14) & (g > 44)
    bloom = (c.max(-1) - c.min(-1) > 105) & (c.max(-1) > 165)
    near = ndimage.binary_dilation(drop_small(leaf, 6), iterations=4)
    m = ndimage.binary_closing(np.pad(leaf | (bloom & near), 3), np.ones((3, 3)), iterations=1)[3:-3, 3:-3]
    m = drop_small(ndimage.binary_opening(m, np.ones((2, 2))), 14)
    lab, _ = ndimage.label(m)              # a plant always reaches in from the edge; a green pane does not
    rim = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))
    m &= np.isin(lab, rim[rim > 0])
    return ~drop_small(~m, 14)


def shape_mask(kind: str, w: int, h: int) -> np.ndarray:
    ys, xs = np.mgrid[0:h, 0:w] + 0.5
    if kind == "round":
        return ((xs - w / 2) / (w / 2)) ** 2 + ((ys - h / 2) / (h / 2)) ** 2 <= 1
    if kind == "arch":
        r = w / 2
        return (ys >= r) | ((xs - r) ** 2 + (ys - r) ** 2 <= r * r)
    return np.ones((h, w), bool)


def cuts(n: int, size: int, width: int) -> np.ndarray:
    """Which of `size` pixels are bars when `n` equal panes share them."""
    bar = np.zeros(size, bool)
    for i in range(1, n):
        at = int(round(i * size / n - width / 2))
        bar[at:at + width] = True
    return bar


def window(src: dict, w: int, h: int) -> np.ndarray:
    """Lit glass: bright panes with a deeper edge, dark bars between. "panes" [across, down], or "grille"
    (iron bars: more, thinner uprights)."""
    if src.get("grille"):
        nx, ny, bw = max(3, round(w / 6)), max(2, round(h / 14)), 1
    else:
        nx, ny = src.get("panes") or (2 if w >= 9 else 1, max(1, round(h / 13)))
        bw = 2 if w >= 20 else 1
    bx, by = cuts(nx, w, bw), cuts(ny, h, 1)
    bars = bx[None, :] | by[:, None]
    out = np.empty((h, w, 3), np.uint8)
    out[:] = HI
    if not src.get("grille"):
        glass = ~bars
        core = ndimage.binary_erosion(np.pad(glass, 1), np.ones((3, 3)))[1:-1, 1:-1]
        out[glass & ~core] = MID
    else:
        out[:2] = MID
        out[-2:] = MID
    out[bars] = BAR
    return out


def doorway(w: int, h: int) -> np.ndarray:
    """An open door at night: the lit wall of the room behind, falling off toward the floor in clean steps."""
    out = np.empty((h, w, 3), np.uint8)
    out[:] = ROOM
    out[: round(h * 0.42)] = MID
    out[round(h * 0.80):] = LOW
    for edge in (0, 1, w - 2, w - 1):      # the thickness of the wall on either side
        out[:, edge] = LOW
    return out


def lamplit(rgb: np.ndarray, dim: float = 1.0) -> np.ndarray:
    """Painted goods and shelves in lamp light."""
    return np.clip((rgb[..., :3] * SHOP_GAIN + SHOP_LIFT) * dim, 0, 255).astype(np.uint8)


class Glow:
    """The glow layer of one screen: opaque lit shapes, and the soft light they give."""

    def __init__(self, screen: dict):
        self.pic = np.asarray(Image.open(PACK / screen["image"]).convert("RGBA")).copy()
        h, w = self.pic.shape[:2]
        self.w, self.h = w, h
        # what stands in front at each pixel: -1 the painting, else the cut-out's number
        self.top = np.full((h, w), -1, np.int32)
        cut = [c for c in screen.get("cutouts", []) if not (c.get("night") or "while_closed" in c)]
        for i, c in enumerate(sorted(cut, key=lambda c: c.get("base_y", 0))):
            im = np.asarray(Image.open(PACK / c["image"]).convert("RGBA"))
            on = im[..., 3] > 127
            self.pic[on] = im[on]
            self.top[on] = i
        self.rgb = np.zeros((h, w, 3), np.uint8)
        self.lit = np.zeros((h, w), bool)
        self.shine = np.zeros((h, w), np.float32)     # what the halo is blurred from
        self.spill = np.zeros((h, w), np.float32)

    def put(self, x0: int, y0: int, rgb: np.ndarray, mask: np.ndarray, shine: float = 1.0) -> None:
        """Lights `mask` at (x0, y0) in `rgb`, clipped to the screen and to the piece it is painted on."""
        h, w = mask.shape
        a, b, c, d = max(0, x0), max(0, y0), min(self.w, x0 + w), min(self.h, y0 + h)
        if a >= c or b >= d:
            return
        m = mask[b - y0:d - y0, a - x0:c - x0].copy()
        if not m.any():
            return
        top = self.top[b:d, a:c]
        owners, count = np.unique(top[m], return_counts=True)
        m = drop_small(m & (top == owners[np.argmax(count)]), 3)      # no speck left between a tree's leaves
        self.rgb[b:d, a:c][m] = rgb[b - y0:d - y0, a - x0:c - x0][m]
        self.lit[b:d, a:c] |= m
        self.shine[b:d, a:c] = np.maximum(self.shine[b:d, a:c], m * shine)

    def under(self, x0: int, y0: int, x1: int, y1: int) -> np.ndarray:
        """The painting inside a rect that may reach off the screen (black there)."""
        out = np.zeros((y1 - y0, x1 - x0, 4), np.uint8)
        a, b, c, d = max(0, x0), max(0, y0), min(self.w, x1), min(self.h, y1)
        if a < c and b < d:
            out[b - y0:d - y0, a - x0:c - x0] = self.pic[b:d, a:c]
        return out

    def draw(self, s: dict, ox: int, oy: int) -> None:
        kind = s["kind"]
        if kind in ("bulb", "candles"):
            for x, y in ([s["at"]] if kind == "bulb" else s["flames"]):
                px = {"bulb": [((-2, -1), BAR), ((-1, -1), BAR), ((0, -1), BAR), ((1, -1), BAR), ((2, -1), BAR),
                               ((-1, 0), WHITE), ((0, 0), WHITE), ((1, 0), WHITE),
                               ((-1, 1), HI), ((0, 1), WHITE), ((1, 1), HI)],
                      "candles": [((0, 0), HI), ((0, -1), WHITE), ((0, -2), MID)]}[kind]
                rgb, m = np.zeros((5, 5, 3), np.uint8), np.zeros((5, 5), bool)
                for (dx, dy), col in px:
                    rgb[dy + 2, dx + 2], m[dy + 2, dx + 2] = col, True
                self.put(x - ox - 2, y - oy - 2, rgb, m)
            return
        if "rect" not in s:                # a lamp placed as a prop: its glass is painted lit
            return
        x0, y0, x1, y1 = s["rect"]
        x0, y0, x1, y1 = x0 - ox, y0 - oy, x1 - ox, y1 - oy
        if x1 <= 0 or y1 <= 0 or x0 >= self.w or y0 >= self.h:
            return
        w, h = x1 - x0, y1 - y0
        art = self.under(x0, y0, x1, y1)
        mask = shape_mask(s.get("shape", "rect"), w, h)
        shine = 1.0
        if kind == "window":
            rgb = window(s, w, h)
            mask &= ~in_front(art)
        elif kind == "open":
            rgb = doorway(w, h)
        elif kind == "shop":
            rgb = lamplit(art)
            shine = 0.7
        elif kind == "room":
            rgb = lamplit(art, ROOM_DIM)
            shine = 0.4
        elif kind == "tracery":            # a church window: glass lit between its painted stone
            l = lum_of(art)
            rgb = np.where((l > 0.17)[..., None], HI, MID).astype(np.uint8)
            mask = drop_small(ndimage.binary_opening(mask & (l < 0.36), np.ones((2, 2))), 6)
        elif kind == "tube":
            rgb = np.full((h, w, 3), WHITE, np.uint8)
        else:                              # a lantern: its painted glass
            l, c = lum_of(art), art.astype(int)
            if s.get("dark_glass"):        # painted unlit: fill the glass
                rgb = np.full((h, w, 3), HI, np.uint8)
            else:
                rgb = np.where((l > 0.78)[..., None], WHITE, np.where((l > 0.55)[..., None], HI, MID)).astype(np.uint8)
                mask = drop_small(mask & (((l > 0.42) & (c[..., 0] > c[..., 2] + 20)) | (l > 0.8)), 3)
        self.put(x0, y0, rgb, mask, shine)
        if kind in ("shop", "open") and s.get("spill", True):
            floor = s.get("floor", s["rect"][3]) - oy
            for r in range(SPILL[1]):
                if 0 <= floor + r < self.h:
                    a, b = max(0, x0 - r // 2), min(self.w, x1 + r // 2)
                    self.spill[floor + r, a:b] = np.maximum(self.spill[floor + r, a:b],
                                                            SPILL[0] * (1 - r / SPILL[1]) ** 1.5)

    def image(self, share: np.ndarray | None = None) -> Image.Image:
        """The layer: lit shapes at alpha 255, soft light at HALO_MAX or less. `share` is how much of the soft
        light this screen draws where screens overlap (both draw there, so the shares add up to 1)."""
        def blur(a, r):
            pad = r * 3
            im = Image.fromarray((np.pad(np.clip(a, 0, 1), pad, mode="edge") * 255).astype(np.uint8))
            return np.asarray(im.filter(ImageFilter.GaussianBlur(r))).astype(np.float32)[pad:-pad, pad:-pad] / 255
        soft = HALO_NEAR[0] * blur(self.shine, HALO_NEAR[1]) + HALO_FAR[0] * blur(self.shine, HALO_FAR[1])
        soft = np.maximum(soft, blur(self.spill, 4))
        if share is not None:
            soft = soft * share
        out = np.zeros((self.h, self.w, 4), np.uint8)
        a = np.minimum(soft * 255, HALO_MAX).astype(np.uint8)
        out[a > 0, :3] = HALO
        out[..., 3] = a
        out[self.lit, :3] = self.rgb[self.lit]
        out[self.lit, 3] = 255
        return Image.fromarray(out)


def sources_of(piece: dict, x0: int, y0: int) -> list:
    """A placed piece's own lights ("night" list, local to its image's top left) in section pixels."""
    out = []
    for i, s in enumerate(piece.get("night", [])):
        s = {**s, "id": f"{piece['id']}_{s.get('id', i)}"}
        if "rect" in s:
            a, b, c, d = s["rect"]
            s["rect"] = [a + x0, b + y0, c + x0, d + y0]
        if "at" in s:
            s["at"] = [s["at"][0] + x0, s["at"][1] + y0]
        if "flames" in s:
            s["flames"] = [[x + x0, y + y0] for x, y in s["flames"]]
        if "floor" in s:
            s["floor"] += y0
        out.append(s)
    return out


def light_of(s: dict) -> dict | None:
    """The engine light a source gives, in section pixels."""
    spec = LIGHTS.get(s["kind"])
    if spec is None or s.get("light") is False:     # "light": false = shares its neighbour's light
        return None
    if s["kind"] == "bulb":
        at = [s["at"][0], s["at"][1] + 2]
    elif s["kind"] == "flood":         # the pool lies where the lamp points, not round the pole
        at = list(s["aim"])
    elif "rect" not in s and "at" in s:
        at = list(s["at"])
    elif s["kind"] == "candles":
        f = s["flames"]
        at = [round(sum(p[0] for p in f) / len(f)), round(sum(p[1] for p in f) / len(f))]
    else:
        x0, y0, x1, y1 = s["rect"]
        at = [(x0 + x1) // 2, s.get("floor", y1) - 6 if s["kind"] in ("shop", "open") else (y0 + y1) // 2]
    return {"at": at, **spec}


def light_doc(doc: dict, name: str, extra: list = ()) -> dict:
    """Lights every screen of a section (in place): night_glow layer and lights, from
    art/painted/<name>/night.json plus `extra` (sources from placed pieces)."""
    src = ROOT / "art/painted" / name / "night.json"
    night = json.loads(src.read_text(encoding="utf-8")) if src.exists() else {}
    # "bulbs" are the arrival's movable lights: points the Placer can drag
    sources = night.get("sources", []) + night.get("bulbs", []) + list(extra)
    for s in sources:
        if s["kind"] not in KINDS:
            sys.exit(f"{name}: {s.get('id')} has unknown kind {s['kind']}")
    screens = doc["screens"]
    placed: set = set()
    for i, sc in enumerate(screens):
        ox, oy = sc["origin"]
        w, h = sc["size"]
        glow = Glow(sc)
        for s in sources:
            glow.draw(s, ox, oy)
        img = glow.image(share_of(screens, i))
        n = sc["id"].rsplit("_", 1)[-1]
        rel = f"assets/painted/{name}/night_glow{'_' + n if len(screens) > 1 else ''}.png"
        lights = []
        for j, s in enumerate(sources):
            l = light_of(s)
            if l is None or j in placed:
                continue
            x, y = l["at"]
            if ox <= x < ox + w and oy <= y < oy + h:
                placed.add(j)
                l = {**l, "at": [x - ox, y - oy]}
                if "normal" in sc:
                    l["strength"] = round(l["strength"] * SHAPED, 2)
                lights.append(l)
        for key in ("night_glow", "lights"):
            sc.pop(key, None)
        if img.getbbox():
            img.save(PACK / rel)
            sc["night_glow"] = rel
        elif (PACK / rel).exists():
            (PACK / rel).unlink()
        if lights:
            sc["lights"] = lights
        screens[i] = _order(sc)
    return doc


def share_of(screens: list, i: int) -> np.ndarray | None:
    """Screen i's share of the soft light where it overlaps its neighbours: ramps across the overlap."""
    if len(screens) == 1:
        return None

    def weight(sc, x0, y0, w, h):
        ax, ay = sc["origin"]
        aw, ah = sc["size"]
        xs, ys = np.arange(x0, x0 + w) + 0.5, np.arange(y0, y0 + h) + 0.5
        dx = np.clip(np.minimum(xs - ax, ax + aw - xs), 0, None)
        dy = np.clip(np.minimum(ys - ay, ay + ah - ys), 0, None)
        return np.minimum(dx, 32)[None, :] * np.minimum(dy, 32)[:, None]

    (x0, y0), (w, h) = screens[i]["origin"], screens[i]["size"]
    own = weight(screens[i], x0, y0, w, h)
    total = sum(weight(s, x0, y0, w, h) for s in screens)
    return (own / np.maximum(total, 1e-6)).astype(np.float32)


def _order(screen: dict) -> dict:
    """Keeps night_glow beside the other layers and lights after it, as the builders lay screens out."""
    out = {}
    for k, v in screen.items():
        if k in ("night_glow", "lights"):
            continue
        out[k] = v
        if k == "overhead" or (k == "image" and "overhead" not in screen):
            for extra in ("night_glow", "lights"):
                if extra in screen:
                    out[extra] = screen[extra]
    return out


def piece_sources(name: str) -> list:
    """The lights carried by a section's placed pieces (main street, market, the square's street lamps)."""
    if name == "main_street":
        import build_main_street as b
        pieces = json.loads((b.SRC / "pieces.json").read_text(encoding="utf-8"))["pieces"]
        out = []
        for p in pieces:
            if p.get("night"):
                out += sources_of(p, *b.box_of(p, Image.open(ROOT / p["image"])))
        return out
    if name == "market":
        import build_market as b
        return b.night_from_pieces(json.loads(b.PIECES.read_text(encoding="utf-8"))["pieces"])
    if name == "square":
        import build_square as b
        return b.lamp_sources(json.loads((b.SRC / "props.json").read_text(encoding="utf-8")))
    return []


def main(names: list[str]) -> None:
    from build_square import _dump
    for name in names:
        path = PACK / "painted" / f"{name}.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        light_doc(doc, name, piece_sources(name))
        path.write_text(_dump(doc), encoding="utf-8")
        print(f"{name}: {sum(len(sc.get('lights', [])) for sc in doc['screens'])} lights, "
              f"glow on {sum('night_glow' in sc for sc in doc['screens'])} of {len(doc['screens'])} screens")


if __name__ == "__main__":
    main(sys.argv[1:])
