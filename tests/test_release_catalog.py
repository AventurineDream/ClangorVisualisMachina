import hashlib
import io
import json
from pathlib import Path

import pytest

from clangor_visualis_machina import releases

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


def test_wrong_digest_leaves_no_partial_payload(tmp_path):
    raw, album = _sample()
    corrupt = b"X" + raw[1:]
    with pytest.raises(releases.ReleaseError, match="SHA-256"):
        releases.install(album, root=tmp_path, fetch=lambda *_args, **_kwargs: io.BytesIO(corrupt))
    assert not list(tmp_path.iterdir())
