"""Stone check (D-064, docs/ART_STANDARDS.md section 3): stone surfaces use the area's stone ramps.

    python tools/art/stone_check.py image.png --box x0,y0,x1,y1[:label] [--box ...]
                                    [--materials art/materials/village-stone.json]

Each box is a stone surface (road, sidewalk, kerb, deck, parapet, bank wall). Every pixel is matched to its
nearest palette ramp; a box whose pixels fall more than max_not_stone (15%) in the earth, wood or brick ramps
is a MISS: that stone was painted in dirt or wood colours and will read as a different stone beside its
neighbours. Prints ramp shares only. Exit code 1 on a miss. With no box, the anchor (the square's cobble
sample) is measured, as a reference.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
MATERIALS = ROOT / "art" / "materials" / "village-stone.json"


def _hex(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def load(path):
    m = json.loads(Path(path).read_text())
    pal = json.loads((ROOT / m["palette"]).read_text())
    colors, roles = [], []
    for r in pal["ramps"]:
        for c in r["colors"]:
            colors.append(_hex(c))
            roles.append(r["role"])
    return m, np.array(colors), roles


def shares(rgb, colors, roles):
    px = rgb.reshape(-1, 3).astype(int)
    idx = np.abs(px[:, None, :] - colors[None]).sum(-1).argmin(1)
    out = {}
    for i, n in zip(*np.unique(idx, return_counts=True)):
        out[roles[i]] = out.get(roles[i], 0) + int(n)
    total = len(px)
    return {k: v / total for k, v in sorted(out.items(), key=lambda kv: -kv[1])}


def judge(share, m):
    bad = sum(v for k, v in share.items() if any(k.startswith(n) for n in m["not_stone"]))
    return bad, bad > m["max_not_stone"]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("image", nargs="?")
    ap.add_argument("--box", action="append", default=[])
    ap.add_argument("--materials", default=str(MATERIALS))
    args = ap.parse_args(argv)
    m, colors, roles = load(args.materials)
    jobs = []
    if not args.image or not args.box:
        a = m["anchor"]
        jobs.append((ROOT / a["image"], a["box"], "anchor: square cobble"))
    if args.image:
        for b in args.box:
            box, _, label = b.partition(":")
            jobs.append((Path(args.image), [int(v) for v in box.split(",")], label or box))
    bad_any = False
    for path, (x0, y0, x1, y1), label in jobs:
        rgb = np.asarray(Image.open(path).convert("RGB"))[y0:y1, x0:x1]
        share = shares(rgb, colors, roles)
        bad, miss = judge(share, m)
        bad_any |= miss
        top = ", ".join(f"{k.split(' (')[0]} {round(v * 100)}%" for k, v in list(share.items())[:4])
        print(f"{'MISS' if miss else 'ok  '} {label}: not-stone ramps {round(bad * 100)}% "
              f"(limit {round(m['max_not_stone'] * 100)}%); {top}")
    return 1 if bad_any else 0


if __name__ == "__main__":
    sys.exit(main())
