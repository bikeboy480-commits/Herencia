#!/usr/bin/env python3
"""Production feasibility report: content counts per category against target budgets.

    python tools/feasibility.py [--budget FILE] [--json] [paths...]

Counts only. Never prints IDs, names or text, so sealed packs are safe to count.
Paths default to ./content and ../herencia-content/content. Budget format: docs/feasibility.md.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "validator"))

from herencia_validator.semantic import DEF_TYPE_LABELS, Validator  # noqa: E402

REPO = Path(__file__).resolve().parent.parent
DEFAULT_ROOTS = [REPO / "content", REPO.parent / "herencia-content" / "content"]
BUDGET_FORMAT = "herencia.budget"
WORLD_TYPES = {"region", "location", "inhabitant", "specimen", "discovery"}


def count(paths: list[Path]) -> tuple[dict[str, Counter], int, int]:
    """Return ({category: Counter(authored=, planned=)}, packs, validator errors)."""
    v = Validator(REPO / "schemas")
    result = v.run(paths)
    cats: dict[str, Counter] = {}

    def add(cat, planned=False, n=1):
        cats.setdefault(cat, Counter())["planned" if planned else "authored"] += n

    for d in v.defs.values():
        label = DEF_TYPE_LABELS[d.type]
        planned = d.type in WORLD_TYPES and d.data.get("status", "planned") == "planned"
        add(label, planned)
        if d.type == "region":
            add(f"regions.{d.data['realm']}", planned)
        elif d.type == "specimen":
            add(f"specimens.{d.data['category']}", planned)
            add(f"specimens.{d.data['realm']}", planned)
        elif d.type == "inhabitant" and d.data.get("recurring"):
            add("inhabitants.recurring", planned)
        elif d.type == "discovery":
            add(f"discoveries.{d.data['type']}", planned)
    for (typ, _), (_, _, item) in v.inventory.items():
        planned = item.get("status", "planned") == "planned"
        add(f"inventory.{typ}s", planned)
        add(f"inventory.{item['tier']}", planned)
    return cats, len(result.packs), len(result.errors)


def load_budget(path: Path) -> dict[str, int]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("format") != BUDGET_FORMAT:
        raise ValueError(f"budget must be an object with format {BUDGET_FORMAT!r}")
    targets = data.get("targets")
    if not isinstance(targets, dict) or not all(
            isinstance(k, str) and isinstance(n, int) and not isinstance(n, bool) and n >= 0
            for k, n in targets.items()):
        raise ValueError("targets must map category names to whole numbers 0 or more")
    return targets


def report(cats: dict[str, Counter], budget: dict[str, int] | None) -> list[dict]:
    rows = []
    names = sorted(set(cats) | set(budget or {}))
    for name in names:
        c = cats.get(name, Counter())
        row = {"category": name, "authored": c["authored"], "planned": c["planned"]}
        if budget is not None and name in budget:
            target = budget[name]
            total = c["authored"] + c["planned"]
            row["target"] = target
            row["authored_pct"] = round(100 * c["authored"] / target) if target else None
            row["status"] = "over" if total > target else ("covered" if total == target else "short")
            row["gap"] = target - total
        rows.append(row)
    if budget is not None:
        rows = [r for r in rows if "target" in r] + [r for r in rows if "target" not in r]
    return rows


def render(rows: list[dict], packs: int, errors: int, budget: bool) -> str:
    out = [f"Herencia feasibility report  packs={packs}  validator_errors={errors}"]
    if errors:
        out.append("Counts may be incomplete until validator errors are fixed (python tools/validate.py).")
    head = ["category", "authored", "planned"] + (["target", "authored%", "gap", "status"] if budget else [])
    table = [head]
    for r in rows:
        line = [r["category"], str(r["authored"]), str(r["planned"])]
        if budget:
            if "target" in r:
                pct = "-" if r["authored_pct"] is None else f"{r['authored_pct']}%"
                line += [str(r["target"]), pct, str(r["gap"]), r["status"]]
            else:
                line += ["", "", "", "no target"]
        table.append(line)
    widths = [max(len(row[i]) for row in table) for i in range(len(head))]
    for row in table:
        out.append("  ".join(cell.ljust(w) if i == 0 else cell.rjust(w) for i, (cell, w) in enumerate(zip(row, widths))).rstrip())
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("paths", nargs="*", type=Path)
    ap.add_argument("--budget", type=Path, help="target budget JSON (format herencia.budget)")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args(argv)
    paths = args.paths or [p for p in DEFAULT_ROOTS if p.is_dir()]
    budget = None
    if args.budget:
        try:
            budget = load_budget(args.budget)
        except (OSError, ValueError) as e:
            print(f"budget error: {e}", file=sys.stderr)
            return 2
    cats, packs, errors = count(paths)
    rows = report(cats, budget)
    if args.json:
        print(json.dumps({"packs": packs, "validator_errors": errors, "rows": rows}, indent=2))
    else:
        print(render(rows, packs, errors, budget is not None))
    return 0


if __name__ == "__main__":
    sys.exit(main())
