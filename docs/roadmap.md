# Incremental roadmap

LM-001 established the foundation. LM-002 defined the
[sources and study area](source_inventory.md). LM-003 captured the first
[Bronze sample](../data/bronze/README.md). The owner prioritized the working
map (LM-007) next. Start with the team's 20 Downtown buildings and manually
pin their entrances. The list can grow. LM-004 through LM-006 are on hold.
The owner then selected foreground device location, an HTTPS phone pilot,
QR transfer for one building and manual backup of the full set of pins.
In LM-009, the owner saved five buildings on a phone using v0.2.0 and
successfully restored all five on a laptop.
Bulk data gathering, filters, shared records and wider rollout remain deferred.

| Phase | Task | Acceptance boundary |
| --- | --- | --- |
| 1: foundation | LM-001 Project initialization | Reproducible Python environment, documented schema, initialization/validation, passing database tests, Git workflow |
| 2: data | LM-002 Source inventory and study-area definition | Document candidate official datasets, license/attribution, CRS, identifiers, update cadence, coverage; agree downtown boundary and one initial source; no bulk ingestion |
| 2: data | LM-003 Small Bronze acquisition | One approved small source/sample, acquisition metadata, checksum, licensing evidence; original data preserved |
| 2: data | LM-004 Silver transformation | Tested mapping, units/null handling, CRS transformation, validation and quarantine report |
| 2: data | LM-005 Reviewed database integration | Repeatable ID/deduplication policy, conflict review, transactional import without overwriting verified facts |
| 2: data | LM-006 Gold export contract | Tested allowlists, parent gates, attribution, staleness, unknown values and approved GeoJSON/JSON output |
| 3: map | LM-007 First working map | React/TypeScript/Vite, Leaflet, mobile layout, manual building and entrance pins, local search, browser storage, attribution and error handling |
| 3: map | LM-008 Filters and GPS | Opt-in live position, accuracy, stop and recovery controls. Loading-type and status filters remain deferred |
| 4: field validation | [LM-009 Mobile collection workflow](field_trial.md) | Private trial at 3 to 5 Downtown buildings. Check search, door accuracy and reopening. Review privacy, corrections and driver feedback |
| 4: release | LM-010 Accessibility, testing and Pages deployment | HTTPS pilot deployed with an empty directory and documented rollback. Owner confirmed phone GPS. Full accessibility review remains open |
| 4: field validation | LM-011 Send to phone | Copy one building and its entrance pins by QR with confirmation. Keep clients and driver notes on the original device. No automatic sync |
| 4: field validation | LM-012 Backup and restore | Download all building and entrance pins in one file. Review before adding missing pins. Preserve edits, exclude clients, notes and GPS, and test on a phone in Preview |
| 4: field validation | LM-013 Browser storage reliability | Identify the current directory, warn about blocked or stale storage, verify saves, show backup request time and test reopening the map |
| 5: future | Unscheduled | Community contributions, backend/auth, PostgreSQL/PostGIS/Supabase, intelligent logistics only after demonstrated need and architectural approval |

Every task includes documentation, relevant tests, a dedicated branch,
Conventional Commit, PR and validation before merge. No provider, paid service,
or future migration is approved merely by appearing in this roadmap.

## Offline field research

[LM-015 Downtown lanes](lane_inventory.md) maps the City's interior lane
segments, holds ambiguous boundary cases and supports comparison with local
LM-014 evidence. Scope ends at an offline field checklist. Building matching,
access verification and integration with the live demo remain separate work.
