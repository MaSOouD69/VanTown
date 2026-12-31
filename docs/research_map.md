# Downtown research map (LM-017)

Open `data/silver/lm-017/review.html` in a browser on the computer that
generated it. The map works offline. It combines the City evidence from
[LM-014](https://github.com/MaSOouD69/VanTown/pull/14),
[LM-015](https://github.com/MaSOouD69/VanTown/pull/15) and
[LM-016](https://github.com/MaSOouD69/VanTown/pull/16)
inside the City's Downtown planning area. The West End is outside this scope.

**Loading access is unknown throughout.** These are leads for field checks.
Confirm the current entrance, signs, curb limits, operating hours, vehicle
eligibility, gates and clearance on site. Keep [observations](data_collection.md)
separate. This map has no connection to private pins, backups, the database,
Preview or the live demo.

## Try a comparison

1. Open **Browse** and select a ranked address. **Details** shows the licence
   counts and distance from the City address point to each nearby feature.
   Follow a link under **Related on this map** to inspect a lane or meter.
   **Back** returns to the originating tab. **Centre on map** refocuses the
   selection and **Fit map** frames the enabled records.
2. In **Layers**, turn on **2015 outlines** to compare the historical shape
   or **Ticket blocks** to see enforcement history. Change the address subset
   to explore beyond the shortlist. Switching off a layer hides its geometry
   and links and clears any selection from that layer.
3. Search by address, street, meter ID or lane row in **Browse**. The search
   and business activity filters narrow the list only. Tap a dark × circle
   to zoom into grouped addresses. Green numbers show shortlist ranks.
4. **Hide all** leaves the area boundary. **Show all** enables all seven
   layers and clears the filters. **Reset view** restores the starting layers,
   shortlist and zoom. **Sources & limits** includes the City catalogue links,
   exclusions and licence notices. Opening an external link requires internet.

## How to read the layers

The December 30, 2026 UTC snapshot starts with the first four layers below
and street context. The 219 initial and 752 total list entries span several
types of evidence. Counts overlap and cannot establish a number of loading
spaces or distinct buildings.

| Layer | Snapshot | Interpretation |
| --- | ---: | --- |
| Building addresses | 20 / 31 / 254 | Shortlist, both nearby, or all nearby. Each larger set includes the preceding set. |
| Lanes | 143 | Blue centrelines. A and B show source endpoints. Direction is unknown. |
| CVLZ posts | 38 | Green squares retain the City's meter code. |
| Loading zone posts | 18 | Purple squares retain the separate LOADING ZONE label. Check the flag on one mixed-label post. |
| Ticket blocks | 88 | Orange dashes cover 131 segments. First checks selects 28 blocks with a nearby unflagged CVLZ post. |
| 2015 outlines | 211 | Address-matched historical parcel shapes spanning 134 outline IDs. The layer stays independent of the address subset. |
| Streets & names | 584 | Interior street segments provide orientation and are excluded from Browse counts. |

- Address points come from primary address matches to selected 2026 business
  licences. Within 50 m, 234 have a lane, 51 have an unflagged meter post,
  and 31 have both. The shortlist uses the prior ranking by licence counts
  and distance with one address per matched historical outline ID. It is
  independent of the team's building list. Footprints may have changed or
  been divided at parcel boundaries.
- The 3,848 issued commercial loading tickets span January through September
  2026. Counts attach once per whole block, even when the City supplied
  multiple segments. Distances come from the earlier EPSG:26910 measurements.
  A post had to be within 20 m of a block and at least 5 m closer to it
  than to the next block. The address search used 50 m. These straight-line
  distances cannot identify a curb side or drivable route.
- Five held ticket blocks, two held lane segments and 1,277 unresolved
  addresses stay off the map. Another 62 matched addresses had neither
  feature within the search radius. No private locations are used to fill gaps.

## Rebuild locally

Opening the generated file needs only a browser. To rebuild, use the
[project Python environment](../README.md#separate-data-tools) and the locked
Leaflet 1.9.4 package in `frontend/node_modules`. A clean checkout can install
frontend dependencies with `npm ci --ignore-scripts` from `frontend/`.
The research packs are Git-ignored and absent from a fresh checkout. Keep
these inputs on the same computer, including each Silver `audit.json`.

| Pack | Files under `data/silver/<pack>/` | Files under `data/bronze/<pack>/` |
| --- | --- | --- |
| lm-014 | `evidence.geojson`, `blocks.csv` | None required |
| lm-015 | `lanes.geojson` | `boundary.json`, `streets.json` |
| lm-016 | `addresses.geojson` | `outlines.json` |

Run from the repository root on Windows, or substitute `.venv/bin/python`
on POSIX. The default destination must be new.

```powershell
.\.venv\Scripts\python.exe -m scripts.research_map
```

For another run, add `--output data/silver/lm-017-check` with an unused
folder outside the three input packs. The generator verifies source digests,
attribution, shared boundary and street context, review IDs, unknown access,
geometry in EPSG:4326 longitude then latitude, and aggregate counts. It
embeds only selected fields and the local map library. The adjacent
`audit.json` records input hashes, modification dates, totals and the HTML
digest. Preserve both files locally. The generator makes no network requests
and never rewrites the earlier packs. Git ignore rules do not prevent
sync by a cloud folder provider.

Contains information licensed under the
[Open Government Licence – Vancouver](https://opendata.vancouver.ca/pages/licence/).
