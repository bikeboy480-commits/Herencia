"""Discover packs and load their JSON documents."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

FOLDER_KINDS = {
    "state": "state",
    "characters": "characters",
    "strings": "strings",
    "dialogue": "dialogue",
    "lexicon": "lexicon",
    "encounters": "encounters",
    "field_guide": "field_guide",
    "quests": "quests",
    "match_tests": "match_tests",
    "sprites": "sprites",
    "tilesets": "tilesets",
    "maps": "maps",
    "world": "world",
    "curriculum": "curriculum",
    "checkpoints": "checkpoints",
    "world_plan": "world_plan",
    "painted": "painted",
    "routines": "routines",
}
IGNORED_FOLDERS = {"assets"}


@dataclass
class Document:
    rel: str
    kind: str | None
    data: object = None
    load_error: str | None = None
    schema_ok: bool = False


@dataclass
class Pack:
    folder: str
    path: Path
    manifest: dict | None = None
    manifest_error: str | None = None
    manifest_ok: bool = False
    documents: list[Document] = field(default_factory=list)
    stray_files: list[str] = field(default_factory=list)
    asset_files: list[str] = field(default_factory=list)

    @property
    def id(self) -> str:
        return (self.manifest or {}).get("id") or self.folder

    @property
    def namespace(self) -> str | None:
        return (self.manifest or {}).get("namespace")

    @property
    def sealed(self) -> bool:
        # Unknown sealing status is treated as sealed so nothing leaks.
        m = self.manifest
        return not isinstance(m, dict) or m.get("visibility") != "public"


def _read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except UnicodeDecodeError:
        return None, "file is not valid UTF-8"
    except json.JSONDecodeError as e:
        return None, f"invalid JSON at line {e.lineno} column {e.colno}"


def discover(paths: list[Path]) -> list[Path]:
    found = []
    for p in paths:
        if (p / "manifest.json").is_file():
            found.append(p)
        elif p.is_dir():
            found.extend(sorted(c for c in p.iterdir() if c.is_dir() and (c / "manifest.json").is_file()))
    seen, unique = set(), []
    for f in found:
        r = f.resolve()
        if r not in seen:
            seen.add(r)
            unique.append(f)
    return unique


def load_pack(path: Path) -> Pack:
    pack = Pack(folder=path.name, path=path)
    pack.manifest, pack.manifest_error = _read_json(path / "manifest.json")
    for f in sorted(path.rglob("*")):
        if not f.is_file():
            continue
        rel = f.relative_to(path).as_posix()
        if rel == "manifest.json":
            continue
        top = rel.split("/", 1)[0]
        if top in IGNORED_FOLDERS:
            pack.asset_files.append(rel)
            continue
        if f.suffix != ".json" or "/" not in rel or top not in FOLDER_KINDS:
            pack.stray_files.append(rel)
            continue
        data, err = _read_json(f)
        pack.documents.append(Document(rel=rel, kind=FOLDER_KINDS[top], data=data, load_error=err))
    return pack
