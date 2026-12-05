#!/usr/bin/env python3
"""Check an exported Android APK for sealed content and validate the packs inside it.

Spoiler-safe: prints pack IDs, counts and pass or fail only.

Checks:
- every content pack manifest in the APK (assets/content/<pack>/manifest.json) is public
  (no sealed pack), and the set of packs matches BUILD_MANIFEST.json in the APK
- no file under assets/content belongs to a folder without a manifest
- the packs extracted from the APK pass the validator in strict mode. Images ship as Godot
  imports, not PNGs, so a missing-image warning passes only when the APK holds that image's
  import; pixel checks ran in build_content.py before export

Usage: python tools/verify_apk.py build/herencia-pueblo-de-pruebas.apk
"""
from __future__ import annotations

import json
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_content  # noqa: E402

PREFIX = "assets/content/"


class ApkError(Exception):
    pass


def verify(apk: Path) -> dict:
    with zipfile.ZipFile(apk) as z:
        all_names = set(z.namelist())
        names = sorted(n for n in all_names if n.startswith(PREFIX))
        if not names:
            raise ApkError("no content in the APK")
        try:
            build = json.loads(z.read(PREFIX + "BUILD_MANIFEST.json"))
        except KeyError as e:
            raise ApkError("BUILD_MANIFEST.json missing") from e
        folders = {n[len(PREFIX):].split("/", 1)[0] for n in names if "/" in n[len(PREFIX):]}
        packs: dict[str, dict] = {}
        folder_of: dict[str, str] = {}
        for f in sorted(folders):
            key = PREFIX + f + "/manifest.json"
            if key not in all_names:
                raise ApkError("content folder without a manifest")
            m = json.loads(z.read(key))
            if m.get("visibility") == "sealed":
                raise ApkError("sealed pack in the APK")
            packs[str(m.get("id"))] = m
            folder_of[str(m.get("id"))] = f
        expected = sorted(p["id"] for p in build.get("packs", []))
        if sorted(packs) != expected:
            raise ApkError("APK packs %s differ from BUILD_MANIFEST %s" % (sorted(packs), expected))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "content"
            for n in names:
                rel = n[len(PREFIX):]
                if n.endswith("/") or rel == "BUILD_MANIFEST.json" or not n.endswith(".json"):
                    continue
                target = root / rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(z.read(n))
            report = build_content.validate(root)
            # Images ship as Godot imports, not PNGs: a missing-asset warning is fine when the
            # APK has the import for that file. Anything else fails.
            bad = set()
            for i in report.get("issues", []):
                code = str(i.get("code", ""))
                if code == "W_ASSET_MISSING":
                    img = _asset_path(root, i)
                    folder = folder_of.get(str(i.get("pack")), "")
                    if img and (PREFIX + folder + "/" + img + ".import") in all_names:
                        continue
                bad.add(code)
    if any(p.get("sealed") for p in report.get("packs", [])):
        raise ApkError("validator reports a sealed pack")
    if bad:
        raise ApkError("validation issues in APK content: " + ", ".join(sorted(bad)))
    return {"packs": sorted(packs), "documents": report.get("summary", {}).get("documents", 0),
            "classification": {k: v.get("classification") for k, v in packs.items()}}


def _asset_path(root: Path, issue: dict) -> str:
    """The image path a missing-asset issue points at (from the document and JSON pointer)."""
    pack_dirs = [d for d in root.iterdir() if (d / "manifest.json").is_file()
                 and json.loads((d / "manifest.json").read_text()).get("id") == issue.get("pack")] if root.exists() else []
    if not pack_dirs:
        return ""
    doc_path = pack_dirs[0] / str(issue.get("file", ""))
    if not doc_path.is_file():
        return ""
    node = json.loads(doc_path.read_text(encoding="utf-8"))
    for part in str(issue.get("pointer", "")).strip("/").split("/"):
        node = node[int(part)] if isinstance(node, list) else node.get(part)
    return str(node) if isinstance(node, str) else ""


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print(__doc__)
        return 2
    try:
        r = verify(Path(argv[0]))
    except (ApkError, build_content.BuildError, zipfile.BadZipFile) as e:
        print("verify apk: FAILED: %s" % e, file=sys.stderr)
        return 1
    for pid in r["packs"]:
        print("pack %s [%s, public]" % (pid, r["classification"][pid]))
    print("verify apk: %d packs, %d documents, 0 sealed, validation passed" % (len(r["packs"]), r["documents"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
