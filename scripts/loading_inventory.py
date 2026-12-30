"""Build the standalone local Downtown review pack. Never write to the app or database."""

import argparse
import csv
from hashlib import sha256
from html import escape
import json
from pathlib import Path
from string import Template

from loadmap.loading_review import build
from scripts.loading_sources import BOX, BRONZE, NOTICE, ROOT, verify

OUTPUT = ROOT / "data/silver/lm-014"
TEMPLATE = Path(__file__).with_name("loading_map.html")
LEAFLET = ROOT / "frontend/node_modules/leaflet"


def map_html(review, report):
    # This file can be opened directly, without loading network tiles, a CDN or saved pins.
    package = json.loads((LEAFLET / "package.json").read_text(encoding="utf-8"))
    if package["version"] != "1.9.4":
        raise ValueError("Use the repository's locked Leaflet version")
    leaflet = (LEAFLET / "dist/leaflet.js").read_text(encoding="utf-8").split("//# sourceMappingURL")[0]
    css = (LEAFLET / "dist/leaflet.css").read_text(encoding="utf-8")
    license_text = (LEAFLET / "LICENSE").read_text(encoding="utf-8")
    model = {k: review[k] for k in ("boundary", "streets", "blocks", "posts", "held")}
    model["modified"] = report["modified"]
    payload = json.dumps(model, allow_nan=False, separators=(",", ":")).replace("<", r"\u003c")
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(
        css=css, leaflet=leaflet, license=escape(license_text), payload=payload, notice=NOTICE)


def summary(review):
    blocks, posts = review["blocks"], review["posts"]
    return {
        "ticket_blocks": len(blocks), "issued_tickets": sum(b["tickets"] for b in blocks),
        "first_checks": sum(bool(b["nearby_cvlz_posts"]) for b in blocks),
        "meter_records": sum(p["records"] for p in posts), "posts": len(posts),
        "cvlz_posts": sum(p["label"] == "CVLZ" for p in posts),
        "unassigned_posts": sum(not p["near_block"] for p in posts),
        "held_blocks": len(review["held"]),
        "excluded_ticket_groups": review["excluded_ticket_groups"],
        "excluded_meter_rows": review["excluded_meter_rows"],
    }


def write_pack(folder, review, report, html):
    # Use a new directory, so a repeat run cannot overwrite review work.
    folder.mkdir(parents=True, exist_ok=False)
    (folder / "review.html").write_text(html, encoding="utf-8")
    sheets = {
        "first-checks": [b for b in review["blocks"] if b["nearby_cvlz_posts"]],
        **{name: review[name] for name in ("blocks", "posts", "held")},
    }
    for name, rows in sheets.items():
        source = "meters.json" if name == "posts" else "blocks.json"
        if not rows:
            continue
        with (folder / f"{name}.csv").open("x", newline="", encoding="utf-8-sig") as stream:
            writer = csv.DictWriter(stream, [*rows[0], "source", "source_sha256", "attribution"])
            writer.writeheader()
            for row in rows:
                writer.writerow({**row, "source": source, "source_sha256": report["files"][source]["sha256"],
                                 "attribution": NOTICE})

    # Preserve each City segment separately rather than drawing invented curb lines.
    features = []
    for row in review["blocks"]:
        for line in review["streets"][row["block"]]:
            features.append({"type": "Feature", "geometry": line,
                             "properties": {"kind": "ticket_block_segment", "block": row["block"],
                                            "review_id": row["review_id"], "access": "unknown",
                                            "verification": "unverified"}})
    for row in review["posts"]:
        features.append({"type": "Feature", "geometry": {"type": "Point",
                         "coordinates": [row["longitude"], row["latitude"]]},
                         "properties": {"kind": "meter_post", **row}})
    output = {"type": "FeatureCollection", "features": features, "attribution": NOTICE}
    (folder / "evidence.geojson").write_text(json.dumps(output, allow_nan=False), encoding="utf-8")
    audit = {"scope": "Local review only. No approved stops or parking permissions.",
             "counts": summary(review), "sources": report,
             "sha256": {f.name: sha256(f.read_bytes()).hexdigest() for f in sorted(folder.iterdir())}}
    (folder / "audit.json").write_text(json.dumps(audit, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    args = parser.parse_args()
    folder = args.output.resolve()
    if not folder.is_relative_to(OUTPUT.parent.resolve()):
        parser.error("Choose a new local folder under data/silver")
    data, report = verify(BRONZE)
    review = build(data, BOX)
    write_pack(folder, review, report, map_html(review, report))
    print(summary(review))
    print(folder / "review.html")
