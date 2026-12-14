"""Leftover pixels inside a scripted ground material (ART_STANDARDS section 3; Matt, 2026-12-13).

    python tools/art/material_check.py ground.png [--material sidewalk] [--box x0 y0 x1 y1 ...] [--out overlay.png]

A material (village sidewalk: 22x11 running bond) is laid by script, so inside it every pixel is one of the
material's colours. Specks of anything else are pixels of an older painting that a later patch left behind:
grey stone dots, a pale fringe under a wall base, drips, half a flag. Things that really stand on the
material (pots, lamps, poles, planters, steps, plants) are solid runs of 40 px or more, or green, and are not
reported.

The zone is every slab whose joint lines are at least half there (the stretches the script laid). Inside it, non-material pixels in
groups of 12 px or less (after the big solid runs are set aside) are debris, and so is any pixel of a colour
the material never uses but the old painting did (the pale fringe). Reported as W_MATERIAL_DEBRIS with a box
per cluster. Exit code 1 when any debris is found. Prints counts and coordinates only.

It is a review aid, not a validator check: walls, steps and roofs painted in the same pale colours as the
material can read as debris, so give the section's sidewalk bands with --box (the square:
--box 0 170 860 262 --box 860 208 1085 262 --box 1085 170 2000 262 --box 0 875 320 915 --box 0 1030 2000 1088).
"""
from __future__ import annotations

import argparse
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

MATERIALS = {
    # colours of the material, colours the old paintings used for the same surface (never in the material)
    "sidewalk": ([(241, 230, 210), (229, 220, 203), (196, 178, 159), (221, 205, 183)], [(255, 242, 200)]),
}
SOLID = 40      # a non-material run this big (after a 3x3 opening) is a thing standing on the material
SPECK = 12      # non-material groups this small inside the zone are leftovers
SURROUND = 0.7  # share of material in the 7x7 window around a speck: below it the speck is the material's edge
SLAB = {"sidewalk": (22, 11)}


def laid_cells(g, material="sidewalk"):
    """Pixels of the slabs (22x11 running bond, section coordinates) whose joint lines are at least half
    present: the stretches where the script laid the material."""
    h, w = g.shape[:2]
    sw, sh = SLAB[material]
    jnt = np.array(MATERIALS[material][0][2])
    yy, xx = np.mgrid[0:h, 0:w]
    row = yy // sh
    off = (row % 2) * (sw // 2)
    cell = row * ((w + sw) // sw + 1) + (xx + off) // sw
    joint = (((xx + off) % sw) == sw - 1) | ((yy % sh) == sh - 1)
    hit = (g == jnt).all(-1) & joint
    ids = np.arange(cell.max() + 1)
    share = nd.sum(hit, cell, ids) / np.maximum(nd.sum(joint, cell, ids), 1)
    return share[cell] >= 0.5


def debris(rgb: np.ndarray, material="sidewalk", region=None):
    """Boolean mask of leftover pixels."""
    cols, stale = MATERIALS[material]
    g = rgb[..., :3].astype(int)

    def any_of(cs):
        return (np.abs(g[..., None, :] - np.array(cs)[None, None]).sum(-1) == 0).any(-1)

    mat, old = any_of(cols), any_of(stale)
    zone = laid_cells(g, material)
    if region is not None:
        zone &= region
    non = ~(mat | old)
    opened = nd.binary_opening(non, np.ones((3, 3)))
    lab, n = nd.label(opened)
    solid = nd.binary_dilation(np.isin(lab, 1 + np.where(nd.sum(opened, lab, range(1, n + 1)) >= SOLID)[0]),
                               np.ones((3, 3))) & non
    green = (g[..., 1] > g[..., 0] + 20) & (g[..., 1] > g[..., 2])
    loose = zone & non & ~solid & ~green
    lab, n = nd.label(loose)
    small = np.isin(lab, 1 + np.where(nd.sum(loose, lab, range(1, n + 1)) <= SPECK)[0])
    # a speck sits inside the material; at the material's edge (curb, wall base, border) it is the edge
    inside = nd.uniform_filter((mat | old).astype(float), 7) >= SURROUND
    return (small & inside) | (zone & old & inside)


def clusters(mask, gap=6):
    lab, n = nd.label(nd.binary_dilation(mask, np.ones((gap, gap))))
    out = []
    for i, sl in enumerate(nd.find_objects(lab)):
        px = int((mask[sl] & (lab[sl] == i + 1)).sum())
        if px:
            out.append((sl[1].start, sl[0].start, sl[1].stop, sl[0].stop, px))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("image")
    ap.add_argument("--material", default="sidewalk", choices=sorted(MATERIALS))
    ap.add_argument("--box", nargs=4, type=int, action="append", metavar=("X0", "Y0", "X1", "Y1"),
                    help="only check inside these boxes (repeatable)")
    ap.add_argument("--out", help="write the image at 2x with debris boxes drawn")
    args = ap.parse_args(argv)
    img = Image.open(args.image).convert("RGB")
    rgb = np.asarray(img)
    region = None
    if args.box:
        region = np.zeros(rgb.shape[:2], bool)
        for x0, y0, x1, y1 in args.box:
            region[y0:y1, x0:x1] = True
    m = debris(rgb, args.material, region)
    found = clusters(m)
    for x0, y0, x1, y1, px in found:
        print(f"W_MATERIAL_DEBRIS box {x0},{y0}-{x1},{y1}: {px} px")
    print(f"{int(m.sum())} leftover px in {len(found)} clusters")
    if args.out:
        big = img.resize((img.width * 2, img.height * 2), Image.NEAREST)
        d = ImageDraw.Draw(big)
        for x0, y0, x1, y1, _ in found:
            d.rectangle((x0 * 2 - 2, y0 * 2 - 2, x1 * 2 + 1, y1 * 2 + 1), outline=(255, 0, 0))
        big.save(args.out)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
