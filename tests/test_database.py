from contextlib import closing
import sqlite3

import pytest

from loadmap import db as database
from loadmap.db import TABLES, connect_database, initialize_database
from loadmap.validation import validate_database


def test_empty_schema_and_repeat_initialization_preserve_data(db_path):
    with connect_database(db_path) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == 1
        for table in TABLES:
            assert db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0
        db.execute("INSERT INTO buildings (id, source_type, source_ref, address) VALUES (?, ?, ?, ?)",
                   ("00000000-0000-4000-8000-000000000001", "manual_entry", "synthetic:test", "Synthetic address"))
    before = db_path.read_bytes()
    assert initialize_database(db_path) is False
    assert db_path.read_bytes() == before
    assert validate_database(db_path) == []


def test_foreign_keys_and_multiple_children(db, add):
    building = add("buildings")
    locations = [add("loading_locations", building_id=building) for _ in range(2)]
    for table in ("loading_rules", "observations", "photos"):
        for _ in range(2):
            add(table, loading_location_id=locations[0])
        assert db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 2
    with pytest.raises(sqlite3.IntegrityError):
        add("loading_locations", building_id="00000000-0000-4000-8000-000000000099")
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("DELETE FROM buildings WHERE id = ?", (building,))
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("DELETE FROM loading_locations WHERE id = ?", (locations[0],))


@pytest.mark.parametrize("changes", [
    {"id": "not-a-uuid"}, {"id": "AAAAAAAA-AAAA-4AAA-8AAA-AAAAAAAAAAAA"},
    {"source_ref": " "}, {"source_type": "invented"}, {"is_confidential": 2},
    {"verification_status": "verified"}, {"publication_status": "approved"},
    {"verification_status": "unchecked"}, {"publication_status": "published"},
    {"created_at": "2026-01-01"}, {"clearance_m": -1}, {"clearance_m": "tall"},
    {"geometry_geojson": "{}"}, {"geometry_geojson": "not json"},
    {"geometry_geojson": '{"type":"Polygon","coordinates":[]}'},
    {"location_type": "private_loading_dock", "geometry_geojson": '{"type":"LineString","coordinates":[[0,0],[1,1]]}'},
])
def test_bad_records_are_rejected(add, changes):
    with pytest.raises(sqlite3.IntegrityError):
        add("loading_locations", **changes)


def test_primary_key_unique(add):
    identifier = add("buildings")
    with pytest.raises(sqlite3.IntegrityError):
        add("buildings", id=identifier)


def test_unknown_is_never_implicit_permission(db, add):
    location = add("loading_locations")
    add("loading_rules", loading_location_id=location)
    row = db.execute("SELECT * FROM loading_locations").fetchone()
    assert (row["access_status"], row["clearance_m"], row["verification_status"], row["publication_status"], row["is_confidential"]) == ("unknown", None, "unverified", "private", 1)
    row = db.execute("SELECT * FROM loading_rules").fetchone()
    assert (row["effect"], row["schedule_status"], row["start_time"], row["max_stay_minutes"]) == ("unknown", "unknown", None, None)
    assert db.execute("SELECT count(*) FROM public_loading_locations").fetchone()[0] == 0


@pytest.mark.parametrize("changes", [
    {"schedule_status": "scheduled"},
    {"day_of_week": 1},
    {"schedule_status": "scheduled", "day_of_week": 7, "start_time": "08:00", "end_time": "17:00"},
    {"schedule_status": "scheduled", "day_of_week": 0, "start_time": "22:00", "end_time": "06:00"},
    {"schedule_status": "scheduled", "day_of_week": 0, "start_time": "24:00", "end_time": "24:00"},
    {"max_stay_minutes": 0},
])
def test_ambiguous_or_invalid_rule_schedule_rejected(add, changes):
    location = add("loading_locations")
    with pytest.raises(sqlite3.IntegrityError):
        add("loading_rules", loading_location_id=location, **changes)


def test_explicit_schedule_accepts_end_of_day(add):
    location = add("loading_locations")
    add("loading_rules", loading_location_id=location, schedule_status="scheduled",
        day_of_week=0, start_time="22:00", end_time="24:00", effect="prohibited")


def test_observations_do_not_promote_or_overwrite_records(db, add, approved):
    location = add("loading_locations", access_status="restricted", **approved)
    before = tuple(db.execute("SELECT * FROM loading_locations WHERE id = ?", (location,)).fetchone())
    observation = add("observations", loading_location_id=location, notes="Synthetic claim of unrestricted access")
    db.execute("UPDATE observations SET notes = ? WHERE id = ?", ("Synthetic corrected evidence", observation))
    after = tuple(db.execute("SELECT * FROM loading_locations WHERE id = ?", (location,)).fetchone())
    assert before == after
    with pytest.raises(sqlite3.IntegrityError):
        add("observations", loading_location_id=location, **approved)


def test_automatic_updated_at_and_recursive_trigger_safety(db, add):
    identifier = add("buildings", created_at="2020-01-01T00:00:00.000Z", updated_at="2020-01-01T00:00:00.000Z")
    db.execute("PRAGMA recursive_triggers = ON")
    db.execute("UPDATE buildings SET name = 'Synthetic renamed building' WHERE id = ?", (identifier,))
    row = db.execute("SELECT created_at, updated_at FROM buildings").fetchone()
    assert row["updated_at"] > row["created_at"]


@pytest.mark.parametrize("table_name", ["unrelated", "sqlitextra"])
def test_initializer_refuses_foreign_database(tmp_path, table_name):
    path = tmp_path / "other.sqlite3"
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute(f"CREATE TABLE {table_name} (value TEXT)")
    before = path.read_bytes()
    with pytest.raises(ValueError):
        initialize_database(path)
    assert path.read_bytes() == before


def test_initializer_refuses_future_schema(db_path):
    with closing(sqlite3.connect(db_path)) as connection, connection:
        connection.execute("PRAGMA user_version = 2")
    before = db_path.read_bytes()
    with pytest.raises(ValueError):
        initialize_database(db_path)
    assert db_path.read_bytes() == before


def test_initialization_rolls_back_on_error(tmp_path, monkeypatch):
    schema = tmp_path / "invalid.sql"
    schema.write_text("CREATE TABLE example (id TEXT);\nTHIS IS NOT SQL;\n", encoding="utf-8")
    monkeypatch.setattr(database, "SCHEMA_PATH", schema)
    path = tmp_path / "failed.sqlite3"
    with pytest.raises(sqlite3.Error):
        initialize_database(path)
    with closing(sqlite3.connect(path)) as connection:
        assert connection.execute("SELECT name FROM sqlite_schema WHERE type = 'table'").fetchall() == []
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 0
