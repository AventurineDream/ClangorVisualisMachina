"""Render and publish changed Studio albums, then refresh the public catalog index."""

from __future__ import annotations

import base64
import gzip
import hashlib
import html
import json
import re
import subprocess
import sys
import tempfile
import tomllib
from dataclasses import asdict
from pathlib import Path

from bump_version import bump_version

from clangor_visualis_machina.catalog import Track
from clangor_visualis_machina.releases import REPO, parse_index
from clangor_visualis_machina.studio.rig import BandRig

ROOT = Path(__file__).resolve().parents[1]
_INDEX = ROOT / "catalog-index.json"
_PACKAGED = ROOT / "src" / "clangor_visualis_machina" / "catalog-index.json"

_SCRIPT = """const audio = document.querySelector('audio');
const tracks = window.CVM_STUDIO_ALBUM.tracks;
document.querySelectorAll('button').forEach((button, index) => {
  button.onclick = () => { audio.src = tracks[index].audio; audio.play(); };
});
audio.src = tracks[0].audio;"""


def _card(path: Path) -> dict:
    match = re.search(r"^\x60\x60\x60toml\n(.*?)^\x60\x60\x60$", path.read_text(), re.M | re.S)
    if not match:
        raise ValueError(f"{path}: missing TOML card")
    return tomllib.loads(match[1])


def _asset(path: Path, tag: str) -> dict:
    with path.open("rb") as stream:
        sha256 = hashlib.file_digest(stream, "sha256").hexdigest()
    return {
        "filename": path.name,
        "url": f"{REPO}{tag}/{path.name}",
        "sha256": sha256,
        "size": path.stat().st_size,
    }


def build_archive(rendered: Path, target: Path, title: str, family: str) -> list[dict]:
    """Write the existing gzip HTML playback format around rendered tracks and scores."""
    records = []
    tracks = []
    elapsed = 0.0
    for number, path in enumerate(sorted(rendered.glob("*.score.json")), 1):
        score = json.loads(path.read_text())
        track_title = score.get("title") or path.name.removesuffix(".score.json")
        track_scene = score.get("scene") or path.name.removesuffix(".score.json")
        mp3 = path.with_name(path.name.removesuffix(".score.json") + ".mp3")
        tracks.append(asdict(Track(number, track_title, round(elapsed, 4))))
        records.append(
            {
                "scene": track_scene,
                "scene_label": track_title.upper(),
                "score": score,
                "audio": "data:audio/mpeg;base64," + base64.b64encode(mp3.read_bytes()).decode(),
            }
        )
        elapsed += float(score["duration"])
    if not records:
        raise ValueError("album has no rendered tracks")
    payload = json.dumps(
        {"family": family, "tracks": records}, separators=(",", ":"), sort_keys=True
    )
    payload = payload.replace("<", "\\u003c")
    buttons = "".join(
        f"<li><button>{html.escape(track['title'])}</button></li>" for track in tracks
    )
    title = html.escape(title)
    page = (
        f"<!doctype html><html lang=en><meta charset=utf-8><title>{title}</title>"
        f"<h1>{title}</h1><audio controls preload=none></audio><ol>{buttons}</ol>"
        f"<script>window.CVM_STUDIO_ALBUM={payload};{_SCRIPT}</script></html>"
    )
    target.write_bytes(gzip.compress(page.encode(), mtime=0))
    return tracks


def _source_digest(album_dir: Path, rig: Path) -> str:
    digest = hashlib.sha256()
    used = set()
    for path in [rig, *sorted(album_dir.rglob("*"))]:
        if path.is_file():
            digest.update(path.relative_to(ROOT).as_posix().encode())
            raw = path.read_bytes()
            digest.update(hashlib.sha256(raw).digest())
            if path.parent == album_dir / "performance" and path.suffix == ".toml":
                score = tomllib.loads(raw.decode("utf-8"))
                defaults = score.get("presets", {})
                for note in score["notes"]:
                    member = note["member"]
                    name = note.get("preset", defaults.get(member))
                    if name is not None:
                        used.add((member, name))
    # A new unused sound or an edit to band prose must never republish old records.
    if used:
        band = BandRig.load(rig)
        sounds = [(member, name, band.sound(member, name)) for member, name in sorted(used)]
        digest.update(json.dumps(sounds, sort_keys=True).encode())
    return digest.hexdigest()


def _publish_bundle(album_dir: Path, index: dict) -> bool:
    album_path = album_dir / "album.md"
    cards = _card(album_path)
    album = cards["album"]
    band_doc = next((ROOT / "bands").glob(f"{album['band']}-*.md"))
    band = _card(band_doc)["band"]
    band_rig = band_doc.parent / band["rig"]
    digest = _source_digest(album_dir, band_rig)
    rows = index["albums"]
    identity = (album["band"], album["id"])
    published = next((row for row in rows if (row["band_id"], row["album_id"]) == identity), None)
    if published and published.get("source_sha256") == digest:
        return False
    if published and not published.get("source_sha256"):
        raise ValueError("legacy public releases have immutable catalog IDs")
    version = published["version"] + 1 if published else 1
    tag = f"cvm-{identity[0].lower()}-{identity[1].lower()}-v{version}"
    family = band["slug"].replace("-", "_")
    with tempfile.TemporaryDirectory(prefix="cvm-release-") as temporary:
        staged = Path(temporary)
        rendered = staged / "rendered"
        subprocess.run(
            ["cvm", "render", str(album_dir), "--rig", str(band_rig), "--output", str(rendered)],
            check=True,
        )
        subprocess.run(
            [
                sys.executable,
                "-m",
                "clangor_visualis_machina.viz.preview",
                family,
                "all",
                "--rendered",
                str(rendered),
                "--audit",
                "--size",
                "80x24",
            ],
            check=True,
        )
        stem = f"{band['slug']}-{album['slug']}"
        bundle = staged / f"{stem}.html.gz"
        tracks = build_archive(rendered, bundle, album["title"], family)
        titles = [_card(album_dir / track)["track"]["title"] for track in album["tracks"]]
        if [track["title"] for track in tracks] != titles:
            raise ValueError("performance scores must match the album track titles and order")
        cover = staged / f"{stem}.jpg"
        cover.write_bytes((album_dir / "cover.jpg").read_bytes())
        duration = sum(
            json.loads(path.read_text())["duration"] for path in rendered.glob("*.score.json")
        )
        text = album_path.read_text()
        blurb = re.search(r"^## Library blurb\s*\n\s*([^\n]+)", text, re.M)
        row = {
            "band_id": identity[0],
            "album_id": identity[1],
            "visual_group_id": album["visual_group"],
            "version": version,
            "band": band["name"],
            "title": album["title"],
            "duration_s": duration,
            "blurb": blurb[1].strip() if blurb else "",
            "tracks": tracks,
            "bundle": _asset(bundle, tag),
            "cover": _asset(cover, tag),
            "source_sha256": digest,
        }
        rows[:] = [prior for prior in rows if prior is not published] + [row]
        parse_index(json.dumps(index).encode())
        _publish_release(tag, album["title"], bundle, cover, row)
    return True


def _publish_release(tag: str, title: str, bundle: Path, cover: Path, row: dict) -> None:
    existing = subprocess.run(
        ["gh", "release", "view", tag, "--json", "isDraft"],
        capture_output=True,
        check=False,
    )
    if not existing.returncode:
        # A failed index push can leave the verified release already published.
        detail = json.loads(existing.stdout)
        if not detail["isDraft"]:
            published = subprocess.check_output(
                ["gh", "api", f"repos/{{owner}}/{{repo}}/releases/tags/{tag}"]
            )
            observed = {
                item["name"]: item.get("digest") for item in json.loads(published)["assets"]
            }
            for key in ("bundle", "cover"):
                asset = row[key]
                if observed.get(asset["filename"]) != f"sha256:{asset['sha256']}":
                    raise ValueError(f"existing release {tag} contains different payloads")
            return
    else:
        subprocess.run(
            [
                "gh",
                "release",
                "create",
                tag,
                "--draft",
                "--title",
                title,
                "--notes",
                "Deterministically rendered by Studio.",
            ],
            check=True,
        )
    subprocess.run(
        ["gh", "release", "upload", tag, str(bundle), str(cover), "--clobber"], check=True
    )
    subprocess.run(["gh", "release", "edit", tag, "--draft=false", "--latest=false"], check=True)


def _track_counts(index: dict) -> dict[tuple[str, str], int]:
    """Identify expansions by stable album identity, independent of asset revisions."""
    return {(row["band_id"], row["album_id"]): len(row["tracks"]) for row in index["albums"]}


def main() -> None:
    """Publish final album directories with Studio scores and update both index copies."""
    index = json.loads(_INDEX.read_text())
    before = _track_counts(index)
    changed = False
    for album in sorted((ROOT / "albums").glob("*/*")):
        if (album / "album.md").is_file() and any((album / "performance").glob("*.toml")):
            card = _card(album / "album.md")["album"]
            if card.get("status") == "final" and card.get("spec") == 2:
                changed |= _publish_bundle(album, index)
    if changed:
        data = json.dumps(index, ensure_ascii=False, indent=2) + "\n"
        _INDEX.write_text(data, encoding="utf-8")
        _PACKAGED.write_text(data, encoding="utf-8")
        # A batch of new works is one release, even when several albums arrive together.
        if any(total > before.get(key, 0) for key, total in _track_counts(index).items()):
            print(f"Catalog expanded to {bump_version('catalog')}")


if __name__ == "__main__":
    main()
