"""Spoiler-safe report rendering. Output contains IDs, counts and error codes only."""
from __future__ import annotations

import hashlib
import json

from . import SUPPORTED_SCHEMA_VERSIONS, VERSION
from .model import Id, Local


def _hash(value: str) -> str:
    return "sealed:" + hashlib.sha256(value.encode("utf-8")).hexdigest()[:10]


class Redactor:
    def __init__(self, result, enabled: bool):
        self.enabled = enabled
        self.sealed_packs = {p.id for p in result.packs if p.sealed}
        self.sealed_ns = {p.namespace for p in result.packs if p.sealed and p.namespace}
        self.props = result.property_names

    def pack(self, pid):
        if pid is None:
            return None
        return _hash(pid) if self.enabled and pid in self.sealed_packs else pid

    def is_sealed(self, pid):
        return self.enabled and pid in self.sealed_packs

    def ident(self, value, pid=None):
        if not self.enabled or value is None:
            return value
        if value in self.sealed_packs or value.split(".", 1)[0] in self.sealed_ns:
            return _hash(value)
        return value

    def file(self, pid, rel):
        if rel is None or not self.is_sealed(pid):
            return rel
        top, _, rest = rel.partition("/")
        return f"{top}/{_hash(rest)}" if rest else rel

    def pointer(self, pid, ptr):
        if not ptr or not self.is_sealed(pid):
            return ptr
        segs = ptr.split("/")[1:]
        return "".join("/" + (s if s.isdigit() or s in self.props else _hash(s)) for s in segs)

    def message(self, issue):
        args = {}
        for k, v in issue.args.items():
            if isinstance(v, Id):
                args[k] = self.ident(str(v))
            elif isinstance(v, Local):
                args[k] = _hash(str(v)) if self.is_sealed(issue.pack) else str(v)
            else:
                args[k] = str(v)
        return issue.template.format(**args)


def to_dict(result, redact: bool) -> dict:
    r = Redactor(result, redact)
    packs = []
    for p in result.packs:
        m = p.manifest if isinstance(p.manifest, dict) else {}
        packs.append({
            "id": r.pack(p.id),
            "classification": m.get("classification"),
            "visibility": m.get("visibility"),
            "version": m.get("version"),
            "sealed": p.sealed,
            "redacted": r.is_sealed(p.id),
            **result.stats.get(p.id, {}),
        })
    issues = [{
        "severity": i.severity,
        "code": i.code,
        "pack": r.pack(i.pack),
        "file": r.file(i.pack, i.file),
        "pointer": r.pointer(i.pack, i.pointer),
        "id": r.ident(i.obj_id),
        "message": r.message(i),
    } for i in result.issues]
    return {
        "validator_version": VERSION,
        "schema_versions": list(SUPPORTED_SCHEMA_VERSIONS),
        "summary": {
            "packs": len(result.packs),
            "documents": sum(len(p.documents) for p in result.packs),
            "errors": len(result.errors),
            "warnings": len(result.warnings),
            "palette": result.palette,
        },
        "packs": packs,
        "issues": issues,
    }


def to_json(result, redact: bool) -> str:
    return json.dumps(to_dict(result, redact), indent=2, ensure_ascii=False) + "\n"


def to_text(result, redact: bool) -> str:
    d = to_dict(result, redact)
    s = d["summary"]
    lines = [
        f"Herencia validator {d['validator_version']} (schema {', '.join(d['schema_versions'])})",
        f"Packs: {s['packs']}  Documents: {s['documents']}  Errors: {s['errors']}  Warnings: {s['warnings']}"
        f"  Palette: {s['palette']}",
    ]
    for p in d["packs"]:
        tag = " sealed, redacted" if p["redacted"] else (" sealed" if p["sealed"] else "")
        lines.append("")
        lines.append(f"pack {p['id']} [{p['classification']}{tag}] v{p['version']}  documents={p.get('documents', 0)}")
        if p.get("counts"):
            lines.append("  counts: " + " ".join(f"{k}={v}" for k, v in p["counts"].items()))
        if p.get("review_status"):
            lines.append("  review_status: " + " ".join(f"{k}={v}" for k, v in p["review_status"].items()))
        if p.get("strings"):
            lines.append("  strings: " + " ".join(f"{k}={v}" for k, v in p["strings"].items())
                         + f"  text refs missing en: {p.get('text_refs_missing_en', 0)}")
        if p.get("assets"):
            lines.append("  assets: " + " ".join(f"{k}={v}" for k, v in p["assets"].items()))
        if p.get("curriculum_inventory"):
            lines.append("  curriculum inventory: " + " ".join(f"{k}={v}" for k, v in p["curriculum_inventory"].items()))
        if p.get("match_tests"):
            lines.append("  match_tests: " + " ".join(f"{k}={v}" for k, v in p["match_tests"].items()))
    if d["issues"]:
        lines.append("")
    for i in d["issues"]:
        where = f"{i['file'] or ''}#{i['pointer']}" if i["pointer"] else (i["file"] or "")
        obj = f" [{i['id']}]" if i["id"] else ""
        lines.append(f"{i['severity'].upper()} {i['code']} {i['pack'] or '-'} {where}{obj}: {i['message']}")
    return "\n".join(lines) + "\n"
