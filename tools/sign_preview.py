"""Preview of a painted screen with its sign text (D-058), no Godot needed.

    python tools/sign_preview.py content/village_greybox vgb.screen.square_01 out.png [--zoom 3] [--rects]

Draws each sign's Spanish text exactly as the game lays it out (tools/validator/herencia_validator/
signs.py) onto the screen painting; --rects outlines each sign rect so copy can be fitted before
it is wired. Prints sign IDs, line counts and fit only, never the text.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent / "validator"))
from herencia_validator import signs  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pack")
    ap.add_argument("screen")
    ap.add_argument("out")
    ap.add_argument("--zoom", type=int, default=1)
    ap.add_argument("--rects", action="store_true")
    a = ap.parse_args()
    pack = Path(a.pack)
    es = json.loads((pack / "strings" / f"{signs.PRIMARY_LOCALE}.json").read_text(encoding="utf-8"))["strings"]
    for f in sorted((pack / "painted").glob("*.json")):
        for s in json.loads(f.read_text(encoding="utf-8"))["screens"]:
            if s["id"] != a.screen:
                continue
            img = Image.open(pack / s["image"]).convert("RGB")
            for sg in s.get("signs", []):
                text = es.get(sg["text"], "")
                img = signs.render(img, sg, text)
                lines = signs.shown_lines(text, sg.get("case", "as_is"))
                ink = signs.ink_mask(lines, sg["rect"], img.size, sg.get("scale", 1), sg.get("align", "center"))
                r = sg["rect"]
                inside = int(ink[r["y"]:r["y"] + r["h"], r["x"]:r["x"] + r["w"]].sum())
                print(f"{sg['id']}: {len(lines)} line(s), {'fits' if inside == int(ink.sum()) else 'DOES NOT FIT'}")
            if a.rects:
                d = ImageDraw.Draw(img)
                for sg in s.get("signs", []):
                    r = sg["rect"]
                    d.rectangle((r["x"] - 1, r["y"] - 1, r["x"] + r["w"], r["y"] + r["h"]), outline=(255, 0, 255))
            if a.zoom > 1:
                img = img.resize((img.width * a.zoom, img.height * a.zoom), Image.NEAREST)
            img.save(a.out)
            return 0
    print("screen not found", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
