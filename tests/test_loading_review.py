"""Synthetic only. These tests use no City files, network services or private pins."""

import csv
from hashlib import sha256
import json

import pytest

from loadmap.loading_review import build, downtown, geometry, meter_posts
from scripts import loading_inventory as inventory
from scripts import loading_sources as sources

BOX = (-123.02, 48.98, -122.98, 49.02)


def line(key, *points):
    return {"hblock": key, "geom": {"type": "LineString", "coordinates": list(points)}}


def ticket(street="SAMPLE ST", block=100):
    return dict(street=street, block=block, n=3, first="2026-01-01", last="2026-09-30")


def meter(key, post=10, x=-123, y=49.00006, **overrides):
    row = dict(meter_id=key, post_feature_id=post, local_area="Downtown",
               geom={"type": "Point", "coordinates": [x, y]}, service_status="In Service",
               prohibition_1_zone=None, prohibition_2_zone="CVLZ", prohibition_override="No")
    return {**row, **overrides}


@pytest.fixture
def sample():
    ring = [[-123.01, 48.99], [-122.99, 48.99], [-122.99, 49.01], [-123.01, 49.01], [-123.01, 48.99]]
    return {
        "boundary": [{"name": "Downtown", "geom": {"type": "Polygon", "coordinates": [ring]}}],
        "streets": [line("100 SAMPLE ST", [-123.005, 49], [-123, 49]),
                    line("100 SAMPLE ST", [-123, 49], [-122.995, 49])],
        "segment-counts": [{"hblock": "100 SAMPLE ST", "n": 2}],
        "blocks": [ticket()], "meters": [meter("A"), meter("B")],
    }


def add_line(sample, road, total=1):
    sample["streets"].append(road)
    sample["segment-counts"].append({"hblock": road["hblock"], "n": total})


def test_group_post_keep_segments_and_count_tickets_only_once(sample):
    report = build(sample, BOX)
    post, = report["posts"]
    block, = report["blocks"]
    assert post["meter_ids"] == "A | B" and post["records"] == 2
    assert post["near_block"] == "100 SAMPLE ST" and post["near_ticket_block"]
    assert post["centreline_m"] == pytest.approx(6.7, abs=0.1)
    assert block["nearby_cvlz_posts"] == 1 and block["tickets"] == 3
    assert len(report["streets"][block["block"]]) == 2
    sample["meters"].reverse()
    assert report == build(sample, BOX)


def test_skip_outside_and_flag_conflicting_area_or_boundary(sample):
    area = downtown(sample["boundary"], BOX)
    rows = [meter("C", x=-123.01), meter("D", x=-123.012),
            meter("E", local_area="Other"), meter("F", x=-123.012, local_area="Other")]
    assert meter_posts(rows, area) == ([], {"boundary_or_area_conflict": 3, "outside": 1})


def test_boundary_missing_segments_and_wider_ranges_are_held(sample):
    add_line(sample, line("200 EDGE ST", [-123.01, 49], [-123.004, 49]))
    add_line(sample, line("300 PART ST", [-123, 49.002], [-122.994, 49.002]), total=2)
    add_line(sample, line("400-500 WIDE ST", [-123, 49.003], [-122.994, 49.003]))
    add_line(sample, line("600 OUT ST", [-123.011, 49], [-123.012, 49]))
    sample["blocks"] += [ticket("EDGE ST", 200), ticket("PART ST", 300), ticket("WIDE ST", 500),
                         ticket("OUT ST", 600), ticket("NO MATCH ST", 700)]
    report = build(sample, BOX)
    assert list(report["streets"]) == ["100 SAMPLE ST", "400-500 WIDE ST"]
    assert len(report["blocks"]) == 1
    assert [r["block"] for r in report["held"]] == ["200 EDGE ST", "300 PART ST", "500 WIDE ST"]
    assert report["held"][-1]["street_range"] == "400-500 WIDE ST"
    assert report["excluded_ticket_groups"] == {"outside": 1, "no_exact_match_in_window": 1}


@pytest.mark.parametrize("case", ["far", "tie", "nearest crosses boundary"])
def test_leave_ambiguous_proximity_unassigned(sample, case):
    if case == "far":
        sample["meters"] = [meter("C", y=49.001)]
    else:
        end = -122.989 if case == "nearest crosses boundary" else -122.994
        y = 49.00006 if case == "nearest crosses boundary" else 49.00012
        add_line(sample, line("200 OTHER RD", [-123.005, y], [end, y]))
    report = build(sample, BOX)
    assert report["posts"][0]["centreline_m"] is None
    assert not report["posts"][0]["near_block"]
    assert inventory.summary(report)["first_checks"] == 0


def test_keep_regular_and_conflicted_posts_out_of_first_checks(sample):
    sample["meters"] = [meter("A", prohibition_2_zone="LOADING ZONE"),
                        meter("B", 11, prohibition_1_zone="TAXI ZONE", prohibition_override="Yes"),
                        meter("C", 12, service_status=None)]
    report = build(sample, BOX)
    assert inventory.summary(report)["first_checks"] == 0
    assert len(report["posts"]) == 3
    assert "TAXI ZONE" in report["posts"][1]["flags"]
    assert "override" in report["posts"][1]["flags"]
    assert "service" in report["posts"][2]["flags"]


@pytest.mark.parametrize("extra", [meter("A"), meter("C", x=-123.001),
                                    meter("C", prohibition_2_zone="LOADING ZONE"),
                                    meter("=1+1"), meter("C", post=None)])
def test_reject_unsafe_or_conflicting_post_input(sample, extra):
    sample["meters"].append(extra)
    with pytest.raises(ValueError):
        build(sample, BOX)


@pytest.mark.parametrize("extra", [ticket(), {**ticket("OTHER RD"), "last": "2026-10-01"},
                                   ticket("OTHER RD", 123), ticket(" @formula")])
def test_reject_invalid_ticket_groups(sample, extra):
    sample["blocks"].append(extra)
    with pytest.raises(ValueError):
        build(sample, BOX)


def test_validate_area_and_coordinates(sample):
    boundary = sample["boundary"]
    with pytest.raises(ValueError):
        downtown(boundary * 2, BOX)
    with pytest.raises(ValueError):
        downtown(boundary, (-123, 49, -122, 50))
    boundary[0]["geom"]["coordinates"][0].pop()
    with pytest.raises(ValueError):
        downtown(boundary, BOX)
    for point in [None, [49, -123], [-123, 49, 0], [-123, float("nan")]]:
        with pytest.raises(ValueError):
            geometry({"geom": {"type": "Point", "coordinates": point}}, {"Point"})


def capture(folder, sample):
    # Simulate both single and repeated count rows from the export API.
    data = {**sample, "totals": [{"n": 3}] * 3, "meter-total": [{"n": 2}], "street-total": [{"n": 2}]}
    files = {f"{name}.json": json.dumps(rows).encode() for name, rows in data.items()}
    files["licence.html"] = sources.NOTICE.encode()
    for name, fields in sources.SCHEMAS.items():
        meta = dict(publisher="City of Vancouver", license="Open Government Licence - Vancouver",
                    license_url=sources.LICENCE, attributions=[], modified="2026-10-01", records_count=2)
        metadata = dict(dataset_id=name, metas={"default": meta},
                        fields=[dict(name=k, type=v) for k, v in fields.items()])
        files[f"{name}.meta.json"] = json.dumps(metadata).encode()
    times = dict.fromkeys(files, "2026-10-02T00:00:00.000Z")
    files["manifest.json"] = json.dumps(sources.manifest(files, times)).encode()
    for name, raw in files.items():
        (folder / name).write_bytes(raw)


def test_offline_verification_detects_tampering_and_preserves_capture(tmp_path, sample):
    capture(tmp_path, sample)
    assert sources.verify(tmp_path)[0]["meters"] == sample["meters"]
    with pytest.raises(FileExistsError):
        sources.acquire(tmp_path)
    with (tmp_path / "blocks.json").open("ab") as f:
        f.write(b" ")
    with pytest.raises(ValueError, match="Changed evidence"):
        sources.verify(tmp_path)


@pytest.mark.parametrize("kind", ["meters", "blocks", "segment-counts"])
def test_consistent_hashes_do_not_excuse_incomplete_queries(tmp_path, sample, kind):
    if kind == "meters":
        sample[kind].pop()
    else:
        sample[kind][0]["n"] = 1
    capture(tmp_path, sample)
    with pytest.raises(ValueError, match="Incomplete"):
        sources.verify(tmp_path)


def test_pack_provenance_and_allowlist(tmp_path, sample, monkeypatch):
    sample["meters"][0].update(meter_id="A</script>", ignored="omit-this-field")
    capture(tmp_path, sample)
    data, manifest = sources.verify(tmp_path)
    review = build(data, BOX)
    # Python CI does not install Node. Supply a synthetic Leaflet package.
    monkeypatch.setattr(inventory, "LEAFLET", tmp_path)
    (tmp_path / "dist").mkdir()
    (tmp_path / "package.json").write_text('{"version":"1.9.4"}')
    for file in ["dist/leaflet.js", "dist/leaflet.css", "LICENSE"]:
        (tmp_path / file).write_text("")
    html = inventory.map_html(review, manifest)
    assert "A</script>" not in html and r"A\u003c/script>" in html
    assert "default-src 'none'" in html and sources.NOTICE in html
    pack = tmp_path / "pack"
    inventory.write_pack(pack, review, manifest, html)
    with pytest.raises(FileExistsError):
        inventory.write_pack(pack, review, manifest, html)
    with (pack / "first-checks.csv").open(encoding="utf-8-sig") as stream:
        block, = csv.DictReader(stream)
    assert block["source_sha256"] == manifest["files"]["blocks.json"]["sha256"]
    features = json.loads((pack / "evidence.geojson").read_bytes())["features"]
    assert [f["geometry"]["type"] for f in features] == ["LineString", "LineString", "Point"]
    assert features[0]["properties"]["review_id"] == block["review_id"]
    assert all(f["properties"]["access"] == "unknown" and
               f["properties"]["verification"] == "unverified" for f in features)
    audit = json.loads((pack / "audit.json").read_bytes())
    for name, checksum in audit["sha256"].items():
        raw = (pack / name).read_bytes()
        assert checksum == sha256(raw).hexdigest()
        assert b"omit-this-field" not in raw
