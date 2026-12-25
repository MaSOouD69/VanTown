# Project task tracker

## LM-001 — Project initialization

Status: complete (implementation, local validation and delivery review).
Delivery: [PR #1](https://github.com/MaSOouD69/VanTown/pull/1) records the live merge state.
Branch: `task/lm-001-project-initialization`.
Base: existing `origin/main` initial commit; original MIT license preserved.

- [x] Inspect workspace, tools, Git and remote history.
- [x] Create the task branch and local Python virtual environment.
- [x] Pin approved direct dependencies and define ignore rules.
- [x] Create Bronze/Silver/Gold/private directory boundaries.
- [x] Write README, persistent AGENTS instructions and required project docs.
- [x] Implement the five-table normalized schema and public candidate views.
- [x] Implement repeatable database initialization and read-only validation.
- [x] Add synthetic database, privacy, CLI and geospatial environment tests.
- [x] Complete final tests, setup validation and diff review.
- [x] Commit and push the task branch.
- [x] Open PR, inspect CI and satisfy required review/merge gates.

Validation on Windows with Python 3.13.5 and SQLite 3.45.3:

- `python -m pytest -q`: **69 passed**; warnings treated as errors.
- `python -m scripts.init_db`: repeat initialization preserves the existing schema.
- `python -m scripts.validate_db`: passed; all five application tables contain zero rows.
- `python -m pip check`: no broken requirements.
- `git diff --check`: clean; staged-content review excludes local data and environments.
- Synthetic EPSG:4326 → EPSG:26910 → EPSG:4326 projection check passed in the suite.

GitHub repository: `MaSOouD69/VanTown` (private). CI is configured but remains
disabled by default for private repositories to avoid unapproved usage charges.
Local validation is the evidence for this task; hosted CI is not claimed as tested.
GitHub confirmed PR #1 is mergeable, with the workflow completed as **skipped**
under the private-repository cost guard. No status contexts or requested reviews
were present at delivery review; local checks passed. The implementation commit is
`d43d620`; this tracker is finalized by a documentation-only follow-up on the same
task branch. The PR is the authoritative record of its eventual merge commit.
The GitHub connector could not access this repository; delivery uses local Git
authentication and the GitHub API. No billing or visibility changes.

## LM-002 — Source inventory and study-area definition

Status: proposed; not authorized or started. Depends on LM-001.

Inventory official Vancouver sources, record licensing, geometry/CRS and coverage,
agree a downtown study area, and select one small candidate acquisition. Do not
build the frontend or bulk-download data in this task.

## Known limits and deferred decisions

- No real loading records, data ingestion, exporter, frontend or deployment.
- No automatic observation promotion, comprehensive audit trail, holiday/exception
  evaluator, live availability, study-area validation or source freshness checks.
- Public views require human evidence/privacy review; they do not verify licenses,
  public text, actual photo sanitization, asset existence, or accuracy.
- Direct dependencies are pinned; transitive versions are not fully locked.
- The working directory is synced; choose private-data storage before collection.
- Tile provider, source attribution format, downtown boundary and dataset selection
  remain decisions for their relevant tasks.
- Private GitHub CI is opt-in after confirming free usage; no billing changes.
