# Downtown lane review (LM-015)

Open `data/silver/lm-015/review.html` on the computer that generated it.
Search by City street label, hundred-block, nearby street or source row.
Select a blue line or a result to see its ends and approximate length.
**Fit map** returns to the current selection. **Back to results** keeps the
search. **On hold** lists unresolved segments without plotting them.

When the matching LM-014 evidence is included, turn on **Loading evidence**
to compare the lanes with dashed ticket blocks and meter posts. This affects
only the offline view. The map starts with the evidence hidden. The original
LM-014 review files remain unchanged.

**Commercial access and clearance are unknown throughout.** A line can end at
an intersection, another lane or somewhere else. A and B mark the source
geometry order. They imply no travel direction. A nearby street, ticket or
meter cannot establish an entrance or permission to load. Verify current
signs, gates, one-way restrictions and clearance on site before relying on
a location. Keep [field observations](data_collection.md) separate.

## December 30, 2026 UTC snapshot

The City of Vancouver publishes [lanes](https://opendata.vancouver.ca/explore/assets/lanes/)
as approximate centrelines split at intersections. The lane and [public street](https://opendata.vancouver.ca/explore/assets/public-streets/)
files were last modified November 2, 2026. The [Downtown planning boundary](https://opendata.vancouver.ca/explore/assets/local-area-boundary/?refine.name=Downtown)
was last modified June 24, 2023. A data update gives no field survey date.

| Treatment | Segments |
| --- | ---: |
| Retrieved in the padded request window | 406 |
| Fully inside Downtown and mapped | 143 |
| Touching or crossing the boundary, held for review | 2 |
| Disjoint from Downtown, excluded | 261 |

The mapped lines total approximately 14.6 km. Multiple segments can form
one alley. The City labels repeat and may describe a nearby street. The
inventory does not establish a count of usable alleys or loading spaces.

- Validate the publisher, licence, field types, response counts and full
  2D EPSG:4326 geometry in longitude, latitude order. Require one valid
  Downtown polygon inside the request window. Use strict containment,
  including holes. No clipping, snapping, joining or extending lines.
  The separately defined West End stays outside the study.
- Hold repeated geometries, including reversed copies. Fail the build on
  invalid geometry or unusable labels. Preserve the original Bronze files.
  Use the one-based source row and lane response SHA-256 for each review
  UUID. A fresh capture can reorder rows or change IDs.
- Measure lengths on a projected copy in EPSG:26910. Round each length to
  0.1 m for display and round the total only after summing. This precision
  does not indicate survey accuracy.
- For orientation, show a street name only when the street centrelines within
  3 m of the endpoint are all interior and agree on the name. The 3 m cutoff
  is a review choice. This yields at least one reference for 126 segments.
  The other 17 retain the City label with both references unknown.
- The optional [LM-014](https://github.com/MaSOouD69/VanTown/pull/14)
  overlay uses the January–September 2026 issued [ticket](https://opendata.vancouver.ca/explore/assets/parking-tickets/)
  blocks and [meter](https://opendata.vancouver.ca/explore/assets/parking-meters/)
  labels from the earlier review. Verify its local audit digest, publisher,
  licence, CRS, boundary and street version. Check each line against the
  current block label and geometry, independently of export order. Require
  interior geometries and unknown access. Copy only geometry and display
  labels into the HTML. The lane files contain no meter or ticket records.

## Reproduce the review

Use the [project Python environment](../README.md#separate-data-tools).
The offline renderer uses the existing Leaflet 1.9.4 package from the
frontend lockfile. Install it with `npm ci --ignore-scripts` in a clean
`frontend/` checkout if needed. Run the following from the repository root.

Only the first command downloads public City files. Skip acquisition if
`data/bronze/lm-015/` already exists. Preserve existing captures and outputs.

```powershell
.\.venv\Scripts\python.exe -m scripts.lane_sources acquire
.\.venv\Scripts\python.exe -m scripts.lane_sources verify
.\.venv\Scripts\python.exe -m scripts.lane_inventory
```

For the comparison view, add `--with-loading` to the last command. This
requires the original `audit.json` and `evidence.geojson` in
`data/silver/lm-014/`. The lane-only build works independently. For a second
build, add `--output data/silver/lm-015-repeat` to choose a new folder.

- Bronze keeps the unmodified City responses, licence and exact query URLs,
  timestamps and checksums in the manifest. The initial manifest SHA-256 is
  `2d37d9b2f134888a156c7732c2774af1480ea79a4855c7126d4a952da7e5f1b7`.
- Silver holds the standalone HTML, `lanes.csv`, `lanes.geojson`, `held.csv`
  when needed, and `audit.json` linking the inputs, counts and file checksums.
  Join the CSV to GeoJSON by `review_id`. Blank street references are unknown.
- These files stay outside Git, SQLite, the saved building directory, Preview
  and production. The map uses no external tiles or browser storage. The
  workspace may sync ignored files, so keep private notes elsewhere.

Contains information licensed under the [Open Government Licence – Vancouver](https://opendata.vancouver.ca/pages/licence/).
