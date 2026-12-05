"""Imports finished music (for example Suno downloads) as game-ready cues.

For each file named by its cue ID (mus.village.wav, mus.victory.mp3, ...), or passed as
mus.village=/path/to/file:

  1. decode with ffmpeg (any format ffmpeg reads) to 44.1 kHz stereo,
  2. trim silence at both ends,
  3. loops: estimate the tempo near the cue's configured BPM, pick a whole number of bars
     inside the cue's target length, find the start where the music repeats best, make the
     seam continuous with a short equal-power crossfade, no fade-out;
     stingers: keep the strongest opening within the target length, ending where the
     sound is quietest, with a short tail fade,
  4. level to the target loudness (EBU R128 integrated, measured by ffmpeg) with a soft
     peak ceiling,
  5. encode OGG Vorbis to game/assets/audio/music/<name>.ogg,
  6. point the cue's `stream` (and exact `bpm`) in game/config/audio.json at the new file.

Usage (from the repo root):
    python tools/audio/import_music.py                       # every mus.*.* in the incoming folder
    python tools/audio/import_music.py mus.village=~/Downloads/take3.wav mus.victory=fanfare.mp3
    python tools/audio/import_music.py --dry-run ...         # report only, write nothing

Placeholders under game/assets/audio/placeholder/ are never deleted. Report lines carry cue
IDs and numbers only.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np

SR = 44100
ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "game" / "config" / "audio.json"
INCOMING = ROOT / "game" / "assets" / "audio" / "incoming"
OUT_DIR = ROOT / "game" / "assets" / "audio" / "music"
AUDIO_EXT = {".wav", ".mp3", ".ogg", ".flac", ".m4a", ".aac", ".aiff", ".aif"}

# Kept length in seconds per cue (docs/sound-direction.md and the Suno prompt sheet).
TARGETS = {
    "mus.title": (60, 90), "mus.village": (60, 90), "mus.overworld": (80, 110),
    "mus.shop": (50, 70), "mus.conversation": (70, 100), "mus.encounter": (40, 60),
    "mus.night": (80, 120), "mus.victory": (4, 8), "mus.failure": (3, 5),
}
DEFAULT_LOOP_TARGET = (60, 100)
DEFAULT_STINGER_TARGET = (3, 8)
MIN_LOOP_BARS = 16  # brief: no tiny loops
TARGET_LUFS = -16.0
CEILING = 0.89  # about -1 dBFS
SEAM_MS = 60
STINGER_TAIL_MS = 250
BEATS_PER_BAR = 4


# ------------------------------------------------------------------ io

def decode(path: Path) -> np.ndarray:
    """Any ffmpeg-readable file -> float32 array (2, n) at SR."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "2",
                          "-ar", str(SR), "-"], check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype="<f4").reshape(-1, 2).T.astype(np.float64)


def write_wav(path: Path, x: np.ndarray) -> None:
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2").T.reshape(-1)
    import wave
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def integrated_lufs(x: np.ndarray) -> float:
    """EBU R128 integrated loudness via ffmpeg's ebur128 filter."""
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "m.wav"
        write_wav(wav, x)
        err = subprocess.run(["ffmpeg", "-nostats", "-i", str(wav), "-af", "ebur128", "-f", "null", "-"],
                             capture_output=True, text=True).stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", err)
    if not m:
        rms = np.sqrt((x ** 2).mean()) or 1e-9
        return 20 * np.log10(rms) - 0.7
    return float(m[-1])


def encode_ogg(x: np.ndarray, out: Path, quality: int = 6) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "e.wav"
        write_wav(wav, x)
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(wav), "-c:a", "libvorbis", "-q:a",
                        str(quality), "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:a",
                        "+bitexact", str(out)], check=True)


# ------------------------------------------------------------------ analysis

def trim_silence(x: np.ndarray, threshold_db: float = -50.0) -> np.ndarray:
    env = np.max(np.abs(x), axis=0)
    loud = np.nonzero(env > 10 ** (threshold_db / 20))[0]
    if len(loud) == 0:
        return x[:, :0]
    return x[:, loud[0]: loud[-1] + 1]


HOP = 512


def onset_envelope(mono: np.ndarray) -> np.ndarray:
    """Spectral flux per HOP frame."""
    n = (len(mono) - 2048) // HOP
    if n <= 4:
        return np.zeros(1)
    idx = np.arange(2048)[None, :] + HOP * np.arange(n)[:, None]
    frames = mono[idx] * np.hanning(2048)
    mag = np.log1p(np.abs(np.fft.rfft(frames, axis=1)) * 10)
    flux = np.maximum(np.diff(mag, axis=0), 0).sum(axis=1)
    flux -= flux.mean()
    return flux


def estimate_bpm(mono: np.ndarray, nominal: float) -> float:
    """Tempo from onset autocorrelation, searched within 0.75x to 1.33x of `nominal`
    (half and double time folded in)."""
    env = onset_envelope(mono)
    if len(env) < 64:
        return nominal
    ac = np.correlate(env, env, mode="full")[len(env) - 1:]
    fps = SR / HOP
    best, best_score = nominal, -np.inf
    for bpm in np.arange(nominal * 0.75, nominal * 1.33, 0.1):
        score = 0.0
        for mult, w in ((1, 1.0), (2, 0.5), (4, 0.25), (0.5, 0.3)):
            lag = fps * 60.0 / bpm * mult
            i = int(round(lag))
            if 1 <= i < len(ac) - 1:
                frac = lag - int(lag)
                score += w * (ac[int(lag)] * (1 - frac) + ac[int(lag) + 1] * frac)
        if score > best_score:
            best, best_score = bpm, score
    return float(best)


def band_features(mono: np.ndarray, hop: int = 1024, bands: int = 48) -> np.ndarray:
    n = (len(mono) - 4096) // hop
    idx = np.arange(4096)[None, :] + hop * np.arange(max(n, 1))[:, None]
    idx = np.clip(idx, 0, len(mono) - 1)
    spec = np.abs(np.fft.rfft(mono[idx] * np.hanning(4096), axis=1))
    edges = np.unique(np.geomspace(2, spec.shape[1] - 1, bands + 1).astype(int))
    feats = np.log1p(np.stack([spec[:, a:b].mean(axis=1) for a, b in zip(edges[:-1], edges[1:])], axis=1) * 100)
    return feats - feats.mean(axis=0)  # correlation, not overall loudness


@dataclass
class LoopChoice:
    start: int
    length: int
    bars: int
    bpm: float
    similarity: float


def choose_loop(x: np.ndarray, nominal_bpm: float, target: tuple[float, float]) -> LoopChoice:
    mono = x.mean(axis=0)
    bpm = estimate_bpm(mono, nominal_bpm)
    bar = BEATS_PER_BAR * 60.0 / bpm * SR
    total = x.shape[1]
    seam = int(SEAM_MS / 1000 * SR)
    lo_bars = max(MIN_LOOP_BARS, int(np.ceil(target[0] * SR / bar)))
    hi_bars = max(lo_bars, int(target[1] * SR / bar))
    # Whole phrases (multiples of 4 bars) within the target that fit in the track.
    candidates = [b for b in range(hi_bars, lo_bars - 1, -1) if b % 4 == 0 and b * bar + seam < total]
    if not candidates:
        b = int((total - seam - 1) // bar) // 4 * 4
        if b < 8:
            raise ValueError("track too short to loop")
        candidates = [b]
    hop = 1024
    feats = band_features(mono, hop)
    fps = SR / hop
    win = int(8 * fps)
    best: LoopChoice | None = None
    sq = (feats ** 2).sum(axis=1)
    csq = np.concatenate([[0.0], np.cumsum(sq)])
    lo = int(0.1 * len(feats))  # prefer the steady middle: skip the first 10% for the start
    for bars in candidates:
        lag0 = bars * bar / hop
        best_here = (-2.0, 0, 0)
        # The tempo estimate is approximate: search lags within 0.6% of the nominal one.
        for lag in range(int(lag0 * 0.994), int(lag0 * 1.006) + 2):
            n = len(feats) - lag - win
            if n <= lo:
                continue
            d = (feats[:-lag] * feats[lag:]).sum(axis=1)
            cd = np.concatenate([[0.0], np.cumsum(d)])
            t = np.arange(lo, n)
            num = cd[t + win] - cd[t]
            den = np.sqrt((csq[t + win] - csq[t]) * (csq[t + lag + win] - csq[t + lag])) + 1e-9
            sc = num / den
            i = int(np.argmax(sc))
            if sc[i] > best_here[0]:
                best_here = (float(sc[i]), int(t[i]), lag)
        sim, t, lag = best_here
        if sim < -1:
            continue
        start = _quiet_onset(mono, t * hop, int(bar / BEATS_PER_BAR))
        length = _refine_length(mono, start, lag * hop)
        start = min(start, total - length - seam - 1)
        choice = LoopChoice(start, length, bars, bars * BEATS_PER_BAR * 60.0 * SR / length, sim)
        # Longest first; a shorter loop wins only by repeating clearly better.
        if best is None or choice.similarity > best.similarity + 0.02:
            best = choice
    if best is None:
        raise ValueError("no loop found")
    return best


def _refine_length(mono: np.ndarray, start: int, length: int, search_ms: float = 12.0) -> int:
    """Sample-accurate loop length: the shift where the audio after the end best matches
    the audio after the start (waveform cross-correlation over 150 ms)."""
    w = int(0.15 * SR)
    r = int(search_ms / 1000 * SR)
    a = mono[start:start + w]
    if start + length + r + w > len(mono) or len(a) < w:
        return length
    seg = mono[start + length - r:start + length + r + w]
    corr = np.correlate(seg, a, mode="valid")
    norms = np.sqrt(np.convolve(seg ** 2, np.ones(w), mode="valid")) * (np.linalg.norm(a) + 1e-9) + 1e-9
    return length - r + int(np.argmax(corr / norms))


def _quiet_onset(mono: np.ndarray, around: int, beat: int) -> int:
    """Within half a beat of `around`, the point with the least energy over 20 ms."""
    w = int(0.02 * SR)
    lo = max(0, around - beat // 2)
    hi = min(len(mono) - w, around + beat // 2)
    if hi <= lo:
        return around
    energy = np.convolve(mono[lo:hi + w] ** 2, np.ones(w), mode="valid")[: hi - lo]
    return lo + int(np.argmin(energy))


def cut_loop(x: np.ndarray, c: LoopChoice) -> np.ndarray:
    """Segment [start, start+length) whose first SEAM_MS is blended with what follows the
    end, so the wrap from the last sample to the first is continuous."""
    seam = int(SEAM_MS / 1000 * SR)
    s, L = c.start, c.length
    y = x[:, s:s + L].copy()
    after = x[:, s + L:s + L + seam]
    ramp = np.sin(np.linspace(0, np.pi / 2, seam)) ** 2
    y[:, :seam] = after * np.sqrt(1 - ramp) + y[:, :seam] * np.sqrt(ramp)
    return y


def cut_stinger(x: np.ndarray, target: tuple[float, float]) -> np.ndarray:
    lo, hi = int(target[0] * SR), int(target[1] * SR)
    if x.shape[1] <= hi:
        y = x.copy()
    else:
        mono = np.abs(x.mean(axis=0))
        w = int(0.05 * SR)
        env = np.convolve(mono[: hi + w], np.ones(w) / w, mode="same")
        end = lo + int(np.argmin(env[lo:hi]))
        y = x[:, :end].copy()
    tail = min(int(STINGER_TAIL_MS / 1000 * SR), y.shape[1])
    y[:, -tail:] *= np.linspace(1, 0, tail) ** 2
    return y


def level(x: np.ndarray, lufs_target: float = TARGET_LUFS) -> tuple[np.ndarray, float, float]:
    before = integrated_lufs(x)
    y = x * 10 ** ((lufs_target - before) / 20)
    # Soft ceiling: unchanged below 0.8, smoothly limited above.
    knee = 0.8
    over = np.abs(y) > knee
    y[over] = np.sign(y[over]) * (knee + (CEILING - knee) * np.tanh((np.abs(y[over]) - knee) / (CEILING - knee)))
    return y, before, integrated_lufs(y)


# ------------------------------------------------------------------ config

def update_config(text: str, cue: str, stream: str, bpm: float) -> str:
    """Rewrites one music cue's stream and bpm in place, keeping the file's layout."""
    pat = re.compile(r'("%s"\s*:\s*\{[^{}]*?"stream"\s*:\s*)"[^"]*"' % re.escape(cue))
    text, n = pat.subn(lambda m: m.group(1) + json.dumps(stream), text, count=1)
    if n != 1:
        raise KeyError(f"{cue} not found in audio.json")
    pat_bpm = re.compile(r'("%s"\s*:\s*\{[^{}]*?"bpm"\s*:\s*)[\d.]+' % re.escape(cue))
    text = pat_bpm.sub(lambda m: m.group(1) + f"{bpm:.4f}".rstrip("0").rstrip("."), text, count=1)
    json.loads(text)  # still valid
    return text


# ------------------------------------------------------------------ main

def find_inputs(args: list[str], incoming: Path) -> list[tuple[str, Path]]:
    pairs = []
    if args:
        for a in args:
            cue, _, path = a.partition("=")
            if not path:
                p = Path(cue)
                cue = p.name.rsplit(".", 1)[0]
                path = str(p)
            pairs.append((cue, Path(path).expanduser()))
    elif incoming.is_dir():
        for p in sorted(incoming.iterdir()):
            if p.suffix.lower() in AUDIO_EXT and p.name.startswith("mus."):
                pairs.append((p.name[: -len(p.suffix)], p))
    return pairs


def import_cue(cue: str, path: Path, cfg: dict, dry_run: bool = False) -> dict:
    music = cfg["music"]
    if cue not in music:
        raise KeyError(f"unknown music cue {cue}")
    entry = music[cue]
    stinger = bool(entry.get("stinger", False))
    target = TARGETS.get(cue, DEFAULT_STINGER_TARGET if stinger else DEFAULT_LOOP_TARGET)
    x = trim_silence(decode(path))
    if x.shape[1] < SR:
        raise ValueError("less than 1 s of sound")
    report = {"cue": cue, "input_s": round(x.shape[1] / SR, 2)}
    if stinger:
        y = cut_stinger(x, target)
        bpm = float(entry.get("bpm", 120))
    else:
        c = choose_loop(x, float(entry.get("bpm", 100)), target)
        y = cut_loop(x, c)
        bpm = c.bpm
        report.update({"bars": c.bars, "bpm": round(c.bpm, 2), "start_s": round(c.start / SR, 2),
                       "similarity": round(c.similarity, 3)})
    y, before, after = level(y)
    report.update({"kept_s": round(y.shape[1] / SR, 2), "lufs_in": round(before, 1), "lufs_out": round(after, 1),
                   "peak": round(float(np.max(np.abs(y))), 3)})
    name = cue.split(".", 1)[1]
    out = OUT_DIR / f"{name}.ogg"
    report["output"] = str(out.relative_to(ROOT))
    if not dry_run:
        encode_ogg(y, out)
        text = update_config(CONFIG.read_text(encoding="utf-8"), cue, f"res://assets/audio/music/{name}.ogg", bpm)
        CONFIG.write_text(text, encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("inputs", nargs="*", help="mus.<cue>=<file>, or files named mus.<cue>.<ext>")
    ap.add_argument("--incoming", type=Path, default=INCOMING)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    if shutil.which("ffmpeg") is None:
        print("ffmpeg not found", file=sys.stderr)
        return 2
    pairs = find_inputs(args.inputs, args.incoming)
    if not pairs:
        print(f"no inputs: pass mus.<cue>=<file> or put mus.<cue>.<ext> files in {args.incoming}", file=sys.stderr)
        return 1
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    failed = 0
    for cue, path in pairs:
        try:
            r = import_cue(cue, path, cfg, args.dry_run)
            extra = f" {r['bars']} bars @ {r['bpm']} bpm from {r['start_s']}s, match {r['similarity']}" if "bars" in r else " stinger"
            print(f"OK   {cue}: {r['kept_s']}s{extra}, {r['lufs_in']} -> {r['lufs_out']} LUFS, peak {r['peak']}, {r['output']}")
        except Exception as e:  # report and continue with the other cues
            failed += 1
            print(f"FAIL {cue}: {e}", file=sys.stderr)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
