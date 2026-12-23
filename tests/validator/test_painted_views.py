"""Camera views on painted screens (docs/painted/doors.md "Views", D-075)."""
from test_painted import PAINTED, H, W, pws  # noqa: F401  (pws is a fixture)


def _with(ws, area, show):
    rect = lambda r: dict(zip("xywh", r))  # noqa: E731
    ws.edit(PAINTED, lambda d: d["screens"][0].update(
        views=[{"id": "wall", "area": rect(area), "show": rect(show)}]))
    return sorted({i.code for i in ws.run().issues if i.code.startswith(("E_VIEW", "E_PAINTED_BOUNDS", "E_SCHEMA"))})


def test_clean_view(pws):
    assert _with(pws, (4, 4, 16, 16), (0, 0, W, H)) == []


def test_show_outside_the_screen(pws):
    assert "E_PAINTED_BOUNDS" in _with(pws, (4, 4, 16, 16), (0, 0, W + 8, H))


def test_show_larger_than_the_game_view(pws):
    assert "E_VIEW_SIZE" in _with(pws, (4, 4, 16, 16), (0, 0, 641, H))


def test_player_would_leave_the_picture(pws):
    assert _with(pws, (4, 4, 16, 40), (0, 0, W, 12)) == ["E_VIEW_FEET"]
