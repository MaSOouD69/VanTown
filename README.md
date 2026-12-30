# LoadMap Vancouver

A static-first, mobile-friendly loading-location map for delivery drivers in
downtown Vancouver. The repository is named **VanTown**; the product is
**LoadMap Vancouver**.

**[Open LoadMap on your phone](https://masooud69.github.io/VanTown/)** in
Safari or Chrome. Tap the blue arrow at the top right, then allow location.
The [GPS guide](#show-your-position) explains the blue dot and accuracy circle.
The HTTPS pilot works over mobile data or Wi-Fi with the computer turned off.

Use the [phone preview](https://masooud69.github.io/VanTown/preview/) to
test changes. Look for **Preview** next to LoadMap. The preview has its own
directory and its QR codes open the preview. Both sites are public and share
one browser origin. Clearing site data can erase drafts in both directories.

The app is public. It starts with an empty directory in a new browser.
Use [Send to phone](#send-to-phone) to copy one saved building and its
entrances from another browser. No directory or location history is
published. Use nonconfidential test entries.

For the private v0.2.0 trial, follow the [driver checklist](docs/field_trial.md)
at 3 to 5 familiar Downtown buildings. Keep completed sheets and backup files
private.

## Start the map

For local development, use Node.js 22.12+ on the Node 22 line (tested with 22.23.2) and npm.
From the repository root, run the following commands for the first launch.

```powershell
cd frontend
npm ci
npm run dev
```

Open [LoadMap](http://127.0.0.1:5173/) and keep the terminal open. On
Windows, double-click [Start-LoadMap.cmd](Start-LoadMap.cmd) for subsequent
launches. Use the **same browser profile and URL** each time. The launcher
opens the default browser, which may differ from an in-app preview.

1. Zoom in and tap a building. Name it, optionally add its address and
   business names, and save. You can also choose **Add building** and
   **Pin map centre**.
2. Open the building and tap each entrance separately. Drag the pin for
   precision, add a label and optional driver notes, then save.
3. Search your saved buildings, addresses, clients or entrance names. Open
   a result to see the doors. **Edit** lets you move, rename or remove a
   place. Remove child entrances before deleting the building.

Each browser keeps its own unverified drafts. Anyone using that profile
can read them. Clearing site data removes them. There is no shared directory
or automatic backup. Leave out personal details, access codes and confidential instructions.
The [OpenStreetMap basemap](https://www.openstreetmap.org/copyright) needs
internet access. Search is local and does not look up new street addresses.
Run `npm run check` in `frontend/` for offline tests, type checking and both builds.

### Find saved buildings

Open **Storage** below the building list. Check the map address. Reopen the
same map on the same device in your usual browser profile. The live map,
Preview and a local development server each have their own directory.
If a list looks empty, check the map and clear any search before adding a
duplicate. Avoid private browsing and leave site data intact.

If another tab changed the list, copy any unsaved edits before reloading.
If the browser allows reads but blocks writes, use **Backup & restore** to
download readable pins before troubleshooting. The last download request
time cannot confirm the file was saved. Check Downloads or Files.

**Request persistent storage** asks a supported browser to retain this
site's data when space runs low. The browser may decline. Keep a separate
backup even when permission is granted. See [browser storage](docs/architecture.md#adr-013--browser-storage-checks).

### Send to phone

1. On your computer, open the building in the browser where you saved it.
   Choose **Send to phone**.
2. Scan the code with your phone camera and open the LoadMap link in your
   usual phone browser. Review the building and entrance names.
3. Tap **Save and show on map**. If the computer shows more than one code,
   choose **Next** and scan each remaining code. Tap **Add new entrances**
   to add missing pins. Open the [phone map](https://masooud69.github.io/VanTown/)
   in the same browser to find them again.

Keep the code private. Anyone with the code or link can read the building
name, address, entrance names and pin locations. The code leaves out the
Clients and Driver notes fields and your GPS reading. The two copies are
independent. Scanning again preserves existing edits and can add new doors
when the building still matches. Clearing site data removes the phone copy.

### Backup and restore

Starting with [v0.2.0](https://github.com/MaSOouD69/VanTown/releases/tag/v0.2.0),
you can copy pins between browsers or between Preview and the live map.
If your pins are in [Preview](https://masooud69.github.io/VanTown/preview/),
download the backup there and restore it on the [live map](https://masooud69.github.io/VanTown/).
The two directories stay separate.

1. Open **All buildings** in the browser where you saved your pins. Choose
   **Backup & restore** and **Download backup**. Check Downloads or Files
   for the dated JSON file. It includes all buildings, even during a search.
2. Keep a private copy outside the browser. To try a restore, open the same
   app version in another browser and make the file available there.
   Avoid clearing site data, which also erases the live directory.
3. Choose **Backup & restore** and **Choose backup file**. Check the names
   and counts. **Cancel** leaves everything unchanged. **Restore pins** adds
   missing buildings and entrances. Tap **Show on map** and reload to verify.

The file is **unencrypted**. It includes building names, addresses, entrance
names, coordinates, identifiers, sources and timestamps. It excludes the
Clients and Driver notes fields and GPS readings. Those fields cannot be
recovered from a backup. Keep sensitive details out of names and addresses.
LoadMap reads the file locally. Only open trusted backups up to 5 MiB.

Existing pins and edits win when IDs match. Restoring the same file again
adds nothing unless pins were removed. Independently created pins have
different IDs, even if their names match. Download a fresh copy after edits.

### Show your position

Tap **Locate me** (the arrow at the top right) and allow location when
prompted. The blue dot is your device's estimate. The circle and ± value
show approximate accuracy in metres. The map centres on the first reading.
You can pan while the dot updates. Tap the arrow again to re-centre.
**Stop** or leaving the tab ends updates. Location stays off until you
request it again.

Try the [local map](http://127.0.0.1:5173/) in a browser on this computer.
Phone browsers need a trusted HTTPS page for
[location access](https://developer.mozilla.org/en-US/docs/Web/API/Geolocation/watchPosition).
A plain HTTP Wi-Fi preview cannot provide GPS. If blocked, check both
device location services and the site's browser permission, then retry.
You can always use the map without granting access.

LoadMap keeps the current reading in memory only. It creates no pins or
route history. Centring on you requests tiles for the surrounding area
from OpenStreetMap. Confirm the actual entrance separately before saving a pin.

## Offline commercial building review

The [LM-016 research guide](docs/building_inventory.md) explains how to
open the local map, inspect the 20-address shortlist and search nearby
commercial addresses. This review uses City records and the earlier lane
and meter research. All loading access remains unknown. The map has no
connection to saved buildings, the database or either published site.

## Separate data tools

Python and SQLite are optional for using the map. The five City meter records
in [local Bronze storage](data/bronze/README.md) remain separate and Git-ignored.
The [source inventory](docs/source_inventory.md) explains why meter points
cannot establish loading-zone extents or access. The database still contains
zero real records. Silver transformation and publication of records remain on hold.
See the [HTTPS release and rollback guide](docs/architecture.md#adr-010--https-phone-pilot).

Use Python **3.13** (the tested baseline) with SQLite **3.38+** and JSON support.
Git is required for development.

From the repository root, in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m scripts.init_db
.\.venv\Scripts\python.exe -m scripts.validate_db
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pip check
```

If `python` resolves to a nonfunctional Windows Store alias, use a working
interpreter's full path for the first command. For an existing Anaconda install:

```powershell
& "$env:USERPROFILE\anaconda3\python.exe" -m venv .venv
```

Activation is optional; the explicit interpreter paths avoid PowerShell execution
policy changes. On macOS/Linux, create the environment with `python3.13 -m venv
.venv`, then substitute `.venv/bin/python` for `.\.venv\Scripts\python.exe`.
Do not copy virtual environments between machines.

To use a different local storage location, pass the same `--db` path to both
commands:

```powershell
.\.venv\Scripts\python.exe -m scripts.init_db --db C:\local-data\loadmap.sqlite3
.\.venv\Scripts\python.exe -m scripts.validate_db --db C:\local-data\loadmap.sqlite3
```

Initialization is repeatable and preserves data. It refuses unknown schemas or
versions. Validation opens the database read-only and returns exit code `1` for
errors, `0` for success. Neither command downloads data. The default database is
`data/silver/loadmap.sqlite3` and is excluded from Git.

To check an existing LM-003 capture offline, run
`python -m scripts.bronze_sample verify` with the project interpreter. A
fresh clone has no sample. Setup and tests do not contact the City.

## Repository layout

```text
VanTown/
├── .github/workflows/ci.yml
├── .gitattributes
├── .gitignore
├── AGENTS.md
├── LICENSE
├── README.md
├── Start-LoadMap.cmd
├── frontend/                 # Vite app, manual directory and map tests
├── requirements.txt
├── pyproject.toml
├── data/
│   ├── README.md
│   ├── bronze/README.md
│   ├── silver/README.md
│   ├── gold/README.md
│   └── private/README.md
├── docs/
│   ├── architecture.md
│   ├── data_dictionary.md
│   ├── data_collection.md
│   ├── source_inventory.md
│   ├── roadmap.md
│   └── tasks.md
├── loadmap/
│   ├── __init__.py
│   ├── db.py
│   ├── schema.sql
│   └── validation.py
├── scripts/
│   ├── __init__.py
│   ├── bronze_sample.py
│   ├── init_db.py
│   └── validate_db.py
└── tests/
    ├── conftest.py
    ├── test_bronze_sample.py
    ├── test_database.py
    ├── test_environment.py
    ├── test_publication.py
    └── test_validation.py
```

`.venv/`, caches, databases, and datasets are local and ignored. Only
directory README files are tracked under `data/`. This folder currently sits in
a synced workspace: Git ignore rules do not prevent cloud file synchronization.
Choose appropriate storage before collecting private observations or photographs.

## Data and architecture

The future public data flow is **raw sources → Bronze → validated Silver/SQLite →
reviewed Gold GeoJSON/JSON → static React map**. WGS 84 (`EPSG:4326`) is used for exchange,
and `EPSG:26910` for local measurements. Dock entrances use Points; street zones
use LineStrings when the source supplies their extent.

Unknown restrictions mean **unknown**, never permission. Unverified observations
are separate evidence and cannot automatically modify reviewed location records.
Records start private, confidential, and unverified. Public candidate views use
explicit fields and review gates; no exporter exists yet. Never publish the SQLite
file, private notes, credentials, original photos, or unreviewed data.

Read the [architecture decisions](docs/architecture.md),
[data dictionary](docs/data_dictionary.md), [collection protocol](docs/data_collection.md),
[roadmap](docs/roadmap.md), and [task tracker](docs/tasks.md).

## Development and validation

Follow [GitHub Flow with controlled releases](AGENTS.md#github-flow-with-controlled-releases).
Each task has its own ID, branch and pull request to `main`. Test user-facing
changes in Preview with the owner before merging. Production releases require
explicit owner approval. GitHub Releases serves as the [changelog](https://github.com/MaSOouD69/VanTown/releases).

The database suite covers constraints, relationships, unknown values, observation
isolation, publication gates, geometry, schema drift, transaction rollback, and CLI
exit codes. A small synthetic CRS check verifies the installed geospatial stack.
No test depends on live Vancouver data or network access.

GitHub Actions runs **Python validation** and **Frontend validation** on pull
requests targeting `main` and pushes to `main`. The two jobs use standard Ubuntu
runners, Python 3.13 and Node 22. They validate the packages without deploying.
See the [release and rollback procedure](docs/architecture.md#release-and-rollback).
To preserve the zero-cost target,
it runs automatically only for public repositories. For a private repository,
confirm included usage and a spending limit before explicitly setting repository
variable `LOADMAP_ENABLE_PRIVATE_CI=true`; otherwise use the local checks. No
billing settings are changed by this project. See
[GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions).

Direct Python dependencies are pinned to the tested baseline in `requirements.txt`;
transitive versions are resolved by pip and are not yet fully locked. Review and
test dependency updates as a separate task.

## License

The existing [MIT license](LICENSE) is preserved for this repository's software.
External datasets and photographs retain their own licenses and permissions; the
software license does not authorize their publication.
