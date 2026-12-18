#!/usr/bin/env python3
"""Voice a dialogue's spoken lines with Deepgram Aura-2 (listening practice).

For each line node (and input/choice prompt) spoken by a character listed in voices.json, writes
<pack>/assets/audio/voice/<locale, e.g. es_mx>/<text key with dots as _>.ogg (Ogg Vorbis via ffmpeg,
the asset naming convention). Player reply options are not voiced. Existing files
are kept unless --force. Prints string keys and counts only (spoiler-safe), never the text.

Auth: in a cloud session the network secret for api.deepgram.com adds the key. Elsewhere set
DEEPGRAM_API_KEY.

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
URL = "https://api.deepgram.com/v1/speak?model={model}&encoding=mp3"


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


def to_ogg(mp3: bytes, dest: Path) -> None:
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", "pipe:0", "-c:a", "libvorbis", "-q:a", "4", str(dest)],
                   input=mp3, check=True)


def speak(text: str, model: str) -> bytes:
    req = urllib.request.Request(URL.format(model=model), data=json.dumps({"text": text}).encode(),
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
        if dest.exists() and not a.force:
            kept += 1
            continue
        if not a.dry_run:
            out_dir.mkdir(parents=True, exist_ok=True)
            to_ogg(speak(text, model), dest)
        print(f"  {key} <- {model}")
        made += 1
    print(f"{a.dialogue}: made {made}, kept {kept}, missing text {missing}")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
