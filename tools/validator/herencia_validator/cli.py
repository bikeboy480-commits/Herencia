from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import report
from .semantic import Validator

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_PALETTE = REPO_ROOT / "art" / "palette" / "herencia-48.json"
DEFAULT_EXTRA = [REPO_ROOT / "art" / "palette" / "herencia-cast.json",
                 REPO_ROOT / "art" / "palette" / "herencia-village.json"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="herencia-validate",
                                 description="Validate Herencia content packs. Reports IDs, counts and errors only.")
    ap.add_argument("paths", nargs="*", type=Path,
                    help="pack folders or folders containing packs (default: content/)")
    ap.add_argument("--schemas", type=Path, default=REPO_ROOT / "schemas", help="schema folder")
    ap.add_argument("--palette", type=Path, default=DEFAULT_PALETTE,
                    help="master palette JSON (default: art/palette/herencia-48.json; skipped if absent)")
    ap.add_argument("--extra-palette", type=Path, action="append", dest="extra_palettes",
                    help="added palette JSON, repeatable (default: art/palette/herencia-cast.json and herencia-village.json)")
    ap.add_argument("--format", choices=("text", "json"), default="text")
    ap.add_argument("--output", type=Path, help="write the report to a file instead of stdout")
    ap.add_argument("--strict", action="store_true", help="treat warnings as failures")
    ap.add_argument("--reveal", action="store_true",
                    help="do not redact sealed pack IDs and paths (for content authors only)")
    args = ap.parse_args(argv)

    paths = args.paths or [REPO_ROOT / "content"]
    for p in paths:
        if not p.exists():
            print(f"error: path not found: {p}", file=sys.stderr)
            return 2
    try:
        validator = Validator(args.schemas, args.palette,
                              extra_palettes=DEFAULT_EXTRA if args.extra_palettes is None else args.extra_palettes)
    except (FileNotFoundError, ValueError) as e:
        print(f"error: cannot load schemas: {e}", file=sys.stderr)
        return 2
    result = validator.run(paths)
    render = report.to_json if args.format == "json" else report.to_text
    out = render(result, redact=not args.reveal)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(out, encoding="utf-8")
    else:
        sys.stdout.write(out)
    if result.errors or (args.strict and result.warnings):
        return 1
    return 0
