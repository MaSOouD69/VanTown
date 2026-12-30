"""Capture or verify the original City files used by the offline LM-015 map."""

import argparse
from datetime import UTC, datetime
from hashlib import sha256
import json
from pathlib import Path
from urllib.parse import urlencode

from loadmap.validation import valid_timestamp
from scripts.bronze_sample import LICENCE, NOTICE, PORTAL, download, read_json

ROOT = Path(__file__).resolve().parents[1]
BRONZE = ROOT / "data/bronze/lm-015"
API = PORTAL + "/api/explore/v2.1/catalog/datasets/"
BOX = (-123.145, 49.265, -123.091, 49.301)
WEST, SOUTH, EAST, NORTH = BOX
WINDOW = f"in_bbox(geom,{SOUTH},{WEST},{NORTH},{EAST})"
AREA = "local-area-boundary"
ROADS = "public-streets"
LANES = "lanes"
FIELDS = {
    AREA: {"name": "text", "geom": "geo_shape"},
    ROADS: {"hblock": "text", "geom": "geo_shape"},
    LANES: {"std_street": "text", "from_hundred_block": "text", "geom": "geo_shape"},
}


def query(dataset, endpoint, **params):
    return API + dataset + "/" + endpoint + "?" + urlencode(params)


URLS = {
    "licence.html": LICENCE,
    **{f"{name}.meta.json": API + name for name in FIELDS},
    "boundary.json": query(AREA, "exports/json", where="name='Downtown'", limit=-1),
    "streets.json": query(ROADS, "exports/json", select="hblock,geom", where=WINDOW, limit=-1),
    "lanes.json": query(LANES, "exports/json", where=WINDOW, limit=-1),
    "street-count.json": query(ROADS, "records", where=WINDOW, limit=0),
    "lane-count.json": query(LANES, "records", where=WINDOW, limit=0),
}


def metadata(files):
    if NOTICE not in files["licence.html"].decode().replace(r"\u2013", "–"):
        raise ValueError("Review City licence text")
    modified = {}
    for name, fields in FIELDS.items():
        source = read_json(files[f"{name}.meta.json"])
        meta = source["metas"]["default"]
        schema = {f["name"]: f["type"] for f in source["fields"]}
        if (source["dataset_id"] != name or meta["publisher"] != "City of Vancouver"
                or meta["license_url"] != LICENCE or meta["license"] != "Open Government Licence - Vancouver"
                or meta["attributions"] or not meta["modified"] or not fields.items() <= schema.items()):
            raise ValueError(f"Review publisher, licence or fields for {name}")
        modified[name] = meta["modified"]
    return modified


def manifest(files, times):
    if not all(valid_timestamp(times[name]) for name in URLS):
        raise ValueError("Invalid retrieval timestamp")
    return {
        "task": "LM-015", "publisher": "City of Vancouver", "modified": metadata(files),
        "licence": LICENCE, "attribution": NOTICE, "crs": "EPSG:4326",
        "axis_order": ["longitude", "latitude"], "crs_reference": PORTAL + "/pages/portal-news/",
        "files": {name: {"url": url, "retrieved_utc": times[name], "bytes": len(files[name]),
                         "sha256": sha256(files[name]).hexdigest()} for name, url in URLS.items()},
    }


def acquire(folder):
    if folder.exists():
        raise FileExistsError("Keep the original City capture and use verify")
    files, times = {}, {}
    for name, url in URLS.items():
        if name == "boundary.json":
            metadata(files)
        files[name] = download(url)
        times[name] = datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        print(name, len(files[name]), flush=True)
    report = manifest(files, times)
    folder.mkdir(parents=True, exist_ok=False)
    for name, raw in files.items():
        with (folder / name).open("xb") as stream:
            stream.write(raw)
    with (folder / "manifest.json").open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, ensure_ascii=False)


def verify(folder):
    report = read_json((folder / "manifest.json").read_bytes())
    times = {name: report["files"][name]["retrieved_utc"] for name in URLS}
    files = {name: (folder / name).read_bytes() for name in URLS}
    if manifest(files, times) != report:
        raise ValueError("City evidence or query changed")
    data = {name: read_json(files[f"{name}.json"]) for name in ("boundary", "streets", "lanes")}
    for name in ("street", "lane"):
        rows = data[name + "s"]
        n = read_json(files[f"{name}-count.json"])["total_count"]
        if not isinstance(rows, list) or not rows or type(n) is not int or len(rows) != n:
            raise ValueError(f"Incomplete {name} capture")
    return data, report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("acquire", "verify"))
    args = parser.parse_args()
    if args.action == "acquire":
        acquire(BRONZE)
    data, report = verify(BRONZE)
    print("Verified City capture", {name: len(rows) for name, rows in data.items()})
