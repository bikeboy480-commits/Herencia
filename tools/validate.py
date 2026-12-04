#!/usr/bin/env python3
"""Entry point: python tools/validate.py [paths...]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "validator"))

from herencia_validator.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
