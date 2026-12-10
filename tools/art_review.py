#!/usr/bin/env python3
"""Entry point: python tools/art_review.py [paths...] [--agreement | --sheet out.html]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "validator"))

from herencia_validator.artreview import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
