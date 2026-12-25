"""Offline LM-003 tests. All evidence and meter rows are synthetic and temporary."""

import json

import pytest

from scripts import bronze_sample as bronze


@pytest.fixture
def source(monkeypatch):
    rows = [
        dict.fromkeys(bronze.SCHEMA) | {
            "meter_id": f"synthetic-{index}",
            "local_area": "Downtown",
            "prohibition_1_zone": "LOADING ZONE",
            "geom": {"type": "Feature", "geometry": {"type": "Point", "coordinates": [index, 1]}},
        } for index in range(5)
    ]
    responses = {
        "catalogue.json": {
            "dataset_id": "parking-meters",
            "fields": [{"name": k, "type": v} for k, v in bronze.SCHEMA.items()],
            "metas": {"default": {
                "publisher": "City of Vancouver", "modified": "2026-01-01T00:00:00Z",
                "geometry_types": ["Point"], "license": "Open Government Licence - Vancouver",
                "license_url": bronze.LICENCE, "attributions": None,
            }},
        },
        "counts.json": {"results": [{"n": 8, "ids": 8}]},
        "licence.html": bronze.NOTICE.encode("ascii", errors="backslashreplace"),
        "records.json": {"total_count": 8, "results": rows},
    }
    requested = []

    def fetch(url):
        requested.append(url)
        name = next(key for key, value in bronze.URLS.items() if value == url)
        data = responses[name]
        return data if isinstance(data, bytes) else encode(data)

    monkeypatch.setattr(bronze, "download", fetch)
    return responses, requested


def encode(data):
    return b" \r\n" + json.dumps(data, indent=3).encode() + b"\r\n"


def test_capture_preserves_bytes_and_verification_is_offline(tmp_path, source):
    responses, requested = source
    folder = tmp_path / "synthetic"
    bronze.acquire(folder)
    records = folder / "records.json"
    assert records.read_bytes() == encode(responses["records.json"])
    assert sum("order_by=" in url for url in requested) == 1
    requested.clear()
    with pytest.raises(FileExistsError):
        bronze.acquire(folder)
    bronze.verify(folder)
    assert requested == []
    # Even a whitespace-only change must invalidate an otherwise identical page.
    records.write_bytes(records.read_bytes().strip())
    with pytest.raises(ValueError):
        bronze.verify(folder)


@pytest.mark.parametrize("change", ["licence", "notice", "schema", "insufficient_keys"])
def test_preflight_stops_before_requesting_records(tmp_path, source, change):
    responses, requested = source
    if change == "licence":
        responses["catalogue.json"]["metas"]["default"]["license"] = "Changed"
    elif change == "notice":
        responses["licence.html"] = b"Contains information licensed under different terms"
    elif change == "schema":
        responses["catalogue.json"]["fields"].pop()
    else:
        responses["counts.json"]["results"] = [{"n": 4, "ids": 4}]
    with pytest.raises(ValueError):
        bronze.acquire(tmp_path / "synthetic")
    assert bronze.URLS["records.json"] not in requested


def test_verification_rejects_replaced_source_keys(tmp_path, source):
    folder = tmp_path / "synthetic"
    bronze.acquire(folder)
    path = folder / "manifest.json"
    report = json.loads(path.read_bytes())
    report["meter_ids"][0] = "synthetic-another"
    path.write_bytes(encode(report))
    with pytest.raises(bronze.SampleError):
        bronze.verify(folder)


@pytest.mark.parametrize("change", [
    {"meter_id": "synthetic-1"}, {"meter_id": " "}, {"local_area": "Outside"},
    {"prohibition_1_zone": "OTHER"}, {"geom": None},
    {"geom": {"type": "Point", "coordinates": [49, -123]}},
    {"geom": {"type": "LineString", "coordinates": [[0, 1], [1, 2]]}},
])
def test_bad_sample_preserves_original_without_completion_marker(tmp_path, source, change):
    responses, _ = source
    page = responses["records.json"]
    page["results"][0].update(change)
    folder = tmp_path / "synthetic"
    with pytest.raises(ValueError):
        bronze.acquire(folder)
    assert (folder / "records.json").read_bytes() == encode(page)
    assert not (folder / "manifest.json").exists()
