# LoadMap Vancouver development instructions

## Scope and priorities

- Execute only the task the user has approved. A roadmap entry is not authorization
  to implement it. LM-001 initializes the project; frontend and data collection are
  later tasks.
- Prefer accurate, traceable data and small, testable changes over feature count.
- Keep the architecture simple and target zero initial and monthly infrastructure
  costs. Ask before major architectural changes or paid services.
- Approved stack: React, TypeScript, Vite, Leaflet/React Leaflet; Python, Pandas,
  GeoPandas, Shapely; SQLite; GeoJSON/JSON/CSV; GitHub Pages and GitHub Actions;
  Pytest and eventually Vitest.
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

## Per-task workflow

1. Inspect workspace instructions, `git status --short --branch`, and remote state.
2. Create a dedicated task/feature branch from the intended base; preserve user work.
3. Implement only the approved scope and update `docs/tasks.md` and relevant docs.
4. Run relevant tests and validations. For this foundation, from the repository root:

   ```powershell
   .\.venv\Scripts\python.exe -m pytest -q
   .\.venv\Scripts\python.exe -m scripts.init_db
   .\.venv\Scripts\python.exe -m scripts.validate_db
   .\.venv\Scripts\python.exe -m pip check
   git diff --check
   ```

   On POSIX use `.venv/bin/python`. The tested Python baseline is 3.13.

5. Review the complete diff and staged file list, including publication/privacy risks.
6. Commit with a Conventional Commit message including the task ID where useful.
7. Push when remote/authentication are available, open a PR, and inspect CI.
8. Merge only after successful validation and required approvals. Respect protected
   branches. Do not bypass required checks or reviews. Report blockers accurately.
9. Record results and remaining work in the tracker. Do not mark future tasks done.

Never force-push, overwrite existing user changes, or run destructive Git commands
without explicit user approval. Do not enable paid services or change billing to
make a check pass. Private-repository CI requires confirmed free usage before its
opt-in variable is enabled.
