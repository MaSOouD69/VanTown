"""Synthetic LM-017 input only. No real driver reports, app storage or network."""

from hashlib import sha256
import json
from uuid import UUID

import pytest

from scripts import driver_checks as checks


def uid(n):
    return str(UUID(int=n))


@pytest.fixture
def model():
    # At this synthetic point, 0.0001 degrees of latitude is about 11.1 m.
    line = dict(type="LineString", coordinates=[[-123.001, 49.0001], [-122.999, 49.0001]])
    lane = dict(id=uid(1), kind="lanes", name="TEST LANE", geometry=line)
    post = dict(id=uid(2), kind="cvlz", name="Post 0", meters="TEST", label="CVLZ", flags="",
                geometry=dict(type="Point", coordinates=[-123, 48.9999]))
    points = [
        dict(id=uid(i+2), kind="addresses", name=f"Synthetic {i}", rank=i,
             geometry=dict(type="Point", coordinates=[-123, 49]),
             lane=dict(id=lane["id"], metres=11.1), post=dict(id=post["id"], metres=11.1),
             private_note="DO NOT COPY")
        for i in range(20, 0, -1)
    ]
    return dict(
        boundary=dict(type="Polygon", coordinates=[[[-123.01, 48.99], [-122.99, 48.99],
                      [-122.99, 49.01], [-123.01, 49.01], [-123.01, 48.99]]]),
        items=[lane, post, *points, dict(id=uid(30), kind="addresses", rank=None, name="Hidden")],
        streets=[dict(name="TEST ST", geometry=line)], counts=dict(shortlist=20, streets=1))


def snapshot(tmp_path, model):
    folder = tmp_path / "lm-017"
    folder.mkdir()
    payload = json.dumps(model).replace("<", r"\u003c").encode()
    content = b"<script>never_copy()</script>" + checks.MODEL_START + payload + b"</script>"
    (folder / "review.html").write_bytes(content)
    audit = dict(task="LM-017", scope="Offline review only. All access unknown.",
                 licence=checks.LICENCE, attribution=checks.NOTICE, counts=model["counts"],
                 sources={key: {} for key in ("lm-014", "lm-015", "lm-016")},
                 sha256={"review.html": sha256(content).hexdigest()})
    (folder / "audit.json").write_text(json.dumps(audit), encoding="utf-8")
    return folder


def test_independent_stops_in_rank_order_share_unmodified_evidence(tmp_path, model):
    folder = snapshot(tmp_path, model)
    pack, audit_hash = checks.prepare(folder)
    assert audit_hash == sha256((folder / "audit.json").read_bytes()).hexdigest()
    assert pack["snapshot"] == sha256((folder / "review.html").read_bytes()).hexdigest()
    assert [s["rank"] for s in pack["stops"]] == list(range(1, 21))
    assert len({s["id"] for s in pack["stops"]}) == 20
    assert {s["post"]["id"] for s in pack["stops"]} == {uid(2)}
    assert pack["stops"][0]["lane"]["line"] == model["items"][0]["geometry"]["coordinates"]
    assert "Hidden" not in json.dumps(pack)
    assert "DO NOT COPY" not in json.dumps(pack)


@pytest.mark.parametrize("change", [
    {"rank": 1}, {"rank": None}, {"rank": True}, {"id": uid(1)},
    {"lane": None}, {"post": {"id": uid(1), "metres": 11.1}},
    {"lane": {"id": uid(1), "metres": 11.4}}, {"lane": {"id": uid(1), "metres": None}},
    {"post": {"id": uid(2), "metres": 51}},
    {"geometry": {"type": "Point", "coordinates": [49, -123]}},
    {"geometry": {"type": "Point", "coordinates": [-123.01, 49]}},
])
def test_bad_references_ranks_distances_and_coordinates_fail_closed(model, change):
    model["items"][2].update(change)
    with pytest.raises(ValueError):
        checks.stops(model)


def test_rejects_flagged_post_and_mismatched_code(model):
    post = model["items"][1]
    post["flags"] = "Other label"
    with pytest.raises(ValueError):
        checks.stops(model)
    post.update(flags="", label="LOADING ZONE")
    with pytest.raises(ValueError):
        checks.stops(model)


def test_changed_html_and_wrong_attribution_stop_generation(tmp_path, model):
    folder = snapshot(tmp_path, model)
    html = folder / "review.html"
    original = html.read_bytes()
    html.write_bytes(original + b"!")
    with pytest.raises(ValueError, match="Changed"):
        checks.prepare(folder)
    html.write_bytes(original)
    path = folder / "audit.json"
    audit = json.loads(path.read_bytes())
    audit["attribution"] = "missing"
    path.write_text(json.dumps(audit), encoding="utf-8")
    with pytest.raises(ValueError, match="snapshot"):
        checks.prepare(folder)


def test_blank_output_sanitizes_data_and_preserves_prior_files(tmp_path, model, monkeypatch):
    model["items"][2]["name"] = "Test </script><script>mock()"
    folder = snapshot(tmp_path, model)
    lib = tmp_path / "leaflet"
    (lib / "dist").mkdir(parents=True)
    (lib / "package.json").write_text('{"version":"1.9.4"}', encoding="utf-8")
    for name in ("dist/leaflet.js", "dist/leaflet.css", "LICENSE"):
        (lib / name).write_text("/* stub */", encoding="utf-8")
    monkeypatch.setattr(checks, "LEAFLET", lib)
    monkeypatch.setattr(checks, "SILVER", tmp_path)
    checks.generate(folder, "lm-018")
    dest = tmp_path / "lm-018"
    audit = json.loads((dest / "audit.json").read_bytes())
    raw = (dest / "review.html").read_bytes()
    text = raw.decode()
    assert audit["sha256"]["review.html"] == sha256(raw).hexdigest()
    assert audit["candidates"] == 20
    assert r"Test \u003c/script>" in text and "Test </script>" not in text
    for token in ("never_copy", "DO NOT COPY", "<script src=", "fetch(", "localStorage.clear", "indexedDB"):
        assert token not in text
    assert checks.NOTICE in text and "default-src 'none'" in text
    with pytest.raises(FileExistsError):
        checks.generate(folder, "lm-018")
    for unsafe in ("../public", "lm-017", "lm-018/foo"):
        with pytest.raises(ValueError):
            checks.generate(folder, unsafe)
    assert (dest / "review.html").read_bytes() == raw
