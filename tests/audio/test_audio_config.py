"""game/config/audio.json and the placeholder generator (D-020). Runs without Godot."""

import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CONFIG = json.loads((ROOT / "game/config/audio.json").read_text(encoding="utf-8"))
CUE_ID = re.compile(r"^(mus|sfx)\.[a-z0-9_]+(\.[a-z0-9_]+)*$")


def res_path(p: str) -> Path:
    assert p.startswith("res://"), p
    return ROOT / "game" / p[len("res://"):]


def test_cue_ids_and_kinds():
    for cid in CONFIG["music"]:
        assert CUE_ID.match(cid) and cid.startswith("mus."), cid
    for cid in CONFIG["sfx"]:
        assert CUE_ID.match(cid) and cid.startswith("sfx."), cid


def test_every_stream_exists():
    for cid, cue in CONFIG["music"].items():
        assert res_path(cue["stream"]).is_file(), cid
    for cid, cue in CONFIG["sfx"].items():
        assert cue["streams"], cid
        for p in cue["streams"]:
            assert res_path(p).is_file(), (cid, p)


def test_references_resolve():
    ctx = CONFIG["contexts"]
    music = set(CONFIG["music"])
    for cid in list(ctx["areas"].values()) + list(ctx["dialogues"].values()):
        assert cid in music, cid
    for key in ("conversation", "encounter"):
        assert ctx[key] in music and not CONFIG["music"][ctx[key]].get("stinger"), key
    for key in ("victory", "failure"):
        assert CONFIG["music"][ctx[key]].get("stinger") is True, key
    sfx = set(CONFIG["sfx"])
    for cid in CONFIG["footsteps"].values():
        assert cid in sfx, cid
    assert CONFIG["typing"]["key_cue"] in sfx and CONFIG["typing"]["accent_cue"] in sfx


def test_no_unreferenced_imported_music():
    """Imported music (tools/audio/import_music.py) must be in use; placeholders stay as fallbacks."""
    used = {res_path(c["stream"]).resolve() for c in CONFIG["music"].values()}
    folder = ROOT / "game/assets/audio/music"
    on_disk = {p.resolve() for p in folder.rglob("*.ogg")} if folder.is_dir() else set()
    assert on_disk <= used, sorted(str(p) for p in on_disk - used)


def _generator():
    pytest.importorskip("numpy")
    spec = importlib.util.spec_from_file_location("gen", ROOT / "tools/audio/generate_placeholders.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_generator_covers_every_file():
    gen = _generator()
    names = {f"music/{n}.ogg" for n in gen.MUSIC} | {f"sfx/{n}.ogg" for n in gen.SFX}
    on_disk = {str(p.relative_to(ROOT / "game/assets/audio/placeholder"))
               for p in (ROOT / "game/assets/audio/placeholder").rglob("*.ogg")}
    assert names == on_disk


def test_sfx_feel_limits():
    """Brief section 5: short, soft, quiet; menu cursor under 80 ms; no clipping."""
    gen = _generator()
    import numpy as np
    for name, fn in gen.SFX.items():
        x = fn()
        assert np.max(np.abs(x)) <= 0.7, name
        assert len(x) / gen.SR <= 1.2, name
    assert len(gen.SFX["ui_cursor"]()) / gen.SR < 0.08


def test_motif_is_five_notes_in_one_bar():
    gen = _generator()
    assert len(gen.MOTIF_DEGREES) == 5 and sum(gen.MOTIF_BEATS) == 4
    assert gen.motif(60, gen.MAJOR).split(", ")[0] == "G4 0.5"
