"""Building ledger measurements (docs/ART_STANDARDS.md section 4).

A screen's `buildings` ledger lists each wall face with its doors and windows as pixel rects measured from
the painting. These helpers check that the rects match the size table, that the painting really has an
edge where each rect says, and how much detail each wall carries. Shared by the validator and
tools/art/scale_check.py, so a preview and the final data are judged the same way.

Reports carry sizes, counts and pixel coordinates only.
"""
from __future__ import annotations

import numpy as np

EDGE_STEP = 48          # colour difference (sum of RGB) that counts as an edge between two pixels
EDGE_SHARE = 0.35       # share of a rect's perimeter that must show an edge
DETAIL_SHARE = 0.7      # a wall under this share of the section's median detail is flagged
STOREY = "storey"
DOOR_KINDS = ("door_single", "door_double")
WINDOW_KIND = "window"
FIND_DARK = 45          # an opening is this much darker than the wall's median luminance
FIND_FILL = 0.45        # and fills at least this share of its bounding box
FIND_MIN, FIND_MAX = 12, 80
FRAME_MAX = 6           # how far a pale frame may extend an opening on each side
TILE_WIDTH = (9, 16)    # a clay tile drawn 9 to 16 px wide reads at the game's scale (north row of the square: 11 to 13)
ROOF_EAVE = 4           # the roof's bottom edge sits this close to the top of its wall face
ROOF_OVERHANG = 8       # a roof may run this far past either side of its wall


def rect_tuple(r):
    """(x, y, w, h) of a pixel rect, or of a door object's rect (D-062: a door may carry its state)."""
    if "rect" in r:
        r = r["rect"]
    return int(r["x"]), int(r["y"]), int(r["w"]), int(r["h"])


def size_off(got, want, dims=("w", "h")):
    """Largest relative difference between a measured size and a size table entry, over the dims it has."""
    offs = [abs(got[i] - want[d]) / want[d] for i, d in enumerate(dims) if d in want]
    return max(offs, default=0.0)


def best_kind(w, h, table, kinds):
    """The size table kind closest to w x h among kinds, with its relative error."""
    best = None
    for k in kinds:
        want = table.get("kinds", {}).get(k)
        if want is None:
            continue
        off = size_off((w, h), want)
        if best is None or off < best[1]:
            best = (k, off, want.get("tolerance", table.get("tolerance", 0.10)))
    return best


def edge_share(rgb, rect):
    """Share of the rect's perimeter where the pixel just inside differs from the pixel just outside."""
    x, y, w, h = rect
    hh, ww = rgb.shape[:2]
    if w < 2 or h < 2 or x < 1 or y < 1 or x + w >= ww or y + h >= hh:
        return 0.0
    a = rgb.astype(int)
    pairs = [
        (a[y, x:x + w], a[y - 1, x:x + w]),                 # top
        (a[y + h - 1, x:x + w], a[y + h, x:x + w]),         # bottom
        (a[y:y + h, x], a[y:y + h, x - 1]),                 # left
        (a[y:y + h, x + w - 1], a[y:y + h, x + w]),         # right
    ]
    hits = total = 0
    for inside, outside in pairs:
        d = np.abs(inside - outside).sum(axis=1)
        hits += int((d >= EDGE_STEP).sum())
        total += len(d)
    return hits / total if total else 0.0


def detail(rgb, rect):
    """Share of pixel pairs (right and down neighbours) inside the rect whose colours differ."""
    x, y, w, h = rect
    a = rgb[y:y + h, x:x + w].astype(int)
    if w < 2 or h < 2:
        return 0.0
    dx = (np.abs(a[:, 1:] - a[:, :-1]).sum(axis=2) > 0).mean()
    dy = (np.abs(a[1:] - a[:-1]).sum(axis=2) > 0).mean()
    return float((dx + dy) / 2)


def _components(mask):
    """4-connected components of a bool array as (y0, x0, y1, x1, count). Plain python, fine per wall."""
    h, w = mask.shape
    seen = np.zeros_like(mask)
    out = []
    for y, x in zip(*np.nonzero(mask)):
        if seen[y, x]:
            continue
        stack = [(y, x)]
        seen[y, x] = True
        y0 = y1 = y
        x0 = x1 = x
        n = 0
        while stack:
            cy, cx = stack.pop()
            n += 1
            y0, y1, x0, x1 = min(y0, cy), max(y1, cy), min(x0, cx), max(x1, cx)
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    stack.append((ny, nx))
        out.append((y0, x0, y1 + 1, x1 + 1, n))
    return out


def find_openings(rgb, wall):
    """Propose door and window rects on a wall face: dark openings, grown over their pale frames.
    A starting point for the ledger, to be checked by eye; returns screen-local rects (x, y, w, h)."""
    x, y, w, h = wall
    lum = (rgb[..., :3].astype(int) @ [299, 587, 114]) // 1000
    face = lum[y:y + h, x:x + w]
    med = float(np.median(face))
    out = []
    for y0, x0, y1, x1, n in _components(face < med - FIND_DARK):
        bw, bh = x1 - x0, y1 - y0
        if not (FIND_MIN <= bw <= FIND_MAX and FIND_MIN <= bh <= FIND_MAX) or n / (bw * bh) < FIND_FILL:
            continue
        # grow over a pale frame: rows or columns just outside that are lighter than the wall
        for _ in range(FRAME_MAX):
            grown = False
            if x0 > 0 and face[y0:y1, x0 - 1].mean() > med + 15:
                x0 -= 1
                grown = True
            if x1 < w and face[y0:y1, x1].mean() > med + 15:
                x1 += 1
                grown = True
            if y0 > 0 and face[y0 - 1, x0:x1].mean() > med + 15:
                y0 -= 1
                grown = True
            if not grown:
                break
        out.append((int(x + x0), int(y + y0), int(x1 - x0), int(y1 - y0)))
    return sorted(out)


def tile_period(rgb, rect, lo=4, hi=40, floor=0.25):
    """Width of the repeating tile across a roof rect: the first autocorrelation peak of the column means.
    None when nothing repeats (a flat roof, or too small a rect)."""
    x, y, w, h = rect
    hi = min(hi, w // 2)
    if hi <= lo or h < 2:
        return None
    lum = (rgb[y:y + h, x:x + w].astype(int) @ [299, 587, 114]) // 1000
    sig = lum.mean(axis=0)
    sig = sig - sig.mean()
    if np.abs(sig).max() < 1e-6:
        return None
    ac = np.correlate(sig, sig, "full")[len(sig) - 1:]
    ac = ac / ac[0]
    for lag in range(lo, min(hi, len(ac) - 1)):
        if ac[lag] >= floor and ac[lag] >= ac[lag - 1] and ac[lag] >= ac[lag + 1]:
            return lag
    return None


def check_building(rgb, b, table):
    """Yield (code, pointer_suffix, template, args) for one building against the painting and size table."""
    hh, ww = rgb.shape[:2]
    wall = rect_tuple(b["wall"])
    wx, wy, wwid, whei = wall
    if wx < 0 or wy < 0 or wx + wwid > ww or wy + whei > hh:
        yield "E_BUILDING_BOUNDS", "/wall", "wall rect is outside the screen", {}
        return
    storeys = int(b.get("storeys", 1))
    want = table.get("kinds", {}).get(STOREY)
    if want is not None:
        tol = want.get("tolerance", table.get("tolerance", 0.10))
        off = abs(whei - storeys * want["h"]) / (storeys * want["h"])
        if off > tol:
            yield ("E_BUILDING_SCALE", "/wall", "wall face is {h} px for {n} storeys, size table says {want} "
                   "({pct}% off, limit {lim}%)",
                   {"h": whei, "n": storeys, "want": storeys * want["h"], "pct": round(off * 100), "lim": round(tol * 100)})
    if "roof" in b:
        rx, ry, rw, rh = rect_tuple(b["roof"])
        if rx < 0 or ry < 0 or rx + rw > ww or ry + rh > hh:
            yield "E_BUILDING_BOUNDS", "/roof", "roof rect is outside the screen", {}
        else:
            eave = (ry + rh) - wy
            if abs(eave) > ROOF_EAVE:
                yield ("E_BUILDING_ROOF", "/roof", "roof bottom is {d} px from the top of its wall face (limit {lim}): "
                       "the roof does not start on its wall", {"d": eave, "lim": ROOF_EAVE})
            left, right = rx - wx, (rx + rw) - (wx + wwid)
            if abs(left) > ROOF_OVERHANG or abs(right) > ROOF_OVERHANG:
                yield ("E_BUILDING_ROOF", "/roof", "roof runs {l} px past the left and {r} px past the right of its wall "
                       "(limit {lim} each side): the roof does not stop at the building's edge",
                       {"l": -left, "r": right, "lim": ROOF_OVERHANG})
            if b.get("roof_kind", "tile") == "tile":
                period = tile_period(rgb, (rx, ry, rw, rh))
                if period is None:
                    yield "W_BUILDING_ROOF", "/roof", "no repeating tile found across the roof; is it flat?", {}
                elif not TILE_WIDTH[0] <= period <= TILE_WIDTH[1]:
                    yield ("W_BUILDING_ROOF", "/roof", "tiles repeat every {p} px; tiles at the game's scale are {lo} to "
                           "{hi} px wide", {"p": period, "lo": TILE_WIDTH[0], "hi": TILE_WIDTH[1]})
    for group, kinds in (("doors", DOOR_KINDS), ("windows", (WINDOW_KIND,))):
        for j, r in enumerate(b.get(group, [])):
            x, y, w, h = rect_tuple(r)
            ptr = f"/{group}/{j}"
            if x < wx or y < wy or x + w > wx + wwid or y + h > wy + whei:
                yield "E_BUILDING_BOUNDS", ptr, "{what} rect is outside its wall face", {"what": group[:-1]}
                continue
            best = best_kind(w, h, table, kinds)
            if best is not None and best[1] > best[2]:
                yield ("E_BUILDING_SCALE", ptr, "{what} is {w}x{h}, nearest size table kind {kind} ({pct}% off, "
                       "limit {lim}%)", {"what": group[:-1], "w": w, "h": h, "kind": best[0],
                                         "pct": round(best[1] * 100), "lim": round(best[2] * 100)})
            share = edge_share(rgb, (x, y, w, h))
            if share < EDGE_SHARE:
                yield ("E_BUILDING_EDGE", ptr, "painting shows an edge on only {pct}% of the {what} rect's outline "
                       "(need {need}%): the ledger was not measured from this painting",
                       {"pct": round(share * 100), "what": group[:-1], "need": round(EDGE_SHARE * 100)})


def detail_outliers(rgb_by_building):
    """[(index, detail, median)] for buildings whose wall detail is under DETAIL_SHARE of the median.
    rgb_by_building: list of (rgb array, building dict) across one section."""
    scores = [detail(rgb, rect_tuple(b["wall"])) for rgb, b in rgb_by_building]
    if len(scores) < 3:
        return []
    med = float(np.median(scores))
    return [(i, s, med) for i, s in enumerate(scores) if med > 0 and s < DETAIL_SHARE * med]
