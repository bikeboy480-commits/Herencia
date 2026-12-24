"""Village look check (D-078, docs/ART_STANDARDS.md section 13): one material, one look, in every area.

    python tools/art/look_check.py                          every area side by side, and areas not measured yet
    python tools/art/look_check.py new.png --box x,y,w,h:river_water [--box ...]     a new painting, before review

Same code as the validator (W_LOOK_MATERIAL). Prints numbers and names only. Exit code 1 on a miss that is not
already planned in art/materials/village-look.json; areas not measured yet are listed, not failed. Run it on game art (1x), not on a 2x painting's preview.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "validator"))

from herencia_validator import look  # noqa: E402


def line(label, m, missed, known=()):
    state = "ok" if not missed else "planned" if set(missed) <= set(known) else "MISS"
    nums = "off the image or empty" if m is None else "  ".join(
        f"{k} {m[k]:6.1f}" for k in "Lab") + f"  neon {m['neon']:.0%}"
    print(f"  {state:8}{label:34}{nums}  {' '.join(missed)}")
    return state == "MISS"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("image", nargs="?")
    ap.add_argument("--box", action="append", default=[], help="x,y,w,h:material")
    args = ap.parse_args(argv)
    data = look.load()
    bad = 0
    if args.image:
        if not args.box:
            ap.error("give at least one --box x,y,w,h:material")
        img = Image.open(args.image)
        for b in args.box:
            nums, _, name = b.partition(":")
            if name not in data["materials"]:
                ap.error(f"unknown material {name!r}; one of {', '.join(data['materials'])}")
            m = look.measure(img, [int(n) for n in nums.split(",")])
            missed = ["box"] if m is None else look.misses(m, data["materials"][name]["limits"])
            bad += line(f"{name} {nums}", m, missed)
        return 1 if bad else 0
    seen = set()
    for name, mat in data["materials"].items():
        print(f"{name}: anchor {mat['anchor']}, limits {mat['limits']}")
        for sf in mat["surfaces"]:
            seen.add(sf["section"])
            pack, rel = sf["image"].split(":", 1)
            m = look.measure(Image.open(ROOT / "content" / pack / rel), sf["box"])
            missed = ["box"] if m is None else look.misses(m, mat["limits"])
            bad += line(sf["section"].rsplit(".", 1)[-1], m, missed, sf.get("miss", ()))
    plan = json.loads((ROOT / "content/village_greybox/world_plan/main_village.json").read_text(encoding="utf-8"))
    skip = set(data["not_measured"])
    left = [s["id"] for s in plan["sections"] if s["id"] not in seen and s["id"] not in skip]
    if left:
        print("No surface measured yet:", ", ".join(left))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
