"""World plan and painted screen checks (docs/world-planning-workflow.md, docs/painted-area-standard.md).

Reports carry codes, IDs, counts and pixel coordinates only, never content text or colors.
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

from . import buildings as bld
from . import density, edges
from . import look as village_look
from . import signs as sign_text
from . import style as riverside
from . import walk as walk_paths
from .model import Id, Local, pointer

PLAN_GROUPS = (("areas", "area"), ("routes", "route"), ("palettes", "palette"), ("sections", "section"),
               ("joins", "join"))
LOCKED_GROUPS = ("shadow", "stone", "ground", "structure")
MAX_PALETTE = 64
MAX_SECTION_PALETTE = 80  # a section palette may add up to 16 colours to its area's 64 (D-066)
MAX_LIGHTS = 8
JOIN_TOLERANCE = 8      # pixels along a shared edge where the two walk outlines may disagree
SIGN_HIDDEN = 0.25      # share of a sign's letters that may fall on pixels other than its blank face
SIZE_TABLE = Path(__file__).resolve().parents[3] / "art" / "scale" / "size-table.json"
EDGE_AUDIT = Path(__file__).resolve().parents[3] / "art" / "edges" / "audit.json"
WALK_ACCEPTED = Path(__file__).resolve().parents[3] / "art" / "walk" / "accepted.json"
WALK_SAY = {
    "island": "{n} px of walkable ground cannot be reached (box {box})",
    "trap": "feet can get in but not out again (box {box})",
    "pinch": "{n} px of ground lies behind an opening narrower than the player can steer through (box {box})",
    "exit": "feet reach only {n} px of exit {loc} (box {box})",
    "stairs": "flight {loc} has no way on at its foot or its head (box {box})",
    "solid_push": "solids push the feet onto closed ground (box {box})",
    "solid_empty": "a solid with nothing standing in it: feet stop at thin air (box {box})",
    "through": "feet walk through the foot of {loc} (box {box})",
    "roof": "{n} px of walkable ground is painted as roof (box {box})",
    "water": "{n} px of walkable ground is painted as water (box {box})",
}
PROP_REACH = 12         # a ground prop's base must be on, or this close to, the walk outline
OFF_GROUND_ANCHORS = ("roof", "eave", "lawn", "bed")   # props that stand away from the walk outline by design
NO_OWNER = {"none", "nobody", "n/a", "na", "unknown", "tbd", "-", "--"}
SEAM_LAYERS = ("image", "overhead")   # layers that must match pixel for pixel where two screens overlap
SPOT_REACH = 20         # a solid spot counts as reachable if open ground this close to it is
GRID = 2                # reachability grid, pixels per cell
DONE = ("data", "approved")
DOOR_REACH = 16         # an open door's exit rect lies within this many px of the door rect (D-062)
PAINTED_UP = ("painted", "data", "approved")
VIEW = (640, 360)       # the game view; a first-look canvas is at least this big (D-065)
FIRST_LOOK_LONG = 12.0  # seconds: longer shots warn, players wait through them once
FIRST_LOOK_MAX = 20.0
FIRST_LOOK_SPEED = 160  # px/s average between keys; faster pans judder on pixel art
AUDIO_CONFIG = Path(__file__).resolve().parents[3] / "game" / "config" / "audio.json"
ANY_TYPE = ("character", "dialogue", "encounter", "quest", "guide_entry", "region", "location", "inhabitant",
            "specimen", "discovery", "stage", "competency", "checkpoint", "flag", "unit", "intent")


def _rect(r):
    return (r["x"], r["y"], r["x"] + r["w"], r["y"] + r["h"])


# Night light standard (docs/night-light-standard.md). tools/art/night_kit.py draws the layer.
GLOW_SOFT_MAX = 110         # alpha of light on walls and ground at most; lit shapes are 255
GLOW_STRAY = 3              # a lit shape smaller than this is a stray pixel (a candle flame is 3)
GLOW_STEP = 32              # soft light changes by at most this much from one pixel to the next
GLOW_RAGGED = 0.12          # share of a lit shape's pixels that stick out by themselves
GLOW_FAULTS = {
    "E_GLOW_HALF": "{n} half-lit pixels (first at {x},{y}): lit shapes are fully opaque, soft light stays faint",
    "E_GLOW_STRAY": "{n} stray lit specks (first at {x},{y}): light stays inside the window or lamp",
    "E_GLOW_RAGGED": "{n} lit shapes with ragged edges (first at {x},{y}): trace the opening, not its dark pixels",
    "E_GLOW_PATCHY": "{n} hard jumps in the soft light (first at {x},{y}): halos fall off smoothly",
}


def glow_faults(alpha: np.ndarray) -> dict:
    """Code -> (count, first [x, y]) for each way a night_glow layer breaks the standard."""
    out = {}

    def note(code, mask):
        ys, xs = np.nonzero(mask)
        if len(ys):
            out[code] = (len(ys), (int(xs[0]), int(ys[0])))

    lit = alpha == 255
    note("E_GLOW_HALF", (alpha > GLOW_SOFT_MAX) & ~lit)
    lab, n = ndimage.label(lit, np.ones((3, 3)))
    if n:
        size = np.bincount(lab.ravel(), minlength=n + 1)
        boxes = ndimage.find_objects(lab)
        first = [(int(b[1].start), int(b[0].start)) for b in boxes]
        stray = [i for i in range(1, n + 1) if size[i] < GLOW_STRAY]
        if stray:
            out["E_GLOW_STRAY"] = (len(stray), first[stray[0] - 1])
        pad = np.pad(lit, 1).astype(np.uint8)
        around = pad[:-2, 1:-1] + pad[2:, 1:-1] + pad[1:-1, :-2] + pad[1:-1, 2:]
        spurs = np.bincount(lab[lit & (around <= 1)], minlength=n + 1)
        ragged = [i for i in range(1, n + 1) if size[i] >= 24 and spurs[i] > GLOW_RAGGED * size[i]]
        if ragged:
            out["E_GLOW_RAGGED"] = (len(ragged), first[ragged[0] - 1])
    soft = alpha.astype(np.int16)
    jumps = np.zeros(alpha.shape, bool)
    jumps[:, 1:] |= (np.abs(np.diff(soft, axis=1)) > GLOW_STEP) & ~lit[:, 1:] & ~lit[:, :-1]
    jumps[1:] |= (np.abs(np.diff(soft, axis=0)) > GLOW_STEP) & ~lit[1:] & ~lit[:-1]
    note("E_GLOW_PATCHY", jumps)
    return out


class PaintedChecker:
    def __init__(self, validator):
        self.v = validator
        self.screens: list[tuple] = []   # (screen dict, ctx, ptr)
        self.sections: list[tuple] = []
        self.areas: list[tuple] = []
        self.routes: list[tuple] = []
        self.palettes: list[tuple] = []
        self.joins: list[tuple] = []
        self.play_order: list[tuple] = []
        self._masks: dict[str, np.ndarray] = {}
        # Builds drop planning folders (tools/build_content.py), so screen -> section links and
        # palettes are only checked when a world plan is loaded.
        self.plan_loaded = False
        self.slots: dict[str, dict] = {}   # planned screen slots by id
        self.props: list[tuple] = []       # (prop dict, ctx, ptr)
        self._sizes = None

    # ------------------------------------------------------------------ walking (refs only)
    def walk_plan(self, ctx_for, d):
        v = self.v
        self.plan_loaded = True
        for i, a in enumerate(d.get("areas", [])):
            ctx, p = ctx_for(a["id"]), pointer("areas", i)
            self.areas.append((a, ctx, p))
            for key, types in (("region", ("region",)), ("location", ("location",)), ("palette", ("palette",))):
                if key in a:
                    v.ref(types, a[key], ctx, f"{p}/{key}")
        for i, r in enumerate(d.get("routes", [])):
            ctx, p = ctx_for(r["id"]), pointer("routes", i)
            self.routes.append((r, ctx, p))
            v.ref(("area",), r["from"], ctx, p + "/from")
            v.ref(("area",), r["to"], ctx, p + "/to")
            if r["from"] == r["to"]:
                v.err("E_PLAN_ROUTE", ctx, p + "/to", "route leads back to the area it starts in")
        for j, aid in enumerate(d.get("play_order", [])):
            ctx = ctx_for(None)
            self.play_order.append((aid, ctx, pointer("play_order", j)))
            v.ref(("area",), aid, ctx, pointer("play_order", j))
        for i, pal in enumerate(d.get("palettes", [])):
            ctx, p = ctx_for(pal["id"]), pointer("palettes", i)
            self.palettes.append((pal, ctx, p))
            if "base" in pal:
                v.ref(("palette",), pal["base"], ctx, p + "/base")
        for i, s in enumerate(d.get("sections", [])):
            ctx, p = ctx_for(s["id"]), pointer("sections", i)
            self.sections.append((s, ctx, p))
            v.ref(("area",), s["area"], ctx, p + "/area")
            if "palette" in s:
                v.ref(("palette",), s["palette"], ctx, p + "/palette")
            for j, link in enumerate(s.get("links", [])):
                v.ref(("section",), link, ctx, f"{p}/links/{j}")
            seen = set()
            for j, lm in enumerate(s.get("landmarks", [])):
                if lm["id"] in seen:
                    v.err("E_LOCAL_DUPLICATE", ctx, f"{p}/landmarks/{j}/id", "landmark {loc} is defined twice",
                          loc=Local(lm["id"]))
                seen.add(lm["id"])
                for k, sec in enumerate(lm["visible_from"]):
                    v.ref(("section",), sec, ctx, f"{p}/landmarks/{j}/visible_from/{k}")
            for j, slot in enumerate(s.get("screens", [])):
                if slot["id"] in self.slots:
                    v.err("E_PLAN_SCREEN", ctx, f"{p}/screens/{j}/id", "screen slot {id} is planned twice",
                          id=Id(slot["id"]))
                else:
                    self.slots[slot["id"]] = {"id": slot["id"], "section": s["id"], "origin": slot["origin"],
                                              "size": slot.get("size", [688, 384])}
            for j, need in enumerate(s.get("needs", [])):
                v.ref(ANY_TYPE, need["ref"], ctx, f"{p}/needs/{j}/ref")
        for i, jn in enumerate(d.get("joins", [])):
            ctx, p = ctx_for(jn["id"]), pointer("joins", i)
            self.joins.append((jn, ctx, p))
            if jn["a"] == jn["b"]:
                v.err("E_JOIN_GEOMETRY", ctx, p + "/b", "a screen cannot join itself")

    def walk_painted(self, ctx_for, d):
        v = self.v
        for i, s in enumerate(d["screens"]):
            ctx, p = ctx_for(s["id"]), pointer("screens", i)
            self.screens.append((s, ctx, p))
            if "palette" in s:
                v.ref(("palette",), s["palette"], ctx, p + "/palette")
            for rel, rp in self._layers(s, p):
                v.asset(rel, ctx, rp)
            seen = set()
            for group in ("spawns", "spots", "exits", "signs", "buildings", "stairs"):
                for j, it in enumerate(s.get(group, [])):
                    if it["id"] in seen:
                        v.err("E_LOCAL_DUPLICATE", ctx, f"{p}/{group}/{j}/id", "{loc} is defined twice in this screen",
                              loc=Local(it["id"]))
                    seen.add(it["id"])
            for j, sp in enumerate(s.get("spots", [])):
                if "placement" in sp:
                    v.ref(ANY_TYPE, sp["placement"], ctx, f"{p}/spots/{j}/placement")
            for j, e in enumerate(s.get("exits", [])):
                v.ref(("screen", "map"), e["to"], ctx, f"{p}/exits/{j}/to")
            for j, sg in enumerate(s.get("signs", [])):
                v.text(sg["text"], ctx, f"{p}/signs/{j}/text")
            for j, st in enumerate(s.get("stairs", [])):
                if "mask" in st:
                    v.asset(st["mask"], ctx, f"{p}/stairs/{j}/mask")
            fl = s.get("first_look")
            if fl:
                for key in ("image", "light"):
                    if key in fl:
                        v.asset(fl[key], ctx, f"{p}/first_look/{key}")
        for i, pr in enumerate(d.get("props", [])):
            ctx, p = ctx_for(pr["section"]), pointer("props", i)
            self.props.append((pr, ctx, p))
            v.asset(pr["image"], ctx, p + "/image")

    @staticmethod
    def _layers(s, p):
        out = [(s["image"], p + "/image")]
        for key in ("overhead", "daylight", "night_glow", "normal"):
            if key in s:
                out.append((s[key], f"{p}/{key}"))
        for j, c in enumerate(s.get("cutouts", [])):
            out.append((c["image"], f"{p}/cutouts/{j}/image"))
        for j, b in enumerate(s.get("buildings", [])):
            for k, d in enumerate(b.get("doors", [])):
                if "open_image" in d:
                    out.append((d["open_image"], f"{p}/buildings/{j}/doors/{k}/open_image"))
        return out

    # ------------------------------------------------------------------ checks after refs resolve
    def check(self):
        if self.plan_loaded:
            for s, ctx, p in self.screens:
                target = self.v.defs.get(s["section"])
                if target is None:
                    self.v.err("E_REF_MISSING", ctx, p + "/section", "{id} is not defined", id=Id(s["section"]))
                elif target.type != "section":
                    self.v.err("E_REF_TYPE", ctx, p + "/section", "{id} is a {actual}, expected {expected}",
                               id=Id(s["section"]), actual=target.type, expected="section")
                self.v.used_ids.add(s["section"])
        for s, ctx, p in self.screens:
            slot = self.slots.get(s["id"])
            if slot is not None and (slot["section"] != s["section"] or list(slot["origin"]) != list(s["origin"])
                                     or list(slot["size"]) != list(s["size"])):
                self.v.err("E_PLAN_SCREEN", ctx, p, "screen differs from its planned slot (section, origin or size)")
        self._check_palettes()
        self._check_areas()
        self._check_sections()
        by_section = defaultdict(list)
        for s, ctx, p in self.screens:
            self._check_screen(s, ctx, p)
            by_section[s["section"]].append((s, ctx, p))
        for sec, items in by_section.items():
            self._check_reach(sec, items)
            self._check_walk_paths(sec, items)
        self._check_returns(by_section)
        self._check_closed_cutouts()
        self._check_look()
        self._check_style(by_section)
        self._check_placements(by_section)
        self._check_joins()
        for items in by_section.values():
            self._check_seams(items)
        self._check_props(by_section)
        for items in by_section.values():
            self._check_buildings(items)

    # ------------------------------------------------------------------ seams (docs/ART_STANDARDS.md section 3)
    def _check_seams(self, items):
        """Screens of one section are cut from one section canvas, so wherever two screens overlap their
        pixels must be identical. A difference means a screen was painted or edited on its own."""
        v = self.v
        for i, (a, actx, ap) in enumerate(items):
            for b, _, _ in items[i + 1:]:
                ax, ay = a["origin"]
                bx, by = b["origin"]
                x0, y0 = max(ax, bx), max(ay, by)
                x1 = min(ax + a["size"][0], bx + b["size"][0])
                y1 = min(ay + a["size"][1], by + b["size"][1])
                if x1 <= x0 or y1 <= y0:
                    continue
                for key in SEAM_LAYERS:
                    if key not in a or key not in b:
                        if key != "image" and (key in a) != (key in b):
                            v.warn("W_SEAM_LAYER", actx, f"{ap}/{key}", "only one of {a} and {b} has a {key} layer "
                                   "over their overlap", a=Id(a["id"]), b=Id(b["id"]), key=key)
                        continue
                    ia, ib = v.art.image(actx.pack, a[key]), v.art.image(actx.pack, b[key])
                    if ia is None or ib is None or ia.size != tuple(a["size"]) or ib.size != tuple(b["size"]):
                        continue  # reported by the screen checks
                    pa = np.asarray(ia.convert("RGBA"))[y0 - ay:y1 - ay, x0 - ax:x1 - ax]
                    pb = np.asarray(ib.convert("RGBA"))[y0 - by:y1 - by, x0 - bx:x1 - bx]
                    # fully transparent pixels match whatever their colour channels hold
                    diff = (pa != pb).any(axis=2) & ~((pa[..., 3] == 0) & (pb[..., 3] == 0))
                    n = int(diff.sum())
                    if not n:
                        continue
                    ys, xs = np.nonzero(diff)
                    code, say = ("E_SEAM_PIXELS", v.err) if key == "image" else ("W_SEAM_PIXELS", v.warn)
                    say(code, actx, f"{ap}/{key}", "{a} and {b} differ on {n} px of their overlap "
                        "(section box {box})", a=Id(a["id"]), b=Id(b["id"]), n=n,
                        box=f"{x0 + int(xs.min())},{y0 + int(ys.min())}-{x0 + int(xs.max())},{y0 + int(ys.max())}")

    # ------------------------------------------------------------------ props (docs/ART_STANDARDS.md section 5)
    def size_table(self):
        if self._sizes is None:
            try:
                self._sizes = json.loads(SIZE_TABLE.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                self._sizes = {"kinds": {}}
        return self._sizes

    def _check_props(self, by_section):
        v = self.v
        table = self.size_table()
        seen = set()
        for pr, ctx, p in self.props:
            key = (id(ctx.pack), pr["section"], pr["id"])
            if key in seen:
                v.err("E_LOCAL_DUPLICATE", ctx, p + "/id", "{loc} is defined twice in this section", loc=Local(pr["id"]))
            seen.add(key)
            if pr["owner"].strip().lower() in NO_OWNER:
                v.err("E_PROP_LEDGER", ctx, p + "/owner", "prop has no owner; a prop without an owner is not placed")
            items = by_section.get(pr["section"])
            if not items:
                v.err("E_PROP_SECTION", ctx, p + "/section", "{id} has no painted screens to place props on",
                      id=Id(pr["section"]))
                continue
            img = v.art.image(ctx.pack, pr["image"])
            if img is None:
                continue  # missing or unreadable, reported by asset checks
            iw, ih = img.size
            alpha = np.asarray(img.getchannel("A"))
            partial = int(((alpha > 0) & (alpha < 255)).sum())
            if partial:
                v.err("E_PROP_ALPHA", ctx, p + "/image", "{n} pixels are partly transparent; alpha must be 0 or 255",
                      n=partial)
            box = img.getchannel("A").getbbox()
            if box is None:
                v.err("E_PROP_ALPHA", ctx, p + "/image", "image is fully transparent")
                continue
            cut = [side for side, hit in (("left", box[0] == 0), ("top", box[1] == 0), ("right", box[2] == iw),
                                          ("bottom", box[3] == ih)) if hit]
            if cut:
                v.err("E_PROP_CLIPPED", ctx, p + "/image", "art touches the canvas edge ({sides}); it was cut off "
                      "when generated or trimmed", sides=",".join(cut))
            aw, ah = box[2] - box[0], box[3] - box[1]
            k = density.block_scale(img, box)
            if density.scaled(k):
                v.err("E_PROP_DENSITY", ctx, p + "/image", "art is drawn in {kx}x{ky} blocks: it was scaled up "
                      "(mixels); generate or redraw it at 1x", kx=k[0], ky=k[1])
            self._check_edges(img, ctx, p + "/image", pr["image"], kind=pr.get("kind") or pr["image"])
            if "kind" in pr:
                want = table.get("kinds", {}).get(pr["kind"])
                if want is None:
                    v.warn("W_PROP_KIND", ctx, p + "/kind", "kind {kind} is not in the size table", kind=pr["kind"])
                else:
                    tol = want.get("tolerance", table.get("tolerance", 0.10))
                    offs = [abs(got - want[dim]) / want[dim] for dim, got in (("w", aw), ("h", ah)) if dim in want]
                    off = max(offs, default=0.0)
                    if off > tol:
                        v.err("E_PROP_SCALE", ctx, p + "/image", "art is {aw}x{ah}, size table {kind} is {tw}x{th} "
                              "({pct}% off, limit {lim}%)", aw=aw, ah=ah, kind=pr["kind"], tw=want.get("w", "any"),
                              th=want.get("h", "any"), pct=round(off * 100), lim=round(tol * 100))
            # art box in section pixels: 'at' is the bottom centre of the art
            ax, ay = pr["at"]
            x0, y1 = ax - aw // 2, ay
            x1, y0 = x0 + aw, y1 - ah
            cover = np.zeros((ah, aw), dtype=bool)
            for s, _, _ in items:
                sx, sy = s["origin"]
                cx0, cy0 = max(x0, sx), max(y0, sy)
                cx1, cy1 = min(x1, sx + s["size"][0]), min(y1, sy + s["size"][1])
                if cx1 > cx0 and cy1 > cy0:
                    cover[cy0 - y0:cy1 - y0, cx0 - x0:cx1 - x0] = True
            if not cover.all():
                v.err("E_PROP_BOUNDS", ctx, p + "/at", "{n} px of the prop fall outside the section's screens",
                      n=int((~cover).sum()))
            palette = self._screen_palette(items[0][0])
            if palette is not None:
                colors = img.getcolors(maxcolors=iw * ih) or []
                off_cols = {c[:3] for _, c in colors if c[3] > 0} - palette
                if off_cols:
                    v.err("E_PROP_PALETTE", ctx, p + "/image", "{k} colors ({n} pixels) are outside the palette",
                          k=len(off_cols), n=sum(cnt for cnt, c in colors if c[3] > 0 and c[:3] in off_cols))
            if pr.get("layer", "ground") == "ground" and pr["anchor"] not in OFF_GROUND_ANCHORS:
                if not self._near_ground(items, ax, ay, PROP_REACH):
                    v.err("E_PROP_FLOATING", ctx, p + "/at", "base is not on or within {r} px of walkable ground; "
                          "props stand on paving against their anchor", r=PROP_REACH)
            elif pr["anchor"] == "roof" and self._near_ground(items, ax, ay, 0):
                v.err("E_PROP_FLOATING", ctx, p + "/anchor", "roof prop stands on walkable ground")

    # ------------------------------------------------------------------ building ledger (docs/ART_STANDARDS.md section 4)
    def _check_buildings(self, items):
        v = self.v
        table = self.size_table()
        faces = []   # (rgb, building) across the section, for the detail comparison
        where = []
        for s, ctx, p in items:
            ledger = s.get("buildings")
            if ledger is None:
                sec = self._def(s["section"], "section") or {}
                if sec.get("status") in DONE:
                    v.warn("W_BUILDING_LEDGER", ctx, p, "screen has no building ledger; doors, windows and storeys "
                           "are not scale checked")
                continue
            img = v.art.image(ctx.pack, s["image"])
            if img is None or img.size != tuple(s["size"]):
                continue  # reported by the screen checks
            rgb = np.asarray(img)[..., :3]
            for j, b in enumerate(ledger):
                bp = f"{p}/buildings/{j}"
                ok = True
                for code, suffix, template, args in bld.check_building(rgb, b, table):
                    (v.warn if code.startswith("W_") else v.err)(code, ctx, bp + suffix, template, **args)
                    ok = ok and code != "E_BUILDING_BOUNDS"
                if ok:
                    r = b["wall"]
                    k = density.block_scale(rgb, (r["x"], r["y"], r["x"] + r["w"], r["y"] + r["h"]),
                                            density.WINDOW_MIN)
                    if density.scaled(k):
                        v.warn("W_BUILDING_DENSITY", ctx, bp + "/wall", "wall is drawn in {kx}x{ky} blocks while "
                               "the game is 1x: a scaled facade or part (mixels)", kx=k[0], ky=k[1])
                    faces.append((rgb, b))
                    where.append((ctx, bp))
        for i, score, med in bld.detail_outliers(faces):
            ctx, bp = where[i]
            v.warn("W_BUILDING_DETAIL", ctx, bp + "/wall", "wall detail {pct}% of the section median ({lim}% floor): "
                   "flatter than its neighbours", pct=round(100 * score / med), lim=round(bld.DETAIL_SHARE * 100))

    def _near_ground(self, items, x, y, r):
        for s, _, _ in items:
            sx, sy = s["origin"]
            lx, ly = x - sx, y - sy
            w, h = s["size"]
            if -r <= lx < w + r and -r <= ly < h + r:
                m = self.ground_mask(s)
                win = m[max(0, ly - r):max(0, min(h, ly + r + 1)), max(0, lx - r):max(0, min(w, lx + r + 1))]
                if win.any():
                    return True
        return False

    def _def(self, ident, typ):
        d = self.v.defs.get(ident)
        return d.data if d is not None and d.type == typ else None

    def _palette_colors(self, pal):
        cols = [c.lower() for r in pal.get("ramps", []) for c in r.get("colors", [])]
        return cols

    def _check_palettes(self):
        v = self.v
        for pal, ctx, p in self.palettes:
            cols = self._palette_colors(pal)
            if len(set(cols)) != len(cols):
                v.err("E_PALETTE_DUPLICATE", ctx, p + "/ramps", "{n} colors appear more than once",
                      n=len(cols) - len(set(cols)))
            cap = MAX_SECTION_PALETTE if pal.get("base") else MAX_PALETTE
            if len(set(cols)) > cap:
                v.err("E_PALETTE_SIZE", ctx, p + "/ramps", "palette has {n} colors, at most {m}",
                      n=len(set(cols)), m=cap)
            base = self._def(pal.get("base", ""), "palette")
            if base is None:
                continue
            if base.get("base"):
                v.warn("W_PALETTE_BASE", ctx, p + "/base", "base palette {id} is itself a section palette",
                       id=Id(pal["base"]))
            for g in LOCKED_GROUPS:
                mine = sorted(c.lower() for r in pal["ramps"] if r["group"] == g for c in r["colors"])
                theirs = sorted(c.lower() for r in base.get("ramps", []) if r.get("group") == g
                                for c in r.get("colors", []))
                if mine != theirs:
                    v.err("E_PALETTE_LOCKED", ctx, p + "/ramps",
                          "{g} ramps must match base palette {id} exactly", g=g, id=Id(pal["base"]))

    @staticmethod
    def _world(ctx):
        """Canonical, noncanonical and test plans are separate worlds: one never reaches the other."""
        return (ctx.pack.manifest or {}).get("classification")

    def _check_areas(self):
        v = self.v
        worlds = {self._world(ctx) for _, ctx, _ in self.areas}
        for world in worlds:
            areas = [x for x in self.areas if self._world(x[1]) == world]
            edges = defaultdict(set)
            for r, ctx, p in self.routes:
                if self._world(ctx) != world:
                    continue
                edges[r["from"]].add(r["to"])
                if r.get("two_way", True):
                    edges[r["to"]].add(r["from"])
            ordered = [aid for aid, ctx, _ in self.play_order if self._world(ctx) == world]
            if not ordered:
                continue
            for a, ctx, p in areas:
                if a["id"] not in ordered:
                    v.warn("W_PLAN_ORDER", ctx, p, "area is not in the play order")
            seen, stack = set(), [ordered[0]]
            while stack:
                cur = stack.pop()
                if cur not in seen:
                    seen.add(cur)
                    stack.extend(edges.get(cur, ()))
            for a, ctx, p in areas:
                if a["id"] not in seen:
                    v.warn("W_PLAN_AREA_UNREACHABLE", ctx, p, "no route reaches this area from the first area")

    def _check_sections(self):
        v = self.v
        area_of = {s["id"]: s["area"] for s, _, _ in self.sections}
        per_area = defaultdict(int)
        linked = defaultdict(set)
        for s, ctx, p in self.sections:
            per_area[s["area"]] += 1
            for j, link in enumerate(s.get("links", [])):
                linked[s["id"]].add(link)
                linked[link].add(s["id"])
                if link in area_of and area_of[link] != s["area"]:
                    v.warn("W_PLAN_LINK_AREA", ctx, f"{p}/links/{j}",
                           "section {id} is in another area; use a route between areas", id=Id(link))
        screened = {s["section"] for s, _, _ in self.screens}
        for s, ctx, p in self.sections:
            if per_area[s["area"]] > 1 and not linked[s["id"]]:
                v.warn("W_PLAN_SECTION_ISOLATED", ctx, p, "section has no links to the rest of its area")
            if s["status"] in PAINTED_UP and s["id"] not in screened:
                v.warn("W_PLAN_NO_SCREENS", ctx, p + "/status", "section is {st} but has no painted screens",
                       st=s["status"])
            if "palette" not in s and not (self._def(s["area"], "area") or {}).get("palette"):
                v.warn("W_PLAN_NO_PALETTE", ctx, p, "neither the section nor its area names a palette")

    def _screen_palette(self, s):
        pid = s.get("palette")
        if not pid:
            sec = self._def(s["section"], "section") or {}
            pid = sec.get("palette") or (self._def(sec.get("area", ""), "area") or {}).get("palette")
        pal = self._def(pid or "", "palette")
        if pal is None:
            return None
        return {tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in self._palette_colors(pal)}

    def _check_screen(self, s, ctx, p):
        v = self.v
        w, h = s["size"]
        palette = self._screen_palette(s)
        if palette is None and self.plan_loaded:
            v.warn("W_PAINTED_NO_PALETTE", ctx, p, "no palette found for this screen; colors not checked")
        for rel, rp in self._layers(s, p):
            img = v.art.image(ctx.pack, rel)
            if img is None:
                continue  # missing or unreadable, reported by asset checks
            if img.size != (w, h):
                v.err("E_PAINTED_SIZE", ctx, rp, "layer is {iw}x{ih}, screen is {w}x{h}",
                      iw=img.size[0], ih=img.size[1], w=w, h=h)
                continue
            alpha = img.getchannel("A").histogram()
            if rp.endswith("/image"):
                if rp == p + "/image" and sum(alpha[:255]):
                    v.err("E_PAINTED_ALPHA", ctx, rp, "{n} pixels of the ground painting are not opaque",
                          n=sum(alpha[:255]))
                elif rp != p + "/image" and sum(alpha[1:255]):
                    v.err("E_PAINTED_ALPHA", ctx, rp, "{n} pixels are partly transparent; alpha must be 0 or 255",
                          n=sum(alpha[1:255]))
            elif rp.endswith("/overhead") and sum(alpha[1:255]):
                v.err("E_PAINTED_ALPHA", ctx, rp, "{n} pixels are partly transparent; alpha must be 0 or 255",
                      n=sum(alpha[1:255]))
            if not rp.endswith(("/night_glow", "/normal")):
                self._check_density(img, ctx, rp)
            if rp.endswith("/night_glow"):
                self._check_glow(img, ctx, rp)
            if rp == p + "/image" and not self._outdoor(s["section"]):
                self._check_edges(img, ctx, rp, rel, painting=True)
            if palette is not None and not rp.endswith(("/night_glow", "/normal")):
                colors = img.getcolors(maxcolors=w * h) or []
                off = {c[:3] for _, c in colors if c[3] > 0} - palette
                if off:
                    n = sum(cnt for cnt, c in colors if c[3] > 0 and c[:3] in off)
                    v.err("E_PAINTED_PALETTE", ctx, rp, "{k} colors ({n} pixels) are outside the palette",
                          k=len(off), n=n)

        def inside(pt):
            return 0 <= pt[0] <= w and 0 <= pt[1] <= h

        for j, poly in enumerate(s["ground"]):
            for k, pt in enumerate(poly):
                if not inside(pt):
                    v.err("E_PAINTED_BOUNDS", ctx, f"{p}/ground/{j}/{k}", "point is outside the screen")
        for group, key in (("spawns", "at"), ("spots", "at"), ("lights", "at")):
            for j, it in enumerate(s.get(group, [])):
                if not inside(it[key]):
                    v.err("E_PAINTED_BOUNDS", ctx, f"{p}/{group}/{j}/{key}", "point is outside the screen")
        for j, c in enumerate(s.get("cutouts", [])):
            if c["base_y"] > h:
                v.err("E_PAINTED_BOUNDS", ctx, f"{p}/cutouts/{j}/base_y", "base line is below the screen")
        # the budget is per 688x384 screen; a one-screen section bigger than that (lane, market) gets more
        budget = max(MAX_LIGHTS, round(MAX_LIGHTS * s["size"][0] * s["size"][1] / (688 * 384)))
        if len(s.get("lights", [])) > budget:
            v.warn("W_PAINTED_LIGHTS", ctx, p + "/lights", "{n} lights, the phone budget is {m} for this screen",
                   n=len(s["lights"]), m=budget)
        walk = self.walk_mask(s)
        for j, sp in enumerate(s.get("spawns", [])):
            if not self._open(walk, sp["at"]):
                v.err("E_PAINTED_BLOCKED", ctx, f"{p}/spawns/{j}/at", "spawn is not on open ground")
        for j, sp in enumerate(s.get("spots", [])):
            if not sp.get("solid") and not self._open(walk, sp["at"]):
                v.err("E_PAINTED_BLOCKED", ctx, f"{p}/spots/{j}/at", "spot is not on open ground")
        for j, e in enumerate(s.get("exits", [])):
            x0, y0, x1, y1 = _rect(e["rect"])
            if not walk[max(0, y0):max(0, y1), max(0, x0):max(0, x1)].any():
                v.err("E_PAINTED_BLOCKED", ctx, f"{p}/exits/{j}/rect", "no open ground inside the exit")
            target = self.v.defs.get(e["to"])
            if target is not None and target.type == "screen":
                if e["spawn"] not in {x["id"] for x in target.data.get("spawns", [])}:
                    v.err("E_LOCAL_MISSING", ctx, f"{p}/exits/{j}/spawn", "spawn {loc} is not defined in {id}",
                          loc=Local(e["spawn"]), id=Id(e["to"]))
            elif target is not None and target.type == "map":
                self.v.local("map_spawn", e["to"], e["spawn"], ctx, f"{p}/exits/{j}/spawn")
            if x0 < 0 or y0 < 0 or x1 > w or y1 > h:
                v.err("E_PAINTED_BOUNDS", ctx, f"{p}/exits/{j}/rect", "exit rect is outside the screen")
            self._check_hours(s, e, ctx, f"{p}/exits/{j}")
        self._check_signs(s, ctx, p, palette, walk)
        self._check_doors(s, ctx, p)
        self._check_stairs(s, ctx, p, walk)
        self._check_views(s, ctx, p, walk)
        if "first_look" in s:
            self._check_first_look(s, ctx, p, palette)

    # ------------------------------------------------------------------ stairs (docs/painted/stairs.md)
    def _check_stairs(self, s, ctx, p, walk):
        """Each flight is inside the screen, its mask matches the screen, it covers open ground (a flight
        nobody can stand on does nothing), and its footstep surface is in the audio footsteps table."""
        v = self.v
        w, h = s["size"]
        steps = self._footsteps()
        for j, st in enumerate(s.get("stairs", [])):
            sp = f"{p}/stairs/{j}"
            m = np.zeros((h, w), dtype=bool)
            unread = False
            if "area" in st:
                for k, pt in enumerate(st["area"]):
                    if not (0 <= pt[0] <= w and 0 <= pt[1] <= h):
                        v.err("E_PAINTED_BOUNDS", ctx, f"{sp}/area/{k}", "point is outside the screen")
                img = Image.new("1", (w, h), 0)
                ImageDraw.Draw(img).polygon([tuple(pt) for pt in st["area"]], fill=1)
                m |= np.array(img, dtype=bool)
            if "mask" in st:
                img = v.art.image(ctx.pack, st["mask"])
                # No pixels to read (e.g. the APK check, where images ship imported): skip the
                # ground test rather than call the flight off-ground.
                unread = img is None
                if img is not None:
                    if img.size != (w, h):
                        v.err("E_PAINTED_SIZE", ctx, f"{sp}/mask", "mask is {iw}x{ih}, screen is {w}x{h}",
                              iw=img.size[0], ih=img.size[1], w=w, h=h)
                    else:
                        m |= np.asarray(img.getchannel("A")) > 0
            if not unread and walk is not None and not (m & walk).any():
                v.err("E_STAIRS_OFF_GROUND", ctx, sp, "flight {loc} covers no open ground", loc=Local(st["id"]))
            surface = st.get("surface", "stone")
            if steps is not None and surface not in steps:
                v.warn("W_STAIRS_SURFACE", ctx, f"{sp}/surface", "surface {s} is not in the footsteps table; "
                       "the default footstep plays", s=surface)

    # ------------------------------------------------------------------ views (docs/painted/doors.md)
    def _check_views(self, s, ctx, p, walk):
        """Each view fits the smallest game view and the screen, and keeps the player's feet in sight
        wherever they can stand in its area."""
        v = self.v
        w, h = s["size"]
        for j, view in enumerate(s.get("views", [])):
            vp = f"{p}/views/{j}"
            for key in ("area", "show"):
                x0, y0, x1, y1 = _rect(view[key])
                if x0 < 0 or y0 < 0 or x1 > w or y1 > h:
                    v.err("E_PAINTED_BOUNDS", ctx, f"{vp}/{key}", "view rect is outside the screen")
            r = view["show"]
            if r["w"] > VIEW[0] or r["h"] > VIEW[1]:
                v.err("E_VIEW_SIZE", ctx, f"{vp}/show", "view {loc} shows {iw}x{ih}, more than the {w}x{h} game view",
                      loc=Local(view["id"]), iw=r["w"], ih=r["h"], w=VIEW[0], h=VIEW[1])
            if walk is None:
                continue
            x0, y0, x1, y1 = _rect(view["area"])
            ys, xs = np.nonzero(walk[max(0, y0):max(0, y1), max(0, x0):max(0, x1)])
            if not len(ys):
                v.err("E_VIEW_FEET", ctx, f"{vp}/area", "view {loc} covers no open ground", loc=Local(view["id"]))
                continue
            sx0, sy0, sx1, sy1 = _rect(r)
            feet = (max(0, x0) + int(xs.min()), max(0, y0) + int(ys.min()),
                    max(0, x0) + int(xs.max()), max(0, y0) + int(ys.max()))
            if feet[0] < sx0 or feet[1] < sy0 or feet[2] >= sx1 or feet[3] >= sy1:
                v.err("E_VIEW_FEET", ctx, vp, "view {loc} does not show all the open ground in its area",
                      loc=Local(view["id"]))

    def _footsteps(self):
        try:
            return set(json.loads(AUDIO_CONFIG.read_text(encoding="utf-8")).get("footsteps", {}))
        except (OSError, ValueError):
            return None

    def _audio_cues(self):
        if getattr(self, "_cues", None) is None:
            try:
                cfg = json.loads(AUDIO_CONFIG.read_text(encoding="utf-8"))
                self._cues = set(cfg.get("music", {})) | set(cfg.get("sfx", {}))
            except (OSError, ValueError):
                self._cues = set()
        return self._cues

    def _check_first_look(self, s, ctx, p, palette):
        """D-065: the canvas covers the view at every key, the light layer matches it, keys run forward
        in time at a pace pixel art can take, and the shot stays short (docs/painted/first-look.md)."""
        v = self.v
        fl, fp = s["first_look"], p + "/first_look"
        img = v.art.image(ctx.pack, fl["image"])
        cw = ch = None
        if img is not None:
            cw, ch = img.size
            if cw < VIEW[0] or ch < VIEW[1]:
                v.err("E_FIRST_LOOK_SIZE", ctx, fp + "/image", "canvas is {iw}x{ih}, smaller than the {w}x{h} view",
                      iw=cw, ih=ch, w=VIEW[0], h=VIEW[1])
            alpha = img.getchannel("A").histogram()
            if sum(alpha[:255]):
                v.err("E_PAINTED_ALPHA", ctx, fp + "/image", "{n} pixels of the canvas are not opaque", n=sum(alpha[:255]))
            self._check_density(img, ctx, fp + "/image")
            if palette is not None:
                colors = img.getcolors(maxcolors=cw * ch) or []
                off = {c[:3] for _, c in colors if c[3] > 0} - palette
                if off:
                    n = sum(cnt for cnt, c in colors if c[3] > 0 and c[:3] in off)
                    v.err("E_PAINTED_PALETTE", ctx, fp + "/image", "{k} colors ({n} pixels) are outside the palette",
                          k=len(off), n=n)
        if "light" in fl and img is not None:
            li = v.art.image(ctx.pack, fl["light"])
            if li is not None and li.size != img.size:
                v.err("E_FIRST_LOOK_SIZE", ctx, fp + "/light", "light layer is {iw}x{ih}, the canvas is {w}x{h}",
                      iw=li.size[0], ih=li.size[1], w=cw, h=ch)
        keys = fl["path"]
        if keys and keys[0]["t"] != 0:
            v.err("E_FIRST_LOOK_PATH", ctx, fp + "/path/0/t", "the first key must be at t 0")
        for j in range(1, len(keys)):
            a, b = keys[j - 1], keys[j]
            dt = b["t"] - a["t"]
            if dt <= 0:
                v.err("E_FIRST_LOOK_PATH", ctx, f"{fp}/path/{j}/t", "keys must run forward in time")
                continue
            dist = ((b["at"][0] - a["at"][0]) ** 2 + (b["at"][1] - a["at"][1]) ** 2) ** 0.5
            if dist / dt > FIRST_LOOK_SPEED:
                v.warn("W_FIRST_LOOK_FAST", ctx, f"{fp}/path/{j}", "pan of {n} px/s (limit {m}); fast pans judder on "
                       "pixel art", n=round(dist / dt), m=FIRST_LOOK_SPEED)
        if cw is not None:
            for j, k in enumerate(keys):
                x, y = k["at"]
                if x + VIEW[0] > cw or y + VIEW[1] > ch:
                    v.err("E_FIRST_LOOK_BOUNDS", ctx, f"{fp}/path/{j}/at", "the view at this key reaches past the "
                          "{w}x{h} canvas", w=cw, h=ch)
        total = keys[-1]["t"] if keys else 0
        if total > FIRST_LOOK_MAX:
            v.err("E_FIRST_LOOK_PATH", ctx, fp + "/path", "shot runs {n} s (limit {m} s)", n=total, m=FIRST_LOOK_MAX)
        elif total > FIRST_LOOK_LONG:
            v.warn("W_FIRST_LOOK_LONG", ctx, fp + "/path", "shot runs {n} s; keep it under {m} s", n=total,
                   m=FIRST_LOOK_LONG)
        if "audio" in fl and fl["audio"] not in self._audio_cues():
            v.warn("W_FIRST_LOOK_CUE", ctx, fp + "/audio", "audio cue {loc} is not in game/config/audio.json",
                   loc=Local(fl["audio"]))

    def _check_doors(self, s, ctx, p):
        """D-062: an open door names what is inside and the exit at its foot; a door with a sign names a
        readable sign on the door; an exit that a closed door names would still let the player through."""
        v = self.v
        exits = {e["id"]: e for e in s.get("exits", [])}
        signs = {sg["id"]: sg for sg in s.get("signs", [])}
        for j, b in enumerate(s.get("buildings", [])):
            for k, d in enumerate(b.get("doors", [])):
                if "rect" not in d:
                    continue  # a plain rect: shut
                dp = f"{p}/buildings/{j}/doors/{k}"
                state = d["state"]
                dx, dy, dw, dh = bld.rect_tuple(d)
                if state == "open":
                    for key in ("interior", "exit"):
                        if key not in d:
                            v.err("E_DOOR_STATE", ctx, f"{dp}/state", "an open door needs `{k}`", k=key)
                elif "exit" in d:
                    v.err("E_DOOR_STATE", ctx, f"{dp}/exit", "door is {st} but names an exit the player could "
                          "walk through", st=state)
                if state == "closed_sign" and "sign" not in d:
                    v.err("E_DOOR_STATE", ctx, f"{dp}/state", "a closed_sign door needs `sign`")
                if "exit" in d:
                    e = exits.get(d["exit"])
                    if e is None:
                        v.err("E_LOCAL_MISSING", ctx, f"{dp}/exit", "exit {loc} is not defined in this screen",
                              loc=Local(d["exit"]))
                    else:
                        ex0, ey0, ex1, ey1 = _rect(e["rect"])
                        gap = max(dx - ex1, ex0 - (dx + dw), dy - ey1, ey0 - (dy + dh), 0)
                        if gap > DOOR_REACH:
                            v.err("E_DOOR_EXIT", ctx, f"{dp}/exit", "exit {loc} is {n} px from the door (limit {m})",
                                  loc=Local(d["exit"]), n=gap, m=DOOR_REACH)
                if "sign" in d:
                    sg = signs.get(d["sign"])
                    if sg is None:
                        v.err("E_LOCAL_MISSING", ctx, f"{dp}/sign", "sign {loc} is not defined in this screen",
                              loc=Local(d["sign"]))
                    else:
                        sx0, sy0, sx1, sy1 = _rect(sg["rect"])
                        if sx1 <= dx or sx0 >= dx + dw or sy1 <= dy or sy0 >= dy + dh:
                            v.err("E_DOOR_SIGN", ctx, f"{dp}/sign", "sign {loc} is not on the door", loc=Local(d["sign"]))
                        if "read_at" not in sg:
                            v.err("E_DOOR_SIGN", ctx, f"{dp}/sign", "sign {loc} has no read_at: the player cannot "
                                  "read why the door is closed", loc=Local(d["sign"]))
                if "open_image" in d:
                    img = v.art.image(ctx.pack, d["open_image"])
                    if img is not None and img.size != (dw, dh):
                        v.err("E_DOOR_IMAGE", ctx, f"{dp}/open_image", "open doorway is {iw}x{ih}, the door rect is "
                              "{w}x{h}", iw=img.size[0], ih=img.size[1], w=dw, h=dh)

    def _check_hours(self, s, e, ctx, ep):
        """Store hours (D-070): open and close differ, and a closed exit names a readable sign on
        its screen (shown while closed); a closed_sign needs hours."""
        v = self.v
        hours = e.get("hours")
        if hours is None:
            if "closed_sign" in e:
                v.err("E_EXIT_HOURS", ctx, f"{ep}/closed_sign", "closed_sign without hours")
            return
        if hours["open"] == hours["close"]:
            v.err("E_EXIT_HOURS", ctx, f"{ep}/hours", "open and close are the same hour")
        sid = e.get("closed_sign")
        sg = next((x for x in s.get("signs", []) if x["id"] == sid), None)
        if sid is None or sg is None:
            v.err("E_EXIT_HOURS", ctx, f"{ep}/closed_sign", "an exit with hours needs a closed_sign on its screen")
        elif "read_at" not in sg:
            v.err("E_EXIT_HOURS", ctx, f"{ep}/closed_sign", "the closed sign has no read_at")

    def _check_closed_cutouts(self):
        """D-070: a cutout drawn while a shop is closed names an exit with hours in its section."""
        v = self.v
        hours = defaultdict(set)
        for s, _, _ in self.screens:
            for e in s.get("exits", []):
                if "hours" in e:
                    hours[s["section"]].add(e["id"])
        for s, ctx, p in self.screens:
            for j, c in enumerate(s.get("cutouts", [])):
                ex = c.get("while_closed")
                if ex is not None and ex not in hours[s["section"]]:
                    v.err("E_CUTOUT_CLOSED", ctx, f"{p}/cutouts/{j}/while_closed", "no exit {ex} with hours in this "
                          "section, so the cutout would never show", ex=ex)

    def _check_returns(self, by_section):
        """D-062: an exit into another section needs a way back: some exit of the target section leads
        into this one, unless the exit is marked one_way."""
        v = self.v
        sec_of = {s["id"]: s["section"] for s, _, _ in self.screens}
        leads = defaultdict(set)
        for s, _, _ in self.screens:
            for e in s.get("exits", []):
                if e["to"] in sec_of:
                    leads[s["section"]].add(sec_of[e["to"]])
        for s, ctx, p in self.screens:
            for j, e in enumerate(s.get("exits", [])):
                dest = sec_of.get(e["to"])
                if dest is None or dest == s["section"] or e.get("one_way"):
                    continue
                if s["section"] not in leads[dest]:
                    v.err("E_EXIT_RETURN", ctx, f"{p}/exits/{j}", "no exit of {id} leads back here; mark the exit "
                          "one_way if that is meant", id=Id(dest))

    def _check_look(self):
        """D-078: the same material reads the same in every area (art/materials/village-look.json)."""
        v = self.v
        sections = {s["id"]: (ctx, p) for s, ctx, p in self.sections}
        try:
            materials = village_look.load()["materials"]
        except (OSError, ValueError, KeyError):
            return
        for name, mat in materials.items():
            for sf in mat["surfaces"]:
                pack, rel = sf["image"].split(":", 1)
                ctx, p = sections.get(sf["section"], (None, None))
                if ctx is None or ctx.pack.id != pack:
                    continue
                img = v.art.image(ctx.pack, rel)
                m = village_look.measure(img, sf["box"]) if img is not None else None
                if m is None:
                    v.warn("W_LOOK_BOX", ctx, p, "the {name} box {box} is off its image or empty: measure it again in "
                           "art/materials/village-look.json", name=name, box=sf["box"])
                    continue
                missed = village_look.misses(m, mat["limits"])
                known = sf.get("miss", [])
                new = [k for k in missed if k not in known]
                if new:
                    v.warn("W_LOOK_MATERIAL", ctx, p, "{name} in box {box} does not match the village look ({what}): "
                           "ART_STANDARDS section 13", name=name, box=sf["box"],
                           what=", ".join(f"{k} {m[k]:.2f}" for k in new))
                elif known and not missed:
                    v.warn("W_LOOK_STALE", ctx, p, "{name} in box {box} now matches the village look; remove its miss "
                           "and fix from art/materials/village-look.json", name=name, box=sf["box"])

    def _style_areas(self):
        if getattr(self, "_styles", None) is None:
            try:
                self._styles = riverside.load("areas.json")["areas"]
            except (OSError, ValueError, KeyError):
                self._styles = {}
        return self._styles

    def _outdoor(self, section):
        """Outdoor areas are judged whole against the riverside; rooms keep the painting limits of edges.py.
        Outdoor: listed in art/style/areas.json, or any of its screens has a night_glow layer (rooms have none)."""
        if getattr(self, "_glowing", None) is None:
            self._glowing = {s["section"] for s, _, _ in self.screens if s.get("night_glow")}
        return section in self._style_areas() or section in self._glowing

    def _check_style(self, by_section):
        """D-063: every outdoor area, composed at game size, against the riverside's limits."""
        v = self.v
        try:
            limits = riverside.load("limits.json")["whole_painting"]
        except (OSError, ValueError, KeyError):
            return
        props = defaultdict(list)
        for pr, _, _ in self.props:
            props[pr["section"]].append(pr)
        for section, items in by_section.items():
            if not self._outdoor(section):
                continue
            ctx, p = items[0][1], items[0][2]
            img = riverside.compose([s for s, _, _ in items], props[section], lambda rel: v.art.image(ctx.pack, rel))
            if img is None or img.width < riverside.MIN_AREA[0] or img.height < riverside.MIN_AREA[1]:
                continue
            m = riverside.measure(img)
            missed = riverside.misses(m, limits)
            known = self._style_areas().get(section, {}).get("miss", [])
            new = [k for k in missed if k not in known]
            if new:
                v.warn("W_STYLE_AREA", ctx, p, "{id} is outside the riverside's limits ({what}): stop until Matt has "
                       "looked at it beside its neighbours (ART_STANDARDS section 9)", id=Id(section),
                       what=", ".join(f"{k} {m[k]}, allowed {limits[k]['allowed'][0]} to {limits[k]['allowed'][1]}"
                                      for k in new))
            gone = [k for k in known if k not in missed]
            if gone:
                v.warn("W_STYLE_STALE", ctx, p, "{id} is now inside the riverside's limits for {what}; remove it from "
                       "art/style/areas.json", id=Id(section), what=", ".join(gone))

    def edge_audit(self):
        """Known misses from the T-41 audit (art/edges/audit.json): '<pack>:<image>' -> problem kinds. They are
        tracked in the audit's fix plan instead of warning on every run, until their batch is fixed."""
        if getattr(self, "_edge_audit", None) is None:
            try:
                self._edge_audit = json.loads(EDGE_AUDIT.read_text(encoding="utf-8")).get("images", {})
            except (OSError, ValueError):
                self._edge_audit = {}
        return self._edge_audit

    def _check_edges(self, img, ctx, ptr, rel, painting=False, kind=None):
        """D-063: edges and shading of props and rooms (docs/ART_STANDARDS.md section 9)."""
        code = "W_PAINTED_EDGE" if painting else "W_PROP_EDGE"
        found = edges.problems(edges.measure(img), painting=painting, kind=kind)
        known = self.edge_audit().get(f"{ctx.pack.id}:{rel}")
        if known is not None:
            entry = known.get("miss", []) if isinstance(known, dict) else known
            if not found:
                self.v.warn("W_EDGE_AUDIT_STALE", ctx, ptr, "image now meets the edge standard; remove it from "
                            "art/edges/audit.json")
            found = [(k, m) for k, m in found if k not in entry]
        for _, msg in found:
            self.v.warn(code, ctx, ptr, "{msg} (edge standard, ART_STANDARDS section 9)", msg=msg)

    def _check_glow(self, img, ctx, rp):
        """Night light standard (D-073): lit shapes are whole and opaque, soft light is faint and smooth,
        nothing in between, no stray pixels, no ragged edges."""
        found = glow_faults(np.asarray(img)[..., 3])
        for code, (n, at) in found.items():
            self.v.err(code, ctx, rp, GLOW_FAULTS[code], n=n, x=at[0], y=at[1])

    def _check_density(self, img, ctx, rp):
        """T-38: a painting with a part made of 2x2 (or larger) blocks has a scaled asset in it (mixels)."""
        for box, k, n in density.merge_boxes(density.scaled_windows(img)):
            self.v.warn("W_PAINTED_DENSITY", ctx, rp, "art in box {box} is drawn in {kx}x{ky} blocks ({n} windows): "
                        "a scaled part (mixels)", box=f"{box[0]},{box[1]}-{box[2]},{box[3]}", kx=k[0], ky=k[1], n=n)

    def _check_signs(self, s, ctx, p, palette, walk):
        """D-058: the Spanish text fits its rect in the sign font, every letter has a glyph, the ink is a
        palette colour, the blank face is really there, and the letters are not mostly hidden."""
        v = self.v
        w, h = s["size"]
        painting = None
        for j, sg in enumerate(s.get("signs", [])):
            sp = f"{p}/signs/{j}"
            x0, y0, x1, y1 = _rect(sg["rect"])
            if x0 < 0 or y0 < 0 or x1 > w or y1 > h or sg["rect"]["w"] <= 0 or sg["rect"]["h"] <= 0:
                v.err("E_PAINTED_BOUNDS", ctx, sp + "/rect", "sign rect is outside the screen")
                continue
            if "read_at" in sg and not self._open(walk, sg["read_at"]):
                v.err("E_PAINTED_BLOCKED", ctx, sp + "/read_at", "reading spot is not on open ground")
            if palette is not None and sign_text.hex_rgb(sg["ink"]) not in palette:
                v.err("E_SIGN_INK", ctx, sp + "/ink", "ink colour is outside the palette")
            if "board" in sg:
                if sg.get("surface"):
                    v.err("E_SIGN_BOARD", ctx, sp + "/board", "a sign on its own board has no painted surface")
                if x0 < 2 or y0 < 2 or x1 > w - 2 or y1 > h - 2:
                    v.err("E_PAINTED_BOUNDS", ctx, sp + "/board", "the board (rect plus 2 px) is outside the screen")
                if palette is not None and any(sign_text.hex_rgb(sg["board"][k]) not in palette for k in ("fill", "edge")):
                    v.err("E_SIGN_BOARD", ctx, sp + "/board", "board colour is outside the palette")
            text = v.string_values.get(sign_text.PRIMARY_LOCALE, {}).get(sg["text"])
            if text is None:
                continue  # E_STRING_MISSING from the text checks
            if not text.strip():
                v.err("E_SIGN_EMPTY", ctx, sp + "/text", "sign text {id} is blank", id=Id(sg["text"]))
                continue
            if sign_text.font() is None:
                continue
            n = sign_text.missing_glyphs("\n".join(sign_text.shown_lines(text, sg.get("case", "as_is"))))
            if n:
                v.err("E_SIGN_GLYPH", ctx, sp + "/text", "{n} characters of {id} have no glyph in the sign font",
                      n=n, id=Id(sg["text"]))
            lines = sign_text.shown_lines(text, sg.get("case", "as_is"))
            ink = sign_text.ink_mask(lines, sg["rect"], (w, h), sg.get("scale", 1), sg.get("align", "center"))
            total = int(ink.sum())
            inside = int(ink[y0:y1, x0:x1].sum())
            if inside < total:
                v.err("E_SIGN_FIT", ctx, sp, "{n} px of the letters of {id} fall outside the sign rect",
                      n=total - inside, id=Id(sg["text"]))
            if not sg.get("surface"):
                continue
            if painting is None:
                img = v.art.image(ctx.pack, s["image"])
                if img is None or img.size != (w, h):
                    break
                painting = np.array(img.convert("RGB"))
            face = np.zeros((h, w), dtype=bool)
            for c in sg["surface"]:
                face |= (painting == sign_text.hex_rgb(c)).all(axis=2)
            if not face[y0:y1, x0:x1].any():
                v.err("E_SIGN_SURFACE", ctx, sp + "/surface", "no pixel of the sign rect has a surface colour")
                continue
            hidden = int((ink & ~face).sum())
            if total and hidden / total > SIGN_HIDDEN:
                v.warn("W_SIGN_HIDDEN", ctx, sp, "{n} of {m} letter pixels of {id} fall off the blank face",
                       n=hidden, m=total, id=Id(sg["text"]))

    @staticmethod
    def _open(mask, pt):
        x, y = int(pt[0]), int(pt[1])
        return 0 <= y < mask.shape[0] and 0 <= x < mask.shape[1] and bool(mask[y, x])

    def ground_mask(self, s):
        w, h = s["size"]
        img = Image.new("1", (w, h), 0)
        draw = ImageDraw.Draw(img)
        for poly in s["ground"]:
            draw.polygon([tuple(pt) for pt in poly], fill=1)
        return np.array(img, dtype=bool)

    def walk_mask(self, s):
        """Open ground: inside the walk outline, outside solids and solid spots. Screen-local pixels."""
        if s["id"] in self._masks:
            return self._masks[s["id"]]
        m = self.ground_mask(s)
        for r in s.get("solids", []):
            x0, y0, x1, y1 = _rect(r)
            m[max(0, y0):max(0, y1), max(0, x0):max(0, x1)] = False
        for sp in s.get("spots", []):
            if sp.get("solid"):
                x, y = sp["at"]
                m[max(0, y - 7):max(0, y + 7), max(0, x - 12):max(0, x + 12)] = False
        self._masks[s["id"]] = m
        return m

    # ------------------------------------------------------------------ section reachability
    def _check_reach(self, section, items):
        v = self.v
        x0 = min(s["origin"][0] for s, _, _ in items)
        y0 = min(s["origin"][1] for s, _, _ in items)
        x1 = max(s["origin"][0] + s["size"][0] for s, _, _ in items)
        y1 = max(s["origin"][1] + s["size"][1] for s, _, _ in items)
        full = np.zeros((y1 - y0, x1 - x0), dtype=bool)
        for s, _, _ in items:
            ox, oy = s["origin"][0] - x0, s["origin"][1] - y0
            m = self.walk_mask(s)
            full[oy:oy + m.shape[0], ox:ox + m.shape[1]] |= m
        gh, gw = full.shape[0] // GRID, full.shape[1] // GRID
        grid = full[:gh * GRID, :gw * GRID].reshape(gh, GRID, gw, GRID).any(axis=(1, 3))

        def cell(s, pt):
            return (int(pt[1] + s["origin"][1] - y0) // GRID, int(pt[0] + s["origin"][0] - x0) // GRID)

        starts = [(s, sp) for s, _, _ in items for sp in s.get("spawns", [])]
        if not starts:
            s, ctx, p = items[0]
            v.warn("W_PAINTED_NO_SPAWN", ctx, p, "section has no spawn, so reachability is not checked")
            return
        s0, sp0 = starts[0]
        r, c = cell(s0, sp0["at"])
        if not (0 <= r < gh and 0 <= c < gw and grid[r, c]):
            return  # blocked spawn already reported
        reach = np.zeros_like(grid)
        reach[r, c] = True
        while True:
            grown = reach.copy()
            grown[1:, :] |= reach[:-1, :]
            grown[:-1, :] |= reach[1:, :]
            grown[:, 1:] |= reach[:, :-1]
            grown[:, :-1] |= reach[:, 1:]
            grown &= grid
            if (grown == reach).all():
                break
            reach = grown

        def reached(s, pt, radius=0):
            rr, cc = cell(s, pt)
            k = radius // GRID
            win = reach[max(0, rr - k):rr + k + 1, max(0, cc - k):cc + k + 1]
            return bool(win.any())

        for s, ctx, p in items:
            for j, sp in enumerate(s.get("spawns", [])):
                if self._open(self.walk_mask(s), sp["at"]) and not reached(s, sp["at"]):
                    v.err("E_PAINTED_UNREACHABLE", ctx, f"{p}/spawns/{j}", "spawn {loc} cannot be reached",
                          loc=Local(sp["id"]))
            for j, sp in enumerate(s.get("spots", [])):
                if not reached(s, sp["at"], SPOT_REACH if sp.get("solid") else 0):
                    v.err("E_PAINTED_UNREACHABLE", ctx, f"{p}/spots/{j}", "spot {loc} cannot be reached",
                          loc=Local(sp["id"]))
            for j, e in enumerate(s.get("exits", [])):
                rx0, ry0, rx1, ry1 = _rect(e["rect"])
                (r0, c0), (r1, c1) = cell(s, (rx0, ry0)), cell(s, (rx1, ry1))
                if not reach[max(0, r0):r1 + 1, max(0, c0):c1 + 1].any():
                    v.err("E_PAINTED_UNREACHABLE", ctx, f"{p}/exits/{j}", "exit {loc} cannot be reached",
                          loc=Local(e["id"]))

    # ------------------------------------------------------------------ walk paths (docs/painted/walk-paths.md)
    def _check_walk_paths(self, section, items):
        """Walks the section as the game does and warns where the outline and the picture disagree. Findings kept on
        purpose are listed in art/walk/accepted.json."""
        v = self.v
        s, ctx, p = items[0]
        if any(not poly for scr, _, _ in items for poly in scr["ground"]):
            return
        area = walk_paths.Section([scr for scr, _, _ in items],
                                  [pr for pr, pctx, _ in self.props if pr["section"] == section and pctx.pack is ctx.pack],
                                  lambda rel: v.art.image(ctx.pack, rel))
        if not area.reached.any():
            return      # no spawn on open ground: reported above
        new, stale = walk_paths.split_accepted(area.findings(), self.walk_accepted().get(section, []))
        for f in new:
            v.warn("W_WALK_" + f.check.upper(), ctx, p + "/ground", "{id}: " + WALK_SAY[f.check], id=Id(section), n=f.n,
                   box="{},{}-{},{}".format(*f.box), loc=Local(f.name.replace(" ", "_") or "-"))
        if area.complete:
            for a in stale:
                v.warn("W_WALK_STALE", ctx, p + "/ground", "{id}: nothing matches the accepted {check} at {at} any more; "
                       "remove it from art/walk/accepted.json", id=Id(section), check=a["check"],
                       at="{},{}".format(*a["at"]))

    def walk_accepted(self):
        if getattr(self, "_walk_accepted", None) is None:
            try:
                self._walk_accepted = json.loads(WALK_ACCEPTED.read_text(encoding="utf-8")).get("sections", {})
            except (OSError, ValueError):
                self._walk_accepted = {}
        return self._walk_accepted

    # ------------------------------------------------------------------ plan placements
    def _check_placements(self, by_section):
        v = self.v
        for s, ctx, p in self.sections:
            spots = {sp.get("placement") for sc, _, _ in by_section.get(s["id"], []) for sp in sc.get("spots", [])}
            planned = {n["ref"] for n in s.get("needs", [])}
            if s["status"] in DONE:
                for j, n in enumerate(s.get("needs", [])):
                    if n.get("placed", True) and n["ref"] not in spots:
                        v.err("E_PLAN_UNPLACED", ctx, f"{p}/needs/{j}", "{id} has no spot in this section",
                              id=Id(n["ref"]))
            for sc, sctx, sp_ in by_section.get(s["id"], []):
                for j, spot in enumerate(sc.get("spots", [])):
                    if "placement" in spot and spot["placement"] not in planned:
                        v.warn("W_PAINTED_UNPLANNED", sctx, f"{sp_}/spots/{j}/placement",
                               "{id} is not a need of this section", id=Id(spot["placement"]))

    # ------------------------------------------------------------------ joins
    def _edge_profile(self, s, edge, overlap, mask=None):
        """Walkable pixels along the middle line of the shared strip of screen s on the given edge."""
        m = self.ground_mask(s) if mask is None else mask
        w, h = s["size"]
        half = overlap // 2
        if edge == "east":
            return m[:, min(w - 1, w - overlap + half)]
        if edge == "west":
            return m[:, min(w - 1, half)]
        if edge == "south":
            return m[min(h - 1, h - overlap + half), :]
        return m[min(h - 1, half), :]

    def _check_joins(self):
        v = self.v
        opposite = {"east": "west", "west": "east", "north": "south", "south": "north"}
        for jn, ctx, p in self.joins:
            ends = []
            for key in ("a", "b"):
                painted = self._def(jn[key], "screen")
                ends.append(painted or self.slots.get(jn[key]))
                if ends[-1] is None:
                    v.err("E_REF_MISSING", ctx, f"{p}/{key}", "{id} is neither a painted screen nor a planned slot",
                          id=Id(jn[key]))
                elif painted is not None:
                    v.used_ids.add(jn[key])
            a, b = ends
            if a is None or b is None:
                continue
            ov = jn.get("overlap", 32)
            edge = jn["edge"]
            aw, ah = a["size"]
            bw, bh = b["size"]
            if a["section"] == b["section"]:
                ax, ay = a["origin"]
                want = {"east": (ax + aw - ov, ay), "west": (ax - bw + ov, ay),
                        "south": (ax, ay + ah - ov), "north": (ax, ay - bh + ov)}[edge]
                if tuple(b["origin"]) != want:
                    v.err("E_JOIN_GEOMETRY", ctx, p, "{b} sits at {got}, the join puts it at {want}",
                          b=Id(jn["b"]), got=f"{b['origin'][0]},{b['origin'][1]}", want=f"{want[0]},{want[1]}")
            if "ground" not in a or "ground" not in b:
                continue  # not painted yet: only the geometry can be checked
            pa = self._edge_profile(a, edge, ov)
            pb = self._edge_profile(b, opposite[edge], ov)
            n = min(len(pa), len(pb))
            diff = int((pa[:n] != pb[:n]).sum())
            if diff > JOIN_TOLERANCE:
                v.err("E_JOIN_WALK", ctx, p, "walk outlines of {a} and {b} disagree on {n} px of the shared edge",
                      a=Id(jn["a"]), b=Id(jn["b"]), n=diff)
            if "walk" in jn:
                want = np.zeros(n, dtype=bool)
                for lo, hi in jn["walk"]:
                    want[max(0, lo):max(0, min(n, hi))] = True
                for side, prof in (("a", pa), ("b", pb)):
                    d2 = int((prof[:n] != want).sum())
                    if d2 > JOIN_TOLERANCE:
                        v.err("E_JOIN_LEDGER", ctx, p + "/walk",
                              "screen {side} walk outline differs from the ledger on {n} px", side=side, n=d2)
            length = ah if edge in ("east", "west") else aw
            for j, ln in enumerate(jn.get("lines", [])):
                if not 0 <= ln["at"] <= length:
                    v.err("E_PAINTED_BOUNDS", ctx, f"{p}/lines/{j}/at", "line is outside the shared edge")
            for j, cr in enumerate(jn.get("crossings", [])):
                if not 0 <= cr["at"] <= length:
                    v.err("E_PAINTED_BOUNDS", ctx, f"{p}/crossings/{j}/at", "crossing is outside the shared edge")
