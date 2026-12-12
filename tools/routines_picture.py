"""Draws a painted section's crowd routes over its paintings (docs/routines.md).

    python tools/routines_picture.py out.png [--crowd vgb.crowd.square] [--scale 2]

Shows the walk outline (green), solids (red) and each person's start and stops joined in order.
Pictures carry no text but person numbers.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw

REPO = Path(__file__).resolve().parent.parent
COLORS = [(255, 80, 80), (80, 200, 255), (255, 220, 60), (200, 120, 255), (120, 255, 160), (255, 140, 40),
          (255, 255, 255)]


def find(kind, key, ident, roots):
    for root in roots:
        for f in sorted(root.glob(f"*/{kind}/*.json")):
            doc = json.loads(f.read_text(encoding="utf-8"))
            for it in doc.get(key, []):
                if it.get("id") == ident:
                    return it, f.parent.parent
    raise SystemExit(f"{ident} not found")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--crowd", default="vgb.crowd.square")
    ap.add_argument("--scale", type=int, default=1)
    ap.add_argument("--root", action="append", type=Path, default=None)
    a = ap.parse_args(argv)
    roots = a.root or [REPO / "content"]
    crowd, _ = find("routines", "crowds", a.crowd, roots)
    if "section" not in crowd:
        raise SystemExit("only painted section crowds can be drawn")
    screens = []
    for root in roots:
        for f in sorted(root.glob("*/painted/*.json")):
            for s in json.loads(f.read_text(encoding="utf-8"))["screens"]:
                if s["section"] == crowd["section"]:
                    screens.append((s, f.parent.parent))
    w = max(s["origin"][0] + s["size"][0] for s, _ in screens)
    h = max(s["origin"][1] + s["size"][1] for s, _ in screens)
    im = Image.new("RGBA", (w, h))
    for s, pack in screens:
        im.alpha_composite(Image.open(pack / s["image"]).convert("RGBA"), tuple(s["origin"]))
    ov = Image.new("RGBA", (w, h))
    d = ImageDraw.Draw(ov)
    for s, _ in screens:
        ox, oy = s["origin"]
        for poly in s["ground"]:
            d.polygon([(x + ox, y + oy) for x, y in poly], outline=(0, 255, 0, 200))
        for r in s.get("solids", []):
            d.rectangle([r["x"] + ox, r["y"] + oy, r["x"] + ox + r["w"], r["y"] + oy + r["h"]], outline=(255, 0, 0, 220))
    for i, pe in enumerate(crowd.get("people", [])):
        c = COLORS[i % len(COLORS)] + (255,)
        if not isinstance(pe["start"], list):
            continue
        for steps in pe["routine"].values():
            pts = [pe["start"]] + [s[1] for s in steps if s[0] == "go" and isinstance(s[1], list)]
            if len(pts) > 1:
                d.line([tuple(p) for p in pts], fill=c, width=1)
            for p in pts:
                d.ellipse([p[0] - 2, p[1] - 2, p[0] + 2, p[1] + 2], fill=c)
        d.text((pe["start"][0] + 4, pe["start"][1] - 12), str(i), fill=c)
    im.alpha_composite(ov)
    if a.scale > 1:
        im = im.resize((w * a.scale, h * a.scale), Image.NEAREST)
    im.save(a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
