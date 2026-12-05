"""Generates Herencia's placeholder music loops and sound effects from code.

Everything here is synthesized from scratch (additive and FM synthesis, filtered noise,
chip waveforms) following docs/sound-direction.md. No samples, no recordings, and no
material from any referenced track. Melodies are original placeholders.

Usage (from the repo root):
    python tools/audio/generate_placeholders.py            # writes game/assets/audio/placeholder
    python tools/audio/generate_placeholders.py --out DIR  # somewhere else
    python tools/audio/generate_placeholders.py --wav      # keep WAV, skip OGG encoding

Needs numpy and ffmpeg (libvorbis). Output is deterministic for a given numpy version.
Loops are rendered with a tail that is wrapped back onto the start, so echoes and
decays continue across the loop point and the loop has no click or fade.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
import wave
import zlib
from pathlib import Path

import numpy as np

SR = 32000  # "32 kHz sample feel" (SNES-era)
ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUT = ROOT / "game" / "assets" / "audio" / "placeholder"

# The recurring theme motif in scale degrees (1 = tonic), with beat lengths.
# Placeholder only: the final motif is the composer's call.
MOTIF_DEGREES = [5, 8, 7, 6, 3]
MOTIF_BEATS = [0.5, 1.5, 0.5, 0.5, 1.0]

NOTE_INDEX = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def midi(name: str) -> int:
    """'C4' -> 60, 'F#3' -> 54, 'Bb4' -> 70."""
    letter, rest = name[0], name[1:]
    acc = 0
    while rest and rest[0] in "#b":
        acc += 1 if rest[0] == "#" else -1
        rest = rest[1:]
    return 12 * (int(rest) + 1) + NOTE_INDEX[letter] + acc


def hz(m: float) -> float:
    return 440.0 * 2.0 ** ((m - 69) / 12.0)


CHORDS = {
    "C": [0, 4, 7], "D": [2, 6, 9], "E": [4, 8, 11], "G": [7, 11, 14], "A": [9, 13, 16],
    "Am": [9, 12, 16], "Em": [4, 7, 11], "Dm": [2, 5, 9],
}


def chord_notes(name: str, octave: int = 3) -> list[int]:
    base = 12 * (octave + 1)
    return [base + n for n in CHORDS[name]]


def parse_melody(text: str) -> list[tuple[int | None, float]]:
    """'E5 1, r .5, G5 .5' -> [(64, 1.0), (None, .5), (67, .5)]."""
    out = []
    for tok in text.replace("|", ",").split(","):
        tok = tok.strip()
        if not tok:
            continue
        name, beats = tok.split()
        out.append((None if name == "r" else midi(name), float(beats)))
    return out


# ---------------------------------------------------------------- DSP helpers

RNG = np.random.default_rng(480)


def t_axis(seconds: float) -> np.ndarray:
    return np.arange(int(seconds * SR)) / SR


def fft_filter(x: np.ndarray, lo: float = 0.0, hi: float = SR / 2, soft: float = 0.15) -> np.ndarray:
    """Zero-phase band filter with soft edges (soft = fraction of the edge frequency)."""
    if len(x) < 8:
        return x
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    gain = np.ones_like(f)
    if lo > 0:
        gain *= np.clip((f - lo * (1 - soft)) / max(lo * soft * 2, 1e-6), 0, 1)
    if hi < SR / 2:
        gain *= np.clip((hi * (1 + soft) - f) / max(hi * soft * 2, 1e-6), 0, 1)
    return np.fft.irfft(spec * gain, len(x))


def env_ar(n: int, attack: float, release: float, sustain_s: float) -> np.ndarray:
    t = np.arange(n) / SR
    e = np.clip(t / max(attack, 1e-4), 0, 1)
    rel = np.clip(1 - (t - sustain_s) / max(release, 1e-4), 0, 1)
    return e * np.where(t > sustain_s, rel, 1.0)


def additive(f: float, seconds: float, amps, decays, detune_cents: float = 0.0,
             vibrato: tuple[float, float] = (0.0, 0.0), max_h: int = 24) -> np.ndarray:
    t = t_axis(seconds)
    out = np.zeros_like(t)
    fm = f * 2 ** (detune_cents / 1200)
    phase_mod = 0.0
    if vibrato[1] > 0:
        # vibrato depth in cents, onset after 0.15 s
        depth = (2 ** (vibrato[1] / 1200) - 1) * np.clip((t - 0.15) / 0.3, 0, 1)
        phase_mod = np.cumsum(depth * np.sin(2 * np.pi * vibrato[0] * t)) / SR
    for k in range(1, max_h + 1):
        if k * fm >= SR * 0.45:
            break
        a = amps(k)
        if a == 0:
            continue
        out += a * np.exp(-t * decays(k)) * np.sin(2 * np.pi * k * fm * (t + phase_mod))
    return out


# ---------------------------------------------------------------- instruments
# Each returns a mono float array. `dur` is the held length in seconds.

def pluck(m, dur, bright=0.5, decay=2.5, tail=1.2, pos=0.18):
    f = hz(m)
    n_sec = min(dur + tail, 3.0)
    sig = additive(f, n_sec, lambda k: abs(np.sin(np.pi * k * pos)) / k ** (1.6 - bright),
                   lambda k: decay * (1 + (k - 1) * (0.9 - bright * 0.5)))
    n = len(sig)
    sig *= env_ar(n, 0.002, 0.08, dur + tail * 0.5)
    # small body thump
    t = t_axis(n_sec)
    sig += 0.15 * np.sin(2 * np.pi * 110 * t) * np.exp(-t * 40)
    return sig


def nylon(m, dur, vel=1.0):
    return vel * pluck(m, dur, bright=0.25, decay=2.2)


def requinto(m, dur, vel=1.0):
    return vel * pluck(m, dur, bright=0.75, decay=3.0, pos=0.12)


def jarana(m, dur, vel=1.0):
    return vel * pluck(m, dur, bright=0.6, decay=6.0, tail=0.3, pos=0.15)


def harp(m, dur, vel=1.0):
    return vel * pluck(m, dur, bright=0.35, decay=1.4, tail=1.8, pos=0.3)


def bass_pluck(m, dur, vel=1.0):
    sig = pluck(m, dur, bright=0.1, decay=3.5, tail=0.4, pos=0.25)
    return vel * sig


def marimba(m, dur, vel=1.0):
    f = hz(m)
    t = t_axis(min(dur + 0.6, 1.5))
    sig = (np.sin(2 * np.pi * f * t) * np.exp(-t * 4.5)
           + 0.35 * np.sin(2 * np.pi * 3.93 * f * t) * np.exp(-t * 14)
           + 0.12 * np.sin(2 * np.pi * 9.2 * f * t) * np.exp(-t * 30))
    sig *= np.clip(t / 0.002, 0, 1)
    return vel * 0.9 * sig


def reed(m, dur, vel=1.0, voices=(-5.0, 5.0)):
    """Accordion-style reed: two slightly detuned voices, odd harmonics a bit stronger."""
    n_sec = dur + 0.08
    sig = sum(additive(hz(m), n_sec, lambda k: (1.0 if k % 2 else 0.6) / k ** 1.1,
                       lambda k: 0.15, detune_cents=c, max_h=14) for c in voices)
    sig = fft_filter(sig, hi=4500)
    return vel * 0.45 * sig * env_ar(len(sig), 0.03, 0.07, dur)


def harmonica(m, dur, vel=1.0):
    n_sec = dur + 0.1
    sig = additive(hz(m), n_sec, lambda k: 1.0 / k ** 1.4, lambda k: 0.1,
                   vibrato=(5.2, 14), max_h=10)
    breath = fft_filter(RNG.standard_normal(len(sig)), lo=900, hi=3000) * 0.04
    sig = (sig + breath) * env_ar(len(sig), 0.05, 0.09, dur)
    return vel * 0.6 * sig


def pulse25(m, dur, vel=1.0):
    """Band-limited 25% duty pulse with a short decay to sustain. Kept quiet and soft."""
    d = 0.25
    n_sec = dur + 0.03
    sig = additive(hz(m), n_sec, lambda k: np.sin(np.pi * k * d) / k, lambda k: 0.0, max_h=16)
    e = env_ar(len(sig), 0.003, 0.03, dur) * (0.65 + 0.35 * np.exp(-t_axis(n_sec) * 8))
    return vel * 0.35 * sig * e


def nes_triangle(m, dur, vel=1.0):
    """4-bit stepped triangle (NES-style), softened."""
    n_sec = dur + 0.02
    t = t_axis(n_sec)
    ph = (t * hz(m)) % 1.0
    tri = 1 - 4 * np.abs(ph - 0.5)
    tri = np.round(tri * 7.5) / 7.5
    tri = fft_filter(tri, hi=5000)
    return vel * 0.55 * tri * env_ar(len(t), 0.003, 0.02, dur)


def gb_wave(m, dur, vel=1.0):
    """Game Boy-style 4-bit wavetable voice (warm rounded table)."""
    table = np.array([8, 11, 13, 14, 15, 15, 14, 13, 11, 8, 5, 3, 2, 1, 1, 2, 3, 5,
                      7, 9, 10, 10, 9, 7, 6, 5, 4, 4, 5, 6, 7, 8], dtype=float)
    table = (table - 7.5) / 7.5
    n_sec = dur + 0.06
    t = t_axis(n_sec)
    idx = ((t * hz(m)) % 1.0 * 32).astype(int)
    sig = fft_filter(table[idx], hi=3500)
    return vel * 0.4 * sig * env_ar(len(t), 0.02, 0.06, dur)


def trumpet(m, dur, vel=1.0):
    """Brass-like: upper harmonics arrive later in the attack, light vibrato."""
    n_sec = dur + 0.08
    t = t_axis(n_sec)
    f = hz(m)
    sig = np.zeros_like(t)
    for k in range(1, 12):
        if k * f > SR * 0.45:
            break
        onset = np.clip(t / (0.012 * k), 0, 1)
        sig += onset / k ** 0.9 * np.sin(2 * np.pi * k * f * t + 0.002 * np.sin(2 * np.pi * 5.5 * t) * k)
    sig = fft_filter(sig, hi=6000)
    return vel * 0.22 * sig * env_ar(len(t), 0.01, 0.06, dur)


def fm_brass(m, dur, vel=1.0):
    """2-operator FM stab (YM2612-style)."""
    n_sec = dur + 0.15
    t = t_axis(n_sec)
    f = hz(m)
    index = 3.0 * np.exp(-t * 6) + 0.8
    sig = np.sin(2 * np.pi * f * t + index * np.sin(2 * np.pi * f * t))
    return vel * 0.3 * sig * env_ar(len(t), 0.004, 0.12, dur)


def strings_pad(notes, dur, vel=1.0):
    n_sec = dur + 0.5
    out = np.zeros(int(n_sec * SR))
    for m in notes:
        for c in (-7, 0, 7):
            out += additive(hz(m), n_sec, lambda k: 1 / k, lambda k: 0.0, detune_cents=c, max_h=8)
    out = fft_filter(out, hi=2800)
    return vel * 0.05 * out * env_ar(len(out), 0.35, 0.45, dur)


def ooh_choir(notes, dur, vel=1.0):
    """Soft vowel-ish pad: formant-weighted harmonics with vibrato."""
    n_sec = dur + 0.4
    out = np.zeros(int(n_sec * SR))
    for m in notes:
        f = hz(m)
        out += additive(f, n_sec, lambda k: np.exp(-((k * f - 400) / 260) ** 2) + 0.3 * np.exp(-((k * f - 800) / 200) ** 2),
                        lambda k: 0.0, vibrato=(5.0, 12), max_h=12)
    return vel * 0.12 * out * env_ar(len(out), 0.25, 0.35, dur)


def bell(m, dur=0.6, vel=1.0):
    f = hz(m)
    t = t_axis(dur + 0.6)
    parts = [(1.0, 1.0, 3.0), (2.0, 0.5, 5.0), (2.76, 0.35, 7.0), (5.4, 0.18, 12.0), (8.93, 0.08, 18.0)]
    sig = sum(a * np.sin(2 * np.pi * f * r * t) * np.exp(-t * d) for r, a, d in parts)
    return vel * 0.35 * sig * np.clip(t / 0.001, 0, 1)


# Percussion (precomputed variants keep loops lively without randomness per hit).

def _noise(seconds):
    return RNG.standard_normal(int(seconds * SR))


def guiro(length=0.18, vel=1.0):
    t = t_axis(length)
    teeth = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 38 * t))
    sig = fft_filter(_noise(length), lo=1800, hi=5200) * teeth
    sig *= np.clip(t / 0.01, 0, 1) * np.clip((length - t) / 0.03, 0, 1)
    return vel * 0.22 * sig


def shaker(vel=1.0):
    t = t_axis(0.07)
    sig = fft_filter(_noise(0.07), lo=5000, hi=11000) * np.exp(-t * 60)
    return vel * 0.12 * sig


def cajon_bass(vel=1.0):
    t = t_axis(0.3)
    f = 50 + 40 * np.exp(-t * 30)
    sig = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 14)
    sig += fft_filter(_noise(0.3), hi=900) * np.exp(-t * 70) * 0.3
    return vel * 0.7 * sig


def cajon_slap(vel=1.0):
    t = t_axis(0.12)
    sig = fft_filter(_noise(0.12), lo=900, hi=3500) * np.exp(-t * 45)
    sig += 0.3 * np.sin(2 * np.pi * 220 * t) * np.exp(-t * 35)
    return vel * 0.45 * sig


def stomp(vel=1.0):
    """Zapateado heel: low wooden thud plus a dry click."""
    t = t_axis(0.12)
    sig = np.sin(2 * np.pi * (95 + 60 * np.exp(-t * 50)) * t) * np.exp(-t * 35)
    sig += fft_filter(_noise(0.12), lo=1500, hi=4500) * np.exp(-t * 120) * 0.6
    return vel * 0.5 * sig


def woodblock(vel=1.0, f=1100):
    t = t_axis(0.08)
    sig = (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 1.48 * t)) * np.exp(-t * 60)
    return vel * 0.25 * sig


def chip_noise(length=0.1, vel=1.0):
    """LFSR-style noise channel: sample-and-hold random steps."""
    n = int(length * SR)
    hold = 6
    steps = RNG.integers(0, 2, n // hold + 1) * 2 - 1
    sig = np.repeat(steps, hold)[:n].astype(float)
    t = np.arange(n) / SR
    return vel * 0.2 * sig * np.exp(-t * 30)


def crickets(seconds):
    t = t_axis(seconds)
    out = np.zeros_like(t)
    for f0, rate, phase, amp in ((4300, 0.9, 0.0, 1.0), (4650, 1.3, 0.4, 0.7)):
        chirp_gate = (np.sin(2 * np.pi * rate * t + phase) > 0.6).astype(float)
        pulses = 0.5 + 0.5 * np.sin(2 * np.pi * 30 * t)
        out += amp * np.sin(2 * np.pi * f0 * t) * chirp_gate * pulses
    return fft_filter(out, hi=6000) * 0.012


# ---------------------------------------------------------------- mixing

class Track:
    """A stereo render target measured in beats."""

    def __init__(self, bpm: float, beats: float, tail: float = 2.5, loop: bool = True):
        self.bpm = bpm
        self.spb = 60.0 / bpm
        self.length = int(round(beats * self.spb * SR))
        self.loop = loop
        self.tail = int(tail * SR)
        self.buf = np.zeros((2, self.length + self.tail))
        self.send = np.zeros_like(self.buf)  # echo/reverb send

    def at(self, beat: float) -> int:
        return int(round(beat * self.spb * SR))

    def add(self, sig: np.ndarray, beat: float, gain: float = 1.0, pan: float = 0.0, send: float = 0.2):
        start = self.at(beat)
        if start >= self.buf.shape[1]:
            return
        sig = sig[: self.buf.shape[1] - start]
        lg = gain * np.cos((pan + 1) * np.pi / 4) * np.sqrt(2)
        rg = gain * np.sin((pan + 1) * np.pi / 4) * np.sqrt(2)
        end = start + len(sig)
        self.buf[0, start:end] += lg * sig
        self.buf[1, start:end] += rg * sig
        if send:
            self.send[0, start:end] += send * lg * sig
            self.send[1, start:end] += send * rg * sig

    def note(self, inst, m, beat, beats, gain=1.0, pan=0.0, send=0.2):
        if m is None:
            return
        self.add(inst(m, beats * self.spb), beat, gain, pan, send)

    def melody(self, inst, text, start_beat=0.0, gain=1.0, pan=0.0, send=0.25, legato=0.92, shift=0):
        b = start_beat
        for m, beats in parse_melody(text):
            if m is not None:
                self.note(inst, m + shift, b, beats * legato, gain, pan, send)
            b += beats
        return b

    def strum(self, inst, notes, beat, beats, gain=1.0, up=False, spread=0.012, pan=0.0, send=0.15):
        order = list(reversed(notes)) if up else list(notes)
        for i, m in enumerate(order):
            self.add(inst(m, beats * self.spb), beat + i * spread / self.spb,
                     gain * (0.85 if up else 1.0), pan + (i - len(notes) / 2) * 0.06, send)

    def render(self, echo_beats: float = 0.75, echo_fb: float = 0.3, room: float = 0.25) -> np.ndarray:
        # SNES-style echo on the send: a few low-passed taps, plus a short room smear.
        wet = np.zeros_like(self.send)
        d = self.at(echo_beats)
        tap = self.send.copy()
        for i in range(1, 6):
            tap = np.stack([fft_filter(tap[0], hi=5000), fft_filter(tap[1], hi=5000)]) * echo_fb
            shift = d * i
            if shift >= wet.shape[1]:
                break
            wet[0, shift:] += tap[1, : wet.shape[1] - shift]  # ping-pong
            wet[1, shift:] += tap[0, : wet.shape[1] - shift]
        for ms, g in ((23, 0.5), (37, 0.4), (53, 0.3), (71, 0.2)):
            s = int(ms / 1000 * SR)
            wet[:, s:] += room * g * self.send[:, : -s]
        mix = self.buf + wet
        if self.loop:
            out = mix[:, : self.length].copy()
            tail = mix[:, self.length:]
            k = min(tail.shape[1], self.length)
            out[:, :k] += tail[:, :k]
        else:
            out = mix
            # trim trailing silence, short fade at the very end only
            env = np.max(np.abs(out), axis=0)
            last = np.nonzero(env > 1e-4)[0]
            out = out[:, : (last[-1] + 1 if len(last) else 1)]
            fade = min(int(0.05 * SR), out.shape[1])
            out[:, -fade:] *= np.linspace(1, 0, fade)
        return master(out)


def master(x: np.ndarray, rms_db: float = -16.0, ceiling: float = 0.92) -> np.ndarray:
    """Low-pass near 14 kHz, level every cue to the same RMS, soft-limit the peaks."""
    x = np.stack([fft_filter(x[0], hi=14000, soft=0.05), fft_filter(x[1], hi=14000, soft=0.05)])
    x -= x.mean(axis=1, keepdims=True)
    rms = np.sqrt((x ** 2).mean()) or 1.0
    x = x * (10 ** (rms_db / 20) / rms)
    return ceiling * np.tanh(x / ceiling)  # gentle saturation, a little 16-bit edge


def mono_master(x: np.ndarray, peak: float) -> np.ndarray:
    x = fft_filter(x, hi=14000, soft=0.05)
    p = np.max(np.abs(x)) or 1.0
    x = np.tanh(x / p * 1.1) / np.tanh(1.1) * peak
    fade = min(int(0.004 * SR), len(x))
    x[-fade:] *= np.linspace(1, 0, fade)
    return x


# ---------------------------------------------------------------- music cues

def motif(key_tonic: int, scale: list[int]) -> str:
    """The motif as melody text in a key, e.g. key G (67) major."""
    names = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    out = []
    for deg, beats in zip(MOTIF_DEGREES, MOTIF_BEATS):
        octave, step = divmod(deg - 1, 7)
        m = key_tonic + 12 * octave + scale[step]
        out.append(f"{names[m % 12]}{m // 12 - 1} {beats}")
    return ", ".join(out)


MAJOR = [0, 2, 4, 5, 7, 9, 11]
MIXO = [0, 2, 4, 5, 7, 9, 10]


def arpeggio(tr, inst, chords, beats_per_bar=4, gain=0.5, pattern=(0, 2, 3, 4, 3, 2, 3, 4), octave=2, pan=-0.2):
    """Fingerpicked eighths: index 0 = bass root, then chord tones above."""
    for bar, ch in enumerate(chords):
        tones = chord_notes(ch, octave + 1)
        pool = [tones[0] - 12, tones[2] - 12, tones[0], tones[1], tones[2], tones[0] + 12]
        for i, p in enumerate(pattern):
            b = bar * beats_per_bar + i * 0.5
            tr.note(inst, pool[min(p, len(pool) - 1)], b, 1.2 if i == 0 else 0.9,
                    gain * (1.0 if i % 2 == 0 else 0.8), pan, 0.2)


def cue_title():
    tr = Track(76, 64)
    a = ["Am", "C", "G", "Em"] * 2
    b = ["Dm", "Am", "Em", "G"] * 2
    chords = a + b
    arpeggio(tr, nylon, chords, gain=0.45)
    for bar, ch in enumerate(chords):
        tr.add(strings_pad(chord_notes(ch, 4), 4 * tr.spb), bar * 4, 0.8, 0.2, 0.3)
    mel = (motif(60, MAJOR) + ", G4 1, E4 .5, G4 .5, C5 2, B4 1.5, A4 .5, G4 1, D4 1, E4 3, r 1, "
           "G4 .5, C5 1.5, B4 .5, A4 .5, E5 1, D5 1, C5 .5, D5 .5, E5 2, D5 1, B4 1, G4 1, A4 1, B4 3, r 1, "
           "F4 1, A4 1, D5 1.5, C5 .5, C5 1, B4 .5, A4 .5, E4 2, G4 1, B4 1, E5 1, D5 1, D5 2, B4 1, r 1, "
           "A4 1, D5 1, F5 1, E5 .5, D5 .5, C5 1.5, B4 .5, A4 2, G4 .5, B4 1.5, A4 .5, G4 .5, E4 1, D4 2, G4 1, B4 1")
    tr.melody(harmonica, mel, gain=0.55, pan=0.15, send=0.35)
    return tr.render(echo_beats=0.75, echo_fb=0.28, room=0.35)


def cue_village():
    tr = Track(100, 64)
    a = ["G", "C", "D", "G", "Em", "C", "D", "G"]
    b = ["C", "G", "D", "G", "C", "G", "Em", "D"]
    chords = a + b
    for bar, ch in enumerate(chords):
        root = chord_notes(ch, 2)[0]
        b0 = bar * 4
        # bouncy triangle bass: root, fifth, pickup
        tr.note(nes_triangle, root, b0, 0.9, 0.7, 0, 0)
        tr.note(nes_triangle, root + 7, b0 + 2, 0.9, 0.65, 0, 0)
        tr.note(nes_triangle, root + 12, b0 + 3.5, 0.4, 0.45, 0, 0)
        # nylon offbeat chops
        for off in (0.5, 1.5, 2.5, 3.5):
            tr.strum(nylon, chord_notes(ch, 4), b0 + off, 0.3, 0.22, up=off in (1.5, 3.5), pan=-0.3)
        # güiro: long scrape, two short
        tr.add(guiro(0.22), b0, 0.8, 0.35, 0.05)
        tr.add(guiro(0.07), b0 + 1, 0.6, 0.35, 0.05)
        tr.add(guiro(0.07), b0 + 1.5, 0.6, 0.35, 0.05)
        tr.add(guiro(0.22), b0 + 2, 0.8, 0.35, 0.05)
        tr.add(guiro(0.07), b0 + 3, 0.6, 0.35, 0.05)
        tr.add(guiro(0.07), b0 + 3.5, 0.6, 0.35, 0.05)
        tr.add(cajon_bass(), b0, 0.35, 0, 0.05)
        tr.add(cajon_slap(), b0 + 1.5, 0.25, -0.1, 0.05)
        tr.add(cajon_slap(), b0 + 3.5, 0.25, -0.1, 0.05)
    mel_a = ("B4 .5, D5 .5, G5 1, F#5 .5, E5 .5, D5 1, E5 .5, D5 .5, C5 .5, E5 .5, G5 1.5, r .5, "
             "F#5 .5, E5 .5, D5 .5, C5 .5, A4 1, D5 1, B4 2, r .5, G4 .5, A4 .5, B4 .5, "
             "E5 .5, G5 .5, B5 1, A5 .5, G5 .5, E5 1, G5 1, E5 .5, C5 .5, E5 1, G5 1, "
             "F#5 .5, A5 .5, F#5 .5, E5 .5, D5 1, C5 .5, A4 .5, G4 2.5, r 1.5")
    mel_b = ("E5 1, G5 .5, E5 .5, C5 1, E5 1, " + motif(67, MAJOR) + ", "
             "A4 .5, D5 .5, F#5 1, E5 .5, D5 .5, A4 1, B4 1.5, G4 .5, B4 .5, D5 .5, G5 1, "
             "E5 .5, G5 .5, E5 .5, C5 .5, G4 1, C5 1, B4 .5, D5 .5, G5 1, D5 1, B4 1, "
             "G4 .5, B4 .5, E5 1, D5 .5, B4 .5, G4 1, A4 1, F#4 1, A4 .5, B4 .5, A4 1")
    tr.melody(reed, mel_a, 0, gain=0.6, pan=0.2)
    tr.melody(reed, mel_b, 32, gain=0.6, pan=0.2)
    return tr.render(echo_beats=0.75, echo_fb=0.25)


def cue_overworld():
    tr = Track(112, 64)
    a = ["D", "D", "C", "D", "D", "G", "C", "D"]
    b = ["G", "D", "C", "D", "G", "D", "C", "A"]
    chords = a + b
    strum_pat = [(0, False, 1.0), (1, False, 0.8), (1.5, True, 0.6), (2.5, True, 0.6), (3, False, 0.8), (3.5, True, 0.6)]
    for bar, ch in enumerate(chords):
        b0 = bar * 4
        root = chord_notes(ch, 2)[0]
        tr.note(bass_pluck, root, b0, 0.9, 0.8, 0, 0.05)
        tr.note(bass_pluck, root + 7, b0 + 1, 0.9, 0.6, 0, 0.05)
        tr.note(bass_pluck, root, b0 + 2, 0.9, 0.7, 0, 0.05)
        tr.note(bass_pluck, root + 7 - 12 if root > 45 else root + 7, b0 + 3, 0.9, 0.6, 0, 0.05)
        for off, up, g in strum_pat:
            tr.strum(jarana, chord_notes(ch, 4), b0 + off, 0.45, 0.28 * g, up=up, pan=-0.35)
        tr.add(cajon_slap(), b0 + 1, 0.2, 0.1, 0.05)
        tr.add(cajon_slap(), b0 + 3, 0.2, 0.1, 0.05)
        tr.add(cajon_bass(), b0, 0.3, 0, 0.05)
        if bar >= 8:  # pulse-wave counter-melody in the B section, quiet
            tones = chord_notes(ch, 5)
            for i, p in enumerate([0, 1, 2, 1, 0, 1, 2, 1]):
                tr.note(pulse25, tones[p], b0 + i * 0.5, 0.25, 0.22, 0.45, 0.25)
    mel_a = ("A4 .5, D5 .5, F#5 1, E5 .5, D5 .5, A4 1, B4 .5, A4 .5, F#4 1, A4 2, "
             "G4 .5, C5 .5, E5 1, D5 .5, C5 .5, G4 1, A4 3, r 1, "
             + motif(62, MIXO) + ", G4 .5, B4 .5, D5 1, B4 .5, G4 .5, D5 1, "
             "E5 1, D5 .5, C5 .5, G4 1, E4 1, F#4 1, A4 1, D5 2")
    mel_b = ("D5 2, B4 2, A4 2, F#4 2, G4 2, E5 2, D5 4, B4 1, D5 1, G5 2, F#5 2, E5 1, D5 1, E5 2, C5 2, C#5 2, E5 1, A4 1")
    tr.melody(reed, mel_a, 0, gain=0.55, pan=0.2)
    tr.melody(reed, mel_b, 32, gain=0.45, pan=0.2, legato=0.97)
    return tr.render(echo_beats=0.5, echo_fb=0.22)


def cue_shop():
    tr = Track(96, 64)
    a = ["C", "Em", "Am", "G", "Dm", "G", "C", "C"]
    b = ["Am", "Em", "Dm", "G", "C", "Am", "Dm", "G"]
    chords = a + b
    for bar, ch in enumerate(chords):
        b0 = bar * 4
        root = chord_notes(ch, 2)[0]
        for off, d, g in ((0, 0.8, 0.8), (1.5, 0.4, 0.5), (2, 0.8, 0.7), (3.5, 0.4, 0.5)):
            tr.note(bass_pluck, root + (7 if off == 2 else 0), b0 + off, d, g, 0, 0.05)
        for off in (1, 3):
            tr.strum(nylon, chord_notes(ch, 4), b0 + off, 0.4, 0.25, pan=-0.3)
        tr.add(guiro(0.15), b0 + 0.5, 0.45, 0.4, 0.05)
        tr.add(guiro(0.06), b0 + 2.5, 0.4, 0.4, 0.05)
        tr.add(shaker(), b0 + 1.5, 0.5, -0.4, 0)
        tr.add(shaker(), b0 + 3.5, 0.5, -0.4, 0)
    mel_a = ("C5 .5, E5 .5, r .5, G5 .5, r .5, E5 .5, D5 1, B4 .5, E5 .5, r .5, G5 1, E5 .5, B4 1, "
             "A4 .5, C5 .5, r .5, E5 .5, r .5, C5 .5, A4 1, B4 .5, D5 .5, G5 1, F5 .5, D5 .5, B4 1, "
             "D5 .5, F5 .5, r .5, A5 1, G5 .5, F5 1, " + motif(60, MAJOR) + ", "
             "E4 .5, G4 .5, C5 .5, E5 .5, G5 1, E5 1, C5 2, r 2")
    mel_b = ("E5 1, C5 .5, A4 .5, C5 1, E5 1, B4 1, G4 .5, B4 .5, E5 2, "
             "F5 .5, E5 .5, D5 .5, A4 .5, D5 1, F5 1, G5 2, F5 .5, D5 .5, B4 1, "
             "C5 .5, E5 .5, G5 .5, C6 .5, B5 .5, G5 .5, E5 1, A5 1, E5 1, C5 1, A4 1, "
             "D5 .5, F5 .5, A5 1, G5 .5, F5 .5, D5 1, B4 1, D5 1, G4 2")
    tr.melody(marimba, mel_a, 0, gain=0.6, pan=0.25, legato=1.0)
    tr.melody(marimba, mel_b, 32, gain=0.6, pan=0.25, legato=1.0)
    return tr.render(echo_beats=0.5, echo_fb=0.2)


def cue_conversation():
    tr = Track(84, 64)
    chords = ["Em", "C", "G", "D"] * 4
    arpeggio(tr, nylon, chords, gain=0.35, pattern=(0, 3, 4, 3, 1, 3, 4, 3))
    for bar, ch in enumerate(chords):
        if bar >= 8:
            tr.add(strings_pad(chord_notes(ch, 4), 4 * tr.spb), bar * 4, 0.45, 0.2, 0.3)
    mel = ("r 4, r 4, D5 1, B4 .5, A4 .5, G4 2, A4 3, r 1, "
           "r 4, E5 1, D5 .5, B4 .5, G4 2, B4 1, A4 1, G4 1, D4 1, F#4 3, r 1, "
           "r 4, r 4, " + motif(67, MAJOR) + ", A4 3, r 1, "
           "r 4, G4 1, E4 1, G4 1, C5 1, B4 2, A4 1, G4 1, F#4 2, r 2")
    tr.melody(requinto, mel, gain=0.4, pan=0.2, send=0.35)
    return tr.render(echo_beats=0.75, echo_fb=0.25, room=0.3)


def cue_encounter():
    tr = Track(152, 64)
    chords = ["Em", "D", "C", "Am"] * 4
    zap = [1.0, 0.0, 0.6, 0.8, 0.0, 0.7, 0.9, 0.0]
    for bar, ch in enumerate(chords):
        b0 = bar * 4
        root = chord_notes(ch, 2)[0]
        tones = chord_notes(ch, 5)
        for i in range(8):
            if zap[i]:
                tr.add(stomp(), b0 + i * 0.5, 0.55 * zap[i], 0.1 * (-1) ** i, 0.05)
            tr.strum(jarana, chord_notes(ch, 4), b0 + i * 0.5, 0.3, 0.2 if i % 2 == 0 else 0.13,
                     up=i % 2 == 1, spread=0.006, pan=-0.35)
            tr.note(pulse25, [tones[0], tones[1], tones[2], tones[0] + 12][i % 4],
                    b0 + i * 0.5, 0.3, 0.18, 0.4, 0.2)
        for off in (0, 1, 2, 3):
            tr.note(bass_pluck, root + (7 if off % 2 else 0), b0 + off, 0.8, 0.8, 0, 0.03)
        if bar % 2 == 1:  # trumpet duo stab
            for m in chord_notes(ch, 4)[1:]:
                tr.note(trumpet, m, b0 + 3.5, 0.35, 0.5, 0.15, 0.2)
        tr.add(chip_noise(0.05), b0 + 1, 0.4, 0, 0)
        tr.add(chip_noise(0.05), b0 + 3, 0.4, 0, 0)
    mel_b = ("E5 .5, G5 .5, B5 .5, A5 .5, G5 1, E5 1, F#5 .5, A5 .5, F#5 .5, D5 .5, E5 1, F#5 1, "
             "G5 .5, E5 .5, C5 .5, E5 .5, G5 1, A5 1, E5 2, C5 1, B4 1, "
             + motif(64, [0, 2, 3, 5, 7, 8, 10]) + ", "
             "A4 .5, D5 .5, F#5 1, E5 .5, D5 .5, A4 1, G4 .5, C5 .5, E5 1, D5 .5, C5 .5, G4 1, A4 1, C5 1, E5 1, B4 1")
    tr.melody(requinto, mel_b, 32, gain=0.55, pan=0.15, send=0.2)
    return tr.render(echo_beats=0.5, echo_fb=0.18, room=0.15)


def cue_night():
    tr = Track(68, 64)
    chords = ["C", "Am", "Dm", "G"] * 4
    for bar, ch in enumerate(chords):
        b0 = bar * 4
        root = chord_notes(ch, 2)[0]
        tr.note(nylon, root, b0, 1.8, 0.5, -0.1, 0.1)
        tr.note(nylon, root + 7, b0 + 2, 1.8, 0.4, -0.1, 0.1)
        tones = chord_notes(ch, 3)
        for off, idx in ((0.5, 1), (1, 2), (1.5, 1), (2.5, 2), (3, 1), (3.5, 2)):
            tr.note(nylon, tones[idx], b0 + off, 0.8, 0.22, -0.3, 0.2)
        # bolero pulse, very soft
        for off in (0, 1.5, 2, 3):
            tr.add(woodblock(f=700), b0 + off, 0.12, 0.3, 0.1)
    mel_a = ("E5 1.5, D5 .5, C5 1, G4 1, A4 1.5, C5 .5, E5 2, F5 1, E5 .5, D5 .5, A4 1, D5 1, D5 3, r 1, "
             + motif(60, MAJOR) + ", C5 1, B4 .5, A4 .5, E5 2, D5 1, F5 1, E5 .5, D5 .5, C5 .5, B4 .5, G4 3, r 1")
    # requinto in sixths: the melody plus a line a diatonic sixth below
    tr.melody(requinto, mel_a, 0, gain=0.42, pan=0.2, send=0.35)
    sixth = []
    c_major = [0, 2, 4, 5, 7, 9, 11]
    for m, beats in parse_melody(mel_a):
        if m is None:
            sixth.append((None, beats))
            continue
        pc = m % 12
        step = c_major.index(pc) if pc in c_major else 0
        low = m - 12 + c_major[(step + 2) % 7] - pc + (12 if (step + 2) >= 7 else 0)
        sixth.append((low, beats))
    b = 0.0
    for m, beats in sixth:
        tr.note(requinto, m, b, beats * 0.92, 0.28, 0.25, 0.35)
        b += beats
    mel_b = ("G4 2, E4 2, A4 2, C5 2, D5 1.5, C5 .5, A4 2, B4 4, C5 1, E5 1, G5 2, E5 1.5, D5 .5, C5 2, "
             "A4 1, D5 1, F5 1, E5 1, D5 2, B4 1, G4 1")
    tr.melody(gb_wave, mel_b, 32, gain=0.5, pan=0.1, send=0.4, legato=0.97)
    tr.add(crickets(64 * tr.spb + 2), 0, 1.0, 0.0, 0)
    return tr.render(echo_beats=1.0, echo_fb=0.3, room=0.4)


def cue_victory():
    tr = Track(126, 12, tail=1.2, loop=False)
    lead = "D5 .5, G5 1, F#5 .5, G5 .5, A5 .5, B5 1, A5 .5, G5 .5, E5 1, F#5 .5, A5 .5, D6 1, B5 3"
    harmony = "B4 .5, D5 1, D5 .5, D5 .5, F#5 .5, G5 1, E5 .5, E5 .5, C5 1, D5 .5, F#5 .5, A5 1, G5 3"
    tr.melody(trumpet, lead, gain=0.7, pan=0.15, send=0.25, legato=0.9)
    tr.melody(trumpet, harmony, gain=0.5, pan=-0.15, send=0.25, legato=0.9)
    for beat, ch, beats in ((0, "G", 4), (4, "C", 2), (6, "D", 2), (8, "G", 4)):
        tr.add(reed(chord_notes(ch, 4)[0], beats * tr.spb * 0.95) + reed(chord_notes(ch, 4)[1], beats * tr.spb * 0.95),
               beat, 0.35, -0.3, 0.2)
        for i in range(int(beats * 2)):
            tr.strum(jarana, chord_notes(ch, 4), beat + i * 0.5, 0.4, 0.22, up=i % 2 == 1, pan=-0.35)
    for m in chord_notes("G", 4):
        tr.note(fm_brass, m, 8, 1.5, 0.35, 0, 0.2)
    for i, m in enumerate([79, 83, 86, 91, 95]):  # chip sparkle on the last chord
        tr.note(pulse25, m, 8 + i * 0.25, 0.2, 0.15, 0.5, 0.4)
    tr.note(bass_pluck, chord_notes("G", 2)[0], 0, 3.5, 0.7, 0, 0)
    tr.note(bass_pluck, chord_notes("C", 2)[0], 4, 1.8, 0.7, 0, 0)
    tr.note(bass_pluck, chord_notes("D", 2)[0], 6, 1.8, 0.7, 0, 0)
    tr.note(bass_pluck, chord_notes("G", 2)[0], 8, 3.5, 0.7, 0, 0)
    return tr.render(echo_beats=0.75, echo_fb=0.25)


def cue_failure():
    tr = Track(70, 4, tail=1.0, loop=False)
    tr.melody(requinto, "A4 .5, G4 .5, F4 .5, E4 2.5", gain=0.55, pan=0.1, send=0.3, legato=1.0)
    tr.strum(nylon, chord_notes("Dm", 3), 0, 1.4, 0.3, pan=-0.2)
    # muted guitar thud on A minor
    for m in chord_notes("Am", 3):
        tr.add(fft_filter(pluck(m, 0.08, bright=0.0, decay=18, tail=0.15), hi=1200), 1.5, 0.35, -0.1, 0.1)
    tr.add(ooh_choir(chord_notes("Am", 3), 1.6), 1.5, 0.6, 0, 0.3)
    return tr.render(echo_beats=0.5, echo_fb=0.2, room=0.3)


MUSIC = {
    "title": cue_title,
    "village": cue_village,
    "overworld": cue_overworld,
    "shop": cue_shop,
    "conversation": cue_conversation,
    "encounter": cue_encounter,
    "victory": cue_victory,
    "failure": cue_failure,
    "night": cue_night,
}


# ---------------------------------------------------------------- sound effects (mono)

def sfx_step(surface: str, variant: int) -> np.ndarray:
    rng = np.random.default_rng(100 + variant + (50 if surface == "stone" else 0))
    t = t_axis(0.09)
    pitch = [1.0, 1.08, 0.93][variant]
    if surface == "dirt":
        thud = np.sin(2 * np.pi * (120 + 50 * np.exp(-t * 60)) * pitch * t) * np.exp(-t * 55)
        grit = fft_filter(rng.standard_normal(len(t)), lo=300, hi=1600) * np.exp(-t * 70) * 0.35
        sig = fft_filter(thud + grit, hi=2200)
    else:
        thud = np.sin(2 * np.pi * (190 + 70 * np.exp(-t * 80)) * pitch * t) * np.exp(-t * 70)
        tap = fft_filter(rng.standard_normal(len(t)), lo=1200, hi=3200) * np.exp(-t * 140) * 0.3
        sig = fft_filter(thud + tap, hi=3600)
    return mono_master(sig, 0.6)


def sfx_cursor():
    return mono_master(marimba(midi("E6"), 0.03)[: int(0.07 * SR)], 0.55)


def sfx_confirm():
    sig = np.zeros(int(0.35 * SR))
    for i, m in enumerate((midi("G5"), midi("D6"))):
        s = jarana(m, 0.15)[: len(sig) - int(i * 0.07 * SR)]
        sig[int(i * 0.07 * SR):int(i * 0.07 * SR) + len(s)] += s * (0.8 + 0.2 * i)
    return mono_master(sig, 0.6)


def sfx_cancel():
    sig = np.zeros(int(0.3 * SR))
    for i, m in enumerate((midi("D6"), midi("G5"))):
        s = jarana(m, 0.12)[: len(sig) - int(i * 0.06 * SR)]
        sig[int(i * 0.06 * SR):int(i * 0.06 * SR) + len(s)] += s * (1.0 - 0.25 * i)
    return mono_master(fft_filter(sig, hi=4000), 0.45)


def sfx_type_key():
    t = t_axis(0.045)
    tone = np.sin(2 * np.pi * hz(midi("C6")) * t) * np.exp(-t * 90)
    click = fft_filter(RNG.standard_normal(len(t)), lo=2000, hi=6000) * np.exp(-t * 300) * 0.5
    sig = tone + click
    sig = np.round(sig * 24) / 24  # a little crunch
    return mono_master(fft_filter(sig, hi=7000), 0.4)


def sfx_type_accent():
    return mono_master(bell(midi("C6"), 0.15)[: int(0.4 * SR)], 0.4)


def sfx_correct():
    sig = np.zeros(int(1.1 * SR))
    for i, m in enumerate(chord_notes("G", 3) + [midi("G4"), midi("B4"), midi("D5")]):
        s = nylon(m, 0.6)
        start = int(i * 0.022 * SR)
        s = s[: len(sig) - start]
        sig[start:start + len(s)] += s
    b = bell(midi("G6"), 0.5)[: len(sig) - int(0.13 * SR)]
    sig[int(0.13 * SR):int(0.13 * SR) + len(b)] += 0.5 * b
    return mono_master(sig, 0.65)


def sfx_wrong():
    t = t_axis(0.22)
    bonk = np.sin(2 * np.pi * (170 * np.exp(-t * 2.5)) * t) * np.exp(-t * 18)
    thud = pluck(midi("D3"), 0.05, bright=0.0, decay=20, tail=0.17)[: len(t)]
    return mono_master(fft_filter(bonk + 0.5 * thud, hi=1500), 0.5)


def sfx_unclear():
    sig = np.zeros(int(0.35 * SR))
    for i, m in enumerate((midi("E5"), midi("F#5"))):
        s = marimba(m, 0.1)[: len(sig) - int(i * 0.1 * SR)]
        sig[int(i * 0.1 * SR):int(i * 0.1 * SR) + len(s)] += s
    return mono_master(sig, 0.45)


def sfx_coin():
    sig = np.zeros(int(0.45 * SR))
    for i, m in enumerate((midi("B6"), midi("E7"))):
        s = bell(m, 0.15)[: len(sig) - int(i * 0.065 * SR)]
        sig[int(i * 0.065 * SR):int(i * 0.065 * SR) + len(s)] += s * (0.8 + 0.2 * i)
    return mono_master(fft_filter(sig, hi=9000), 0.5)


def sfx_encounter():
    sig = np.zeros(int(0.7 * SR))
    for i, m in enumerate((midi("E5"), midi("G5"), midi("B5"), midi("E6"))):
        s = pulse25(m, 0.07)
        start = int(i * 0.06 * SR)
        sig[start:start + len(s)] += s
    st = stomp()
    sig[int(0.26 * SR):int(0.26 * SR) + len(st)] += st * 1.2
    sig[int(0.32 * SR):int(0.32 * SR) + len(st)] += st
    return mono_master(sig, 0.6)


def sfx_hit():
    sig = np.zeros(int(0.15 * SR))
    n = chip_noise(0.08) * 2.0
    sig[: len(n)] += n
    wb = woodblock(f=800) * 2.0
    sig[: len(wb)] += wb
    return mono_master(fft_filter(sig, hi=6000), 0.55)


def sfx_door():
    t = t_axis(0.42)
    creak_f = 260 + 60 * np.sin(2 * np.pi * 3 * t) + 40 * np.sin(2 * np.pi * 7.3 * t)
    creak = np.sign(np.sin(2 * np.pi * np.cumsum(creak_f) / SR)) * np.clip(np.sin(np.pi * t / 0.32), 0, 1)
    creak = fft_filter(creak, lo=300, hi=1800) * 0.25
    latch = np.zeros_like(t)
    wb = woodblock(f=600)
    latch[int(0.34 * SR):int(0.34 * SR) + len(wb)] += wb[: len(t) - int(0.34 * SR)] * 2
    return mono_master(fft_filter(creak + latch, hi=3000), 0.5)


SFX = {
    "step_dirt_0": lambda: sfx_step("dirt", 0),
    "step_dirt_1": lambda: sfx_step("dirt", 1),
    "step_dirt_2": lambda: sfx_step("dirt", 2),
    "step_stone_0": lambda: sfx_step("stone", 0),
    "step_stone_1": lambda: sfx_step("stone", 1),
    "step_stone_2": lambda: sfx_step("stone", 2),
    "ui_cursor": sfx_cursor,
    "ui_confirm": sfx_confirm,
    "ui_cancel": sfx_cancel,
    "type_key": sfx_type_key,
    "type_accent": sfx_type_accent,
    "answer_correct": sfx_correct,
    "answer_wrong": sfx_wrong,
    "answer_unclear": sfx_unclear,
    "coin": sfx_coin,
    "encounter_start": sfx_encounter,
    "hit": sfx_hit,
    "door": sfx_door,
}


# ---------------------------------------------------------------- output

def write_wav(path: Path, data: np.ndarray) -> None:
    pcm = (np.clip(data, -1, 1) * 32767).astype("<i2")
    channels = 1 if pcm.ndim == 1 else pcm.shape[0]
    frames = pcm if pcm.ndim == 1 else pcm.T.reshape(-1)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(frames.tobytes())


def encode_ogg(wav: Path, ogg: Path, quality: float) -> None:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-c:a", "libvorbis",
                    "-q:a", str(quality), "-map_metadata", "-1", "-fflags", "+bitexact",
                    "-flags:a", "+bitexact", str(ogg)], check=True)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--wav", action="store_true", help="write WAV files only (no ffmpeg needed)")
    ap.add_argument("--only", nargs="*", help="names to render (default: all)")
    args = ap.parse_args(argv)
    if not args.wav and shutil.which("ffmpeg") is None:
        print("ffmpeg not found; install it or pass --wav", file=sys.stderr)
        return 2
    jobs = [("music", n, f, 4) for n, f in MUSIC.items()] + [("sfx", n, f, 5) for n, f in SFX.items()]
    with tempfile.TemporaryDirectory() as tmp:
        for kind, name, fn, q in jobs:
            if args.only and name not in args.only:
                continue
            folder = args.out / kind
            folder.mkdir(parents=True, exist_ok=True)
            global RNG
            RNG = np.random.default_rng(zlib.crc32(name.encode()))  # same output with or without --only
            data = fn()
            seconds = (data.shape[-1]) / SR
            if args.wav:
                write_wav(folder / f"{name}.wav", data)
            else:
                wav = Path(tmp) / f"{name}.wav"
                write_wav(wav, data)
                encode_ogg(wav, folder / f"{name}.ogg", q)
            print(f"{kind}/{name}: {seconds:.2f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
