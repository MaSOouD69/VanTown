"""Build LM-017 from three existing local City research packs without network access."""

import argparse
import csv
from hashlib import sha256
from html import escape
from io import StringIO
import json
from pathlib import Path
from string import Template

from loadmap.research import build
from scripts.bronze_sample import LICENCE, NOTICE, read_json

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SILVER = DATA / "silver"
LEAFLET = ROOT / "frontend/node_modules/leaflet"
TEMPLATE = Path(__file__).with_name("research_map.html")
# The manifest cannot supply a file path. Only these specific public-source files are read.
INPUTS = {
    "lm-014": {"loading": "evidence.geojson", "blocks": "blocks.csv"},
    "lm-015": {"lanes": "lanes.geojson", "boundary": "boundary.json", "streets": "streets.json"},
    "lm-016": {"addresses": "addresses.geojson", "outlines": "outlines.json"},
}


def collect(root):
    data, audits, evidence = {}, {}, {}
    for task, files in INPUTS.items():
        folder = root / "silver" / task
        raw = (folder / "audit.json").read_bytes()
        a = audits[task] = read_json(raw)
        report = a["sources"]
        if (report["task"] != task.upper() or report["publisher"] != "City of Vancouver"
                or report["licence"] != LICENCE or report["attribution"] != NOTICE
                or report["crs"] != "EPSG:4326" or report["axis_order"] != ["longitude", "latitude"]):
            raise ValueError(f"Unexpected provenance for {task}")
        evidence[task] = {"audit_sha256": sha256(raw).hexdigest(), "inputs": {},
                          "modified": report["modified"]}
        for key, name in files.items():
            if name.endswith(".json"):
                expected = report["files"][name]["sha256"]
                path = root / "bronze" / task / name
            else:
                expected = a["sha256"][name]
                path = folder / name
            raw = path.read_bytes()
            if sha256(raw).hexdigest() != expected:
                raise ValueError(f"Changed research input {task}/{name}")
            evidence[task]["inputs"][name] = expected
            if name == "blocks.csv":
                value = list(csv.DictReader(StringIO(raw.decode("utf-8-sig"))))
                if any(r["attribution"] != NOTICE or r["source_sha256"] != report["files"]["blocks.json"]["sha256"]
                       for r in value):
                    raise ValueError("Unexpected ticket attribution or source")
            else:
                value = read_json(raw)
                if name.endswith(".geojson"):
                    if value["type"] != "FeatureCollection" or value["attribution"] != NOTICE:
                        raise ValueError("Invalid City evidence collection")
                    value = value["features"]
                    if key == "addresses" and any(r["properties"]["attribution"] != NOTICE for r in value):
                        raise ValueError("Unexpected address attribution")
                    if key == "lanes" and any(
                            r["properties"]["source_sha256"] != report["files"]["lanes.json"]["sha256"]
                            for r in value):
                        raise ValueError("Unexpected lane source")
            if not isinstance(value, list) or not value:
                raise ValueError(f"Empty or malformed {name}")
            data[key] = value

    a, b, c = (audits[task] for task in ("lm-014", "lm-015", "lm-016"))
    boundary = b["sources"]["files"]["boundary.json"]["sha256"]
    if (a["sources"]["files"]["boundary.json"]["sha256"] != boundary
            or c["context"]["lm-015"]["streets.json"]["sha256"] != b["sources"]["files"]["streets.json"]["sha256"]
            or c["radius_m"] != 50):
        raise ValueError("Different boundaries, street context or search radius")
    for task, name in (("lm-014", "evidence.geojson"), ("lm-015", "lanes.geojson")):
        linked = c["context"][task]
        if linked["boundary"] != boundary or linked["sha256"] != audits[task]["sha256"][name]:
            raise ValueError("Building review uses different prior evidence")
    if b.get("loading_context") and b["loading_context"]["sha256"] != a["sha256"]["evidence.geojson"]:
        raise ValueError("Lane review uses different loading evidence")
    return data, audits, evidence


def reconcile(model, audits):
    counts = model["counts"]
    a, b, c = (audits[task]["counts"] for task in ("lm-014", "lm-015", "lm-016"))
    expected = {
        "tickets": a["ticket_blocks"], "tickets_issued": a["issued_tickets"],
        "first_checks": a["first_checks"], "cvlz": a["cvlz_posts"], "general": a["posts"] - a["cvlz_posts"],
        "lanes": b["segments"], "addresses": c["nearby"], "shortlist": c["shortlist"], "both": c["both"],
    }
    if any(counts.get(key, 0) != n for key, n in expected.items()):
        raise ValueError("Research counts disagree with earlier audits")
    addresses = [r for r in model["items"] if r["kind"] == "addresses"]
    matched = {r["address"] for r in model["items"] if r["kind"] == "outlines"}
    if (sum(bool(r["lane"]) for r in addresses) != c["lane"]
            or sum(bool(r["post"]) for r in addresses) != c["meter"]
            or sum(bool(r["lane"] and r["post"] and r["id"] in matched)
                   for r in addresses) != c["both_with_outline"]):
        raise ValueError("Address relationships disagree with the building audit")
    model["held"] = {"blocks": a["held_blocks"], "lanes": b["held"],
                     "addresses": sum(c["unresolved"].values())}


def map_html(model):
    if read_json((LEAFLET / "package.json").read_bytes())["version"] != "1.9.4":
        raise ValueError("Use the repository's locked Leaflet version")
    js = (LEAFLET / "dist/leaflet.js").read_text(encoding="utf-8").split("//# sourceMappingURL")[0]
    payload = json.dumps(model, allow_nan=False, separators=(",", ":")).replace("<", r"\u003c")
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(
        css=(LEAFLET / "dist/leaflet.css").read_text(encoding="utf-8"), js=js,
        license=escape((LEAFLET / "LICENSE").read_text(encoding="utf-8")), notice=NOTICE, data=payload)


def prepare():
    data, audits, evidence = collect(DATA)
    model = build(data)
    reconcile(model, audits)
    return model, evidence


def generate(folder):
    if not folder.resolve().is_relative_to(SILVER.resolve()) or any(
            folder.resolve().is_relative_to((SILVER / task).resolve()) for task in INPUTS):
        raise ValueError("Use a new folder in data/silver outside previous research packs")
    if folder.exists():
        raise FileExistsError("Preserve the existing review. Choose a new output folder.")
    model, evidence = prepare()
    html = map_html(model).encode()
    audit = {"task": "LM-017", "scope": "Offline review only. All access unknown.",
             "sources": evidence, "attribution": NOTICE, "licence": LICENCE,
             "counts": model["counts"], "held": model["held"],
             "sha256": {"review.html": sha256(html).hexdigest()}}
    folder.mkdir(parents=True, exist_ok=False)
    with (folder / "review.html").open("xb") as stream:
        stream.write(html)
    with (folder / "audit.json").open("x", encoding="utf-8") as stream:
        json.dump(audit, stream, indent=2, ensure_ascii=False)
    print(model["counts"])
    print(folder / "review.html")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=SILVER / "lm-017")
    generate(parser.parse_args().output)
