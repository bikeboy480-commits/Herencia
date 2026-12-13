"""People check for section previews and section data (T-37, docs/ART_STANDARDS.md section 5).

    python tools/art/people_check.py --walk walk.png --people people.json [--ledger ledger.json] [--image preview.png --out overlay.png]
    python tools/art/people_check.py --painted content/<pack>/painted/<file>.json --crowd content/<pack>/routines/<file>.json

Every person's feet (bottom centre, section pixels) must be on walkable ground, never on a building's wall face or
roof, and nobody stands where a prop drawn in front of them hides most of them. The validator runs the same checks
on routines in section data; this tool runs them on the people a preview places by hand, before anything is in data.

Inputs
- `--walk`: the section's walk mask (white = walkable), or `--painted` to build it from painted screens (walk outline
  less solids) together with their building ledgers and props. `--assets` is the pack folder holding prop images
  (default: the folder above the painted file's folder).
- `--ledger`: a gate ledger (`buildings` with `wall` and `roof` rects, `props` with `at` and `kind` or `image`, and
  optionally `people`). Rects may be [x0, y0, x1, y1] or {x, y, w, h}. A prop with no image is a solid box of its
  size table size, so the check runs at gate 1 before any art exists.
- `--people`: a list (or {"people": [...]}) of {"id", "at": [x, y]}; `--crowd`: a routines file (starts and the
  points where people stop).

Codes: E_PERSON_OFF_WALK, E_PERSON_ON_BUILDING, W_PERSON_HIDDEN. Exit code 1 on any E_. Prints ids, counts and
coordinates only. `--out` writes the preview (or the walk mask) at 2x with every person marked.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "validator"))

from herencia_validator import people as ppl  # noqa: E402

TABLE = ROOT / "art" / "scale" / "size-table.json"
STOPS = ("wait", "work", "look", "say")
SPOT = (12, 7)   # half width and half depth of a solid spot, as in the validator (routines.PERSON)


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def painted_space(path, assets):
    """Walk mask, building boxes and prop placements from a painted file (one section)."""
    d = load(path)
    screens = d["screens"]
    w = max(s["origin"][0] + s["size"][0] for s in screens)
    h = max(s["origin"][1] + s["size"][1] for s in screens)
    walk = np.zeros((h, w), dtype=bool)
    boxes, spots = [], []
    for s in screens:
        ox, oy = s["origin"]
        img = Image.new("1", tuple(s["size"]), 0)
        dr = ImageDraw.Draw(img)
        for poly in s["ground"]:
            dr.polygon([tuple(pt) for pt in poly], fill=1)
        m = np.array(img, dtype=bool)
        for r in s.get("solids", []):
            m[max(0, r["y"]):max(0, r["y"] + r["h"]), max(0, r["x"]):max(0, r["x"] + r["w"])] = False
        walk[oy:oy + m.shape[0], ox:ox + m.shape[1]] |= m
        boxes += ppl.building_boxes(s.get("buildings", []), (ox, oy))
        spots += [(ox + sp["at"][0], oy + sp["at"][1]) for sp in s.get("spots", []) if sp.get("solid")]
    props = [pr for pr in d.get("props", []) if pr.get("layer", "ground") == "ground"]
    return walk, boxes, props, spots, Path(assets) if assets else Path(path).resolve().parents[1]


def prop_arts(props, assets, table):
    arts = []
    for pr in props:
        art = None
        if "image" in pr and assets is not None and (assets / pr["image"]).is_file():
            art = ppl.prop_art(Image.open(assets / pr["image"]).convert("RGBA"), pr["at"])
        elif pr.get("kind") in table.get("kinds", {}):
            want = table["kinds"][pr["kind"]]
            if "w" in want and "h" in want:
                mask = np.ones((want["h"], want["w"]), dtype=bool)
                art = (mask, int(pr["at"][0]) - want["w"] // 2, int(pr["at"][1]) - want["h"], int(pr["at"][1]))
        arts.append((pr["id"], art))
    return arts


def crowd_people(path):
    """(id, point, where) for each person's start and every point they stop at."""
    out = []
    for cr in load(path).get("crowds", []):
        if "section" not in cr:
            continue
        for pe in cr.get("people", []):
            if isinstance(pe["start"], list):
                out.append((pe["id"], pe["start"], "start"))
            for phase, steps in pe["routine"].items():
                for k, st in enumerate(steps):
                    if st[0] == "go" and len(st) == 2 and isinstance(st[1], list):
                        nxt = steps[k + 1][0] if k + 1 < len(steps) else None
                        if nxt in STOPS:
                            out.append((pe["id"], st[1], f"{phase} step {k}"))
    return out


def on_spot(pt, spots):
    """A vendor stands on their solid spot (a stall or cart they work at), as the validator allows."""
    return any(abs(pt[0] - x) < SPOT[0] and abs(pt[1] - y) < SPOT[1] for x, y in spots)


def check(walk, boxes, arts, people, spots=()):
    """[(code, person id, where, point, detail)]."""
    found = []
    for pid, pt, where in people:
        hit = ppl.on_building(pt, boxes)
        if hit:
            found.append(("E_PERSON_ON_BUILDING", pid, where, pt, f"on the {hit[1]} of {hit[0]}"))
        elif walk is not None and ppl.off_walk(pt, walk) and not on_spot(pt, spots):
            found.append(("E_PERSON_OFF_WALK", pid, where, pt, "feet not on walkable ground"))
        hid = ppl.hidden_by(pt, arts)
        if hid:
            found.append(("W_PERSON_HIDDEN", pid, where, pt, f"{hid[0]} covers {round(100 * hid[1])}%"))
    return found


def overlay(base, people, found, path):
    big = base.convert("RGB").resize((base.width * 2, base.height * 2), Image.NEAREST)
    d = ImageDraw.Draw(big)
    bad = {(tuple(f[3]), f[0][0]) for f in found}
    for pid, pt, _ in people:
        x, y = pt[0] * 2, pt[1] * 2
        col = (255, 40, 40) if (tuple(pt), "E") in bad else (255, 200, 0) if (tuple(pt), "W") in bad else (40, 220, 80)
        bw, bh = ppl.BODY
        d.rectangle((x - bw, y - bh * 2, x + bw, y), outline=col)
        d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=col)
        d.text((x - bw, y - bh * 2 - 11), str(pid), fill=col)
    big.save(path)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--walk", help="walk mask PNG in section pixels, white = walkable")
    ap.add_argument("--painted", help="painted data file of the section (walk outline, ledgers, props)")
    ap.add_argument("--assets", help="pack folder holding prop images")
    ap.add_argument("--ledger", help="gate ledger JSON with buildings, props and optional people")
    ap.add_argument("--people", help="people JSON: list of {id, at}")
    ap.add_argument("--crowd", help="routines JSON with a section crowd")
    ap.add_argument("--image", help="preview PNG to draw the overlay on")
    ap.add_argument("--out", help="write a 2x overlay PNG")
    ap.add_argument("--table", default=str(TABLE))
    args = ap.parse_args(argv)
    table = load(args.table)

    walk, boxes, props, spots, assets = None, [], [], [], Path(args.assets) if args.assets else None
    if args.painted:
        walk, boxes, props, spots, assets = painted_space(args.painted, args.assets)
    if args.walk:
        walk = np.asarray(Image.open(args.walk).convert("L")) > 127
    people = []
    if args.ledger:
        led = load(args.ledger)
        for b in led.get("buildings", []):
            boxes += ppl.building_boxes([{k: b[k] for k in ("id", "wall", "roof") if k in b}])
        props += [pr for pr in led.get("props", []) if pr.get("layer", "ground") == "ground"]
        people += [(pe["id"], pe["at"], "ledger") for pe in led.get("people", [])]
    if args.people:
        d = load(args.people)
        people += [(pe["id"], pe["at"], "people") for pe in (d["people"] if isinstance(d, dict) else d)]
    if args.crowd:
        people += crowd_people(args.crowd)
    if walk is None and not boxes:
        ap.error("give --walk, --painted or a --ledger with buildings")
    if not people:
        ap.error("no people: give --people, --crowd or a --ledger with people")

    found = check(walk, boxes, prop_arts(props, assets, table), people, spots)
    for code, pid, where, pt, detail in found:
        print(f"{code} {pid} ({where}) at {pt[0]},{pt[1]}: {detail}")
    errors = sum(1 for f in found if f[0].startswith("E_"))
    print(f"{len(people)} placements, {errors} errors, {len(found) - errors} warnings")
    if args.out:
        if args.image:
            base = Image.open(args.image)
        else:
            base = Image.fromarray(((walk if walk is not None else np.zeros((1, 1), bool)) * 255).astype(np.uint8))
        overlay(base, people, found, args.out)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
