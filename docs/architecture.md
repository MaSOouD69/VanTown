# Architecture and decisions

The first map supports manual drafts in one browser. The City data pipeline
is separate. LM-014 adds an offline review before any database import.

## System boundary

```mermaid
flowchart LR
    A[Open data and field evidence] --> B[Bronze: original sources]
    B --> C[Python validation and standardization]
    C --> H[Local field review only]
    C --> D[Silver: normalized SQLite]
    D --> E[Human verification and publication review]
    E --> F[Gold: approved GeoJSON and JSON]
    F --> G[Static React / Leaflet map on GitHub Pages]
```

LM-001 implements the directory boundaries, SQLite schema, initialization,
validation, tests, and documentation. LM-003 adds a [single sample capture
and offline verification](../data/bronze/README.md). It has no database
writes. The [LM-014 review](loading_inventory.md) also stops before SQLite.
Its local HTML includes the existing Leaflet library and selected City fields.
There is no link to browser drafts, the app build or the publication pipeline.
Canonical imports and public exports remain planned.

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
reference polygon and handling of boundary cases. LM-014 checks it for the
local inventory. Database-wide study-area and accuracy checks remain future work.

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
free usage. The Python workflow does not publish the map or change billing.

## ADR-008 — Browser-local map

LM-007 uses React and React DOM for the directory and editors, Leaflet and
React Leaflet for map interactions, TypeScript and the React/Leaflet types
for field and coordinate checks, Vite with its React plugin for local serving
and static builds, and Vitest for offline tests. Direct versions are pinned
in `frontend/package.json` with a lockfile. The Vite root is limited to
`frontend/` and the server listens on loopback at a fixed port.

The directory uses one versioned localStorage key under the current origin.
Each manually placed draft has a UUID, UTC creation and update times, manual
provenance and its own EPSG:4326 Point. A building pin is a navigation reference.
An entrance requires independent placement. Drafts stay unverified and separate
from SQLite and public data. An explicit QR scan can copy one building between
browsers (ADR-011). A manual backup can copy the directory's pins (ADR-012).
There is no automatic sync. The UI refuses to overwrite
unreadable drafts or a changed snapshot from another tab. Use one editing
tab at a time. The app provides no encryption or automatic recovery.

For local interactive use, the browser requests visible raster tiles from
`https://tile.openstreetmap.org/{z}/{x}/{y}.png` with normal caching and an
origin referrer. No bulk downloads, prefetch, geocoding or offline tile store.
Tile requests disclose the viewed map area to the provider. Attribution links
to [OpenStreetMap contributors](https://www.openstreetmap.org/copyright).
The service is best effort. Review the [tile policy](https://operations.osmfoundation.org/policies/tiles/)
and expected traffic before any wider rollout. The initial view is centred
on Downtown. The viewport is not a study-area validation check.

## ADR-009 — Foreground device location

LM-008 uses the browser's [Geolocation API](https://developer.mozilla.org/en-US/docs/Web/API/Geolocation/watchPosition)
on a secure origin. The map requests high accuracy only after an explicit tap.
One watch supplies fresh readings with a 15-second acquisition timeout.
The device chooses the provider. Browser and OS permission still apply.
Only the latest longitude-first Point and reported accuracy in metres reach
the map. The first reading centres the camera. Subsequent readings move the
dot, allowing the driver to inspect another part of the map.

Stopping, hiding or leaving the page, a location error, or component removal
ends the watch. Late readings are ignored. Location updates never write to
the directory, URL, logs or database. Centring can disclose the viewed area
through normal tile requests. The camera may leave the Vancouver viewport
to show an approaching driver. Manual pins stay within the original map
bounds, which do not define the City's Downtown planning area.

## ADR-010 — HTTPS phone pilot

[LoadMap](https://masooud69.github.io/VanTown/) runs on the public repository's
[GitHub Pages branch](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site).
GitHub serves the root of `gh-pages` with HTTPS enforced. The branch has
separate history. Pushing a feature branch or merging to `main` does not
deploy anything. The page asks search engines to skip indexing. Anyone
with the link can open it. Browser storage belongs to the site's origin
and is separate from localhost. Do not store confidential information.

The [preview](https://masooud69.github.io/VanTown/preview/) uses the same
public origin and a separate path. Its build displays a Preview badge, stores
drafts under `loadmap.vancouver.preview.drafts.v1` and generates QR links to
the preview. The stable key remains `loadmap.vancouver.drafts.v1`. This
separates normal use only. Scripts on the origin can access both keys and
clearing site data can erase both. Deploy only reviewed code. Use synthetic
test pins and never place private data in the repository or Pages packages.

### Release and rollback

1. Follow [GitHub Flow](../AGENTS.md#github-flow-with-controlled-releases)
   on a short-lived task branch from current `main`. Review the changes,
   run the checks in [AGENTS.md](../AGENTS.md) and open a pull request to
   `main`. In a clean checkout of the candidate, run `npm ci --ignore-scripts`
   then `npm run check` in `frontend/`. This builds `dist` and `dist-preview`.
2. From the repository root, use Python 3.13 to run
   `python -m scripts.prepare_pages --preview`. Inspect the new temporary
   directory. Each site has one entry page, one JS bundle, one stylesheet,
   two SVGs and two licence files. The stable root also has an empty
   `.nojekyll` marker. The staging checks cover file selection, artwork,
   storage keys and QR destinations. Check the contents for unintended
   records, test providers and secrets separately.
3. For an approved preview update, start a separate checkout of the latest
   `origin/gh-pages`. Replace only `preview/` with that package, removing
   obsolete preview bundles. Check that the staged diff leaves stable files
   untouched. Commit and push normally. Verify the Pages build SHA, HTTPS
   and served bytes. Test the badge, tiles, attribution, GPS and a synthetic
   QR round trip on a phone. Check for duplicates and reload the directory.
   Record the candidate commit and the owner's phone test confirmation for
   user-facing changes before merging.
4. Resolve review conversations and meet the required reviews and checks.
   Merge the current pull request after **Python validation** and **Frontend
   validation** pass. Verify the checks on the merged commit. Confirm explicit
   owner approval for the production version and scope before tagging or
   deploying. Use an annotated `vMAJOR.MINOR.PATCH` tag on that exact commit.
   Keep published tags fixed. Use a new patch version for a correction.
5. Rebuild from the tag, run `python -m scripts.prepare_pages` without
   `--preview` and inspect as above. Update only the stable root and its
   assets in a fresh Pages checkout, keeping `preview/` intact. Before publishing,
   identify the previous working version and Pages commit, check browser draft
   compatibility and document the rollback and verification steps. Check the
   staged paths, commit and push. Verify the build SHA, HTTPS, served bytes
   and both phone layouts. Publish GitHub release notes linking the source
   tag, Pages commit, changes, test results, known limits and rollback plan. Review
   [tile usage](https://operations.osmfoundation.org/policies/tiles/) before
   expanding beyond the pilot.

To roll back, check that the previous version reads the current draft format.
In the Pages checkout use `git revert <deployment-commit>`, inspect the diff,
push normally and repeat the live checks. Fix the source through a new pull
request. A code rollback cannot recover deleted browser data.

## ADR-011 — Copy one building by QR

The pinned `qrcode.react` dependency renders an SVG in the sending browser
without contacting a QR service. The HTTPS pilot URL carries a versioned
[fragment](https://developer.mozilla.org/en-US/docs/Web/URI/Reference/Fragment)
containing base64url-encoded UTF-8 JSON. Only pin UUIDs, display names,
longitude, latitude and the building address are included. Each code in a
large transfer repeats the parent and contains a subset of its entrances.
The fragment stays out of the HTTP request. The receiver removes it from
the visible URL before review. Anyone with the code or link can read the
contents, and scanners may retain links. Keep confidential data out of labels.

The receiver validates the structure, sizes, UUIDs, coordinate bounds and
parent associations. Only explicit confirmation saves new local drafts with
`qr_import` provenance and local UTC timestamps. A rescan skips known IDs
and adds doors only if the existing parent still matches. The storage
snapshot check prevents overwriting edits made in another tab. No clients,
driver notes, GPS readings, database rows or observations are transferred.
After a rollback to a version predating QR support, that version may refuse
to read imported drafts. Preserve site data and restore a compatible build.

## ADR-012 — Manual pin backups

LM-012 creates an unencrypted UTF-8 JSON file in the browser. The envelope
contains `format` (`loadmap-vancouver-pins`), `version` (1), a UTC `savedAt`
and a nonempty `buildings` array. Each pin has a UUID, display name,
EPSG:4326 coordinates in longitude and latitude order, original draft source
and UTC creation and update times. Buildings also carry their address and an
array of entrances. Only those fields are copied. Client and note fields
start empty on new drafts. GPS, SQLite and evidence stay outside this flow.
Files never upload through LoadMap. Labels and addresses remain readable.

The reader limits files to 5 MiB, validates the entire structure, reuses QR
label and map bounds checks and rejects extra fields, duplicate IDs, unknown
versions, invalid timestamps and conflicting parent or pin types. Imported
sources are unverified. A user reviews additions before one storage write
using the usual snapshot check. Matching IDs keep local values, including
edits. A missing entrance can be added to an existing building. A deleted
pin can return from an older file. Names and proximity never merge records.
Separate Preview and stable storage keys and the v1 draft schema remain intact.

## ADR-013 — Browser storage checks

LM-013 keeps both draft keys and the backup format unchanged. Opening the
app checks the current directory and tests writing a temporary, unrelated
key only after a successful read. Unreadable drafts are left untouched.
Read-only storage still allows downloads. The app reads back each saved
directory before showing success. It compares saved pins with the current
list on page return and on [storage events](https://developer.mozilla.org/en-US/docs/Web/API/Window/storage_event).
A stale tab asks the user to reload and preserves the open form until then.
These checks cannot make writes across tabs atomic. Edit in one tab at a time.

The Storage dialog checks [site persistence](https://developer.mozilla.org/en-US/docs/Web/API/StorageManager/persisted).
Only a user action calls [persist()](https://developer.mozilla.org/en-US/docs/Web/API/StorageManager/persist).
This request applies to the origin shared by both Pages paths. The browser
can decline it. Site data removal and [private browsing](https://developer.mozilla.org/en-US/docs/Web/API/Window/localStorage)
can still remove pins. The app does not attempt to detect private mode.
After a download request the app tries to store only its UTC timestamp
under the current draft key with the suffix `.downloadRequestedAt`.
This is neither a file receipt nor a check of backup freshness.
