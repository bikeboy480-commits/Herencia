"""Sign text on painted screens (D-058, docs/painted/signs.md).

The layout here mirrors game/scripts/world/painted_sign.gd so the validator measures exactly what
the game draws: Departure Mono at 11 px times `scale`, monospaced, one line per text line (no
wrapping), the block of capitals centred vertically in the rect, each line aligned in it.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_PATH = Path(__file__).resolve().parents[3] / "game/assets/fonts/departure_mono/DepartureMono-Regular.otf"
UNIT = 11    # font size at scale 1
CAP = 8      # capital height at scale 1
PITCH = 14   # baseline to baseline at scale 1 (ascent 11 + descent 3), so accents never touch descenders
PRIMARY_LOCALE = "es-MX"

_fonts: dict[int, ImageFont.FreeTypeFont] = {}
_notdef: dict[int, bytes] = {}


def font(scale: int = 1):
    """The sign font at `scale`, or None when the engine font is not next to this validator."""
    if scale not in _fonts:
        if not FONT_PATH.exists():
            return None
        _fonts[scale] = ImageFont.truetype(str(FONT_PATH), UNIT * scale)
    return _fonts[scale]


def shown_lines(text: str, case: str = "as_is") -> list[str]:
    if case == "upper":
        text = text.upper()
    return text.split("\n")


def missing_glyphs(text: str) -> int:
    """Characters the sign font has no glyph for (they would draw as a box)."""
    f = font(1)
    if f is None:
        return 0
    if 1 not in _notdef:
        _notdef[1] = bytes(f.getmask("￿", mode="1"))
    n = 0
    for ch in set(text.replace("\n", "")):
        if ch != " " and bytes(f.getmask(ch, mode="1")) == _notdef[1]:
            n += 1
    return n


def layout(lines: list[str], rect: dict, scale: int = 1, align: str = "center") -> list[tuple[int, int]]:
    """Baseline-left pen position of each line, in screen pixels."""
    f = font(scale)
    block = CAP * scale + PITCH * scale * (len(lines) - 1)
    base = rect["y"] + (rect["h"] - block) // 2 + CAP * scale
    out = []
    for i, line in enumerate(lines):
        width = int(f.getlength(line)) if f is not None else len(line) * 7 * scale
        if align == "left":
            x = rect["x"]
        elif align == "right":
            x = rect["x"] + rect["w"] - width
        else:
            x = rect["x"] + (rect["w"] - width) // 2
        out.append((x, base + i * PITCH * scale))
    return out


def ink_mask(lines: list[str], rect: dict, size: tuple[int, int], scale: int = 1, align: str = "center"):
    """Boolean mask (h, w) of every pixel the letters cover, over the whole screen."""
    f = font(scale)
    img = Image.new("1", size, 0)
    if f is None:
        return np.zeros((size[1], size[0]), dtype=bool)
    draw = ImageDraw.Draw(img)
    draw.fontmode = "1"
    for line, (x, b) in zip(lines, layout(lines, rect, scale, align)):
        draw.text((x, b), line, font=f, anchor="ls", fill=1)
    return np.array(img, dtype=bool)


def hex_rgb(c: str) -> tuple[int, int, int]:
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))


def render(img: Image.Image, sign: dict, text: str) -> Image.Image:
    """The painting with the sign's letters on it, as the game shows it (preview tool)."""
    lines = shown_lines(text, sign.get("case", "as_is"))
    ink = ink_mask(lines, sign["rect"], img.size, sign.get("scale", 1), sign.get("align", "center"))
    rgb = np.array(img.convert("RGB"))
    if sign.get("surface"):
        face = np.zeros(ink.shape, dtype=bool)
        for c in sign["surface"]:
            face |= (rgb == hex_rgb(c)).all(axis=2)
        ink &= face
    rgb[ink] = hex_rgb(sign["ink"])
    return Image.fromarray(rgb)
