"""Exercise release labels and Studio catalog updates without publishing anything."""

import importlib
import subprocess
import sys
from pathlib import Path

import pytest

from clangor_visualis_machina import VERSION_LABEL, __version__

_TOOLS = Path(__file__).resolve().parents[1] / "tools"


def test_installed_command_reports_padded_version():
    result = subprocess.run(
        [sys.executable, "-m", "clangor_visualis_machina", "--version"],
        capture_output=True,
        text=True,
        check=True,
    )
    assert result.stdout == f"cvm {VERSION_LABEL}\n"
    assert __version__ == ".".join(str(int(x)) for x in VERSION_LABEL[1:].split("."))


@pytest.fixture
def versions(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(_TOOLS))
    module = importlib.import_module("bump_version")
    source = tmp_path / "__init__.py"
    source.write_text('# Keep this line.\nVERSION_LABEL = "V1.0.00"\n')
    monkeypatch.setattr(module, "_SOURCE", source)
    return module


@pytest.mark.parametrize(
    ("version", "field", "expected"),
    [
        ("1.0.00", "catalog", "1.0.01"),
        ("1.0.99", "catalog", "1.0.100"),
        ("1.9.42", "patch", "1.10.00"),
        ("9.8.12", "major", "10.0.00"),
        ("01.009.0123", "major", "02.000.0000"),
        ("12.345.6789", "patch", "12.346.0000"),
        ("12.345.9999", "catalog", "12.345.10000"),
    ],
)
def test_release_arithmetic(versions, version, field, expected):
    assert versions.next_version(version, field) == expected


def test_preview_and_malformed_input_leave_files_alone(versions):
    assert versions.bump_version("major", dry_run=True) == "V2.0.00"
    assert versions.bump_version("patch") == "V1.1.00"
    assert versions._SOURCE.read_text() == '# Keep this line.\nVERSION_LABEL = "V1.1.00"\n'
    for invalid in ('VERSION_LABEL = "V1.2"\n', versions._SOURCE.read_text() * 2):
        versions._SOURCE.write_text(invalid)
        with pytest.raises(ValueError, match="exactly one"):
            versions.bump_version("major")
        assert versions._SOURCE.read_text() == invalid


def test_studio_counts_expansion_once_and_ignores_revisions(tmp_path, monkeypatch, versions):
    publisher = importlib.import_module("publish_studio_albums")
    index = tmp_path / "catalog-index.json"
    packaged = tmp_path / "packaged.json"
    index.write_text('{"albums": []}')
    monkeypatch.setattr(publisher, "ROOT", tmp_path)
    monkeypatch.setattr(publisher, "_INDEX", index)
    monkeypatch.setattr(publisher, "_PACKAGED", packaged)
    for album_id in ("A-01", "A-02"):
        album = tmp_path / "albums" / "B-01" / album_id
        (album / "performance").mkdir(parents=True)
        (album / "performance/01.toml").touch()
        (album / "album.md").write_text(
            '# Test\n\n```toml\n[album]\nstatus = "final"\nspec = 2\n```\n'
        )

    count = 1

    def publish(album, catalog):
        rows = catalog["albums"]
        row = next((r for r in rows if r["album_id"] == album.name), None)
        if row is None:
            row = {"band_id": "B-01", "album_id": album.name, "version": 0}
            rows.append(row)
        row["version"] += 1
        row["tracks"] = [{}] * count
        return True

    monkeypatch.setattr(publisher, "_publish_bundle", publish)
    publisher.main()
    assert index.read_bytes() == packaged.read_bytes()
    assert '"V1.0.01"' in versions._SOURCE.read_text()
    publisher.main()
    assert '"V1.0.01"' in versions._SOURCE.read_text()
    count = 2
    publisher.main()
    assert '"V1.0.02"' in versions._SOURCE.read_text()
    monkeypatch.setattr(publisher, "_publish_bundle", lambda *_: False)
    publisher.main()
    assert '"V1.0.02"' in versions._SOURCE.read_text()
