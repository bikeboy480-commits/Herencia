"""Seam check for screen previews before they become painted data (docs/ART_STANDARDS.md section 3).

Screens named c<col>r<row>.png sit on a grid with a fixed step (default 656x352, i.e. 688x384 screens with
32 px overlaps). Every pair of neighbouring screens must be pixel identical where they overlap; that holds
by construction when all screens are crops of one section canvas.

    python tools/art/seam_check.py path/to/screens/          # all c*r*.png in the folder
    python tools/art/seam_check.py --step 656 352 a/c2r1.png a/c3r1.png

Exit code 1 when any overlap differs. Prints names, counts and section pixel boxes only.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image

NAME = re.compile(r"c(\d+)r(\d+)")


def load(paths):
    screens = {}
    for p in paths:
        p = Path(p)
        files = sorted(p.glob("c*r*.png")) if p.is_dir() else [p]
        for f in files:
            m = NAME.fullmatch(f.stem) or NAME.search(f.stem)
            if m:
                screens[(int(m[1]), int(m[2]))] = (f.name, np.asarray(Image.open(f).convert("RGBA")))
    return screens


def check(screens, step):
    sx, sy = step
    bad = 0
    keys = sorted(screens)
    for i, a in enumerate(keys):
        for b in keys[i + 1:]:
            if abs(a[0] - b[0]) > 1 or abs(a[1] - b[1]) > 1:
                continue
            na, ia = screens[a]
            nb, ib = screens[b]
            ax, ay, bx, by = a[0] * sx, a[1] * sy, b[0] * sx, b[1] * sy
            x0, y0 = max(ax, bx), max(ay, by)
            x1, y1 = min(ax + ia.shape[1], bx + ib.shape[1]), min(ay + ia.shape[0], by + ib.shape[0])
            if x1 <= x0 or y1 <= y0:
                continue
            pa = ia[y0 - ay:y1 - ay, x0 - ax:x1 - ax]
            pb = ib[y0 - by:y1 - by, x0 - bx:x1 - bx]
            diff = (pa != pb).any(axis=2) & ~((pa[..., 3] == 0) & (pb[..., 3] == 0))
            n = int(diff.sum())
            if n:
                ys, xs = np.nonzero(diff)
                bad += 1
                print(f"SEAM {na} | {nb}: {n} px differ, box {x0 + xs.min()},{y0 + ys.min()}-"
                      f"{x0 + xs.max()},{y0 + ys.max()}")
            else:
                print(f"ok   {na} | {nb}")
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--step", nargs=2, type=int, default=(656, 352), metavar=("X", "Y"))
    args = ap.parse_args(argv)
    screens = load(args.paths)
    if len(screens) < 2:
        print("need at least two screens named c<col>r<row>.png")
        return 2
    return 1 if check(screens, args.step) else 0


if __name__ == "__main__":
    sys.exit(main())
