# Architecture and decisions

The foundation and a single local Bronze acquisition are implemented.
Subsequent phases require separate approval.

## System boundary

```mermaid
flowchart LR
    A[Open data and field evidence] --> B[Bronze: original sources]
    B --> C[Python validation and standardization]
    C --> D[Silver: normalized SQLite]
    D --> E[Human verification and publication review]
    E --> F[Gold: approved GeoJSON and JSON]
    F --> G[Static React / Leaflet map on GitHub Pages]
```

LM-001 implements the directory boundaries, SQLite schema, initialization,
validation, tests, and documentation. LM-003 adds a [single sample capture
and offline verification](../data/bronze/README.md). It has no database
writes. Transformation, review tooling, exports and the map remain planned.

## ADR-001: static first, no application server

Use a local Python pipeline and SQLite as the working store. Only approved static
files will reach the browser. No backend, accounts, API server, AI, or paid service
is introduced. This reduces operational cost and keeps evidence review central.
It does not support real-time shared editing; revisit when that need is demonstrated.

## ADR-002: simple normalized SQLite and explicit schema version

Five STRICT domain tables model buildings, loading locations, rules, observations,
and photos. Relationships are one-to-many with UUID text keys, indexed foreign
keys, and `ON DELETE RESTRICT`. SQLite's built-in JSON functions store portable
GeoJSON geometry without SpatiaLite or an ORM. `PRAGMA user_version=1` identifies
the schema. SQLite 3.38+ is the supported floor for STRICT tables and JSON support.

Initialization uses one explicit transaction and only accepts an empty database or
an exact existing v1 schema. Unknown versions, missing objects, and schema drift
require a future explicit migration; no destructive reset command is supplied.
The validator checks schema objects, integrity, relations, geometry, and timestamps.
It never changes data. Every project connection enables foreign keys.

See [SQLite STRICT tables](https://www.sqlite.org/stricttables.html),
[foreign-key enforcement](https://www.sqlite.org/foreignkeys.html), and
[JSON functions](https://www.sqlite.org/json1.html).

## ADR-003: geometry and measurement

Store only 2D Point or LineString GeoJSON geometry objects in EPSG:4326, ordered
`[longitude, latitude]`. GeoJSON objects must contain only `type` and `coordinates`;
embedded attributes or arbitrary CRS members are rejected by validation.
Private dock entrances must be Points. Street zones use LineStrings where the
source supplies their extent; a sourced Point can be retained when extent is
unknown, with that limitation recorded in provenance. Never invent an extent.

Use GeoPandas to transform into EPSG:26910 for local lengths, proximity, or buffers.
Never measure metres directly from degree coordinates. Full shape validation uses
Shapely; range, finiteness, dimensionality, and zero-length lines are also checked.
The [LM-002 study area](source_inventory.md#downtown-study-area) defines the
reference polygon and handling of boundary cases. The spatial filter and
positional-accuracy checks remain future work.

## ADR-004: evidence and unknown values

Locations contain canonical facts; observations contain independent evidence.
Writing observations never updates locations or rules. There is no automated
promotion path. A future review operation must deliberately reconcile conflicting
evidence, preserve history, and require a new verification/publication decision.

Access defaults to `unknown`, rule effect defaults to `unknown`, schedule defaults
to `unknown`, and numeric limits default to NULL. Absence of a rule is not approval.
`permitted` or `allowed` describes reviewed source evidence and is not a live
parking authorization. LM-001 does not compute whether parking is legal now.

Rules contain one day/time interval per row, in America/Vancouver civil time.
Monday=0 through Sunday=6. `always` is explicitly asserted from evidence, not
inferred from missing hours. Split overnight intervals at midnight into separate
day rows. `24:00` is allowed only as an end boundary. Holiday and exception
semantics are deferred; retain the source wording and avoid a misleading simplified
interpretation until those semantics are implemented.

## ADR-005: verification and publication are independent

New records are unverified, private, and confidential. `verified` requires a UTC
verification timestamp. `approved` also requires verified and nonconfidential
status. The four `public_*` views explicitly select candidate fields and require
eligible parents. Withdrawing a building or location hides dependent candidates.

Observations are always internal. Public photo candidates additionally require
confirmed rights, a sanitized status, and a separate public asset path. Original
storage paths, source references, private access instructions, and raw evidence
are absent from all public views. Source references are internal because they may
point to private evidence; a future exporter needs a separately reviewed public
attribution mechanism before publishing licensed datasets.

These views are a **publication contract**, not an exporter or a security boundary.
SQLite owners can edit the database directly. SQL checks enforce structural gates;
human review must establish truth, disclosure permission, safe public text, actual
photo sanitization, and applicable license terms. Changing a reviewed fact requires
explicit re-review; there is no review UI or comprehensive audit history yet.
Future exports must run validation first, use explicit allowlisted fields, carry
unknown states, check attribution and staleness, and never dump raw tables.

## ADR-006: local privacy and repository boundary

Only code, documentation, schema, and synthetic tests are tracked. Every data-layer
directory ignores all files except its README. Runtime databases, CSV/GeoJSON,
original photos, and credentials remain out of Git. No public asset/export path is
enabled in LM-001. A later approved task will define that boundary explicitly.
Local storage is not encrypted by this application. Synced folders can synchronize
ignored files, so choose storage and backup practices before collecting private data.

## ADR-007: limited dependencies and cost controls

Use Python 3.13, the standard-library SQLite/JSON/UUID/CLI tools, and the approved
Pandas/GeoPandas/Shapely/Pytest dependencies. Direct versions are pinned; complete
transitive locking is deferred. Tests are offline and use temporary synthetic data.
CI has one Ubuntu job, read-only repository permissions, a ten-minute limit, no
uploaded artifacts, and no dependency cache. Private CI is opt-in after checking
free usage. No hosting, billing, or repository visibility settings are changed.

The future frontend uses React/TypeScript/Vite, Leaflet/React Leaflet, and an
OpenStreetMap-compatible provider. Provider terms, attribution, usage limits, and
GitHub Pages availability must be checked before deployment; no provider is chosen
or tile request made now. PostgreSQL/PostGIS/Supabase remain migration options.
