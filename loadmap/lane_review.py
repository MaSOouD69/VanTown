"""Build a read-only inventory of City lane centrelines for field review."""

from collections import Counter
import json
import re
from uuid import NAMESPACE_URL, uuid5

import geopandas as gpd
from shapely import contains_properly
from shapely.geometry import Point, shape

from loadmap.validation import geometry_error


def geometry(obj, kinds):
    if isinstance(obj, dict) and obj.get("type") == "Feature":
        obj = obj.get("geometry")
    if (not isinstance(obj, dict) or obj.keys() != {"type", "coordinates"}
            or obj["type"] not in kinds):
        raise ValueError("Missing or unexpected City geometry")
    kind, coords = obj["type"], obj["coordinates"]
    if kind in ("Polygon", "MultiLineString"):
        if not isinstance(coords, list) or not coords:
            raise ValueError("No geometry parts")
        for part in coords:
            geometry({"type": "LineString", "coordinates": part}, {"LineString"})
            if kind == "Polygon" and part[0] != part[-1]:
                raise ValueError("Open boundary ring")
    elif geometry_error(json.dumps(obj), "street"):
        raise ValueError("Invalid 2D geometry")
    feature = shape(obj)
    if feature.is_empty or not feature.is_valid:
        raise ValueError("Invalid City geometry")
    return obj, feature


def downtown(rows, box):
    if not isinstance(rows, list) or len(rows) != 1 or rows[0]["name"] != "Downtown":
        raise ValueError("Expected a single Downtown planning area")
    boundary, area = geometry(rows[0]["geom"], {"Polygon"})
    x0, y0, x1, y1 = area.bounds
    if not (box[0] < x0 < x1 < box[2] and box[1] < y0 < y1 < box[3]):
        raise ValueError("Request window must cover the Downtown polygon")
    return boundary, area


def label(value):
    if (not isinstance(value, str) or not value.strip() or not value.isprintable()
            or value.strip()[0] in "=+-@" or len(value) > 120):
        raise ValueError("Missing or unsafe source label")
    return value


def end_reference(point, streets, names, interior):
    """A street name near an endpoint gives orientation only. No network snapping."""
    indices = streets.sindex.query(point, predicate="dwithin", distance=3)
    matches = {names[i] for i in indices}
    if len(matches) == 1 and all(interior[i] for i in indices):
        return matches.pop()
    return None


def build(data, box, lane_digest):
    boundary, area = downtown(data["boundary"], box)
    roads, shapes, names, interior = [], [], [], []
    for row in data["streets"]:
        obj, road = geometry(row["geom"], {"LineString", "MultiLineString"})
        name = re.sub(r"^\d+(?:-\d+)? ", "", label(row["hblock"]))
        shapes.append(road)
        names.append(name)
        interior.append(contains_properly(area, road))
        if interior[-1]:
            roads.append({"name": name, "geometry": obj})
    if not roads:
        raise ValueError("Missing Downtown street context")

    # A City block label can name several different segments. Retain each original row.
    lines = [geometry(row["geom"], {"LineString"}) for row in data["lanes"]]
    frequencies = Counter(g.normalize().wkb for _, g in lines)
    lanes, held, outside = [], [], 0
    for index, (row, (obj, line)) in enumerate(zip(data["lanes"], lines, strict=True), 1):
        if area.disjoint(line):
            outside += 1
            continue
        street = label(row["std_street"])
        block = label(row["from_hundred_block"])
        if not re.fullmatch(r"[0-9]+", block):
            raise ValueError("Unexpected lane block")
        props = {
            "review_id": str(uuid5(NAMESPACE_URL, f"loadmap:lm015:{lane_digest}:{index}")),
            "source_row": index, "source_sha256": lane_digest,
            "street": street, "block": block, "verification": "unverified", "access": "unknown",
        }
        if not contains_properly(area, line):
            held.append({**props, "reason": "Touches or crosses Downtown boundary"})
        elif frequencies[line.normalize().wkb] > 1:
            held.append({**props, "reason": "Repeated geometry"})
        else:
            lanes.append({"type": "Feature", "geometry": obj, "properties": props})
            shapes.append(line)
    if not lanes:
        raise ValueError("No distinct interior lane segments")

    projected = gpd.GeoSeries(shapes, crs=4326).to_crs(26910)
    streets = projected.iloc[:len(names)]
    lengths = []
    for feature, line in zip(lanes, projected.iloc[len(names):], strict=True):
        lengths.append(line.length)
        props = feature["properties"]
        props["length_m"] = round(line.length, 1)
        for key, pos in (("near_a", 0), ("near_b", -1)):
            props[key] = end_reference(Point(line.coords[pos]), streets, names, interior)
    lanes.sort(key=lambda f: (f["properties"]["street"], int(f["properties"]["block"]),
                              f["properties"]["source_row"]))
    return {
        "boundary": boundary, "streets": roads, "lanes": lanes, "held": held,
        "counts": {"segments": len(lanes), "length_m": round(sum(lengths), 1),
                   "held": len(held), "outside": outside, "source_rows": len(lines)},
    }
