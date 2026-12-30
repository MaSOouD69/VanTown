"""Capture and verify the City evidence for the LM-014 review, separate from LM-003."""

import argparse
from datetime import UTC, datetime
from hashlib import sha256
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

from loadmap.validation import valid_timestamp
from scripts.bronze_sample import LICENCE, NOTICE, PORTAL, read_json

ROOT = Path(__file__).resolve().parents[1]
BRONZE = ROOT / "data/bronze/lm-014"
API = PORTAL + "/api/explore/v2.1/catalog/datasets/"
AREA = "local-area-boundary"
METERS = "parking-meters"
ROADS = "public-streets"
TICKETS = "parking-tickets"
# Request envelope only. Membership is determined by the actual City polygon.
BOX = (-123.145, 49.265, -123.091, 49.301)
WEST, SOUTH, EAST, NORTH = BOX
BBOX = f"in_bbox(geom,{SOUTH},{WEST},{NORTH},{EAST})"
METER_FILTER = (
    f"(local_area='Downtown' OR {BBOX}) AND "
    "(prohibition_1_zone IN ('LOADING ZONE','CVLZ') OR "
    "prohibition_2_zone IN ('LOADING ZONE','CVLZ'))"
)
TICKET_FILTER = (
    "infractiontext='STOP IN COMMERCIAL LOADING ZONE' AND bylaw=2849 "
    "AND section='21.5' AND status='IS' AND year='2026' "
    "AND entrydate >= date'2026-01-01' AND entrydate < date'2026-10-01'"
)
SCHEMAS = {
    AREA: {"name": "text", "geom": "geo_shape"},
    ROADS: {"hblock": "text", "geom": "geo_shape"},
    METERS: {"geom": "geo_shape", "post_feature_id": "int", "prohibition_override": "text",
             **dict.fromkeys(
                 "meter_id local_area prohibition_1_zone prohibition_2_zone service_status".split(), "text")},
    TICKETS: {"block": "int", "entrydate": "date", "bylaw": "int",
              **dict.fromkeys("street section status year infractiontext".split(), "text")},
}


def export(dataset, **params):
    return API + dataset + "/exports/json?" + urlencode({**params, "limit": -1})


URLS = {
    "licence.html": LICENCE,
    **{f"{name}.meta.json": API + name for name in SCHEMAS},
    "boundary.json": export(AREA, where="name='Downtown'"),
    "meters.json": export(METERS, where=METER_FILTER, order_by="meter_id"),
    "streets.json": export(ROADS, select="hblock,geom", where=BBOX),
    # Counts detect block names with segments missing from the request envelope.
    "segment-counts.json": export(ROADS, select="hblock,count(*) as n", group_by="hblock"),
    # Tickets have no coordinates. Only retrieve aggregates, never individual tickets.
    "blocks.json": export(TICKETS, where=TICKET_FILTER, group_by="street,block",
                          select="street,block,count(*) as n,min(entrydate) as first,max(entrydate) as last",
                          order_by="street,block"),
    "totals.json": export(TICKETS, where=TICKET_FILTER, select="count(*) as n"),
    "meter-total.json": export(METERS, where=METER_FILTER, select="count(*) as n"),
    "street-total.json": export(ROADS, where=BBOX, select="count(*) as n"),
}


def metadata(files):
    licence = files["licence.html"].decode().replace(r"\u2013", "–")
    if NOTICE not in licence:
        raise ValueError("Review licence text")
    modified = {}
    for name, required in SCHEMAS.items():
        dataset = read_json(files[f"{name}.meta.json"])
        meta = dataset["metas"]["default"]
        fields = {f["name"]: f["type"] for f in dataset["fields"]}
        if (dataset["dataset_id"] != name or meta["publisher"] != "City of Vancouver"
                or meta["license"] != "Open Government Licence - Vancouver"
                or meta["license_url"] != LICENCE or meta["attributions"]
                or not meta["modified"] or not required.items() <= fields.items()):
            raise ValueError(f"Review provider, licence or schema for {name}")
        modified[name] = meta["modified"]
    return modified


def manifest(files, times):
    if not all(valid_timestamp(times[name]) for name in URLS):
        raise ValueError("Invalid retrieval date")
    return {
        "task": "LM-014", "publisher": "City of Vancouver", "modified": metadata(files),
        "licence": LICENCE, "attribution": NOTICE, "crs": "EPSG:4326",
        "axis_order": ["longitude", "latitude"], "crs_reference": PORTAL + "/pages/portal-news/",
        "files": {name: {"url": url, "retrieved_utc": times[name],
                         "sha256": sha256(files[name]).hexdigest(), "bytes": len(files[name])}
                  for name, url in URLS.items()},
    }


def acquire(folder):
    if folder.exists():
        raise FileExistsError("Preserve the existing capture. Use verify to check it offline.")
    files, times = {}, {}
    for name, url in URLS.items():
        if name == "boundary.json":
            metadata(files)
        with urlopen(url, timeout=60) as response:
            raw = response.read(5_000_001)
            if response.status != 200 or response.url != url or len(raw) > 5_000_000:
                raise ValueError(f"Unexpected response for {name}")
        files[name] = raw
        times[name] = datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        print(name, len(raw), flush=True)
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
    if report != manifest(files, times):
        raise ValueError("Changed evidence or query. Preserve the capture for review.")
    data = {name[:-5]: read_json(raw) for name, raw in files.items()
            if name.endswith(".json") and not name.endswith(".meta.json")}
    if not all(isinstance(rows, list) and rows for rows in data.values()):
        raise ValueError("Empty or malformed City response")
    road_meta = read_json(files[f"{ROADS}.meta.json"])["metas"]["default"]
    if sum(row["n"] for row in data["segment-counts"]) != road_meta["records_count"]:
        raise ValueError("Incomplete citywide street counts")
    for name, total in [("meters", "meter-total"), ("streets", "street-total"), ("blocks", "totals")]:
        n = sum(row["n"] for row in data[name]) if name == "blocks" else len(data[name])
        # The export endpoint can repeat the same aggregate on every source row.
        counts = data[total]
        if len(counts) not in (1, n) or any(row != {"n": n} for row in counts):
            raise ValueError(f"Incomplete or inconsistent {name} capture")
    return data, report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("acquire", "verify"))
    args = parser.parse_args()
    if args.action == "acquire":
        acquire(BRONZE)
    snapshot, _ = verify(BRONZE)
    print("Verified City capture", {key: len(rows) for key, rows in snapshot.items()})
