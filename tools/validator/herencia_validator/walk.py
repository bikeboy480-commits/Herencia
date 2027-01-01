"""Walk path checks for painted sections (docs/painted/walk-paths.md).

A section is looked at the way the game walks it (square_screen.gd keep_out): feet are one point, they step up to 2 px
a frame, land on the nearest open pixel when a step leaves the outline, and are pushed out of solids sideways. Used by
the validator (every section, every run) and by tools/art/walk_audit.py, which draws the same findings on the art.

Findings carry a check name, a section pixel box and counts, never text from the content.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import breadth_first_order

STEP = 2                # px a frame at walking speed
PERSON = (24, 14)       # the room a person takes on the ground
BODY = (16, 42)         # the drawn body above the feet
PINCH = 10              # an opening narrower than this is hard to steer through on the phone
MIN_AREA = 80           # px of ground worth reporting
MIN_SIDE = 900          # px of ground beyond a pinch worth reporting
MIN_HIDDEN = 700        # px of ground where the player is lost from sight worth reporting
EXIT_WIDTH = 12         # px of an exit the feet can reach
STAIR_WIDTH = 16        # px of open ground at each end of a flight
FOOT = 5                # the bottom rows of a wall, post or stall: its footprint
NEAR = 24               # the game looks this far for open ground
OUTLINE_CHECKS = ("island", "trap", "pinch", "exit", "solid_push")          # need the data only
ART_CHECKS = ("stairs", "solid_empty", "through", "roof", "water")         # need the pictures too
LOOK_CHECKS = ("hidden",)               # shown on the sheets, never a validator warning
ACCEPT_REACH = 16       # an accepted finding may drift this far (px) before it counts as new


@dataclass
class Finding:
    check: str
    box: tuple          # x0, y0, x1, y1 in section pixels
    n: int              # pixels concerned
    name: str = ""      # id of the exit, flight or prop
    mask: np.ndarray | None = field(default=None, repr=False)

    @property
    def at(self):
        return ((self.box[0] + self.box[2]) // 2, (self.box[1] + self.box[3]) // 2)


@dataclass
class Piece:
    """Something standing on the ground: a cutout or a placed prop, as an art mask in section pixels."""
    name: str
    x: int
    y: int
    alpha: np.ndarray
    base: int
    kind: str
    fade: bool = False


class Section:
    """One section's walk data in section pixels. `load(pack_file)` returns an RGBA image, or None."""

    def __init__(self, screens, props, load):
        self.screens = screens
        self.indoors = any("interior" in s.get("tags", []) or "test_only" in s.get("tags", []) for s in screens)
        self.w = max(s["origin"][0] + s["size"][0] for s in screens)
        self.h = max(s["origin"][1] + s["size"][1] for s in screens)
        ground, stairs = Image.new("1", (self.w, self.h)), {}
        draw = ImageDraw.Draw(ground)
        self.solid_rects, self.exits, self.spawns, self.pieces = [], [], [], []
        self.rgb = np.zeros((self.h, self.w, 3), dtype=np.uint8)
        self.complete = True
        for s in screens:
            ox, oy = s["origin"]
            for poly in s["ground"]:
                draw.polygon([(x + ox, y + oy) for x, y in poly], fill=1)
            for r in s.get("solids", []):
                self.solid_rects.append((ox + r["x"], oy + r["y"], ox + r["x"] + r["w"], oy + r["y"] + r["h"]))
            for sp in s.get("spots", []):
                if sp.get("solid"):
                    x, y = ox + sp["at"][0], oy + sp["at"][1]
                    self.solid_rects.append((x - 12, y - 7, x + 12, y + 7))
            for e in s.get("exits", []):
                r = e["rect"]
                self.exits.append((e["id"], (ox + r["x"], oy + r["y"], ox + r["x"] + r["w"], oy + r["y"] + r["h"])))
            self.spawns += [(sp["id"], (ox + sp["at"][0], oy + sp["at"][1])) for sp in s.get("spawns", [])]
            for st in s.get("stairs", []):
                stairs[st["id"]] = (st.get("rises", "up"), self._flight(st, ox, oy, load))
            img = load(s["image"])
            if img is None or img.size != tuple(s["size"]):
                self.complete = False
                continue
            self.rgb[oy:oy + img.height, ox:ox + img.width] = np.asarray(img.convert("RGB"))
            for i, c in enumerate(s.get("cutouts", [])):
                if c.get("night") or c.get("while_closed"):
                    continue
                # a piece cut off by the screen's lower edge goes on in the next screen: its foot is there
                cut = c["base_y"] >= s["size"][1] - 1 and oy + s["size"][1] < self.h
                self._piece(load(c["image"]), f"cutout {i}", ox, oy, oy + c["base_y"], "part" if cut else "cutout",
                            c.get("fade_behind", False))
        for p in props:
            if p.get("layer", "ground") != "ground":
                continue
            img = load(p["image"])
            box = img.getchannel("A").getbbox() if img is not None else None
            if box is None:
                self.complete = False
                continue
            art = img.crop(box)
            if p.get("flip"):
                art = art.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
            x, y = p["at"]
            self._piece(art, p["id"], x - art.width // 2, y - art.height, y, "prop")
        self.ground = np.array(ground, dtype=bool)
        self.solid = np.zeros_like(self.ground)
        for x0, y0, x1, y1 in self.solid_rects:
            self.solid[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = True
        self.open = self.ground & ~self.solid
        self.stairs = stairs
        self._reach()

    def _flight(self, st, ox, oy, load):
        im = Image.new("1", (self.w, self.h))
        if "area" in st:
            ImageDraw.Draw(im).polygon([(x + ox, y + oy) for x, y in st["area"]], fill=1)
        m = np.array(im, dtype=bool)
        if "mask" in st:
            img = load(st["mask"])
            if img is None:
                self.complete = False
            else:
                a = np.asarray(img.getchannel("A")) > 0
                h, w = min(a.shape[0], self.h - oy), min(a.shape[1], self.w - ox)
                m[oy:oy + h, ox:ox + w] |= a[:h, :w]
        return m

    def _piece(self, img, name, x, y, base, kind, fade=False):
        if img is None:
            self.complete = False
            return
        box = img.getchannel("A").getbbox()
        if box is None:
            return
        a = np.asarray(img.getchannel("A").crop(box)) > 127
        x, y = x + box[0], y + box[1]
        # clip to the section
        x0, y0 = max(0, x), max(0, y)
        a = a[y0 - y:max(0, self.h - y), x0 - x:max(0, self.w - x)]
        if a.size:
            self.pieces.append(Piece(name, x0, y0, a, base, kind, fade))

    # ------------------------------------------------------------------ moving as the game does
    def _reach(self):
        """`reached`: ground the player can get to from the section's first spawn. `back`: ground they can get back
        from. A place that is reached but not `back` is a trap."""
        h, w = self.h, self.w
        self.reached = np.zeros((h, w), dtype=bool)
        self.back = np.zeros((h, w), dtype=bool)
        start = next((at for _, at in self.spawns if self._is_open(at)), None)
        if start is None:
            return
        # where a step that leaves the outline lands
        dist, (iy, ix) = ndimage.distance_transform_edt(~self.ground, return_indices=True)
        land = np.arange(h * w, dtype=np.int64).reshape(h, w)
        off = ~self.ground
        land[off] = (iy[off].astype(np.int64) * w + ix[off])
        land[dist > NEAR] = -1
        flat = land.ravel()
        # solids push sideways, in list order, each once (the game's loop)
        push = np.arange(h * w, dtype=np.int64).reshape(h, w)
        order = np.zeros((h, w), dtype=np.int64)   # first solid that holds the pixel, 1-based
        for k in range(len(self.solid_rects), 0, -1):
            x0, y0, x1, y1 = self.solid_rects[k - 1]
            order[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = k
        for y, x in zip(*np.nonzero(self.solid & ndimage.binary_dilation(self.open, iterations=2 * STEP))):
            px, py = float(x) + 0.5, float(y) + 0.5
            for r in self.solid_rects[order[y, x] - 1:]:
                px, py = push_out(px, py, r, self.solid_rects, self.ground)
            qx, qy = math.floor(px), math.floor(py)
            push[y, x] = qy * w + qx if 0 <= qx < w and 0 <= qy < h else -1
        pushed = push.ravel()
        ys, xs = np.nonzero(self.open)
        src = ys.astype(np.int64) * w + xs
        rows, cols = [], []
        # a diagonal step is 1.4 px each way: 1 and 2 in turn
        moves = [(STEP, 0), (-STEP, 0), (0, STEP), (0, -STEP), (1, 0), (-1, 0), (0, 1), (0, -1)] + \
                [(a * i, b * j) for a in (1, -1) for b in (1, -1) for i, j in ((1, 1), (2, 2))]
        openf = self.open.ravel()
        for dx, dy in moves:
            tx, ty = np.clip(xs + dx, 0, w - 1), np.clip(ys + dy, 0, h - 1)
            t = flat[ty.astype(np.int64) * w + tx]
            ok = t >= 0
            t = np.where(ok, pushed[np.where(ok, t, 0)], -1)
            ok &= t >= 0
            t2 = np.where(ok, t, 0)
            ok &= openf[t2]
            rows.append(src[ok])
            cols.append(t2[ok])
        r, c = np.concatenate(rows), np.concatenate(cols)
        g = csr_matrix((np.ones(len(r), dtype=np.int8), (r, c)), shape=(h * w, h * w))
        s = start[1] * w + start[0]
        self.reached.ravel()[breadth_first_order(g, s, return_predecessors=False)] = True
        self.back.ravel()[breadth_first_order(g.T.tocsr(), s, return_predecessors=False)] = True

    def _is_open(self, p):
        x, y = p
        return 0 <= x < self.w and 0 <= y < self.h and bool(self.open[y, x])

    # ------------------------------------------------------------------ findings
    def findings(self, checks=None):
        """Every finding of `checks` (by default all the validator's checks the loaded pictures allow)."""
        if checks is None:
            checks = OUTLINE_CHECKS + (ART_CHECKS if self.complete else ())
        out = []
        for name in checks:
            out += getattr(self, "find_" + name)()
        return out

    def _blobs(self, mask, check, least, join=0, name=""):
        """One finding per connected patch of `mask` with at least `least` px (patches `join` px apart count as one)."""
        if not mask.any():
            return []
        grown = ndimage.binary_dilation(mask, iterations=join) if join else mask
        lab, n = ndimage.label(grown, structure=np.ones((3, 3)))
        lab[~mask] = 0
        out = []
        for i, sl in enumerate(ndimage.find_objects(lab, n), 1):
            if sl is None:
                continue
            m = lab[sl] == i
            if int(m.sum()) >= least:
                out.append(Finding(check, (sl[1].start, sl[0].start, sl[1].stop, sl[0].stop), int(m.sum()), name, m))
        return out

    def find_island(self):
        return self._blobs(self.open & ~self.reached, "island", MIN_AREA) if self.reached.any() else []

    def find_trap(self):
        return self._blobs(self.reached & ~self.back, "trap", 1, join=2)

    def find_pinch(self):
        """Ground joined to the rest only through an opening narrower than PINCH."""
        r = (PINCH - 1) // 2
        yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
        disc = xx * xx + yy * yy <= r * r
        # the section edge is not a wall: ground runs on past it
        core = ndimage.binary_erosion(self.reached, structure=disc, border_value=1)
        lab, n = ndimage.label(core, structure=np.ones((3, 3)))
        if n < 2:
            return []
        # each part grows back over the ground it lost to the erosion
        idx = ndimage.distance_transform_edt(lab == 0, return_distances=False, return_indices=True)
        part = np.where(self.reached, lab[tuple(idx)], 0)
        size = np.bincount(part.ravel(), minlength=n + 1)
        size[0] = 0
        main = int(size.argmax())
        out = []
        for i in range(1, n + 1):
            if i == main or size[i] < MIN_SIDE:
                continue
            m = part == i
            neck = m & ndimage.binary_dilation((part > 0) & ~m, structure=np.ones((3, 3)))
            ys, xs = np.nonzero(neck if neck.any() else m)
            out.append(Finding("pinch", (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1),
                               int(size[i])))
        return out

    def find_exit(self):
        out = []
        for name, (x0, y0, x1, y1) in self.exits:
            m = self.reached[max(0, y0):y1, max(0, x0):x1]
            across = max(int(m.any(axis=0).sum()), int(m.any(axis=1).sum())) if m.size else 0
            if across < EXIT_WIDTH:
                out.append(Finding("exit", (x0, y0, x1, y1), across, name))
        return out

    def find_stairs(self):
        """Every flight has open ground, off any flight or on the next one, at its foot and at its head."""
        out = []
        for name, (rises, m) in self.stairs.items():
            lab, n = ndimage.label(m & self.reached, structure=np.ones((3, 3)))
            for sl, i in zip(ndimage.find_objects(lab, n), range(1, n + 1)):
                one = lab == i
                if int(one.sum()) < 200:
                    continue
                y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
                ring = ndimage.binary_dilation(one, iterations=3) & self.reached & ~one
                edge = ((x0 <= 1 or x1 >= self.w - 1) if rises in ("left", "right") else (y0 <= 1 or y1 >= self.h - 1))
                axis = 1 if rises in ("left", "right") else 0
                ys, xs = np.nonzero(ring)
                along = (ys if axis == 0 else xs) if len(ys) else np.array([])
                lo, hi = (y0, y1) if axis == 0 else (x0, x1)
                mid = (lo + hi) / 2
                cross = xs if axis == 0 else ys
                ends = [len(set(cross[along < mid].tolist())) if len(along) else 0,
                        len(set(cross[along >= mid].tolist())) if len(along) else 0]
                shut = [e for e in ends if e < STAIR_WIDTH]
                if len(shut) > (1 if edge else 0):
                    out.append(Finding("stairs", (x0, y0, x1, y1), min(ends), name))
        return out

    def _standing(self):
        """Where any standing thing is drawn."""
        m = np.zeros((self.h, self.w), dtype=bool)
        for p in self.pieces:
            h, w = p.alpha.shape
            m[p.y:p.y + h, p.x:p.x + w] |= p.alpha
        return m

    def find_solid_empty(self):
        """A solid with nothing standing in it: feet stop at thin air. A thing painted into the ground looks the same
        from here, so those are accepted by hand (art/walk/accepted.json)."""
        if self.indoors:
            return []       # room furniture is mostly painted into the room
        art = self._standing()
        out = []
        for x0, y0, x1, y1 in self.solid_rects:
            cx0, cy0, cx1, cy1 = max(0, x0), max(0, y0), min(self.w, x1), min(self.h, y1)
            if cx1 <= cx0 or cy1 <= cy0:
                continue
            ring = self.reached[max(0, cy0 - 3):cy1 + 3, max(0, cx0 - 3):cx1 + 3]
            if not ring.any():
                continue   # nobody ever comes near it
            share = art[max(0, cy0 - 12):cy1, cx0:cx1].mean()     # bench legs leave the foot nearly empty
            if share < 0.15:
                out.append(Finding("solid_empty", (cx0, cy0, cx1, cy1), int((cx1 - cx0) * (cy1 - cy0))))
        return out

    def find_solid_push(self):
        """Solids that push the feet onto closed ground or into another solid: the player jitters or slips through."""
        bad = np.zeros((self.h, self.w), dtype=bool)
        near = ndimage.binary_dilation(self.reached, iterations=2) & self.solid & self.ground
        for y, x in zip(*np.nonzero(near)):
            px, py = float(x) + 0.5, float(y) + 0.5
            for r in self.solid_rects:
                px, py = push_out(px, py, r, self.solid_rects, self.ground)
            if not self._is_open((math.floor(px), math.floor(py))):
                bad[y, x] = True
        return self._blobs(bad, "solid_push", 12, join=1)

    def find_through(self):
        """Feet on the footprint of a wall, post, stall or prop: people walk through it."""
        out = []
        for p in self.pieces:
            h, w = p.alpha.shape
            foot_top = max(0, min(h, p.base - FOOT + 1 - p.y))
            a = p.alpha.copy()
            a[:foot_top] = False
            if p.fade or p.kind == "part" or (p.kind == "prop" and w < 14):
                continue   # the part of a house a lane passes behind; a small pot the feet pass beside
            hit = np.zeros((self.h, self.w), dtype=bool)
            hit[p.y:p.y + h, p.x:p.x + w] = a
            total = int(hit.sum())
            hit &= self.reached
            if total and hit.sum() >= max(40, 0.4 * total):
                out += self._blobs(hit, "through", 40, join=2, name=p.name)
        return out

    def find_hidden(self):
        """Ground where the player disappears completely behind something that does not turn see-through."""
        bw, bh = BODY
        hidden = np.zeros((self.h, self.w), dtype=bool)
        full = np.zeros((self.h, self.w), dtype=bool)
        # Work from the front back: at foot row y everything with a base below y is in front.
        order = sorted((p for p in self.pieces if not p.fade), key=lambda p: -p.base)
        bases = sorted({p.base for p in order}, reverse=True)
        k = 0
        for i, base in enumerate(bases):
            while k < len(order) and order[k].base == base:
                p = order[k]
                full[p.y:p.y + p.alpha.shape[0], p.x:p.x + p.alpha.shape[1]] |= p.alpha
                k += 1
            top = bases[i + 1] if i + 1 < len(bases) else 0
            lo, hi = max(0, top), min(self.h, base)
            if hi <= lo:
                continue
            y0 = max(0, lo - bh)
            c = np.pad(np.cumsum(np.cumsum(full[y0:hi], axis=0, dtype=np.int32), axis=1, dtype=np.int32), ((1, 0), (1, 0)))
            ys = np.arange(lo, hi) - y0
            t = np.maximum(0, ys - bh)
            xs = np.arange(self.w)
            l, r = np.maximum(0, xs - bw // 2), np.minimum(self.w, xs + bw // 2)
            box = (c[ys + 1][:, r] - c[t][:, r]) - (c[ys + 1][:, l] - c[t][:, l])
            hidden[lo:hi] = box >= 0.97 * ((ys + 1 - t)[:, None] * (r - l)[None])
        return self._blobs(hidden & self.reached, "hidden", MIN_HIDDEN)

    def _painted(self, match, check):
        """Ground painted mostly in one material over a 12 px window, where no standing piece covers the feet."""
        m = match & ~self._standing()
        share = ndimage.uniform_filter(m.astype(np.float32), 13)
        hit = (share > 0.62) & self.reached
        return self._blobs(hit, check, 120, join=4)

    def find_roof(self):
        if self.indoors:
            return []       # tiled floors have the colour of roof tiles
        r, g, b = (self.rgb[..., i].astype(np.int16) for i in range(3))
        return self._painted((r > 110) & (r - g > 55) & (r - b > 60) & (g < 140), "roof")

    def find_water(self):
        if self.indoors:
            return []
        r, g, b = (self.rgb[..., i].astype(np.int16) for i in range(3))
        return self._painted((b - r > 40) & (b >= g - 10), "water")


def split_accepted(findings, accepted):
    """(new findings, accepted entries nothing matches any more). An entry is {"check", "at": [x, y], "why"}."""
    left, used = [], set()
    for f in findings:
        k = next((i for i, a in enumerate(accepted) if a["check"] == f.check
                  and abs(a["at"][0] - f.at[0]) <= ACCEPT_REACH and abs(a["at"][1] - f.at[1]) <= ACCEPT_REACH), None)
        if k is None:
            left.append(f)
        else:
            used.add(k)
    return left, [a for i, a in enumerate(accepted) if i not in used]


def push_out(px, py, r, solids=(), ground=None):
    """square_screen.gd _push_out: out of the nearest side that is open ground and not inside another solid."""
    x0, y0, x1, y1 = r
    if not (x0 <= px < x1 and y0 <= py < y1):
        return px, py
    ways = sorted(((px - x0 + 0.5, x0 - 0.5, py), (x1 - px + 0.5, x1 + 0.5, py),
                   (py - y0 + 0.5, px, y0 - 0.5), (y1 - py + 0.5, px, y1 + 0.5)), key=lambda q: q[0])
    for _, qx, qy in ways:
        x, y = math.floor(qx), math.floor(qy)
        if ground is not None and not (0 <= y < ground.shape[0] and 0 <= x < ground.shape[1] and ground[y, x]):
            continue
        if not any(a <= qx < c and b <= qy < d for a, b, c, d in solids):
            return qx, qy
    return ways[0][1:]
