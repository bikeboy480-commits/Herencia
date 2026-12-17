"""Stair flights on painted screens (docs/painted/stairs.md)."""
from PIL import Image

from test_painted import PAINTED, H, W, pws  # noqa: F401  (pws is a fixture)

ST = ("E_STAIRS", "W_STAIRS", "E_PAINTED_BOUNDS", "E_PAINTED_SIZE", "E_SCHEMA", "W_ASSET_MISSING",
      "E_LOCAL_DUPLICATE")


def _codes(ws):
    return sorted({i.code for i in ws.run().issues if i.code.startswith(ST)})


def _with(ws, *flights):
    ws.edit(PAINTED, lambda d: d["screens"][0].update(stairs=list(flights)))
    return _codes(ws)


def _mask(ws, box, size=(W, H)):
    path = ws.root / "tst_core" / "assets/painted/p1_stairs.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    img.paste((255, 255, 255, 255), box)
    img.save(path)
    return "assets/painted/p1_stairs.png"


AREA = [[4, 4], [20, 4], [20, 40], [4, 40]]


def test_clean_area_and_mask(pws):
    assert _with(pws, {"id": "west", "area": AREA, "climb_speed": 0.5, "bob_px": 2}) == []
    assert _with(pws, {"id": "west", "mask": _mask(pws, (4, 4, 20, 40)), "rises": "left"}) == []


def test_needs_area_or_mask(pws):
    assert "E_SCHEMA" in _with(pws, {"id": "west"})


def test_speed_range(pws):
    assert "E_SCHEMA" in _with(pws, {"id": "west", "area": AREA, "climb_speed": 0.1})


def test_area_outside_screen(pws):
    assert "E_PAINTED_BOUNDS" in _with(pws, {"id": "west", "area": [[4, 4], [200, 4], [4, 40]]})


def test_mask_size(pws):
    assert "E_PAINTED_SIZE" in _with(pws, {"id": "west", "mask": _mask(pws, (4, 4, 20, 40), size=(10, 10))})


def test_missing_mask(pws):
    assert "W_ASSET_MISSING" in _with(pws, {"id": "west", "mask": "assets/painted/nope.png"})


def test_off_ground(pws):
    # the solid seller spot at (40, 30) blocks 28..52 x 23..37; an area inside it covers no open ground
    assert "E_STAIRS_OFF_GROUND" in _with(pws, {"id": "west", "area": [[30, 25], [50, 25], [50, 35], [30, 35]]})


def test_surface_in_footsteps_table(pws):
    assert _with(pws, {"id": "west", "area": AREA, "surface": "stone"}) == []
    assert "W_STAIRS_SURFACE" in _with(pws, {"id": "west", "area": AREA, "surface": "marble"})


def test_duplicate_id(pws):
    assert "E_LOCAL_DUPLICATE" in _with(pws, {"id": "start", "area": AREA})
