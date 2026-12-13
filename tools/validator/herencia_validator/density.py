"""Pixel density (T-38, docs/art-section-pipeline.md section 8).

Every image in the game is drawn at 1 art pixel = 1 screen pixel. An asset that was generated small and then
scaled up (or a painting with a scaled part pasted in) is made of repeated 2x2, 3x3 or 4x4 blocks: "mixels",
art pixels of different sizes side by side. This module finds them.

The test is on colour changes. In 1x pixel art a change between two neighbouring pixels can happen at any
column. In art scaled up k times, every change falls on the block grid, so nearly all column changes share
one value of x mod k (and the same for rows). Flat areas have no changes and say nothing either way, so a
region needs a minimum number of changes before it is judged.

Shared by the validator and tools/art/density_check.py. Reports carry scales, counts and pixel coordinates only.
"""
from __future__ import annotations

import numpy as np

SCALES = (4, 3, 2)      # checked largest first; a 4x image also passes the 2x test
GRID_SHARE = 0.95       # share of changes on one grid line set that marks a scaled image
MIN_CHANGES = 60        # fewer changes than this in a direction: too flat to judge
WINDOW = 32             # paintings are judged in windows of this size, so one scaled part shows up
WINDOW_MIN = 40         # changes per direction a window needs


def _rgba(img) -> np.ndarray:
    a = np.asarray(img.convert("RGBA")) if hasattr(img, "convert") else np.asarray(img)
    if a.ndim == 2:
        a = np.stack([a, a, a, np.full_like(a, 255)], axis=2)
    if a.shape[2] == 3:
        a = np.concatenate([a, np.full(a.shape[:2] + (1,), 255, dtype=a.dtype)], axis=2)
    a = a.copy()
    a[a[..., 3] == 0] = 0   # every fully transparent pixel is the same "colour"
    return a


def changes(a: np.ndarray):
    """Column indices (1..w-1) where a pixel differs from its left neighbour, and row indices where it differs
    from the one above, one entry per changing pixel pair."""
    dx = (a[:, 1:] != a[:, :-1]).any(axis=2)
    dy = (a[1:, :] != a[:-1, :]).any(axis=2)
    xs = np.nonzero(dx)[1] + 1
    ys = np.nonzero(dy)[0] + 1
    return xs, ys


def axis_scale(pos: np.ndarray, min_changes=MIN_CHANGES, share=GRID_SHARE):
    """(k, offset, share) for the largest scale k whose grid holds `share` of the changes, else (1, 0, best)."""
    n = len(pos)
    if n < min_changes:
        return None
    best = 0.0
    for k in SCALES:
        counts = np.bincount(pos % k, minlength=k)
        o = int(counts.argmax())
        s = counts[o] / n
        if s >= share:
            return k, o, float(s)
        best = max(best, float(s))
    return 1, 0, best


def block_scale(img, box=None, min_changes=MIN_CHANGES, share=GRID_SHARE):
    """Scale of the art in img (or the box x0, y0, x1, y1 of it): (kx, ky), or None when too flat to judge.
    (1, 1) is native pixel art; (2, 2) is art scaled up 2x; (2, 1) is art stretched 2x sideways."""
    a = _rgba(img)
    if box is not None:
        x0, y0, x1, y1 = box
        a = a[max(0, y0):max(0, y1), max(0, x0):max(0, x1)]
    if a.shape[0] < 4 or a.shape[1] < 4:
        return None
    xs, ys = changes(a)
    sx = axis_scale(xs, min_changes, share)
    sy = axis_scale(ys, min_changes, share)
    if sx is None and sy is None:
        return None
    if sx is None or sy is None:
        return None
    return sx[0], sy[0]


def scaled(k) -> bool:
    """Scaled in both directions. A pattern that repeats along one axis only (tile courses, stripes) is not a
    scaled image, so a one-axis grid is not reported."""
    return k is not None and min(k) > 1


def _integral(m: np.ndarray) -> np.ndarray:
    out = np.zeros((m.shape[0] + 1, m.shape[1] + 1), dtype=np.int32)
    np.cumsum(np.cumsum(m, axis=0, dtype=np.int32), axis=1, out=out[1:, 1:])
    return out


def _box_sum(ii, y0, x0, y1, x1):
    return ii[y1, x1] - ii[y0, x1] - ii[y1, x0] + ii[y0, x0]


def scaled_windows(img, window=WINDOW, min_changes=WINDOW_MIN, share=GRID_SHARE):
    """Windows of a large image whose art is scaled: list of ((x0, y0, x1, y1), (kx, ky)).
    Windows step by half their size so a scaled part that straddles a window line is still caught.
    Counts come from integral images, so a full screen takes a fraction of a second."""
    a = _rgba(img)
    h, w = a.shape[:2]
    if h < 4 or w < 4:
        return []
    # change maps padded back to h x w: dx[y, x] is True when pixel x differs from pixel x-1
    dx = np.zeros((h, w), dtype=bool)
    dx[:, 1:] = (a[:, 1:] != a[:, :-1]).any(axis=2)
    dy = np.zeros((h, w), dtype=bool)
    dy[1:, :] = (a[1:, :] != a[:-1, :]).any(axis=2)
    cols, rows = np.arange(w), np.arange(h)
    tot_x, tot_y = _integral(dx), _integral(dy)
    res_x = {k: [_integral(dx & (cols % k == o)[None, :]) for o in range(k)] for k in SCALES}
    res_y = {k: [_integral(dy & (rows % k == o)[:, None]) for o in range(k)] for k in SCALES}

    def axis(total, res, y0, x0, y1, x1, first):
        # changes on the window's first column (or row) compare with a pixel outside it: leave them out
        n = _box_sum(total, y0, x0, y1, x1) - first
        if n < min_changes:
            return None
        for k in SCALES:
            best = max(_box_sum(r, y0, x0, y1, x1) for r in res[k])
            if best - first >= share * n:   # generous: the edge changes could all sit on the best grid
                return k
        return 1

    out = []
    step = max(1, window // 2)
    for y in range(0, max(1, h - window + step), step):
        for x in range(0, max(1, w - window + step), step):
            x1, y1 = min(w, x + window), min(h, y + window)
            fx = _box_sum(tot_x, y, x, y1, x + 1)
            fy = _box_sum(tot_y, y, x, y + 1, x1)
            kx = axis(tot_x, res_x, y, x, y1, x1, fx)
            ky = axis(tot_y, res_y, y, x, y1, x1, fy)
            k = (kx or 1, ky or 1)
            if kx is not None and ky is not None and scaled(k):
                out.append(((x, y, x1, y1), k))
    return out


def merge_boxes(found):
    """Merge overlapping or touching window boxes into regions: list of ((x0, y0, x1, y1), (kx, ky), windows)."""
    regions = []
    for box, k in found:
        for r in regions:
            rb = r[0]
            if box[0] <= rb[2] and rb[0] <= box[2] and box[1] <= rb[3] and rb[1] <= box[3]:
                r[0] = (min(rb[0], box[0]), min(rb[1], box[1]), max(rb[2], box[2]), max(rb[3], box[3]))
                r[1] = (max(r[1][0], k[0]), max(r[1][1], k[1]))
                r[2] += 1
                break
        else:
            regions.append([box, k, 1])
    # a second pass joins regions that grew into each other
    merged = True
    while merged:
        merged = False
        for i in range(len(regions)):
            for j in range(i + 1, len(regions)):
                a, b = regions[i][0], regions[j][0]
                if a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]:
                    regions[i] = [(min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])),
                                  (max(regions[i][1][0], regions[j][1][0]), max(regions[i][1][1], regions[j][1][1])),
                                  regions[i][2] + regions[j][2]]
                    del regions[j]
                    merged = True
                    break
            if merged:
                break
    return [tuple(r) for r in regions]
