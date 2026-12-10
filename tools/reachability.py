#!/usr/bin/env python3
"""Stage checkpoint reachability (D-043): per declared story state, walk the maps and check
that every listed target can be reached and that the safe return point can be reached again.

    python tools/reachability.py [--reveal] [--json] [paths...]

Each checkpoint (`checkpoints/*.json`, spec section 7.12) names a state (flags, counters,
quest stages, encounter outcomes, relationships, story_complete, world mode, day, reentry_ready) and a start
point. Under that fixed state the tool:
- floods the walkable cells of each map from the spawn the player arrives at (terrain `.`, `,`
  and non-solid legend characters (D-049), minus solid authored ground tiles, object tiles with collision, solid objects and
  characters that are present);
- follows exits whose conditions hold and whose cells touch the flooded area, within one realm;
- checks each target: a map is reached, a spawn's cell is flooded, a present placement has a
  flooded cell within talking range, a present object with a dialogue or encounter has a
  flooded cell within inspecting range;
- checks that `return_to` is reachable from every map reached.

It does not search combinations of states: authors list the checkpoints that matter
(withdrawal, refusal, forced wake, reload, post-ending) and the tool proves each one.
Conditions that depend on runtime-only data (learner mastery, Field Guide, encounter meters)
read as false, the pessimistic case for the main path (D-036 keeps those off it anyway).

Spoiler-safe: prints checkpoint IDs, target IDs and codes only; IDs from sealed packs are
hashed unless --reveal. Exit code 1 when a checkpoint fails or the content has validator errors.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import deque
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "validator"))

from herencia_validator.report import _hash  # noqa: E402
from herencia_validator.semantic import Validator, map_walkable_chars  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
DEFAULT_ROOTS = [REPO / "content", REPO.parent / "herencia-content" / "content"]
TILE = 32
TALK_RANGE = 64.0     # movement_test.gd TALK_RANGE
INSPECT_RANGE = 40.0  # movement_test.gd INSPECT_RANGE


class State:
    """A fixed story state, evaluated like GameState.check()."""

    def __init__(self, defs: dict, data: dict):
        self.flags = {k: bool(d.data.get("default", False)) for k, d in defs.items() if d.type == "flag"}
        self.counters = {k: int(d.data.get("default", 0)) for k, d in defs.items() if d.type == "counter"}
        self.flags.update(data.get("flags", {}))
        self.counters.update(data.get("counters", {}))
        self.quests = data.get("quests", {})
        self.outcomes = data.get("encounter_outcomes", {})
        self.relationships = data.get("relationships", {})
        self.story_complete = bool(data.get("story_complete", False))
        self.mode = data.get("world_mode", "waking")
        self.day = int(data.get("day", 1))
        self.reentry_ready = bool(data.get("reentry_ready", False))

    @staticmethod
    def compare(a, cmp, b):
        return {"==": a == b, "!=": a != b, "<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b}.get(cmp, False)

    def check(self, c) -> bool:
        if c is None:
            return True
        op = c.get("op")
        if op == "all":
            return all(self.check(x) for x in c["of"])
        if op == "any":
            return any(self.check(x) for x in c["of"])
        if op == "not":
            return not self.check(c["condition"])
        if op == "flag":
            return self.flags.get(c["flag"], False) == c.get("value", True)
        if op == "counter":
            return self.compare(self.counters.get(c["counter"], 0), c["cmp"], c.get("value", 0))
        if op == "quest_status":
            return self.quests.get(c["quest"], {}).get("status", "inactive") == c["status"]
        if op == "quest_stage":
            q = self.quests.get(c["quest"], {})
            return q.get("status") == "active" and q.get("stage") == c["stage"]
        if op == "encounter_outcome":
            return self.outcomes.get(c["encounter"]) == c["outcome"]
        if op == "relationship":
            return self.compare(self.relationships.get(c["character"], 0), c["cmp"], c.get("value", 0))
        if op == "story_complete":
            return self.story_complete == c.get("value", True)
        if op == "world_mode":
            return self.mode == c["mode"]
        if op == "day":
            return self.compare(self.day, c["cmp"], c.get("value", 1))
        if op == "reentry_ready":
            return self.reentry_ready == c.get("value", True)
        return False  # mastery, guide_unlocked, understanding, meter, observed: runtime only


def rect_cells(cell, size):
    w, h = size or [1, 1]
    return {(cell[0] + x, cell[1] + y) for x in range(w) for y in range(h)}


def feet(cell):
    return (cell[0] * TILE + TILE / 2, (cell[1] + 1) * TILE - 6)


class Walker:
    def __init__(self, v: Validator):
        self.v = v
        self.maps = {k: d.data for k, d in v.defs.items() if d.type == "map"}

    def tiles_of(self, m):
        ts = self.v.defs.get(m.get("tileset", ""))
        return {t["id"]: t for t in ts.data.get("tiles", [])} if ts is not None and ts.type == "tileset" else {}

    def walkable(self, m, st: State) -> set:
        rows = m["terrain"]
        walkable = map_walkable_chars(m)
        cells = {(x, y) for y, row in enumerate(rows) for x, ch in enumerate(row) if ch in walkable}
        tiles = self.tiles_of(m)
        for t in m.get("tiles", []):
            tdef = tiles.get(t["tile"], {})
            for c in t["cells"]:
                if t.get("solid") and tdef.get("layer") == "ground":
                    cells.discard(tuple(c))
                if tdef.get("layer") == "objects" and tdef.get("collision"):
                    for x in range(tdef.get("size", [1, 1])[0]):
                        cells.discard((c[0] + x, c[1]))
        for o in m.get("objects", []):
            if not st.check(o.get("conditions")):
                continue
            if o.get("solid"):
                cells -= rect_cells(o["cell"], o.get("size"))
            tdef = tiles.get(o.get("tile", ""), {})
            if tdef.get("layer") == "objects" and tdef.get("collision"):
                base = o["cell"][1] + o.get("size", [1, 1])[1] - 1
                for x in range(tdef.get("size", [1, 1])[0]):
                    cells.discard((o["cell"][0] + x, base))
        for p in m.get("placements", []):
            if st.check(p.get("conditions")):
                cells.discard(tuple(p["cell"]))
        return cells

    @staticmethod
    def flood(start, cells: set) -> set:
        if start not in cells:
            return set()
        seen, q = {start}, deque([start])
        while q:
            x, y = q.popleft()
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if n in cells and n not in seen:
                    seen.add(n)
                    q.append(n)
        return seen

    def spawn_cell(self, m, spawn):
        for s in m["spawns"]:
            if s["id"] == spawn:
                return tuple(s["cell"])
        return None

    def walk(self, st: State, start_map: str, start_spawn: str):
        """BFS over (map, spawn) arrivals. Returns {map id: flooded cells}."""
        reached: dict[str, set] = {}
        todo = deque([(start_map, start_spawn)])
        done = set()
        while todo:
            mid, sp = todo.popleft()
            if (mid, sp) in done or mid not in self.maps:
                continue
            done.add((mid, sp))
            m = self.maps[mid]
            cells = self.walkable(m, st)
            sc = self.spawn_cell(m, sp)
            if sc is None:
                continue
            # The arrival cell counts even when it is an exit cell or a placement blocks it.
            area = self.flood(sc, cells | {sc})
            reached.setdefault(mid, set()).update(area)
            realm = m.get("realm", "waking")
            for e in m.get("exits", []):
                if not st.check(e.get("conditions")):
                    continue
                to = self.maps.get(e["to"])
                if to is None or to.get("realm", "waking") != realm:
                    continue
                # The player must stand on an exit cell to take it (movement_test.gd exit_here).
                if rect_cells(e["cell"], e.get("size")) & area:
                    todo.append((e["to"], e["spawn"]))
        return reached

    def target_ok(self, t, reached, st: State) -> str:
        """'' when the target is reachable, else an error code."""
        mid = t["map"]
        if mid not in reached:
            return "E_REACH_MAP"
        m, area = self.maps[mid], reached[mid]
        if "spawn" in t:
            sc = self.spawn_cell(m, t["spawn"])
            return "" if sc in area else "E_REACH_SPAWN"
        if "placement" in t:
            p = next((p for p in m.get("placements", []) if p["id"] == t["placement"]), None)
            if p is None or not st.check(p.get("conditions")):
                return "E_REACH_ABSENT"
            pf = feet(p["cell"])
            return "" if any(math.dist(feet(c), pf) <= TALK_RANGE for c in area) else "E_REACH_PLACEMENT"
        if "object" in t:
            o = next((o for o in m.get("objects", []) if o["id"] == t["object"]), None)
            if o is None or not st.check(o.get("conditions")):
                return "E_REACH_ABSENT"
            if not ("dialogue" in o or "encounter" in o):
                return "E_REACH_INERT"
            x0, y0 = o["cell"][0] * TILE, o["cell"][1] * TILE
            w, h = o.get("size", [1, 1])
            x1, y1 = x0 + w * TILE, y0 + h * TILE
            for c in area:
                fx, fy = feet(c)
                qx, qy = min(max(fx, x0), x1), min(max(fy, y0), y1)
                if math.dist((fx, fy), (qx, qy)) <= INSPECT_RANGE:
                    return ""
            return "E_REACH_OBJECT"
        return ""


def run(paths: list[Path]):
    v = Validator(REPO / "schemas")
    result = v.run(paths)
    walker = Walker(v)
    out = []
    for cid, d in sorted(v.defs.items()):
        if d.type != "checkpoint":
            continue
        cp = d.data
        st = State(v.defs, cp.get("state", {}))
        reached = walker.walk(st, cp["start"]["map"], cp["start"]["spawn"])
        issues = []
        for j, t in enumerate(cp["reach"]):
            code = walker.target_ok(t, reached, st)
            if t.get("closed"):
                # Expected shut in this state (`closed`): reachable is the failure.
                code = "" if code else "E_REACH_OPEN"
            if code:
                issues.append({"code": code, "target": j, "map": t["map"],
                               "local": t.get("spawn") or t.get("placement") or t.get("object")})
        if "return_to" in cp:
            rt = cp["return_to"]
            goal = walker.spawn_cell(walker.maps.get(rt["map"], {"spawns": []}), rt["spawn"])
            for mid in sorted(reached):
                for sp in walker.maps[mid]["spawns"]:
                    if tuple(sp["cell"]) not in reached[mid]:
                        continue
                    back = walker.walk(st, mid, sp["id"])
                    if goal is None or goal not in back.get(rt["map"], set()):
                        issues.append({"code": "E_REACH_RETURN", "target": None, "map": mid, "local": sp["id"]})
                    break
        out.append({"checkpoint": cid, "pack": d.pack, "maps": len(reached),
                    "cells": sum(len(a) for a in reached.values()), "targets": len(cp["reach"]), "issues": issues})
    return result, out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("paths", nargs="*", type=Path)
    ap.add_argument("--reveal", action="store_true", help="show IDs from sealed packs")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    paths = a.paths or [p for p in DEFAULT_ROOTS if p.is_dir()]
    result, rows = run(paths)

    def hide(value, pack):
        if value is None or a.reveal or not pack.sealed:
            return value
        return _hash(value)

    report = []
    for r in rows:
        pk = r["pack"]
        report.append({
            "checkpoint": hide(r["checkpoint"], pk), "maps_reached": r["maps"], "cells_reached": r["cells"],
            "targets": r["targets"],
            "issues": [{"code": i["code"], "target": i["target"], "map": hide(i["map"], pk),
                        "local": hide(i["local"], pk)} for i in r["issues"]],
        })
    failed = sum(1 for r in report if r["issues"])
    errors = len(result.errors)
    if a.json:
        print(json.dumps({"format": "herencia.reachability", "validator_errors": errors,
                          "checkpoints": report, "failed": failed}, indent=2))
    else:
        print("reachability: %d checkpoints, %d failed, validator errors %d" % (len(report), failed, errors))
        for r in report:
            mark = "FAIL" if r["issues"] else "ok"
            print("  %s %s: maps %d, cells %d, targets %d" % (mark, r["checkpoint"], r["maps_reached"],
                                                                r["cells_reached"], r["targets"]))
            for i in r["issues"]:
                where = "" if i["target"] is None else " target %d" % i["target"]
                print("    %s%s %s%s" % (i["code"], where, i["map"], (" " + i["local"]) if i["local"] else ""))
    return 1 if failed or errors else 0


if __name__ == "__main__":
    sys.exit(main())
