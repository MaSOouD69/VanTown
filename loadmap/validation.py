"""Read-only integrity and domain checks, required before future publication."""

from datetime import datetime
import json
import math
from pathlib import Path
import re
import sqlite3
from uuid import UUID

from shapely.geometry import shape

from loadmap.db import SCHEMA_VERSION, TABLES, connect_database, expected_schema, schema_objects


def unique_json_members(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON member")
        result[key] = value
    return result


def geometry_error(raw: str, location_type: str) -> str | None:
    """Only finite 2D Point/LineString coordinates, in longitude/latitude order."""
    try:
        geometry = json.loads(raw, object_pairs_hook=unique_json_members)
    except (TypeError, ValueError):
        return "invalid JSON geometry"
    if not isinstance(geometry, dict) or set(geometry) != {"type", "coordinates"}:
        return "geometry must contain only type and coordinates"
    kind = geometry["type"]
    if kind not in ("Point", "LineString"):
        return "geometry must be Point or LineString"
    if location_type == "private_loading_dock" and kind != "Point":
        return "loading dock entrance must be a Point"
    coordinates = geometry["coordinates"]
    if not isinstance(coordinates, list):
        return "coordinates must be an array"
    positions = [coordinates] if kind == "Point" else coordinates
    if kind == "LineString" and len(positions) < 2:
        return "LineString needs at least two positions"
    for position in positions:
        if not isinstance(position, list) or len(position) != 2:
            return "positions must contain exactly longitude and latitude"
        if any(type(value) not in (int, float) for value in position):
            return "coordinates must be numeric, not strings or booleans"
        try:
            finite = all(math.isfinite(value) for value in position)
        except OverflowError:
            finite = False
        if not finite or not (-180 <= position[0] <= 180 and -90 <= position[1] <= 90):
            return "coordinates must be finite WGS 84 longitude/latitude"
    geometry_shape = shape(geometry)
    if geometry_shape.is_empty or not geometry_shape.is_valid:
        return "geometry is empty or invalid (including zero-length lines)"
    return None


def valid_timestamp(value: str) -> bool:
    try:
        parsed = datetime.strptime(value, "%Y-%m-%dT%H:%M:%S.%fZ")
        return parsed.isoformat(timespec="milliseconds") + "Z" == value
    except (TypeError, ValueError):
        return False


def validate_database(path: Path) -> list[str]:
    """Return errors without writing, fixing records, or exposing evidence text."""
    errors: list[str] = []
    if not Path(path).is_file():
        return ["Database does not exist; run python -m scripts.init_db first."]
    try:
        with connect_database(path, readonly=True) as connection:
            version = connection.execute("PRAGMA user_version").fetchone()[0]
            if version != SCHEMA_VERSION:
                errors.append(f"Unsupported schema version {version}; expected {SCHEMA_VERSION}.")
            for row in connection.execute("PRAGMA integrity_check"):
                if row[0] != "ok":
                    # SQLite diagnostics may include stored values; do not echo them.
                    errors.append("SQLite integrity check failed.")
            if schema_objects(connection) != expected_schema():
                errors.append("Schema differs from v1 (tables, constraints, indexes, triggers, or views).")
                return errors
            if connection.execute("PRAGMA foreign_key_check").fetchone() is not None:
                errors.append("Foreign key violations found.")
            for table in TABLES:
                # Table names are internal constants, never user input.
                for row in connection.execute(f"SELECT * FROM {table}"):
                    label = f"{table}/{row['id']}"
                    try:
                        if str(UUID(row["id"])) != row["id"]:
                            raise ValueError
                    except (TypeError, ValueError):
                        errors.append(f"{label}: invalid canonical UUID")
                    for column in ("created_at", "updated_at", "verified_at", "observed_at", "captured_at"):
                        if column in row.keys() and row[column] is not None and not valid_timestamp(row[column]):
                            errors.append(f"{label}: invalid {column}")
                    if table == "loading_locations":
                        issue = geometry_error(row["geometry_geojson"], row["location_type"])
                        if issue:
                            errors.append(f"{label}: {issue}")
                        clearance = row["clearance_m"]
                        if clearance is not None and not math.isfinite(clearance):
                            errors.append(f"{label}: clearance_m must be finite")
                    if table == "photos" and row["public_path"] is not None:
                        if not re.fullmatch(r"photos/[a-zA-Z0-9_-]+\.(?:jpg|jpeg|png|webp)", row["public_path"]):
                            errors.append(f"{label}: public_path must be a safe relative photos/ asset path")
    except (sqlite3.Error, RuntimeError):
        errors.append("Database could not be validated; check its format and SQLite runtime.")
    return errors
