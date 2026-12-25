# Incremental roadmap

LM-001 established the foundation. LM-002 defined the
[sources and study area](source_inventory.md). LM-003 captured the first
[Bronze sample](../data/bronze/README.md). LM-004 and later tasks require
separate approval before implementation.

| Phase | Task | Acceptance boundary |
| --- | --- | --- |
| 1: foundation | LM-001 Project initialization | Reproducible Python environment, documented schema, initialization/validation, passing database tests, Git workflow |
| 2: data | LM-002 Source inventory and study-area definition | Document candidate official datasets, license/attribution, CRS, identifiers, update cadence, coverage; agree downtown boundary and one initial source; no bulk ingestion |
| 2: data | LM-003 Small Bronze acquisition | One approved small source/sample, acquisition metadata, checksum, licensing evidence; original data preserved |
| 2: data | LM-004 Silver transformation | Tested mapping, units/null handling, CRS transformation, validation and quarantine report |
| 2: data | LM-005 Reviewed database integration | Repeatable ID/deduplication policy, conflict review, transactional import without overwriting verified facts |
| 2: data | LM-006 Gold export contract | Tested allowlists, parent gates, attribution, staleness, unknown values and approved GeoJSON/JSON output |
| 3: map | LM-007 Static map foundation | React/TypeScript/Vite, Leaflet, reviewed tile provider/attribution, mobile layout, honest empty/error states |
| 3: map | LM-008 Search, filters and GPS | Loading-type/status filters, search, explicit location permission, usable GPS failure states; Vitest checks |
| 4: field validation | LM-009 Mobile collection workflow | Small private field trial, photo/privacy review, documented corrections and review process |
| 4: release | LM-010 Accessibility, testing and Pages deployment | Mobile/accessibility checks, documented release and rollback, approved static public artifacts, verified free hosting eligibility |
| 5: future | Unscheduled | Community contributions, backend/auth, PostgreSQL/PostGIS/Supabase, intelligent logistics only after demonstrated need and architectural approval |

Every task includes documentation, relevant tests, a dedicated branch,
Conventional Commit, PR and validation before merge. No provider, paid service,
or future migration is approved merely by appearing in this roadmap.
