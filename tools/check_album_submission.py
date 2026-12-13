"""Validate changed/new Studio album submissions without blocking legacy albums.

The checker is intentionally diff-scoped. A new album, an album that already
had Studio performance scores at the base revision, or a Studio album affected
by a shared band/rig/style change must render deterministically and pass audio
and visual audits. Legacy albums without performance scores keep their existing
bespoke bundles and are not retroactively forced into Studio.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path


def _card(path: Path) -> dict:
    """Read the TOML card from a band, visual-group, album, or track doc."""
    match = re.search(r"^```toml\n(.*?)^```$", path.read_text(), re.M | re.S)
    if not match:
        raise ValueError(f"{path}: missing TOML card")
    return tomllib.loads(match[1])


def _sha256(directory: Path) -> dict[str, str]:
    """Digest rendered artifacts for an exact determinism comparison."""
    return {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(directory.iterdir())
        if path.is_file()
    }


def _album_dirs(root: Path) -> list[Path]:
    """Return album directories that contain an album card."""
    return sorted(path.parent for path in root.glob("albums/*/*/album.md"))


def _affected_albums(root: Path, changed: set[Path]) -> set[Path]:
    """Find directly edited albums and Studio albums using edited shared inputs."""
    albums = {
        root.joinpath(*path.parts[:3])
        for path in changed
        if len(path.parts) >= 4 and path.parts[0] == "albums"
    }
    if not any(path.parts and path.parts[0] in ("bands", "visual-groups") for path in changed):
        return albums
    for album in _album_dirs(root):
        if not any((album / "performance").glob("*.toml")):
            continue
        card = _card(album / "album.md")["album"]
        if card.get("spec") != 2:
            continue
        band_paths = sorted((root / "bands").glob(f"{card['band']}-*.md"))
        if not band_paths:
            continue
        band = band_paths[0]
        rig_value = _card(band)["band"].get("rig")
        shared = {band.relative_to(root)}
        if rig_value:
            shared.add((band.parent / rig_value).relative_to(root))
        shared.add(Path("visual-groups/styles") / f"{card['visual_group']}.toml")
        visual_group_changed = any(
            len(path.parts) == 2
            and path.parts[0] == "visual-groups"
            and (
                path.name == f"{card['visual_group']}.md"
                or path.name.startswith(f"{card['visual_group']}-")
            )
            for path in changed
        )
        if changed.intersection(shared) or visual_group_changed:
            albums.add(album)
    return albums


def _git_lines(args: list[str]) -> set[Path]:
    """Return NUL-separated git paths as a set."""
    output = subprocess.check_output(args).decode()
    return {Path(name) for name in output.split("\0") if name}


def _check_catalog_indexes(root: Path, changed: set[Path]) -> None:
    """Require both catalog-index copies to stay byte-identical and parseable."""
    copies = [root / "catalog-index.json", root / "src/clangor_visualis_machina/catalog-index.json"]
    if not any(path.relative_to(root) in changed for path in copies):
        return
    if copies[0].read_bytes() != copies[1].read_bytes():
        raise ValueError("catalog-index.json copies differ; update both copies together")
    from clangor_visualis_machina.releases import parse_index

    parse_index(copies[0].read_bytes())


def _check_key(score: Path, track_key: str) -> None:
    """A new album's score copies its track doc's key, which play-along's key lock follows.

    Only a key the player can read (a tonic and a mode, such as ``D dorian``) is required;
    a track doc that describes its harmony some other way leaves the score's key to estimation.
    Albums already published are not asked to change their scores: a changed score would
    re-render and re-release them, so their keys go in ``playalong.keys.CURATED`` instead.
    """
    from clangor_visualis_machina.playalong.keys import parse_key

    if parse_key(track_key) is None:
        return
    declared = tomllib.loads(score.read_text()).get("key", "")
    if declared != track_key:
        raise ValueError(
            f"{score}: key must copy the track doc's key {track_key!r} for play-along "
            f"(found {declared!r})"
        )


def _check_album(root: Path, album: Path, *, is_new: bool, previously_studio: bool) -> bool:
    """Render and audit one affected album, returning whether it was checked."""
    album_card_path = album / "album.md"
    if not album_card_path.is_file():
        return False
    has_scores = any((album / "performance").glob("*.toml"))
    if not is_new and not previously_studio and not has_scores:
        return False  # Legacy bespoke album; do not retroactively require Studio.
    card = _card(album_card_path)["album"]
    if card.get("spec") != 2 or card.get("status") != "final":
        raise ValueError(f"{album}: new/Studio albums require a final Spec v2 album card")
    tracks = card.get("tracks") or []
    scores = sorted((album / "performance").glob("*.toml"))
    if len(scores) != len(tracks):
        raise ValueError(
            f"{album}: requires one Studio performance score per track "
            f"({len(scores)} scores for {len(tracks)} tracks)"
        )
    if is_new:  # a published album keeps its scores; CURATED keys cover it
        for score, track in zip(scores, tracks, strict=True):
            _check_key(score, _card(album / track)["track"].get("key", ""))
    cover = album / "cover.jpg"
    if not cover.is_file() or cover.read_bytes()[:3] != b"\xff\xd8\xff":
        raise ValueError(f"{album}: requires a JPEG cover.jpg")
    band_paths = sorted((root / "bands").glob(f"{card['band']}-*.md"))
    if not band_paths:
        raise ValueError(f"{album}: band doc for {card['band']} not found")
    band = band_paths[0]
    band_card = _card(band)["band"]
    if not band_card.get("rig"):
        raise ValueError(f"{album}: band {card['band']} has no Studio rig")
    rig = band.parent / band_card["rig"]
    style = root / "visual-groups/styles" / f"{card['visual_group']}.toml"
    if not rig.is_file():
        raise ValueError(f"{album}: Studio rig not found: {rig}")
    if not style.is_file():
        raise ValueError(f"{album}: visual style not found: {style}")
    family = band_card["slug"].replace("-", "_")
    with tempfile.TemporaryDirectory(prefix="cvm-submission-") as directory:
        first, second = Path(directory) / "first", Path(directory) / "second"
        for output in (first, second):
            subprocess.run(
                ["cvm", "render", str(album), "--rig", str(rig), "--output", str(output)],
                check=True,
            )
        rendered_scores = [
            json.loads(path.read_text()) for path in sorted(first.glob("*.score.json"))
        ]
        expected = [_card(album / track)["track"]["title"] for track in tracks]
        if [score.get("title") for score in rendered_scores] != expected:
            raise ValueError(f"{album}: performance scores must match track titles and order")
        qa = json.loads((first / "audio-qa.json").read_text())
        if len(qa) != len(tracks):
            raise ValueError(f"{album}: audio QA must cover every movement")
        if _sha256(first) != _sha256(second):
            raise ValueError(f"{album}: render is nondeterministic")
        subprocess.run(
            [
                sys.executable,
                "-m",
                "clangor_visualis_machina.viz.preview",
                family,
                "all",
                "--rendered",
                str(first),
                "--audit",
                "--size",
                "80x24",
                "--style",
                str(style),
            ],
            check=True,
        )
    return True


def main(argv: list[str] | None = None) -> int:
    """Check changed album submissions against a base revision."""
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        raise SystemExit("usage: check_album_submission.py <base-rev>")
    base = args[0]
    root = Path(".").resolve()
    changed = _git_lines(["git", "diff", "--name-only", "-z", f"{base}...HEAD"])
    previous = _git_lines(["git", "ls-tree", "-rz", "--name-only", base, "--", "albums"])
    previously_studio = {
        root / path.parent.parent
        for path in previous
        if path.suffix == ".toml" and path.parent.name == "performance"
    }
    albums = _affected_albums(root, changed)
    new_albums = {
        album for album in albums if (album / "album.md").relative_to(root) not in previous
    }
    if len(new_albums) > 1:
        names = ", ".join(str(album.relative_to(root)) for album in sorted(new_albums))
        raise ValueError(f"one album per PR; this PR adds multiple albums: {names}")
    _check_catalog_indexes(root, changed)
    checked = 0
    for album in sorted(albums):
        checked += _check_album(
            root,
            album,
            is_new=album in new_albums,
            previously_studio=album in previously_studio,
        )
    print(f"album submission check: {checked} album(s) rendered/audited")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
