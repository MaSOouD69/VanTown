"""Build the LM-015 offline map and review files. No app, network or SQLite access."""

import argparse
import csv
from hashlib import sha256
from html import escape
import json
from pathlib import Path
from string import Template

from shapely import contains_properly

from loadmap.lane_review import build, geometry, label
from scripts.lane_sources import BOX, BRONZE, NOTICE, ROOT, read_json, verify

SILVER = ROOT / "data/silver"
LEAFLET = ROOT / "frontend/node_modules/leaflet"
TEMPLATE = Path(__file__).with_name("lane_map.html")


def loading_context(folder, report, area, streets):
    """Read only the LM-014 City overlay, never an HTML file or saved building directory."""
    audit = read_json((folder / "audit.json").read_bytes())
    source = audit["sources"]
    raw = (folder / "evidence.geojson").read_bytes()
    digest = sha256(raw).hexdigest()
    if (source["task"] != "LM-014" or source["publisher"] != report["publisher"]
            or source["licence"] != report["licence"] or source["attribution"] != NOTICE
            or source["crs"] != report["crs"] or source["axis_order"] != report["axis_order"]
            or digest != audit["sha256"]["evidence.geojson"]
            or source["modified"]["public-streets"] != report["modified"]["public-streets"]
            or source["files"]["boundary.json"]["sha256"] != report["files"]["boundary.json"]["sha256"]):
        raise ValueError("Incompatible or changed LM-014 evidence")
    collection = read_json(raw)
    if (collection["type"] != "FeatureCollection" or collection["attribution"] != NOTICE
            or not collection["features"]):
        raise ValueError("Expected attributed City evidence")
    # Exports can differ in row order. Check each overlay line against the current block and geometry.
    current = {(r["hblock"], json.dumps(r["geom"].get("geometry", r["geom"]), sort_keys=True))
               for r in streets}
    items = []
    for feature in collection["features"]:
        props = feature["properties"]
        if props["access"] != "unknown" or props["verification"] != "unverified":
            raise ValueError("Unexpected evidence status")
        if props["kind"] == "ticket_block_segment":
            name = label(props["block"])
            kinds = {"LineString", "MultiLineString"}
        elif props["kind"] == "meter_post" and props["label"] in ("CVLZ", "LOADING ZONE"):
            name, kinds = props["label"], {"Point"}
        else:
            raise ValueError("Unexpected evidence type")
        obj, g = geometry(feature["geometry"], kinds)
        if g.geom_type != "Point" and (name, json.dumps(obj, sort_keys=True)) not in current:
            raise ValueError("Ticket street does not match a current City segment")
        if not contains_properly(area, g):
            raise ValueError("Loading evidence outside Downtown")
        items.append({"label": name, "geometry": obj})
    modified = {k: source["modified"][k] for k in ("parking-meters", "parking-tickets")}
    return items, {"task": "LM-014", "sha256": digest, "modified": modified}


def map_html(review, report, items, context):
    if read_json((LEAFLET / "package.json").read_bytes())["version"] != "1.9.4":
        raise ValueError("Use the repository's locked Leaflet dependency")
    data = {k: review[k] for k in ("boundary", "streets", "lanes", "held", "counts")}
    data.update(modified=report["modified"], loading=items, context=context)
    payload = json.dumps(data, allow_nan=False, separators=(",", ":")).replace("<", r"\u003c")
    js = (LEAFLET / "dist/leaflet.js").read_text(encoding="utf-8").split("//# sourceMappingURL")[0]
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(
        css=(LEAFLET / "dist/leaflet.css").read_text(encoding="utf-8"), js=js,
        license=escape((LEAFLET / "LICENSE").read_text(encoding="utf-8")), notice=NOTICE, data=payload)


def write_pack(folder, review, report, html, context):
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "review.html").write_text(html, encoding="utf-8", newline="\n")
    output = {"type": "FeatureCollection", "features": review["lanes"], "attribution": NOTICE}
    (folder / "lanes.geojson").write_text(json.dumps(output, allow_nan=False), encoding="utf-8")
    for name, rows in (("lanes", [f["properties"] for f in review["lanes"]]), ("held", review["held"])):
        if rows:
            with (folder / f"{name}.csv").open("x", encoding="utf-8-sig", newline="") as stream:
                writer = csv.DictWriter(stream, [*rows[0], "attribution"])
                writer.writeheader()
                for row in rows:
                    writer.writerow({**row, "attribution": NOTICE})
    audit = {"scope": "Local lane review. All access unknown.", "sources": report,
             "loading_context": context, "counts": review["counts"],
             "sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(folder.iterdir())}}
    (folder / "audit.json").write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")


def generate(folder, with_loading):
    if not folder.resolve().is_relative_to(SILVER.resolve()):
        raise ValueError("Choose a new folder under data/silver")
    if folder.exists():
        raise FileExistsError("Use a new output folder to preserve earlier reviews")
    data, report = verify(BRONZE)
    review = build(data, BOX, report["files"]["lanes.json"]["sha256"])
    items, context = [], None
    if with_loading:
        _, area = geometry(review["boundary"], {"Polygon"})
        items, context = loading_context(SILVER / "lm-014", report, area, data["streets"])
    html = map_html(review, report, items, context)
    write_pack(folder, review, report, html, context)
    print(review["counts"])
    print(folder / "review.html")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=SILVER / "lm-015")
    parser.add_argument("--with-loading", action="store_true", help="Overlay matching LM-014 City evidence")
    args = parser.parse_args()
    generate(args.output, args.with_loading)
