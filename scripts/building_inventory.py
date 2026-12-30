"""Create a local building research map from City records and two earlier reviewed files."""

import argparse
import csv
from hashlib import sha256
from html import escape
import json
from pathlib import Path
from string import Template

from loadmap.building_review import build
from scripts.building_sources import BRONZE, CATEGORY, LICENCE, NOTICE, ROOT, read_json, verify

SILVER = ROOT / "data/silver"
LEAFLET = ROOT / "frontend/node_modules/leaflet"
TEMPLATE = Path(__file__).with_name("building_map.html")


def previous(data_root):
    """Check the saved City inputs against the LM-014/015 audits. Ignore personal files and HTML."""
    context, evidence = {}, {}
    for task, key, file in (("lm-014", "loading", "evidence.geojson"), ("lm-015", "lanes", "lanes.geojson")):
        folder = data_root / "silver" / task
        audit = read_json((folder / "audit.json").read_bytes())
        report = audit["sources"]
        raw = (folder / file).read_bytes()
        digest = sha256(raw).hexdigest()
        if (report["task"] != task.upper() or report["publisher"] != "City of Vancouver"
                or report["licence"] != LICENCE or report["attribution"] != NOTICE
                or report["crs"] != "EPSG:4326" or report["axis_order"] != ["longitude", "latitude"]
                or audit["sha256"][file] != digest):
            raise ValueError(f"Incompatible or changed {task} research input")
        collection = read_json(raw)
        if collection["type"] != "FeatureCollection" or collection["attribution"] != NOTICE:
            raise ValueError("Missing research attribution")
        context[key] = collection["features"]
        evidence[task] = {"sha256": digest, "file": file, "modified": report["modified"],
                          "boundary": report["files"]["boundary.json"]["sha256"]}
    if evidence["lm-014"]["boundary"] != evidence["lm-015"]["boundary"]:
        raise ValueError("Different Downtown boundaries")
    for name in ("boundary", "streets"):
        file = name + ".json"
        raw = (data_root / "bronze/lm-015" / file).read_bytes()
        if sha256(raw).hexdigest() != report["files"][file]["sha256"]:
            raise ValueError(f"Changed {name} evidence")
        context[name] = read_json(raw)
        evidence["lm-015"][file] = report["files"][file]
    return context, evidence


def map_html(review, report):
    if read_json((LEAFLET / "package.json").read_bytes())["version"] != "1.9.4":
        raise ValueError("Use the repository's locked Leaflet dependency")
    # Keep unresolved addresses, raw City keys and individual licence IDs out of the map.
    keys = ("address", "uses", "licences", "point", "outline", "lane", "meter", "rank")
    data = {"rows": [{k: c[k] for k in keys if k in c} for c in review["rows"]],
            "layers": review["layers"], "radius": review["radius"], "counts": review["counts"],
            "modified": report["modified"]}
    payload = json.dumps(data, allow_nan=False, separators=(",", ":")).replace("<", r"\u003c")
    js = (LEAFLET / "dist/leaflet.js").read_text(encoding="utf-8").split("//# sourceMappingURL")[0]
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(
        css=(LEAFLET / "dist/leaflet.css").read_text(encoding="utf-8"), js=js,
        license=escape((LEAFLET / "LICENSE").read_text(encoding="utf-8")), notice=NOTICE, data=payload)


def flatten(c):
    row = {"rank": c.get("rank"), "address": c["address"], "licences": c["licences"],
           "activity": " | ".join(f"{name} ({n})" for name, n in c["uses"].items())}
    for kind in ("lane", "meter"):
        match = c[kind] or {}
        row[kind + "_m"] = match.get("metres")
        row[kind + "_label"] = match.get("label")
        row[kind + "_review_id"] = match.get("id")
    row.update(outline_2015=c["outline_id"], parcel=c["parcel"], site=c["site"],
               longitude=c["point"]["coordinates"][0], latitude=c["point"]["coordinates"][1],
               review_id=c["id"], verification=c["verification"], access=c["access"],
               attribution=NOTICE)
    return row


def write_pack(folder, review, report, evidence, html):
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "review.html").write_text(html, encoding="utf-8", newline="\n")
    rows = [flatten(c) for c in review["rows"]]
    for file, items in (("shortlist", [r for r in rows if r["rank"]]), ("nearby", rows),
                        ("held", [{**h, "attribution": NOTICE} for h in review["held"]])):
        if items:
            with (folder / f"{file}.csv").open("x", encoding="utf-8-sig", newline="") as stream:
                writer = csv.DictWriter(stream, list(items[0]))
                writer.writeheader()
                writer.writerows(items)
    features = [{"type": "Feature", "geometry": c["point"], "properties": row}
                for c, row in zip(review["rows"], rows, strict=True)]
    geo = {"type": "FeatureCollection", "features": features, "attribution": NOTICE}
    (folder / "addresses.geojson").write_text(json.dumps(geo, allow_nan=False), encoding="utf-8")
    audit = {"scope": "Local research. Address points only. All vehicle access unknown.",
             "sources": report, "context": evidence, "radius_m": review["radius"],
             "counts": review["counts"],
             "sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in sorted(folder.iterdir())}}
    (folder / "audit.json").write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")


def generate(folder):
    if not folder.resolve().is_relative_to(SILVER.resolve()):
        raise ValueError("Choose a new local folder under data/silver")
    if folder.exists():
        raise FileExistsError("Choose a new folder to preserve earlier reviews")
    data, report = verify(BRONZE)
    context, evidence = previous(ROOT / "data")
    review = build(data, context, CATEGORY)
    write_pack(folder, review, report, evidence, map_html(review, report))
    print(review["counts"])
    print(folder / "review.html")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=SILVER / "lm-016")
    generate(parser.parse_args().output)
