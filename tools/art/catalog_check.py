"""Art catalog check and spend report (T-39, docs/art-catalog.md).

    python tools/art/catalog_check.py ../herencia-content/art/catalog [--root ../herencia-content]
    python tools/art/catalog_check.py ../herencia-content/art/catalog --spend [--json]

Checks every catalog file against schemas/art-catalog.schema.json and the provenance rules (D-061 R6): a shipped
entry (approved or in_game) records used_generations, tool, pixellab_ids (unless made by script, hand or kit) and
the gate that approved it. --spend sums generations per section from the entries and the files' spend logs.
Exit code 1 on any E_. Prints codes, ids, file names and counts only.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools" / "validator"))

from herencia_validator import catalog  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("paths", nargs="+", help="catalog folder(s) or file(s)")
    ap.add_argument("--root", help="content repo root, to check that source files exist")
    ap.add_argument("--spend", action="store_true", help="print generations per section")
    ap.add_argument("--json", action="store_true", help="print the spend report as JSON")
    ap.add_argument("--quiet", action="store_true", help="print only counts and errors, not warnings")
    args = ap.parse_args(argv)

    cat = catalog.check(catalog.load(args.paths), Path(args.root) if args.root else None)
    if not cat.files:
        print("no catalog files (format herencia.art_catalog) found")
        return 2
    for issue in cat.issues:
        if not (args.quiet and issue.code.startswith("W_")):
            print(issue)
    n_items = sum(1 for _ in cat.items())
    warnings = len(cat.issues) - len(cat.errors)
    print(f"{len(cat.files)} files, {n_items} entries, {len(cat.errors)} errors, {warnings} warnings")
    if args.spend:
        rows = catalog.spend(cat)
        if args.json:
            print(json.dumps(rows, indent=1))
        else:
            print(f"{'section':40} {'items':>5} {'est':>6} {'used':>6} {'log':>5} {'total':>6} {'no count':>8}")
            for key, r in rows.items():
                print(f"{key:40} {r['items']:>5} {r['est']:>6} {r['used']:>6} {r['log']:>5} {r['total']:>6} "
                      f"{r['unknown']:>8}")
            print(f"{'all':40} {sum(r['items'] for r in rows.values()):>5} {sum(r['est'] for r in rows.values()):>6} "
                  f"{sum(r['used'] for r in rows.values()):>6} {sum(r['log'] for r in rows.values()):>5} "
                  f"{sum(r['total'] for r in rows.values()):>6} {sum(r['unknown'] for r in rows.values()):>8}")
    return 1 if cat.errors else 0


if __name__ == "__main__":
    sys.exit(main())
