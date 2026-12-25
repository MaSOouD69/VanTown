"""Initialize an empty local database without loading any records."""

import argparse
from pathlib import Path
import sqlite3

from loadmap.db import DEFAULT_DB, initialize_database


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="SQLite path (default: data/silver/loadmap.sqlite3)")
    args = parser.parse_args()
    try:
        created = initialize_database(args.db)
    except (OSError, ValueError, RuntimeError, sqlite3.Error) as error:
        # Do not dump SQL or record values from exceptions into logs.
        print(f"Initialization failed ({type(error).__name__}). Check path, runtime, and schema compatibility.")
        return 1
    print("Initialized empty schema v1." if created else "Schema v1 already initialized; no changes made.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
