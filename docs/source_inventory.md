# Downtown Vancouver source inventory (LM-002)

Reviewed 2026-12-25. LM-003 captured **five meter records**
with an explicit `LOADING ZONE` restriction. They can help a reviewer
find blocks to investigate. A meter point cannot establish the limits of a
loading zone, a dock entrance, or permission to stop.

The [LM-014 field checklist](loading_inventory.md) adds a separate capture
of City ticket aggregates, meter records, streets and the Downtown boundary.
The LM-002 findings and LM-003 sample selection below describe the earlier work.

## What the City publishes

The [City of Vancouver catalogue][catalogue] and [VanMap][vanmap] searches
found no current public inventory of signed loading-zone extents or private
dock entrances. The catalogue review covered 203 datasets across three pages
(offsets 0, 100 and 200). It checked IDs, titles, descriptions and keywords
for loading, curbside, commercial vehicles, signs and parking restrictions.
The VanMap search covered loading zones, curb features, parking and traffic
signs. Other City inventories may exist outside these public listings.

The City of Vancouver publishes all six datasets below. Each title links to
its catalogue entry and each ID to the API metadata, including field names and
`metas.default.geometry_types`. The records endpoint is the API URL with
`/records` appended. Dates are the portal's `modified` dates at review.

| City dataset and API ID | Coverage and limits | Geometry and source identifiers | Refresh and last modification |
| --- | --- | --- | --- |
| [Local area boundary][areas] · [`local-area-boundary`][areas-api] | All 22 planning areas. Edges generally follow approximate street centrelines. | Polygon. Select by official `name`, check uniqueness for each snapshot. | City describes boundaries as fixed. 2023-06-24 |
| [Parking meters][meters] · [`parking-meters`][meters-api] | Vancouver metered parking, rates, time limits and restriction fields. Misses unmetered curbs and private docks. | Point. The City identifies `meter_id` as the system key. Keep `object_id` and `parking_zone_feature_id` when supplied. | Weekly. 2026-12-21 |
| [Lanes][lanes] · [`lanes`][lanes-api] | City alley centrelines split at intersections. No commercial designation or access evidence. | LineString. `std_street` and `from_hundred_block` are labels. No documented unique segment ID. | Weekly. 2026-11-02 |
| [Public streets][streets] · [`public-streets`][streets-api] | City street network for block context. Centreline position cannot locate a curb or identify a side of the street. | LineString or MultiLineString. `hblock` and `streetuse` describe segments. No documented unique ID. | Weekly. 2026-11-02 |
| [Property addresses][addresses] · [`property-addresses`][addresses-api] | Primary parcel labels used in VanMap. Some repeat and others are absent. An address cannot locate an entrance. | Point. Retain `p_parcel_id` and `site_id` for matching. Check duplicates before linking buildings. | Weekly. 2026-12-21 |
| [Truck routes][routes] · [`truck-routes`][routes-api] | Designated routes along approximate street centrelines. Provides approach context only. | MultiLineString. `type` classifies routes. No documented unique segment ID. | Infrequent, no fixed interval. 2020-11-19 |

The [portal's default delivery CRS][crs] is WGS 84 (EPSG:4326). Use
`geom` in longitude, latitude order for GeoJSON, preserving the full shape.
The `geo_point_2d` display field would lose line and polygon extents. The
original survey CRS is unspecified here. Confirm the delivered CRS before use,
especially for alternate exports. Use NAD83 / UTM zone 10N (EPSG:26910) for
local distances. Hold ambiguous geometry for review.

A weekly extract does not guarantee a recent field survey. Check the latest
modification date and schema again before acquisition. Where an ID is missing
or unstable, keep a reference to the exact snapshot and row for review.
Do not use labels, coordinates or source IDs as LoadMap UUIDs.

## Downtown study area

The agreed study area is the City's [Downtown planning area][downtown] alone. The
[name check][area-count] returned one `name = 'Downtown'` feature. Use its
entire `geom` polygon, including any holes, as the reference for future
spatial checks. This definition keeps the separately listed West End outside
the study area and avoids guessing a rectangle or a neighbourhood radius.

For a future spatial check, record the boundary version and checksum. Stop if
the selection is missing, duplicated, empty, invalid or of an unexpected type.
Keep the polygon separate from the Point and LineString location tables.

- Include points and lines strictly inside the polygon for study. Exclude
  disjoint features from the study while retaining the original evidence.
- Flag features touching or crossing the boundary, or with conflicting area
  labels, for review. Preserve the original line without clipping or snapping.
  A street centreline alone cannot settle which curb is inside.
- Treat missing geometry or an uncertain CRS as unresolved. The portal's area
  label can narrow a sample, but cannot replace the spatial check.

## What the meter labels establish

For `local_area = 'Downtown'`, the [grouped API query][counts] returned the
following values in `prohibition_1_zone`. Counts describe this snapshot and
can change. LM-002 used aggregates only.

| Source label | Rows | Distinct meter IDs | Distinct non-null parking zone feature IDs |
| --- | ---: | ---: | ---: |
| `LOADING ZONE` | 24 | 24 | 0 |
| `CVLZ` | 55 | 55 | 0 |

Neither label appeared in the [second restriction field][second] for Downtown.
The City describes block-face coverage while the API reports Points. Its
[change log][changes] records API and field changes in January and July 2026.
The [VanMap layer][meter-layer] also reports Points and supplies no coded
domain explaining either zone field. Keep `CVLZ` verbatim pending confirmation.
The counts cannot establish how many distinct loading zones exist.

The City's [loading and passenger zone guidance][loading] distinguishes
regular, passenger and commercial uses. Its [commercial lane guidance][commercial]
explains why signage alone can be incomplete downtown. These are references for
human review. Neither page provides feature geometry or a per-location schedule.
Seek current City evidence or reviewed field observations for the actual curb
extent, applicable signs, times, exceptions and eligible vehicles. Leave access
and rules unknown until supported.

## First sample for LM-003

Select **Parking meters** for a small test of provenance, point geometry
and raw restriction fields. It has a documented meter key and a literal
loading label. The other layers offer geographic context only. Starting with
one explicit label avoids interpreting an undocumented abbreviation.

LM-003 [preserved one JSON page](../data/bronze/README.md) from the following
endpoint with these parameters, retaining all source fields.

`GET https://opendata.vancouver.ca/api/explore/v2.1/catalog/datasets/parking-meters/records`

| Parameter | Value |
| --- | --- |
| `where` | `local_area='Downtown' AND prohibition_1_zone='LOADING ZONE' AND meter_id IS NOT NULL` |
| `order_by` | `meter_id ASC` |
| `limit` | `5` |
| `offset` | `0` |

Check that the filter still yields enough unique keys. If the schema, licence,
or labels change, or the response lacks five distinct nonblank IDs and usable
Points, report the discrepancy without broadening the request. Record the
exact query, UTC retrieval time, dataset modification date, source keys,
CRS, licence evidence and SHA-256 alongside the unchanged response in
ignored Bronze storage. Keep both restriction groups, overrides and nulls
intact. The sample is for investigation only. No boundary acquisition,
location import, rule inference or publication is part of this selection.

## Licence and attribution

All six metadata entries list the [Open Government Licence – Vancouver][licence].
The licence permits reuse and adaptation, including commercial use. None of
the six specified a separate attribution in `metas.default.attributions`.
Credit the City of Vancouver, identify the dataset and version, link the
licence where possible, and use the following default notice unless the City
specifies another attribution at acquisition or release.

> Contains information licensed under the [Open Government Licence – Vancouver][licence].

The licence provides no warranty or endorsement. It excludes personal
information, inaccessible records, official marks and rights the City cannot
grant. Check third-party material separately. Keep the project's MIT software
licence separate from data rights. Follow the [review protocol](data_collection.md)
before any release.

[catalogue]: https://opendata.vancouver.ca/api/explore/v2.1/catalog/datasets?select=dataset_id&order_by=dataset_id&limit=100&offset=0
[vanmap]: https://maps.vancouver.ca/portal/apps/sites/
[areas]: https://opendata.vancouver.ca/explore/assets/local-area-boundary/
[areas-api]: https://opendata.vancouver.ca/api/explore/v2.1/catalog/datasets/local-area-boundary
[meters]: https://opendata.vancouver.ca/explore/assets/parking-meters/
[meters-api]: https://opendata.vancouver.ca/api/explore/v2.1/catalog/datasets/parking-meters
[lanes]: https://opendata.vancouver.ca/explore/assets/lanes/
[lanes-api]: https://opendata.vancouver.ca/api/explore/v2.1/catalog/datasets/lanes
[streets]: https://opendata.vancouver.ca/explore/assets/public-streets/
[streets-api]: https://opendata.vancouver.ca/api/explore/v2.1/catalog/datasets/public-streets
[addresses]: https://opendata.vancouver.ca/explore/assets/property-addresses/
[addresses-api]: https://opendata.vancouver.ca/api/explore/v2.1/catalog/datasets/property-addresses
[routes]: https://opendata.vancouver.ca/explore/assets/truck-routes/
[routes-api]: https://opendata.vancouver.ca/api/explore/v2.1/catalog/datasets/truck-routes
[crs]: https://opendata.vancouver.ca/pages/portal-news/
[downtown]: https://opendata.vancouver.ca/explore/assets/local-area-boundary/?refine.name=Downtown
[area-count]: https://opendata.vancouver.ca/api/explore/v2.1/catalog/datasets/local-area-boundary/records?select=count%28%2A%29%20as%20n&where=name%3D%27Downtown%27&limit=1
[counts]: https://opendata.vancouver.ca/api/explore/v2.1/catalog/datasets/parking-meters/records?select=prohibition_1_zone%2C%20count%28%2A%29%20as%20n%2C%20count%28distinct%20meter_id%29%20as%20ids%2C%20count%28distinct%20parking_zone_feature_id%29%20as%20zones&where=local_area%3D%27Downtown%27%20AND%20prohibition_1_zone%20in%20%28%27LOADING%20ZONE%27%2C%27CVLZ%27%29&group_by=prohibition_1_zone&limit=2
[second]: https://opendata.vancouver.ca/api/explore/v2.1/catalog/datasets/parking-meters/records?select=prohibition_2_zone,count%28%2A%29%20as%20n&where=local_area%3D%27Downtown%27&group_by=prohibition_2_zone&limit=100
[changes]: https://opendata.vancouver.ca/api/explore/v2.1/catalog/datasets/open-data-change-log/records?refine=datasetids%3Aparking-meters&order_by=logdate%20desc&limit=5
[meter-layer]: https://maps.vancouver.ca/server/rest/services/GDH/paMeter/MapServer/1?f=json
[loading]: https://vancouver.ca/streets-transportation/loading-and-passenger-zones.aspx
[commercial]: https://vancouver.ca/streets-transportation/commercial-loading-zones-and-lanes.aspx
[licence]: https://opendata.vancouver.ca/pages/licence/
