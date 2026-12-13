"""Keep local Studio installation offline, verifiable and distinct from publication."""

import gzip
import importlib
import json
from pathlib import Path

import pytest
from PIL import Image

from clangor_visualis_machina import releases


@pytest.fixture
def preview(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "tools"))
    return importlib.import_module("preview_studio_album")


def _source(tmp_path):
    repository = tmp_path / "repository"
    bands = repository / "bands"
    bands.mkdir(parents=True)
    (bands / "B-05-example-band.md").write_text(
        '# Example Band\n\n```toml\n[band]\nname = "Example Band"\nslug = "example-band"\n```\n'
    )
    album = repository / "albums" / "B-05-example-band" / "A-01-trail"
    (album / "tracks").mkdir(parents=True)
    (album / "album.md").write_text(
        '# Trail\n\n```toml\n[album]\nid = "A-01"\nband = "B-05"\n'
        'visual_group = "V-05"\ntitle = "Trail"\nslug = "trail"\nrendered = false\n'
        'tracks = ["tracks/01-gate.md"]\n```\n\n## Library blurb\n\nA local trail.\n'
    )
    (album / "tracks/01-gate.md").write_text('# Gate\n\n```toml\n[track]\ntitle = "Gate"\n```\n')
    Image.new("RGB", (16, 16), "#34434a").save(album / "cover.jpg")
    rendered = tmp_path / "rendered"
    rendered.mkdir()
    (rendered / "01.score.json").write_text(
        json.dumps({"title": "Gate", "scene": "resin-gate", "duration": 8, "events": {}})
    )
    (rendered / "01.mp3").write_bytes(b"example encoded MP3 bytes")
    return album, rendered


def test_installs_preview_with_player_manifest_and_no_network(tmp_path, monkeypatch, preview):
    album, rendered = _source(tmp_path)
    root = tmp_path / "installed"
    original = (album / "album.md").read_bytes()

    def network_forbidden(*_args, **_kwargs):
        pytest.fail("local preview attempted network access")

    monkeypatch.setattr(releases, "urlopen", network_forbidden)
    monkeypatch.setitem(releases.install.__kwdefaults__, "fetch", network_forbidden)
    archive = preview.install_preview(album, rendered, root=root)
    assert archive.name == "example-band-trail-local-preview.html.gz"
    assert "CVM_STUDIO_ALBUM" in gzip.decompress(archive.read_bytes()).decode()
    entry = releases.installed_catalog(root)[archive.name]
    assert entry.album.title == "Trail"
    assert entry.record["version"] == 1
    assert entry.cover.sha256 == preview._asset(album / "cover.jpg", "local-preview")["sha256"]
    assert (album / "album.md").read_bytes() == original
    # A fresh shipped-index cache exposes installed manifests without a remote lookup.
    cache = tmp_path / "catalog.json"
    cache.write_text('{"schema":1,"albums":[]}')
    visible = releases.load_catalog(root=root, cache=cache, fetch=network_forbidden)
    assert visible[archive.name].album.title == "Trail"
    assert preview.install_preview(album, rendered, root=root) == archive


def test_changed_preview_is_rejected_without_overwriting_prior_bytes(tmp_path, preview):
    album, rendered = _source(tmp_path)
    root = tmp_path / "installed"
    archive = preview.install_preview(album, rendered, root=root)
    original = archive.read_bytes()
    (rendered / "01.mp3").write_bytes(b"a different performance")
    with pytest.raises(releases.ReleaseError, match="different or incomplete"):
        preview.install_preview(album, rendered, root=root)
    assert archive.read_bytes() == original


def test_matching_manifest_cannot_hide_corrupt_installed_bytes(tmp_path, preview):
    album, rendered = _source(tmp_path)
    root = tmp_path / "installed"
    archive = preview.install_preview(album, rendered, root=root)
    data = archive.read_bytes()
    archive.write_bytes(b"X" + data[1:])
    with pytest.raises(releases.ReleaseError, match="SHA-256"):
        preview.install_preview(album, rendered, root=root)


@pytest.mark.parametrize("invalid", ["title", "cover"])
def test_bad_source_metadata_stops_before_install(tmp_path, preview, invalid):
    album, rendered = _source(tmp_path)
    root = tmp_path / "installed"
    if invalid == "title":
        path = rendered / "01.score.json"
        data = json.loads(path.read_text())
        data["title"] = "Another movement"
        path.write_text(json.dumps(data))
    else:
        Image.new("RGB", (16, 16)).save(album / "cover.jpg", format="PNG")
    with pytest.raises(ValueError, match=r"titles and order|JPEG"):
        preview.install_preview(album, rendered, root=root)
    assert not root.exists()
