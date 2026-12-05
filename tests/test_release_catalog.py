import hashlib
import io
import json
from pathlib import Path

import pytest

from clangor_visualis_machina import releases
from clangor_visualis_machina.library import LibraryState, album_cache_dir, uninstall_album

ROOT = Path(__file__).resolve().parents[1]


def _sample() -> tuple[bytes, releases.ReleaseAlbum]:
    source = json.loads((ROOT / "catalog-index.json").read_bytes())["albums"][0]
    data = b"example album"
    source["bundle"]["size"] = len(data)
    source["bundle"]["sha256"] = hashlib.sha256(data).hexdigest()
    source["cover"] = None
    return data, releases.ReleaseAlbum.parse(source)


def test_release_catalog_is_shipped_with_pinned_assets():
    checkout = ROOT / "catalog-index.json"
    packaged = ROOT / "src" / "clangor_visualis_machina" / "catalog-index.json"
    assert checkout.read_bytes() == packaged.read_bytes()
    entries = releases.parse_index(checkout.read_bytes())
    assert len(entries) >= 12
    assert all(entry.cover and entry.cover.size > 0 for entry in entries.values())


def test_atomic_install_and_offline_uninstall_preserve_user_metadata(tmp_path):
    payload, album = _sample()
    installed = tmp_path / "albums"
    user_data = tmp_path / "library.json"
    user_data.write_text('{"ratings":{"album":5}}')

    def offline(*_args, **_kwargs):
        raise OSError("offline")

    def fetch(_url, **_kwargs):
        return io.BytesIO(payload)

    releases.install(album, root=installed, fetch=fetch)
    available = releases.load_catalog(
        root=installed, cache=tmp_path / "missing.json", fetch=offline
    )
    assert available[album.bundle.filename].album == album.album
    assert (installed / album.bundle.filename / album.bundle.filename).read_bytes() == payload
    assert releases.uninstall(album.bundle.filename, root=installed)
    assert not (installed / album.bundle.filename).exists()
    assert user_data.read_text() == '{"ratings":{"album":5}}'


def test_reinstall_selects_newer_release_with_same_bundle_name(tmp_path):
    payload, old = _sample()
    root = tmp_path / "albums"
    cache = tmp_path / "index.json"
    new_payload = b"updated album"
    new_record = {
        **old.record,
        "version": 2,
        "bundle": {
            **old.record["bundle"],
            "size": len(new_payload),
            "sha256": hashlib.sha256(new_payload).hexdigest(),
        },
    }
    index = json.dumps({"schema": 1, "albums": [new_record]}).encode()
    name = old.bundle.filename
    releases.install(old, root=root, fetch=lambda *_args, **_kwargs: io.BytesIO(payload))
    from_remote = releases.load_catalog(
        root=root, cache=cache, fetch=lambda *_args, **_kwargs: io.BytesIO(index)
    )
    from_cache = releases.load_catalog(root=root, cache=cache)
    assert from_remote[name].record["version"] == from_cache[name].record["version"] == 2
    assert releases.installed_catalog(root)[name].record["version"] == 1
    assert releases.uninstall(name, root=root)
    releases.install(
        from_cache[name], root=root, fetch=lambda *_args, **_kwargs: io.BytesIO(new_payload)
    )
    assert releases.installed_catalog(root)[name].record["version"] == 2
    assert (root / name / name).read_bytes() == new_payload


def test_wrong_digest_leaves_no_partial_payload(tmp_path):
    raw, album = _sample()
    corrupt = b"X" + raw[1:]
    with pytest.raises(releases.ReleaseError, match="SHA-256"):
        releases.install(album, root=tmp_path, fetch=lambda *_args, **_kwargs: io.BytesIO(corrupt))
    assert not list(tmp_path.iterdir())


def test_uninstall_removes_only_the_albums_extracted_media_and_analysis(tmp_path, monkeypatch):
    _, album = _sample()
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    cache = album_cache_dir(tmp_path)
    cache.mkdir(parents=True)
    asset = album.bundle.filename
    stem = asset.removesuffix(".html.gz")
    names = [f"{stem}-0123456789abcdff-t02-r3{suffix}" for suffix in (".mp3", ".json", "-a7.npz")]
    unrelated = cache / f"{stem}-other-0123456789abcdff-r3-a7.npz"
    for path in [unrelated, *(cache / name for name in names)]:
        path.touch()
    state = LibraryState(
        installed_assets={asset}, release_catalog={asset: album}, download_cache=tmp_path
    )
    assert uninstall_album(state, asset, entries=())
    assert list(cache.iterdir()) == [unrelated]
