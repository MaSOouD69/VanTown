"""All records are synthetic and live only in pytest temporary databases."""

import json
from uuid import uuid4

import pytest

from loadmap.db import connect_database, initialize_database


STAMP = "2026-01-01T00:00:00.000Z"


@pytest.fixture
def db_path(tmp_path):
    path = tmp_path / "synthetic.sqlite3"
    initialize_database(path)
    return path


@pytest.fixture
def db(db_path):
    with connect_database(db_path) as connection:
        yield connection


@pytest.fixture
def add(db):
    """Insert minimal synthetic rows. Identifiers below are test constants only."""
    def insert(table, **overrides):
        row = {"id": str(uuid4()), "source_type": "manual_entry", "source_ref": "synthetic:test-only"}
        defaults = {
            "buildings": {"address": "Synthetic test address (not a real place)"},
            "loading_locations": {
                "name": "Synthetic test location",
                "location_type": "public_loading_zone",
                "geometry_geojson": json.dumps({"type": "Point", "coordinates": [0, 0]}),
            },
            "loading_rules": {"rule_type": "loading"},
            "observations": {"observed_at": STAMP, "observation_type": "signage", "notes": "Synthetic evidence"},
            "photos": {"storage_path": "synthetic/original.jpg"},
        }
        row.update(defaults[table])
        row.update(overrides)
        placeholders = ", ".join("?" for _ in row)
        db.execute(f"INSERT INTO {table} ({', '.join(row)}) VALUES ({placeholders})", tuple(row.values()))
        return row["id"]
    return insert


@pytest.fixture
def approved():
    return {"verification_status": "verified", "verified_at": STAMP, "publication_status": "approved", "is_confidential": 0}
