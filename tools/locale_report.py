#!/usr/bin/env python3
"""Display-locale audit (D-051, beginner onramp): for each map, every dialogue a player can
reach from it (placements, objects, triggers, exits' closed dialogue, then `call` fragments and
encounter nodes) with the locale it displays in (D-047: `es-MX` unless the dialogue sets
`locale`). A called fragment uses its own locale, so a home-language wrapper that calls a
Spanish fragment shows Spanish from that point; such calls are flagged `mixed`.

IDs only, never text. Sealed packs' IDs are hashed unless --reveal.

  python tools/locale_report.py content ../herencia-content/content/sl1 --reveal
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path


def load(paths):
    packs = []
    for p in paths:
        root = Path(p)
        cands = [root] if (root / "manifest.json").exists() else [d for d in sorted(root.iterdir()) if (d / "manifest.json").exists()]
        for d in cands:
            m = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
            packs.append((d, m))
    return packs


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--reveal", action="store_true", help="show sealed IDs")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    dialogues, maps, sealed_ns = {}, [], set()
    for d, m in load(a.paths):
        if m.get("visibility") == "sealed":
            sealed_ns.add(m["namespace"])
        for f in sorted((d / "dialogue").glob("*.json")) if (d / "dialogue").exists() else []:
            for dl in json.loads(f.read_text(encoding="utf-8")).get("dialogues", []):
                dialogues[dl["id"]] = dl
        for f in sorted((d / "maps").glob("*.json")) if (d / "maps").exists() else []:
            maps.extend(json.loads(f.read_text(encoding="utf-8")).get("maps", []))

    def show(i: str) -> str:
        if a.reveal or i.split(".")[0] not in sealed_ns:
            return i
        return "sealed:" + hashlib.sha256(i.encode()).hexdigest()[:10]

    def loc(i: str) -> str:
        return str(dialogues.get(i, {}).get("locale", "es-MX"))

    report = []
    for mp in maps:
        roots = []
        for k in ("placements", "objects", "triggers"):
            for o in mp.get(k, []):
                if o.get("dialogue"):
                    roots.append(o["dialogue"])
        for e in mp.get("exits", []):
            if e.get("closed_dialogue"):
                roots.append(e["closed_dialogue"])
        seen, rows, stack = set(), [], [(r, None) for r in roots]
        while stack:
            did, parent = stack.pop(0)
            if did in seen:
                continue
            seen.add(did)
            row = {"dialogue": show(did), "locale": loc(did)}
            if parent is not None:
                row["called_from"] = show(parent)
                if loc(parent) != loc(did):
                    row["mixed"] = True
            rows.append(row)
            for n in dialogues.get(did, {}).get("nodes", []):
                if n.get("type") == "call":
                    stack.append((n["dialogue"], did))
        en = sum(1 for r in rows if r["locale"] == "en")
        report.append({"map": show(mp["id"]), "dialogues": len(rows), "en": en, "rows": rows})
    if a.json:
        print(json.dumps(report, indent=2))
    else:
        for m in report:
            print("map %s: %d dialogues, %d en" % (m["map"], m["dialogues"], m["en"]))
            for r in m["rows"]:
                extra = (" <- %s" % r["called_from"]) if "called_from" in r else ""
                print("  %-6s %s%s%s" % (r["locale"], r["dialogue"], extra, "  MIXED" if r.get("mixed") else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
