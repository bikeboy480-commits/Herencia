"""Edges and shading (T-41, D-063, docs/ART_STANDARDS.md section 9).

Props and rooms. Whole outdoor areas are checked against the riverside instead (style.py, Matt, 2027-01-01).

The approved square is the anchor here (Matt, 2026-12-14). Its objects have a broken outline: the shadow side,
the base and the crevices go dark (the area ink or the darkest shade of the object's own colour), while the
lit top edge often stays in the object's own mid or dark shade. Edges are hard: no in-between colours
smoothing a step. Each material has 2 to 4 shades.

Two drifts were found against it:
- a closed dark ring: every rim pixel, lit top included, is near-black, so the object reads as a sticker
  on top of the painting (the PixelLab prop library);
- soft rendering: no outline and in-between colours on every step, so the object reads as a blurred
  illustration (the first ChatGPT image model interiors).

This module measures both. All numbers are shares of pixels, so they work at any size. Shared by the
validator and tools/art/edge_check.py. Reports carry numbers only.
"""
from __future__ import annotations

import numpy as np

DARK = 50              # luminance below this counts as a dark outline pixel (area ink #1b1725 is 26)
INK = (27, 23, 37)     # village ink
INK_TOL = 30           # sum of channel differences that still counts as ink
STEP = 60              # a "hard step": two pixels two apart differ by at least this much luminance
MID = 12               # the pixel between them is an in-between colour if it is this far from both ends

# Limits, measured on the square and the two drifted sets (see docs/ART_STANDARDS.md section 9).
RING_RIM = 0.85        # rim this dark or more ...
RING_TOP = 0.80        # ... with the lit top edge this dark too: a closed dark ring
BARE_RIM = 0.20        # rim darker than this share: no outline at all
SOFT = 0.45            # sprites: share of hard steps smoothed by an in-between colour
RAMP = 0.15            # sprites: share of hard steps drawn as a smooth 2-pixel ramp (anti-aliasing, blur)
RAMP_PAINTING = 0.05   # room paintings: the square measures 0.01 to 0.02
THIN = 0.6             # rim pixels / opaque pixels above this: a thin object (string, paper flag), no outline test
SPECKLE = 0.20         # props: share of inside pixels unlike all 4 neighbours (square screens 2-4%, its painted pots 9-17%)
SPECKLE_PAINTING = 0.08
LINE2 = 0.40           # props: share of dark outline runs at least 2 px thick (square 48-68%)
MAX_SHADES = 5         # median shades per hue family above this: blended, not clustered
MIN_RIM = 30           # fewer rim pixels than this: too small to judge the outline
MIN_STEPS = 40         # fewer hard steps than this: too flat to judge softness
# Hung paper and strings carry no outline in the square (its papel picado strings measure 9 to 11% dark rim).
# Packed merchandise displays (Matt, 2026-12-15): rows of tiny product labels are detail, not noise, so the
# speckle and shade limits do not apply. Outline, line weight and hard edges still do.
MERCHANDISE_KINDS = ("merchandise", "stock_shel", "drink_cooler", "counter_stocked", "egg_bread_display",
                     "candy_jars", "ice_cream_freezer", "hanging_goods")
NO_OUTLINE_KINDS = ("papel_picado", "string", "wire", "flag")


def _rgba(img) -> np.ndarray:
    a = np.asarray(img.convert("RGBA")) if hasattr(img, "convert") else np.asarray(img)
    return a.astype(np.int32)


def _lum(a):
    return (299 * a[..., 0] + 587 * a[..., 1] + 114 * a[..., 2]) / 1000.0


def _hue_sat(c):
    c = c / 255.0
    mx, mn = c.max(-1), c.min(-1)
    d = mx - mn + 1e-9
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) / 6
    s = np.where(mx > 0, (mx - mn) / (mx + 1e-9), 0)
    return h, s


def measure(img, box=None) -> dict:
    """Edge numbers for one image (or a box of it). Keys:
    rim        rim pixels (opaque, next to a transparent pixel); 0 for opaque paintings
    rim_dark   share of rim pixels darker than DARK
    top_dark   share of top-facing rim pixels (the lit side) darker than DARK
    rim_ink    share of rim pixels that are the area ink
    steps      hard steps found inside the art (luminance change of STEP over 2 pixels)
    soft       share of those steps with an in-between colour in the middle
    ramp       share of STEP changes over 3 pixels drawn as a smooth monotonic ramp (anti-aliasing)
    thin       the object is mostly rim (strings, paper flags): no outline test
    speckle    share of inside pixels unlike all four neighbours (single-pixel noise)
    line2      share of dark outline runs (1 to 6 px) that are at least 2 px thick
    shades     median number of shades per hue family
    partial    pixels with alpha other than 0 or 255
    """
    a = _rgba(img)
    if box is not None:
        x0, y0, x1, y1 = box
        a = a[y0:y1, x0:x1]
    rgb, alpha = a[..., :3], a[..., 3]
    op = alpha >= 128
    lum = _lum(rgb)
    out = {"partial": int(((alpha > 0) & (alpha < 255)).sum())}

    pad = np.pad(op, 1)
    up, down = pad[:-2, 1:-1], pad[2:, 1:-1]
    left, right = pad[1:-1, :-2], pad[1:-1, 2:]
    rim = op & ~(up & down & left & right)
    top = op & ~up
    n_rim = int(rim.sum())
    out["rim"] = n_rim if (~op).any() else 0
    if out["rim"]:
        out["rim_dark"] = float((lum[rim] < DARK).mean())
        out["top_dark"] = float((lum[top] < DARK).mean()) if top.any() else 0.0
        out["rim_ink"] = float((np.abs(rgb[rim] - INK).sum(-1) <= INK_TOL).mean())

    steps = soft = 0
    for p, q, r, o in (
        (lum[:, :-2], lum[:, 1:-1], lum[:, 2:], op[:, :-2] & op[:, 1:-1] & op[:, 2:]),
        (lum[:-2], lum[1:-1], lum[2:], op[:-2] & op[1:-1] & op[2:]),
    ):
        big = o & (np.abs(p - r) >= STEP)
        lo, hi = np.minimum(p, r), np.maximum(p, r)
        steps += int(big.sum())
        soft += int((big & (q > lo + MID) & (q < hi - MID)).sum())
    out["steps"] = steps
    out["soft"] = soft / steps if steps else 0.0

    steps4 = ramp = 0
    for t, o in ((lum, op), (lum.T, op.T)):
        p0, p1, p2, p3 = t[:, :-3], t[:, 1:-2], t[:, 2:-1], t[:, 3:]
        o4 = o[:, :-3] & o[:, 1:-2] & o[:, 2:-1] & o[:, 3:]
        big = o4 & (np.abs(p0 - p3) >= STEP)
        lo, hi = np.minimum(p0, p3), np.maximum(p0, p3)
        mono = ((p0 <= p1) & (p1 <= p2) & (p2 <= p3)) | ((p0 >= p1) & (p1 >= p2) & (p2 >= p3))
        mid = (p1 > lo + 10) & (p1 < hi - 10) & (p2 > lo + 10) & (p2 < hi - 10) & (np.abs(p1 - p2) >= 6)
        steps4 += int(big.sum())
        ramp += int((big & mono & mid).sum())
    out["ramp"] = ramp / steps4 if steps4 else 0.0
    out["thin"] = bool(out["rim"]) and n_rim / max(1, int(op.sum())) > THIN

    # speckle: inside pixels (2 px in from the rim) whose colour matches none of their 4 neighbours
    key = np.where(op, rgb[..., 0] * 65536 + rgb[..., 1] * 256 + rgb[..., 2], -1)
    kp = np.pad(key, 1, constant_values=-2)
    c = kp[1:-1, 1:-1]
    alike = (kp[:-2, 1:-1] == c) | (kp[2:, 1:-1] == c) | (kp[1:-1, :-2] == c) | (kp[1:-1, 2:] == c)
    inner = op.copy()
    for _ in range(2):
        q = np.pad(inner, 1)
        inner = inner & q[:-2, 1:-1] & q[2:, 1:-1] & q[1:-1, :-2] & q[1:-1, 2:]
    out["speckle"] = float((~alike & inner).sum() / inner.sum()) if inner.any() else 0.0

    # outline weight: runs of dark pixels across rows and columns; share at least 2 px thick
    dark = op & (lum < DARK)
    runs = []
    for d in (dark, dark.T):
        e = np.diff(np.pad(d.astype(np.int8), ((0, 0), (1, 1))), axis=1)
        starts, ends = np.nonzero(e == 1), np.nonzero(e == -1)
        runs.append(ends[1] - starts[1])
    runs = np.concatenate(runs) if runs else np.array([])
    runs = runs[runs <= 6]          # longer runs are dark areas, not lines
    out["line2"] = float((runs >= 2).mean()) if len(runs) else 0.0

    px = rgb[op]
    if len(px):
        cols, cnt = np.unique(px, axis=0, return_counts=True)
        h, s = _hue_sat(cols.astype(float))
        fam = (h * 12).astype(int) % 12
        per = []
        for f in range(12):
            sel = (fam == f) & (s > 0.15)
            c = cnt[sel]
            if c.sum() >= 0.05 * len(px):
                per.append(int((c >= 0.03 * c.sum()).sum()))
        out["shades"] = int(np.median(per)) if per else 0
    else:
        out["shades"] = 0
    return out


def problems(m: dict, painting: bool = False, kind: str | None = None, layer: bool = False) -> list[tuple[str, str]]:
    """(kind, message) for each way the numbers miss the anchor. Kinds: ring, bare, soft, shades.
    Paintings (opaque screens, grounds, rows) have no rim of their own, so only soft and shades apply.
    `kind` (size table kind or file name) exempts hung paper and strings from the no-outline test, and packed
    merchandise displays from the speckle and shade limits.
    `layer`: a building row, cut layer or facade part. Buildings end with a 1 px ink side line (section 3), so
    the 2 px line weight is a prop rule and is not checked on layers."""
    found = []
    if not painting and m.get("rim", 0) >= MIN_RIM and not m.get("thin"):
        if m["rim_dark"] >= RING_RIM and m["top_dark"] >= RING_TOP:
            found.append(("ring", f"closed dark outline: {pct(m['rim_dark'])}% of the rim and {pct(m['top_dark'])}% "
                                  "of the lit top edge are near-black; break it on the lit side with the object's "
                                  "own shade"))
        elif m["rim_dark"] < BARE_RIM and not any(k in (kind or "") for k in NO_OUTLINE_KINDS):
            found.append(("bare", f"no outline: only {pct(m['rim_dark'])}% of the rim is dark; darken the shadow "
                                  "side, base and crevices"))
    if m.get("steps", 0) >= MIN_STEPS:
        if painting and m["ramp"] > RAMP_PAINTING:
            found.append(("soft", f"soft edges: {pct(m['ramp'])}% of strong changes are smooth ramps "
                                  f"(limit {pct(RAMP_PAINTING)}%, the square is 1 to 2%)"))
        elif not painting and (m["soft"] > SOFT or m["ramp"] > RAMP):
            found.append(("soft", f"soft edges: {pct(m['soft'])}% of hard steps have an in-between colour "
                                  f"(limit {pct(SOFT)}%), {pct(m['ramp'])}% are smooth ramps (limit {pct(RAMP)}%)"))
    merch = any(k in (kind or "") for k in MERCHANDISE_KINDS)
    if painting:
        if m.get("speckle", 0) > SPECKLE_PAINTING:
            found.append(("speckle", f"speckled: {pct(m['speckle'])}% of pixels are single specks "
                                     f"(limit {pct(SPECKLE_PAINTING)}%, the square is 2 to 4%)"))
    else:
        if m.get("speckle", 0) > SPECKLE and not merch:
            found.append(("speckle", f"speckled: {pct(m['speckle'])}% of inside pixels are single specks "
                                     f"(limit {pct(SPECKLE)}%); merge them into clusters of 2 or more"))
        if not layer and m.get("rim", 0) >= MIN_RIM and not m.get("thin") and m.get("rim_dark", 0) >= BARE_RIM \
                and m.get("line2", 1) < LINE2:
            found.append(("thin_line", f"thin outline: {pct(m['line2'])}% of dark lines are 2 px or thicker "
                                       f"(the square is 48 to 68%, limit {pct(LINE2)}%); double the shadow-side line"))
    if m.get("shades", 0) > MAX_SHADES and not merch:
        found.append(("shades", f"{m['shades']} shades per colour family (limit {MAX_SHADES}): blended, "
                                "not clustered"))
    return found


def pct(x: float) -> int:
    return round(x * 100)
