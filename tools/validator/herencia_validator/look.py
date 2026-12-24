"""One village look (D-078, docs/ART_STANDARDS.md section 13): the same material reads the same in every area.

art/materials/village-look.json holds each material's limits and one or more measured boxes per area. A box is
measured on the image it names, opaque pixels only, as its mean CIELAB colour and its share of neon yellow.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

LOOK = Path(__file__).resolve().parents[3] / "art" / "materials" / "village-look.json"
MIN_PIXELS = 400
_M = np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]])
_WHITE = np.array([.9505, 1.0, 1.089])


def load(path: Path = LOOK) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def lab(rgb: np.ndarray) -> np.ndarray:
    c = rgb.astype(float) / 255
    c = np.where(c > .04045, ((c + .055) / 1.055) ** 2.4, c / 12.92) @ _M / _WHITE
    f = np.where(c > .008856, np.cbrt(c), 7.787 * c + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def measure(img, box) -> dict | None:
    """Mean L, a, b and neon share of [x, y, w, h]; None when the box is off the image or nearly empty."""
    x, y, w, h = box
    if x < 0 or y < 0 or w <= 0 or h <= 0 or x + w > img.width or y + h > img.height:
        return None
    px = np.asarray(img.convert("RGBA").crop((x, y, x + w, y + h)))
    px = px[px[..., 3] == 255][:, :3]
    if len(px) < MIN_PIXELS:
        return None
    v = lab(px)
    neon = (v[:, 0] >= 84) & (v[:, 2] >= 68) & (v[:, 1] < 4)      # lemon yellow leaf tips; ochre and olive are fine
    return {"L": float(v[:, 0].mean()), "a": float(v[:, 1].mean()), "b": float(v[:, 2].mean()),
            "neon": float(neon.mean())}


def misses(m: dict, limits: dict) -> list[str]:
    """The measures that fall outside a material's [low, high] limits."""
    return [k for k, (lo, hi) in limits.items() if not lo <= m[k] <= hi]
