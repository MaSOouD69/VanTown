-- LoadMap Vancouver schema v1. Apply with scripts.init_db, not by hand.
-- Five normalized domain tables; no sample data.
-- Connections must enable PRAGMA foreign_keys = ON.
-- Geometry is 2D GeoJSON in WGS 84 (longitude, latitude).
-- Full geometry/calendar validation is also required before any future export.

CREATE TABLE buildings (
    id TEXT PRIMARY KEY NOT NULL CHECK (
        length(id) = 36 AND substr(id, 9, 1) = '-' AND substr(id, 14, 1) = '-'
        AND substr(id, 19, 1) = '-' AND substr(id, 24, 1) = '-'
        AND length(replace(id, '-', '')) = 32
        AND replace(id, '-', '') NOT GLOB '*[^0-9a-f]*'
    ),
    source_type TEXT NOT NULL CHECK (
        source_type IN ('open_data', 'field_observation', 'manual_entry')
    ),
    source_ref TEXT NOT NULL CHECK (length(trim(source_ref)) > 0),
    verification_status TEXT NOT NULL DEFAULT 'unverified'
        CHECK (verification_status IN ('unverified', 'verified', 'rejected')),
    verified_at TEXT CHECK (
        verified_at IS NULL OR
        strftime('%Y-%m-%dT%H:%M:%fZ', verified_at) IS verified_at
    ),
    publication_status TEXT NOT NULL DEFAULT 'private'
        CHECK (publication_status IN ('private', 'pending', 'approved', 'withheld')),
    is_confidential INTEGER NOT NULL DEFAULT 1 CHECK (is_confidential IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
        CHECK (strftime('%Y-%m-%dT%H:%M:%fZ', created_at) IS created_at),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
        CHECK (strftime('%Y-%m-%dT%H:%M:%fZ', updated_at) IS updated_at),
    name TEXT CHECK (name IS NULL OR length(trim(name)) > 0),
    address TEXT NOT NULL CHECK (length(trim(address)) > 0),
    CHECK (updated_at >= created_at),
    CHECK (
        (verification_status = 'verified' AND verified_at IS NOT NULL)
        OR (verification_status <> 'verified' AND verified_at IS NULL)
    ),
    CHECK (
        publication_status <> 'approved'
        OR (verification_status = 'verified' AND is_confidential = 0)
    )
) STRICT;

CREATE TABLE loading_locations (
    id TEXT PRIMARY KEY NOT NULL CHECK (
        length(id) = 36 AND substr(id, 9, 1) = '-' AND substr(id, 14, 1) = '-'
        AND substr(id, 19, 1) = '-' AND substr(id, 24, 1) = '-'
        AND length(replace(id, '-', '')) = 32
        AND replace(id, '-', '') NOT GLOB '*[^0-9a-f]*'
    ),
    source_type TEXT NOT NULL CHECK (
        source_type IN ('open_data', 'field_observation', 'manual_entry')
    ),
    source_ref TEXT NOT NULL CHECK (length(trim(source_ref)) > 0),
    verification_status TEXT NOT NULL DEFAULT 'unverified'
        CHECK (verification_status IN ('unverified', 'verified', 'rejected')),
    verified_at TEXT CHECK (
        verified_at IS NULL OR
        strftime('%Y-%m-%dT%H:%M:%fZ', verified_at) IS verified_at
    ),
    publication_status TEXT NOT NULL DEFAULT 'private'
        CHECK (publication_status IN ('private', 'pending', 'approved', 'withheld')),
    is_confidential INTEGER NOT NULL DEFAULT 1 CHECK (is_confidential IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
        CHECK (strftime('%Y-%m-%dT%H:%M:%fZ', created_at) IS created_at),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
        CHECK (strftime('%Y-%m-%dT%H:%M:%fZ', updated_at) IS updated_at),
    building_id TEXT REFERENCES buildings(id) ON DELETE RESTRICT,
    name TEXT NOT NULL CHECK (length(trim(name)) > 0),
    location_type TEXT NOT NULL CHECK (location_type IN (
        'public_loading_zone', 'commercial_loading_zone', 'private_loading_dock',
        'commercial_loading_lane', 'alternative_parking'
    )),
    geometry_geojson TEXT NOT NULL CHECK (json_valid(geometry_geojson)),
    access_status TEXT NOT NULL DEFAULT 'unknown'
        CHECK (access_status IN ('unknown', 'permitted', 'restricted', 'prohibited')),
    clearance_m REAL CHECK (clearance_m IS NULL OR clearance_m > 0),
    public_access_instructions TEXT,
    private_access_instructions TEXT,
    CHECK (COALESCE(json_extract(geometry_geojson, '$.type') IN ('Point', 'LineString'), 0)),
    CHECK (COALESCE(json_type(geometry_geojson, '$.coordinates') = 'array', 0)),
    CHECK (
        location_type <> 'private_loading_dock'
        OR json_extract(geometry_geojson, '$.type') = 'Point'
    ),
    CHECK (updated_at >= created_at),
    CHECK (
        (verification_status = 'verified' AND verified_at IS NOT NULL)
        OR (verification_status <> 'verified' AND verified_at IS NULL)
    ),
    CHECK (
        publication_status <> 'approved'
        OR (verification_status = 'verified' AND is_confidential = 0)
    )
) STRICT;

CREATE TABLE loading_rules (
    id TEXT PRIMARY KEY NOT NULL CHECK (
        length(id) = 36 AND substr(id, 9, 1) = '-' AND substr(id, 14, 1) = '-'
        AND substr(id, 19, 1) = '-' AND substr(id, 24, 1) = '-'
        AND length(replace(id, '-', '')) = 32
        AND replace(id, '-', '') NOT GLOB '*[^0-9a-f]*'
    ),
    source_type TEXT NOT NULL CHECK (
        source_type IN ('open_data', 'field_observation', 'manual_entry')
    ),
    source_ref TEXT NOT NULL CHECK (length(trim(source_ref)) > 0),
    verification_status TEXT NOT NULL DEFAULT 'unverified'
        CHECK (verification_status IN ('unverified', 'verified', 'rejected')),
    verified_at TEXT CHECK (
        verified_at IS NULL OR
        strftime('%Y-%m-%dT%H:%M:%fZ', verified_at) IS verified_at
    ),
    publication_status TEXT NOT NULL DEFAULT 'private'
        CHECK (publication_status IN ('private', 'pending', 'approved', 'withheld')),
    is_confidential INTEGER NOT NULL DEFAULT 1 CHECK (is_confidential IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
        CHECK (strftime('%Y-%m-%dT%H:%M:%fZ', created_at) IS created_at),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
        CHECK (strftime('%Y-%m-%dT%H:%M:%fZ', updated_at) IS updated_at),
    loading_location_id TEXT NOT NULL REFERENCES loading_locations(id) ON DELETE RESTRICT,
    rule_type TEXT NOT NULL CHECK (rule_type IN (
        'loading', 'parking', 'stopping', 'access', 'vehicle_restriction', 'max_stay'
    )),
    effect TEXT NOT NULL DEFAULT 'unknown'
        CHECK (effect IN ('unknown', 'allowed', 'prohibited', 'conditional')),
    schedule_status TEXT NOT NULL DEFAULT 'unknown'
        CHECK (schedule_status IN ('unknown', 'always', 'scheduled')),
    day_of_week INTEGER CHECK (day_of_week BETWEEN 0 AND 6),
    start_time TEXT CHECK (
        start_time IS NULL OR (length(start_time) = 5
            AND start_time GLOB '[0-2][0-9]:[0-5][0-9]' AND start_time < '24:00')
    ),
    end_time TEXT CHECK (
        end_time IS NULL OR (length(end_time) = 5
            AND end_time GLOB '[0-2][0-9]:[0-5][0-9]' AND end_time <= '24:00')
    ),
    max_stay_minutes INTEGER CHECK (max_stay_minutes IS NULL OR max_stay_minutes > 0),
    vehicle_class TEXT CHECK (vehicle_class IS NULL OR length(trim(vehicle_class)) > 0),
    rule_text TEXT,
    CHECK (
        (schedule_status IN ('unknown', 'always')
            AND day_of_week IS NULL AND start_time IS NULL AND end_time IS NULL)
        OR (schedule_status = 'scheduled'
            AND day_of_week IS NOT NULL AND start_time IS NOT NULL AND end_time IS NOT NULL
            AND start_time < end_time)
    ),
    CHECK (updated_at >= created_at),
    CHECK (
        (verification_status = 'verified' AND verified_at IS NOT NULL)
        OR (verification_status <> 'verified' AND verified_at IS NULL)
    ),
    CHECK (
        publication_status <> 'approved'
        OR (verification_status = 'verified' AND is_confidential = 0)
    )
) STRICT;

CREATE TABLE observations (
    id TEXT PRIMARY KEY NOT NULL CHECK (
        length(id) = 36 AND substr(id, 9, 1) = '-' AND substr(id, 14, 1) = '-'
        AND substr(id, 19, 1) = '-' AND substr(id, 24, 1) = '-'
        AND length(replace(id, '-', '')) = 32
        AND replace(id, '-', '') NOT GLOB '*[^0-9a-f]*'
    ),
    source_type TEXT NOT NULL CHECK (
        source_type IN ('open_data', 'field_observation', 'manual_entry')
    ),
    source_ref TEXT NOT NULL CHECK (length(trim(source_ref)) > 0),
    verification_status TEXT NOT NULL DEFAULT 'unverified'
        CHECK (verification_status IN ('unverified', 'verified', 'rejected')),
    verified_at TEXT CHECK (
        verified_at IS NULL OR
        strftime('%Y-%m-%dT%H:%M:%fZ', verified_at) IS verified_at
    ),
    publication_status TEXT NOT NULL DEFAULT 'private'
        CHECK (publication_status IN ('private', 'pending', 'approved', 'withheld')),
    is_confidential INTEGER NOT NULL DEFAULT 1 CHECK (is_confidential IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
        CHECK (strftime('%Y-%m-%dT%H:%M:%fZ', created_at) IS created_at),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
        CHECK (strftime('%Y-%m-%dT%H:%M:%fZ', updated_at) IS updated_at),
    loading_location_id TEXT NOT NULL REFERENCES loading_locations(id) ON DELETE RESTRICT,
    observed_at TEXT NOT NULL
        CHECK (strftime('%Y-%m-%dT%H:%M:%fZ', observed_at) IS observed_at),
    observation_type TEXT NOT NULL CHECK (observation_type IN (
        'signage', 'access', 'clearance', 'condition', 'correction'
    )),
    notes TEXT NOT NULL CHECK (length(trim(notes)) > 0),
    -- Evidence is internal, even if reviewed. No public observation view exists.
    CHECK (publication_status IN ('private', 'withheld')),
    CHECK (updated_at >= created_at),
    CHECK (
        (verification_status = 'verified' AND verified_at IS NOT NULL)
        OR (verification_status <> 'verified' AND verified_at IS NULL)
    ),
    CHECK (
        publication_status <> 'approved'
        OR (verification_status = 'verified' AND is_confidential = 0)
    )
) STRICT;

CREATE TABLE photos (
    id TEXT PRIMARY KEY NOT NULL CHECK (
        length(id) = 36 AND substr(id, 9, 1) = '-' AND substr(id, 14, 1) = '-'
        AND substr(id, 19, 1) = '-' AND substr(id, 24, 1) = '-'
        AND length(replace(id, '-', '')) = 32
        AND replace(id, '-', '') NOT GLOB '*[^0-9a-f]*'
    ),
    source_type TEXT NOT NULL CHECK (
        source_type IN ('open_data', 'field_observation', 'manual_entry')
    ),
    source_ref TEXT NOT NULL CHECK (length(trim(source_ref)) > 0),
    verification_status TEXT NOT NULL DEFAULT 'unverified'
        CHECK (verification_status IN ('unverified', 'verified', 'rejected')),
    verified_at TEXT CHECK (
        verified_at IS NULL OR
        strftime('%Y-%m-%dT%H:%M:%fZ', verified_at) IS verified_at
    ),
    publication_status TEXT NOT NULL DEFAULT 'private'
        CHECK (publication_status IN ('private', 'pending', 'approved', 'withheld')),
    is_confidential INTEGER NOT NULL DEFAULT 1 CHECK (is_confidential IN (0, 1)),
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
        CHECK (strftime('%Y-%m-%dT%H:%M:%fZ', created_at) IS created_at),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
        CHECK (strftime('%Y-%m-%dT%H:%M:%fZ', updated_at) IS updated_at),
    loading_location_id TEXT NOT NULL REFERENCES loading_locations(id) ON DELETE RESTRICT,
    storage_path TEXT NOT NULL CHECK (length(trim(storage_path)) > 0),
    captured_at TEXT CHECK (
        captured_at IS NULL OR strftime('%Y-%m-%dT%H:%M:%fZ', captured_at) IS captured_at
    ),
    caption TEXT,
    rights_status TEXT NOT NULL DEFAULT 'unknown'
        CHECK (rights_status IN ('unknown', 'granted', 'denied')),
    privacy_status TEXT NOT NULL DEFAULT 'unreviewed'
        CHECK (privacy_status IN ('unreviewed', 'sanitized')),
    public_path TEXT,
    CHECK (
        publication_status <> 'approved'
        OR (rights_status = 'granted' AND privacy_status = 'sanitized'
            AND public_path IS NOT NULL AND length(trim(public_path)) > 0)
    ),
    CHECK (updated_at >= created_at),
    CHECK (
        (verification_status = 'verified' AND verified_at IS NOT NULL)
        OR (verification_status <> 'verified' AND verified_at IS NULL)
    ),
    CHECK (
        publication_status <> 'approved'
        OR (verification_status = 'verified' AND is_confidential = 0)
    )
) STRICT;

CREATE INDEX idx_locations_building ON loading_locations(building_id);
CREATE INDEX idx_locations_type ON loading_locations(location_type);
CREATE INDEX idx_rules_location ON loading_rules(loading_location_id);
CREATE INDEX idx_observations_location_time ON observations(loading_location_id, observed_at);
CREATE INDEX idx_photos_location ON photos(loading_location_id);

CREATE INDEX idx_buildings_review
    ON buildings(publication_status, verification_status, is_confidential);

-- Application-managed timestamps are accepted; otherwise touch the row.
-- The time guard prevents recursion even if recursive_triggers is enabled.
CREATE TRIGGER trg_buildings_updated_at
AFTER UPDATE ON buildings
WHEN NEW.updated_at = OLD.updated_at
    AND NEW.updated_at <> strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
BEGIN
    UPDATE buildings SET updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
    WHERE id = NEW.id;
END;

CREATE INDEX idx_loading_locations_review
    ON loading_locations(publication_status, verification_status, is_confidential);

-- Application-managed timestamps are accepted; otherwise touch the row.
-- The time guard prevents recursion even if recursive_triggers is enabled.
CREATE TRIGGER trg_loading_locations_updated_at
AFTER UPDATE ON loading_locations
WHEN NEW.updated_at = OLD.updated_at
    AND NEW.updated_at <> strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
BEGIN
    UPDATE loading_locations SET updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
    WHERE id = NEW.id;
END;

CREATE INDEX idx_loading_rules_review
    ON loading_rules(publication_status, verification_status, is_confidential);

-- Application-managed timestamps are accepted; otherwise touch the row.
-- The time guard prevents recursion even if recursive_triggers is enabled.
CREATE TRIGGER trg_loading_rules_updated_at
AFTER UPDATE ON loading_rules
WHEN NEW.updated_at = OLD.updated_at
    AND NEW.updated_at <> strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
BEGIN
    UPDATE loading_rules SET updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
    WHERE id = NEW.id;
END;

CREATE INDEX idx_observations_review
    ON observations(publication_status, verification_status, is_confidential);

-- Application-managed timestamps are accepted; otherwise touch the row.
-- The time guard prevents recursion even if recursive_triggers is enabled.
CREATE TRIGGER trg_observations_updated_at
AFTER UPDATE ON observations
WHEN NEW.updated_at = OLD.updated_at
    AND NEW.updated_at <> strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
BEGIN
    UPDATE observations SET updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
    WHERE id = NEW.id;
END;

CREATE INDEX idx_photos_review
    ON photos(publication_status, verification_status, is_confidential);

-- Application-managed timestamps are accepted; otherwise touch the row.
-- The time guard prevents recursion even if recursive_triggers is enabled.
CREATE TRIGGER trg_photos_updated_at
AFTER UPDATE ON photos
WHEN NEW.updated_at = OLD.updated_at
    AND NEW.updated_at <> strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
BEGIN
    UPDATE photos SET updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
    WHERE id = NEW.id;
END;

-- Allowlisted candidates for a future exporter, not a complete export pipeline.
-- Source references, private instructions, evidence and storage paths are omitted.
CREATE VIEW public_buildings AS
SELECT id, name, address, verified_at, updated_at
FROM buildings
WHERE publication_status = 'approved'
    AND verification_status = 'verified' AND is_confidential = 0;

CREATE VIEW public_loading_locations AS
SELECT id, building_id, name, location_type, geometry_geojson, access_status,
    clearance_m, public_access_instructions, verified_at, updated_at
FROM loading_locations
WHERE publication_status = 'approved'
    AND verification_status = 'verified' AND is_confidential = 0
    AND (building_id IS NULL OR building_id IN (SELECT id FROM public_buildings));

CREATE VIEW public_loading_rules AS
SELECT id, loading_location_id, rule_type, effect, schedule_status,
    day_of_week, start_time, end_time, max_stay_minutes, vehicle_class,
    rule_text, verified_at, updated_at
FROM loading_rules
WHERE publication_status = 'approved'
    AND verification_status = 'verified' AND is_confidential = 0
    AND loading_location_id IN (SELECT id FROM public_loading_locations);

CREATE VIEW public_photos AS
SELECT id, loading_location_id, public_path, caption, verified_at, updated_at
FROM photos
WHERE publication_status = 'approved'
    AND verification_status = 'verified' AND is_confidential = 0
    AND rights_status = 'granted' AND privacy_status = 'sanitized'
    AND loading_location_id IN (SELECT id FROM public_loading_locations);

PRAGMA user_version = 1;
