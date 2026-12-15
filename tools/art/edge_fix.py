"""Edge fix pilot (T-41): bring one standalone prop to the square's edge style. Never edits in place.

    python tools/art/edge_fix.py in.png out.png [--palette docs/painted/village-palette.json] [--diff diff.png]
                                 [--ring] [--bare] [--soft]

Only rim and in-between pixels change; the changed-pixel diff (red = changed) shows exactly which. The fixes,
from docs/ART_STANDARDS.md section 9:
  --ring  closed dark outline: rim pixels facing up or left (the lit side) that are near-black become the
          darkest shade of the touching colour's own palette ramp (two steps down). Shadow side, base and
          crevices keep the ink. Dark materials (iron, the ink ramp) keep their outline.
  --bare  no outline: rim pixels facing down or right become the touching colour's darkest ramp shade,
          and the bottom row becomes ink (contact with the ground).
  --soft  in-between colours on a hard step snap to the nearer end, then every pixel snaps to the palette.
  --speckle    single specks inside the object take their most common neighbour colour (clusters, not noise).
  --thin-line  the shadow-side outline gets a second, inner line (#2b2433), 2 px like the square's pots.
With no flag, the problems edge_check finds are fixed. Approved fixes only run in batches after Matt's go
(D-061 gates); this tool is for the one-asset pilot and its review sheet.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "validator"))

from herencia_validator import edges  # noqa: E402

INNER_DARK = 35   # a touching colour this bright or more is the object's own colour, not its outline
PALETTE = ROOT / "docs" / "painted" / "village-palette.json"


def _hex(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def load_ramps(path):
    d = json.loads(Path(path).read_text())
    ramps = [[_hex(c) for c in r["colors"]] for r in d.get("ramps", [])]
    colors = np.array([_hex(c) for c in d["colors"]])
    return ramps, colors


def ramp_of(c, ramps):
    """(ramp, index) of the palette ramp colour nearest to c."""
    best = None
    for r in ramps:
        for i, rc in enumerate(r):
            d = sum(abs(int(a) - b) for a, b in zip(c, rc))
            if best is None or d < best[0]:
                best = (d, r, i)
    return best[1], best[2]


def _lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def _inward(rgb, op, y, x, dy, dx, reach=3):
    """First opaque, not-dark colour stepping inward from (y, x) along (dy, dx)."""
    h, w = op.shape
    for k in range(1, reach + 1):
        yy, xx = y + dy * k, x + dx * k
        if not (0 <= yy < h and 0 <= xx < w) or not op[yy, xx]:
            return None
        c = rgb[yy, xx]
        if _lum(c) >= INNER_DARK:
            return c
    return None


def despeckle(rgb, op):
    """Single specks (inside pixels unlike all 4 neighbours) take the most common neighbour colour."""
    h, w = op.shape
    out = rgb.copy()
    for y in range(2, h - 2):
        for x in range(2, w - 2):
            if not op[y - 2:y + 3, x - 2:x + 3].all():
                continue
            c = tuple(rgb[y, x])
            nb = [tuple(rgb[y + dy, x + dx]) for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0))]
            if c in nb:
                continue
            counts = {}
            for n in nb + [tuple(rgb[y + dy, x + dx]) for dy, dx in ((1, 1), (1, -1), (-1, 1), (-1, -1))]:
                counts[n] = counts.get(n, 0) + 1
            out[y, x] = max(counts, key=lambda k: (counts[k], -abs(_lum(k) - _lum(c))))
    return out


def thicken(rgb, op, ramps):
    """Shadow-side outline (facing down or right) gets a second line inside it in the shadow ramp's second
    shade (#2b2433 in the village), so the line is 2 px like the square's painted pots."""
    h, w = op.shape
    out = rgb.copy()
    pad = np.pad(op, 1)
    down, right = pad[2:, 1:-1], pad[1:-1, 2:]
    for y in range(h):
        for x in range(w):
            if not op[y, x] or _lum(rgb[y, x]) >= edges.DARK:
                continue
            for face, dy, dx in ((not down[y, x], -1, 0), (not right[y, x], 0, -1)):
                if not face:
                    continue
                yy, xx = y + dy, x + dx
                if 0 <= yy < h and 0 <= xx < w and op[yy, xx] and _lum(rgb[yy, xx]) >= INNER_DARK:
                    out[yy, xx] = ramps[0][1]     # the square's second outline shade, #2b2433
    return out


def fix(img, ramps, palette, ring=True, bare=True, soft=True, speckle=True, thin_line=True):
    a = np.asarray(img.convert("RGBA")).copy()
    rgb, op = a[..., :3].astype(int), a[..., 3] >= 128
    h, w = op.shape
    out = rgb.copy()

    if soft:
        lum = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
        for y in range(h):
            for x in range(w):
                if not op[y, x]:
                    continue
                for dy, dx in ((0, 1), (1, 0)):
                    y0, x0, y1, x1 = y - dy, x - dx, y + dy, x + dx
                    if not (0 <= y0 and 0 <= x0 and y1 < h and x1 < w and op[y0, x0] and op[y1, x1]):
                        continue
                    lo, hi = sorted((lum[y0, x0], lum[y1, x1]))
                    if hi - lo >= edges.STEP and lo + edges.MID < lum[y, x] < hi - edges.MID:
                        near = (y0, x0) if abs(lum[y, x] - lum[y0, x0]) < abs(lum[y, x] - lum[y1, x1]) else (y1, x1)
                        out[y, x] = rgb[near]
                        break
        # snap to the palette
        d = np.abs(out[..., None, :] - palette[None, None]).sum(-1)
        out = np.where(op[..., None], palette[d.argmin(-1)], out)
        rgb = out.copy()

    if speckle:
        out = despeckle(rgb, op)
        rgb = out.copy()

    up = np.pad(op, 1)[:-2, 1:-1]
    down = np.pad(op, 1)[2:, 1:-1]
    left = np.pad(op, 1)[1:-1, :-2]
    right = np.pad(op, 1)[1:-1, 2:]
    for y in range(h):
        for x in range(w):
            if not op[y, x]:
                continue
            c = rgb[y, x]
            dark = _lum(c) < edges.DARK
            # sun from the upper left: a rim pixel facing up is lit, one facing left is lit unless it also faces
            # down (the underside of a curve); everything else on the rim is the shadow side
            lit = (not up[y, x]) or ((not left[y, x]) and down[y, x])
            shade = (not op[y, x]) or not lit and ((not down[y, x]) or (not right[y, x]) or (not left[y, x]))
            if ring and dark and lit:
                src = _inward(rgb, op, y, x, 1 if not up[y, x] else 0, 0 if not up[y, x] else 1)
                if src is None:
                    continue
                r, i = ramp_of(src, ramps)
                if r is not ramps[0] and _lum(r[0]) > _lum(c):   # the ink ramp and dark iron keep the ink
                    out[y, x] = r[max(0, i - 2)]
            elif bare and not dark and shade:
                if not op[y + 1:, x].any():
                    out[y, x] = edges.INK          # lowest pixel of the column: ground contact
                else:
                    r, _ = ramp_of(c, ramps)
                    out[y, x] = r[0]
    if thin_line:
        out = thicken(out, op, ramps)
    a[..., :3] = np.clip(out, 0, 255).astype(np.uint8)
    return Image.fromarray(a)


def diff_image(before, after, scale=3):
    b = np.asarray(before.convert("RGBA")).astype(int)
    f = np.asarray(after.convert("RGBA")).astype(int)
    changed = (np.abs(b - f).sum(-1) > 0)
    grey = (0.3 * b[..., 0] + 0.59 * b[..., 1] + 0.11 * b[..., 2]).astype(np.uint8)
    img = np.stack([grey, grey, grey, np.full_like(grey, 255)], -1)
    img[b[..., 3] < 128] = (40, 40, 48, 255)
    img[changed] = (230, 40, 40, 255)
    out = Image.fromarray(img.astype(np.uint8))
    return out.resize((out.width * scale, out.height * scale), Image.NEAREST), int(changed.sum())


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("src")
    ap.add_argument("dst")
    ap.add_argument("--palette", default=str(PALETTE))
    ap.add_argument("--diff")
    ap.add_argument("--ring", action="store_true")
    ap.add_argument("--bare", action="store_true")
    ap.add_argument("--soft", action="store_true")
    ap.add_argument("--speckle", action="store_true")
    ap.add_argument("--thin-line", action="store_true")
    args = ap.parse_args(argv)
    if Path(args.src).resolve() == Path(args.dst).resolve():
        ap.error("never edits in place: give a different output path")
    img = Image.open(args.src).convert("RGBA")
    ramps, palette = load_ramps(args.palette)
    flags = {"ring": args.ring, "bare": args.bare, "soft": args.soft, "speckle": args.speckle,
             "thin_line": args.thin_line}
    if not any(flags.values()):
        found = {k for k, _ in edges.problems(edges.measure(img), kind=Path(args.src).stem)}
        flags = {k: k in found for k in flags}
        flags["thin_line"] = flags["thin_line"] or flags["bare"] or flags["ring"]
    fixed = fix(img, ramps, palette, **flags)
    fixed.save(args.dst)
    before, after = edges.measure(img), edges.measure(fixed)
    print(f"{args.src}: fixes {','.join(k for k, v in flags.items() if v) or 'none'}")
    for k in ("rim_dark", "top_dark", "soft", "ramp", "speckle", "line2", "shades"):
        if k in before:
            print(f"  {k:9s} {before[k]:.2f} -> {after[k]:.2f}" if isinstance(before[k], float)
                  else f"  {k:9s} {before[k]} -> {after[k]}")
    print("  problems after:", [k for k, _ in edges.problems(after, kind=Path(args.src).stem)] or "none")
    if args.diff:
        d, n = diff_image(img, fixed)
        d.save(args.diff)
        print(f"  {n} pixels changed of {int((np.asarray(img)[..., 3] >= 128).sum())}; diff {args.diff}")


if __name__ == "__main__":
    main()
