"""People on painted ground (T-37, docs/ART_STANDARDS.md section 5).

People's feet are on walkable ground: never on a roof, a canopy or a wall, and never hidden behind a prop. The
walk outline already keeps routines on open ground; these helpers add the art side, so a person on a roof is
caught even when the walk outline is wrong there, and a person standing behind a stall or canopy is reported.

Shared by the validator (people in section data) and tools/art/people_check.py (people placed in previews).
Points and rects are in section pixels. A person's point is the bottom centre of their feet, like a prop's `at`.
Reports carry ids, counts and pixel coordinates only.
"""
from __future__ import annotations

import numpy as np

BODY = (24, 45)        # adult body box, width and height in px (docs/painted/scale-and-props.md)
WALL_SLACK = 2         # feet may overlap the bottom of a wall face by this much (standing against it)
HIDDEN_SHARE = 0.6     # a person whose body is this much covered by a prop drawn in front of them is hidden
REACH = 2              # feet this close to walkable ground count as on it (previews are placed by hand)


def rect_box(r):
    """(x0, y0, x1, y1) from {x, y, w, h} or [x0, y0, x1, y1]."""
    if isinstance(r, dict):
        return int(r["x"]), int(r["y"]), int(r["x"] + r["w"]), int(r["y"] + r["h"])
    x0, y0, x1, y1 = r
    return int(x0), int(y0), int(x1), int(y1)


def building_boxes(buildings, offset=(0, 0)):
    """[(box, building id, part)] for each wall face and roof of a building ledger, moved by offset.
    The wall face loses its bottom WALL_SLACK rows: a person standing against the wall base is fine."""
    ox, oy = offset
    out = []
    for b in buildings:
        for part in ("wall", "roof"):
            if part not in b:
                continue
            x0, y0, x1, y1 = rect_box(b[part])
            if part == "wall":
                y1 -= WALL_SLACK
            if x1 > x0 and y1 > y0:
                out.append(((x0 + ox, y0 + oy, x1 + ox, y1 + oy), b.get("id", "?"), part))
    return out


def on_building(pt, boxes):
    """(building id, part) of the first wall or roof the feet stand on, else None."""
    x, y = pt[0], pt[1]
    for (x0, y0, x1, y1), bid, part in boxes:
        if x0 <= x < x1 and y0 <= y < y1:
            return bid, part
    return None


def prop_art(img, at):
    """(opaque mask, x0, y0, base y) of a prop image placed with its art's bottom centre at `at`."""
    alpha = np.asarray(img.getchannel("A")) if hasattr(img, "getchannel") else img
    ys, xs = np.nonzero(alpha)
    if not len(ys):
        return None
    bx0, by0, bx1, by1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    mask = alpha[by0:by1, bx0:bx1] > 0
    aw = bx1 - bx0
    x0 = int(at[0]) - aw // 2
    return mask, x0, int(at[1]) - (by1 - by0), int(at[1])


def hidden_by(pt, arts, body=BODY, share=HIDDEN_SHARE):
    """(prop id, covered share) for the prop that hides the person most, when it reaches `share`.
    Only props drawn in front count: ground props sort by their base, so a prop is in front of a person
    whose feet are above (north of) its base. arts: [(prop id, (mask, x0, y0, base y))]."""
    x, y = int(pt[0]), int(pt[1])
    bw, bh = body
    px0, py0, px1, py1 = x - bw // 2, y - bh, x - bw // 2 + bw, y
    best = None
    for pid, art in arts:
        if art is None:
            continue
        mask, ax0, ay0, base = art
        if base <= y:
            continue   # the person is drawn in front of this prop
        mh, mw = mask.shape
        cx0, cy0 = max(px0, ax0), max(py0, ay0)
        cx1, cy1 = min(px1, ax0 + mw), min(py1, ay0 + mh)
        if cx1 <= cx0 or cy1 <= cy0:
            continue
        covered = int(mask[cy0 - ay0:cy1 - ay0, cx0 - ax0:cx1 - ax0].sum()) / (bw * bh)
        if covered >= share and (best is None or covered > best[1]):
            best = (pid, covered)
    return best


def off_walk(pt, walk, reach=REACH):
    """True when no walkable pixel lies within `reach` of the feet (or the feet are outside the mask)."""
    x, y = int(pt[0]), int(pt[1])
    h, w = walk.shape
    if not (0 <= x < w and 0 <= y < h):
        return True
    win = walk[max(0, y - reach):y + reach + 1, max(0, x - reach):x + reach + 1]
    return not bool(win.any())
