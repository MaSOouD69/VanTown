# Downtown loading review (LM-014)

**Which blocks are worth checking in person?** Open `data/silver/lm-014/review.html`
in a browser on the computer that built it. Start with **First checks**, choose
a block and select a nearby post to see the original meter IDs and any
conflicting labels. Search within each list. **Fit map** returns to the
current results. The file works offline, including its street labels.

Every lead has **unknown access**. A dashed line shows a street centreline.
A dot shows a meter post. Neither identifies a legal parking space, signed
curb limits, vehicle eligibility, operating hours or availability. Records
may describe opposite curbs or different dates. The review has no connection
to personal buildings, backups, SQLite, Preview or the production site.

## Findings from the 2026-12-30 UTC capture

| List | Result | Use |
| --- | ---: | --- |
| First checks | 28 blocks | Check signs where both sources give a lead. Ranked by historical ticket count, then block label. |
| Ticket blocks | 88 blocks | Review 3,848 issued tickets on exact Downtown blocks, including the 28 above. |
| Meter posts | 56 posts | Inspect 38 labelled `CVLZ` and 18 labelled `LOADING ZONE`. |
| On hold | 5 blocks | Resolve three boundary cases and two wider street ranges. No pins or lines for held tickets. |

These counts overlap. They cannot establish a count of loading zones. Enforcement
varies by location and date. The reviewed [City catalogue](https://opendata.vancouver.ca/)
did not yield a complete inventory of signed curb extents. Unmetered curbs and
places with no recorded tickets can be missing. Keep `CVLZ` as the City's code
pending confirmation of its meaning. See the [earlier source review](source_inventory.md)
and the City's [commercial loading guidance](https://vancouver.ca/streets-transportation/commercial-loading-zones-and-lanes.aspx).

## How the shortlist works

1. **Area.** Use the single [Downtown planning polygon](https://opendata.vancouver.ca/explore/assets/local-area-boundary/?refine.name=Downtown)
   (modified 2023-06-24). The padded query window only reduces the download.
   Check that it covers the polygon. Keep the West End separate. Validate
   two-dimensional EPSG:4326 longitude and latitude before matching.
2. **Street context.** Use [public streets](https://opendata.vancouver.ca/explore/assets/public-streets/)
   (2026-11-02). Compare all 1,554 returned segments against citywide counts
   by `hblock`. Require every segment of a matching label to be present and
   strictly inside Downtown. Preserve the original geometry without clipping.
3. **Ticket evidence.** The [parking tickets](https://opendata.vancouver.ca/explore/assets/parking-tickets/)
   snapshot (2026-10-15) covers January through September 2026 for this query.
   Use issued status `IS`, bylaw 2849 section 21.5 and the commercial loading
   zone stopping infraction. Request only counts and first/last dates grouped by
   street and hundred-block, plus a total. Of 270 citywide groups (7,047 tickets),
   88 exactly match complete interior street blocks. Hold boundary, partial or
   wider-range cases. Exclude 36 outside groups and 141 without an exact
   match in the window. The latter have no reliable Downtown assignment.
4. **Meter evidence.** Check both restriction fields on [parking meters](https://opendata.vancouver.ca/explore/assets/parking-meters/)
   (2026-12-28). Require both the Downtown label and an interior point.
   Exclude 46 outside rows. Of 79 remaining IDs, 55 carry `CVLZ` and 24
   carry `LOADING ZONE`. Group by `post_feature_id` only with identical
   coordinates and matching labels. Keep all meter IDs and flag other
   restrictions, overrides or service issues. One post carries a taxi label.
5. **Search hints.** Measure distance in EPSG:26910. Require an interior
   street block within 20 m of the post, at least 5 m closer than the next
   distinct block. Outside and boundary roads also compete. Two posts remain
   unassigned. These are conservative review thresholds chosen for this trial.
   Only the 37 nearby, unflagged `CVLZ` posts linked to ticket blocks count
   toward **First checks**. General loading labels stay separate.

## Field check

When safely on foot, confirm the block, side of street, signs at both ends,
arrows, time windows, vehicle and permit conditions, and temporary restrictions.
Record the observation date, review ID and any conflicting evidence privately.
Leave uncertain facts unknown. Follow the [review protocol](data_collection.md)
for corrections. A field observation, verification and publication approval
are separate decisions. Do not edit the original capture or put personal notes
in generated files.

## Reproduce locally

Use the [project Python environment](../README.md#separate-data-tools) and
the locked frontend dependencies (`npm ci --ignore-scripts` in `frontend/`
on a clean checkout). The renderer uses the existing Leaflet 1.9.4 package.
Only the acquisition command contacts the City. Run it once on a fresh
checkout with no LM-014 capture. Skip acquisition where a capture exists.

```powershell
.\.venv\Scripts\python.exe -m scripts.loading_sources acquire
```

From the repository root, validate the capture offline and generate a new
review folder. For a repeat build, add `--output data/silver/lm-014-repeat`
to the last command. Both tools refuse to overwrite existing work.

```powershell
.\.venv\Scripts\python.exe -m scripts.loading_sources verify
.\.venv\Scripts\python.exe -m scripts.loading_inventory
```

- `data/bronze/lm-014/` preserves exact responses and a manifest with URLs,
  UTC timestamps, metadata, licence and SHA-256 digests. Verification checks
  the manifest, licence, fields and totals. Stop on changes and investigate.
  The original manifest SHA-256 is
  `b266caf86c2b920218d96bb7869fbd190158306daff81cefc1a596ac4e832f4d`.
  Fresh downloads can change. Preserve earlier copies.
- `data/silver/lm-014/` contains the map, `first-checks.csv`, `blocks.csv`,
  `posts.csv`, `held.csv`, `evidence.geojson` and `audit.json`. Empty lists
  have no CSV. Import meter IDs as text. CSVs reference the primary source
  checksum. The audit links inputs to outputs and includes exclusions.
  Review IDs are deterministic UUIDs for each record type and source key.
  Join each GeoJSON segment to its block by review ID. Count tickets once
  per block even if it spans multiple segments.
- All captures and generated files are Git-ignored. Synced folders may still
  copy them. Keep these local review files out of the web app and releases.

Contains information licensed under the [Open Government Licence – Vancouver](https://opendata.vancouver.ca/pages/licence/).
