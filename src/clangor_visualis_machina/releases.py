"""Read the release catalog and atomically install checksum-verified albums."""

from __future__ import annotations

import contextlib
import hashlib
import json
import os
import re
import shutil
import tempfile
import time
from collections.abc import Callable
from dataclasses import dataclass
from importlib.resources import files
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

from .catalog import Album, CoverArt, Track, validate_catalog

REPO = "https://github.com/AventurineDream/ClangorVisualisMachina/releases/download/"
_RAW = "https://raw.githubusercontent.com/AventurineDream/ClangorVisualisMachina/"
INDEX = _RAW + "refs/heads/v2/integration/catalog-index.json"
# V2 media is pinned to a commit, separate from the stable GitHub Releases.
_PART_BYTES = 10 * 1024 * 1024
_LIMIT = 2 * 1024 * 1024
_DAY = 86400


class ReleaseError(ValueError):
    """A catalog, download, or installed album is invalid."""


@dataclass(frozen=True, slots=True)
class Asset:
    """Expected file location, exact byte count, and SHA-256 digest."""

    filename: str
    url: str
    size: int
    sha256: str

    @classmethod
    def parse(cls, data: dict, suffix: str) -> Asset:
        """Validate that this is a single immutable release asset basename."""
        asset = cls(**data)
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", asset.filename):
            raise ReleaseError("invalid asset filename")
        if not asset.filename.endswith(suffix):
            raise ReleaseError(f"unexpected asset suffix: {asset.filename}")
        filename = re.escape(asset.filename)
        stable = re.escape(REPO) + r"[A-Za-z0-9._-]+/" + filename
        pinned = re.escape(_RAW) + r"[a-f0-9]{40}/media/" + filename
        if suffix == ".html.gz":
            pinned += r"\.part000"
        if not (re.fullmatch(stable, asset.url) or re.fullmatch(pinned, asset.url)):
            raise ReleaseError(f"unexpected release URL: {asset.url}")
        if type(asset.size) is not int or not 0 < asset.size <= 2_000_000_000:
            raise ReleaseError("invalid asset size")
        if not re.fullmatch(r"[0-9a-f]{64}", asset.sha256):
            raise ReleaseError("invalid SHA-256")
        return asset


@dataclass(frozen=True, slots=True)
class ReleaseAlbum:
    """One versioned release, with catalog metadata and downloadable payloads."""

    album: Album
    bundle: Asset
    cover: Asset | None
    record: dict

    @classmethod
    def parse(cls, data: dict) -> ReleaseAlbum:
        """Convert a validated JSON entry to the library's existing catalog objects."""
        if type(data["version"]) is not int or data["version"] < 1:
            raise ReleaseError("album version must be a positive integer")
        for key, pattern in (
            ("band_id", r"B-[0-9]{2,3}"),
            ("visual_group_id", r"V-[0-9]{2,3}"),
            ("album_id", r"A-[0-9]{2,3}"),
        ):
            if not re.fullmatch(pattern, data[key]):
                raise ReleaseError(f"invalid {key}")
        bundle = Asset.parse(data["bundle"], ".html.gz")
        cover = Asset.parse(data["cover"], ".jpg") if data.get("cover") else None
        album = Album(
            artist=data["band"],
            band=data["band"],
            title=data["title"],
            duration_s=data["duration_s"],
            asset=bundle.filename,
            tracks=tuple(Track(**row) for row in data["tracks"]),
            cover=CoverArt(cover.filename, cover.sha256) if cover else None,
            description=data.get("blurb", ""),
        )
        validate_catalog([album])
        return cls(album, bundle, cover, data)


def parse_index(raw: bytes) -> dict[str, ReleaseAlbum]:
    """Read a bounded v1 catalog and reject duplicate album or payload identities."""
    try:
        if len(raw) > _LIMIT:
            raise ReleaseError("catalog index exceeds the maximum size")
        payload = json.loads(raw)
        if payload["schema"] != 1 or not isinstance(payload["albums"], list):
            raise ReleaseError("expected a v1 album catalog")
        entries = [ReleaseAlbum.parse(row) for row in payload["albums"]]
        catalog = {entry.bundle.filename: entry for entry in entries}
        ids = {(entry.record["band_id"], entry.record["album_id"]) for entry in entries}
        if len(catalog) != len(entries) or len(ids) != len(entries):
            raise ReleaseError("duplicate album identifiers or bundle names")
        return catalog
    except (AttributeError, KeyError, TypeError, ValueError) as error:
        raise ReleaseError(f"invalid catalog index: {error}") from error


def data_root() -> Path:
    """Return the user-owned directory for installed albums and their manifests."""
    base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return base / "clangor-visualis-machina" / "albums"


def _cache_index() -> Path:
    base = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    return base / "clangor-visualis-machina" / "catalog-index-v2.json"


def _atomic(path: Path, raw: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def installed_catalog(root: Path) -> dict[str, ReleaseAlbum]:
    """Read album metadata from published install directories for offline use."""
    entries = {}
    for path in root.glob("*/manifest.json"):
        if path.parent.name.startswith("."):
            continue
        try:
            row = ReleaseAlbum.parse(json.loads(path.read_bytes()))
            payload = path.parent / row.bundle.filename
            if (
                path.parent.name == row.bundle.filename
                and payload.stat().st_size == row.bundle.size
            ):
                entries[row.bundle.filename] = row
        except (OSError, AttributeError, KeyError, TypeError, ValueError):
            continue
    return entries


def _latest_releases(root: Path, index: dict[str, ReleaseAlbum]) -> dict[str, ReleaseAlbum]:
    entries = installed_catalog(root)
    for name, release in index.items():
        if name not in entries or release.record["version"] > entries[name].record["version"]:
            entries[name] = release
    return entries


def load_catalog(*, root: Path | None = None, cache: Path | None = None, fetch=urlopen):
    """Load downloadable releases, with local manifests as an offline fallback."""
    if root is None:
        root = data_root()
    if cache is None:
        cache = _cache_index()
    cached = {}
    try:
        cached = parse_index(cache.read_bytes())
        if time.time() - cache.stat().st_mtime < _DAY:
            return _latest_releases(root, cached)
    except (OSError, ReleaseError):
        pass
    try:
        with fetch(INDEX, timeout=3) as response:
            raw = response.read(_LIMIT + 1)
        remote = parse_index(raw)
    except (OSError, ReleaseError):
        remote = {}
    else:
        with contextlib.suppress(OSError):
            _atomic(cache, raw)
    try:
        shipped = parse_index(
            files("clangor_visualis_machina").joinpath("catalog-index.json").read_bytes()
        )
    except (OSError, ReleaseError):
        shipped = {}
    return _latest_releases(root, remote or cached or shipped)


def _download(asset: Asset, destination: Path, fetch: Callable, progress: Callable) -> None:
    digest = hashlib.sha256()
    read = 0
    # Stream parts in order into the same atomic staging file. The catalog
    # authenticates the complete gzip, including part order and final length.
    split = asset.url.startswith(_RAW) and asset.url.endswith(".part000")
    stride = _PART_BYTES if split else asset.size
    with destination.open("wb") as output:
        for index, offset in enumerate(range(0, asset.size, stride)):
            url = f"{asset.url[:-3]}{index:03}" if split else asset.url
            stop = min(offset + stride, asset.size)
            with fetch(url, timeout=20) as response:
                while chunk := response.read(256 * 1024):
                    read += len(chunk)
                    if read > stop:
                        raise ReleaseError(f"{asset.filename} exceeds its catalog size")
                    digest.update(chunk)
                    output.write(chunk)
                    progress(asset.filename, read, asset.size)
            if read != stop:
                raise ReleaseError(f"{asset.filename} failed size verification")
        output.flush()
        os.fsync(output.fileno())
    if read != asset.size or digest.hexdigest() != asset.sha256:
        raise ReleaseError(f"{asset.filename} failed SHA-256 or size verification")


def install(
    entry: ReleaseAlbum,
    *,
    root: Path | None = None,
    fetch=urlopen,
    progress: Callable = lambda *_: None,
) -> None:
    """Install a pair of verified payloads together, leaving no partial album."""
    root = data_root() if root is None else root
    root.mkdir(parents=True, exist_ok=True)
    final = root / entry.bundle.filename
    if final.exists():
        if final.name in installed_catalog(root):
            return
        raise ReleaseError(f"incomplete install directory: {final.name}")
    with tempfile.TemporaryDirectory(prefix=".album-install-", dir=root) as temporary:
        staging = Path(temporary) / "ready"
        staging.mkdir()
        for asset in (entry.bundle, entry.cover):
            if asset:
                for attempt in range(3):
                    try:
                        _download(asset, staging / asset.filename, fetch, progress)
                    except (TimeoutError, URLError) as error:
                        retryable = not isinstance(error, HTTPError) or error.code in {
                            429,
                            500,
                            502,
                            503,
                            504,
                        }
                        if not retryable or attempt == 2:
                            raise
                        time.sleep(2**attempt)
                    else:
                        break
        _atomic(staging / "manifest.json", json.dumps(entry.record, sort_keys=True).encode())
        try:
            staging.rename(final)
        except OSError:
            if final.name not in installed_catalog(root):
                raise


def uninstall(asset: str, *, root: Path | None = None) -> bool:
    """Unpublish an entire album in one rename, then delete its private payloads."""
    root = data_root() if root is None else root
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*\.html\.gz", asset):
        raise ReleaseError("invalid album asset")
    final = root / asset
    if not final.is_dir():
        return False
    with tempfile.TemporaryDirectory(prefix=".album-remove-", dir=root) as temporary:
        removed = Path(temporary) / "removed"
        try:
            final.rename(removed)
        except FileNotFoundError:
            return False
        shutil.rmtree(removed)
    return True


def installed_bundle(asset: str) -> Path | None:
    """Resolve an installed archive by its safe catalog basename."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*\.html\.gz", asset):
        return None
    location = data_root() / asset / asset
    return location if location.is_file() else None
