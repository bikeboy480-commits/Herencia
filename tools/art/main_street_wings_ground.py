"""Lay the main street wing ground from the painted main street ground (no new painting).

python tools/art/main_street_wings_ground.py OUT.png [--seed=N]

The painted 688 px ground is kept as art/painted/main_street/sources/ground_688.png.
Main street's ground runs in straight horizontal bands (sidewalks, cobble streets, lots, river). Each wing band is
grown outward from the painted edge by image quilting: chunks of the same band, taken from clean parts of the
painted ground, joined with a minimum-error vertical cut so no seam or repeat lines up. Rows 0-32 come from the
square canvas (locked). Output 1200 x 1088. The old section at x 256..944 is unchanged except where the join cut runs
through its outer OV columns (ground pixels only).
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
W, H, WING, OW = 1200, 1088, 256, 688
SEED = int(next((a.split('=')[1] for a in sys.argv if a.startswith('--seed=')), 7))
OV = 20                                    # overlap px at each join
# (y0, y1, west source x ranges, east source x ranges): ranges avoid one-off features (drain grate, stepping
# stones, sandbar, bridge) so they never repeat
WS, ES = [(0, 262)], [(426, 688)]
BANDS = [
    (32, 114, WS, ES), (114, 141, WS, ES), (141, 253, WS, ES), (253, 322, WS, ES),
    (322, 355, WS, [(426, 620), (650, 688)]), (355, 380, WS, ES), (380, 489, WS, ES), (489, 540, WS, ES),
    (540, 573, WS, ES), (573, 597, WS, ES), (597, 690, WS, ES), (690, 718, WS, ES), (718, 766, WS, ES),
    (766, 780, [(0, 262)], [(426, 688)]), (780, 822, [(0, 262)], [(426, 688)]),
    (822, 905, [(185, 262), (426, 688)], [(426, 688)]),
    (905, 960, [(0, 262)], [(426, 448), (662, 688), (0, 262)]),
    (960, 1056, [(0, 270)], [(420, 688)]),
    (1056, 1088, [(0, 32), (248, 284)], [(408, 438), (612, 688)]),   # arrival's top rows: skip its roofs
]


def min_cut(a, b):
    """a, b: (h, ov, 3) overlap of left and right piece. Returns per-row column where b starts."""
    e = ((a - b) ** 2).sum(2).astype(np.float64)
    h, w = e.shape
    c = e.copy(); back = np.zeros((h, w), int)
    for y in range(1, h):
        for x in range(w):
            lo, hi = max(0, x - 1), min(w, x + 2)
            k = lo + int(np.argmin(c[y - 1, lo:hi])); back[y, x] = k; c[y, x] += c[y - 1, k]
    path = np.zeros(h, int); path[-1] = int(np.argmin(c[-1]))
    for y in range(h - 1, 0, -1):
        path[y - 1] = back[y, path[y]]
    return path


def grow(src, y0, y1, edge, ranges, n, rng, direction, OV=OV):
    """Grow n px of band rows y0..y1 away from `edge` (h, OV, 3, the painted edge columns)."""
    h = y1 - y0; out = edge.copy()
    ranges = [r for r in ranges if r[1] - r[0] >= OV + 24] or [r for r in ranges if r[1] - r[0] > OV + 4]                       # built left-to-right in 'away' order
    while out.shape[1] < n + OV:
        best = None
        for _ in range(150):                              # pick the candidate chunk that matches the overlap best
            a, b = ranges[rng.integers(len(ranges))]
            cw = min(int(rng.integers(max(56, OV + 24), 112)), b - a)
            x = int(rng.integers(a, b - cw + 1))
            ch = src[y0:y1, x:x + cw]
            if direction < 0:
                ch = ch[:, ::-1]                         # build west wing in mirrored order, flip back at the end
            err = ((out[:, -OV:] - ch[:, :OV]) ** 2).sum()
            if best is None or err < best[0]:
                best = (err, ch)
        ch = best[1]
        cut = min_cut(out[:, -OV:], ch[:, :OV])
        ov = out[:, -OV:].copy()
        for y in range(h):
            ov[y, cut[y]:] = ch[y, cut[y]:OV]
        out = np.concatenate([out[:, :-OV], ov, ch[:, OV:]], 1)
    return out[:, :OV + n]                              # keeps the cut through the painted edge columns


def main():
    g = np.asarray(Image.open(REPO / 'art/painted/main_street/sources/ground_688.png').convert('RGB')).astype(np.int32)
    sq = np.asarray(Image.open(REPO / 'art/painted/square/ground.png').convert('RGB')).astype(np.int32)
    rng = np.random.default_rng(SEED)
    out = np.zeros((H, W, 3), np.int32)
    out[:, WING:WING + OW] = g
    out[0:32] = sq[1056:1088, 400:1600]
    flip = g[:, ::-1]                                     # west wing: grow from the mirrored left edge
    for (y0, y1, wr, er) in BANDS:
        # east: continue from the painted right edge columns
        ov = 44 if 822 <= y0 < 960 else OV              # water: wider overlap so the cut can wander round tone shifts
        out[y0:y1, WING + OW - ov:] = grow(g, y0, y1, g[y0:y1, OW - ov:OW], er, WING, rng, +1, ov)
        # west: work in the mirrored image so 'away' is +x, chunks are mirrored back so nothing appears flipped
        wr_f = [(OW - b, OW - a) for a, b in wr]
        west = grow(flip, y0, y1, flip[y0:y1, OW - ov:OW], wr_f, WING, rng, +1, ov)
        out[y0:y1, :WING + ov] = west[:, ::-1]
    Image.fromarray(out.astype(np.uint8)).save(sys.argv[1])
    print('ok', sys.argv[1])


if __name__ == '__main__':
    main()
