"""Check band-owned presets from a public card through an actual audition."""

import importlib
import json
import shutil
from pathlib import Path

import pytest

from clangor_visualis_machina.cli import main
from clangor_visualis_machina.registry import validate_roots
from clangor_visualis_machina.studio.presets import read_card, save, validate
from clangor_visualis_machina.studio.rig import BandRig
from clangor_visualis_machina.studio.score import PerformanceScore

ROOT = Path(__file__).resolve().parents[1]
DRUMMER = "Bram Moss"


@pytest.fixture
def band(tmp_path):
    folder = tmp_path / "bands"
    (folder / "rigs").mkdir(parents=True)
    original = next((ROOT / "bands").glob("B-05*.md"))
    doc = folder / original.name
    doc.write_bytes(original.read_bytes().replace(b"\n", b"\r\n"))
    rig = folder / "rigs" / (doc.stem + ".toml")
    shutil.copyfile(ROOT / "bands" / "rigs" / rig.name, rig)
    return doc, rig


def score_file(root):
    path = root / "performance" / "01.toml"
    path.parent.mkdir(parents=True)
    path.write_text("""title = "Test"
duration = 1.5
[presets]
"Bram Moss" = "Quiet"

[[notes]]
member = "Bram Moss"
time = 0.02
duration = 0.4
midi = 38

[[notes]]
member = "Bram Moss"
time = 0.5
duration = 0.4
midi = 38
preset = "Wire"

[[notes]]
member = "Neri Coil"
time = 1.0
duration = 0.25
midi = 60
preset = "Quiet"
brightness = 0.85
""")
    return path


def populate(doc):
    save(doc, DRUMMER, "Quiet", dict(kit="felt", brightness=0.1))
    save(doc, DRUMMER, "Wire", dict(kit="chrome", bite=1))
    save(doc, "Neri Coil", "Quiet", dict(brightness=0.15, room_send=0.03))


def test_save_and_list_preserve_text_and_ownership(band, capsys, tmp_path):
    doc, rig = band
    previous = doc.read_bytes()
    original_rig = rig.read_bytes()
    args = [
        "preset",
        "save",
        str(doc),
        "--member",
        DRUMMER,
        "--name",
        'Bell "A" ✨',
        "--kit",
        "felt",
        "--pressure",
        "0.6",
    ]
    assert main(args) == 0
    after = doc.read_bytes()
    assert after.replace(b"\r\n", b"").count(b"\n") == 0
    _, at = read_card(previous.decode())
    assert after.startswith(previous[:at]) and after.endswith(previous[at:])
    assert original_rig == rig.read_bytes()
    assert main(args) == 2 and doc.read_bytes() == after
    capsys.readouterr()
    assert main(["preset", "list", str(doc), "--member", DRUMMER]) == 0
    assert json.loads(capsys.readouterr().out) == [
        dict(member=DRUMMER, name='Bell "A" ✨', kit="felt", pressure=0.6)
    ]
    assert not any("preset" in str(p) for p in validate_roots([tmp_path]))
    doc.write_bytes(after.replace(b"pressure = 0.6", b"pressure = 2.0"))
    assert any("note pressure" in str(p) for p in validate_roots([tmp_path]))


@pytest.mark.parametrize(
    "settings",
    [
        {},
        {"pan": 1},
        {"instrument": "banjo"},
        {"kit": "nope"},
        {"brightness": True},
        {"pressure": -1},
        {"bite": 1.1},
        {"room_send": float("nan")},
    ],
)
def test_bad_sounds_leave_file_unchanged(band, settings):
    doc, _ = band
    prior = doc.read_bytes()
    with pytest.raises(ValueError):
        save(doc, DRUMMER, "Test", settings)
    assert prior == doc.read_bytes()


def test_member_scope_and_rig_bounds(band, tmp_path):
    doc, path = band
    populate(doc)
    rig = BandRig.load(path)
    score = score_file(tmp_path)
    a, b, c = PerformanceScore.load(score, rig).notes
    assert (a.kit, a.brightness, b.kit, b.bite) == ("felt", 0.1, "chrome", 1)
    assert (c.instrument, c.brightness, c.room_send) == ("clean-guitar", 0.85, 0.03)
    with pytest.raises(ValueError, match="locked"):
        rig.note(dict(member=DRUMMER, time=0, duration=1, preset="Quiet", brightness=1))
    with pytest.raises(ValueError, match="unknown preset"):
        rig.sound("Neri Coil", "Wire")
    with pytest.raises(ValueError, match="only a drummer"):
        save(doc, "Neri Coil", "Wrong", dict(kit="chrome"))
    with pytest.raises(ValueError, match="unknown preset member"):
        validate([dict(member="unknown", name="Test", bite=0)], {})
    with pytest.raises(ValueError, match="require a band rig"):
        PerformanceScore.load(score)


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_preview_recall_is_temporary_and_uses_safe_filenames(band, tmp_path):
    doc, rig = band
    populate(doc)
    save(doc, DRUMMER, "../Out", dict(kit="studio"))
    score = score_file(tmp_path)
    files = [doc, rig, score]
    before = [p.read_bytes() for p in files]
    folder = tmp_path / "listen"
    args = ["audition", str(score), "--rig", str(rig), "--mode", "solo", "--output", str(folder)]
    assert main([*args, "--preset", "Missing"]) == 2 and not folder.exists()
    assert main([*args, "--preset", "../Out", "--preset", "Quiet"]) == 0
    report = json.loads((folder / "audition.json").read_text())
    assert [r["preset"] for r in report] == ["../Out", "Quiet"]
    assert [r["file"] for r in report] == ["solo-preset-01.wav", "solo-preset-02.wav"]
    assert len({(folder / r["file"]).read_bytes() for r in report}) == 2
    assert before == [p.read_bytes() for p in files]


def test_publication_digest_uses_only_referenced_sounds(band, tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(ROOT / "tools"))
    publisher = importlib.import_module("publish_studio_albums")
    monkeypatch.setattr(publisher, "ROOT", tmp_path)
    doc, rig = band
    populate(doc)
    album = tmp_path / "album"
    score_file(album)
    first = publisher._source_digest(album, rig)
    save(doc, DRUMMER, "Other", dict(pressure=0.35))
    assert publisher._source_digest(album, rig) == first
    doc.write_text(doc.read_text().replace('kit = "felt"', 'kit = "chrome"'))
    assert publisher._source_digest(album, rig) != first


def test_custom_pieces_round_trip_and_validate_in_registry(band, tmp_path, capsys):
    doc, path = band
    args = ["preset", "save", str(doc), "--member", DRUMMER, "--name", "Hybrid", "--kit", "felt"]
    before = doc.read_bytes()
    assert main([*args, "--part", "kick.wires=12"]) == 2
    assert main([*args, "--part", "snare.wires=0", "--part", "snare.wires=2"]) == 2
    assert doc.read_bytes() == before
    assert (
        main(
            [
                *args,
                "--part",
                "snare.wires=0",
                "--part",
                "snare.kit=chrome",
                "--part",
                "kick.depth=16",
                "--part",
                "ride.alloy=b20",
            ]
        )
        == 0
    )
    sound = BandRig.load(path).sound(DRUMMER, "Hybrid")
    assert sound["parts"] == {
        "snare": {"wires": 0, "kit": "chrome"},
        "kick": {"depth": 16},
        "ride": {"alloy": "b20"},
    }
    capsys.readouterr()
    assert main(["preset", "list", str(doc)]) == 0
    assert json.loads(capsys.readouterr().out)[0]["parts"] == sound["parts"]
    assert not any("parts." in str(p) for p in validate_roots([tmp_path]))
    doc.write_bytes(doc.read_bytes().replace(b"snare.wires = 0", b"snare.wires = 50"))
    assert any("parts.snare.wires" in str(p) for p in validate_roots([tmp_path]))


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_drummer_can_preview_and_copy_only_their_own_settings(band, tmp_path):
    doc, path = band
    populate(doc)
    score = score_file(tmp_path)
    save(
        doc,
        DRUMMER,
        "Live",
        dict(
            kit="felt",
            overhead=0.5,
            close_mic=0.7,
            parts={"snare": {"material": "brass", "wires": 12}, "ride": {"shimmer": 0.9}},
        ),
    )
    before = doc.read_bytes()
    out = tmp_path / "listen"
    assert (
        main(
            [
                "audition",
                str(score),
                "--rig",
                str(path),
                "--preset",
                "Live",
                "--part",
                "snare.variation=1",
                "--output",
                str(out),
                "--mode",
                "solo",
            ]
        )
        == 0
    )
    assert doc.read_bytes() == before
    rows = json.loads((out / "audition.json").read_text())
    assert len({(out / r["file"]).read_bytes() for r in rows}) == 2
    args = [
        "preset",
        "save",
        str(doc),
        "--from-preset",
        "Live",
        "--name",
        "Revised",
        "--part",
        "snare.variation=1",
        "--part",
        "snare.sympathy=.75",
        "--overhead",
        ".6",
    ]
    assert main([*args, "--member", "Neri Coil"]) == 2 and doc.read_bytes() == before
    assert main([*args, "--member", DRUMMER]) == 0
    rig = BandRig.load(path)
    old = rig.sound(DRUMMER, "Live")
    new = rig.sound(DRUMMER, "Revised")
    assert old["overhead"] == 0.5 and new["overhead"] == 0.6 and new["close_mic"] == 0.7
    assert new["parts"]["ride"] == old["parts"]["ride"]
    assert "variation" not in old["parts"]["snare"]
    assert new["parts"]["snare"] == dict(wires=12, material="brass", variation=1, sympathy=0.75)
