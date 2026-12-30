"""LM-014. Build local evidence layers, without inferring curb extents or access."""

from collections import Counter, defaultdict
from datetime import date
import math
import re
from uuid import NAMESPACE_URL, uuid5

import geopandas as gpd
from shapely import contains_properly
from shapely.geometry import Point, mapping, shape


LABELS = {"CVLZ", "LOADING ZONE"}


def geometry(row, kinds):
    obj = row["geom"]
    if isinstance(obj, dict) and obj.get("type") == "Feature":
        obj = obj["geometry"]
    if not isinstance(obj, dict) or obj.get("type") not in kinds or obj.keys() != {"type", "coordinates"}:
        raise ValueError("Unexpected City geometry")

    def check(coords):
        if not isinstance(coords, list) or not coords:
            raise ValueError("Missing coordinates")
        if isinstance(coords[0], list):
            for part in coords:
                check(part)
        elif (len(coords) != 2 or any(type(v) not in (int, float) or not math.isfinite(v)
                                      for v in coords)
              or abs(coords[0]) > 180 or abs(coords[1]) > 90):
            raise ValueError("Expected finite 2D longitude and latitude")

    check(obj["coordinates"])
    if obj["type"] in ("Polygon", "MultiPolygon"):
        polygons = [obj["coordinates"]] if obj["type"] == "Polygon" else obj["coordinates"]
        if any(len(ring) < 4 or ring[0] != ring[-1] for poly in polygons for ring in poly):
            raise ValueError("Expected closed polygon rings")
    result = shape(obj)
    if result.is_empty or not result.is_valid or mapping(result)["type"] != obj["type"]:
        raise ValueError("Invalid City geometry")
    return result


def text(value):
    if (not isinstance(value, str) or not value.strip() or not value.isprintable()
            or value.strip()[0] in "=+-@" or len(value) > 120):
        raise ValueError("Unexpected source label")
    return value


def downtown(rows, envelope):
    if len(rows) != 1 or rows[0]["name"] != "Downtown":
        raise ValueError("Expected one Downtown boundary")
    area = geometry(rows[0], {"Polygon", "MultiPolygon"})
    west, south, east, north = envelope
    x0, y0, x1, y1 = area.bounds
    if not (west < x0 < x1 < east and south < y0 < y1 < north):
        raise ValueError("Query envelope does not cover Downtown")
    return area


def block_index(data, area):
    """Keep every segment. A ticket group must resolve to one complete interior block."""
    counts = {}
    for row in data["segment-counts"]:
        key = row["hblock"]
        if key in counts or type(row["n"]) is not int or row["n"] < 1:
            raise ValueError("Invalid street totals")
        counts[key] = row["n"]
    roads = defaultdict(list)
    for row in data["streets"]:
        key = text(row["hblock"])
        roads[key].append(geometry(row, {"LineString", "MultiLineString"}))
    inside, edges, ranges = {}, set(), defaultdict(list)
    for key, lines in roads.items():
        if len(lines) > counts.get(key, 0):
            raise ValueError("Inconsistent street segments")
        if all(area.disjoint(g) for g in lines):
            continue
        if len(lines) == counts[key] and all(contains_properly(area, g) for g in lines):
            inside[key] = lines
        else:
            edges.add(key)
        match = re.fullmatch(r"(\d+)-(\d+) (.+)", key)
        if match:
            start, end, street = match.groups()
            ranges[street].append((int(start), int(end), key))
    return roads, inside, edges, ranges


def ticket_blocks(rows, roads, inside, edges, ranges):
    blocks, held, seen = [], [], set()
    excluded = Counter()
    for row in rows:
        number, street, n = row["block"], text(row["street"]), row["n"]
        first, last = (date.fromisoformat(row[k][:10]) for k in ("first", "last"))
        key = f"{number} {street}"
        if (type(number) is not int or number < 0 or number % 100 or key in seen
                or type(n) is not int or n < 1
                or not date(2026, 1, 1) <= first <= last <= date(2026, 9, 30)):
            raise ValueError("Invalid or duplicate ticket group")
        seen.add(key)
        broad = [label for lo, hi, label in ranges.get(street, []) if lo <= number <= hi]
        if key in edges or broad:
            reason = "Boundary or incomplete block" if key in edges else "Wider street range"
            held.append(dict(block=key, tickets=n, reason=reason, street_range=" | ".join(broad)))
        elif key in inside:
            blocks.append(dict(block=key, tickets=n, first=first.isoformat(), last=last.isoformat()))
        else:
            excluded["outside" if key in roads else "no_exact_match_in_window"] += 1
    return sorted(blocks, key=lambda b: (-b["tickets"], b["block"])), held, dict(excluded)


def meter_posts(rows, area):
    seen, groups, excluded = set(), defaultdict(list), Counter()
    for row in rows:
        key = text(row["meter_id"])
        post = row["post_feature_id"]
        labels = {row["prohibition_1_zone"], row["prohibition_2_zone"]} & LABELS
        if key in seen or not labels or type(post) is not int or post <= 0:
            raise ValueError("Invalid or duplicate meter key, post or restriction")
        seen.add(key)
        point = geometry(row, {"Point"})
        if not area.contains(point) or row["local_area"] != "Downtown":
            if area.disjoint(point) and row["local_area"] and row["local_area"] != "Downtown":
                excluded["outside"] += 1
            else:
                excluded["boundary_or_area_conflict"] += 1
            continue
        groups[post].append((row, point, labels))

    posts = []
    for post, items in sorted(groups.items()):
        _, point, labels = items[0]
        if len(labels) != 1 or any(p != point or tags != labels for _, p, tags in items):
            raise ValueError("Conflicting post positions or labels require review")
        flags = set()
        for r, _, _ in items:
            if r["service_status"] != "In Service":
                flags.add("Check service status")
            if r["prohibition_override"] != "No":
                flags.add("Check override")
            for key in ("prohibition_1_zone", "prohibition_2_zone"):
                if r[key] and r[key] not in LABELS:
                    flags.add("Other label: " + text(r[key]))
        posts.append(dict(post=post, label=next(iter(labels)), records=len(items),
                          meter_ids=" | ".join(sorted(r["meter_id"] for r, _, _ in items)),
                          longitude=point.x, latitude=point.y, flags=" | ".join(sorted(flags))))
    return posts, dict(excluded)


def nearby(posts, roads, inside):
    """A conservative search hint. Keep all edges in the competition for closest street."""
    labels = [key for key, lines in roads.items() for _ in lines]
    shapes = [g for lines in roads.values() for g in lines]
    shapes.extend(Point(p["longitude"], p["latitude"]) for p in posts)
    projected = gpd.GeoSeries(shapes, crs=4326).to_crs(26910)
    lines = projected.iloc[:len(labels)]
    for post, point in zip(posts, projected.iloc[len(labels):], strict=True):
        dist = lines.distance(point).groupby(labels).min().sort_values()
        key = dist.index[0]
        if key not in inside or dist.iloc[0] > 20 or (len(dist) > 1 and dist.iloc[1] - dist.iloc[0] < 5):
            post.update(near_block="", centreline_m=None)
        else:
            post.update(near_block=key, centreline_m=round(float(dist.iloc[0]), 1))


def build(data, envelope):
    area = downtown(data["boundary"], envelope)
    roads, inside, edges, ranges = block_index(data, area)
    blocks, held, ticket_exclusions = ticket_blocks(data["blocks"], roads, inside, edges, ranges)
    posts, meter_exclusions = meter_posts(data["meters"], area)
    if not blocks or not posts:
        raise ValueError("No usable Downtown blocks or posts. Check the sources.")
    nearby(posts, roads, inside)
    ticket_keys = {r["block"] for r in blocks}
    nearby_cvlz = Counter(p["near_block"] for p in posts if p["label"] == "CVLZ" and not p["flags"])
    for block in blocks:
        block["nearby_cvlz_posts"] = nearby_cvlz[block["block"]]
    for post in posts:
        post["near_ticket_block"] = post["near_block"] in ticket_keys
    for name, rows, key in (("block", blocks, "block"), ("post", posts, "post"), ("hold", held, "block")):
        for row in rows:
            row["review_id"] = str(uuid5(NAMESPACE_URL, f"loadmap:lm014:{name}:{row[key]}"))
            row.update(verification="unverified", access="unknown")
    return {
        "boundary": mapping(area), "streets": {k: [mapping(g) for g in v] for k, v in inside.items()},
        "blocks": blocks, "posts": posts, "held": held,
        "excluded_ticket_groups": ticket_exclusions, "excluded_meter_rows": meter_exclusions,
    }
