import sqlite3

import pytest


def test_approval_requires_verification_and_nonconfidential_record(add, approved):
    changes = {**approved, "is_confidential": 1}
    with pytest.raises(sqlite3.IntegrityError):
        add("loading_locations", **changes)


def test_public_views_allowlist_fields_and_gate_children(db, add, approved):
    building = add("buildings", **approved)
    location = add("loading_locations", building_id=building,
                   private_access_instructions="Synthetic private instructions", **approved)
    add("loading_locations")
    add("loading_rules", loading_location_id=location, **approved)
    add("loading_rules", loading_location_id=location)
    add("observations", loading_location_id=location)
    add("photos", loading_location_id=location, public_path="photos/synthetic.jpg",
        rights_status="granted", privacy_status="sanitized", **approved)
    add("photos", loading_location_id=location)
    forbidden = {"source_ref", "private_access_instructions", "storage_path", "notes", "is_confidential"}
    for view in ("public_buildings", "public_loading_locations", "public_loading_rules", "public_photos"):
        rows = db.execute(f"SELECT * FROM {view}").fetchall()
        assert len(rows) == 1
        assert forbidden.isdisjoint(rows[0].keys())
    # Withdrawing a parent removes all descendants from the public candidate views.
    db.execute("UPDATE buildings SET publication_status = 'withheld' WHERE id = ?", (building,))
    for view in ("public_buildings", "public_loading_locations", "public_loading_rules", "public_photos"):
        assert db.execute(f"SELECT count(*) FROM {view}").fetchone()[0] == 0


def test_private_building_blocks_approved_location(db, add, approved):
    building = add("buildings")
    add("loading_locations", building_id=building, **approved)
    assert db.execute("SELECT count(*) FROM public_loading_locations").fetchone()[0] == 0


@pytest.mark.parametrize("changes", [
    {}, {"rights_status": "granted"},
    {"rights_status": "granted", "privacy_status": "sanitized"},
    {"rights_status": "denied", "privacy_status": "sanitized", "public_path": "photos/synthetic.jpg"},
])
def test_photos_require_permission_sanitization_and_public_copy(add, approved, changes):
    location = add("loading_locations")
    with pytest.raises(sqlite3.IntegrityError):
        add("photos", loading_location_id=location, **approved, **changes)
