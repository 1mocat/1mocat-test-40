#!/usr/bin/env python3
"""Validate the source CSV relationships before release."""
from pathlib import Path
import sys

def validate() -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "orgjson"))
    from generate_organization import build_organization

    build_organization()
    print("validation OK")

if __name__ == "__main__":
    validate()
