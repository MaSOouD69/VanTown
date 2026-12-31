"""Synthetic research packs only. No City requests, database or application storage."""

import csv
from hashlib import sha256
import json
from uuid import UUID

import pytest

from loadmap.research import build
from scripts import research_map as review

SOURCE = sha256(b"synthetic").hexdigest()


def meta(i):
    return dict(review_id=str(UUID(int=i)), access="unknown", verification="unverified")


def feature(geometry, i, **fields):
    return dict(type="Feature", geometry=geometry, properties={**meta(i), **fields})


def square(radius):
    ring = [[-123 + radius*x, 49 + radius*y] for x, y in
            ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]
    return dict(type="Polygon", coordinates=[ring])


@pytest.fixture
def dataset():
    line = dict(type="LineString", coordinates=[[-123, 49.001], [-123.001, 49.001]])
    multi = dict(type="MultiLineString", coordinates=[[[-123.001, 49.001], [-123.002, 49.001]]])
    point = dict(type="Point", coordinates=[-123, 49])
    block = "100 TEST ST"
    segment = dict(kind="ticket_block_segment", block=block)
    return {
        "boundary": [dict(name="Downtown", geom=square(.01))],
        "streets": [dict(hblock=block, geom=line), dict(hblock=block, geom=multi)],
        "blocks": [dict(**meta(1), block=block, tickets="9", first="2026-02-01", last="2026-03-01",
                        nearby_cvlz_posts="1", source_sha256=SOURCE, attribution=review.NOTICE)],
        "loading": [
            feature(line, 1, **segment), feature(multi, 1, **segment),
            feature(point, 2, kind="meter_post", label="CVLZ", post=1, meter_ids="A", flags="",
                    longitude=-123, latitude=49, near_block=block, centreline_m=8, near_ticket_block=True),
            feature(point, 3, kind="meter_post", label="LOADING ZONE", post=2, meter_ids="B",
                    flags="Check label", longitude=-123, latitude=49, near_block="",
                    centreline_m=None, near_ticket_block=False),
        ],
        "lanes": [feature(line, 4, block="100", street="TEST ST", length_m=11.1, source_row=2,
                          near_a=None, near_b="EXAMPLE ST", source_sha256=SOURCE)],
        "addresses": [feature(point, 5, address="101 TEST ST", licences=2, activity="Office (1) | Retail (1)",
                              outline_2015=7, parcel="synthetic", rank=1, longitude=-123, latitude=49,
                              lane_review_id=meta(4)["review_id"], lane_label=block, lane_m=11.1,
                              meter_review_id=meta(2)["review_id"], meter_label="CVLZ", meter_m=5,
                              attribution=review.NOTICE, private_note="DO NOT COPY")],
        "outlines": [dict(parcel_id="synthetic", outline_id=7, geom=square(.002))],
    }


def test_combines_all_layers_and_counts_each_block_once(dataset):
    result = build(dataset)
    assert result["counts"] == dict(addresses=1, lanes=1, cvlz=1, general=1, tickets=1,
                                    outlines=1, streets=2, shortlist=1, both=1,
                                    first_checks=1, tickets_issued=9)
    items = {item["kind"]: item for item in result["items"]}
    assert items["tickets"]["geometry"]["geometries"] == [r["geometry"] for r in dataset["loading"][:2]]
    assert items["general"]["metres"] is None
    assert items["general"]["flags"] == "Check label"
    assert items["lanes"]["ends"] == [None, "EXAMPLE ST"]
    assert items["addresses"]["lane"]["id"] == items["lanes"]["id"]
    assert items["addresses"]["post"]["id"] == items["cvlz"]["id"]
    assert items["outlines"]["address"] == items["addresses"]["id"]
    assert "DO NOT COPY" not in json.dumps(result)


def test_lane_only_address_and_exterior_context(dataset):
    dataset["addresses"][0]["properties"].update(
        rank=None, outline_2015=None, meter_review_id=None, meter_m=None, meter_label=None)
    dataset["streets"].append(dict(hblock="OUTSIDE", geom=dict(
        type="LineString", coordinates=[[-123, 49], [-123, 49.02]])))
    result = build(dataset)
    assert result["counts"]["streets"] == 2
    assert result["counts"]["both"] == result["counts"]["shortlist"] == 0
    assert {r["kind"] for r in result["items"]} == {"addresses", "lanes", "tickets", "general", "cvlz"}


@pytest.mark.parametrize("change", [
    {"rank": 2}, {"lane_m": -1}, {"lane_m": None}, {"meter_m": 50.01},
    {"meter_review_id": meta(3)["review_id"], "meter_label": "LOADING ZONE"},
    {"meter_review_id": None}, {"lane_label": "OTHER"}, {"lane_review_id": meta(8)["review_id"]},
    {"activity": "Office (1) | Office (1)"}, {"licences": 3}, {"longitude": 49},
    {"parcel": "wrong"}, {"verification": "verified"}, {"access": "permitted"},
    {"review_id": meta(1)["review_id"]},
])
def test_rejects_inconsistent_address(dataset, change):
    dataset["addresses"][0]["properties"].update(change)
    with pytest.raises(ValueError):
        build(dataset)


def test_hole_and_ambiguous_footprints(dataset):
    dataset["outlines"].append(dataset["outlines"][0])
    with pytest.raises(ValueError, match="Ambiguous"):
        build(dataset)
    dataset["outlines"].pop()
    dataset["outlines"][0]["geom"]["coordinates"].extend(square(.001)["coordinates"])
    with pytest.raises(ValueError, match="missing historical footprint"):
        build(dataset)


@pytest.mark.parametrize("end", [[-123.01, 49], [-123.1, 49], [49, -123], [-123, float("nan")]])
def test_excludes_boundary_crossings_and_bad_coordinates(dataset, end):
    dataset["lanes"][0]["geometry"] = dict(type="LineString", coordinates=[[-123, 49], end])
    with pytest.raises(ValueError):
        build(dataset)


def test_rejects_missing_block_segments(dataset):
    del dataset["loading"][:2]
    with pytest.raises(ValueError, match="Missing segments"):
        build(dataset)


@pytest.mark.parametrize("change", [{"nearby_cvlz_posts": "2"}, {"last": "2026-10-01"},
                                     {"first": "2026-03-02"}, {"tickets": "0"}])
def test_rejects_inconsistent_ticket_claims(dataset, change):
    dataset["blocks"][0].update(change)
    with pytest.raises(ValueError):
        build(dataset)


def write_json(path, value):
    raw = json.dumps(value).encode()
    path.write_bytes(raw)
    return sha256(raw).hexdigest()


@pytest.fixture
def packs(tmp_path, monkeypatch, dataset):
    root = tmp_path / "data"
    silver = root / "silver"
    monkeypatch.setattr(review, "DATA", root)
    monkeypatch.setattr(review, "SILVER", silver)
    dataset["addresses"][0]["properties"]["address"] = "TEST </script><script>escape()"
    counts = {
        "lm-014": dict(ticket_blocks=1, issued_tickets=9, first_checks=1, cvlz_posts=1, posts=2, held_blocks=1),
        "lm-015": dict(segments=1, held=1),
        "lm-016": dict(nearby=1, shortlist=1, both=1, lane=1, meter=1, both_with_outline=1,
                       unresolved={"Synthetic": 2}),
    }
    audits = {}
    for task, mapping in review.INPUTS.items():
        folder, bronze = silver / task, root / "bronze" / task
        folder.mkdir(parents=True)
        bronze.mkdir(parents=True)
        sources = dict(task=task.upper(), publisher="City of Vancouver", licence=review.LICENCE,
                       attribution=review.NOTICE, crs="EPSG:4326", axis_order=["longitude", "latitude"],
                       modified={}, files={"blocks.json": {"sha256": SOURCE}, "lanes.json": {"sha256": SOURCE}})
        audit = audits[task] = dict(sources=sources, counts=counts[task], sha256={})
        for key, name in mapping.items():
            rows = dataset[key]
            if name.endswith(".json"):
                sources["files"][name] = {"sha256": write_json(bronze / name, rows)}
                continue
            path = folder / name
            if name.endswith(".csv"):
                with path.open("w", newline="", encoding="utf-8") as f:
                    writer = csv.DictWriter(f, fieldnames=rows[0])
                    writer.writeheader()
                    writer.writerows(rows)
            else:
                write_json(path, dict(type="FeatureCollection", features=rows, attribution=review.NOTICE))
            audit["sha256"][name] = sha256(path.read_bytes()).hexdigest()
    a, b, c = audits.values()
    files = b["sources"]["files"]
    a["sources"]["files"]["boundary.json"] = files["boundary.json"]
    area = files["boundary.json"]["sha256"]
    c["radius_m"] = 50
    c["context"] = {
        "lm-014": dict(boundary=area, sha256=a["sha256"]["evidence.geojson"]),
        "lm-015": dict(boundary=area, sha256=b["sha256"]["lanes.geojson"],
                       **{"streets.json": files["streets.json"]}),
    }
    for task, audit in audits.items():
        write_json(silver / task / "audit.json", audit)
    return silver, audits


def test_offline_document_uses_only_display_fields_and_preserves_files(packs, tmp_path, monkeypatch):
    silver, _ = packs
    lib = tmp_path / "leaflet"
    (lib / "dist").mkdir(parents=True)
    monkeypatch.setattr(review, "LEAFLET", lib)
    write_json(lib / "package.json", {"version": "1.9.4"})
    for name in ("dist/leaflet.js", "dist/leaflet.css", "LICENSE"):
        (lib / name).write_text("/* mock */", encoding="utf-8")
    dest = silver / "lm-017"
    review.generate(dest)
    raw = (dest / "review.html").read_bytes()
    html = raw.decode()
    assert "TEST </script>" not in html and r"TEST \u003c/script>" in html
    assert all(s not in html for s in ("DO NOT COPY", "source_sha256", "<script src=", "localStorage"))
    assert review.NOTICE in html and "default-src 'none'" in html
    audit = json.loads((dest / "audit.json").read_bytes())
    assert audit["sha256"]["review.html"] == sha256(raw).hexdigest()
    assert audit["held"] == dict(addresses=2, blocks=1, lanes=1)
    assert set(audit["sources"]) == {"lm-014", "lm-015", "lm-016"}
    with pytest.raises(FileExistsError):
        review.generate(dest)
    assert (dest / "review.html").read_bytes() == raw
    for unsafe in (silver / "lm-014" / "copy", silver / ".." / "publish"):
        with pytest.raises(ValueError):
            review.generate(unsafe)
        assert not unsafe.exists()


@pytest.mark.parametrize("path", ["silver/lm-015/lanes.geojson", "bronze/lm-016/outlines.json"])
def test_changed_source_stops_generation(packs, path):
    silver, _ = packs
    (silver.parent / path).write_bytes(b"changed")
    with pytest.raises(ValueError, match="Changed research input"):
        review.generate(silver / "attempt")
    assert not (silver / "attempt").exists()


@pytest.mark.parametrize("section,field,value", [
    ("sources", "publisher", "other"), ("counts", "nearby", 10),
    ("counts", "both_with_outline", 0), ("context", "lm-014", {"boundary": "wrong"}),
])
def test_incompatible_audits_stop_generation(packs, section, field, value):
    silver, audits = packs
    a = audits["lm-016"]
    a[section][field] = value
    write_json(silver / "lm-016/audit.json", a)
    with pytest.raises(ValueError):
        review.prepare()
