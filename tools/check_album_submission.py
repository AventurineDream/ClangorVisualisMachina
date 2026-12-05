"""Validate and audit user-submitted performance scores in a read-only PR job."""

from __future__ import annotations

import hashlib
import json
import sys
import tempfile
from pathlib import Path
from subprocess import check_output, run

from publish_studio_albums import _card, audit_visuals


def _sha256(directory: Path) -> dict:
    """Digest all output artifacts for an exact comparison across renders."""
    return {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in directory.iterdir()
        if path.is_file()
    }


def _affected_albums(root: Path, changed: set[Path]) -> set[Path]:
    """Find directly edited albums and Studio albums using edited shared inputs."""
    albums = {
        root.joinpath(*path.parts[:3])
        for path in changed
        if path.parts[0] == "albums" and len(path.parts) >= 4
    }
    if not any(path.parts[0] in ("bands", "visual-groups") for path in changed):
        return albums
    for path in (root / "albums").glob("*/*/album.md"):
        album = path.parent
        card = _card(path)["album"]
        if card.get("spec") != 2 or not any((album / "performance").glob("*.toml")):
            continue
        band = next((root / "bands").glob(f"{card['band']}-*.md"))
        rig = band.parent / _card(band)["band"]["rig"]
        style = Path("visual-groups/styles") / f"{card['visual_group']}.toml"
        if changed.intersection({band.relative_to(root), rig.relative_to(root), style}):
            albums.add(album)
    return albums


def main() -> None:
    """Check changed album submissions recorded in the pull request branch."""
    base = sys.argv[1]
    changed = check_output(["git", "diff", "--name-only", "-z", f"{base}...HEAD"]).decode()
    albums = _affected_albums(Path("."), {Path(name) for name in changed.split("\x00") if name})
    previous_files = check_output(
        ["git", "ls-tree", "-rz", "--name-only", base, "--", "albums"]
    ).decode()
    previous = {Path(name) for name in previous_files.split("\x00") if name}
    previously_studio = {
        path.parent.parent
        for path in previous
        if path.suffix == ".toml" and path.parent.name == "performance"
    }
    for album in sorted(albums):
        if not (album / "album.md").is_file():
            continue
        card = _card(album / "album.md")["album"]
        if (
            card.get("spec") != 2
            and album / "album.md" in previous
            and album not in previously_studio
        ):
            continue
        if card.get("spec") != 2 or not any((album / "performance").glob("*.toml")):
            raise ValueError(f"{album} requires a Spec v2 card and a Studio score per track")
        if not (album / "cover.jpg").is_file():
            raise ValueError(f"{album} requires cover.jpg")
        band = next(Path("bands").glob(f"{card['band']}-*.md"))
        band_card = _card(band)["band"]
        rig = band.parent / band_card["rig"]
        family = band_card["slug"].replace("-", "_")
        style = Path("visual-groups/styles") / f"{card['visual_group']}.toml"
        with tempfile.TemporaryDirectory(prefix="cvm-submission-") as directory:
            first, second = Path(directory) / "first", Path(directory) / "second"
            for output in (first, second):
                run(
                    ["cvm", "render", str(album), "--rig", str(rig), "--output", str(output)],
                    check=True,
                )
            scores = [json.loads(path.read_text()) for path in sorted(first.glob("*.score.json"))]
            expected = [_card(album / path)["track"]["title"] for path in card["tracks"]]
            if [score["title"] for score in scores] != expected:
                raise ValueError(f"{album} needs one performance score per track in title order")
            if _sha256(first) != _sha256(second):
                raise ValueError(f"{album} render is nondeterministic")
            audit_visuals(first, family, style)


if __name__ == "__main__":
    main()
