"""Night lighting for one-screen painted sections (church terrace, climbing lane, market, riverside west).

Reads art/painted/<name>/night.json (hand-placed windows and lamp pools, section pixels, same format as the
arrival area's) and gives the section's screen a night_glow layer and its lights. Window glow is drawn from the
whole picture (ground + cut-outs + overhead), so windows on houses people walk behind glow too: the engine
draws the glow layer clipped onto each cut-out as well.

Each section builder calls light(screen, name) just before it writes the section data, so rebuilding a section
keeps its lights. Run on its own to relight the current section data without rebuilding:

    python tools/art/night_kit.py climbing_lane market riverside_west church_terrace
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
PACK = ROOT / "content/village_greybox"
sys.path.insert(0, str(ROOT / "tools" / "art"))
from build_arrival import night_glow  # noqa: E402


def _picture(screen: dict) -> Image.Image:
    im = Image.open(PACK / screen["image"]).convert("RGBA")
    for c in sorted(screen.get("cutouts", []), key=lambda c: c.get("base_y", 0)):
        im.alpha_composite(Image.open(PACK / c["image"]).convert("RGBA"))
    if screen.get("overhead"):
        im.alpha_composite(Image.open(PACK / screen["overhead"]).convert("RGBA"))
    return im


def light(screen: dict, name: str, extra: dict | None = None) -> dict:
    """Adds night_glow and lights to `screen` (in place) from art/painted/<name>/night.json, if present, plus
    `extra` from the section builder (things that move with Placer pieces): "windows" and "lights" as in
    night.json, "lanterns" (rects whose bright, warm pixels glow: a lamp's own lantern), and the optional
    hand-painted glow art/painted/<name>/night_paint.png (transparent PNG, section sized: what is painted
    glows as painted)."""
    src = ROOT / "art/painted" / name / "night.json"
    night = json.loads(src.read_text(encoding="utf-8")) if src.exists() else {}
    extra = extra or {}
    windows = night.get("windows", []) + extra.get("windows", [])
    pic = np.asarray(_picture(screen))
    glow = np.asarray(night_glow(pic, windows)).copy()
    lum = (pic[..., :3].astype(np.float32) / 255) @ np.array([0.299, 0.587, 0.114], np.float32)
    for x0, y0, x1, y1 in extra.get("lanterns", []):
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(pic.shape[1], x1), min(pic.shape[0], y1)
        if x1 <= x0 or y1 <= y0:
            continue
        rgb = pic[y0:y1, x0:x1, :3].astype(int)
        lit = (lum[y0:y1, x0:x1] > 0.55) & (rgb[..., 0] > rgb[..., 2] + 30) & (pic[y0:y1, x0:x1, 3] > 0)
        box = glow[y0:y1, x0:x1]
        box[lit, :3] = (255, 200, 110)
        box[lit, 3] = np.maximum(box[lit, 3], 210)
    paint = ROOT / "art/painted" / name / "night_paint.png"
    if paint.exists():
        p = np.asarray(Image.open(paint).convert("RGBA").resize((pic.shape[1], pic.shape[0]), Image.NEAREST))
        over = p[..., 3] > glow[..., 3]
        glow[over] = p[over]
    glow_img = Image.fromarray(glow)
    rel = f"assets/painted/{name}/night_glow.png"
    if glow_img.getbbox():
        glow_img.save(PACK / rel)
        screen["night_glow"] = rel
    lights = [{"at": l["at"], "radius": l["radius"], "strength": l.get("strength", 1.0), "height": l.get("height", 0)}
              for l in night.get("lights", []) + extra.get("lights", [])]
    if lights:
        screen["lights"] = lights
    return screen


def light_sections(doc: dict, name: str) -> dict:
    """Multi-screen sections (square, main street): art/painted/<name>/night_extra.json adds windows and
    lamps on top of what the section's own builder lights. Window rects and lamp points are in section
    pixels; each window is lit on every screen it shows on (screens overlap), merged into that screen's
    night_glow; each lamp goes to the first screen holding it."""
    src = ROOT / "art/painted" / name / "night_extra.json"
    if not src.exists():
        return doc
    night = json.loads(src.read_text(encoding="utf-8"))
    placed = set()
    for sc in doc["screens"]:
        ox, oy = sc["origin"]
        w, h = sc["size"]
        wins = []
        for win in night.get("windows", []):
            x0, y0, x1, y1 = win["rect"]
            if x1 > ox and x0 < ox + w and y1 > oy and y0 < oy + h:
                wins.append({**win, "rect": [max(0, x0 - ox), max(0, y0 - oy), min(w, x1 - ox), min(h, y1 - oy)]})
        if wins:
            glow = night_glow(np.asarray(_picture(sc)), wins)
            rel = sc.get("night_glow") or f"assets/painted/{name}/night_glow_extra_{sc['id'].rsplit('_', 1)[-1]}.png"
            if (PACK / rel).exists() and "night_glow" in sc:
                old = Image.open(PACK / rel).convert("RGBA")
                a = np.maximum(np.asarray(old)[..., 3], np.asarray(glow)[..., 3])
                rgb = np.where((np.asarray(glow)[..., 3] >= np.asarray(old)[..., 3])[..., None],
                               np.asarray(glow)[..., :3], np.asarray(old)[..., :3])
                glow = Image.fromarray(np.dstack([rgb, a]).astype(np.uint8))
            glow.save(PACK / rel)
            sc["night_glow"] = rel
        for l in night.get("lights", []):
            if l["id"] in placed:
                continue
            x, y = l["at"]
            if ox <= x < ox + w and oy <= y < oy + h:
                placed.add(l["id"])
                sc.setdefault("lights", []).append({"at": [x - ox, y - oy], "radius": l["radius"],
                                                    "strength": l.get("strength", 1.0), "height": l.get("height", 0)})
    return doc


def _order(screen: dict) -> dict:
    """Keeps night_glow beside the other layers and lights after it, as the builders lay screens out."""
    out = {}
    for k, v in screen.items():
        if k in ("night_glow", "lights"):
            continue
        out[k] = v
        if k == "overhead" or (k == "image" and "overhead" not in screen):
            for extra in ("night_glow", "lights"):
                if extra in screen:
                    out[extra] = screen[extra]
    return out


def main(names: list[str]) -> None:
    from build_square import _dump
    for name in names:
        path = PACK / "painted" / f"{name}.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        doc["screens"][0] = _order(light(doc["screens"][0], name))
        path.write_text(_dump(doc), encoding="utf-8")
        sc = doc["screens"][0]
        print(f"{name}: {len(sc.get('lights', []))} lights, glow {'yes' if 'night_glow' in sc else 'no'}")


if __name__ == "__main__":
    main(sys.argv[1:])
