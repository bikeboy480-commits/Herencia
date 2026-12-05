#!/usr/bin/env python3
"""Assemble the content packs a build ships into game/content/ (DECISIONS.md D-022).

Spoiler-safe: prints pack IDs, versions, classification and file counts only.

Rules:
- Only packs named in the build profile are copied. A profile lists pack IDs; the first
  source root that holds a pack with that ID wins (engine repo content/ first, then the
  content repo).
- Sealed packs are never copied, even if a profile names one. A sealed pack found in a
  profile is an error, not a silent skip, so a wrong profile cannot slip through.
- Godot import files (*.import) are not copied; Godot re-imports in game/.
- The output folder is cleared first and gets BUILD_MANIFEST.json (IDs, versions,
  classification, visibility, file count and a content hash per pack).
- The assembled folder is validated with the validator in strict mode.

Usage:
  python tools/build_content.py --profile android_test
  python tools/build_content.py --profile android_test --roots content ../herencia-content/content --out game/content
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

PROFILES = {
    # Phone test build of the testing village: the noncanonical village pack plus the
    # public protagonist art. Never sealed content.
    "android_test": ["pueblo_de_pruebas", "core_art"],
}

DEFAULT_ROOTS = [REPO / "content", REPO.parent / "herencia-content" / "content"]
SKIP_SUFFIXES = (".import",)


class BuildError(Exception):
    pass


def read_manifest(pack_dir: Path) -> dict:
    return json.loads((pack_dir / "manifest.json").read_text(encoding="utf-8"))


def find_packs(roots: list[Path]) -> dict[str, Path]:
    """Pack ID -> folder. First root wins."""
    found: dict[str, Path] = {}
    for root in roots:
        if not root.is_dir():
            continue
        for d in sorted(p for p in root.iterdir() if p.is_dir()):
            if not (d / "manifest.json").is_file():
                continue
            pid = str(read_manifest(d).get("id", ""))
            found.setdefault(pid, d)
    return found


def pack_files(pack_dir: Path) -> list[Path]:
    return sorted(
        p for p in pack_dir.rglob("*")
        if p.is_file() and not p.name.endswith(SKIP_SUFFIXES) and not p.name.startswith(".")
    )


def pack_hash(pack_dir: Path) -> str:
    h = hashlib.sha256()
    for p in pack_files(pack_dir):
        h.update(p.relative_to(pack_dir).as_posix().encode())
        h.update(b"\0")
        h.update(p.read_bytes())
    return h.hexdigest()


def is_sealed(manifest: dict) -> bool:
    return manifest.get("visibility") == "sealed"


def assemble(pack_ids: list[str], roots: list[Path], out: Path) -> dict:
    found = find_packs(roots)
    missing = [p for p in pack_ids if p not in found]
    if missing:
        raise BuildError("missing packs: " + ", ".join(missing))
    for pid in pack_ids:
        if is_sealed(read_manifest(found[pid])):
            raise BuildError("profile names a sealed pack; sealed content is never built into test builds")
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    packs = []
    for pid in pack_ids:
        src = found[pid]
        m = read_manifest(src)
        dest = out / src.name
        for f in pack_files(src):
            target = dest / f.relative_to(src)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, target)
        packs.append({
            "id": pid,
            "version": m.get("version"),
            "classification": m.get("classification"),
            "visibility": m.get("visibility"),
            "folder": src.name,
            "files": len(pack_files(dest)),
            "sha256": pack_hash(dest),
        })
    manifest = {"format": "herencia.build", "packs": packs}
    (out / "BUILD_MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def validate(path: Path) -> dict:
    """Runs the validator in strict JSON mode on `path`. Returns the report."""
    r = subprocess.run(
        [sys.executable, str(REPO / "tools" / "validate.py"), str(path), "--strict", "--format", "json"],
        capture_output=True, text=True, cwd=REPO,
    )
    try:
        report = json.loads(r.stdout)
    except json.JSONDecodeError as e:
        raise BuildError("validator produced no report") from e
    report["_exit"] = r.returncode
    return report


def check_report(report: dict, expected_ids: list[str]) -> None:
    s = report.get("summary", {})
    if report.get("_exit") != 0 or s.get("errors") or s.get("warnings"):
        raise BuildError("validation failed: %s errors, %s warnings" % (s.get("errors"), s.get("warnings")))
    ids = sorted(str(p.get("id")) for p in report.get("packs", []))
    if any(p.get("sealed") or p.get("visibility") == "sealed" for p in report.get("packs", [])):
        raise BuildError("sealed pack present in build content")
    if ids != sorted(expected_ids):
        raise BuildError("validated packs %s differ from the profile" % ids)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--profile", default="android_test", choices=sorted(PROFILES))
    ap.add_argument("--roots", nargs="*", type=Path, default=DEFAULT_ROOTS)
    ap.add_argument("--out", type=Path, default=REPO / "game" / "content")
    args = ap.parse_args(argv)
    ids = PROFILES[args.profile]
    try:
        manifest = assemble(ids, [Path(r).resolve() for r in args.roots], args.out)
        check_report(validate(args.out), ids)
    except BuildError as e:
        print("build content: FAILED: %s" % e, file=sys.stderr)
        return 1
    for p in manifest["packs"]:
        print("pack %s v%s [%s, %s] files=%d" % (p["id"], p["version"], p["classification"], p["visibility"], p["files"]))
    print("build content: %d packs, 0 sealed, validation passed (strict)" % len(manifest["packs"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
