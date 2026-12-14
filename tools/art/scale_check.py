"""Building scale check for a screen painting before it becomes painted data (docs/ART_STANDARDS.md section 4).

    python tools/art/scale_check.py screen.png ledger.json [--out overlay.png]
    python tools/art/scale_check.py screen.png --find x y w h [--find x y w h ...] [--out overlay.png]

The ledger is the screen's `buildings` list (or a file holding {"buildings": [...]}): each wall face with its
storeys, roof rect, door rects and window rects, measured from the painting including frames. Roofs may differ in
style and colour (Matt, 2026-12-13); the check is that the tile repeats at the game's scale and that the roof
starts on its wall and stops at the building's edges. Each rect is checked
against art/scale/size-table.json with the same code as the validator, and the painting must show an edge
along each rect. With --find, dark openings on the given wall faces are proposed as a starting ledger
(check them by eye and add what the finder missed, such as light-coloured shutters).

--out writes the painting at 2x with every rect and its size drawn on it, for the review contact sheet.
Exit code 1 on any error. Prints sizes, counts and coordinates only.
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

from herencia_validator import buildings as bld  # noqa: E402

TABLE = ROOT / "art" / "scale" / "size-table.json"
COLORS = {"wall": (255, 255, 255), "roof": (255, 200, 60), "doors": (255, 80, 80), "windows": (80, 180, 255)}


def overlay(img, ledger, path, rgb):
    big = img.convert("RGB").resize((img.width * 2, img.height * 2), Image.NEAREST)
    d = ImageDraw.Draw(big)
    for b in ledger:
        for group in ("wall", "roof", "doors", "windows"):
            rects = [b[group]] if group in ("wall", "roof") and group in b else b.get(group, []) if group not in ("wall", "roof") else []
            for r in rects:
                x, y, w, h = bld.rect_tuple(r)
                d.rectangle((x * 2, y * 2, (x + w) * 2 - 1, (y + h) * 2 - 1), outline=COLORS[group])
                label = f"{w}x{h}" if group != "wall" else f"{b['id']} {w}x{h} s{b.get('storeys', 1)}"
                if group == "roof":
                    label = f"roof {w}x{h} tile {bld.tile_period(rgb, (x, y, w, h))}"
                d.text((x * 2 + 2, y * 2 + 2), label, fill=COLORS[group])
    big.save(path)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("image")
    ap.add_argument("ledger", nargs="?")
    ap.add_argument("--find", nargs=4, type=int, action="append", metavar=("X", "Y", "W", "H"),
                    help="propose openings on this wall face (repeatable)")
    ap.add_argument("--out", help="write a 2x overlay PNG")
    ap.add_argument("--table", default=str(TABLE))
    args = ap.parse_args(argv)

    img = Image.open(args.image).convert("RGBA")
    rgb = np.asarray(img)[..., :3]
    table = json.loads(Path(args.table).read_text(encoding="utf-8"))
    ledger = []
    if args.ledger:
        data = json.loads(Path(args.ledger).read_text(encoding="utf-8"))
        ledger = data["buildings"] if isinstance(data, dict) else data
    for i, wall in enumerate(args.find or []):
        found = bld.find_openings(rgb, tuple(wall))
        doors = [r for r in found if r[3] >= 44]
        windows = [r for r in found if r[3] < 44]
        b = {"id": f"found_{i}", "wall": dict(zip("xywh", wall)),
             "storeys": max(1, round(wall[3] / table["kinds"]["storey"]["h"])),
             "doors": [dict(zip("xywh", r)) for r in doors], "windows": [dict(zip("xywh", r)) for r in windows]}
        ledger.append(b)
        print(f"found_{i}: wall {wall[2]}x{wall[3]}, {len(doors)} door-sized, {len(windows)} window-sized openings")
        print(json.dumps(b))

    errors = 0
    faces = []
    for b in ledger:
        for code, suffix, template, a in bld.check_building(rgb, b, table):
            errors += not code.startswith("W_")
            print(f"{code} {b['id']}{suffix}: {template.format(**a)}")
        faces.append((rgb, b))
    for i, score, med in bld.detail_outliers(faces):
        print(f"W_BUILDING_DETAIL {ledger[i]['id']}: wall detail {round(100 * score / med)}% of the median")
    if ledger:
        for b in ledger:
            w = bld.rect_tuple(b["wall"])
            print(f"{b['id']}: wall {w[2]}x{w[3]} storeys {b.get('storeys', 1)} "
                  f"doors {[f'{bld.rect_tuple(r)[2]}x{bld.rect_tuple(r)[3]}' for r in b.get('doors', [])]} "
                  f"windows {[f'{r['w']}x{r['h']}' for r in b.get('windows', [])]} "
                  f"detail {bld.detail(rgb, w):.3f}")
    if args.out:
        overlay(img, ledger, args.out, rgb)
    print(f"{len(ledger)} buildings, {errors} errors")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
