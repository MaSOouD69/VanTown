"""LM-016 synthetic fixtures only. No real sites, personal records or network requests."""

import csv
from hashlib import sha256
import json

import pytest

from loadmap.building_review import build, geometry, match_addresses, shortlist
from scripts import building_inventory as inventory
from scripts import building_sources as sources


def square(size):
    x, y = -123, 49
    return {"type": "Polygon", "coordinates": [
        [[x-size, y-size], [x+size, y-size], [x+size, y+size], [x-size, y+size], [x-size, y-size]]]}


def point(y):
    return {"type": "Point", "coordinates": [-123, y]}


def line(y):
    return {"type": "LineString", "coordinates": [[-123.001, y], [-122.999, y]]}


def feature(g, key, **props):
    return {"type": "Feature", "geometry": g, "properties": {
        "review_id": key, "verification": "unverified", "access": "unknown", **props}}


@pytest.fixture
def context():
    return {
        "boundary": [{"name": "Downtown", "geom": square(.01)}],
        "streets": [{"hblock": "100 TEST ST", "geom": line(49)}],
        "lanes": [feature(line(49.0001), "lane-A", street="TEST ST", block="100")],
        "loading": [
            feature(point(49.0002), "post-A", kind="meter_post", label="CVLZ", flags=""),
            feature(point(49), "post-B", kind="meter_post", label="LOADING ZONE", flags="Other"),
            feature(line(49), "ticket", kind="ticket_block_segment", block="100 TEST ST"),
        ],
    }


@pytest.fixture
def data():
    return {
        "licences": [
            dict(licencersn="synthetic-id-one", house="101", street="test\u00a0st", businesstype="Hotel or Motel"),
            dict(licencersn="synthetic-id-two", house="101", street="TEST  ST", businesstype="Restaurant"),
        ],
        "addresses": [dict(civic_number="101", std_street="TEST ST", p_parcel_id="parcel-a",
                           site_id="site-a", geom=point(49))],
        "outlines": [dict(outline_id=7, parcel_id="parcel-a", geom=square(.0004))],
    }


def test_exact_address_and_projected_distances_ignore_flagged_meter(data, context):
    review = build(data, context, sources.CATEGORY)
    c, = review["rows"]
    assert c["uses"] == {"Hotel": 1, "Food service": 1} and c["licences"] == 2
    assert c["address"] == "101 TEST ST" and c["rank"] == 1
    assert c["point"] == point(49) and c["outline"] == square(.0004)
    assert c["lane"]["metres"] == pytest.approx(11.1, abs=.1)
    assert c["meter"] == {"id": "post-A", "label": "CVLZ", "metres": 22.2}
    assert c["access"] == "unknown" and c["verification"] == "unverified"
    data["licences"].reverse()
    assert build(data, context, sources.CATEGORY) == review


@pytest.mark.parametrize("case", ["multiple", "alias", "boundary", "missing parcel", "hole"])
def test_unresolved_addresses_are_held(data, context, case):
    row = data["addresses"][0]
    poly = context["boundary"][0]["geom"]
    if case == "multiple":
        data["addresses"].append({**row, "p_parcel_id": "parcel-b"})
    elif case == "alias":
        row["std_street"] = "TEST STREET"
    elif case == "boundary":
        row["geom"] = point(49.01)
    elif case == "missing parcel":
        row["p_parcel_id"] = None
    else:
        poly["coordinates"].append(square(.0001)["coordinates"][0])
    _, area = geometry(poly, {"Polygon"})
    matches, held = match_addresses(data, area, sources.CATEGORY)
    assert not matches and len(held) == 1 and "point" not in held[0]


@pytest.mark.parametrize("case", ["wrong parcel", "ambiguous", "outside", "no footprint"])
def test_uncertain_historical_outlines_cannot_qualify_for_shortlist(case, data, context):
    if case == "wrong parcel":
        data["outlines"][0]["parcel_id"] = "other"
    elif case == "ambiguous":
        data["outlines"].append({**data["outlines"][0], "outline_id": 8})
    elif case == "outside":
        data["outlines"][0]["geom"] = square(.02)
    else:
        data["outlines"] = []
    c, = build(data, context, sources.CATEGORY)["rows"]
    assert c["lane"] and c["meter"] and c["outline"] is None and "rank" not in c


def test_near_either_feature_but_never_ticket_history_alone(data, context):
    context["loading"][0]["geometry"] = point(49.002)
    c, = build(data, context, sources.CATEGORY)["rows"]
    assert c["meter"] is None and c["lane"] and "rank" not in c
    context["lanes"][0]["geometry"] = line(49.002)
    with pytest.raises(ValueError, match="No nearby"):
        build(data, context, sources.CATEGORY)
    context["loading"][0]["geometry"] = point(49)
    c, = build(data, context, sources.CATEGORY)["rows"]
    assert c["lane"] is None and c["meter"]["metres"] == 0 and "rank" not in c


def test_cutoff_uses_unrounded_projected_distance(data, context):
    # Both distances display as 50.0 m. Only the first falls inside the review radius.
    context["loading"][0]["geometry"] = point(49.0004497)
    inside, = build(data, context, sources.CATEGORY)["rows"]
    assert inside["meter"]["metres"] == 50.0 and inside["rank"] == 1
    context["loading"][0]["geometry"] = point(49.00045)
    outside, = build(data, context, sources.CATEGORY)["rows"]
    assert outside["meter"] is None and "rank" not in outside


def test_representatives_preserve_distinct_licence_counts_and_limit():
    def candidate(name, n, shape_id, distance):
        return dict(address=name, licences=n, outline_id=shape_id,
                    lane={"metres": 10}, meter={"metres": distance})
    rows = [candidate("B", 5, 1, 20), candidate("A", 5, 1, 20), candidate("C", 5, 2, 15)]
    rows.extend(candidate(str(i), 1, i, 20) for i in range(3, 30))
    shortlist(rows)
    assert "rank" not in rows[0] and rows[1]["rank"] == 2 and rows[2]["rank"] == 1
    assert rows[1]["licences"] == 5
    assert len({r["outline_id"] for r in rows if "rank" in r}) == 20


@pytest.mark.parametrize("case", ["duplicate", "type", "formula", "point", "open ring",
                                   "outside lane", "prior access", "multiple areas"])
def test_reject_invalid_or_changed_input(data, context, case):
    if case == "duplicate":
        data["licences"].append(data["licences"][0])
    elif case == "type":
        data["licences"][0]["businesstype"] = "Outside sample"
    elif case == "formula":
        data["licences"][0]["house"] = "=1+1"
    elif case == "point":
        data["addresses"][0]["geom"]["coordinates"] = [49, -123]
    elif case == "open ring":
        data["outlines"][0]["geom"]["coordinates"][0].pop()
    elif case == "outside lane":
        context["lanes"][0]["geometry"] = line(49.01)
    elif case == "prior access":
        context["loading"][0]["properties"]["access"] = "public"
    elif case == "multiple areas":
        context["boundary"] *= 2
    with pytest.raises(ValueError):
        build(data, context, sources.CATEGORY)


def fake_download(data, monkeypatch):
    files = {"licence.html": sources.NOTICE.encode()}
    for name, rows in data.items():
        files[name + ".json"] = json.dumps(rows).encode()
        files[name + "-count.json"] = json.dumps({"total_count": len(rows)}).encode()
    for name, fields in sources.FIELDS.items():
        meta = dict(publisher="City of Vancouver", license="Open Government Licence - Vancouver",
                    license_url=sources.LICENCE, attributions=[], modified="2026-01-01")
        files[f"{name}.meta.json"] = json.dumps(dict(dataset_id=name, metas={"default": meta},
            fields=[dict(name=k, type=v) for k, v in fields.items()])).encode()
    monkeypatch.setattr(sources, "download", {url: files[k] for k, url in sources.URLS.items()}.__getitem__)
    return files


def test_strict_raw_field_allowlist_counts_and_snapshot(tmp_path, data, monkeypatch):
    files = fake_download(data, monkeypatch)
    folder = tmp_path / "bronze"
    sources.acquire(folder)
    assert sources.verify(folder)[0] == data
    with pytest.raises(FileExistsError):
        sources.acquire(folder)
    with (folder / "addresses.json").open("ab") as f:
        f.write(b" ")
    with pytest.raises(ValueError, match="changed"):
        sources.verify(folder)
    files["outlines-count.json"] = b'{"total_count":2}'
    with pytest.raises(ValueError, match="Incomplete"):
        sources.rows(files)
    data["licences"][0]["unit"] = "skip"
    fake_download(data, monkeypatch)
    with pytest.raises(ValueError, match="fields"):
        sources.acquire(tmp_path / "private")
    assert not (tmp_path / "private").exists()


def test_offline_pack_excludes_unused_fields_and_preserves_existing_work(tmp_path, data, context, monkeypatch):
    data["licences"][0]["street"] = data["licences"][1]["street"] = "TEST </script>"
    data["addresses"][0]["std_street"] = "TEST </script>"
    data["licences"].append(dict(licencersn="synthetic-id-three", house="89",
                                  street="UNRESOLVED ST", businesstype="Restaurant"))
    fake_download(data, monkeypatch)
    sources.acquire(tmp_path / "raw")
    data, report = sources.verify(tmp_path / "raw")
    monkeypatch.setattr(inventory, "LEAFLET", tmp_path)
    (tmp_path / "dist").mkdir()
    (tmp_path / "package.json").write_text('{"version":"1.9.4"}')
    for name in ["LICENSE", "dist/leaflet.css", "dist/leaflet.js"]:
        (tmp_path / name).write_text("")
    with pytest.raises(ValueError, match="under data/silver"):
        inventory.generate(tmp_path / "public")
    review = build(data, context, sources.CATEGORY)
    html = inventory.map_html(review, report)
    assert r"TEST \u003c/SCRIPT>" in html and "TEST </SCRIPT>" not in html
    assert "default-src 'none'" in html and "UNRESOLVED" not in html and "parcel-a" not in html
    folder = tmp_path / "review"
    inventory.write_pack(folder, review, report, {}, html)
    with pytest.raises(FileExistsError):
        inventory.write_pack(folder, review, report, {}, html)
    with (folder / "shortlist.csv").open(encoding="utf-8-sig") as stream:
        row, = csv.DictReader(stream)
    geo, = json.loads((folder / "addresses.geojson").read_bytes())["features"]
    assert geo["properties"]["review_id"] == row["review_id"] and geo["geometry"] == point(49)
    audit = json.loads((folder / "audit.json").read_bytes())
    for file, digest in audit["sha256"].items():
        raw = (folder / file).read_bytes()
        assert b"synthetic-id" not in raw and sha256(raw).hexdigest() == digest


def test_require_matching_earlier_maps_and_unchanged_geometry(tmp_path, data, context, monkeypatch):
    fake_download(data, monkeypatch)
    sources.acquire(tmp_path / "raw")
    _, report = sources.verify(tmp_path / "raw")
    location = tmp_path / "bronze/lm-015"
    location.mkdir(parents=True)
    for key in ("boundary", "streets"):
        file = key + ".json"
        raw = json.dumps(context[key]).encode()
        (location / file).write_bytes(raw)
        report["files"][file] = {"sha256": sha256(raw).hexdigest()}
    for task, name, key in [("lm-014", "evidence.geojson", "loading"), ("lm-015", "lanes.geojson", "lanes")]:
        folder = tmp_path / "silver" / task
        folder.mkdir(parents=True)
        raw = json.dumps(dict(type="FeatureCollection", features=context[key], attribution=sources.NOTICE)).encode()
        (folder / name).write_bytes(raw)
        audit = {"sources": {**report, "task": task.upper()}, "sha256": {name: sha256(raw).hexdigest()}}
        (folder / "audit.json").write_text(json.dumps(audit))
    assert inventory.previous(tmp_path)[0] == context
    (location / "streets.json").write_bytes(b"[]")
    with pytest.raises(ValueError, match="Changed streets"):
        inventory.previous(tmp_path)
    (folder / "lanes.geojson").write_bytes(b"[]")
    with pytest.raises(ValueError, match="changed lm-015"):
        inventory.previous(tmp_path)
