#!/usr/bin/env python3
"""Assemble the content packs a build ships into game/content/ (DECISIONS.md D-022).

Spoiler-safe: prints pack IDs, versions, classification and file counts only.

Rules:
- Only packs named in the build profile are copied. A profile lists pack IDs; the first
  source root that holds a pack with that ID wins (engine repo content/ first, then the
  content repo).
- Sealed packs are never copied, even if a profile names one. A sealed pack found in a
  profile is an error, not a silent skip, so a wrong profile cannot slip through.
  One exception: an art review profile may name sealed packs in SEALED_ART_REVIEW. Such a
  pack must be art only (manifest, sprites/ documents and assets/sprites/ images); anything
  else in it fails the build. Matt approved this per build (D-027).
- Godot import files (*.import) are not copied; Godot re-imports in game/.
- Planning folders the engine never reads (PLANNING_FOLDERS: world and curriculum catalogs, world plans,
  stage checkpoints) are not copied (D-030, D-043). String keys that only those folders use
  (e.g. curriculum stage and competency names) are dropped from the copied string tables.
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
    # Phone art review build: the test build plus named sealed art-only packs, so Matt can
    # review new sprites at game scale (D-027). The scene places them; no story content.
    "android_art_review": ["pueblo_de_pruebas", "core_art", "field_01"],
    # Main village grey-box app (docs/village-greybox.md): its own app, beside the test build.
    # Public noncanonical layout trial; no story content.
    "android_village": ["pueblo_de_pruebas", "village_greybox", "core_art"],
}

# Sealed packs a profile may ship, by profile. Each must be art only (see art_only_problems).
SEALED_ART_REVIEW = {
    "android_art_review": {"field_01"},
}
ART_ONLY_TOP = {"manifest.json", "sprites", "assets"}

DEFAULT_ROOTS = [REPO / "content", REPO.parent / "herencia-content" / "content"]
SKIP_SUFFIXES = (".import",)
PLANNING_FOLDERS = {"world", "world_plan", "curriculum", "checkpoints"}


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


def art_only_problems(pack_dir: Path) -> list[str]:
    """Why a pack is not art only (empty list when it is). Reports paths, never content."""
    problems = []
    for f in pack_files(pack_dir):
        rel = f.relative_to(pack_dir)
        top = rel.parts[0]
        if top not in ART_ONLY_TOP:
            problems.append(rel.as_posix())
        elif top == "assets" and (len(rel.parts) < 3 or rel.parts[1] != "sprites" or f.suffix != ".png"):
            problems.append(rel.as_posix())
        elif top == "sprites" and f.suffix != ".json":
            problems.append(rel.as_posix())
    return problems


def _string_values(node, acc: set) -> set:
    if isinstance(node, str):
        acc.add(node)
    elif isinstance(node, dict):
        for v in node.values():
            _string_values(v, acc)
    elif isinstance(node, list):
        for v in node:
            _string_values(v, acc)
    return acc


def drop_planning_only_strings(src: Path, dest: Path) -> int:
    """Removes string keys used only by planning folders (not copied) from dest's string
    tables, so the strict build check does not flag them as unused. Returns keys dropped."""
    planning, shipped = set(), set()
    for f in pack_files(src):
        rel = f.relative_to(src)
        if f.suffix != ".json" or rel.parts[0] == "strings":
            continue
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            continue
        _string_values(data, planning if rel.parts[0] in PLANNING_FOLDERS else shipped)
    only = planning - shipped
    dropped = set()
    for f in sorted((dest / "strings").glob("*.json")) if (dest / "strings").is_dir() else []:
        data = json.loads(f.read_text(encoding="utf-8"))
        table = data.get("strings", {})
        gone = [k for k in table if k in only]
        if gone:
            for k in gone:
                del table[k]
            dropped.update(gone)
            f.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return len(dropped)


def assemble(pack_ids: list[str], roots: list[Path], out: Path, sealed_ok: set[str] | None = None) -> dict:
    sealed_ok = sealed_ok or set()
    found = find_packs(roots)
    missing = [p for p in pack_ids if p not in found]
    if missing:
        raise BuildError("missing packs: " + ", ".join(missing))
    for pid in pack_ids:
        if is_sealed(read_manifest(found[pid])):
            if pid not in sealed_ok:
                raise BuildError("profile names a sealed pack; sealed content is never built into test builds")
            if art_only_problems(found[pid]):
                raise BuildError("sealed review pack %s is not art only (%d files)" % (pid, len(art_only_problems(found[pid]))))
        elif pid in sealed_ok:
            raise BuildError("pack %s is listed as sealed art review but is not sealed" % pid)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    packs = []
    for pid in pack_ids:
        src = found[pid]
        m = read_manifest(src)
        dest = out / src.name
        for f in pack_files(src):
            if f.relative_to(src).parts[0] in PLANNING_FOLDERS:
                continue
            target = dest / f.relative_to(src)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(f, target)
        drop_planning_only_strings(src, dest)
        packs.append({
            "id": pid,
            "version": m.get("version"),
            "classification": m.get("classification"),
            "visibility": m.get("visibility"),
            "folder": src.name,
            "files": len(pack_files(dest)),
            "sha256": pack_hash(dest),
        })
    manifest = {"format": "herencia.build", "packs": packs, "sealed_art_review": sorted(sealed_ok & set(pack_ids))}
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


def check_report(report: dict, expected_ids: list[str], sealed_count: int = 0) -> None:
    """Strict validation passed, the packs match the profile and exactly `sealed_count` are
    sealed. The validator redacts sealed pack IDs, so sealed packs are matched by count."""
    s = report.get("summary", {})
    if report.get("_exit") != 0 or s.get("errors") or s.get("warnings"):
        raise BuildError("validation failed: %s errors, %s warnings" % (s.get("errors"), s.get("warnings")))
    packs = report.get("packs", [])
    sealed = [p for p in packs if p.get("sealed") or p.get("visibility") == "sealed"]
    if len(sealed) != sealed_count:
        raise BuildError("sealed pack present in build content" if not sealed_count
                         else "expected %d sealed packs, found %d" % (sealed_count, len(sealed)))
    ids = sorted(str(p.get("id")) for p in packs if p not in sealed)
    if len(ids) + len(sealed) != len(expected_ids) or not set(ids) <= set(expected_ids):
        raise BuildError("validated packs %s differ from the profile" % ids)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--profile", default="android_test", choices=sorted(PROFILES))
    ap.add_argument("--roots", nargs="*", type=Path, default=DEFAULT_ROOTS)
    ap.add_argument("--out", type=Path, default=REPO / "game" / "content")
    args = ap.parse_args(argv)
    ids = PROFILES[args.profile]
    sealed_ok = SEALED_ART_REVIEW.get(args.profile, set())
    try:
        manifest = assemble(ids, [Path(r).resolve() for r in args.roots], args.out, sealed_ok)
        n_sealed = sum(1 for p in manifest["packs"] if p["visibility"] == "sealed")
        check_report(validate(args.out), ids, n_sealed)
    except BuildError as e:
        print("build content: FAILED: %s" % e, file=sys.stderr)
        return 1
    for p in manifest["packs"]:
        print("pack %s v%s [%s, %s] files=%d" % (p["id"], p["version"], p["classification"], p["visibility"], p["files"]))
    print("build content: profile %s, %d packs, %d sealed art-only, validation passed (strict)"
          % (args.profile, len(manifest["packs"]), n_sealed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
