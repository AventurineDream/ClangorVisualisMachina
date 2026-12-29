"""Parallax corner identity, continuity and score recall."""

import json
from itertools import combinations

import numpy as np
import pytest

from clangor_visualis_machina.cli import main
from clangor_visualis_machina.studio.arrangement import Clock
from clangor_visualis_machina.studio.rig import BandRig
from clangor_visualis_machina.studio.score import Note, PerformanceScore
from clangor_visualis_machina.studio.vector import voice


def chord(synth, play=None):
    return Note("Kite", "vector", 0, 0.5, 69, synth=synth, play=play)


def test_center_and_corner_power():
    samples = []
    for x, y in [(0, 0), (1, 0), (0, 1), (1, 1), (0.5, 0.5)]:
        n = chord(dict(spread=0, sustain=1, x=x, y=y))
        a = voice(n, 24000)
        assert not a[0].any() and not a[-1].any() and np.isfinite(a).all()
        samples.append(a[4800:9600, 0])
    db = 20 * np.log10(np.std(samples, axis=1))
    assert np.ptp(db) < 0.01
    assert all(np.std(a - b) > 0.01 for a, b in combinations(samples, 2))


def test_shared_corners_do_not_swell():
    s = dict(corners=[[1, 0.2]] * 4)
    a = voice(chord(s), 24000)
    b = voice(chord(s, dict(x=[0, 1, 0], y=[1, 0.5, 0])), 24000)
    np.testing.assert_allclose(a, b, atol=1e-12)
    assert np.std(a[12000:14400]) > 0.005


@pytest.mark.parametrize(
    "patch",
    [
        {"corners": ["ice"] * 3},
        {"corners": ["ice"] * 3 + ["bad"]},
        {"corners": [[0]] * 4},
        {"spread": True},
        {"x": 1.1},
        {"attack": 0},
        {"model": "glass"},
    ],
)
def test_invalid_source(patch):
    with pytest.raises(ValueError):
        chord(patch)


def test_tempo_reversal_and_recall(tmp_path):
    path = tmp_path / "vector.toml"
    path.write_text("""title="Turn"
duration=4
tempo=100
tempo_curve=[[4,150]]
[[phrases]]
instrument="vector"
member="Kite"
pitches=[[48,55],[50,57]]
beats=2
legato=true
glide=0.12
grid.x=[[0,0],[1,1],[3,0]]
play.y=[0,1,0]
""")
    notes = PerformanceScore.load(path).notes
    assert len(notes) == 2
    n = notes[0]
    rate = 24000
    a = voice(n, rate)
    np.testing.assert_array_equal(a, voice(PerformanceScore.load(path).notes[0], rate))
    clock = Clock(100, [[4, 150]])
    for beat, before, after in [(1, 0, 1), (3, 1, 0)]:
        time = clock.at(beat)
        edge = round(rate * time)
        np.testing.assert_allclose(
            n.play["x"].sample(time + np.array([-0.001, 0.002, 0.005])), [before, 0.5, after]
        )
        slopes = abs(np.diff(a[edge - 720 : edge + 720, 0]))
        assert slopes[719:817].max() < 1.25 * max(slopes[:719].max(), slopes[817:].max())


def test_member_card(tmp_path, capsys):
    doc = tmp_path / "k.md"
    rig = tmp_path / "rigs/k.toml"
    rig.parent.mkdir()
    rig.write_text("""version=1
band="Lab"
room_seconds=0.2
room_seed=2
[[members]]
name="Kite"
instrument="vector"
velocity=[0.01,1]
controls=[]
""")
    doc.write_text("""```toml
[band]
id="Lab"
rig="rigs/k.toml"
[[members]]
name="Kite"
roles=["musician"]
```
""")
    assert (
        main(
            [
                "preset",
                "save",
                str(doc),
                "--member",
                "Kite",
                "--name",
                "Sky",
                "--synth",
                'corners=["ice","pipe","wire","organ"]',
            ]
        )
        == 0
    )
    capsys.readouterr()
    assert main(["preset", "list", str(doc), "--playable"]) == 0
    assert json.loads(capsys.readouterr().out)[0]["macros"] == ["x", "y"]
    path = tmp_path / "phrase.toml"
    path.write_text("""title="Sky"
duration=2
[presets]
Kite="Sky"
[[phrases]]
member="Kite"
pitches=[60]
beats=1
play.x=[0,1]
""")
    n = PerformanceScore.load(path, BandRig.load(rig)).notes[0]
    assert n.synth["corners"] == ["ice", "pipe", "wire", "organ"]
    assert np.std(voice(n, 24000)) > 0.01


def test_custom_source_isolated_at_integer_corner():
    a = voice(chord({"corners": ["wire", "pipe", [1, 0.2], "ice"]}, {"x": 0, "y": 1}), 44100)
    b = voice(chord({"corners": [[1, 0.2]] * 4}), 44100)
    np.testing.assert_allclose(a, b, atol=1e-12)


def test_high_key_keeps_a_mono_fundamental():
    n = Note(
        "Kite", "vector", 0, 0.8, 96, synth={"spread": 1, "corners": [[1]] * 4}, play={"width": 0}
    )
    a = voice(n, 44100)
    np.testing.assert_array_equal(a[:, 0], a[:, 1])
    assert min(np.std(window) for window in np.array_split(a[4410:33075, 0], 12)) > 0.04


def test_optional_under_rank_keeps_low_keys_and_adds_the_lower_octave():
    def note(midi, under):
        return voice(
            Note(
                "Kite",
                "vector",
                0,
                0.7,
                midi,
                synth={"under": under, "spread": 0, "sustain": 1, "corners": [[1]] * 4},
            ),
            44100,
        )

    np.testing.assert_array_equal(note(69, 0), note(69, 1))
    high = note(93, 1)[4410:26460, 0]
    amps = abs(np.fft.rfft(high))
    assert np.argmax(amps) == 880
    assert 0.66 < amps[440] / amps[880] < 0.70
    with pytest.raises(ValueError, match="under"):
        note(93, 1.2)
