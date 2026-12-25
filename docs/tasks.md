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

The [source inventory](source_inventory.md) and study-area decision are
complete. Delivery is tracked in
[PR #2](https://github.com/MaSOouD69/VanTown/pull/2) on
`codex/lm-002-source-inventory`, based on `main` at `8c0e8b9` (LM-001).

- [x] Compare six City datasets, keys, geometry, CRS, update cadence,
  coverage limits and attribution. Check the public catalogue and VanMap.
- [x] Define the study area using the City's Downtown polygon, with a
  review rule for features on its edge. The West End is a separate area.
- [x] Specify how to sample five Downtown meter records labelled `LOADING ZONE`.
  No source files were acquired or location records created.
- [x] Verify one matching boundary and 24 distinct meter IDs with that label
  using aggregate queries. No direct inventory of loading-zone extents found.
- [x] Run local checks. All 69 tests passed, initialization left schema v1
  unchanged, and database validation and dependency checks passed. Local
  document links and section references resolved.
- [x] Review the documentation-only diff, check whitespace and inspect CI.
  The [GitHub Actions run](https://github.com/MaSOouD69/VanTown/actions/runs/51805744051)
  for `f6815d4` was skipped under the private repository cost guard.
- [x] Confirm the City's Downtown planning area alone as the study area.
  The first sample is specified above. Acquisition remains a separate task.

## LM-003 — Small Bronze acquisition

Proposed only. Separate approval is required before fetching the
[sample](source_inventory.md#first-sample-for-lm-003). Preserve the original
response, source identifiers, retrieval metadata, checksum and licence evidence.
The meter sample cannot establish confirmed locations or rules.

## Known limits and deferred decisions

- No real loading records, data ingestion, exporter, frontend or deployment.
- No automatic observation promotion, comprehensive audit trail, holiday/exception
  evaluator, live availability, study-area validation or source freshness checks.
- Public views require human evidence/privacy review; they do not verify licenses,
  public text, actual photo sanitization, asset existence, or accuracy.
- Direct dependencies are pinned; transitive versions are not fully locked.
- The working directory is synced; choose private-data storage before collection.
- The public attribution layout, tile provider and evidence for actual loading
  locations remain open. The source inventory records the City licence notice.
- Private GitHub CI is opt-in after confirming free usage; no billing changes.
