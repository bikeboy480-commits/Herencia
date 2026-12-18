"""Routine checks (docs/routines.md, D-057): clocks, crowds, steps, places, ground and crowd limits.

Reports carry codes, IDs, local IDs, counts and coordinates only, never content text.
"""
from __future__ import annotations

import re

import numpy as np

from . import people as ppl
from .model import Id, Local, pointer

# Limits when game/config/tuning.json has no `crowds` section (engine defaults match).
DEFAULT_LIMITS = {"max_talkable_per_screen": 3, "max_people_per_screen": 12}
TILE = 32
VIEW = (640, 360)
DIRS = ("up", "down", "left", "right")
# Steps a painted section runs (game/scenes/painted_square/square_screen.gd); maps run them all.
PAINTED_OPS = {"go", "wait", "work", "look", "say", "enter"}
PERSON = (12, 7)       # half width and half depth a person takes on painted ground
PATH_SLACK = 4         # px of a straight walk that may leave open ground before it is reported
GRID = 2               # painted reachability grid, pixels per cell


def _num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _pos(x):
    return _num(x) and x > 0


def _key(x):
    return isinstance(x, str) and re.fullmatch(r"[a-z][a-z0-9_]*(\.[a-z0-9_]+)+", x) is not None


def _local(x):
    return isinstance(x, str) and re.fullmatch(r"[a-z0-9_]+", x) is not None


def _color(x):
    return isinstance(x, str) and re.fullmatch(r"#[0-9a-f]{6}", x) is not None


def _point(x):
    return isinstance(x, list) and len(x) == 2 and all(isinstance(v, int) and not isinstance(v, bool) and v >= 0
                                                       for v in x)


# op -> (required argument checks, optional argument checks)
OPS = {
    "go": ((lambda a: _point(a) or _local(a),), ()),
    "wait": ((_pos,), ()),
    "work": ((_pos,), ()),
    "look": ((lambda a: a in DIRS,), ()),
    "carry": ((lambda a: a == "" or _local(a),), (_color,)),
    "say": ((_key,), ()),
    "enter": ((_pos,), ()),
    "reply": ((_key,), ()),
    "signal": ((_local,), ()),
    "await": ((_local, _pos), ()),
    "near": ((_pos, _pos), ()),
    "drop": ((_num, _num), ()),
    "lamp": ((lambda a: isinstance(a, int) and not isinstance(a, bool) and a >= 0,), ()),
    "dialogue": ((_key,), ()),
    "chase": ((_local, _pos), ()),
}


class RoutineChecker:
    def __init__(self, validator):
        self.v = validator
        self.clocks: list[tuple] = []
        self.crowds: list[tuple] = []   # (crowd, ctx, ptr)

    # ------------------------------------------------------------------ walking (refs and shapes)
    def walk(self, ctx_for, d):
        v = self.v
        for i, c in enumerate(d.get("clocks", [])):
            ctx, p = ctx_for(c["id"]), pointer("clocks", i)
            self.clocks.append((c, ctx, p))
            seen, last = set(), -1.0
            for j, ph in enumerate(c["phases"]):
                if ph["name"] in seen:
                    v.err("E_LOCAL_DUPLICATE", ctx, f"{p}/phases/{j}/name", "phase {loc} is defined twice",
                          loc=Local(ph["name"]))
                seen.add(ph["name"])
                if ph["at"] <= last:
                    v.err("E_ROUTINE_CLOCK", ctx, f"{p}/phases/{j}/at", "phases must start in order through the day")
                last = ph["at"]
        for i, cr in enumerate(d.get("crowds", [])):
            ctx, p = ctx_for(cr["id"]), pointer("crowds", i)
            self.crowds.append((cr, ctx, p))
            v.ref(("clock",), cr["clock"], ctx, p + "/clock")
            if "map" in cr:
                v.ref(("map",), cr["map"], ctx, p + "/map")
            painted = "section" in cr
            ids = set()
            for group in ("people", "creatures"):
                for j, it in enumerate(cr.get(group, [])):
                    if it["id"] in ids:
                        v.err("E_LOCAL_DUPLICATE", ctx, f"{p}/{group}/{j}/id", "{loc} is defined twice in this crowd",
                              loc=Local(it["id"]))
                    ids.add(it["id"])
            if painted and cr.get("creatures"):
                v.err("E_ROUTINE_UNSUPPORTED", ctx, p + "/creatures", "painted sections do not run creatures yet")
            signals = {s[1] for pe in cr.get("people", []) for steps in pe["routine"].values() for s in steps
                       if s[0] == "signal" and len(s) > 1}
            for j, pe in enumerate(cr.get("people", [])):
                self._walk_person(cr, pe, ctx, f"{p}/people/{j}", ids, signals, painted)
            for j, c in enumerate(cr.get("creatures", [])):
                cp = f"{p}/creatures/{j}"
                v.ref(("character",), c["character"], ctx, cp + "/character")
                if "sprite" in c:
                    v.ref(("sprite",), c["sprite"], ctx, cp + "/sprite")
                if "prey" in c and c["prey"] not in ids:
                    v.err("E_LOCAL_MISSING", ctx, cp + "/prey", "{loc} is not in this crowd", loc=Local(c["prey"]))

    def _walk_person(self, cr, pe, ctx, p, ids, signals, painted):
        v = self.v
        if "character" in pe:
            v.ref(("character",), pe["character"], ctx, p + "/character")
        if "sprite" in pe:
            v.ref(("sprite",), pe["sprite"], ctx, p + "/sprite")
        elif "character" not in pe:
            v.err("E_ROUTINE_SPRITE", ctx, p, "person {loc} has neither a sprite nor a character", loc=Local(pe["id"]))
        if "dialogue" in pe:
            v.ref(("dialogue",), pe["dialogue"], ctx, p + "/dialogue")
        if "greet" in pe:
            v.text(pe["greet"], ctx, p + "/greet")
        self._where(cr, pe["start"], ctx, p + "/start")
        for phase, steps in pe["routine"].items():
            heard = False
            for k, s in enumerate(steps):
                sp = f"{p}/routine/{pointer(phase)[1:]}/{k}"
                op, args = s[0], s[1:]
                need, opt = OPS[op]
                if not (len(need) <= len(args) <= len(need) + len(opt)) or not all(
                        chk(a) for chk, a in zip(need + opt, args)):
                    v.err("E_ROUTINE_STEP", ctx, sp, "{op} step has the wrong arguments", op=op)
                    continue
                if painted and op not in PAINTED_OPS:
                    v.err("E_ROUTINE_UNSUPPORTED", ctx, sp, "painted sections do not run {op} steps yet", op=op)
                if op == "go":
                    self._where(cr, args[0], ctx, sp + "/1")
                    if pe.get("speed", 50) <= 0:
                        v.err("E_ROUTINE_SPEED", ctx, sp, "person {loc} has speed 0 but walks", loc=Local(pe["id"]))
                elif op in ("say", "reply"):
                    v.text(args[0], ctx, sp + "/1")
                    if op == "reply" and not heard:
                        v.warn("W_ROUTINE_REPLY", ctx, sp, "reply comes before any await, so it is never said")
                elif op == "dialogue":
                    v.ref(("dialogue",), args[0], ctx, sp + "/1")
                elif op == "enter" and pe.get("required"):
                    v.warn("W_ROUTINE_REQUIRED", ctx, sp, "required contact {loc} never goes indoors; step is ignored",
                           loc=Local(pe["id"]))
                elif op == "await":
                    heard = True
                    if args[0] not in signals:
                        v.warn("W_ROUTINE_SIGNAL", ctx, sp + "/1", "nobody in this crowd sends {loc}",
                               loc=Local(args[0]))
                elif op == "chase" and (args[0] not in ids or args[0] == pe["id"]):
                    v.err("E_LOCAL_MISSING", ctx, sp + "/1", "{loc} is not another member of this crowd",
                          loc=Local(args[0]))

    def _where(self, cr, w, ctx, ptr):
        if isinstance(w, str) and w not in cr.get("places", {}):
            self.v.err("E_ROUTINE_PLACE", ctx, ptr, "place {loc} is not defined in this crowd", loc=Local(w))

    # ------------------------------------------------------------------ checks after refs resolve
    def check(self):
        v = self.v
        limits = dict(DEFAULT_LIMITS)
        limits.update({k: val for k, val in v.tuning_crowds.items() if k in DEFAULT_LIMITS})
        targets = {}
        for cr, ctx, p in self.crowds:
            target = cr.get("map") or cr["section"]
            if target in targets:
                v.err("E_ROUTINE_TARGET", ctx, p, "{id} already has crowd {other}", id=Id(target),
                      other=Id(targets[target]))
            targets.setdefault(target, cr["id"])
            clock = self._def(cr["clock"], "clock")
            if clock is not None:
                names = {"day"} | {ph["name"] for ph in clock.get("phases", [])}
                for j, pe in enumerate(cr.get("people", [])):
                    for phase in pe["routine"]:
                        if phase not in names:
                            v.err("E_ROUTINE_PHASE", ctx, f"{p}/people/{j}/routine",
                                  "{loc} is not a part of the day on {id}", loc=Local(phase), id=Id(cr["clock"]))
            for j, pe in enumerate(cr.get("people", [])):
                if "sprite" not in pe and "character" in pe:
                    ch = self._def(pe["character"], "character")
                    if ch is not None and "sprite" not in ch:
                        v.err("E_ROUTINE_SPRITE", ctx, f"{p}/people/{j}", "neither person {loc} nor its character has a sprite",
                              loc=Local(pe["id"]))
            if "map" in cr:
                space = self._map_space(cr["map"])
            else:
                space = self._section_space(cr, ctx, p)
            if space is not None:
                self._check_ground(cr, ctx, p, space)
                if space["kind"] == "section":
                    self._check_people_art(cr, ctx, p, space)
                self._check_limits(cr, ctx, p, space, limits)

    def _def(self, ident, typ):
        d = self.v.defs.get(ident)
        return d.data if d is not None and d.type == typ else None

    # ------------------------------------------------------------------ spaces
    def _map_space(self, map_id):
        m = self._def(map_id, "map")
        if m is None:
            return None  # reported by the reference check
        from .semantic import map_walkable_chars
        rows = m["terrain"]
        walkable = map_walkable_chars(m)
        blocked = self.v.map_blocked.get(map_id, set())
        h, w = len(rows), max(len(r) for r in rows)
        grid = np.zeros((h, w), dtype=bool)
        for y, row in enumerate(rows):
            for x, ch in enumerate(row):
                grid[y, x] = ch in walkable and (x, y) not in blocked
        view = (VIEW[0] // TILE, VIEW[1] // TILE)
        windows = [(x, y, view[0], view[1]) for y in range(0, max(1, h - view[1] + 1), view[1] // 2)
                   for x in range(0, max(1, w - view[0] + 1), view[0] // 2)]
        return {"kind": "map", "open": grid, "bounds": (w, h), "scale": 1, "windows": windows, "spots": []}

    def _section_space(self, cr, ctx, p):
        v = self.v
        pc = v.painted
        screens = [s for s, _, _ in pc.screens if s["section"] == cr["section"]]
        if pc.plan_loaded:
            target = v.defs.get(cr["section"])
            if target is None or target.type != "section":
                v.err("E_REF_MISSING", ctx, p + "/section", "{id} is not a section", id=Id(cr["section"]))
            v.used_ids.add(cr["section"])
        if not screens:
            v.err("E_ROUTINE_TARGET", ctx, p + "/section", "section {id} has no painted screens", id=Id(cr["section"]))
            return None
        w = max(s["origin"][0] + s["size"][0] for s in screens)
        h = max(s["origin"][1] + s["size"][1] for s in screens)
        full = np.zeros((h, w), dtype=bool)
        spots = []
        for s in screens:
            ox, oy = s["origin"]
            m = pc.walk_mask(s)
            full[oy:oy + m.shape[0], ox:ox + m.shape[1]] |= m
            for sp in s.get("spots", []):
                if sp.get("solid"):
                    spots.append((ox + sp["at"][0], oy + sp["at"][1]))
        windows = [(s["origin"][0], s["origin"][1], s["size"][0], s["size"][1]) for s in screens]
        boxes = [bx for s in screens for bx in ppl.building_boxes(s.get("buildings", []), s["origin"])]
        arts = []
        for pr, pctx, _ in pc.props:
            if pr["section"] == cr["section"] and pr.get("layer", "ground") == "ground":
                img = v.art.image(pctx.pack, pr["image"])
                arts.append((pr["id"], ppl.prop_art(img, pr["at"]) if img is not None else None))
        return {"kind": "section", "open": full, "bounds": (w, h), "scale": GRID, "windows": windows, "spots": spots,
                "buildings": boxes, "props": arts}

    @staticmethod
    def _on_spot(space, pt):
        return any(abs(pt[0] - x) < PERSON[0] and abs(pt[1] - y) < PERSON[1] for x, y in space["spots"])

    def _open(self, space, pt):
        x, y = pt
        g = space["open"]
        if not (0 <= y < g.shape[0] and 0 <= x < g.shape[1]):
            return None
        return bool(g[y, x]) or self._on_spot(space, pt)

    def _reach(self, space, pt, cache):
        """Open cells connected to pt (cached per connected part)."""
        s = space["scale"]
        g = space["open"]
        if s > 1:
            gh, gw = g.shape[0] // s, g.shape[1] // s
            key = "_coarse"
            if key not in space:
                space[key] = g[:gh * s, :gw * s].reshape(gh, s, gw, s).any(axis=(1, 3))
            g = space[key]
        r, c = min(pt[1] // s, g.shape[0] - 1), min(pt[0] // s, g.shape[1] - 1)
        for part in cache:
            if part[r, c]:
                return part
        if not g[r, c]:
            # a person on a solid spot starts just off it: grow from the open cells around
            win = np.zeros_like(g)
            win[max(0, r - 10 // s):r + 10 // s + 1, max(0, c - 14 // s):c + 14 // s + 1] = True
            reach = win & g
            if not reach.any():
                return None
        else:
            reach = np.zeros_like(g)
            reach[r, c] = True
        while True:
            grown = reach.copy()
            grown[1:, :] |= reach[:-1, :]
            grown[:-1, :] |= reach[1:, :]
            grown[:, 1:] |= reach[:, :-1]
            grown[:, :-1] |= reach[:, 1:]
            grown &= g
            if (grown == reach).all():
                break
            reach = grown
        cache.append(reach)
        return reach

    def _reached(self, space, part, pt):
        s = space["scale"]
        r, c = pt[1] // s, pt[0] // s
        if 0 <= r < part.shape[0] and 0 <= c < part.shape[1] and part[r, c]:
            return True
        if self._on_spot(space, pt):
            k = 14 // s
            return bool(part[max(0, r - k):r + k + 1, max(0, c - k):c + k + 1].any())
        return False

    # ------------------------------------------------------------------ ground
    def _check_ground(self, cr, ctx, p, space):
        v = self.v
        places = cr.get("places", {})
        noun = "cell" if space["kind"] == "map" else "point"

        def point_ok(pt, ptr):
            ok = self._open(space, pt)
            if ok is None:
                v.err("E_ROUTINE_BOUNDS", ctx, ptr, "{noun} {x},{y} is outside the {k}", noun=noun, x=pt[0], y=pt[1],
                      k=space["kind"])
                return False
            if not ok:
                v.err("E_ROUTINE_BLOCKED", ctx, ptr, "{noun} {x},{y} is not open ground", noun=noun, x=pt[0], y=pt[1])
                return False
            return True

        good_places = {}
        for name, pts in places.items():
            good_places[name] = [pt for k, pt in enumerate(pts)
                                 if point_ok(pt, f"{p}/places/{pointer(name)[1:]}/{k}")]
        cache = []
        for j, pe in enumerate(cr.get("people", [])):
            pp = f"{p}/people/{j}"
            starts = self._points(pe["start"], good_places)
            if isinstance(pe["start"], list) and not point_ok(pe["start"], pp + "/start"):
                continue
            if not starts:
                continue
            part = self._reach(space, starts[0], cache)
            for phase, steps in pe["routine"].items():
                # Other parts of the day begin wherever the last part left the person; painted sections
                # find their way from there (D-072), so only `day` is walked from the start point.
                at = starts[0] if isinstance(pe["start"], list) and (phase == "day" or space["kind"] == "map") else None
                walk = []
                for k, s in enumerate(steps):
                    if s[0] != "go" or len(s) != 2 or not (_point(s[1]) or _local(s[1])):
                        continue
                    sp = f"{pp}/routine/{pointer(phase)[1:]}/{k}/1"
                    if isinstance(s[1], list):
                        if not point_ok(s[1], sp):
                            at = None
                            continue
                        targets = [s[1]]
                    else:
                        targets = good_places.get(s[1], [])
                    for t in targets:
                        if part is not None and not self._reached(space, part, t):
                            v.err("E_ROUTINE_UNREACHABLE", ctx, sp, "person {loc} cannot walk to {x},{y}",
                                  loc=Local(pe["id"]), x=t[0], y=t[1])
                    if isinstance(s[1], list):
                        walk.append((at, s[1], sp))
                        at = s[1]
                    else:
                        at = None
                if space["kind"] == "section":
                    if walk and isinstance(pe["start"], list) and walk[0][0] is not None and at is not None:
                        walk.append((at, walk[0][1], f"{pp}/routine/{pointer(phase)[1:]}"))  # the loop back
                    seen = set()
                    for a, b, sp in walk:
                        if a is not None and a != b and (tuple(a), tuple(b)) not in seen:
                            seen.add((tuple(a), tuple(b)))
                            off = self._off_ground(space, a, b)
                            if off > PATH_SLACK:
                                v.warn("W_ROUTINE_PATH", ctx, sp,
                                       "straight walk from {ax},{ay} to {bx},{by} crosses {n} px of blocked ground",
                                       ax=a[0], ay=a[1], bx=b[0], by=b[1], n=off)

    # ------------------------------------------------------------------ people and the art (T-37)
    def _check_people_art(self, cr, ctx, p, space):
        """Feet never on a building's wall face or roof (from the screens' building ledgers), even where the walk
        outline is wrong; nobody waits where a prop drawn in front of them hides them."""
        v = self.v
        places = cr.get("places", {})
        for name, pts in places.items():
            for k, pt in enumerate(pts):
                hit = ppl.on_building(pt, space["buildings"])
                if hit:
                    v.err("E_PERSON_ON_BUILDING", ctx, f"{p}/places/{pointer(name)[1:]}/{k}",
                          "point {x},{y} is on the {part} of building {loc}", x=pt[0], y=pt[1], part=hit[1],
                          loc=Local(hit[0]))
        for j, pe in enumerate(cr.get("people", [])):
            pp = f"{p}/people/{j}"
            stands = []   # (point, pointer): where this person stops for a while
            if isinstance(pe["start"], list):
                stands.append((pe["start"], pp + "/start"))
            for phase, steps in pe["routine"].items():
                for k, st in enumerate(steps):
                    if st[0] != "go" or len(st) != 2 or not isinstance(st[1], list):
                        continue
                    sp = f"{pp}/routine/{pointer(phase)[1:]}/{k}/1"
                    hit = ppl.on_building(st[1], space["buildings"])
                    if hit:
                        v.err("E_PERSON_ON_BUILDING", ctx, sp, "person {loc} walks onto the {part} of building {b}",
                              loc=Local(pe["id"]), part=hit[1], b=Local(hit[0]))
                    nxt = steps[k + 1][0] if k + 1 < len(steps) else None
                    if nxt in ("wait", "work", "look", "say"):
                        stands.append((st[1], sp))
            for pt, sp in stands:
                hit = ppl.on_building(pt, space["buildings"])
                if hit and sp.endswith("/start"):
                    v.err("E_PERSON_ON_BUILDING", ctx, sp, "person {loc} starts on the {part} of building {b}",
                          loc=Local(pe["id"]), part=hit[1], b=Local(hit[0]))
                hid = ppl.hidden_by(pt, space["props"])
                if hid:
                    v.warn("W_PERSON_HIDDEN", ctx, sp, "person {loc} stands at {x},{y} where prop {prop} covers "
                           "{pct}% of them", loc=Local(pe["id"]), x=pt[0], y=pt[1], prop=Local(hid[0]),
                           pct=round(100 * hid[1]))

    @staticmethod
    def _points(where, places):
        return [where] if isinstance(where, list) else list(places.get(where, []))

    def _off_ground(self, space, a, b):
        """Pixels of the straight line a -> b that are not open ground (painted people walk straight)."""
        n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))) + 1
        xs = np.linspace(a[0], b[0], n).round().astype(int)
        ys = np.linspace(a[1], b[1], n).round().astype(int)
        g = space["open"]
        inside = (ys >= 0) & (ys < g.shape[0]) & (xs >= 0) & (xs < g.shape[1])
        off = 0
        for x, y, ok in zip(xs, ys, inside):
            if (not ok or not g[y, x]) and not self._on_spot(space, (x, y)):
                off += 1
        return off

    # ------------------------------------------------------------------ crowd limits
    def _check_limits(self, cr, ctx, p, space, limits):
        v = self.v
        places = cr.get("places", {})

        def inside(win, pt):
            x, y, w, h = win
            return x <= pt[0] < x + w and y <= pt[1] < y + h

        people_at, talk_reach = [], []
        for pe in cr.get("people", []):
            starts = self._points(pe["start"], places)
            people_at.append(starts[0] if starts else None)
            if pe.get("dialogue") or any(s[0] == "dialogue" for steps in pe["routine"].values() for s in steps):
                pts = list(starts)
                for steps in pe["routine"].values():
                    for s in steps:
                        if s[0] == "go" and len(s) == 2:
                            pts.extend(self._points(s[1], places))
                talk_reach.append((pe["id"], pts))
        worst_people, worst_talk = 0, 0
        for win in space["windows"]:
            n = sum(1 for pt in people_at if pt is not None and inside(win, pt))
            t = sum(1 for _, pts in talk_reach if any(inside(win, pt) for pt in pts))
            worst_people, worst_talk = max(worst_people, n), max(worst_talk, t)
        if worst_talk > limits["max_talkable_per_screen"]:
            v.err("E_CROWD_TALKABLE", ctx, p + "/people",
                  "{n} talkable people can be on one screen, the limit is {m}", n=worst_talk,
                  m=limits["max_talkable_per_screen"])
        if worst_people > limits["max_people_per_screen"]:
            v.warn("W_CROWD_DENSE", ctx, p + "/people", "{n} people start on one screen, the limit is {m}",
                   n=worst_people, m=limits["max_people_per_screen"])
