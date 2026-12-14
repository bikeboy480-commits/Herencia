"""Art catalog checks and section spend (T-39, docs/art-catalog.md, D-061 R6 and R8).

The catalog lives in herencia-content art/catalog/*.json, outside the content packs. Every entry records where
its asset came from (PixelLab ids, tool, references), what it cost in generations and the gate that approved it.
Section spend is summed from the catalog, never recalled.

Reports carry codes, ids, file names, counts and JSON pointers only.
"""
from __future__ import annotations

import json
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from jsonschema import Draft202012Validator

from .schema_check import _leaves, describe

SCHEMA = Path(__file__).resolve().parents[3] / "schemas" / "art-catalog.schema.json"
SHIPPED = ("approved", "in_game")         # an asset at these statuses must carry its provenance
NOT_PIXELLAB = ("script", "hand", "kit")  # tools that need no PixelLab id
BUDGET = 2.0                              # ART_STANDARDS section 6: ask Matt before an asset reaches twice its estimate
STRICT_FROM = (0, 2)                      # catalog files at this version or later get errors, not warnings


@dataclass
class Issue:
    code: str
    file: str
    pointer: str
    message: str

    def __str__(self):
        return f"{self.code} {self.file}{self.pointer}: {self.message}"


@dataclass
class Catalog:
    files: dict = field(default_factory=dict)   # name -> parsed document
    issues: list = field(default_factory=list)

    def add(self, code, file, pointer, message):
        self.issues.append(Issue(code, file, pointer, message))

    @property
    def errors(self):
        return [i for i in self.issues if i.code.startswith("E_")]

    def items(self):
        for name, d in self.files.items():
            for i, it in enumerate(d.get("items", [])):
                if isinstance(it, dict):
                    yield name, i, it


def _version(v):
    try:
        return tuple(int(x) for x in str(v).split("."))
    except ValueError:
        return (0, 0)


def load(paths):
    """Catalog from files or folders of *.json (README and other non-catalog files are skipped)."""
    cat = Catalog()
    files = []
    for p in map(Path, paths):
        files += sorted(p.glob("*.json")) if p.is_dir() else [p]
    for f in files:
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            cat.add("E_JSON", f.name, "", "file is not valid UTF-8 JSON")
            continue
        if isinstance(d, dict) and d.get("format") == "herencia.art_catalog":
            cat.files[f.name] = d
    return cat


def check(cat: Catalog, root: Path | None = None) -> Catalog:
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    seen = {}
    for name, d in cat.files.items():
        for err in validator.iter_errors(d):
            for leaf in _leaves(err):
                template, args = describe(leaf)
                ptr = "".join(f"/{x}" for x in leaf.absolute_path)
                cat.add("E_CATALOG_SCHEMA", name, ptr, template.format(**{k: str(v) for k, v in args.items()}))
        strict_file = _version(d.get("version")) >= STRICT_FROM
        legacy = 0
        for i, it in enumerate(d.get("items", [])):
            if not isinstance(it, dict) or "id" not in it:
                continue
            p = f"/items/{i}"
            if it["id"] in seen:
                cat.add("E_CATALOG_DUPLICATE", name, p + "/id", f"{it['id']} is also in {seen[it['id']]}")
            seen.setdefault(it["id"], name)
            legacy += "pixellab_jobs" in it
            if it.get("status") in SHIPPED:
                missing = provenance_missing(it)
                if missing:
                    strict = strict_file or "section" in it
                    cat.add("E_CATALOG_PROVENANCE" if strict else "W_CATALOG_PROVENANCE", name, p,
                            f"{it['id']} is {it['status']} without {', '.join(missing)}")
            est, used = it.get("est_generations"), it.get("used_generations")
            if isinstance(est, int) and isinstance(used, int) and est > 0 and used > BUDGET * est:
                cat.add("W_CATALOG_BUDGET", name, p, f"{it['id']} used {used} generations, more than "
                        f"{BUDGET:g}x its estimate of {est}")
            if root is not None and isinstance(it.get("source"), str) and it["source"].strip():
                rel = it["source"].split()[0]
                if "/" in rel and not (root / rel).exists():
                    cat.add("W_CATALOG_SOURCE", name, p + "/source", f"{it['id']}: source file not found")
        if legacy:
            cat.add("W_CATALOG_LEGACY", name, "/items", f"{legacy} entries use pixellab_jobs; the field is now "
                    "pixellab_ids")
    return cat


def provenance_missing(it):
    """Provenance fields a shipped entry lacks (D-061 R6)."""
    missing = []
    if not isinstance(it.get("used_generations"), int):
        missing.append("used_generations")
    if "tool" not in it:
        missing.append("tool")
    if it.get("tool") not in NOT_PIXELLAB and not (it.get("pixellab_ids") or it.get("pixellab_jobs")):
        missing.append("pixellab_ids")
    if "gate" not in it:
        missing.append("gate")
    return missing


def spend(cat: Catalog):
    """Generations per section: {section: {items, est, used, unknown, log, total}}. Entries with no section are
    grouped as '<area> (no section)'."""
    rows = defaultdict(lambda: {"items": 0, "est": 0, "used": 0, "unknown": 0, "log": 0, "total": 0})
    for _, _, it in cat.items():
        if it.get("status") == "planned":
            key = it.get("section") or f"{it.get('area', '?')} (no section)"
            rows[key]["est"] += it.get("est_generations", 0) if isinstance(it.get("est_generations"), int) else 0
            continue
        key = it.get("section") or f"{it.get('area', '?')} (no section)"
        r = rows[key]
        r["items"] += 1
        if isinstance(it.get("est_generations"), int):
            r["est"] += it["est_generations"]
        if isinstance(it.get("used_generations"), int):
            r["used"] += it["used_generations"]
        else:
            r["unknown"] += 1
    for d in cat.files.values():
        for s in d.get("spend", []):
            if isinstance(s, dict) and isinstance(s.get("generations"), int):
                rows[s.get("section", "?")]["log"] += s["generations"]
    for r in rows.values():
        r["total"] = r["used"] + r["log"]
    return dict(sorted(rows.items()))
