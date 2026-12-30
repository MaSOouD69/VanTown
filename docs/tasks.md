# Project task tracker

## LM-009 — Mobile field trial

**Owner confirmed the five-building trial and approved the merge.**
[PR #13](https://github.com/MaSOouD69/VanTown/pull/13) documents the workflow
tested on [v0.2.0](https://github.com/MaSOouD69/VanTown/releases/tag/v0.2.0)
(`8021b29`).

- [x] Prepare the [driver checklist and blank scorecard](field_trial.md).
  Define [privacy checks and correction review](data_collection.md#review-a-trial-correction).
  Keep photos, completed scorecards, backups and site details private.
- [x] Rehearse at 390 x 844 in an isolated browser directory with the same
  app files as production. Add one synthetic building and two doors, search
  by door, show the pin, edit one door, close and reopen the tab, and find
  the revised label alongside the unchanged door. Remove all synthetic pins.
  This exercise checks the UI only.
- [x] Pass 91 Python and 39 frontend tests, database and dependency checks,
  TypeScript, both builds and both package checks. No app or schema change.
- [x] The owner saved five buildings and their entrances on a phone,
  downloaded a backup and confirmed that all five restored successfully
  on a laptop. The owner reported no problems.

The trial confirms the phone-to-laptop workflow. First-attempt scores,
individual door accuracy and the outcome of any private review were not
reported. All pins remain unverified browser drafts.

## VC-003 — LoadMap v0.2.0

Branch `codex/vc-003-release-0-2-0` starts at `4ffeb8e`. The
[release record](https://github.com/MaSOouD69/VanTown/releases/tag/v0.2.0)
tracks the annotated tag, production Pages commit, checks and rollback steps.

- [x] The owner confirmed both features on a phone and approved v0.2.0
  with pin backup and restore (LM-012) and storage checks (LM-013).
- [x] Verify that the merged app passed 91 Python tests, 39 frontend tests
  and [both required checks](https://github.com/MaSOouD69/VanTown/actions/runs/52586750302).
- [x] Check rollback compatibility. The production files at Pages `1153335`
  match v0.1.0 at `e086a7a`. Both versions read the same browser drafts.
  Keep backup files for v0.2.0 or later. Follow the
  [rollback procedure](architecture.md#release-and-rollback) to preserve Preview.

Only remove task branches whose tips are included in `main`. Keep `main`,
`gh-pages`, release tags and any unmerged work.

## LM-013 — Browser storage reliability

Branch `codex/lm-013-browser-storage` starts at `23bf337`. The owner found
the buildings again. No data loss was confirmed. The
[PR #11 record](https://github.com/MaSOouD69/VanTown/pull/11)
tracks the source revision, checks and Preview deployment.

- [x] Identify the current directory, verify saves, protect unreadable drafts
  and keep readable pins available for backup if saving is blocked. Add an
  opt-in site persistence request and a local record of backup requests.
- [x] Pass 91 Python and 39 frontend tests, database and dependency checks,
  TypeScript, both builds and package validation. No draft format change.
- [x] In an isolated Preview build at phone width, save a synthetic building
  and two entrances in another tab. Confirm the older tab warns and blocks
  additions. Reload and verify the pins, close both tabs, reopen and confirm
  that the building and both entrances are still present.
- [x] The owner confirmed LM-013 worked on their phone in Preview with
  [source `df2d367`](https://github.com/MaSOouD69/VanTown/commit/df2d3670fd40bbb710c456fe9cd301e7d1a956f1)
  at [Pages `1153335`](https://github.com/MaSOouD69/VanTown/commit/1153335373028b38670c18da6141e384f516af52).
  PR #11 merged into `main` at `4ffeb8e` with the same source tree.

## LM-012 — Backup and restore

Branch `codex/lm-012-backup-restore` starts at `5c66b73`.
[PR #10](https://github.com/MaSOouD69/VanTown/pull/10) tracks the required
checks and merge into `main` at `23bf337`.

- [x] Add a manual JSON backup of all building and entrance pins and a
  review step that preserves local edits and adds missing pins by ID.
  Document [usage and privacy limits](../README.md#backup-and-restore).
- [x] Pass 91 Python and 31 frontend tests, database and dependency checks,
  TypeScript and both builds. Test a synthetic 20-building directory, file
  round trip, repeat restore, conflicts, malformed files and failed writes.
  Check the empty directory and backup dialog at a phone viewport.
- [x] Verify [Preview](https://masooud69.github.io/VanTown/preview/) built from
  [`c3f28d6`](https://github.com/MaSOouD69/VanTown/commit/c3f28d6ef22e07f49e8049f89aa8dc0ec604afcf)
  at [Pages `36e99a2`](https://github.com/MaSOouD69/VanTown/commit/36e99a20134464a8ab2768dd4f33735bd92dc6fe).
  All 14 served files matched. A synthetic QR import survived reload and
  the backup dialog showed one building and two entrances.
- [x] The owner confirmed backup and restore worked on their phone and
  approved merging LM-012.

## VC-002 — GitHub Flow with controlled releases

Branch `codex/vc-002-github-flow` starts at `719ec08`. The owner selected
[eight repository rules](../AGENTS.md#github-flow-with-controlled-releases).

- [x] Record task IDs, short-lived branches, tests, protected pull requests,
  Preview phone checks, owner release approval, versioned release notes and
  rollback instructions. Align the README and release guide.
- [x] Confirm that GitHub requires a current pull request, both validation jobs
  and resolved conversations on `main`. The owner confirms phone testing and
  authorizes production separately.
- [x] Pass 91 Python tests, 23 frontend tests, database and dependency checks,
  TypeScript, both builds and staging checks. No app or deployment changes.

The [pull request history](https://github.com/MaSOouD69/VanTown/pulls?q=is%3Apr+head%3Acodex%2Fvc-002-github-flow)
records review, CI and merge status.

## VC-001 — LoadMap v0.1.0

The [release record](https://github.com/MaSOouD69/VanTown/releases/tag/v0.1.0)
tracks the tagged source, production deployment and final validation.
Earlier branch and CI notes below describe their state at the time of each task.

- [x] Review and merge PRs #2 through #7 in dependency order. Confirm each
  merge produced the reviewed source tree. The combined baseline passed
  [GitHub checks](https://github.com/MaSOouD69/VanTown/actions/runs/52219605895).
- [x] Add Python and frontend checks for pull requests to `main` and pushes
  to `main`. Test the stable and preview builds and reject mixed packages.
  Local validation passed 91 Python and 23 frontend tests, TypeScript,
  dependency and database checks.
- [x] Publish the [preview](https://masooud69.github.io/VanTown/preview/)
  at [2bde6f5](https://github.com/MaSOouD69/VanTown/commit/2bde6f538da0aed04f75753d21430532fee712b8).
  Match all 14 served files. At phone width, confirm a synthetic building
  and two doors persist after reload, rescan without duplicates and stay
  out of the live directory. Remove the synthetic records.
- [x] Document the [release and rollback procedure](architecture.md#release-and-rollback).

The release requires a pull request, both passing checks and resolved
conversations on `main`. Browser data backup remains separate work.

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
  The first sample is specified above. LM-003 covers its acquisition.

## LM-003 — Small Bronze acquisition

Acquisition and local validation complete on `codex/lm-003-bronze-sample`.
[PR #3](https://github.com/MaSOouD69/VanTown/pull/3) targets the LM-002
branch at `c60f579` while PR #2 is open. Retarget to `main` after LM-002 lands.

- [x] Capture one [approved page](source_inventory.md#first-sample-for-lm-003)
  on 2026-12-25 at 15:35:25.300 UTC. The City source was modified 2026-12-21.
  The filter matched 24 distinct meter IDs. The first five rows each had
  34 fields, a distinct ID and a valid Point. No parking zone feature IDs
  were supplied for these rows.
- [x] Preserve the original 5,735-byte page, catalogue, licence and aggregate
  response with a [local manifest and offline verifier](../data/bronze/README.md).
  Git ignores the whole capture. The original records SHA-256 is
  `767f1bc791f099a2f80fce34ef20c5ea7593e605a5871649ea77b123c1523d3f`.
- [x] Verify the saved evidence offline and independently reproduce the
  records checksum. All 82 tests passed, including 13 synthetic acquisition
  checks. Repeat initialization, database validation and dependency checks
  passed. All five application tables remain empty.
- [x] Check the diff and Git exclusions. The PR contains code, synthetic
  tests and documentation only. No automatic CI ran because the workflow
  only triggers on pull requests targeting `main`. The
  [branch workflow history](https://github.com/MaSOouD69/VanTown/actions/workflows/ci.yml?query=branch%3Acodex%2Flm-003-bronze-sample)
  records manual runs separately.

## LM-004 — Silver transformation

On hold by owner request. Prioritize known Downtown buildings and entrances.
Public data work can resume separately after the team supplies its locations.

## LM-016 — Commercial buildings near lanes and loading evidence

**Offline map ready for review.** See the [method and field guide](building_inventory.md)
and [branch checks](https://github.com/MaSOouD69/VanTown/actions/workflows/ci.yml?query=branch%3Acodex%2Flm-016-commercial-buildings).
This branch starts at `170de40`. It reads the earlier City research files
locally, leaving both earlier branches and maps intact.

- [x] Preserve the December 30, 2026 UTC City sample with checksums, selected
  licence fields, property addresses and historical 2015 outlines.
- [x] Check all 254 mapped address points and licence counts and independently
  recalculate distances to lanes and meter posts. Of 31 addresses within 50 m
  of both features, 26 match 20 historical outline IDs. Shortlist one per ID.
- [x] Verify the standalone map file against the tested HTML. Exercise map
  and list selection, category and address filters, empty results, ticket
  context, grouped pins and a simulated 390 × 844 browser layout.
- [x] Pass 115 Python tests including 24 new synthetic cases, 39 frontend
  tests, database and dependency checks, TypeScript and both web packages.
  Verify previous research file hashes and keep all datasets out of Git.
- [ ] Owner review and merge decision. Building use, actual delivery
  entrances and loading permissions still need field verification.

No application changes, personal building access, imports or Pages deployment.

## LM-007 — First working map

Implemented on `codex/lm-007-driver-map`. [PR #4](https://github.com/MaSOouD69/VanTown/pull/4)
targets LM-003 at `fda152b`. Retarget to `main` after PR #3 lands.
The owner brought the map forward and requested manual entry. The first 20
buildings will be supplied later. There is no fixed record limit.

- [x] Open on Downtown Vancouver with OpenStreetMap attribution, zoom,
  reset, fit, missing-tile recovery and an empty directory.
- [x] Add and edit buildings, addresses, business names and distinct entrance
  pins with optional notes. Search saved places. Keep drafts in one browser
  with no automatic connection to Bronze, SQLite or public output.
- [x] Verify desktop and phone-width layouts using synthetic entries on a
  separate origin. Check placement, two entrances, search, dragging, editing,
  reload persistence and removal. Remove the test entries.
- [x] Pass four frontend tests, TypeScript and production build, 82 Python
  tests, repeat initialization, database validation and dependency checks.
- [x] Check the staged files and build for real records. The app ships
  without datasets. Frontend checks run locally. The Python workflow runs
  manually on this branch while the PR targets LM-003. See the
  [branch workflow history](https://github.com/MaSOouD69/VanTown/actions/workflows/ci.yml?query=branch%3Acodex%2Flm-007-driver-map).

The [map guide](../README.md#start-the-map) covers startup and storage limits.
Shared records and further collection remain deferred.

## LM-008 — Current position

The owner selected the GPS portion of LM-008. [PR #5](https://github.com/MaSOouD69/VanTown/pull/5)
on `codex/lm-008-current-position` targets LM-007 at `dd62fa6` while
[PR #4](https://github.com/MaSOouD69/VanTown/pull/4)
is open. Retarget to `main` after LM-007 lands.

- [x] Ask for location only after a tap. Show a live dot and estimated
  accuracy. Allow panning, re-centring, cancellation and stopping.
- [x] End updates when the page is hidden and keep the position separate
  from saved buildings and entrance drafts. Explain denied access,
  unavailable location, timeouts and insecure origins.
- [x] Check desktop and phone layouts with a simulated position in a separate
  local preview. Verify denial, retry, cancellation, the out-of-area pin
  guard and returning Downtown. No real position was requested.
- [x] Pass 17 frontend tests, TypeScript, production build, 82 Python tests,
  repeat initialization, database validation and dependency checks.

See [Show your position](../README.md#show-your-position). LM-010 adds
HTTPS for phone testing. Backup, routing and filters remain separate tasks.
The [branch workflow history](https://github.com/MaSOouD69/VanTown/actions/workflows/ci.yml?query=branch%3Acodex%2Flm-008-current-position)
records manual Python checks while the review targets LM-007.

## LM-010 — HTTPS phone pilot

The owner approved hosting for GPS testing. Source branch
`codex/lm-010-https-phone-test` builds on LM-008 at `9742ea6` while
[PR #5](https://github.com/MaSOouD69/VanTown/pull/5) is open.

- [x] Confirm public repository eligibility for free Pages and no previous
  site. Deploy [the pilot](https://masooud69.github.io/VanTown/) on
  [gh-pages at 3fb04f3](https://github.com/MaSOouD69/VanTown/commit/3fb04f3fa405065fdcbcad67dca231641a826172).
  No billing, visibility or default branch changes.
- [x] Check the eight staged files and [document rollback](architecture.md#release-and-rollback).
  No drafts, observations, datasets, database or simulated provider shipped.
- [x] Pass 17 frontend tests, TypeScript, production build, 89 Python tests,
  database checks and dependency validation. Confirm the Pages build SHA,
  HTTPS enforcement and byte-for-byte matches for all seven served files.
- [x] Check live tiles, visible attribution, empty directory and enabled
  Locate me control at 390 × 844. No actual device location requested.
- [x] Owner confirmed GPS works on their phone.
- [ ] Complete the wider accessibility review before expanding the pilot.

## LM-011 — Send to phone

The owner requested a QR code for one saved building and its entrance
pins. `codex/lm-011-send-to-phone` builds on LM-010 at `ba0ab58` while
[PR #6](https://github.com/MaSOouD69/VanTown/pull/6) is open.

- [x] Generate the QR locally and [explain the transfer](../README.md#send-to-phone).
  Leave out client fields, notes and device location. Require confirmation
  before saving. Preserve the original and existing phone edits.
- [x] Test malformed codes, duplicate scans, conflicting IDs, exact coordinates,
  Unicode and adding new entrances. All 23 frontend tests, TypeScript,
  production build, 89 Python tests, database and dependency checks passed.
- [x] Decode synthetic QR images at three sizes, including a 12-entrance
  transfer in four parts. Verify review, save, two entrance pins and rescan
  in an isolated browser with synthetic records. Remove the test drafts.
- [x] Deploy [the app update](https://github.com/MaSOouD69/VanTown/commit/b426caff1976abb03f2582ce90647f9cfb1fb57f)
  and match all seven served files to the reviewed build. Check HTTPS,
  review and cancellation at 390 × 844 on the live site. No records shipped.
- [x] The owner confirmed a physical scan displayed the building and entrance.
- [ ] Reopen the phone browser to check persistence on the physical device.

The [branch workflow history](https://github.com/MaSOouD69/VanTown/actions/workflows/ci.yml?query=branch%3Acodex%2Flm-011-send-to-phone)
records the Python checks. Backup and automatic sync remain separate work.

## Known limits and deferred decisions

- No verified loading records, database import, exporter or shared directory.
- No automatic observation promotion, comprehensive audit trail, holiday/exception
  evaluator, live availability, study-area validation or source freshness checks.
- Public views require human evidence/privacy review; they do not verify licenses,
  public text, actual photo sanitization, asset existence, or accuracy.
- Direct dependencies are pinned; transitive versions are not fully locked.
- The working directory is synced; choose private-data storage before collection.
- Before wider use, review tile capacity, public attribution and evidence for
  actual loading locations. The source inventory records the City licence notice.
- Private GitHub CI is opt-in after confirming free usage; no billing changes.
