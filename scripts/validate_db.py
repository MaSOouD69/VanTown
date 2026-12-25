"""Validate schema, SQLite integrity, relations, geometry, and record metadata."""

import argparse
from pathlib import Path

from loadmap.db import DEFAULT_DB
from loadmap.validation import validate_database


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="SQLite path (default: data/silver/loadmap.sqlite3)")
    args = parser.parse_args()
    errors = validate_database(args.db)
    for error in errors:
        print(f"ERROR: {error}")
    if errors:
        print(f"Validation failed: {len(errors)} issue(s).")
        return 1
    print("Validation passed: schema v1, integrity, relations, and record checks.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
