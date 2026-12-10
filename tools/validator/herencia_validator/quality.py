"""Art quality metrics: numbers that flag the usual weaknesses of generated pixel art.

These are review aids, not contract rules. They never fail CI. Output is IDs, metric names and
numbers only, so it is spoiler-safe for sealed packs once IDs are redacted. Rules and thresholds:
docs/art-review.md.
"""
from __future__ import annotations

import statistics
from dataclasses import dataclass, field

from PIL import Image

# Flag thresholds. Numbers outside these are worth a human look; see docs/art-review.md.
# Style metrics (colors, orphans_per_1k, outline_contrast) have no fixed limit: they vary by art
# style, so they are only compared against approved reference assets (outlier flags).
THRESHOLDS = {
    "upscaled": 0.90,          # share of 2x2 blocks that are one flat color: art drawn at 2x
    "outline_breaks": 0.25,    # share of silhouette edge pixels lighter than the interior
    "walk_motion": 0.06,       # least change between a step frame and the neutral frame
    "walk_upper_motion": 0.10,  # upper-body pose change once a bob is aligned away: arms that never swing
    "walk_height_jump": 3,     # px the top of a walk frame moves from neutral
    "walk_area_change": 0.20,  # relative change in opaque area between walk frames
    "direction_height_range": 4,  # px difference in idle height across directions
    "direction_color_overlap": 0.55,  # least shared-color ratio between two directions
    "seam_ratio": 2.5,         # a terrain tile's wrap edge contrast against its inside
}
UPPER_BODY = 0.6  # share of the figure's height, from the top, treated as upper body
OUTLIER_Z = 3.0
OUTLIER_MIN_REFERENCES = 3


def lum(p) -> float:
    return 0.2126 * p[0] + 0.7152 * p[1] + 0.0722 * p[2]


class Region:
    """An RGBA image region with fast pixel access. Alpha is treated as binary."""

    def __init__(self, img: Image.Image, box=None):
        if box is not None:
            img = img.crop(box)
        self.w, self.h = img.size
        b = img.convert("RGBA").tobytes()
        self.px = [tuple(b[i:i + 4]) for i in range(0, len(b), 4)]

    def at(self, x, y):
        if 0 <= x < self.w and 0 <= y < self.h:
            return self.px[y * self.w + x]
        return None

    def opaque(self, x, y) -> bool:
        p = self.at(x, y)
        return p is not None and p[3] > 0

    def opaque_count(self) -> int:
        return sum(1 for p in self.px if p[3] > 0)

    def colors(self) -> set:
        return {p[:3] for p in self.px if p[3] > 0}

    def bbox(self):
        ys = [i // self.w for i, p in enumerate(self.px) if p[3] > 0]
        if not ys:
            return None
        xs = [i % self.w for i, p in enumerate(self.px) if p[3] > 0]
        return min(xs), min(ys), max(xs) + 1, max(ys) + 1


# ---------------------------------------------------------------------- single-region metrics

def upscaled(r: Region) -> float:
    """Highest share, over the four 2x2 grid offsets, of non-empty 2x2 blocks that are uniform."""
    best = 0.0
    for oy in (0, 1):
        for ox in (0, 1):
            total = same = 0
            for y in range(oy, r.h - 1, 2):
                for x in range(ox, r.w - 1, 2):
                    block = (r.at(x, y), r.at(x + 1, y), r.at(x, y + 1), r.at(x + 1, y + 1))
                    if not any(p[3] for p in block):
                        continue
                    total += 1
                    if block.count(block[0]) == 4:
                        same += 1
            if total:
                best = max(best, same / total)
    return round(best, 3)


def orphans_per_1k(r: Region) -> float:
    """Opaque pixels whose color matches none of their 8 neighbors."""
    n = orphans = 0
    for y in range(r.h):
        for x in range(r.w):
            p = r.at(x, y)
            if p[3] == 0:
                continue
            n += 1
            if all(r.at(x + dx, y + dy) != p for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy):
                orphans += 1
    return round(1000 * orphans / n, 1) if n else 0.0


def outline(r: Region):
    """(contrast, breaks): interior median luminance minus edge median, and the share of edge
    pixels lighter than the interior median. Edge = opaque pixel with a transparent 4-neighbor."""
    edge, inner = [], []
    for y in range(r.h):
        for x in range(r.w):
            p = r.at(x, y)
            if p[3] == 0:
                continue
            on_edge = not all(r.opaque(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            (edge if on_edge else inner).append(lum(p))
    if not edge or not inner:
        return 0.0, 0.0
    mid = statistics.median(inner)
    return round(mid - statistics.median(edge), 1), round(sum(1 for v in edge if v > mid) / len(edge), 3)


def base_metrics(r: Region, silhouette: bool) -> dict:
    m = {"colors": len(r.colors()), "upscaled": upscaled(r), "orphans_per_1k": orphans_per_1k(r)}
    if silhouette:
        m["outline_contrast"], m["outline_breaks"] = outline(r)
    return m


def diff_share(a: Region, b: Region) -> float:
    """Share of pixels, among those opaque in either region, that differ."""
    union = diff = 0
    for pa, pb in zip(a.px, b.px):
        if pa[3] or pb[3]:
            union += 1
            if pa != pb:
                diff += 1
    return diff / union if union else 0.0


def aligned_diff(img: Image.Image, box, other_box, reach=2) -> float:
    """diff_share between two equal-size boxes after the best shift of the second by up to
    `reach` px, so a whole-body bob does not count as pose change."""
    a = Region(img, box)
    x0, y0, x1, y1 = other_box
    return min(diff_share(a, Region(img, (x0 - dx, y0 - dy, x1 - dx, y1 - dy)))
               for dx in range(-reach, reach + 1) for dy in range(-reach, reach + 1))


def seam_ratio(r: Region) -> float:
    """How much stronger the wrap edges (right to left, bottom to top) are than the average
    neighboring-column contrast inside the tile. Near 1 tiles seamlessly."""
    L = [[lum(r.at(x, y)) for x in range(r.w)] for y in range(r.h)]

    def col_step(x0, x1):
        return statistics.fmean(abs(L[y][x0] - L[y][x1]) for y in range(r.h))

    def row_step(y0, y1):
        return statistics.fmean(abs(L[y0][x] - L[y1][x]) for x in range(r.w))

    inner_h = statistics.fmean(col_step(x, x + 1) for x in range(r.w - 1))
    inner_v = statistics.fmean(row_step(y, y + 1) for y in range(r.h - 1))
    return round(max(col_step(r.w - 1, 0) / max(inner_h, 1.0), row_step(r.h - 1, 0) / max(inner_v, 1.0)), 2)


# ---------------------------------------------------------------------- assets

@dataclass
class AssetReport:
    asset: str
    pack: str | None
    kind: str
    sealed: bool
    metrics: dict
    flags: list = field(default_factory=list)


def _rows(anim):
    if "row" in anim:
        return {"": anim["row"]}
    rows = dict(anim.get("rows", {}))
    return rows


def sprite_metrics(img: Image.Image, s: dict) -> dict:
    fw, fh = s["frame_size"]
    m = base_metrics(Region(img), silhouette=True)
    cols, nrows = img.width // fw, img.height // fh

    def frame(r, c):
        if r >= nrows or c >= cols:
            return None
        return Region(img, (c * fw, r * fh, (c + 1) * fw, (r + 1) * fh))

    anims = s.get("animations", {})
    walk = anims.get("walk")
    if walk and len(set(walk.get("sequence", []))) > 1:
        seq = walk["sequence"]
        neutral = max(set(seq), key=seq.count)
        steps = sorted(set(seq) - {neutral})
        motion, jumps, areas, upper = [], [], [], []
        for row in _rows(walk).values():
            base = frame(row, neutral)
            if base is None or base.bbox() is None:
                continue
            bb = base.bbox()
            cut = bb[1] + int((bb[3] - bb[1]) * UPPER_BODY)
            row_upper = [aligned_diff(img, (neutral * fw, row * fh, (neutral + 1) * fw, row * fh + cut),
                                      (c * fw, row * fh, (c + 1) * fw, row * fh + cut))
                         for c in steps if c < cols]
            if row_upper:
                upper.append(max(row_upper))
            for c in steps:
                f = frame(row, c)
                if f is None or f.bbox() is None:
                    continue
                motion.append(diff_share(base, f))
                jumps.append(abs(f.bbox()[1] - base.bbox()[1]))
                areas.append(abs(f.opaque_count() - base.opaque_count()) / max(base.opaque_count(), 1))
        if motion:
            m["walk_motion"] = round(min(motion), 3)
            m["walk_height_jump"] = max(jumps)
            m["walk_area_change"] = round(max(areas), 3)
        if upper:
            m["walk_upper_motion"] = round(min(upper), 3)  # the stiffest direction

    idle = anims.get("idle")
    if idle and "rows" in idle and len(idle["rows"]) > 1:
        col = idle.get("sequence", [0])[0]
        frames = {d: frame(r, col) for d, r in idle["rows"].items()}
        frames = {d: f for d, f in frames.items() if f is not None and f.bbox() is not None}
        if len(frames) > 1:
            heights = [f.bbox()[3] - f.bbox()[1] for f in frames.values()]
            m["direction_height_range"] = max(heights) - min(heights)
            sets = [f.colors() for f in frames.values()]
            m["direction_color_overlap"] = round(min(
                len(a & b) / len(a | b) for i, a in enumerate(sets) for b in sets[i + 1:]), 3)
    return m


def tileset_metrics(img: Image.Image, t: dict) -> dict:
    tile = t.get("tile_size", 32)
    m = base_metrics(Region(img), silhouette=False)
    seams = []
    for tl in t.get("tiles", []):
        if "terrain" in tl and tl.get("layer") == "ground":
            x, y = tl["origin"]
            box = (x * tile, y * tile, (x + 1) * tile, (y + 1) * tile)
            if box[2] <= img.width and box[3] <= img.height:
                seams.append(seam_ratio(Region(img, box)))
    if seams:
        m["seam_ratio"] = max(seams)
    return m


def image_metrics(img: Image.Image) -> dict:
    return base_metrics(Region(img), silhouette=True)


# ---------------------------------------------------------------------- flags

LOWER_IS_WORSE = {"walk_motion", "walk_upper_motion", "direction_color_overlap"}


def threshold_flags(metrics: dict) -> list[str]:
    out = []
    for k, limit in THRESHOLDS.items():
        if k not in metrics:
            continue
        v = metrics[k]
        if (v < limit) if k in LOWER_IS_WORSE else (v > limit):
            out.append(k)
    return out


def outlier_flags(report: AssetReport, references: list[AssetReport]) -> list[str]:
    """Metrics far from the approved reference assets of the same kind (z-score)."""
    refs = [r for r in references if r.kind == report.kind and r.asset != report.asset]
    if len(refs) < OUTLIER_MIN_REFERENCES:
        return []
    out = []
    for k, v in report.metrics.items():
        vals = [r.metrics[k] for r in refs if k in r.metrics]
        if len(vals) < OUTLIER_MIN_REFERENCES:
            continue
        mean = statistics.fmean(vals)
        sd = max(statistics.pstdev(vals), 0.1 * abs(mean), 0.01)
        if abs(v - mean) / sd > OUTLIER_Z:
            out.append(f"outlier:{k}")
    return out
