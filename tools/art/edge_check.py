"""Edge and shading check (T-41, D-063): measures images against the square's edge style.

    python tools/art/edge_check.py image.png [more.png | folder ...] [--painting] [--csv out.csv]

For props and rooms. Outdoor areas: tools/art/style_check.py (the riverside).

Same code as the validator (W_PROP_EDGE on painted props, W_PAINTED_EDGE on room paintings). Images with no
transparent pixels are judged as paintings (softness and shades only). Characters and creatures follow the
cast rules and are reported, not judged: pass them only to look. Exit code 1 when any image misses the
standard. Prints numbers and file names only.

Columns: rim_dark (share of the outer rim that is near-black), top_dark (same, lit top edge only), soft
(hard steps with an in-between colour), ramp (smooth 2-pixel ramps), speckle (single-pixel noise inside),
line2 (share of dark lines 2 px or thicker), shades (per colour family).
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "validator"))

from herencia_validator import edges  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--painting", action="store_true", help="judge every image as a painting")
    ap.add_argument("--layer", action="store_true", help="building rows, cut layers, facade parts: no 2 px line test")
    ap.add_argument("--csv", help="write all numbers to this file")
    args = ap.parse_args(argv)
    files = []
    for p in map(Path, args.paths):
        files += sorted(p.rglob("*.png")) if p.is_dir() else [p]
    rows, bad = [], 0
    for f in files:
        img = Image.open(f).convert("RGBA")
        painting = args.painting or not (np.asarray(img)[..., 3] < 128).any()
        m = edges.measure(img)
        found = edges.problems(m, painting=painting, kind=f.stem, layer=args.layer)
        bad += bool(found)
        rim = f"rim {m['rim_dark']:.2f} top {m['top_dark']:.2f} " if m.get("rim") else ""
        print(f"{'MISS' if found else 'ok  '} {f}: {rim}soft {m['soft']:.2f} ramp {m['ramp']:.2f} "
              f"speckle {m['speckle']:.2f} line2 {m['line2']:.2f} shades {m['shades']}"
              f"{' (painting)' if painting else ''}")
        for _, msg in found:
            print(f"     {msg}")
        rows.append({"file": str(f), "w": img.width, "h": img.height, "painting": painting,
                     **{k: (round(v, 3) if isinstance(v, float) else v) for k, v in m.items()},
                     "problems": " ".join(k for k, _ in found)})
    if args.csv and rows:
        with open(args.csv, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
            w.writeheader()
            w.writerows(rows)
    print(f"{len(files)} images, {bad} miss the edge standard")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
