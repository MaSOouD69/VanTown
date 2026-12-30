"""Local, noncanonical commercial address review for LM-016."""

from collections import Counter, defaultdict
import json
import re
from uuid import NAMESPACE_URL, uuid5

import geopandas as gpd
from shapely import contains_properly
from shapely.geometry import shape

from loadmap.validation import geometry_error

RADIUS_M = 50
LIMIT = 20


def geometry(obj, kinds):
    if isinstance(obj, dict) and obj.get("type") == "Feature":
        obj = obj.get("geometry")
    if (not isinstance(obj, dict) or obj.keys() != {"type", "coordinates"}
            or obj["type"] not in kinds):
        raise ValueError("Missing or unexpected City geometry")
    kind, coords = obj["type"], obj["coordinates"]
    if kind in ("Polygon", "MultiLineString", "MultiPolygon"):
        if not isinstance(coords, list) or not coords:
            raise ValueError("Missing geometry parts")
        for part in coords:
            child = "Polygon" if kind == "MultiPolygon" else "LineString"
            geometry({"type": child, "coordinates": part}, {child})
            if kind == "Polygon" and part[0] != part[-1]:
                raise ValueError("Open polygon ring")
    elif geometry_error(json.dumps(obj), "street"):
        raise ValueError("Invalid 2D geometry")
    feature = shape(obj)
    if feature.is_empty or not feature.is_valid:
        raise ValueError("Invalid City geometry")
    return obj, feature


def safe(value):
    if (not isinstance(value, str) or not value.strip() or not value.isprintable()
            or value.strip()[0] in "=+-@" or len(value) > 120):
        raise ValueError("Missing or unsafe City label")
    return value.strip()


def address(number, street):
    number = safe(number)
    if not re.fullmatch(r"[0-9]+", number):
        raise ValueError("Unexpected civic number")
    if isinstance(street, str):
        street = street.replace("\u00a0", " ")
    return number + " " + " ".join(safe(street).upper().split())


def context_layers(context):
    area_rows = context["boundary"]
    if len(area_rows) != 1 or area_rows[0]["name"] != "Downtown":
        raise ValueError("Expected one Downtown boundary")
    boundary, area = geometry(area_rows[0]["geom"], {"Polygon"})
    streets, lanes, meters, blocks = [], [], [], []
    for row in context["streets"]:
        obj, street = geometry(row["geom"], {"LineString", "MultiLineString"})
        if contains_properly(area, street):
            streets.append({"name": re.sub(r"^\d+(?:-\d+)? ", "", safe(row["hblock"])), "geometry": obj})

    for source in ("lanes", "loading"):
        for item in context[source]:
            p = item["properties"]
            if p["access"] != "unknown" or p["verification"] != "unverified":
                raise ValueError("Unexpected prior evidence status")
            kind = "lane" if source == "lanes" else p["kind"]
            if kind == "lane":
                allowed, layer = {"LineString"}, lanes
                name = address(p["block"], p["street"])
            elif kind == "meter_post" and p["label"] in ("LOADING ZONE", "CVLZ"):
                if p["flags"]:
                    continue
                allowed, layer, name = {"Point"}, meters, p["label"]
            elif kind == "ticket_block_segment":
                allowed, layer, name = {"LineString", "MultiLineString"}, blocks, safe(p["block"])
            else:
                raise ValueError("Unexpected prior evidence kind")
            obj, g = geometry(item["geometry"], allowed)
            if not contains_properly(area, g):
                raise ValueError("Prior evidence crosses Downtown boundary")
            layer.append({"geometry": obj, "label": name, "id": safe(p["review_id"])})
    for layer in (lanes, meters):
        if not layer or len({row["id"] for row in layer}) != len(layer):
            raise ValueError("Missing or duplicate lane or meter reference")
        layer.sort(key=lambda row: row["id"])
    return area, {"boundary": boundary, "streets": streets, "lanes": lanes,
                  "meters": meters, "blocks": blocks}


def match_addresses(data, area, categories):
    activity = defaultdict(Counter)
    licence_ids = set()
    for row in data["licences"]:
        key = safe(row["licencersn"])
        if key in licence_ids or row["businesstype"] not in categories:
            raise ValueError("Duplicate licence key or unexpected activity")
        licence_ids.add(key)
        activity[address(row["house"], row["street"])][categories[row["businesstype"]]] += 1

    by_address, outlines = defaultdict(list), defaultdict(list)
    for row in data["addresses"]:
        if row["civic_number"] and row["std_street"]:
            by_address[address(row["civic_number"], row["std_street"])].append(row)
    for row in data["outlines"]:
        obj, poly = geometry(row["geom"], {"Polygon", "MultiPolygon"})
        if type(row["outline_id"]) is not int or row["outline_id"] < 1:
            raise ValueError("Missing outline identifier")
        outlines[safe(row["parcel_id"])].append((row["outline_id"], obj, poly))

    candidates, held = [], []
    for name, counts in sorted(activity.items()):
        matches = by_address[name]
        if not matches:
            held.append({"address": name, "reason": "No exact primary address"})
            continue
        if len(matches) != 1 or not matches[0]["site_id"] or not matches[0]["p_parcel_id"]:
            held.append({"address": name, "reason": "Ambiguous address or missing site key"})
            continue
        row = matches[0]
        point, location = geometry(row["geom"], {"Point"})
        if not contains_properly(area, location):
            held.append({"address": name, "reason": "Outside or touching Downtown boundary"})
            continue
        parcel = safe(row["p_parcel_id"])
        possible = [(key, obj) for key, obj, poly in outlines[parcel]
                    if contains_properly(area, poly) and contains_properly(poly, location)]
        key, outline = possible[0] if len(possible) == 1 else (None, None)
        candidates.append({
            "id": str(uuid5(NAMESPACE_URL, f"loadmap:lm016:{parcel}:{name}")),
            "address": name, "parcel": parcel, "site": safe(row["site_id"]),
            "point": point, "outline_id": key, "outline": outline, "uses": dict(sorted(counts.items())),
            "licences": sum(counts.values()), "access": "unknown", "verification": "unverified",
        })
    return candidates, held


def distances(candidates, layers):
    """Return straight-line hints from the exact address point, before any rounding."""
    shapes = [shape(c["point"]) for c in candidates]
    for name in ("lanes", "meters"):
        shapes.extend(shape(item["geometry"]) for item in layers[name])
    projected = gpd.GeoSeries(shapes, crs=4326).to_crs(26910)
    start = len(candidates)
    for name, field in (("lanes", "lane"), ("meters", "meter")):
        layer = layers[name]
        features = projected.iloc[start:start+len(layer)]
        for i, c in enumerate(candidates):
            d = features.distance(projected.iloc[i])
            index = int(d.argmin())
            metres = float(d.iloc[index])
            c[field] = None
            if metres <= RADIUS_M:
                c[field] = {"id": layer[index]["id"], "label": layer[index]["label"],
                            "metres": round(metres, 1)}
        start += len(layer)


def shortlist(rows):
    """One representative per historical outline. Never merge addresses or licence counts."""
    both = [r for r in rows if r["lane"] and r["meter"] and r["outline_id"] is not None]
    ordered = sorted(both, key=lambda r: (-r["licences"], max(r["lane"]["metres"], r["meter"]["metres"]),
                                          r["address"]))
    seen = set()
    for row in ordered:
        if len(seen) == LIMIT:
            break
        if row["outline_id"] not in seen:
            seen.add(row["outline_id"])
            row["rank"] = len(seen)


def build(data, context, categories):
    area, layers = context_layers(context)
    matched, held = match_addresses(data, area, categories)
    distances(matched, layers)
    rows = [r for r in matched if r["lane"] or r["meter"]]
    if not rows:
        raise ValueError("No nearby primary addresses. Review the snapshot.")
    shortlist(rows)
    rows.sort(key=lambda r: (r.get("rank", LIMIT+1), -r["licences"], r["address"]))
    counts = {
        "licences": len(data["licences"]), "licence_addresses": len(matched) + len(held),
        "unresolved": dict(Counter(h["reason"] for h in held)),
        "matched": len(matched), "beyond_radius": len(matched)-len(rows),
        "nearby": len(rows), "lane": sum(r["lane"] is not None for r in rows),
        "meter": sum(r["meter"] is not None for r in rows),
        "both": sum(bool(r["lane"] and r["meter"]) for r in rows),
        "both_with_outline": sum(bool(r["lane"] and r["meter"] and r["outline"]) for r in rows),
        "shortlist": sum("rank" in r for r in rows),
    }
    return {"rows": rows, "held": held, "counts": counts, "layers": layers, "radius": RADIUS_M}
