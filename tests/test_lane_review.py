"""Synthetic LM-015 fixtures. No calls to real services or personal storage."""

import csv
from hashlib import sha256
import json

import pytest

from loadmap.lane_review import build, downtown
from scripts import lane_inventory as inventory
from scripts import lane_sources as sources

BOX = (-123.02, 48.98, -122.98, 49.02)
DIGEST = "a" * 64


def line(*xy):
    return {"type": "LineString", "coordinates": list(xy)}


def lane(*xy):
    return {"std_street": "EXAMPLE ST", "from_hundred_block": "0",
            "geom": {"type": "Feature", "geometry": line(*xy), "properties": {"note": "omit-me"}}}


@pytest.fixture
def data():
    ring = [[-123.01, 48.99], [-122.99, 48.99], [-122.99, 49.01], [-123.01, 49.01], [-123.01, 48.99]]
    return {
        "boundary": [{"name": "Downtown", "geom": {"type": "Polygon", "coordinates": [ring]}}],
        "streets": [{"hblock": "100 TEST ST", "geom": line([-123.002, 49], [-122.998, 49])}],
        "lanes": [lane([-123, 49.00001], [-123, 49.00041], [-123, 49.00101])],
    }


def test_preserve_every_vertex_and_distinguish_duplicate_labels(data):
    data["lanes"].append(lane([-123.001, 49], [-123.001, 49.001]))
    result = build(data, BOX, DIGEST)
    first, second = result["lanes"]
    assert first["geometry"] == data["lanes"][0]["geom"]["geometry"]
    props = first["properties"]
    assert props["length_m"] == pytest.approx(111.2, abs=0.2)
    assert props["block"] == "0"
    assert props["near_a"] == "TEST ST" and props["near_b"] is None
    assert props["review_id"] != second["properties"]["review_id"]
    assert props["source_row"] == 1 and props["source_sha256"] == DIGEST
    assert props["access"] == "unknown" and props["verification"] == "unverified"
    assert build(data, BOX, DIGEST) == result
    assert build(data, BOX, "b" * 64)["lanes"][0]["properties"]["review_id"] != props["review_id"]


def test_exclude_outside_hold_edges_crossings_and_reversed_duplicates(data):
    data["lanes"] += [
        lane([-123.01, 49], [-123.004, 49]), lane([-123.02, 49], [-122.98, 49]),
        lane([-123.018, 49], [-123.012, 49]),
        lane([-123.004, 49], [-123.005, 49]), lane([-123.005, 49], [-123.004, 49]),
    ]
    result = build(data, BOX, DIGEST)
    assert [r["source_row"] for r in result["held"]] == [2, 3, 5, 6]
    assert result["counts"] == dict(source_rows=6, held=4, outside=1, segments=1,
                                    length_m=result["lanes"][0]["properties"]["length_m"])
    assert "Repeated" in result["held"][-1]["reason"]


def test_do_not_bridge_a_polygon_hole(data):
    data["boundary"][0]["geom"]["coordinates"].append([
        [-123.005, 49.001], [-123.003, 49.001], [-123.003, 49.002],
        [-123.005, 49.002], [-123.005, 49.001]])
    data["lanes"].append(lane([-123.004, 49], [-123.004, 49.003]))
    assert build(data, BOX, DIGEST)["held"][0]["source_row"] == 2


@pytest.mark.parametrize("coords", [None, [[49, -123], [49, -122]], [[-123, 49, 1], [-122, 49, 1]],
                                    [[-123, 49], [-123, 49]], [[float("nan"), 49], [-123, 49]]])
def test_reject_invalid_lines(data, coords):
    data["lanes"][0]["geom"]["geometry"]["coordinates"] = coords
    with pytest.raises(ValueError):
        build(data, BOX, DIGEST)


@pytest.mark.parametrize("name", [None, " =SUM(1)", "name\nbad"])
def test_reject_unusable_city_labels(data, name):
    data["lanes"][0]["std_street"] = name
    with pytest.raises(ValueError):
        build(data, BOX, DIGEST)


def test_require_one_closed_downtown_area_in_the_query_window(data):
    rows = data["boundary"]
    for invalid in ([], rows * 2, [{**rows[0], "name": "Other"}]):
        with pytest.raises(ValueError):
            downtown(invalid, BOX)
    with pytest.raises(ValueError):
        downtown(rows, (-123, 49, -122, 50))
    rows[0]["geom"]["coordinates"][0].pop()
    with pytest.raises(ValueError):
        downtown(rows, BOX)


@pytest.mark.parametrize("road", [
    {"hblock": "200 ANOTHER ST", "geom": line([-123, 49], [-123, 49.002])},
    {"hblock": "100 TEST ST", "geom": line([-123.01, 49], [-123, 49])},
])
def test_suppress_ambiguous_or_boundary_street_hints(data, road):
    data["streets"].append(road)
    assert build(data, BOX, DIGEST)["lanes"][0]["properties"]["near_a"] is None


def capture(folder, data, monkeypatch, count=1):
    files = {f"{name}.json": json.dumps(rows).encode() for name, rows in data.items()}
    files["licence.html"] = sources.NOTICE.encode()
    files["lane-count.json"] = json.dumps({"total_count": count}).encode()
    files["street-count.json"] = b'{"total_count":1}'
    for name, fields in sources.FIELDS.items():
        meta = dict(publisher="City of Vancouver", license="Open Government Licence - Vancouver",
                    license_url=sources.LICENCE, attributions=[], modified="2026-01-01")
        source = dict(dataset_id=name, metas={"default": meta},
                      fields=[dict(name=k, type=v) for k, v in fields.items()])
        files[f"{name}.meta.json"] = json.dumps(source).encode()
    by_url = {url: files[name] for name, url in sources.URLS.items()}
    monkeypatch.setattr(sources, "download", by_url.__getitem__)
    sources.acquire(folder)


def test_offline_source_hashes_licence_and_no_overwrite(tmp_path, data, monkeypatch):
    folder = tmp_path / "raw"
    capture(folder, data, monkeypatch)
    assert sources.verify(folder)[0] == data
    with pytest.raises(FileExistsError):
        sources.acquire(folder)
    with (folder / "lanes.json").open("ab") as stream:
        stream.write(b" ")
    with pytest.raises(ValueError, match="changed"):
        sources.verify(folder)
    (folder / "licence.html").write_bytes(b"unknown terms")
    with pytest.raises(ValueError, match="licence"):
        sources.verify(folder)


def test_reject_truncated_response_even_with_valid_hashes(tmp_path, data, monkeypatch):
    capture(tmp_path / "raw", data, monkeypatch, count=2)
    with pytest.raises(ValueError, match="Incomplete"):
        sources.verify(tmp_path / "raw")


def test_only_allow_matching_city_evidence_in_optional_overlay(tmp_path, data, monkeypatch):
    capture(tmp_path / "raw", data, monkeypatch)
    _, report = sources.verify(tmp_path / "raw")
    area = downtown(data["boundary"], BOX)[1]
    road, = data["streets"]
    props = {"kind": "ticket_block_segment", "block": road["hblock"],
             "access": "unknown", "verification": "unverified", "extra": "omit-me"}
    raw = json.dumps({"type": "FeatureCollection", "attribution": sources.NOTICE,
                      "features": [{"properties": props, "geometry": road["geom"]}]}).encode()
    audit = {"sources": {**report, "task": "LM-014", "modified": {**report["modified"],
                         "parking-meters": "2026-01-02", "parking-tickets": "2026-01-03"}},
             "sha256": {"evidence.geojson": sha256(raw).hexdigest()}}
    (tmp_path / "audit.json").write_text(json.dumps(audit))
    (tmp_path / "evidence.geojson").write_bytes(raw)
    items, context = inventory.loading_context(tmp_path, report, area, data["streets"])
    assert items == [{"label": road["hblock"], "geometry": road["geom"]}]
    assert context["sha256"] == sha256(raw).hexdigest()
    with pytest.raises(ValueError, match="current City segment"):
        inventory.loading_context(tmp_path, report, area, [{**road, "hblock": "200 TEST ST"}])
    (tmp_path / "evidence.geojson").write_bytes(raw + b" ")
    with pytest.raises(ValueError, match="changed"):
        inventory.loading_context(tmp_path, report, area, data["streets"])


def test_pack_stays_local_and_escapes_text(tmp_path, data, monkeypatch):
    data["lanes"][0]["std_street"] = "TEST </script>"
    capture(tmp_path / "raw", data, monkeypatch)
    monkeypatch.setattr(inventory, "BRONZE", tmp_path / "raw")
    monkeypatch.setattr(inventory, "BOX", BOX)
    monkeypatch.setattr(inventory, "SILVER", tmp_path / "silver")
    monkeypatch.setattr(inventory, "LEAFLET", tmp_path)
    (tmp_path / "dist").mkdir()
    (tmp_path / "package.json").write_text('{"version":"1.9.4"}')
    for name in ["LICENSE", "dist/leaflet.css", "dist/leaflet.js"]:
        (tmp_path / name).write_text("")
    folder = inventory.SILVER / "local"
    with pytest.raises(ValueError):
        inventory.generate(tmp_path / "public", False)
    inventory.generate(folder, False)
    with pytest.raises(FileExistsError):
        inventory.generate(folder, False)
    html = (folder / "review.html").read_text(encoding="utf-8")
    assert r"TEST \u003c/script>" in html and "TEST </script>" not in html
    assert "default-src 'none'" in html and sources.NOTICE in html
    with (folder / "lanes.csv").open(encoding="utf-8-sig") as stream:
        row, = csv.DictReader(stream)
    feature, = json.loads((folder / "lanes.geojson").read_bytes())["features"]
    assert feature["properties"]["review_id"] == row["review_id"]
    audit = json.loads((folder / "audit.json").read_bytes())
    assert audit["loading_context"] is None
    for name, digest in audit["sha256"].items():
        raw = (folder / name).read_bytes()
        assert b"omit-me" not in raw and sha256(raw).hexdigest() == digest
