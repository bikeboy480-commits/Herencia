"""Turn a picture of a character sheet into a real 48x64 sprite sheet, and catch the usual mistakes.

    python tools/import_sheet.py picture.png out.png [--fix sides,steps] [--eyes 21,25,24 22,26,24 21,25,24]

Image generators return a large picture that only looks like pixel art: many thousands of colors
and no pixel grid. This samples it down to game size, snaps it to the master palette and puts the
feet on the contract baseline. Expected layout: 4 rows (front, left, right, back) of 3 figures
(standing, step A, step B) on a transparent or plain light background.

Output is numbers and check names only, never file names or descriptions, so it is safe for
sealed art. Method: docs/character-art-recipe.md.
"""
from __future__ import annotations

import argparse
import math
import statistics
import sys
from pathlib import Path

from PIL import Image, ImageOps

from . import art, quality

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_PALETTE = REPO_ROOT / "art" / "palette" / "herencia-48.json"
FW, FH = art.CHARACTER_FRAME
BASELINE = art.CHARACTER_ANCHOR[1]  # first row below the feet
ROWS, COLS = 4, 3
FRONT, LEFT, RIGHT, BACK = range(ROWS)
STAND, STEP_A, STEP_B = range(COLS)
HIP = 0.72            # hips, as a share of the figure's height from the top
LIGHT_BACKGROUND = 225
PLANTED = 1.25        # px the planted foot must sit off the hip center to count as leading
NEAR_FAR = 4          # least luminance difference that tells the near leg from the far leg
SIDE_RATIO = 1.5      # how much more of a carried color the near side must show
SPRITE = {"frame_size": [FW, FH], "animations": {
    "idle": {"rows": {"down": 0, "left": 1, "right": 2, "up": 3}, "sequence": [0]},
    "walk": {"rows": {"down": 0, "left": 1, "right": 2, "up": 3}, "sequence": [1, 0, 2, 0]}}}


class SheetError(ValueError):
    pass


# ---------------------------------------------------------------------- color

def lab(c):
    def lin(v):
        v /= 255
        return ((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92

    def f(t):
        return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116

    r, g, b = (lin(v) for v in c[:3])
    x, y, z = ((0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.9505, 0.2126 * r + 0.7152 * g + 0.0722 * b,
               (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.089)
    return 116 * f(y) - 16, 500 * (f(x) - f(y)), 200 * (f(y) - f(z))


class Snapper:
    """Nearest palette color in Lab. Hue counts more than lightness, so a teal stays teal."""

    def __init__(self, palette):
        self.colors = sorted(palette)
        self.labs = [lab(c) for c in self.colors]
        self.cache = {}

    def lab_snap(self, l):
        i = min(range(len(self.labs)), key=lambda k: (self.labs[k][0] - l[0]) ** 2
                + 1.6 * ((self.labs[k][1] - l[1]) ** 2 + (self.labs[k][2] - l[2]) ** 2))
        return self.colors[i]

    def __call__(self, c):
        c = tuple(c[:3])
        if c not in self.cache:
            self.cache[c] = self.lab_snap(lab(c))
        return self.cache[c]


# ---------------------------------------------------------------------- finding the figures

def foreground(img):
    """2D list of booleans. Uses real transparency, or else removes the light background that is
    connected to the border (so a white shirt inside the figure stays)."""
    w, h = img.size
    alpha = img.getchannel("A")
    if alpha.histogram()[0] > 0.1 * w * h:
        a = alpha.tobytes()
        return [[a[y * w + x] > 200 for x in range(w)] for y in range(h)]
    b = img.convert("RGB").tobytes()
    light = [[min(b[3 * (y * w + x):3 * (y * w + x) + 3]) >= LIGHT_BACKGROUND for x in range(w)] for y in range(h)]
    fg = [[True] * w for _ in range(h)]
    stack = [(x, y) for x in range(w) for y in (0, h - 1)] + [(x, y) for y in range(h) for x in (0, w - 1)]
    while stack:
        x, y = stack.pop()
        if fg[y][x] and light[y][x]:
            fg[y][x] = False
            stack.extend((x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                         if 0 <= x + dx < w and 0 <= y + dy < h)
    return fg


def find_figures(fg):
    """Bounding boxes of the 12 figures in reading order."""
    h, w = len(fg), len(fg[0])
    step = max(1, min(w, h) // 500)
    seen, blobs = set(), []
    for y in range(0, h, step):
        for x in range(0, w, step):
            if (x, y) in seen or not fg[y][x]:
                continue
            seen.add((x, y))
            stack, x0, y0, x1, y1, n = [(x, y)], x, y, x, y, 0
            while stack:
                cx, cy = stack.pop()
                n += 1
                x0, y0, x1, y1 = min(x0, cx), min(y0, cy), max(x1, cx), max(y1, cy)
                for p in ((cx + step, cy), (cx - step, cy), (cx, cy + step), (cx, cy - step)):
                    if 0 <= p[0] < w and 0 <= p[1] < h and p not in seen and fg[p[1]][p[0]]:
                        seen.add(p)
                        stack.append(p)
            blobs.append((n, (x0, y0, min(x1 + step, w), min(y1 + step, h))))
    blobs.sort(reverse=True)
    want = ROWS * COLS
    big = [b for b in blobs if b[0] >= 0.3 * blobs[0][0]] if blobs else []
    if len(big) != want:
        raise SheetError(f"expected {want} separate figures (4 rows of 3), found {len(big)}")
    boxes = sorted((b for _, b in big), key=lambda b: b[1] + b[3])
    return [b for r in range(ROWS) for b in sorted(boxes[r * COLS:(r + 1) * COLS])]


# ---------------------------------------------------------------------- shrinking

def shrink(img, snap, height=46):
    """Return {(col, row): frame}. Every figure uses one scale; feet sit on the baseline."""
    img = img.convert("RGBA")
    fg = foreground(img)
    boxes = find_figures(fg)
    w, h = img.size
    px = img.load()
    s = max(b[3] - b[1] for b in boxes) / height
    if s < 2:
        raise SheetError("the picture is too small: figures need at least 2 source pixels per game pixel")
    if max(b[2] - b[0] for b in boxes) / s > FW:
        raise SheetError(f"a figure is wider than {FW} px at this height; use a smaller --height")
    frames = {}
    for i, b in enumerate(boxes):
        r, c = divmod(i, COLS)
        cx, floor = (b[0] + b[2]) / 2, boxes[r * COLS][3]
        if abs(floor - b[3]) > 4 * s:
            floor = b[3]  # this figure sits elsewhere in its row: use its own feet
        frame = Image.new("RGBA", (FW, FH))
        for ty in range(FH):
            for tx in range(FW):
                x0, y0 = cx + (tx - FW / 2) * s, floor - (BASELINE - ty) * s
                total, hits = 0, []
                for y in range(math.floor(y0 + 0.15 * s), math.floor(y0 + 0.85 * s) + 1):
                    for x in range(math.floor(x0 + 0.15 * s), math.floor(x0 + 0.85 * s) + 1):
                        total += 1
                        if b[0] <= x < b[2] and b[1] <= y < b[3] and fg[y][x]:
                            hits.append(px[x, y])
                if len(hits) * 2 >= total:
                    med = tuple(sorted(p[k] for p in hits)[len(hits) // 2] for k in range(3))
                    frame.putpixel((tx, ty), snap(med) + (255,))
        frames[c, r] = frame
    return frames


# ---------------------------------------------------------------------- checks

def _opaque(im):
    return [(x, y, im.getpixel((x, y))) for y in range(FH) for x in range(FW) if im.getpixel((x, y))[3]]


def _hip_row(im):
    _, top, _, bottom = im.getchannel("A").getbbox()
    return top + round((bottom - top) * HIP)


def _hip_center(im, y):
    xs = [x for x in range(FW) if im.getpixel((x, y))[3]]
    return (min(xs) + max(xs)) / 2 if xs else FW / 2


def leading_side(im, profile=False):
    """-1 or 1: the side of the screen whose leg leads. 0 when unclear.

    Front and back: the planted foot is the lowest, so its offset from the hips tells the side.
    Profile: the nearer leg is drawn lighter, so the value says where the near leg is."""
    hip = _hip_row(im)
    legs = [(x, y, p) for x, y, p in _opaque(im) if y >= hip]
    if not legs:
        return 0
    if not profile:
        floor = max(y for _, y, _ in legs)
        off = statistics.fmean(x for x, y, _ in legs if y >= floor - 1) - _hip_center(im, hip)
        return 0 if abs(off) < PLANTED else (1 if off > 0 else -1)
    lower = [p for p in legs if p[1] >= hip + (BASELINE - hip) // 3]
    mid = (min(x for x, _, _ in lower) + max(x for x, _, _ in lower)) / 2
    shade = {-1: [], 1: []}
    for x, _, p in lower:
        shade[-1 if x < mid else 1].append(quality.lum(p))
    if min(len(v) for v in shade.values()) < 8:
        return 0
    d = statistics.fmean(shade[1]) - statistics.fmean(shade[-1])
    return 0 if abs(d) < NEAR_FAR else (1 if d > 0 else -1)


def limping_rows(frames):
    out = []
    for r in range(ROWS):
        a, b = (leading_side(frames[c, r], r in (LEFT, RIGHT)) for c in (STEP_A, STEP_B))
        if a and a == b:
            out.append(r)
    return out


def sides_swapped(frames):
    """True when the things seen on one side of the front view show up on the wrong profile.

    A color that sits on one side of the front view and on the mirrored side of the back view is
    carried on that side. Screen right in front is the character's left, which faces us when they
    walk left, so the left profile must show more of it."""
    def spread(im):
        hip = _hip_row(im)
        mid = _hip_center(im, hip)
        out = {}
        for x, y, p in _opaque(im):
            if y < hip + 4:
                out.setdefault(p[:3], []).append(x - mid)
        return out

    front, back = spread(frames[STAND, FRONT]), spread(frames[STAND, BACK])
    near = wrong = 0
    for color, xs in front.items():
        ys = back.get(color, [])
        if len(xs) < 4 or len(ys) < 4:
            continue
        f, k = statistics.fmean(xs), statistics.fmean(ys)
        if abs(f) < 5 or abs(k) < 5 or f * k > 0:
            continue
        count = {r: sum(p[:3] == color for _, _, p in _opaque(frames[STAND, r])) for r in (LEFT, RIGHT)}
        own, other = (LEFT, RIGHT) if f > 0 else (RIGHT, LEFT)
        if count[own] > SIDE_RATIO * count[other]:
            near += len(xs)
        elif count[other] > SIDE_RATIO * count[own]:
            wrong += len(xs)
    return wrong >= 6 and wrong > 2 * near


# ---------------------------------------------------------------------- fixes

def swap_sides(frames):
    left = {c: frames[c, LEFT] for c in range(COLS)}
    for c in range(COLS):
        frames[c, LEFT] = ImageOps.mirror(frames[c, RIGHT])
        frames[c, RIGHT] = ImageOps.mirror(left[c])


def _trade(own, other):
    """Map each color of one leg to the color at the same rank, dark to light, in the other leg."""
    own, other = sorted(own, key=quality.lum), sorted(other, key=quality.lum)
    where = {}
    for i, p in enumerate(own):
        where.setdefault(p, []).append(i)
    return {p: other[min(int((statistics.fmean(i) + 0.5) / len(own) * len(other)), len(other) - 1)]
            for p, i in where.items()}


def alternate_steps(frames, rows, legs_from=None):
    """Rebuild step B's legs from step A's so the other foot leads. Everything above `legs_from`
    (a frame row; the hips unless given) is kept, so set it below a bag or bottle that hangs lower."""
    for r in rows:
        a, b = frames[STEP_A, r], frames[STEP_B, r].copy()
        hip = _hip_row(a)
        cut = hip if legs_from is None else legs_from
        for y in range(cut, FH):
            for x in range(FW):
                b.putpixel((x, y), (0, 0, 0, 0))
        if r in (FRONT, BACK):  # mirror the legs around the hips
            both = _hip_center(a, hip) + _hip_center(frames[STEP_B, r], hip)
            for y in range(cut, FH):
                for x in range(FW):
                    sx = round(both - x)
                    if 0 <= sx < FW and a.getpixel((sx, y))[3]:
                        b.putpixel((x, y), a.getpixel((sx, y)))
        else:  # same stride, near and far leg trade shading
            legs = [(x, y, p) for x, y, p in _opaque(a) if y >= cut]
            low = [q for q in legs if q[1] >= cut + (BASELINE - cut) // 3]
            mid = (min(x for x, _, _ in low) + max(x for x, _, _ in low)) / 2
            dark = min((p for _, _, p in legs), key=quality.lum)
            side = {s: [p for x, _, p in low if (x >= mid) == s and p != dark] for s in (False, True)}
            if not all(side.values()):
                continue
            swap = {s: _trade(side[s], side[not s]) for s in side}  # outline and hems are not in it
            for x, y, p in legs:
                b.putpixel((x, y), swap[x >= mid].get(p, p))
        frames[STEP_B, r] = b


def draw_eyes(frames, eyes, palette):
    dark = min(palette, key=quality.lum) + (255,)
    for c, (x1, x2, y) in enumerate(eyes):
        for x in (x1, x2):
            for dy in (0, 1):
                frames[c, FRONT].putpixel((x, y + dy), dark)


# ---------------------------------------------------------------------- output

def assemble(frames):
    sheet = Image.new("RGBA", (FW * COLS, FH * ROWS))
    for (c, r), im in frames.items():
        sheet.paste(im, (c * FW, r * FH))
    return sheet


def split(sheet):
    """The frames of an existing 144x256 sheet, so finished sheets can be checked too."""
    sheet = sheet.convert("RGBA")
    if sheet.size != (FW * COLS, FH * ROWS):
        raise SheetError(f"a finished sheet must be {FW * COLS}x{FH * ROWS}")
    return {(c, r): sheet.crop((c * FW, r * FH, (c + 1) * FW, (r + 1) * FH))
            for r in range(ROWS) for c in range(COLS)}


def problems(frames):
    names = ("front", "left", "right", "back")
    out = ["swapped_sides"] if sides_swapped(frames) else []
    return out + [f"limp_{names[r]}" for r in limping_rows(frames)]


def _eye(text):
    try:
        x1, x2, y = (int(v) for v in text.split(","))
    except ValueError:
        raise argparse.ArgumentTypeError("use X1,X2,Y in frame pixels, for example 21,25,24")
    if not (0 <= x1 < FW and 0 <= x2 < FW and 0 <= y < FH - 1):
        raise argparse.ArgumentTypeError("eye position is outside the frame")
    return x1, x2, y


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="herencia-import-sheet", description=__doc__.split("\n")[0])
    ap.add_argument("source", type=Path, help="picture of the sheet, or a finished 144x256 sheet")
    ap.add_argument("out", type=Path, nargs="?", help="where to write the 144x256 sprite sheet (PNG)")
    ap.add_argument("--check", action="store_true", help="only check a finished sheet; writes nothing")
    ap.add_argument("--height", type=int, default=46, help="figure height in game pixels, 40 to 48 (default 46)")
    ap.add_argument("--fix", default="", help="comma list of sides, steps, or auto (fix what the checks find)")
    ap.add_argument("--legs-from", type=int, metavar="ROW",
                    help="frame row where the legs start, when something hangs below the hips (default: the hips)")
    ap.add_argument("--eyes", type=_eye, nargs=COLS, metavar="X1,X2,Y",
                    help="redraw the eyes in the three front frames, in frame pixels")
    ap.add_argument("--preview", type=Path, help="also write an enlarged preview on a grass-like background")
    ap.add_argument("--palette", type=Path, default=DEFAULT_PALETTE)
    args = ap.parse_args(argv)
    fixes = {f for f in args.fix.split(",") if f}
    if fixes - {"sides", "steps", "auto"}:
        ap.error("--fix takes sides, steps or auto")
    if not args.check and args.out is None:
        ap.error("an output path is required unless --check is used")
    if args.legs_from is not None and not 0 < args.legs_from < BASELINE:
        ap.error(f"--legs-from must be 1 to {BASELINE - 1}")
    lo, hi = art.CHARACTER_HEIGHT
    if not lo <= args.height <= hi:
        ap.error(f"--height must be {lo} to {hi}")
    try:
        palette, _ = art.load_palette(args.palette)
        snap = Snapper(palette)
        with Image.open(args.source) as im:
            img = im.convert("RGBA")
        finished = args.check or img.size == (FW * COLS, FH * ROWS)
        frames = split(img) if finished else shrink(img, snap, args.height)
    except (SheetError, art.PaletteError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except OSError:
        print("error: the source is not a readable image", file=sys.stderr)
        return 2

    found = problems(frames)
    print("found: " + (", ".join(found) or "no swapped sides or limps"))
    if args.check:
        return 1 if found else 0
    if "sides" in fixes or ("auto" in fixes and "swapped_sides" in found):
        swap_sides(frames)
        print("fixed: sides")
    rows = range(ROWS) if "steps" in fixes else limping_rows(frames) if "auto" in fixes else ()
    if rows:
        alternate_steps(frames, rows, args.legs_from)
        print(f"fixed: steps in {len(rows)} rows")
    if args.eyes:
        draw_eyes(frames, args.eyes, palette)
        print("drew: eyes")
    sheet = assemble(frames)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.out, format="PNG")
    if args.preview:
        bg = Image.new("RGBA", sheet.size, (111, 122, 90, 255))
        bg.alpha_composite(sheet)
        args.preview.parent.mkdir(parents=True, exist_ok=True)
        bg.resize((sheet.width * 5, sheet.height * 5), Image.NEAREST).save(args.preview, format="PNG")
    left = problems(frames)
    flags = quality.threshold_flags(quality.sprite_metrics(sheet, SPRITE))
    print("remaining: " + (", ".join(left + flags) or "nothing flagged"))
    print("Look at every frame before using it: these checks miss faces, hands and small details.")
    return 0
