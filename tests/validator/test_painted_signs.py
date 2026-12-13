"""Sign text on painted screens (D-058, docs/painted/signs.md)."""
import json

import pytest
from PIL import Image, ImageDraw

from herencia_validator import signs
from test_painted import C1, C2, C3, PAINTED, pws  # noqa: F401  (fixture reused)

KEY = "tst.str.sign_a"


def _strings(ws, es, en="Sign"):
    def put(loc, text):
        def fn(d):
            d["strings"][KEY] = text
        ws.edit(f"strings/{loc}.json", fn)
    put("es-MX", es)
    if en is not None:
        put("en", en)


def _sign(**kw):
    s = {"id": "sign_a", "rect": {"x": 8, "y": 2, "w": 80, "h": 12}, "text": KEY, "ink": C1, "surface": [C2.lower()]}
    s.update(kw)
    return s


@pytest.fixture
def sws(pws):
    _strings(pws, "Café")
    pws.edit(PAINTED, lambda d: d["screens"][0].update(signs=[_sign()]))
    return pws


def _codes(ws):
    return sorted({i.code for i in ws.run().issues if i.code.startswith(("E_SIGN", "W_SIGN", "E_PAINTED", "E_SCHEMA",
                                                                           "E_STRING", "E_LOCAL"))})


def test_clean_sign(sws):
    assert _codes(sws) == []


def test_text_too_wide_for_rect(sws):
    _strings(sws, "Frutas y verduras frescas")
    assert "E_SIGN_FIT" in _codes(sws)


def test_accent_needs_headroom(sws):
    # 8 px tall rect holds capitals but not the accent above them
    sws.edit(PAINTED, lambda d: d["screens"][0]["signs"][0]["rect"].update(h=8))
    _strings(sws, "CAFE")
    assert _codes(sws) == []
    _strings(sws, "CAFÉ")
    assert "E_SIGN_FIT" in _codes(sws)


def test_two_lines_by_line_break(sws):
    _strings(sws, "Frutas\ny verduras")
    assert "E_SIGN_FIT" in _codes(sws)
    sws.edit(PAINTED, lambda d: d["screens"][0]["signs"][0]["rect"].update(y=2, h=26))
    assert _codes(sws) == []


def test_missing_glyph(sws):
    _strings(sws, "Caf中")
    assert "E_SIGN_GLYPH" in _codes(sws)


def test_rect_outside_screen(sws):
    sws.edit(PAINTED, lambda d: d["screens"][0]["signs"][0]["rect"].update(x=60, w=60))
    assert "E_PAINTED_BOUNDS" in _codes(sws)


def test_ink_outside_palette(sws):
    sws.edit(PAINTED, lambda d: d["screens"][0]["signs"][0].update(ink="#123456"))
    assert "E_SIGN_INK" in _codes(sws)


def test_surface_colour_not_on_the_sign(sws):
    sws.edit(PAINTED, lambda d: d["screens"][0]["signs"][0].update(surface=[C3]))
    assert "E_SIGN_SURFACE" in _codes(sws)


def test_letters_mostly_hidden_behind_painted_wire(sws):
    path = sws.root / "tst_core" / "assets/painted/p1_ground.png"
    img = Image.open(path).convert("RGBA")
    ImageDraw.Draw(img).rectangle((8, 2, 88, 10), fill=tuple(int(C1[i:i + 2], 16) for i in (1, 3, 5)) + (255,))
    img.save(path)
    assert "W_SIGN_HIDDEN" in _codes(sws)


def test_reading_spot_must_be_open_ground(sws):
    sws.edit(PAINTED, lambda d: d["screens"][0]["signs"][0].update(read_at=[20, 30]))
    assert _codes(sws) == []
    sws.edit(PAINTED, lambda d: d["screens"][0]["signs"][0].update(read_at=[20, 4]))
    assert "E_PAINTED_BLOCKED" in _codes(sws)


def test_text_key_must_exist_and_ids_are_local(sws):
    sws.edit(PAINTED, lambda d: d["screens"][0]["signs"][0].update(text="tst.str.nowhere"))
    assert "E_STRING_MISSING" in _codes(sws)
    sws.edit(PAINTED, lambda d: d["screens"][0]["signs"][0].update(text=KEY, id="start"))
    assert "E_LOCAL_DUPLICATE" in {i.code for i in sws.run().issues}


def test_blank_text(sws):
    _strings(sws, "  ")
    assert "E_SIGN_EMPTY" in _codes(sws)


def test_upper_case_is_measured(sws):
    _strings(sws, "café")
    sws.edit(PAINTED, lambda d: d["screens"][0]["signs"][0].update(case="upper"))
    sws.edit(PAINTED, lambda d: d["screens"][0]["signs"][0]["rect"].update(h=8))
    assert "E_SIGN_FIT" in _codes(sws)   # É needs room above the capitals


def test_reports_carry_no_sign_text(sws):
    _strings(sws, "Frutas y verduras frescas")
    out = json.dumps([i.__dict__ for i in sws.run().issues], default=str)
    assert "Frutas" not in out


def test_layout_matches_the_engine_rule():
    # Same numbers as game/tests/test_painted_signs.gd test_layout_centres_and_aligns_like_the_validator
    rect = {"x": 10, "y": 20, "w": 100, "h": 40}
    assert signs.layout(["AB", "cd"], rect) == [(53, 37), (53, 51)]
    assert signs.layout(["AB"], rect, align="right")[0][0] == 96


def test_engine_content_signs_validate():
    from pathlib import Path
    from herencia_validator.semantic import Validator
    root = Path(__file__).resolve().parents[2]
    res = Validator(root / "schemas").run([root / "content"])
    assert not [i for i in res.issues if "SIGN" in i.code]
