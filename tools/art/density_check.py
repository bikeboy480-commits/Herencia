"""Pixel density check: finds art drawn in 2x2 (or larger) blocks, a scaled asset (mixels). T-38.

    python tools/art/density_check.py image.png [more.png | folder ...] [--out overlay.png]

Small images (props, sprite sheets, facade parts) are judged whole. Paintings (wider or taller than 400 px) are
judged in 32 px windows, so one scaled part pasted into a 1x painting is found and boxed. Flat images with too
few colour changes are reported as "too flat to judge". Same code as the validator (E_PROP_DENSITY,
E_SPRITE_DENSITY, W_PAINTED_DENSITY). Exit code 1 when any image is scaled. Prints sizes and boxes only.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "validator"))

from herencia_validator import density  # noqa: E402

PAINTING = 400


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--out", help="with one painting: write it at 2x with scaled boxes drawn")
    args = ap.parse_args(argv)
    files = []
    for p in map(Path, args.paths):
        files += sorted(p.rglob("*.png")) if p.is_dir() else [p]
    bad = 0
    for f in files:
        img = Image.open(f).convert("RGBA")
        if max(img.size) > PAINTING:
            regions = density.merge_boxes(density.scaled_windows(img))
            for box, k, n in regions:
                print(f"W_PAINTED_DENSITY {f}: box {box[0]},{box[1]}-{box[2]},{box[3]} drawn in {k[0]}x{k[1]} blocks")
            bad += bool(regions)
            if args.out and len(files) == 1:
                big = img.resize((img.width * 2, img.height * 2), Image.NEAREST)
                d = ImageDraw.Draw(big)
                for box, k, _ in regions:
                    d.rectangle([c * 2 for c in box], outline=(255, 40, 40, 255), width=2)
                big.save(args.out)
        else:
            k = density.block_scale(img, img.getchannel("A").getbbox())
            if k is None:
                print(f"{f}: too flat to judge")
            elif density.scaled(k):
                print(f"E_DENSITY {f}: drawn in {k[0]}x{k[1]} blocks (scaled up)")
                bad += 1
    print(f"{len(files)} images, {bad} with scaled art")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
