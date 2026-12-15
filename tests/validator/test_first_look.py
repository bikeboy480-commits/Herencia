"""First-look establishing shots on painted screens (D-065, docs/painted/first-look.md)."""
from test_painted import C2, PAINTED, _png, pws  # noqa: F401  (pws is a fixture)

FL = ("E_FIRST_LOOK", "W_FIRST_LOOK", "E_PAINTED_ALPHA", "E_PAINTED_PALETTE", "E_SCHEMA", "W_ASSET_MISSING")


def _codes(ws):
    return sorted({i.code for i in ws.run().issues if i.code.startswith(FL)})


def _shot(**kw):
    shot = {"image": "assets/painted/p1_look.png",
            "path": [{"t": 0, "at": [0, 0]}, {"t": 4, "at": [64, 200]}, {"t": 8, "at": [64, 240]}]}
    shot.update(kw)
    return shot


def _with(ws, size=(704, 600), **kw):
    _png(ws, "assets/painted/p1_look.png", C2, size=size)
    ws.edit(PAINTED, lambda d: d["screens"][0].update(first_look=_shot(**kw)))
    return _codes(ws)


def test_clean_shot(pws):
    assert _with(pws) == []


def test_canvas_smaller_than_view(pws):
    assert "E_FIRST_LOOK_SIZE" in _with(pws, size=(600, 600))


def test_view_past_canvas(pws):
    assert "E_FIRST_LOOK_BOUNDS" in _with(pws, size=(704, 560))


def test_keys_run_forward_from_zero(pws):
    assert "E_FIRST_LOOK_PATH" in _with(pws, path=[{"t": 1, "at": [0, 0]}, {"t": 4, "at": [0, 10]}])
    assert "E_FIRST_LOOK_PATH" in _with(pws, path=[{"t": 0, "at": [0, 0]}, {"t": 0, "at": [0, 10]}])


def test_long_and_too_long(pws):
    assert "W_FIRST_LOOK_LONG" in _with(pws, path=[{"t": 0, "at": [0, 0]}, {"t": 14, "at": [0, 200]}])
    assert "E_FIRST_LOOK_PATH" in _with(pws, path=[{"t": 0, "at": [0, 0]}, {"t": 25, "at": [0, 200]}])


def test_fast_pan(pws):
    assert "W_FIRST_LOOK_FAST" in _with(pws, path=[{"t": 0, "at": [0, 0]}, {"t": 1, "at": [0, 240]}])


def test_light_layer_matches_canvas(pws):
    _png(pws, "assets/painted/p1_light.png", C2, 100, size=(640, 360))
    assert "E_FIRST_LOOK_SIZE" in _with(pws, light="assets/painted/p1_light.png")
    _png(pws, "assets/painted/p1_light.png", "#ffeeaa", 100, size=(704, 600))
    assert _with(pws, light="assets/painted/p1_light.png") == []   # soft alpha, any colour


def test_canvas_opaque_and_in_palette(pws):
    _png(pws, "assets/painted/p1_look.png", "#123456", size=(704, 600))
    pws.edit(PAINTED, lambda d: d["screens"][0].update(first_look=_shot()))
    assert "E_PAINTED_PALETTE" in _codes(pws)
    _png(pws, "assets/painted/p1_look.png", C2, 200, size=(704, 600))
    assert "E_PAINTED_ALPHA" in _codes(pws)


def test_audio_cue(pws):
    assert _with(pws, audio="mus.village") == []
    assert "W_FIRST_LOOK_CUE" in _with(pws, audio="sfx.no_such_cue")


def test_missing_canvas(pws):
    pws.edit(PAINTED, lambda d: d["screens"][0].update(first_look=_shot(image="assets/painted/nope.png")))
    assert "W_ASSET_MISSING" in _codes(pws)   # the game skips a shot whose canvas is missing
