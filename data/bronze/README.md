# Bronze

Keep original source files unchanged and outside Git. LM-003 collected one
page of five records from the City's [Parking meters dataset][city] using the
[Downtown selection](../../docs/source_inventory.md#first-sample-for-lm-003).
The sample is local evidence for review. It does not establish any loading
location, curb extent or right to stop.

## Verify the existing capture

From the repository root, use the project interpreter. On POSIX replace
`.\.venv\Scripts\python.exe` with `.venv/bin/python`.

```powershell
.\.venv\Scripts\python.exe -m scripts.bronze_sample verify
```

Verification reads only `data/bronze/parking-meters/lm-003/`. A fresh clone
does not include these files.

| File | Evidence |
| --- | --- |
| `records.json` | Original API response bytes with every field, including nulls, both restriction groups and overrides |
| `catalogue.json` | City dataset metadata, field definitions, source modification time and licence declaration |
| `licence.html` | City licence page as retrieved |
| `counts.json` | Aggregate count and distinct meter count for the same selection |
| `manifest.json` | Publisher, exact query, source keys in order, CRS and attribution, plus each response URL, UTC retrieval time, byte count and SHA-256 |

The verifier checks the saved evidence against the manifest and the LM-002
selection. Compare the records checksum with the [LM-003 tracker entry][tracker]
to identify the original capture independently. Verification does not establish
freshness or confirm that a point lies inside the planning polygon.

## Acquisition procedure

The approved capture has already run. For an authorized acquisition in an
empty workspace, the command is `python -m scripts.bronze_sample acquire`.
It checks the catalogue, licence notice and aggregate keys, then requests
one page in ascending meter ID order. It never paginates, expands the filter
or overwrites an existing capture. A later response may differ as the City
updates the dataset.

Both commands return zero on success. If a check fails or a manifest is
missing, preserve any files for review. Do not edit the source, regenerate
checksums to hide a mismatch, or remove a capture to rerun the download.

Contains information licensed under the [Open Government Licence – Vancouver][licence].

[city]: https://opendata.vancouver.ca/explore/assets/parking-meters/
[licence]: https://opendata.vancouver.ca/pages/licence/
[tracker]: ../../docs/tasks.md#lm-003--small-bronze-acquisition
