"""Greener greens (D-080): turns the yellow in a painting's grass and leaves to green, and leaves the rest as painted.

Approved by Matt on 2026-12-23 as the one exception to "keep Chat's colours" (docs/ART_STANDARDS.md section 13). The
builders call it on the way from Chat's layers to the game palette, so Chat's files are never changed.

A pixel turns only if it is yellow to green itself AND the pixels round it are mostly plants. That keeps ochre walls,
awnings, buckets and lit windows. Pass `keep` for a yellow thing standing among leaves, and all_leaves for a layer that
holds nothing but crowns. `refit` makes the section palette: walls and stone keep the exact colours they had.
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage

MIX = 0.75                  # how far: 0 as painted, 1 lawn green
AROUND, PLANTS = 11, 0.33   # window (1x px) and the share of plants in it


def _hsv(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    c = rgb.astype(float)
    hi, lo = c.max(-1), c.min(-1)
    d = np.where(hi > lo, hi - lo, 1)
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    h = np.where(hi == r, (g - b) / d % 6, np.where(hi == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    return np.where(hi > lo, h, 0), np.where(hi > 0, (hi - lo) / np.maximum(hi, 1), 0), hi


def _rgb(h: np.ndarray, s: np.ndarray, v: np.ndarray) -> np.ndarray:
    k = (np.array([5, 3, 1]) + h[..., None] / 60) % 6
    return v[..., None] * (1 - s[..., None] * np.clip(np.minimum(k, 4 - k), 0, 1))


def _in(boxes, shape) -> np.ndarray:
    """The ellipses that fill these boxes (x0, y0, x1, y1)."""
    yy, xx = np.mgrid[:shape[0], :shape[1]] + 0.5
    m = np.zeros(shape, bool)
    for x0, y0, x1, y1 in boxes:
        m |= ((2 * xx - x0 - x1) / (x1 - x0)) ** 2 + ((2 * yy - y0 - y1) / (y1 - y0)) ** 2 <= 1
    return m


def greener(a: np.ndarray, keep=(), olive=(), all_leaves: bool = False, low: int = 48) -> np.ndarray:
    """RGBA picture at 1x in, the same picture with green instead of yellow plants out.

    keep: boxes left as painted. olive: boxes round single crowns that turn dull olive, so an area never has one green.
    low: the most orange hue that still counts as a plant."""
    seen = a[..., 3] > 0
    r, g, b = (a[..., i].astype(int) for i in range(3))
    h, s, v = _hsv(a[..., :3])
    plant = seen & (g > r * 0.94) & (g > b * 1.25)
    if low < 48:                                        # a lawn painted in orange light
        plant |= seen & (h > low) & (h < 60) & (s > 0.5) & (v < 215)
    share = ndimage.uniform_filter(plant.astype(float), AROUND)
    room = ndimage.uniform_filter(seen.astype(float), AROUND)
    m = seen & (h > low) & (h < 125) & (s > 0.45) & (plant | (share > PLANTS * np.maximum(room, 1e-6)))
    if all_leaves:
        m = seen & (h > 44) & (h < 125) & (s > 0.45)
    for x0, y0, x1, y1 in keep:
        m[y0:y1, x0:x1] = False
    out = a.copy()
    dull = _in(olive, seen.shape)[m] if olive else np.zeros(int(m.sum()), bool)
    h, s, v = h[m], s[m], v[m] / 255
    yellow = np.clip((68 - h) / 12, 0, 1)               # the yellower, the further it turns
    mix = np.where(dull, MIX * 0.55, MIX)
    h2 = np.minimum(np.maximum(118, h), h + (26 + 8 * yellow) * mix)
    s2 = s * np.where(dull, 0.68, 1 - 0.22 * MIX)
    v2 = v * (1 - 0.12 * MIX * yellow)
    v2 = np.where(v2 > 0.6, 0.6 + (v2 - 0.6) * 0.55, v2)     # bright yellow becomes a mid green, not a neon one
    out[m, :3] = np.round(_rgb(h2, s2, v2 * 255)).astype(np.uint8)
    return out


def refit(before: np.ndarray, after: np.ndarray, locked: np.ndarray, old_free: np.ndarray, fit, lab) -> np.ndarray:
    """The free palette colours after the change: those the untouched pixels live on stay, the rest are fitted anew to
    the plants. before/after: the same n x 3 pixels; fit, lab: fit_palette and _lab of build_riverside_west.py."""
    moved = (before != after).any(1)
    if not moved.any():                                 # painted green already
        return old_free
    pal = np.vstack([locked, old_free])
    u, inv = np.unique(before, axis=0, return_inverse=True)
    plab = lab(pal)
    near = np.concatenate([((lab(u[i:i + 20000])[:, None] - plab[None]) ** 2).sum(2).argmin(1)
                           for i in range(0, len(u), 20000)])[inv.reshape(-1)]
    still, all_ = (np.bincount(x, minlength=len(pal))[len(locked):] for x in (near[~moved], near))
    stay = old_free[(still > all_ * 0.4) & (still > 0)]
    _, inv, cnt = np.unique(after[moved] >> 2, axis=0, return_inverse=True, return_counts=True)
    mean = np.stack([np.bincount(inv.reshape(-1), after[moved][:, k]) for k in range(3)], 1) / cnt[:, None]
    new = fit(np.round(mean).astype(int), cnt.astype(float), np.vstack([locked, stay]), len(old_free) - len(stay))
    return np.vstack([stay, new])
