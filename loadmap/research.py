"""Validate and join LM-014 through LM-016 for a local, read-only research map."""

from collections import Counter, defaultdict
from datetime import date
import json
import math
import re
from uuid import UUID

from shapely import contains_properly
from shapely.geometry import shape

from loadmap.validation import geometry_error


def geometry(raw, kinds, area=None):
    if isinstance(raw, dict) and raw.get("type") == "Feature":
        raw = raw.get("geometry")
    if (not isinstance(raw, dict) or raw.keys() != {"type", "coordinates"}
            or raw["type"] not in kinds):
        raise ValueError("Unexpected geometry")
    kind, coords = raw["type"], raw["coordinates"]
    if kind in ("Polygon", "MultiPolygon", "MultiLineString"):
        if not isinstance(coords, list) or not coords:
            raise ValueError("Missing geometry parts")
        for part in coords:
            child = "Polygon" if kind == "MultiPolygon" else "LineString"
            geometry({"type": child, "coordinates": part}, {child})
            if kind == "Polygon" and part[0] != part[-1]:
                raise ValueError("Unclosed boundary")
    elif geometry_error(json.dumps(raw), "street"):
        raise ValueError("Invalid coordinates")
    g = shape(raw)
    if g.is_empty or not g.is_valid or (area is not None and not contains_properly(area, g)):
        raise ValueError("Invalid or non-interior research geometry")
    return raw, g


def text(value):
    if not isinstance(value, str) or not value.strip() or not value.isprintable() or len(value) > 350:
        raise ValueError("Invalid display label")
    return value


def amount(n, maximum=None):
    if (type(n) not in (float, int) or not math.isfinite(n) or n < 0
            or (maximum is not None and n > maximum)):
        raise ValueError("Invalid measurement")
    return n


def record(p):
    if p["access"] != "unknown" or p["verification"] != "unverified":
        raise ValueError("Only unverified evidence with unknown access is supported")
    return str(UUID(p["review_id"]))


def streets(data):
    boundary, = data["boundary"]
    if boundary["name"] != "Downtown":
        raise ValueError("Expected Downtown")
    outline, area = geometry(boundary["geom"], {"Polygon"})
    roads = []
    for r in data["streets"]:
        obj, line = geometry(r["geom"], {"LineString", "MultiLineString"})
        if contains_properly(area, line):
            roads.append({"name": re.sub(r"^\d+(?:-\d+)? ", "", text(r["hblock"])), "geometry": obj})
    if not roads:
        raise ValueError("Missing street context")
    return outline, area, roads


def loading(data, area):
    posts, blocks = [], {}
    block_names = set()
    for row in data["blocks"]:
        key = record(row)
        start, end = (date.fromisoformat(row[k]) for k in ("first", "last"))
        if (key in blocks or row["block"] in block_names
                or not date(2026, 1, 1) <= start <= end <= date(2026, 9, 30)
                or int(row["tickets"]) < 1 or int(row["nearby_cvlz_posts"]) < 0):
            raise ValueError("Invalid ticket summary")
        block_names.add(row["block"])
        blocks[key] = {"id": key, "kind": "tickets", "name": text(row["block"]),
                       "tickets": int(row["tickets"]), "first": start.isoformat(), "last": end.isoformat(),
                       "nearby": int(row["nearby_cvlz_posts"]),
                       "geometry": {"type": "GeometryCollection", "geometries": []}}
    for item in data["loading"]:
        p, raw = item["properties"], item["geometry"]
        key = record(p)
        if p["kind"] == "ticket_block_segment":
            if key not in blocks or blocks[key]["name"] != p["block"]:
                raise ValueError("Ticket geometry does not match a block")
            obj, _ = geometry(raw, {"LineString", "MultiLineString"}, area)
            blocks[key]["geometry"]["geometries"].append(obj)
        elif p["kind"] == "meter_post" and p["label"] in ("CVLZ", "LOADING ZONE"):
            obj, point = geometry(raw, {"Point"}, area)
            if point.x != p["longitude"] or point.y != p["latitude"] or type(p["post"]) is not int:
                raise ValueError("Inconsistent meter geometry or post")
            distance = p["centreline_m"]
            if (bool(p["near_block"]) != (distance is not None)
                    or p["near_ticket_block"] is not (p["near_block"] in block_names)):
                raise ValueError("Inconsistent block reference")
            posts.append({"id": key, "kind": "cvlz" if p["label"] == "CVLZ" else "general",
                          "name": "Post " + str(p["post"]), "label": p["label"],
                          "meters": text(p["meter_ids"]), "flags": text(p["flags"]) if p["flags"] else "",
                          "block": text(p["near_block"]) if p["near_block"] else "",
                          "metres": amount(distance, 20) if distance is not None else None,
                          "geometry": obj})
        else:
            raise ValueError("Unexpected loading feature")
    if len({p["name"] for p in posts}) != len(posts):
        raise ValueError("Duplicate meter post")
    nearby = Counter(p["block"] for p in posts if p["kind"] == "cvlz" and not p["flags"])
    for b in blocks.values():
        if not b["geometry"]["geometries"] or b["nearby"] != nearby[b["name"]]:
            raise ValueError("Missing segments or inconsistent CVLZ count")
    return posts, list(blocks.values())


def lane(item, area):
    p = item["properties"]
    obj, _ = geometry(item["geometry"], {"LineString"}, area)
    if type(p["source_row"]) is not int or p["source_row"] < 1:
        raise ValueError("Invalid segment reference")
    return {"id": record(p), "kind": "lanes", "name": text(p["block"]) + " " + text(p["street"]),
            "row": p["source_row"], "length": amount(p["length_m"]),
            "ends": [text(p[s]) if p[s] else None for s in ("near_a", "near_b")], "geometry": obj}


def activity(raw, total):
    uses = {}
    for part in text(raw).split(" | "):
        match = re.fullmatch(r"(Office|Retail|Food service|Wholesale & storage|Hotel) \(([1-9][0-9]*)\)", part)
        if not match or match[1] in uses:
            raise ValueError("Unknown or repeated activity")
        uses[match[1]] = int(match[2])
    if type(total) is not int or sum(uses.values()) != total:
        raise ValueError("Commercial activity count mismatch")
    return uses


def reference(p, field, index):
    ref, label, distance = (p[field + suffix] for suffix in ("_review_id", "_label", "_m"))
    if ref is None and label is None and distance is None:
        return None
    target = index.get(ref)
    if not target or target.get("flags") or target.get("label", target["name"]) != label:
        raise ValueError("Broken or flagged address reference")
    return {"id": ref, "metres": amount(distance, 50)}


def buildings(data, area, lanes, posts):
    by_lane, by_post = ({r["id"]: r for r in layer} for layer in (lanes, posts))
    historical = defaultdict(list)
    for row in data["outlines"]:
        historical[row["parcel_id"], row["outline_id"]].append(row["geom"])
    addresses, outlines, ranks, ranked_ids = [], [], set(), set()
    for item in data["addresses"]:
        p = item["properties"]
        key = record(p)
        obj, point = geometry(item["geometry"], {"Point"}, area)
        if point.x != p["longitude"] or point.y != p["latitude"]:
            raise ValueError("Inconsistent address point")
        near_lane = reference(p, "lane", by_lane)
        near_post = reference(p, "meter", by_post)
        if not (near_lane or near_post):
            raise ValueError("Missing proximity evidence")
        rank, outline_id, name = p["rank"], p["outline_2015"], text(p["address"])
        if rank is not None:
            if (type(rank) is not int or rank in ranks or outline_id in ranked_ids
                    or outline_id is None or not near_lane or not near_post):
                raise ValueError("Invalid shortlist entry")
            ranks.add(rank)
            ranked_ids.add(outline_id)
        addresses.append({"id": key, "name": name, "kind": "addresses", "geometry": obj,
                          "rank": rank, "uses": activity(p["activity"], p["licences"]),
                          "licences": p["licences"], "lane": near_lane, "post": near_post})
        if outline_id is not None:
            matches = []
            for raw in historical[p["parcel"], outline_id]:
                footprint, polygon = geometry(raw, {"Polygon", "MultiPolygon"})
                if contains_properly(polygon, point) and contains_properly(area, polygon):
                    matches.append(footprint)
            if len(matches) != 1:
                raise ValueError("Ambiguous or missing historical footprint")
            outlines.append({"id": "shape-" + key, "kind": "outlines", "name": name,
                             "geometry": matches[0], "address": key})
    if len(ranks) > 20 or ranks != set(range(1, len(ranks) + 1)):
        raise ValueError("Unexpected shortlist ranks")
    return addresses, outlines


def build(data):
    boundary, area, roads = streets(data)
    posts, blocks = loading(data, area)
    lanes = [lane(r, area) for r in data["lanes"]]
    if len({r["row"] for r in lanes}) != len(lanes):
        raise ValueError("Duplicate lane segment")
    addresses, outlines = buildings(data, area, lanes, posts)
    items = addresses + lanes + posts + blocks + outlines
    if len({r["id"] for r in items}) != len(items):
        raise ValueError("Duplicate research record")
    counts = dict(Counter(item["kind"] for item in items))
    counts.update(streets=len(roads), shortlist=sum(bool(a["rank"]) for a in addresses),
                  both=sum(bool(a["lane"] and a["post"]) for a in addresses),
                  first_checks=sum(bool(b["nearby"]) for b in blocks),
                  tickets_issued=sum(b["tickets"] for b in blocks))
    return {"boundary": boundary, "streets": roads, "items": items, "counts": counts}
