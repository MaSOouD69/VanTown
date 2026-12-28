"""Synthetic local fixtures only. Never contact GitHub or inspect real drafts."""

from pathlib import Path

import pytest

from scripts.prepare_pages import prepare_pages


@pytest.fixture
def build(tmp_path: Path) -> Path:
    out = tmp_path / "frontend" / "dist"
    (out / "assets").mkdir(parents=True)
    public = out.parent / "public"
    public.mkdir()
    (tmp_path / "LICENSE").write_text("Test licence")
    (out / "index.html").write_text(
        '<script src="./assets/index-test_A.js"></script><link href="./assets/index-test-B.css">'
    )
    for name in ("block.svg", "mark.svg"):
        (public / name).write_text("<svg/>")
        (out / name).write_text("<svg/>")
    (out / "assets/index-test_A.js").write_text(
        "loadmap.vancouver.drafts.v1 https://masooud69.github.io/VanTown/?v=test"
    )
    for name in ("third-party.txt", "assets/index-test-B.css"):
        (out / name).write_text("test")
    return out


def test_stages_only_the_build_and_notices(tmp_path: Path, build: Path) -> None:
    (tmp_path / "private.json").write_text("synthetic")
    output = tmp_path / "site"
    prepare_pages(tmp_path, output)
    assert {p.relative_to(output).as_posix() for p in output.rglob("*") if p.is_file()} == {
        "index.html", "block.svg", "mark.svg", "assets/index-test_A.js", "assets/index-test-B.css",
        ".nojekyll", "LICENSE.txt", "third-party.txt",
    }
    assert (output / "index.html").read_bytes() == (build / "index.html").read_bytes()
    with pytest.raises(FileExistsError):
        prepare_pages(tmp_path, output)


@pytest.mark.parametrize("name", ["observations.json", ".env", "assets/map.sqlite", "assets/index-old.js"])
def test_unexpected_files_block_staging(tmp_path: Path, build: Path, name: str) -> None:
    (build / name).write_text("synthetic")
    with pytest.raises(ValueError):
        prepare_pages(tmp_path, tmp_path / "site")
    assert not (tmp_path / "site").exists()


@pytest.mark.parametrize("name", ["index.html", "mark.svg"])
def test_rejects_broken_project_paths_or_changed_artwork(tmp_path: Path, build: Path, name: str) -> None:
    (build / name).write_text('<script src="/assets/index-test_A.js"></script>')
    with pytest.raises(ValueError):
        prepare_pages(tmp_path, tmp_path / "site")


def test_preview_requires_its_own_build_and_separate_storage(tmp_path: Path, build: Path) -> None:
    destination = tmp_path / "preview"
    with pytest.raises(ValueError):
        prepare_pages(tmp_path, destination, preview=True)
    preview = build.rename(build.with_name("dist-preview"))
    script = preview / "assets/index-test_A.js"
    stable = script.read_text()
    for bad in (stable, stable.replace("VanTown/?", "VanTown/preview/?"),
                stable.replace(".drafts.", ".preview.drafts.")):
        script.write_text(bad)
        with pytest.raises(ValueError, match="storage key or phone destination"):
            prepare_pages(tmp_path, destination, preview=True)
    script.write_text("loadmap.vancouver.preview.drafts.v1 https://masooud69.github.io/VanTown/preview/?v=test")
    prepare_pages(tmp_path, destination, preview=True)
    assert (destination / "assets/index-test_A.js").read_bytes() == script.read_bytes()
    assert not (destination / ".nojekyll").exists()


def test_stable_rejects_a_mixed_bundle(tmp_path: Path, build: Path) -> None:
    script = build / "assets/index-test_A.js"
    script.write_text(script.read_text() + " loadmap.vancouver.preview.drafts.v1")
    with pytest.raises(ValueError, match="storage key or phone destination"):
        prepare_pages(tmp_path, tmp_path / "site")
