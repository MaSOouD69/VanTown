# Downtown commercial building review (LM-016)

Open `data/silver/lm-016/review.html` in a browser on the computer that
generated it. Use **Shortlist** for the first field visits. Tap a dark
circle marked × to separate nearby pins. Select an address to inspect the
City point, the nearest lane and meter within 50 m, a historical outline
when available, and the selected business activities. **Back to results**
retains the filters. The historical ticket overlay is optional.

**These are commercial address candidates.** They can include mixed-use
properties. The public records cannot confirm a current building, loading
bay, vehicle entrance, accessible route, signed hours or permission to stop.
The shortlist is independent of the team's private building list. Keep field
notes separate and follow the [review protocol](data_collection.md).

## How the lists relate

| View | Addresses | Included evidence |
| --- | ---: | --- |
| Shortlist | 20 | Both nearby features, one address per matching 2015 outline ID |
| Both nearby | 31 | A lane and a loading-related meter post |
| All nearby | 254 | Either feature, including all addresses above |

In the December 30, 2026 UTC snapshot, 234 addresses have a nearby lane and
51 have a nearby post. Of the 31 near both, 26 also match a historical
outline. These share 20 distinct outline IDs. Fourteen shortlist entries
have a nearest post labelled `CVLZ` and six have `LOADING ZONE`. These labels
stay distinct. No code is treated as proof of commercial access.

## Method and limits

1. **Commercial activity.** The [City business licence dataset](https://opendata.vancouver.ca/explore/assets/business-licences/)
   was updated December 30, 2026. Select Vancouver records labelled Downtown
   with 2026 folder year, Issued status, expiry on or after December 31, 2026,
   and a disclosed civic number and street. Restrict activity to the explicit
   [category list](../scripts/building_sources.py) covering retail, food service,
   hotels, office services, wholesale and storage. This is a partial sample.
   Count each licence RSN once. Stop on a duplicate. Only the key, category,
   civic number and street are requested. No names, suites or contacts.
2. **Address match.** The 6,622 licence records group into 1,593 addresses.
   Normalize case and spacing including nonbreaking spaces. Require the exact
   civic number and street, a single [primary address](https://opendata.vancouver.ca/explore/assets/property-addresses/)
   (December 28, 2026), parcel and site keys and a point strictly inside
   the [Downtown polygon](https://opendata.vancouver.ca/explore/assets/local-area-boundary/?refine.name=Downtown).
   Hold 1,143 without an exact match and 134 with an ambiguous match or
   missing key. Never guess a nearby building. The City lists primary parcel
   labels only, so this excludes many storefronts. The 316 eligible points
   represent addresses. Their review UUIDs derive from parcel key and address.
3. **Proximity.** Use the earlier 143 interior [lane segments](https://opendata.vancouver.ca/explore/assets/lanes/)
   and 55 [meter posts](https://opendata.vancouver.ca/explore/assets/parking-meters/)
   without review flags. Measure straight-line distance from the address
   point to each full lane line and meter point in EPSG:26910. Use EPSG:4326
   longitude, latitude in all output. Within each layer choose the nearest
   feature at or below 50 m before rounding. Break exact ties by review ID.
   The 50 m radius is a field search choice. A blank distance means no
   eligible feature within that radius. Exclude 62 addresses beyond both.
   [Ticket blocks](https://opendata.vancouver.ca/explore/assets/parking-tickets/)
   from January through September 2026 are context only and never qualify
   an address or increase its rank.
4. **Historical comparison.** Accept exactly one [2015 footprint](https://opendata.vancouver.ca/explore/assets/building-footprints-2015/)
   on the same parcel that strictly contains the point and lies fully inside
   Downtown. Preserve its geometry. The City derives these approximate shapes
   from 2015 imagery and can split them at parcel lines. The December 2026
   metadata update does not make them current. The same outline ID can span
   addresses. Keep each address in the full list.
5. **First visits.** Among rows with both features and an outline match,
   sort by selected licence count descending, then by the smaller maximum
   of the two displayed distances, then by address. Take the first address
   per outline ID up to 20. Never combine licence counts across addresses.
   The ranking favours sites with many recorded licences and may favour
   offices. It does not measure deliveries, loading capacity or availability.

## Reproduce locally

Use [Python 3.13 and project dependencies](../README.md#separate-data-tools)
plus the existing locked Leaflet 1.9.4 package from `frontend/`. Install the
frontend dependencies with `npm ci --ignore-scripts` in a clean frontend
checkout if needed. A new checkout contains no research data.

This tool consumes the local [LM-014](https://github.com/MaSOouD69/VanTown/pull/14)
and [LM-015](https://github.com/MaSOouD69/VanTown/pull/15) outputs. Retain the
two Silver audits and the corresponding `evidence.geojson` and
`lanes.geojson`, plus LM-015 Bronze `boundary.json` and `streets.json`.
The generator checks source attribution, CRS, hashes and agreement on the
boundary. It never reads previous HTML, private building files or SQLite.

From the repository root, run acquisition only if `data/bronze/lm-016/`
does not exist. It is the only command below that contacts the City.

```powershell
.\.venv\Scripts\python.exe -m scripts.building_sources acquire
.\.venv\Scripts\python.exe -m scripts.building_sources verify
.\.venv\Scripts\python.exe -m scripts.building_inventory
```

Bronze preserves the responses and exact request URLs, retrieval timestamps,
licence evidence and SHA-256 checksums. The initial manifest digest is
`36f3c5e687ceb30a3395e926a765db43e416e901743fa521722a0c41a7be2ed4`.
New downloads can change. Preserve existing captures. For repeat builds,
append `--output data/silver/lm-016-repeat` to the final command.

The Silver folder contains the offline map, `shortlist.csv`, `nearby.csv`,
`addresses.geojson`, `held.csv` for unresolved matches and `audit.json`.
Empty lists have no CSV. Import keys as text. Join CSV and GeoJSON by
`review_id`. The audit links each layer to its source. These local files
are Git-ignored and excluded from Preview and production. Ignored files
can still sync in a synced workspace.

Contains information licensed under the [Open Government Licence – Vancouver](https://opendata.vancouver.ca/pages/licence/).
