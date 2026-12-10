#!/usr/bin/env python3
"""Entry point: python tools/import_sheet.py picture.png out.png [--fix auto]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "validator"))

from herencia_validator.sheetimport import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
