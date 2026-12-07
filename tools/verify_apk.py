#!/usr/bin/env python3
"""Check an exported Android APK for sealed content and validate the packs inside it.

Spoiler-safe: prints pack IDs, counts and pass or fail only.

Checks:
- every content pack manifest in the APK (assets/content/<pack>/manifest.json) is public
  (no sealed pack), and the set of packs matches BUILD_MANIFEST.json in the APK. With
  --profile android_art_review, the sealed packs that profile names (D-025) may be present,
  and only as art: manifest, sprites/*.json and assets/sprites/ images
- no file under assets/content belongs to a folder without a manifest
- the packs extracted from the APK pass the validator in strict mode. Images ship as Godot
  imports, not PNGs, so a missing-image warning passes only when the APK holds that image's
  import; pixel checks ran in build_content.py before export

Usage: python tools/verify_apk.py build/herencia-pueblo-de-pruebas.apk [--profile android_test]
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


def _art_only(rel: str) -> bool:
    """A path inside a pack folder that an art-only pack may ship in an APK."""
    parts = rel.split("/")
    if rel == "manifest.json":
        return True
    if parts[0] == "sprites":
        return len(parts) == 2 and rel.endswith(".json")
    if parts[0] == "assets":
        return len(parts) >= 3 and parts[1] == "sprites" and rel.endswith((".png", ".png.import"))
    return False


def verify(apk: Path, profile: str = "android_test") -> dict:
    sealed_ok = build_content.SEALED_ART_REVIEW.get(profile, set())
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
                if str(m.get("id")) not in sealed_ok:
                    raise ApkError("sealed pack in the APK")
                rels = [n[len(PREFIX) + len(f) + 1:] for n in names if n.startswith(PREFIX + f + "/")]
                if not all(_art_only(r) for r in rels if r):
                    raise ApkError("sealed review pack in the APK is not art only")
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
            for pid, m in packs.items():
                if m.get("visibility") == "sealed":
                    _check_sealed_imports(root / folder_of[pid], PREFIX + folder_of[pid] + "/", all_names)
            # Images ship as Godot imports, not PNGs: a missing-asset warning is fine when the
            # APK has the import for that file. Anything else fails.
            bad = set()
            for i in report.get("issues", []):
                code = str(i.get("code", ""))
                if code == "W_ASSET_MISSING":
                    # Sealed pack issues are redacted; their images are checked directly below.
                    if str(i.get("pack", "")).startswith("sealed:") and sealed_ok:
                        continue
                    img = _asset_path(root, i)
                    folder = folder_of.get(str(i.get("pack")), "")
                    if img and (PREFIX + folder + "/" + img + ".import") in all_names:
                        continue
                bad.add(code)
    n_sealed = sum(1 for m in packs.values() if m.get("visibility") == "sealed")
    if sum(1 for p in report.get("packs", []) if p.get("sealed")) != n_sealed:
        raise ApkError("validator reports a sealed pack")
    if bad:
        raise ApkError("validation issues in APK content: " + ", ".join(sorted(bad)))
    return {"packs": sorted(packs), "documents": report.get("summary", {}).get("documents", 0),
            "classification": {k: v.get("classification") for k, v in packs.items()},
            "visibility": {k: v.get("visibility", "public") for k, v in packs.items()},
            "sealed": n_sealed}


def _check_sealed_imports(pack_dir: Path, prefix: str, all_names: set) -> None:
    """Every image a sealed review pack's sprites name ships as a Godot import."""
    for doc in sorted((pack_dir / "sprites").glob("*.json")):
        for s in json.loads(doc.read_text(encoding="utf-8")).get("sprites", []):
            img = str(s.get("image", ""))
            if not img or (prefix + img + ".import") not in all_names:
                raise ApkError("sealed review pack image missing from the APK")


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
    profile = "android_test"
    if len(argv) == 3 and argv[1] == "--profile" and argv[2] in build_content.PROFILES:
        profile = argv[2]
        argv = argv[:1]
    if len(argv) != 1:
        print(__doc__)
        return 2
    try:
        r = verify(Path(argv[0]), profile)
    except (ApkError, build_content.BuildError, zipfile.BadZipFile) as e:
        print("verify apk: FAILED: %s" % e, file=sys.stderr)
        return 1
    for pid in r["packs"]:
        print("pack %s [%s, %s]" % (pid, r["classification"][pid], r["visibility"][pid]))
    print("verify apk: profile %s, %d packs, %d documents, %d sealed art-only, validation passed"
          % (profile, len(r["packs"]), r["documents"], r["sealed"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
