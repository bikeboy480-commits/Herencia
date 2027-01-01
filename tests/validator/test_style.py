"""Riverside style (D-063 amended 2027-01-01, docs/ART_STANDARDS.md section 9)."""
import json
import subprocess
import sys

import numpy as np
import pytest
from PIL import Image

from conftest import ROOT
from herencia_validator import style
from test_painted import PAINTED, _issues, _png, pws  # noqa: F401

ASSETS = json.loads((ROOT / "art" / "style" / "test-assets" / "expected.json").read_text())
PACK = ROOT / "content" / "village_greybox"
TOOL = ROOT / "tools" / "art" / "style_check.py"
SIZE = (640, 352)


def _area(name):
    d = json.loads((PACK / "painted" / f"{name}.json").read_text())
    return style.compose(d["screens"], d.get("props", []), lambda rel: Image.open(PACK / rel))


@pytest.mark.parametrize("case", ASSETS, ids=lambda c: c["asset"])
def test_permanent_assets(case):
    """Seven right and wrong examples. The freshly painted house is a known false alarm: never tune it away."""
    m = style.measure(Image.open(ROOT / "art" / "style" / "test-assets" / case["image"]), case["box"])
    assert m == pytest.approx(case["values"], abs=0.1)
    assert style.misses(m, style.load("limits.json")["assets"][case["kind"]]) == case["flags"]


def test_the_riverside_hits_its_own_target():
    """The same numbers as the shared package gives ChatGPT (handoff/riverside-style/expected.json)."""
    m = style.measure(_area("riverside_west"))
    assert m == pytest.approx({"line_weight": 50.1, "line_count": 38.0, "blurry_edges": 12.0, "stray_pixels": 21.4,
                               "shades": 6, "detail": 8.2, "shadow": 14.0, "near_black": 1.5}, abs=0.1)
    limits = style.load("limits.json")["whole_painting"]
    assert {style.verdict(v, limits[k]) for k, v in m.items()} == {"target"}


def test_area_list():
    areas = style.load("areas.json")["areas"]
    assert [k for k, e in areas.items() if e["status"] == "master"] == ["vgb.section.riverside_west"]
    assert [k for k, e in areas.items() if e["status"] == "exception"] == ["vgb.section.square"]
    for e in areas.values():
        assert bool(e.get("miss")) == (e["status"] in ("waiting", "exception"))
        assert set(e.get("miss", [])) <= set(style.load("limits.json")["whole_painting"])


def test_a_plain_wall_is_never_too_plain():
    assert style.load("limits.json")["materials"]["wall"]["detail"]["allowed"][0] == 0


def _big(pws, glow=True):
    """One flat 640x352 screen: far too plain for an outdoor area."""
    for rel, alpha in (("ground", 255), ("glow", 0)):
        _png(pws, f"assets/painted/big_{rel}.png", alpha=alpha, size=SIZE)

    def edit(d):
        s = d["screens"][0]
        s.update(size=list(SIZE), image="assets/painted/big_ground.png", cutouts=[])
        if glow:
            s["night_glow"] = "assets/painted/big_glow.png"
        d["screens"] = [s]
    pws.edit(PAINTED, edit)


def test_validator_stops_an_outdoor_area_outside_the_limits(pws):
    _big(pws)
    assert "W_STYLE_AREA" in _issues(pws, "W_STYLE")


def test_rooms_are_not_judged_by_the_riverside(pws):
    _big(pws, glow=False)
    assert "W_STYLE_AREA" not in _issues(pws, "W_STYLE")


def test_validator_listed_and_stale_misses(pws, monkeypatch):
    _big(pws)
    limits, missed = style.load("limits.json"), ["line_weight", "line_count", "detail", "shadow"]
    listed = {"areas": {"tst.section.plaza": {"status": "waiting", "miss": missed}}}
    monkeypatch.setattr(style, "load", lambda name: listed if name == "areas.json" else limits)
    assert not {"W_STYLE_AREA", "W_STYLE_STALE"} & set(_issues(pws, "W_STYLE"))
    missed.append("near_black")
    assert "W_STYLE_STALE" in _issues(pws, "W_STYLE")


def test_tool(tmp_path):
    flat = tmp_path / "flat.png"
    Image.fromarray(np.full((SIZE[1] * 2, SIZE[0] * 2, 3), 128, np.uint8)).save(flat)

    def run(*args):
        return subprocess.run([sys.executable, str(TOOL), *map(str, args)], capture_output=True, text=True)
    r = run(flat, "--to", "640x352", "--box", "wall:0,0,100,100")
    assert r.returncode == 1 and "whole painting, 640x352" in r.stdout and "wall" in r.stdout
    r = run("--join", "riverside_west", flat, "--edge", "right", "--along", "0,300:0,300")
    assert r.returncode == 1 and "MISS" in r.stdout
    r = run("--join", flat, flat)
    assert r.returncode == 0, r.stdout + r.stderr
