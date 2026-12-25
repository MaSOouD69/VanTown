from contextlib import closing
import json
import sqlite3
import subprocess
import sys

import pytest

from loadmap.db import ROOT, connect_database, initialize_database
from loadmap.validation import geometry_error, validate_database


@pytest.mark.parametrize("geometry", [
    {"type": "Point", "coordinates": [0, 0]},
    {"type": "LineString", "coordinates": [[0, 0], [1, 1]]},
])
def test_valid_geometries(geometry):
    assert geometry_error(json.dumps(geometry), "public_loading_zone") is None


@pytest.mark.parametrize("geometry", [
    {}, [], {"type": "Point", "coordinates": []},
    {"type": "Point", "coordinates": [0, 0, 3]},
    {"type": "Point", "coordinates": [True, 0]},
    {"type": "Point", "coordinates": ["0", 0]},
    {"type": "Point", "coordinates": [181, 0]},
    {"type": "Point", "coordinates": [0, -91]},
    {"type": "Point", "coordinates": [float("nan"), 0]},
    {"type": "Point", "coordinates": [float("inf"), 0]},
    {"type": "Point", "coordinates": [10**400, 0]},
    {"type": "Point", "coordinates": [0, 0], "private_note": "Synthetic private note"},
    {"type": "LineString", "coordinates": []},
    {"type": "LineString", "coordinates": [[0, 0]]},
    {"type": "LineString", "coordinates": [[0, 0], [0, 0]]},
    {"type": "Polygon", "coordinates": []},
])
def test_invalid_geometry(geometry):
    assert geometry_error(json.dumps(geometry), "public_loading_zone") is not None


def test_duplicate_json_members_are_rejected():
    raw = '{"type":"Point","coordinates":[999,999],"coordinates":[0,0]}'
    assert geometry_error(raw, "public_loading_zone") is not None


def test_validation_is_readonly_and_never_creates_missing_db(db_path, tmp_path):
    before = db_path.read_bytes()
    assert validate_database(db_path) == []
    assert db_path.read_bytes() == before
    missing = tmp_path / "does-not-exist.sqlite3"
    assert validate_database(missing)
    assert not missing.exists()
    with pytest.raises(sqlite3.OperationalError):
        with connect_database(missing):
            pass
    assert not missing.exists()


def test_geometry_and_asset_checks(db, db_path, add):
    location = add("loading_locations", geometry_geojson='{"type":"Point","coordinates":[0,999]}')
    add("photos", loading_location_id=location, public_path="../private/original.jpg")
    db.commit()
    issues = validate_database(db_path)
    assert any("WGS 84" in issue for issue in issues)
    assert any("safe relative" in issue for issue in issues)


def test_validation_detects_foreign_key_bypass(db_path):
    with closing(sqlite3.connect(db_path)) as connection, connection:
        connection.execute("INSERT INTO loading_rules (id, source_type, source_ref, loading_location_id, rule_type) VALUES (?, ?, ?, ?, ?)",
                           ("00000000-0000-4000-8000-000000000001", "manual_entry", "synthetic:test", "00000000-0000-4000-8000-000000000002", "loading"))
    assert any("Foreign key" in issue for issue in validate_database(db_path))


@pytest.mark.parametrize("sql", [
    "DROP INDEX idx_locations_building",
    "DROP VIEW public_photos",
    "DROP TRIGGER trg_buildings_updated_at",
])
def test_schema_drift_rejected(db_path, sql):
    with closing(sqlite3.connect(db_path)) as connection, connection:
        connection.execute(sql)
    assert any("Schema differs" in issue for issue in validate_database(db_path))
    with pytest.raises(ValueError):
        initialize_database(db_path)


def test_calendar_validation_catches_invalid_date(db, db_path, add):
    db.execute("PRAGMA ignore_check_constraints = ON")
    add("buildings", created_at="2026-02-30T00:00:00.000Z")
    db.commit()
    assert any("invalid created_at" in issue for issue in validate_database(db_path))


def test_non_sqlite_file_is_reported(tmp_path):
    path = tmp_path / "invalid.sqlite3"
    path.write_text("Not a database", encoding="utf-8")
    assert validate_database(path)


def test_cli_exit_codes_and_idempotence(tmp_path):
    path = tmp_path / "cli.sqlite3"
    def run(module):
        return subprocess.run([sys.executable, "-m", module, "--db", str(path)], cwd=ROOT, capture_output=True, text=True, check=False)
    assert run("scripts.validate_db").returncode == 1
    assert not path.exists()
    assert run("scripts.init_db").returncode == 0
    assert "already initialized" in run("scripts.init_db").stdout
    assert run("scripts.validate_db").returncode == 0
