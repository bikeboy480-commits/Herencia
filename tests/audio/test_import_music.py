"""tools/audio/import_music.py: loop finding, seam, stinger cut, config rewrite. No ffmpeg needed."""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("im", ROOT / "tools/audio/import_music.py")
im = importlib.util.module_from_spec(spec)
sys.modules["im"] = im  # dataclasses look the module up
spec.loader.exec_module(im)
SR = im.SR


def fake_song(bpm=100.0, phrase_bars=16, repeats=5, seed=1):
    """A 'song': an intro, a 16-bar phrase of plucked random notes and kicks repeated, a fade-out."""
    rng = np.random.default_rng(seed)
    beat = 60.0 / bpm
    n = int(phrase_bars * 4 * beat * SR)
    phrase = np.zeros(n)
    t = np.arange(int(0.4 * SR)) / SR
    for i in range(phrase_bars * 8):  # eighth notes
        f = 220 * 2 ** (rng.integers(0, 12) / 12)
        start = int(i * beat / 2 * SR)
        note = np.sin(2 * np.pi * f * t) * np.exp(-t * 8) * (1.0 if i % 2 == 0 else 0.6)
        if i % 4 == 0:
            note += np.sin(2 * np.pi * 60 * t) * np.exp(-t * 20)
        end = min(n, start + len(note))
        phrase[start:end] += note[: end - start]
    # wrap the tails so the phrase repeats seamlessly
    body = np.tile(phrase, repeats)
    intro = 0.3 * np.sin(2 * np.pi * 330 * np.arange(int(3 * SR)) / SR)
    song = np.concatenate([np.zeros(SR // 2), intro, body])
    song[-6 * SR:] *= np.linspace(1, 0, 6 * SR)
    return np.stack([song, song]) * 0.3, n


def test_finds_whole_phrase_loop_at_tempo():
    x, phrase_len = fake_song()
    c = im.choose_loop(im.trim_silence(x), 100.0, (60, 90))
    assert c.bars == 32
    assert abs(c.length - 2 * phrase_len) <= 2
    assert abs(c.bpm - 100.0) < 0.05
    assert c.similarity > 0.9


def test_tempo_off_from_nominal():
    x, phrase_len = fake_song(bpm=96.0)
    c = im.choose_loop(im.trim_silence(x), 100.0, (60, 90))
    assert c.bars % 16 == 0
    assert abs(c.length - c.bars // 16 * phrase_len) <= 2


def test_seam_is_continuous():
    x, _ = fake_song()
    x = im.trim_silence(x)
    c = im.choose_loop(x, 100.0, (60, 90))
    y = im.cut_loop(x, c)
    assert y.shape[1] == c.length
    typical = np.abs(np.diff(y[0])).mean()
    assert abs(y[0, -1] - y[0, 0]) < 6 * typical + 1e-6
    # the wrap continues the original: first sample equals what follows the end in the source
    assert abs(y[0, 0] - x[0, c.start + c.length]) < 1e-9


def test_stinger_cut_within_target():
    x, _ = fake_song()
    y = im.cut_stinger(im.trim_silence(x), (4, 8))
    assert 4 * SR <= y.shape[1] <= 8 * SR
    assert abs(y[0, -1]) < 1e-6


def test_config_rewrite_keeps_layout():
    text = (ROOT / "game/config/audio.json").read_text(encoding="utf-8")
    out = im.update_config(text, "mus.village", "res://assets/audio/music/village.ogg", 99.5)
    cfg = json.loads(out)
    assert cfg["music"]["mus.village"]["stream"] == "res://assets/audio/music/village.ogg"
    assert cfg["music"]["mus.village"]["bpm"] == 99.5
    assert cfg["music"]["mus.shop"] == json.loads(text)["music"]["mus.shop"]
    assert len(out.splitlines()) == len(text.splitlines())
    with pytest.raises(KeyError):
        im.update_config(text, "mus.nope", "x", 1)


def test_inputs_named_by_cue(tmp_path):
    (tmp_path / "mus.village.wav").write_bytes(b"")
    (tmp_path / "notes.txt").write_text("x")
    (tmp_path / "other.mp3").write_bytes(b"")
    assert [c for c, _ in im.find_inputs([], tmp_path)] == ["mus.village"]
    assert im.find_inputs(["mus.shop=~/a b.mp3"], tmp_path)[0][0] == "mus.shop"
