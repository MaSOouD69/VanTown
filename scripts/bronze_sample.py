"""Capture or verify the single Downtown meter sample approved for LM-003."""

import argparse
from datetime import UTC, datetime
from hashlib import sha256
from http.client import HTTPException
import json
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

from loadmap.validation import geometry_error, unique_json_members, valid_timestamp


BRONZE = Path(__file__).resolve().parents[1] / "data/bronze/parking-meters/lm-003"
PORTAL = "https://opendata.vancouver.ca"
DATASET = PORTAL + "/api/explore/v2.1/catalog/datasets/parking-meters"
LICENCE = PORTAL + "/pages/licence/"
NOTICE = "Contains information licensed under the Open Government Licence – Vancouver."
WHERE = "local_area='Downtown' AND prohibition_1_zone='LOADING ZONE' AND meter_id IS NOT NULL"
SAMPLE = {"where": WHERE, "order_by": "meter_id ASC", "limit": 5, "offset": 0}
COUNTS = {"where": WHERE, "select": "count(*) as n,count(distinct meter_id) as ids", "limit": 1}
URLS = {
    "catalogue.json": DATASET,
    "licence.html": LICENCE,
    "counts.json": DATASET + "/records?" + urlencode(COUNTS),
    "records.json": DATASET + "/records?" + urlencode(SAMPLE),
}

# Pin the LM-002 field contract so a changed feed needs review before capture.
SCHEMA = dict.fromkeys("""
    object_id meter_id service_status meter_head credit_card local_area direction
    rate_9am_6pm rate_6pm_10pm flat_rate time_limit_9am_6pm time_limit_6pm_10pm
    time_limit_weekend_9am_6pm time_limit_weekend_6pm_10pm time_limit_override
    am_rush_hours pm_rush_hours prohibition_1_days prohibition_1_time prohibition_1_zone
    prohibition_2_days prohibition_2_time prohibition_2_zone prohibition_override
    vehicle_type meter_mechanism meter_manufacturer parking_zone_feature_id
""".split(), "text")
SCHEMA.update(mobile_payment_number="int", sector="int", feature_id="int",
              post_feature_id="int", geom="geo_shape", geo_point_2d="geo_point_2d")


def read_json(raw: bytes) -> dict:
    return json.loads(raw, object_pairs_hook=unique_json_members)


class SampleError(ValueError):
    """Safe to show on the command line, with no source values or local paths."""


def check_source(files: dict[str, bytes]) -> tuple[dict, int]:
    catalogue = read_json(files["catalogue.json"])
    meta = catalogue["metas"]["default"]
    fields = {field["name"]: field["type"] for field in catalogue["fields"]}
    if (catalogue["dataset_id"] != "parking-meters" or meta["publisher"] != "City of Vancouver"
            or not meta["modified"] or meta["geometry_types"] != ["Point"] or fields != SCHEMA):
        raise SampleError("Unexpected source or schema")
    licence = files["licence.html"].decode("utf-8").replace(r"\u2013", "–")
    if (meta["license"] != "Open Government Licence - Vancouver" or meta["license_url"] != LICENCE
            or meta["attributions"] or NOTICE not in licence):
        raise SampleError("Review source licensing")
    counts, = read_json(files["counts.json"])["results"]
    if counts["ids"] < SAMPLE["limit"] or counts["ids"] != counts["n"]:
        raise SampleError("Insufficient or ambiguous meter keys")
    return meta, counts["n"]


def sample_ids(raw: bytes, expected_total: int) -> list[str]:
    page = read_json(raw)
    if page["total_count"] != expected_total or len(page["results"]) != SAMPLE["limit"]:
        raise SampleError("Sample size or source count changed")
    ids = []
    for row in page["results"]:
        if (row.keys() != SCHEMA.keys() or row["local_area"] != "Downtown"
                or row["prohibition_1_zone"] != "LOADING ZONE"):
            raise SampleError("Unexpected fields or selection")
        key = row["meter_id"]
        if not isinstance(key, str) or not key.strip():
            raise SampleError("Missing meter key")
        ids.append(key)
        geom = row["geom"]
        if isinstance(geom, dict) and geom.get("type") == "Feature":
            geom = geom["geometry"]
        if (not isinstance(geom, dict) or geom.get("type") != "Point"
                or geometry_error(json.dumps(geom), "meter")):
            raise SampleError("Invalid source point")
    if ids != sorted(set(ids)):
        raise SampleError("Duplicate or unordered meter keys")
    return ids


def manifest(files: dict[str, bytes], timestamps: dict[str, str]) -> dict:
    meta, count = check_source(files)
    return {
        "dataset": "parking-meters",
        "publisher": meta["publisher"],
        "modified": meta["modified"],
        "licence": meta["license"],
        "licence_url": LICENCE,
        "attribution": NOTICE,
        "crs": "EPSG:4326",
        "axis_order": ["longitude", "latitude"],
        "crs_reference": PORTAL + "/pages/portal-news/",
        "query": SAMPLE,
        "matching_rows": count,
        "meter_ids": sample_ids(files["records.json"], count),
        "files": {
            name: {"url": url, "retrieved_utc": timestamps[name],
                   "bytes": len(files[name]), "sha256": sha256(files[name]).hexdigest()}
            for name, url in URLS.items()
        },
    }


def download(url: str) -> bytes:
    with urlopen(url, timeout=20) as response:
        if response.status != 200 or response.url != url:
            raise SampleError("Unexpected response")
        raw = response.read(1_000_001)
        if len(raw) > 1_000_000:
            raise SampleError("Unexpected response size")
        return raw


def acquire(folder: Path) -> None:
    if folder.exists():
        raise FileExistsError("Existing capture")
    files, timestamps = {}, {}

    def capture(name: str) -> None:
        files[name] = download(URLS[name])
        timestamps[name] = datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")

    for name in ("catalogue.json", "licence.html", "counts.json"):
        capture(name)
    check_source(files)
    capture("records.json")

    # Never overwrite a snapshot. Write the manifest last as the completion marker.
    folder.mkdir(parents=True, exist_ok=False)
    for name, raw in files.items():
        with (folder / name).open("xb") as stream:
            stream.write(raw)
    report = manifest(files, timestamps)
    with (folder / "manifest.json").open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, ensure_ascii=False)
        stream.write("\n")


def verify(folder: Path) -> None:
    report = read_json((folder / "manifest.json").read_bytes())
    times = {name: report["files"][name]["retrieved_utc"] for name in URLS}
    files = {name: (folder / name).read_bytes() for name in URLS}
    if not all(map(valid_timestamp, times.values())) or report != manifest(files, times):
        raise SampleError("Invalid provenance or changed evidence")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("acquire", "verify"))
    args = parser.parse_args()
    try:
        if args.action == "acquire":
            acquire(BRONZE)
        verify(BRONZE)
    except FileExistsError:
        print("Bronze folder already exists. Use verify and preserve the existing files.")
        return 1
    except SampleError as error:
        print(f"Bronze {args.action} failed. {error}. Preserve existing evidence for review.")
        return 1
    except (OSError, HTTPException, ValueError, KeyError, TypeError, AttributeError) as error:
        print(f"Bronze {args.action} failed ({type(error).__name__}). Review the source and local evidence.")
        return 1
    print("Bronze sample verified: five distinct meter IDs, valid Points and matching checksums.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
