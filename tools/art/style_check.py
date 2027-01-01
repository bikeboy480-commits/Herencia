"""Style check against the riverside (D-063, docs/ART_STANDARDS.md section 9).

    python tools/art/style_check.py                                     every outdoor area in the game
    python tools/art/style_check.py render.png --to 1072x704            a new render, brought to game size first
    python tools/art/style_check.py art.png --box stone:430,402,625,440 one material (x0,y0,x1,y1)
    python tools/art/style_check.py art.png --asset building:747,283,889,473   one house or tree
    python tools/art/style_check.py --join riverside_west art.png --edge right [--along 0,300:120,420]

Pictures are judged at game size (1 picture pixel = 1 game pixel). In --join each side is an area name or a picture;
the second one lies at the --edge of the first, and --along gives the stretch each side shares (default: all of it).
Exit code 1 when something is outside the limits. That means stop and show Matt. A pass is not approval.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "validator"))

from herencia_validator import style  # noqa: E402

PACK = ROOT / "content" / "village_greybox"
STRIP = 200                                     # px on each side of a join
JOIN = {"detail": 2.5, "line_count": 25}        # largest difference across a join


def area(name):
    d = json.loads((PACK / "painted" / f"{name}.json").read_text(encoding="utf-8"))
    return style.compose(d["screens"], d.get("props", []), lambda rel: Image.open(PACK / rel))


def picture(name):
    return Image.open(name).convert("RGB") if Path(name).suffix else area(name)


def show(title, m, limits):
    print(title)
    for k, v in m.items():
        if k in limits:
            (tl, th), (lo, hi) = limits[k]["target"], limits[k]["allowed"]
            word = {"miss": "MISS, Matt looks"}.get(style.verdict(v, limits[k]), style.verdict(v, limits[k]))
            print(f"  {k:13s} {v:6.1f}   target {tl} to {th}   allowed {lo} to {hi}   {word}")
    return len(style.misses(m, limits))


def box_arg(text):
    name, _, box = text.partition(":")
    box = tuple(int(v) for v in box.split(","))
    if len(box) != 4:
        raise argparse.ArgumentTypeError("use name:x0,y0,x1,y1")
    return name, box


def strip(img, edge, along):
    w, h = img.size
    a, b = along or (0, h if edge in ("left", "right") else w)
    return {"right": (max(0, w - STRIP), a, w, b), "left": (0, a, min(STRIP, w), b),
            "bottom": (a, max(0, h - STRIP), b, h), "top": (a, 0, b, min(STRIP, h))}[edge]


def join(first, second, edge, along):
    far = {"right": "left", "left": "right", "top": "bottom", "bottom": "top"}[edge]
    spans = [tuple(int(v) for v in p.split(",")) for p in along.split(":")] if along else (None, None)
    a, b = (style.measure(i, strip(i, e, s))
            for i, e, s in ((picture(first), edge, spans[0]), (picture(second), far, spans[1])))
    bad = 0
    for k, most in JOIN.items():
        gap = abs(a[k] - b[k])
        bad += gap > most
        print(f"  {k:11s} {a[k]:6.1f} | {b[k]:6.1f}   differ by {gap:.1f}, allowed {most}   "
              f"{'MISS, Matt looks' if gap > most else 'ok'}")
    return bad


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("image", nargs="?")
    ap.add_argument("--to", help="game size, e.g. 1072x704")
    ap.add_argument("--box", action="append", default=[], type=box_arg)
    ap.add_argument("--asset", action="append", default=[], type=box_arg)
    ap.add_argument("--join", nargs=2, metavar=("FIRST", "SECOND"))
    ap.add_argument("--edge", choices=("left", "right", "top", "bottom"), default="right")
    ap.add_argument("--along")
    args = ap.parse_args(argv)
    limits = style.load("limits.json")
    if args.join:
        bad = join(*args.join, args.edge, args.along)
    elif args.image:
        img = Image.open(args.image).convert("RGB")
        if args.to:
            img = style.to_game_size(img, tuple(int(v) for v in args.to.split("x")))
        bad = show(f"whole painting, {img.width}x{img.height}", style.measure(img), limits["whole_painting"])
        for group, boxes in (("materials", args.box), ("assets", args.asset)):
            for name, box in boxes:
                if name not in limits[group]:
                    ap.error(f"{name}: use one of {', '.join(limits[group])}")
                bad += show(f"{name} {box}", style.measure(img, box), limits[group][name])
    else:
        bad = 0
        for section, entry in style.load("areas.json")["areas"].items():
            name = section.rsplit(".", 1)[-1]
            m = style.measure(area(name))
            missed = style.misses(m, limits["whole_painting"])
            bad += bool(missed)
            print(f"{'MISS' if missed else 'ok  '} {name:15s} {entry['status']:9s} "
                  + ", ".join(f"{k} {m[k]}" for k in missed))
    print(f"{bad} outside the limits. A pass is not approval: Matt decides by eye.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
