"""Shared pieces of the two hillside homes guides (hillside_lower_blender.py, hillside_upper_blender.py)."""
import numpy as np

from guide_kit import COL, HOUSE, RAW

BLUE = (44, 104, 186)
PAVED, WORN, DIRT = np.array((176, 170, 158.)), np.array((186, 172, 144.)), np.array((182, 150, 108.))


def street_h(Y):
    return 7.951 + 0.09789 * np.asarray(Y, float)        # main street's slope, same as riverside west


def samples(pts, n=30):
    """Way points (X, Y, h or None = street slope, width) to a smooth centre line."""
    P = np.array([(p[0], p[1], p[2] if p[2] is not None else float(street_h(p[1])), p[3]) for p in pts], float)
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(1, len(Q) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            a, b, c, d = Q[i - 1:i + 3]
            q = 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
            q[2:] = b[2:] + (c[2:] - b[2:]) * t
            out.append(q)
    return np.array(out + [P[-1]])


def on_way(X, Y, line, grow=0.0):
    """Mask of the points on a way, and the way's height at its nearest sample."""
    X = np.asarray(X, float); Y = np.asarray(Y, float)
    best = np.full(X.shape, 1e9); h = np.zeros(X.shape); w = np.zeros(X.shape)
    for q in line:
        d = np.hypot(X - q[0], Y - q[1]); m = d < best
        best[m] = d[m]; h[m] = q[2]; w[m] = q[3]
    return best <= w / 2 + grow, h


def way_colour(X):
    """Fade, not stop: paving > worn > dirt going west."""
    f = np.clip((-np.asarray(X, float) - 14) / 26, 0, 1)[:, None]
    return np.where(f < 0.5, PAVED * (1 - 2 * f) + WORN * 2 * f, WORN * (2 - 2 * f) + DIRT * (2 * f - 1))


def fade(i, x):
    f = float(np.clip((-x - 14) / 34, 0, 1)) * 0.8
    return tuple(np.array(HOUSE[i % 10], float) * (1 - f) + np.array(RAW[i % 4], float) * f)


def steps(S, spec, rail=None, sink=-3.2):
    """A flight that climbs away from the camera. spec: X0, X1, top Y, foot Y, top h, foot h, risers."""
    x0, x1, yt, yf, ht, hf, n = spec
    for k in range(n):
        S.box(COL['step'] if k % 2 else (210, 198, 180), x0, x1, yt - (yt - yf) * (k + 1) / n, yt, sink, ht - (ht - hf) * (k + 1) / n)
    for x in (x0 - 0.16, x1 + 0.16):
        for k in range(n // 2):                                             # stepped side walls
            t0, t1 = k * 2 / n, (k + 1) * 2 / n
            top = ht - (ht - hf) * t0 + 0.25
            S.box(COL['stone'], x - 0.15, x + 0.15, yt - (yt - yf) * t1, yt - (yt - yf) * t0, sink, top)
            if rail:
                y = yt - (yt - yf) * t0 - 0.1
                S.box(rail, x - 0.05, x + 0.05, y - 0.05, y + 0.05, top, top + 0.85)
                S.add(rail, [(x + dx, yt - (yt - yf) * t, ht - (ht - hf) * t + 1.05 + dz) for t in (t0, t1) for dx in (-0.06, 0.06) for dz in (0, 0.12)],
                      [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]])


def lamp(S, x, y, h):
    S.cyl(COL['iron'], (x, y), 0.07, h, h + 3.6, 6); S.box(COL['iron'], x - 0.5, x, y - 0.04, y + 0.04, h + 3.5, h + 3.6)
    S.box((250, 226, 150), x - 0.65, x - 0.35, y - 0.12, y + 0.12, h + 3.3, h + 3.5)


def house(S, foot, name, x0, x1, yf, dep, h, hgt, col, roof, door_u=None, shop=False, tinaco=True):
    """A guide house facing the camera; adds its footprint to foot for the walk check."""
    S.house(((x0 + x1) / 2, yf), (0, -1), x1 - x0, dep, h, hgt, col, roof, shop=shop, door_u=door_u, sink=3)
    top = h + hgt
    foot.append(dict(name=name, x=[x0, x1], y=[yf, yf + dep], h=h, top=top + (0.7 if roof == 'flat' else 1.3)))
    if roof == 'flat' and tinaco:
        S.cyl((36, 36, 40), (x1 - 1.0, yf + dep - 1.1), 0.55, top + 0.2, top + 1.5)
        S.box((236, 236, 240), x0 + 0.5, x1 - 2.0, yf + dep * 0.55, yf + dep * 0.55 + 0.05, top + 0.7, top + 1.5)
    S.mark(name, (x0 + x1) / 2, yf, top)
