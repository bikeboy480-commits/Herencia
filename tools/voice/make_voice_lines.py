#!/usr/bin/env python3
"""Voice a dialogue's spoken lines (listening practice) with ElevenLabs or Deepgram Aura-2.

voices.json maps a speaking character to a voice: "elevenlabs:<voice id>" (the cast voices; any
ElevenLabs library or designed voice) or a Deepgram Aura-2 model such as "aura-2-selena-es". The
game only plays the files, so the provider can change per character.

For each line node (and input/choice prompt) spoken by a character listed in voices.json, writes
<pack>/assets/audio/voice/<locale, e.g. es_mx>/<text key with dots as _>.ogg (Ogg Vorbis via ffmpeg,
the asset naming convention) and a slow take of the same line in .../<locale>/slow/ (Aura-2 `speed`,
so slow replay is a real slower reading, not a pitch-shifted stretch). Audio is fetched as
uncompressed 24 kHz PCM (the model's native rate), resampled once to 44.1 kHz (the game's
output rate) and encoded once at high quality: the earlier
mp3 (48 kb/s) to Vorbis path was lossy twice and sounded digital. Player reply options are not voiced. Existing files
are kept unless --force. Prints string keys and counts only (spoiler-safe), never the text.

Auth: in a cloud session the network secrets for api.deepgram.com / api.elevenlabs.io add the
keys. Elsewhere set DEEPGRAM_API_KEY / ELEVENLABS_API_KEY.

Usage:
  python tools/voice/make_voice_lines.py vgb.dlg.shop_barista
  python tools/voice/make_voice_lines.py vgb.dlg.shop_barista --force --dry-run
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent.parent
VOICES = Path(__file__).resolve().parent / "voices.json"
URL = ("https://api.deepgram.com/v1/speak?model={model}&encoding=linear16&sample_rate=24000"
       "&container=wav&speed={speed}")
## Slow take speed. Deepgram supports 0.7-1.5 and recommends >= 0.9 for Spanish; 0.85 is
## clearly slower and still natural.
SLOW_SPEED = 0.85
## Vorbis quality (0-10). 8 is transparent for speech.
OGG_QUALITY = "8"
## Files are resampled (soxr, high precision) to the game's output rate. Godot resamples with a
## cubic interpolator and no anti-imaging filter, so a 24 kHz file played at 44.1 kHz gets a
## hissy, "digital" edge; at the output rate nothing is resampled in the game. (Android's
## OpenSL output in Godot is fixed at 44.1 kHz.)
OUT_RATE = "44100"


def find_dialogue(did: str):
    for pack in sorted((REPO / "content").iterdir()):
        for f in sorted((pack / "dialogue").glob("*.json")) if (pack / "dialogue").is_dir() else []:
            for d in json.loads(f.read_text(encoding="utf-8")).get("dialogues", []):
                if d.get("id") == did:
                    return pack, d
    sys.exit(f"dialogue {did} not found")


def spoken_keys(d: dict, voices: dict) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for n in d.get("nodes", []):
        sp = n.get("speaker", "")
        keys = []
        if n.get("type") == "line":
            keys = [n.get("text", "")] + list(n.get("variants", []))
        elif n.get("type") in ("input", "choice") and n.get("prompt"):
            keys = [n["prompt"]]
        if sp in voices:
            out += [(k, voices[sp]) for k in keys if k]
    seen, uniq = set(), []
    for k, v in out:
        if k not in seen:
            seen.add(k)
            uniq.append((k, v))
    return uniq


def voice_dir(locale: str) -> str:
    return locale.lower().replace("-", "_")


def voice_name(key: str) -> str:
    return key.lower().replace(".", "_")


def to_ogg(wav: bytes, dest: Path) -> None:
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", "pipe:0",
                    "-af", f"aresample={OUT_RATE}:resampler=soxr:precision=28", "-ar", OUT_RATE,
                    "-c:a", "libvorbis", "-q:a", OGG_QUALITY, str(dest)], input=wav, check=True)


EL_URL = "https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=pcm_24000"
EL_MODEL = "eleven_multilingual_v2"


def speak(text: str, model: str, speed: float = 1.0) -> bytes:
    if model.startswith("elevenlabs:"):
        return speak_elevenlabs(text, model.split(":", 1)[1], speed)
    return speak_deepgram(text, model, speed)


def speak_elevenlabs(text: str, voice: str, speed: float) -> bytes:
    """ElevenLabs: raw 24 kHz PCM (the highest PCM rate below the Pro tier), wrapped as WAV."""
    body = {"text": text, "model_id": EL_MODEL, "voice_settings": {"speed": speed}}
    req = urllib.request.Request(EL_URL.format(voice=voice), data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    key = os.environ.get("ELEVENLABS_API_KEY", "")
    if key:
        req.add_header("xi-api-key", key)
    with urllib.request.urlopen(req, timeout=90) as r:
        pcm = r.read()
    head = (b"RIFF" + (36 + len(pcm)).to_bytes(4, "little") + b"WAVEfmt " + (16).to_bytes(4, "little")
            + (1).to_bytes(2, "little") + (1).to_bytes(2, "little") + (24000).to_bytes(4, "little")
            + (48000).to_bytes(4, "little") + (2).to_bytes(2, "little") + (16).to_bytes(2, "little")
            + b"data" + len(pcm).to_bytes(4, "little"))
    return head + pcm


def speak_deepgram(text: str, model: str, speed: float = 1.0) -> bytes:
    req = urllib.request.Request(URL.format(model=model, speed=speed), data=json.dumps({"text": text}).encode(),
                                 headers={"Content-Type": "application/json"}, method="POST")
    key = os.environ.get("DEEPGRAM_API_KEY", "")
    if key:
        req.add_header("Authorization", "Token " + key)
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("dialogue")
    ap.add_argument("--locale", default="es-MX")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    voices = {k: v for k, v in json.loads(VOICES.read_text(encoding="utf-8")).items() if not k.startswith("_")}
    pack, d = find_dialogue(a.dialogue)
    strings = json.loads((pack / "strings" / f"{a.locale}.json").read_text(encoding="utf-8"))
    strings = strings.get("strings", strings)
    out_dir = pack / "assets" / "audio" / "voice" / voice_dir(a.locale)
    made = kept = missing = 0
    for key, model in spoken_keys(d, voices):
        text = strings.get(key)
        if not text:
            print(f"  no {a.locale} text: {key}")
            missing += 1
            continue
        dest = out_dir / f"{voice_name(key)}.ogg"
        slow = out_dir / "slow" / f"{voice_name(key)}.ogg"
        if dest.exists() and slow.exists() and not a.force:
            kept += 1
            continue
        if not a.dry_run:
            slow.parent.mkdir(parents=True, exist_ok=True)
            to_ogg(speak(text, model), dest)
            to_ogg(speak(text, model, SLOW_SPEED), slow)
        print(f"  {key} <- {model}")
        made += 1
    print(f"{a.dialogue}: made {made}, kept {kept}, missing text {missing}")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
