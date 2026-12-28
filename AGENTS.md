# LoadMap Vancouver development instructions

## Scope and priorities

- Execute only the task the user has approved. A roadmap entry does not authorize
  implementation or publication.
- Prefer accurate, traceable data and small, testable changes over feature count.
- Keep the architecture simple and target zero initial and monthly infrastructure
  costs. Ask before major architectural changes or paid services.
- Approved stack: React, TypeScript, Vite, Leaflet/React Leaflet; Python, Pandas,
  GeoPandas, Shapely; SQLite; GeoJSON/JSON/CSV; GitHub Pages and GitHub Actions;
  Pytest and Vitest.
- No backend server, authentication, AI features, or paid APIs in the initial MVP.
  PostgreSQL/PostGIS/Supabase are future options, not current dependencies.

## Data rules

- Never invent real loading-zone records, access rights, measurements, photographs,
  or operating hours. Clearly label synthetic tests and keep them in temporary DBs.
- Preserve raw Bronze files. Standardize and validate Silver data before review.
  Gold is reserved for approved public records.
- Exchange geometry in EPSG:4326, longitude then latitude. Use EPSG:26910 for local
  distances. Dock entrances are Points; preserve street LineStrings where supplied.
- Unknown restrictions, hours, vehicle eligibility, or clearance are not permission.
  NULL measurements are unknown, never zero or unlimited.
- Keep observations separate from canonical records. No automatic observation
  promotion or overwrite of verified records. Require a deliberate evidence review.
- Every record needs provenance. Verification and publication are separate steps.
- Public outputs must use an explicit field allowlist and reviewed, approved,
  nonconfidential records; their linked parents must be eligible too.
- Never export raw observations, private instructions, source evidence paths,
  original photographs, or the SQLite database. Sanitize public text and photo
  metadata, confirm rights, and validate before any future export.
- Never commit credentials, personal information, private observations,
  unauthorized photos, virtual environments, datasets, or generated databases.
  Preserve the existing LICENSE. Do not force-add ignored data.

## Engineering

- Read `docs/architecture.md` and `docs/data_dictionary.md` before schema changes.
- Enable SQLite foreign keys on every connection and use bound SQL parameters.
- Use the connection helper, explicit transactions, and schema version checks.
  Initialization must remain idempotent and must not repair or migrate silently.
- Use UUID identifiers, UTC timestamps, explicit unknown states, constraints,
  and restrictive foreign-key deletion. Human rule schedules use America/Vancouver.
- Pin new direct dependencies and justify their need. No ORM or extra service
  without an approved task. Update documentation with behavior changes.
- Test material database, privacy, and geospatial behavior. Avoid tests that only
  repeat implementation details. Do not access real services from unit tests.

## GitHub Flow with controlled releases

Apply these rules to every approved change in this repository, including fixes.

1. **One task, one branch.** Read the workspace instructions and
   [tracker](docs/tasks.md). Check `git status --short --branch` and the remote.
   Preserve user work. Use a unique ID and a short-lived branch from `origin/main`,
   named `codex/<lowercase-id>-<description>`. Resume that branch for follow-ups
   to the same task. Include the ID in the tracker, commits and pull request.
2. **Keep development off main.** Never edit, commit or push directly to `main`.
   Update documentation with the change. Review the full diff and staged paths
   for privacy and publication risks. Use Conventional Commits, push the branch
   and open a pull request targeting `main` when remote access is available.
3. **Test the change.** Add or update relevant automated tests for every
   feature and regression tests for fixes. Exercise failure cases and existing
   behavior that could break. Run the applicable local checks below.
4. **Require passing GitHub checks.** Keep the branch current with `main`.
   Verify **Python validation** and **Frontend validation** passed on the latest
   revision. A skipped or pending check does not count. Resolve review threads,
   satisfy required approvals and complete rule 5 when applicable before merging.
   Never bypass protection. Check the merged commit on `main` too.
5. **Test user-facing changes in [Preview](https://masooud69.github.io/VanTown/preview/).**
   Follow the [deployment procedure](docs/architecture.md#release-and-rollback).
   Update only `preview/` on `gh-pages`. Verify the Preview badge, use synthetic
   data, and give the owner the link and a short phone checklist. Record the
   tested revision and results. Wait for the owner's phone test confirmation
   before merging. Retest affected behavior after changes. Documentation-only
   work needs no Preview deployment.
6. **Get owner approval for production.** A merge leaves the live map unchanged.
   Before tagging or publishing, confirm the owner explicitly approved the
   release version and scope. Honor approval already given for that release.
   A passing phone test alone does not authorize publication.
7. **Version every release.** Use an annotated `vMAJOR.MINOR.PATCH` tag on
   the approved, passing `main` commit. Never move a published tag. Build from
   that tag and use GitHub Releases as the changelog. Record changes, known
   limits, validation, the source tag and the production Pages commit.
8. **Document rollback for every release.** Before publishing, identify the
   last working version and Pages commit and check draft compatibility. Include
   the rollback target, [revert steps](docs/architecture.md#release-and-rollback)
   and verification in the release notes. Preserve `preview/` when updating
   production. Verify both sites after deployment or rollback. Git cannot
   recover browser drafts.

Record results, blockers and remaining work in the tracker. Keep pending
approvals and future tasks open. Never include private test data in reports.

### Local validation

Run the following from the repository root with Python 3.13. On POSIX use
`.venv/bin/python`.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m scripts.init_db
.\.venv\Scripts\python.exe -m scripts.validate_db
.\.venv\Scripts\python.exe -m pip check
git diff --check
git diff --cached --check
```

For app or release changes, run `npm ci --ignore-scripts` in a clean
`frontend/` checkout, then `npm run check` for Vitest, TypeScript and both
builds. From the repository root, use the project interpreter to run
`-m scripts.prepare_pages` and `-m scripts.prepare_pages --preview` to
validate both packages without publishing.

Never force-push, overwrite existing user changes, or run destructive Git commands
without explicit user approval. Do not enable paid services or change billing to
make a check pass. Private-repository CI requires confirmed free usage before its
opt-in variable is enabled.
