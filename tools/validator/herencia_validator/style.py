"""Riverside style (D-063 as amended 2027-01-01, docs/ART_STANDARDS.md section 9).

Matt picked riverside west as the master rendering reference for every outdoor area. Eight numbers say how close
a painting is to it. They are measured on the composed area at game size (ground, buildings, trees, props), never
on a 2x file and never on the bare ground layer. Limits: art/style/limits.json. Outdoor areas that were shown to
be outside them: art/style/areas.json.

The same numbers live in the shared package for ChatGPT (content repo, handoff/riverside-style/measure.py). The
tests hold both to the same results. Outside the limits means stop until Matt has looked; inside is not approval.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

STYLE = Path(__file__).resolve().parents[3] / "art" / "style"
DARK = 50               # Y below this is a dark line pixel (same scale as edges.py)
STEP = 60               # ends of a 4-pixel run this far apart in Y: a strong change
MIN_AREA = (640, 352)   # one screen; anything smaller is not judged as an area
SHADOW, NEAR_BLACK = 22, 10     # CIE L*


def load(name: str) -> dict:
    return json.loads((STYLE / name).read_text(encoding="utf-8"))


def _luma(a):
    return (299 * a[..., 0] + 587 * a[..., 1] + 114 * a[..., 2]) / 1000.0


def _lightness(a):
    c = a.astype(float) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    y = c @ np.array([0.2126, 0.7152, 0.0722])
    return 116 * np.where(y > 0.008856, np.cbrt(y), 7.787 * y + 16 / 116) - 16


def _shades(px) -> int:
    cols, cnt = np.unique(px[:, 0] * 65536 + px[:, 1] * 256 + px[:, 2], return_counts=True)
    c = np.stack([cols >> 16, cols >> 8 & 255, cols & 255], -1) / 255.0
    mx, mn = c.max(-1), c.min(-1)
    d = mx - mn + 1e-9
    r, g, b = c.T
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) / 6
    s = np.where(mx > 0, (mx - mn) / (mx + 1e-9), 0)
    fam = (h * 12).astype(int) % 12
    per = []
    for f in range(12):
        n = cnt[(fam == f) & (s > 0.15)]
        if n.sum() >= 0.05 * len(px):
            per.append(int((n >= 0.03 * n.sum()).sum()))
    return int(np.median(per)) if per else 0


def measure(img, box=None) -> dict[str, float]:
    """The eight numbers of a picture at game size, or of a box [x0, y0, x1, y1] of it. Definitions are in
    section 9. Detail is blurred over the whole picture first, so a box keeps its surroundings."""
    a = np.asarray(img.convert("RGB")).astype(np.int32)
    light = _lightness(a)
    detail = np.abs(light - ndimage.gaussian_filter(light, 2, mode="reflect", truncate=4))
    if box is not None:
        x0, y0, x1, y1 = box
        a, light, detail = (v[y0:y1, x0:x1] for v in (a, light, detail))
    lum = _luma(a)
    steps = ramp = 0
    runs = []
    for t in (lum, lum.T):
        p0, p1, p2, p3 = t[:, :-3], t[:, 1:-2], t[:, 2:-1], t[:, 3:]
        lo, hi = np.minimum(p0, p3), np.maximum(p0, p3)
        big = hi - lo >= STEP
        mono = ((p0 <= p1) & (p1 <= p2) & (p2 <= p3)) | ((p0 >= p1) & (p1 >= p2) & (p2 >= p3))
        mid = (p1 > lo + 10) & (p1 < hi - 10) & (p2 > lo + 10) & (p2 < hi - 10) & (np.abs(p1 - p2) >= 6)
        steps += int(big.sum())
        ramp += int((big & mono & mid).sum())
        e = np.diff(np.pad((t < DARK).astype(np.int8), ((0, 0), (1, 1))), axis=1)
        runs.append(np.nonzero(e == -1)[1] - np.nonzero(e == 1)[1])
    runs = np.concatenate(runs)
    runs = runs[runs <= 6]              # longer runs are dark areas, not lines
    key = a[..., 0] * 65536 + a[..., 1] * 256 + a[..., 2]
    c = key[2:-2, 2:-2]
    alike = (key[1:-3, 2:-2] == c) | (key[3:-1, 2:-2] == c) | (key[2:-2, 1:-3] == c) | (key[2:-2, 3:-1] == c)
    out = {"line_weight": (runs >= 2).mean() * 100 if len(runs) else 0,
           "line_count": len(runs) / 2 / light.size * 1000,
           "blurry_edges": 100 * ramp / steps if steps else 0,
           "stray_pixels": (~alike).mean() * 100,
           "shades": _shades(a.reshape(-1, 3)),
           "detail": detail.mean(),
           "shadow": (light < SHADOW).mean() * 100,
           "near_black": (light < NEAR_BLACK).mean() * 100}
    return {k: round(float(v), 1) for k, v in out.items()}


def verdict(value: float, limit: dict) -> str:
    """'target' (what the riverside itself measures), 'allowed', or 'miss'."""
    lo, hi = limit["allowed"]
    if not lo <= value <= hi:
        return "miss"
    lo, hi = limit["target"]
    return "target" if lo <= value <= hi else "allowed"


def misses(m: dict, limits: dict) -> list[str]:
    return [k for k, v in m.items() if k in limits and verdict(v, limits[k]) == "miss"]


def to_game_size(img, size):
    """A render at game size: area average, then 80 colours, no dithering. Both sides of a comparison use this."""
    return img.convert("RGB").resize(size, Image.BOX).quantize(
        80, method=Image.MAXCOVERAGE, kmeans=10, dither=Image.Dither.NONE).convert("RGB")


def compose(screens, props, load_image):
    """One painted section as the player sees it by day: ground, cutouts and props from back to front, overhead.
    No people, no night glow, no cutouts that show only while a shop is closed. `load_image(path)` returns an image
    or None. None when a ground painting is missing."""
    w, h = (max(s["origin"][k] + s["size"][k] for s in screens) for k in (0, 1))
    im = Image.new("RGBA", (w, h))
    items = []
    for s in screens:
        o = tuple(s["origin"])
        ground = load_image(s["image"])
        if ground is None:
            return None
        im.alpha_composite(ground.convert("RGBA"), o)
        items += [(o[1] + c.get("base_y", 0), c["image"], o) for c in s.get("cutouts", []) if "while_closed" not in c]
    for p in props:
        pic = load_image(p["image"])
        if pic is not None:
            items.append((p["at"][1], p["image"], (p["at"][0] - pic.width // 2, p["at"][1] - pic.height)))
    items.sort(key=lambda i: i[0])
    items += [(0, s["overhead"], tuple(s["origin"])) for s in screens if s.get("overhead")]
    for _, rel, o in items:
        pic = load_image(rel)
        if pic is None:
            continue
        x, y = max(0, o[0]), max(0, o[1])
        im.alpha_composite(pic.convert("RGBA"), (x, y), (x - o[0], y - o[1]))
    return im.convert("RGB")
