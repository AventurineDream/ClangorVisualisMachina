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


def test_v2_download_joins_only_verified_parts(tmp_path, monkeypatch):
    payload, original = _sample()
    monkeypatch.setattr(releases, "_PART_BYTES", 5)
    base = releases._RAW + "a" * 40 + "/media/" + original.bundle.filename
    parts = {
        f"{base}.part{i:03}": payload[k : k + 5] for i, k in enumerate(range(0, len(payload), 5))
    }
    record = original.record | {"bundle": original.record["bundle"] | {"url": base + ".part000"}}
    album = releases.ReleaseAlbum.parse(record)
    root = tmp_path / "albums"

    def fetch(url, **_kwargs):
        return io.BytesIO(parts[url])

    middle = base + ".part001"
    saved = parts[middle]
    for bad in (b"", saved + b"x", b"X" * len(saved)):
        parts[middle] = bad
        with pytest.raises(releases.ReleaseError):
            releases.install(album, root=root, fetch=fetch)
        assert not list(root.iterdir())
    parts[middle] = saved
    releases.install(album, root=root, fetch=fetch)
    assert (root / album.bundle.filename / album.bundle.filename).read_bytes() == payload
    assert releases.installed_catalog(root) == {album.bundle.filename: album}


def test_v2_rejects_unpinned_or_foreign_assets():
    _, original = _sample()
    name = original.bundle.filename
    url = releases._RAW + "b" * 40 + "/media/" + name + ".part000"
    for bad in (
        url.replace("b" * 40, "main"),
        url.replace("AventurineDream", "other"),
        url.replace("/media/", "/other/"),
        url[:-1] + "1",
        url + "?url=other",
    ):
        with pytest.raises(releases.ReleaseError, match="unexpected release URL"):
            releases.Asset.parse(original.record["bundle"] | {"url": bad}, ".html.gz")


def test_v2_catalog_and_native_playback(tmp_path, monkeypatch):
    """Open every V2 fixture as an installed album when CI has staged the media."""
    import os

    from clangor_visualis_machina import native

    entries = releases.parse_index((ROOT / "catalog-index.json").read_bytes())
    expected = {
        ("B-05", "A-02"): ("The Second Breath", "velvet_acacia", 3),
        ("B-06", "A-02"): ("The Quiet Buoy", "tin_pail_hepcats", 3),
        ("B-07", "A-01"): ("Someone Else Knows the Words", "the_spare_keys", 6),
        ("B-08", "A-01"): ("Thumbprint Relay", "kite_socket", 4),
        ("B-09", "A-01"): ("Mind the Gravy", "spare_leaf", 6),
        ("B-10", "A-01"): ("Until All the Windows Go Dark", "last_lamp_service", 4),
        ("B-15", "A-01"): ("The Returning Rib", "halation_loom", 3),
        ("B-16", "A-01"): ("How to Breathe Twice", "salt_lens", 3),
        ("B-14", "A-01"): ("Open All Night", "coin_birds", 4),
        ("B-13", "A-01"): ("Held Open", "held_open", 4),
        ("B-12", "A-01"): ("The Weight of Air", "lamina", 4),
        ("B-11", "A-01"): ("Room for the Release", "silt_ledger", 4),
    }
    staged = os.environ.get("CVM_TEST_ALBUMS")
    if staged:
        monkeypatch.setattr(releases, "data_root", lambda: Path(staged))
    for (band, album), (title, family, count) in expected.items():
        (entry,) = [
            item
            for item in entries.values()
            if (item.record["band_id"], item.record["album_id"]) == (band, album)
        ]
        assert entry.album.title == title and len(entry.album.tracks) == count
        if staged and entry.bundle.url.endswith(".part000"):
            installed = native.extract_album(entry.bundle.filename, cache_home=tmp_path)
            assert installed.family == family and len(installed.tracks) == count
            assert [t.score["title"] for t in installed.tracks] == [
                t.title for t in entry.album.tracks
            ]
            assert all(t.audio.stat().st_size and t.scene for t in installed.tracks)
