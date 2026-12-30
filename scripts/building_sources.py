"""LM-016. Acquire once and verify the Downtown commercial building research snapshot."""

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
BRONZE = ROOT / "data/bronze/lm-016"
API = PORTAL + "/api/explore/v2.1/catalog/datasets/"
BUSINESS = "business-licences"
ADDRESS = "property-addresses"
OUTLINE = "building-footprints-2015"

# A limited commercial-use sample. Never retrieve names, unit numbers or contacts.
USES = {
    "Retail": ["Retail Dealer", "Retail Dealer - Food", "Retail Dealer - Used Goods",
               "Grocery Store", "Pharmacy", "Liquor Retail Store"],
    "Food service": ["Restaurant", "Limited Service Food Establishment", "Caterer",
                     "Liquor Establishment"],
    "Hotel": ["Hotel or Motel"],
    "Office": ["Legal Services", "Consulting and Management Services", "Business Support Services",
               "Financial Services", "Financial Institution", "Information Communication Technology",
               "Real Estate Services", "Architectural and Engineering Services", "Insurance Services",
               "Brokerage Services", "Design Services", "Mining Services"],
    "Wholesale & storage": ["Wholesale Dealer - Food", "Wholesale Dealer - Non-Food",
                            "Warehouse Operator - Non-Food"],
}
CATEGORY = {activity: group for group, values in USES.items() for activity in values}
ACTIVITIES = ",".join(f"'{name}'" for name in CATEGORY)
WHERE = (
    "folderyear='26' AND status='Issued' AND expireddate>=date'2026-12-31' "
    "AND localarea='Downtown' AND city='Vancouver' AND house IS NOT NULL "
    f"AND street IS NOT NULL AND businesstype IN ({ACTIVITIES})"
)
SOURCES = {
    "licences": (BUSINESS, WHERE, "licencersn,house,street,businesstype"),
    "addresses": (ADDRESS, "geo_local_area='Downtown'", "civic_number,std_street,p_parcel_id,site_id,geom"),
    "outlines": (OUTLINE, "local_area='Downtown'", "outline_id,parcel_id,geom"),
}
FIELDS = {
    BUSINESS: {"expireddate": "date", **dict.fromkeys(
        "folderyear status localarea city house street licencersn businesstype".split(), "text")},
    ADDRESS: {"geom": "geo_shape", **dict.fromkeys(
        "civic_number std_street p_parcel_id site_id geo_local_area".split(), "text")},
    OUTLINE: {"geom": "geo_shape", "outline_id": "int", "parcel_id": "text", "local_area": "text"},
}


def urls():
    result = {"licence.html": LICENCE, **{f"{ds}.meta.json": API + ds for ds in FIELDS}}
    for key, (ds, where, columns) in SOURCES.items():
        result[f"{key}-count.json"] = API + ds + "/records?" + urlencode({"where": where, "limit": 0})
        result[f"{key}.json"] = API + ds + "/exports/json?" + urlencode(
            {"where": where, "select": columns, "limit": -1})
    return result


URLS = urls()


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
        "task": "LM-016", "publisher": "City of Vancouver", "modified": metadata(files),
        "licence": LICENCE, "attribution": NOTICE, "crs": "EPSG:4326",
        "axis_order": ["longitude", "latitude"], "crs_reference": PORTAL + "/pages/portal-news/",
        "files": {name: {"url": url, "retrieved_utc": times[name], "bytes": len(files[name]),
                         "sha256": sha256(files[name]).hexdigest()} for name, url in URLS.items()},
    }


def rows(files):
    result = {}
    for key, (_, _, columns) in SOURCES.items():
        values = read_json(files[f"{key}.json"])
        n = read_json(files[f"{key}-count.json"])["total_count"]
        if type(n) is not int or not isinstance(values, list) or not values or len(values) != n:
            raise ValueError(f"Incomplete {key} capture")
        expected = set(columns.split(","))
        if any(row.keys() != expected for row in values):
            raise ValueError(f"Unexpected {key} fields")
        result[key] = values
    return result


def download(url):
    with urlopen(url, timeout=60) as response:
        raw = response.read(12_000_001)
        if response.status != 200 or response.url != url or len(raw) > 12_000_000:
            raise ValueError("Unexpected City response")
        return raw


def acquire(folder):
    if folder.exists():
        raise FileExistsError("Keep the original snapshot and use verify")
    files, times = {}, {}
    for name, url in URLS.items():
        if name == "licences-count.json":
            metadata(files)
        files[name] = download(url)
        times[name] = datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        print(name, len(files[name]), flush=True)
    rows(files)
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
    return rows(files), report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("acquire", "verify"))
    args = parser.parse_args()
    if args.action == "acquire":
        acquire(BRONZE)
    data, _ = verify(BRONZE)
    print("Verified City capture", {name: len(values) for name, values in data.items()})
