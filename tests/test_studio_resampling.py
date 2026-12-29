"""Render editable curves, independent saturation and new sounds made from old ones."""

import json
import shutil
from dataclasses import replace

import numpy as np
import pytest

from clangor_visualis_machina.cli import main
from clangor_visualis_machina.studio.instruments import RATE
from clangor_visualis_machina.studio.rig import BandRig
from clangor_visualis_machina.studio.score import Note
from clangor_visualis_machina.studio.shaping import draw, saturate
from clangor_visualis_machina.studio.wavetable import capture, voice

POINTS = [[0, 0], [0.08, 0.95], [0.27, -0.97], [0.8, 0.7], [1, 0]]


def note(**patch):
    return Note("Bass", "wavetable", 0, 0.63, 41, synth=patch)


@pytest.mark.parametrize(
    "bad",
    [
        {"curve": []},
        {"curve": [[0, 0], [0.6, 1]]},
        {"curve": [[0, 1], [1, 2]]},
        {"curve": [[0, 0], [0.8, 1], [0.8, -1], [1, 0]]},
        {"curve": [[0, 1], [1e-80, 0], [1, 1]]},
        {"curve": [[0, 1], [1, False]]},
        {"loop": [[0, -1], [1, 1]]},
        {"loop": [[0, 0], [1, float("nan")]]},
        {"loop": [[0, 0], [1]]},
        {"routes": ["curve cutoff 3"]},
        {"routes": ["loop position 1"]},
        {"high_split": 200},
        {"low_split": 700},
        {"mid_drive": 1.2},
        {"high_drive": True},
        {"low_drive": -1},
    ],
)
def test_reject_ambiguous_edits(bad):
    with pytest.raises(ValueError):
        note(**bad)


def test_curve_and_loop_timing():
    x, y = np.asarray(POINTS).T
    np.testing.assert_allclose(draw(POINTS, x), y, atol=1e-10)
    t = np.arange(2000) / 1000
    wave = draw(POINTS, t, True)
    np.testing.assert_allclose(wave[:1000], wave[1000:], atol=1e-10)
    assert wave.max() <= 1 and wave.min() >= -1
    assert abs((wave[1] - wave[0]) - (wave[0] - wave[-1])) < 0.001
    patch = dict(curve=POINTS, loop=POINTS, beats=0.5)
    a = note(**patch, routes=["curve position .48", "curve mid_drive .8"])
    b = note(**patch, routes=["loop position .48", "loop mid_drive .8"])
    np.testing.assert_array_equal(voice(a, RATE, 85), voice(a, RATE, 170))
    assert np.linalg.norm(voice(b, RATE, 85) - voice(b, RATE, 170)) > 1
    assert np.linalg.norm(voice(a, RATE, 85) - voice(b, RATE, 85)) > 1


def test_bias_free_bypass_and_band_separation():
    t = np.arange(RATE) / RATE
    x = (
        0.56 * np.sin(2 * np.pi * 47 * t)
        + 0.24 * np.sin(2 * np.pi * 551 * t)
        + 0.09 * np.sin(2 * np.pi * 5111 * t)
    )
    np.testing.assert_array_equal(x, saturate(x, RATE, 150, 2400, [0, 0, 0]))
    for i, frequency in enumerate((47, 551, 5111)):
        y = saturate(x, RATE, 150, 2400, np.eye(3)[i])
        delta = abs(np.fft.rfft(y - x)) / RATE
        assert delta[frequency] > 0.01
        if i > 0:
            assert delta[47] < 0.001
    params = dict(sub=1, cutoff=2700, fold=0.8, formant=0.75, warp=0.54, voices=3, width=0.75)
    dry = voice(note(**params), RATE)
    for field in ("low_drive", "mid_drive", "high_drive"):
        edited = voice(note(**params, **{field: 0.76}), RATE)
        assert np.isfinite(edited).all()
        assert np.linalg.norm(dry - edited) > 0.01


def test_sub_joins_after_distortion():
    a = note(fold=0.3, cutoff=980, sub=1)
    b = replace(a, synth=a.synth | dict(low_drive=0.99, mid_drive=0.88, high_drive=0.78))

    def sub(n):
        return voice(n, RATE) - voice(replace(n, synth=n.synth | {"sub": 0}), RATE)

    np.testing.assert_allclose(sub(a), sub(b), atol=1e-10)


@pytest.fixture
def lab(tmp_path):
    doc = tmp_path / "lab.md"
    rig = tmp_path / "rigs/lab.toml"
    rig.parent.mkdir()
    doc.write_text("""```toml
[band]
id = "Lab"
rig = "rigs/lab.toml"
[[members]]
name = "Bass"
roles = ["musician"]
[[members]]
name = "Kit"
roles = ["musician"]

[[presets]]
member = "Bass"
name = "Bell"
synth.position = 0.12
synth.sweep = 0.88
synth.echo = 0.21
synth.voices = 3
synth.width = 0.65
synth.beats = 0.5
synth.routes = ["lfo2 fm 0.42"]

[[presets]]
member = "Kit"
name = "Room"
kit = "felt"
```
""")
    rig.write_text("""version = 1
band = "Lab"
room_seconds = 0.5
room_seed = 12
[[members]]
name = "Bass"
instrument = "wavetable"
velocity = [0.001,1]
controls = []
[[members]]
name = "Kit"
instrument = "drums"
velocity = [0.001,1]
controls = []
""")
    return doc, rig


def test_recursive_capture_is_self_contained(lab, capsys):
    doc, path = lab
    rig = BandRig.load(path)
    source = rig.sound("Bass", "Bell")
    frozen = capture(rig, "Bass", "Bell", 5, 105)
    assert frozen == capture(rig, "Bass", "Bell", 5, 105)
    assert frozen != capture(rig, "Bass", "Bell", 5, 91)
    cmd = ["preset", "save", str(doc), "--member", "Bass", "--name"]
    assert (
        main(
            [
                *cmd,
                "Bud",
                "--resample",
                "Bell",
                "--frames",
                "5",
                "--capture-tempo",
                "105",
                "--synth",
                "curve=" + json.dumps(POINTS),
                "--route",
                "curve position .6",
            ]
        )
        == 0
    )
    assert (
        main(
            [
                *cmd,
                "Bloom",
                "--from-preset",
                "Bud",
                "--resample",
                "Bud",
                "--route",
                "curve high_drive .7",
            ]
        )
        == 0
    )
    updated = BandRig.load(path)
    assert updated.sound("Bass", "Bell") == source
    first = updated.sound("Bass", "Bud")["synth"]
    second = updated.sound("Bass", "Bloom")["synth"]
    assert first["harmonics"] == frozen["harmonics"] and len(second["harmonics"]) == 7
    assert second["curve"] == POINTS
    assert np.linalg.norm(voice(note(**first), RATE) - voice(note(**second), RATE)) > 1
    capsys.readouterr()
    assert main(["preset", "list", str(doc), "--member", "Bass", "--brief"]) == 0
    brief = json.loads(capsys.readouterr().out)
    assert brief[-1]["table"] == {"frames": 7, "max_partials": 64}
    assert not {"harmonics", "cosines"} & brief[-1]["synth"].keys()
    assert main(["preset", "list", str(doc), "--member", "Bass"]) == 0
    assert json.loads(capsys.readouterr().out)[-1]["synth"] == second


def test_capture_failure_leaves_card_intact(lab):
    doc, _ = lab
    before = doc.read_bytes()
    for who, args in [
        ("Bass", ["--resample", "Room"]),
        ("Kit", ["--resample", "Room"]),
        ("Bass", ["--frames", "2"]),
        ("Bass", ["--resample", "Bell", "--frames", "10"]),
        ("Bass", ["--resample", "Bell", "--capture-tempo", "nan"]),
        ("Bass", ["--resample", "Bell", "--synth", "bank=reed"]),
        ("Bass", ["--route", "curve fm .9"]),
    ]:
        assert main(["preset", "save", str(doc), "--member", who, "--name", "Oops", *args]) == 2
        assert doc.read_bytes() == before


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_audition_capture_does_not_save(lab):
    doc, rig = lab
    path = doc.with_suffix(".toml")
    path.write_text("""title = "Test"
duration = 1
[[notes]]
member = "Bass"
time = 0
duration = 0.7
midi = 45
""")
    out = doc.parent / "listen"
    before = doc.read_bytes()
    assert (
        main(
            [
                "audition",
                str(path),
                "--member",
                "Bass",
                "--rig",
                str(rig),
                "--mode",
                "solo",
                "--resample",
                "Bell",
                "--synth",
                "loop=" + json.dumps(POINTS),
                "--route",
                "loop position .53",
                "--output",
                str(out),
            ]
        )
        == 0
    )
    assert doc.read_bytes() == before
    assert (out / "solo-preset-01.wav").read_bytes() != (out / "solo-preset-02.wav").read_bytes()
