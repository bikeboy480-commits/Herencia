"""Edge and shading standard (D-063, T-41, docs/ART_STANDARDS.md section 9): anchor is the square."""
import json
import subprocess
import sys

import numpy as np
from PIL import Image

from conftest import ROOT
from herencia_validator import edges
from test_painted import C1, PAINTED, _prop_png, _with_prop, pws  # noqa: F401

TOOLS = ROOT / "tools" / "art"
INK = edges.INK + (255,)
CLAY = (204, 106, 69, 255)
CLAY_DARK = (134, 57, 43, 255)
SQUARE_SCREEN = ROOT / "content" / "village_greybox" / "assets" / "painted" / "square" / "screen_05.png"


def _blob(rim_top, rim_side, fill=CLAY, w=24, h=28, thick=True):
    """A pot-like block on a transparent canvas: rim colours for the lit top/left and the shadow right/bottom."""
    a = np.zeros((h + 4, w + 4, 4), np.uint8)
    a[2:2 + h, 2:2 + w] = fill
    a[2, 2:2 + w] = rim_top
    a[2:2 + h, 2] = rim_top
    a[2:2 + h, 1 + w] = rim_side
    a[1 + h, 2:2 + w] = rim_side
    if thick:                       # the square's shadow-side line is 2 px
        a[2:1 + h, w] = rim_side
        a[h, 2:1 + w] = rim_side
    return Image.fromarray(a, "RGBA")


def _kinds(img, **kw):
    return [k for k, _ in edges.problems(edges.measure(img), **kw)]


def test_one_pixel_shadow_line_is_thin():
    assert _kinds(_blob(CLAY_DARK, INK, thick=False)) == ["thin_line"]


def test_speckle_is_a_miss():
    rng = np.random.default_rng(3)
    a = np.asarray(_blob(CLAY_DARK, INK)).copy()
    yy, xx = np.indices(a.shape[:2])
    inner = np.zeros(a.shape[:2], bool)
    inner[6:24, 6:20] = True
    specks = inner & ((yy + xx) % 2 == 0)                    # every other pixel, each a random shade
    shades = np.array([(230, 140, 100, 255), (180, 90, 60, 255), (240, 170, 120, 255)], np.uint8)
    a[specks] = shades[rng.integers(0, 3, specks.sum())]
    assert "speckle" in _kinds(Image.fromarray(a, "RGBA"))
    assert edges.measure(_blob(CLAY_DARK, INK))["speckle"] == 0


def test_closed_ink_ring_is_a_miss():
    assert _kinds(_blob(INK, INK)) == ["ring"]


def test_broken_outline_passes():
    assert _kinds(_blob(CLAY_DARK, INK)) == []


def test_no_outline_is_a_miss_except_hung_paper():
    assert _kinds(_blob(CLAY, CLAY)) == ["bare"]
    assert _kinds(_blob(CLAY, CLAY), kind="prop_papel_picado_green") == []


def test_soft_edges_are_a_miss():
    # a dark/light stripe pattern drawn with in-between colours on every step (anti-aliased)
    h, w = 30, 40
    a = np.zeros((h + 2, w + 2, 4), np.uint8)
    row = []
    for x in range(w):
        row.append([(40, 40, 60), (100, 100, 120), (160, 160, 180), (220, 220, 240), (160, 160, 180), (100, 100, 120)][x % 6])
    a[1:1 + h, 1:1 + w, :3] = np.array(row, np.uint8)[None]
    a[1:1 + h, 1:1 + w, 3] = 255
    m = edges.measure(Image.fromarray(a, "RGBA"))
    assert m["ramp"] > edges.RAMP
    assert "soft" in _kinds(Image.fromarray(a, "RGBA"))


def test_the_square_meets_its_own_standard():
    m = edges.measure(Image.open(SQUARE_SCREEN))
    assert m["ramp"] <= edges.RAMP_PAINTING
    assert _kinds(Image.open(SQUARE_SCREEN), painting=True) == []


def test_validator_warns_on_a_ringed_prop(pws):
    _prop_png(pws, outline=False, color="#202030")       # all near-black: a closed ring
    assert _with_prop(pws) == ["W_PROP_EDGE"]


def test_validator_passes_the_square_style_prop(pws):
    _prop_png(pws)
    assert _with_prop(pws) == []


def test_edge_check_tool(tmp_path):
    good, bad = tmp_path / "good.png", tmp_path / "bad.png"
    _blob(CLAY_DARK, INK).save(good)
    _blob(INK, INK).save(bad)
    r = subprocess.run([sys.executable, str(TOOLS / "edge_check.py"), str(good)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout
    r = subprocess.run([sys.executable, str(TOOLS / "edge_check.py"), str(good), str(bad), "--csv",
                        str(tmp_path / "out.csv")], capture_output=True, text=True)
    assert r.returncode == 1 and "closed dark outline" in r.stdout
    assert (tmp_path / "out.csv").read_text().count("\n") == 3


def test_edge_fix_breaks_the_ring_on_the_lit_side_only(tmp_path):
    src, dst, diff = tmp_path / "a.png", tmp_path / "b.png", tmp_path / "d.png"
    _blob(INK, INK).save(src)
    r = subprocess.run([sys.executable, str(TOOLS / "edge_fix.py"), str(src), str(dst), "--diff", str(diff)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    before = np.asarray(Image.open(src).convert("RGBA")).astype(int)
    after = np.asarray(Image.open(dst).convert("RGBA")).astype(int)
    changed = np.argwhere(np.abs(before - after).sum(-1) > 0)
    assert len(changed)
    lit = [(y, x) for y, x in changed if y == 2 or x == 2]
    assert lit                                               # the lit top row and left column lost their ink
    assert all(y == 2 or x == 2 or y >= 28 or x >= 24 for y, x in changed)   # nothing changed in the middle
    assert tuple(after[29, 25]) == INK                       # shadow corner keeps the ink
    assert _kinds(Image.open(dst)) == []
    assert diff.exists()


def test_edge_fix_never_edits_in_place(tmp_path):
    src = tmp_path / "a.png"
    _blob(INK, INK).save(src)
    r = subprocess.run([sys.executable, str(TOOLS / "edge_fix.py"), str(src), str(src)], capture_output=True, text=True)
    assert r.returncode != 0


def test_audit_list_names_shipped_images():
    audit = json.loads((ROOT / "art" / "edges" / "audit.json").read_text())
    for key, entry in audit["images"].items():
        pack, rel = key.split(":", 1)
        assert (ROOT / "content" / pack / rel).exists(), key
        assert set(entry["miss"]) <= {"ring", "bare", "soft", "shades", "speckle", "thin_line"}


def test_stone_check_anchor_and_earth_stone(tmp_path):
    r = subprocess.run([sys.executable, str(TOOLS / "stone_check.py")], capture_output=True, text=True)
    assert r.returncode == 0 and "anchor" in r.stdout
    tan = tmp_path / "deck.png"
    Image.new("RGB", (40, 40), (179, 138, 94)).save(tan)             # earth and adobe ramp
    r = subprocess.run([sys.executable, str(TOOLS / "stone_check.py"), str(tan), "--box", "0,0,40,40:deck"],
                       capture_output=True, text=True)
    assert r.returncode == 1 and "MISS deck" in r.stdout
    grey = tmp_path / "cobble.png"
    Image.new("RGB", (40, 40), (140, 122, 114)).save(grey)           # cantera ramp
    r = subprocess.run([sys.executable, str(TOOLS / "stone_check.py"), str(grey), "--box", "0,0,40,40"],
                       capture_output=True, text=True)
    assert r.returncode == 0


def test_merchandise_skips_speckle_and_shades():
    m = {"rim": 100, "rim_dark": 0.6, "top_dark": 0.2, "steps": 100, "soft": 0.1, "ramp": 0.01,
         "speckle": 0.3, "line2": 0.6, "shades": 6}
    assert {k for k, _ in edges.problems(m, kind="sack")} == {"speckle", "shades"}
    assert edges.problems(m, kind="stock_shelf_a") == []
