"""Build an offline driver checklist from an audited, local LM-017 snapshot."""

import argparse
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
from string import Template
from uuid import UUID

import geopandas as gpd
from shapely import contains_properly
from shapely.geometry import shape

from loadmap.validation import geometry_error
from scripts.bronze_sample import LICENCE, NOTICE, read_json


ROOT = Path(__file__).resolve().parents[1]
SILVER = ROOT / "data" / "silver"
LEAFLET = ROOT / "frontend/node_modules/leaflet"
TEMPLATE = Path(__file__).with_suffix(".html")
MODEL_START = b'<script type="application/json" id="model">'


def read_snapshot(folder):
    """Read the data island only. Never copy scripts, CSS or markup from the map."""
    raw = (folder / "audit.json").read_bytes()
    audit = read_json(raw)
    if (audit["task"] != "LM-017" or audit["scope"] != "Offline review only. All access unknown."
            or audit["licence"] != LICENCE or audit["attribution"] != NOTICE
            or set(audit["sources"]) != {"lm-014", "lm-015", "lm-016"}):
        raise ValueError("Expected the offline City research snapshot")
    html = (folder / "review.html").read_bytes()
    digest = sha256(html).hexdigest()
    if digest != audit["sha256"]["review.html"] or html.count(MODEL_START) != 1:
        raise ValueError("Changed or missing research map")
    payload, end, _ = html.split(MODEL_START)[1].partition(b"</script>")
    data = read_json(payload)
    if not end or data["counts"] != audit["counts"] or data["counts"]["shortlist"] != 20:
        raise ValueError("Unexpected shortlist or research totals")
    return data, digest, sha256(raw).hexdigest()


def geometry(raw, kind, area=None):
    if raw["type"] != kind or raw.keys() != {"type", "coordinates"}:
        raise ValueError("Unexpected feature geometry")
    parts = raw["coordinates"] if kind in {"Polygon", "MultiLineString"} else [raw["coordinates"]]
    for part in parts:
        line = {"type": "Point" if kind == "Point" else "LineString", "coordinates": part}
        if geometry_error(json.dumps(line), "street") or (kind == "Polygon" and part[0] != part[-1]):
            raise ValueError("Invalid research coordinates")
    obj = shape(raw)
    if obj.is_empty or not obj.is_valid or (area is not None and not contains_properly(area, obj)):
        raise ValueError("Invalid geometry or outside Downtown")
    return obj


def label(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 100 or not value.isprintable():
        raise ValueError("Invalid label")
    return value


def identifier(key):
    if str(UUID(key)) != key:
        raise ValueError("Invalid review ID")
    return key


def stops(model):
    """Retain only shortlisted public evidence and its original review links."""
    area = geometry(model["boundary"], "Polygon")
    index = {r["id"]: r for r in model["items"]}
    selected = [r for r in model["items"] if r["kind"] == "addresses" and r["rank"] is not None]
    if len(index) != len(model["items"]) or any(type(r["rank"]) is not int for r in selected):
        raise ValueError("Duplicate record or invalid rank")
    selected.sort(key=lambda r: r["rank"])
    if [r["rank"] for r in selected] != list(range(1, model["counts"]["shortlist"] + 1)):
        raise ValueError("Missing or duplicate shortlist entries")

    result, objects = [], []
    for a in selected:
        lane = index.get(a["lane"]["id"]) if a["lane"] else None
        post = index.get(a["post"]["id"]) if a["post"] else None
        if not lane or lane["kind"] != "lanes" or not post or post.get("flags") != "":
            raise ValueError("Missing lane or eligible meter")
        if (post["kind"], post["label"]) not in {("cvlz", "CVLZ"), ("general", "LOADING ZONE")}:
            raise ValueError("Unexpected meter label")
        for item, kind in ((a, "Point"), (lane, "LineString"), (post, "Point")):
            objects.append(geometry(item["geometry"], kind, area))
        result.append({
            "id": identifier(a["id"]), "rank": a["rank"], "name": label(a["name"]),
            "point": a["geometry"]["coordinates"],
            "lane": {"id": identifier(lane["id"]), "name": label(lane["name"]),
                     "line": lane["geometry"]["coordinates"], "metres": a["lane"]["metres"]},
            "post": {"id": identifier(post["id"]), "name": label(post["name"]),
                     "label": post["label"], "meters": label(post["meters"]),
                     "point": post["geometry"]["coordinates"], "metres": a["post"]["metres"]},
        })

    projected = gpd.GeoSeries(objects, crs=4326).to_crs(26910)
    for i, stop in enumerate(result):
        point, line, post = projected.iloc[3 * i:3 * i + 3]
        for key, feature in (("lane", line), ("post", post)):
            distance = point.distance(feature)
            metres = stop[key]["metres"]
            if (type(metres) not in (int, float) or not 0 <= metres <= 50
                    or distance > 50 or abs(metres - distance) > 0.050001):
                raise ValueError("Inconsistent research distance")
    return result


def prepare(folder):
    model, digest, audit_hash = read_snapshot(folder)
    candidates = stops(model)
    area = geometry(model["boundary"], "Polygon")
    roads = []
    for road in model["streets"]:
        raw = road["geometry"]
        if raw["type"] not in ("LineString", "MultiLineString"):
            raise ValueError("Expected a street segment")
        geometry(raw, raw["type"], area)
        roads.append({"name": label(road["name"]), "geometry": raw})
    if not roads or len(roads) != model["counts"]["streets"]:
        raise ValueError("Incomplete street context")
    pack = {"snapshot": digest, "stops": candidates, "roads": roads}
    return pack, audit_hash


def render(pack):
    if read_json((LEAFLET / "package.json").read_bytes())["version"] != "1.9.4":
        raise ValueError("Install the locked version of Leaflet")
    library = (LEAFLET / "dist/leaflet.js").read_text(encoding="utf-8").split("//# sourceMappingURL")[0]
    payload = json.dumps(pack, allow_nan=False, separators=(",", ":")).replace("<", r"\u003c")
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(
        notice=NOTICE, licence=LICENCE, data=payload, leaflet=library,
        css=(LEAFLET / "dist/leaflet.css").read_text(encoding="utf-8"),
        copyright=escape((LEAFLET / "LICENSE").read_text(encoding="utf-8")),
        logic=TEMPLATE.with_suffix(".js").read_text(encoding="utf-8"),
        ui=TEMPLATE.with_name("driver_view.js").read_text(encoding="utf-8"))


def generate(source, name):
    if not re.fullmatch(r"lm-018(?:-[a-z0-9]+)*", name):
        raise ValueError("Choose a new lm-018 folder name")
    folder = SILVER / name
    if folder.exists():
        raise FileExistsError("Keep the earlier checklist. Use --name lm-018-2 for a new copy.")
    pack, source_hash = prepare(source)
    html = render(pack).encode()
    audit = {"task": "LM-018", "attribution": NOTICE, "licence": LICENCE,
             "source": {"task": "LM-017", "audit_sha256": source_hash, "map_sha256": pack["snapshot"]},
             "candidates": len(pack["stops"]), "scope": "Blank driver checks. Access unknown.",
             "sha256": {"review.html": sha256(html).hexdigest()}}
    folder.mkdir(parents=True, exist_ok=False)
    with (folder / "review.html").open("xb") as stream:
        stream.write(html)
    with (folder / "audit.json").open("x", encoding="utf-8") as stream:
        json.dump(audit, stream, indent=2, ensure_ascii=False)
    print(folder / "review.html")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=SILVER / "lm-017")
    parser.add_argument("--name", default="lm-018")
    args = parser.parse_args()
    generate(args.source, args.name)
