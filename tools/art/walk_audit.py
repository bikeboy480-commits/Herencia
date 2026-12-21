"""Walk path sheets: where feet may go, drawn on each painted section, with every finding boxed.

Green is open ground, blue is stairs, red is a solid, yellow lines are the edges, magenta boxes are exits, white dots are
arrival spots. Orange boxes are new findings (the validator warns about them), grey boxes were looked at and kept
(art/walk/accepted.json), violet boxes are places where the player is out of sight behind something.

    python tools/art/walk_audit.py                          # list the findings of every section
    python tools/art/walk_audit.py --sheets /tmp/walk       # and write <section>.png at 2x
    python tools/art/walk_audit.py market square --scale 3 --plain --sheets /tmp/walk   # --plain adds the bare art beside it

Exits with 1 when there is a new finding. Rules and fixes: docs/painted/walk-paths.md.
"""
from __future__ import annotations

import argparse
import json
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "validator"))
from herencia_validator import walk  # noqa: E402

PACK = ROOT / "content" / "village_greybox"
ACCEPTED = ROOT / "art" / "walk" / "accepted.json"
OPEN, STAIR, SOLID, EDGE = (0, 255, 90), (40, 130, 255), (255, 40, 40), (255, 255, 0)
NEW, KEPT, LOST, EXIT = (255, 140, 0), (190, 190, 190), (200, 90, 255), (255, 0, 255)


@lru_cache(maxsize=None)
def load(rel: str):
    p = PACK / rel
    return Image.open(p).convert("RGBA") if p.exists() else None


def sections() -> dict:
    out: dict = {}
    for f in sorted((PACK / "painted").glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        for s in d["screens"]:
            out.setdefault(s["section"], ([], []))[0].append(s)
        for p in d.get("props", []):
            out.setdefault(p["section"], ([], []))[1].append(p)
    return out


def picture(screens, props, size) -> Image.Image:
    """The section as the game draws it by day, without the overhead layer (it would hide the ground)."""
    c = Image.new("RGBA", size)
    items = []
    for s in screens:
        o = tuple(s["origin"])
        c.alpha_composite(load(s["image"]), o)
        items += [(o[1] + k["base_y"], load(k["image"]), o) for k in s.get("cutouts", [])
                  if not k.get("night") and not k.get("while_closed")]
    for p in props:
        if p.get("layer", "ground") != "ground":
            continue
        im = load(p["image"])
        im = im.crop(im.getchannel("A").getbbox())
        if p.get("flip"):
            im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        items.append((p["at"][1], im, (p["at"][0] - im.width // 2, p["at"][1] - im.height)))
    for _, im, (x, y) in sorted(items, key=lambda t: t[0]):
        c.paste(im, (x, y), im)
    return c.convert("RGB")


def sheet(area: walk.Section, art: Image.Image, new, kept, scale=2, plain=False) -> Image.Image:
    a = np.asarray(art).astype(np.uint16)
    stairs = np.zeros_like(area.open)
    for _, m in area.stairs.values():
        stairs |= m
    for m, col, k in ((area.open & ~stairs, OPEN, 28), (area.open & stairs, STAIR, 40), (area.solid, SOLID, 45)):
        a[m] = (a[m] * (100 - k) + np.array(col) * k) // 100
    big = np.repeat(np.repeat(a.astype(np.uint8), scale, 0), scale, 1)
    o = np.repeat(np.repeat(area.open, scale, 0), scale, 1)
    e = np.zeros_like(o)
    e[1:] |= o[1:] != o[:-1]
    e[:, 1:] |= o[:, 1:] != o[:, :-1]
    big[e] = EDGE
    im = Image.fromarray(big)
    d = ImageDraw.Draw(im)

    def box(b, col, text):
        r = [v * scale for v in b]
        d.rectangle((r[0], r[1], r[2] - 1, r[3] - 1), outline=col, width=2)
        d.text((r[0] + 3, max(0, r[1] - 12)), text, fill=col, stroke_width=1, stroke_fill=(0, 0, 0))

    for name, b in area.exits:
        box(b, EXIT, name)
    for _, (x, y) in area.spawns:
        d.ellipse((x * scale - 4, y * scale - 4, x * scale + 4, y * scale + 4), fill=(255, 255, 255), outline=(0, 0, 0))
    for f in area.findings(walk.LOOK_CHECKS):
        box(f.box, LOST, "out of sight")
    for fs, col in ((kept, KEPT), (new, NEW)):
        for f in fs:
            box(f.box, col, f.check)
    if plain:
        both = Image.new("RGB", (im.width * 2 + 8, im.height))
        both.paste(art.resize(im.size, Image.Resampling.NEAREST), (0, 0))
        both.paste(im, (im.width + 8, 0))
        return both
    return im


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*", help="section names, e.g. market (default: all)")
    ap.add_argument("--sheets", type=Path, help="folder for the pictures")
    ap.add_argument("--scale", type=int, default=2)
    ap.add_argument("--plain", action="store_true", help="put the bare art beside the marked one")
    args = ap.parse_args()
    accepted = json.loads(ACCEPTED.read_text(encoding="utf-8"))["sections"] if ACCEPTED.exists() else {}
    every = sections()
    known = {k.rsplit(".", 1)[-1]: k for k in every}
    if missing := set(args.names) - set(known):
        ap.error(f"no section {', '.join(sorted(missing))}; there are {', '.join(sorted(known))}")
    bad = 0
    for name in args.names or known:
        screens, props = every[known[name]]
        area = walk.Section(screens, props, load)
        found = area.findings()
        new, stale = walk.split_accepted(found, accepted.get(known[name], []))
        kept = [f for f in found if not any(f is n for n in new)]
        bad += len(new)
        print(f"{name}: {int(area.reached.sum())} px walkable, {len(new)} new, {len(kept)} accepted, {len(stale)} stale")
        for f in new:
            print(f"  {f.check:12} box {f.box} middle {list(f.at)} n {f.n} {f.name}")
        if args.sheets:
            args.sheets.mkdir(parents=True, exist_ok=True)
            art = picture(screens, props, (area.w, area.h))
            sheet(area, art, new, kept, args.scale, args.plain).save(args.sheets / f"{name}.png")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
