"""Stage a reviewed LoadMap build in a new directory, without publishing it."""

import re
import tempfile
from pathlib import Path


def prepare_pages(root: Path, destination: Path) -> None:
    """Copy only the phone pilot's expected files. Never update an existing tree."""
    build = root / "frontend" / "dist"
    if build.is_symlink() or build.is_junction() or not build.is_dir():
        raise ValueError("Build the frontend first")

    entries = list(build.rglob("*"))
    if any(p.is_symlink() or p.is_junction() for p in entries):
        raise ValueError("Links are not allowed in the Pages build")
    files = {p.relative_to(build).as_posix() for p in entries if p.is_file()}
    expected = {"index.html", "mark.svg", "block.svg", "third-party.txt"}
    if not expected <= files:
        raise ValueError("Missing a required Pages file")
    html = (build / "index.html").read_text(encoding="utf-8")
    for extension in ("js", "css"):
        paths = re.findall(rf'["\']\./(assets/index-[\w-]+\.{extension})["\']', html)
        if len(paths) != 1:
            raise ValueError(f"Expected one relative {extension} bundle in index.html")
        expected.add(paths[0])
    if files != expected:
        raise ValueError("Unexpected or missing files in the Pages build")
    for name in ("mark.svg", "block.svg"):
        if (build / name).read_bytes() != (root / "frontend" / "public" / name).read_bytes():
            raise ValueError("Artwork differs from the reviewed source")

    destination.mkdir(exist_ok=False)
    (destination / "assets").mkdir()
    for name in sorted(expected):
        (destination / name).write_bytes((build / name).read_bytes())
    (destination / "LICENSE.txt").write_bytes((root / "LICENSE").read_bytes())
    (destination / ".nojekyll").touch()


if __name__ == "__main__":
    output = Path(tempfile.mkdtemp(prefix="loadmap-pages-")) / "site"
    prepare_pages(Path(__file__).resolve().parents[1], output)
    print(output)
