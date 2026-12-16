"""Piece check: one building (or prop, lamp) = one clean PNG (docs/ART_STANDARDS.md, proposed rule "clean pieces").

    python tools/art/piece_check.py art/painted/main_street/pieces.json [--sheet out.png] [--scale 3]
    python tools/art/piece_check.py piece.png [piece2.png ...] [--sheet out.png]

A piece is a movable image that the builder (and the Placer) stands on the ground at its bottom centre. It must be
complete on its own, because it can be moved away from whatever it was painted next to:
- E_PIECE_SPLIT: more than one opaque blob (8-connected). A sliver of a neighbour, a loose speck or a second roof
  edge shows up here.
- E_PIECE_BORDER: opaque pixels on the image border. Pieces keep at least 1 px of clear margin, so an edge that was
  cut off by a box or a column split can't hide as "trimmed".
- E_PIECE_OPEN_EDGE: a straight run of at least RUN light pixels along the silhouette (same column or same row).
  Painted buildings end in their dark outline; a long light straight edge is a cut through a wall, or ground
  (sidewalk, shadow, grass) that came along with the building.
- E_PIECE_ALPHA: partial alpha (pieces are binary: 0 or 255).
Pieces of kind "yard" are ground patches, not standing things, and are skipped.

Exit code 1 on any E_. `--sheet` writes every piece on a checkerboard at `--scale` (default 3), failing pixels in red.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
RUN = 8          # longest allowed straight run of light silhouette pixels
LIGHT = 90       # mean RGB above this is "light" (outlines and contact darks sit well below)


def runs(mask: np.ndarray) -> np.ndarray:
    """Pixels that lie in a run of >= RUN set pixels along their column or their row."""
    out = np.zeros_like(mask)
    for axis in (0, 1):
        m = mask if axis == 0 else mask.T
        o = out if axis == 0 else out.T
        for i in range(m.shape[1]):
            col = m[:, i]
            start = None
            for j, v in enumerate(list(col) + [False]):
                if v and start is None:
                    start = j
                elif not v and start is not None:
                    if j - start >= RUN:
                        o[start:j, i] = True
                    start = None
    return out


def check(rgba: np.ndarray) -> tuple[list[str], np.ndarray]:
    from scipy import ndimage as nd
    a = rgba[..., 3]
    op = a > 0
    bad = np.zeros_like(op)
    codes = []
    lab, n = nd.label(op, structure=np.ones((3, 3)))
    if n > 1:
        sizes = np.bincount(lab.ravel())[1:]
        keep = int(np.argmax(sizes)) + 1
        bad |= op & (lab != keep)
        codes.append(f"E_PIECE_SPLIT {n} blobs (extra {int(sizes.sum() - sizes.max())} px)")
    edge = np.zeros_like(op)
    edge[0, :] = edge[-1, :] = edge[:, 0] = edge[:, -1] = True
    if (op & edge).any():
        bad |= op & edge
        codes.append(f"E_PIECE_BORDER {int((op & edge).sum())} px on the border")
    p = np.pad(op, 1)
    ring = op & ~(p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:])
    light = ring & (rgba[..., :3].astype(int).sum(2) / 3 > LIGHT)
    open_edge = runs(light)
    if open_edge.any():
        bad |= open_edge
        codes.append(f"E_PIECE_OPEN_EDGE {int(open_edge.sum())} px in straight light runs")
    part = (a > 0) & (a < 255)
    if part.any():
        bad |= part
        codes.append(f"E_PIECE_ALPHA {int(part.sum())} px partial alpha")
    return codes, bad


def checker(w: int, h: int, s: int) -> Image.Image:
    yy, xx = np.mgrid[0:h, 0:w]
    c = (((yy // 8) + (xx // 8)) % 2).astype(np.uint8)
    img = np.where(c[..., None] == 1, 205, 235).astype(np.uint8).repeat(3, 2)
    return Image.fromarray(img).resize((w * s, h * s), Image.NEAREST)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--sheet")
    ap.add_argument("--scale", type=int, default=3)
    args = ap.parse_args()
    items = []
    for inp in args.inputs:
        path = Path(inp)
        if path.suffix == ".json":
            for pc in json.loads(path.read_text(encoding="utf-8"))["pieces"]:
                if pc.get("kind") != "yard":
                    items.append((pc["id"], ROOT / pc["image"]))
        else:
            items.append((path.stem, path))
    failed = 0
    tiles = []
    for pid, img in items:
        rgba = np.array(Image.open(img).convert("RGBA"))
        codes, bad = check(rgba)
        failed += bool(codes)
        print(f"{pid}: {'ok' if not codes else '; '.join(codes)}")
        tiles.append((pid, rgba, bad, codes))
    if args.sheet:
        s = args.scale
        pad = 12 * s
        cols = 4
        rows = [tiles[i:i + cols] for i in range(0, len(tiles), cols)]
        W = max(sum(t[1].shape[1] * s + pad for t in r) for r in rows) + pad
        H = sum(max(t[1].shape[0] for t in r) * s + pad + 14 for r in rows) + pad
        sheet = Image.new("RGB", (W, H), (60, 60, 66))
        dr = ImageDraw.Draw(sheet)
        y = pad
        for r in rows:
            x = pad
            for pid, rgba, bad, codes in r:
                h, w = rgba.shape[:2]
                bg = checker(w, h, s)
                fg = Image.fromarray(rgba).resize((w * s, h * s), Image.NEAREST)
                bg.paste(fg, (0, 0), fg)
                if bad.any():
                    red = np.zeros((h, w, 4), np.uint8)
                    red[bad] = (255, 0, 0, 200)
                    rimg = Image.fromarray(red).resize((w * s, h * s), Image.NEAREST)
                    bg.paste(rimg, (0, 0), rimg)
                sheet.paste(bg, (x, y + 14))
                dr.text((x, y), f"{pid} {'OK' if not codes else 'FAIL'}", fill=(255, 255, 255) if not codes else (255, 120, 120))
                x += w * s + pad
            y += max(t[1].shape[0] for t in r) * s + pad + 14
        sheet.save(args.sheet)
    print(f"{len(items)} pieces, {failed} failing")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
