#!/usr/bin/env python3
"""Cuts the painted gorge (game/assets/benchmark/gorge/gorge.png) into the layers the scene needs:
the near rope and posts that pass in front of the player, and the water that moves.

    python tools/benchmark/prepare_gorge.py
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

DIR = Path(__file__).resolve().parents[2] / "game/assets/benchmark/gorge"
NEAR_ROPE = [(258, 202), (285, 202), (300, 200), (322, 196), (340, 192), (360, 186), (380, 180), (400, 173), (415, 167), (432, 162)]
NEAR_POSTS = [[(252, 195), (263, 195), (265, 223), (256, 223)], [(428, 150), (437, 150), (435, 180), (427, 180)]]


def cut(im, mask, name):
    a = np.array(im.convert("RGBA"))
    a[~mask] = 0
    Image.fromarray(a).save(DIR / name)


def main():
    im = Image.open(DIR / "gorge.png").convert("RGB")
    w, h = im.size
    px = np.array(im).astype(int)
    m = Image.new("1", (w, h))
    ImageDraw.Draw(m).line(NEAR_ROPE, fill=1, width=4)
    rope = np.array(m)
    cut(im, rope, "near_rope.png")
    for i, p in enumerate(NEAR_POSTS):
        m = Image.new("1", (w, h))
        ImageDraw.Draw(m).polygon(p, fill=1)
        cut(im, np.array(m) & (px[..., 0] < 185), f"near_post_{i}.png")  # without the trail behind them
    # Water is the painting's cool greys (blue at least as strong as red) inside the gorge.
    r, b = px[..., 0], px[..., 2]
    grey = (b >= r - 8) & (px.sum(axis=2) > 170)
    zone = Image.new("1", (w, h))
    d = ImageDraw.Draw(zone)
    d.polygon([(311, 82), (378, 82), (378, 232), (311, 232)], fill=1)
    bridge = Image.new("1", (w, h))
    ImageDraw.Draw(bridge).polygon([(258, 170), (424, 130), (440, 190), (340, 214), (258, 224)], fill=1)
    fall = np.array(zone) & (grey | ((px.min(axis=2) > 130) & (np.arange(h)[:, None] < 200)))
    # Around the bridge only the clearly blue-grey pixels are water; ropes and planks are warm.
    fall &= ~np.array(bridge) | ((b >= r - 2) & (px.sum(axis=2) > 200))
    cut(im, fall, "waterfall.png")
    zone = Image.new("1", (w, h))
    d = ImageDraw.Draw(zone)
    d.polygon([(268, 270), (300, 262), (420, 285), (436, 300), (410, 340), (400, 384), (290, 384), (262, 310)], fill=1)
    d.polygon([(318, 0), (368, 0), (372, 50), (384, 80), (306, 80), (316, 50)], fill=1)
    cut(im, np.array(zone) & (b >= r - 8) & (px.sum(axis=2) > 120), "ripples.png")
    # A clean stretch of the fall, above the bridge, to scroll through the mask.
    strip = im.crop((311, 84, 378, 148))
    strip.save(DIR / "fall_strip.png")
    for i, x in enumerate((0, 344)):
        im.crop((x, 0, x + 344, h)).save(DIR / f"half_{i}.png")


if __name__ == "__main__":
    main()
