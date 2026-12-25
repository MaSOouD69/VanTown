# Data dictionary: schema v1

The authoritative DDL is [`loadmap/schema.sql`](../loadmap/schema.sql). All five
tables are STRICT. Required fields are NOT NULL unless otherwise stated. Empty
strings are rejected for identifiers, references, names/addresses where specified.
Use parameterized writes through `loadmap.db.connect_database`; no ingestion or
CRUD interface is implemented yet.

## Shared fields on all tables

| Field | SQLite type | Meaning / constraint |
| --- | --- | --- |
| `id` | TEXT PK | Canonical lowercase hyphenated UUID; generate with `uuid.uuid4()`; never an address-derived ID |
| `source_type` | TEXT | `open_data`, `field_observation`, `manual_entry` |
| `source_ref` | TEXT | Required internal source record/evidence reference, not automatically public; include enough context to find the origin |
| `verification_status` | TEXT | `unverified` (default), `verified`, `rejected` |
| `verified_at` | TEXT, nullable | Required exactly when status is `verified`; NULL otherwise |
| `publication_status` | TEXT | `private` (default), `pending`, `approved`, `withheld`; observations only permit private/withheld |
| `is_confidential` | INTEGER | Boolean 0/1; default 1; approval requires 0 |
| `created_at` | TEXT | UTC creation timestamp; defaults to now |
| `updated_at` | TEXT | UTC last-write timestamp; defaults to now and touched by update trigger unless explicitly changed; must be >= created_at |

Timestamp format is `YYYY-MM-DDTHH:MM:SS.sssZ` with exactly three fractional
digits. Python validation checks actual calendar dates as well as format.
Verification is an evidence decision, publication a disclosure decision. Approved
rows require verified status and nonconfidential content. Review dates and IDs alone
do not establish factual accuracy. Source references stay out of public views.

## `buildings`

| Field | Type | Meaning |
| --- | --- | --- |
| `name` | TEXT, nullable | Known building name; NULL if unknown |
| `address` | TEXT | Nonempty sourced street address; do not fabricate missing addresses |

A building may have many loading locations. Geometry belongs to its loading
entrances/locations in v1, not an assumed building centroid. Locations need not
have a building until a reliable association is known.

## `loading_locations`

| Field | Type | Meaning |
| --- | --- | --- |
| `building_id` | TEXT FK, nullable | `buildings.id`; deletion restricted |
| `name` | TEXT | Nonempty sourced/descriptive location label |
| `location_type` | TEXT | `public_loading_zone`, `commercial_loading_zone`, `private_loading_dock`, `commercial_loading_lane`, `alternative_parking` |
| `geometry_geojson` | TEXT | Required JSON geometry, EPSG:4326, exactly 2D Point or LineString; dock entrances must be Points |
| `access_status` | TEXT | `unknown` (default), `permitted`, `restricted`, `prohibited`; never a live availability decision |
| `clearance_m` | REAL, nullable | Positive finite clearance in metres; NULL means unknown, not unlimited |
| `public_access_instructions` | TEXT, nullable | Human-reviewed instructions intended for public use; row approval still required |
| `private_access_instructions` | TEXT, nullable | Internal instructions; always omitted from public candidates; never store passwords or access codes |

Coordinate order is longitude then latitude. SQL validates JSON and geometry type;
the Python validator enforces shape, coordinate bounds, dimensions, and validity.
No stored CRS column is needed because EPSG:4326 is an invariant of this schema.

## `loading_rules`

| Field | Type | Meaning |
| --- | --- | --- |
| `loading_location_id` | TEXT FK | Required `loading_locations.id`; deletion restricted |
| `rule_type` | TEXT | `loading`, `parking`, `stopping`, `access`, `vehicle_restriction`, `max_stay` |
| `effect` | TEXT | `unknown` (default), `allowed`, `prohibited`, `conditional` |
| `schedule_status` | TEXT | `unknown` (default), `always`, `scheduled` |
| `day_of_week` | INTEGER, nullable | Monday=0 ... Sunday=6; required for scheduled intervals only |
| `start_time` | TEXT, nullable | `HH:MM`, inclusive start, 00:00–23:59; scheduled only |
| `end_time` | TEXT, nullable | `HH:MM`, exclusive end, up to 24:00; scheduled only; greater than start |
| `max_stay_minutes` | INTEGER, nullable | Positive limit; NULL means unknown/not specified, not unlimited |
| `vehicle_class` | TEXT, nullable | Sourced vehicle qualification wording; NULL does not mean every vehicle qualifies |
| `rule_text` | TEXT, nullable | Source wording/context; disclose only after review |

`unknown` and `always` require NULL day/start/end; missing times never imply
`always`. Scheduled rules require all three fields. Represent each day/interval as
a separate row; split overnight windows into two day rows. All civil schedules
use America/Vancouver. Exceptions and conflicting rules require manual review;
there is no automatic current-permission evaluator in v1.

## `observations`

| Field | Type | Meaning |
| --- | --- | --- |
| `loading_location_id` | TEXT FK | Required location, deletion restricted |
| `observed_at` | TEXT | Required UTC time of the actual observation, separate from entry time |
| `observation_type` | TEXT | `signage`, `access`, `clearance`, `condition`, `correction` |
| `notes` | TEXT | Nonempty internal evidence text; never published |

Multiple observations can conflict. None are automatically promoted into locations
or rules. Verified observations remain internal. New evidence should normally be
added as another row; immutable audit logging and a promotion workflow are future
work, so the database does not prohibit edits to evidence.

## `photos`

| Field | Type | Meaning |
| --- | --- | --- |
| `loading_location_id` | TEXT FK | Required location, deletion restricted |
| `storage_path` | TEXT | Required reference to private original; no binary blobs or automatic downloads |
| `captured_at` | TEXT, nullable | UTC capture time, NULL if unknown |
| `caption` | TEXT, nullable | Descriptive text; public only after row review |
| `rights_status` | TEXT | `unknown` (default), `granted`, `denied` |
| `privacy_status` | TEXT | `unreviewed` (default), `sanitized` |
| `public_path` | TEXT, nullable | Separate sanitized asset reference; validator accepts `photos/<letters-digits-underscores-hyphens>.<jpg|jpeg|png|webp>` |

Approval requires rights granted, sanitized status, and a public path in addition
to the common gates. LM-001 does not sanitize photos, verify file existence, or
publish assets; status flags must be supported by a human review.

## Indexes, candidate views, and validation limits

Foreign keys are indexed: building→locations and location→rules/observations/photos.
Locations have a type index; observations have a location/time index. Each table
has a publication/verification/confidentiality index. No spatial index is needed
for the empty initial dataset; revisit after measuring real query requirements.

`public_buildings`, `public_loading_locations`, `public_loading_rules`, and
`public_photos` select explicit public fields and apply review gates. Child
candidates require public parent eligibility. There is no public observations view.
The view definitions in the schema are the exact field allowlists.

The validator detects structural/domain errors, not whether a source is true,
current, inside downtown, licensed for redistribution, or actually safe to disclose.
Those are collection and review obligations. A future exporter must add attribution,
staleness, study-area, and output-schema checks before publishing any data.
