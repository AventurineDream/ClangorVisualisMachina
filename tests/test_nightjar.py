"""Nightjar player tests covering the concert ranges, breath and Studio replay."""

import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from clangor_visualis_machina.cli import main
from clangor_visualis_machina.studio import sax
from clangor_visualis_machina.studio.mix import mix
from clangor_visualis_machina.studio.rig import BandRig
from clangor_visualis_machina.studio.score import Note, PerformanceScore
from clangor_visualis_machina.studio.takes import VoiceCache

CARD = Path(__file__).parents[1] / "docs/examples/nightjar.toml"


def note(model="tenor", key=55, level=0.7, **patch):
    return Note("Call", "sax", 0, 1, key, level, synth=dict(model=model, **patch))


@pytest.mark.parametrize("model", sax.HORNS)
def test_attacks_and_tuning(model):
    """Compare settled fundamentals on both sides of the vent and at both limits."""
    h = sax.HORNS[model]
    rate = 44100
    for key in (h.low, h.vent - 1, h.vent, h.high):
        hz = 440 * 2 ** ((key - 69) / 12)
        levels = []
        for level in (0.22, 0.55, 0.94):
            y = sax.voice(note(model, key, level, breath=0.96, vibrato=0), rate)
            assert np.isfinite(y).all() and 0 < abs(y).max() < 1
            assert y[0] == y[-1] == 0
            assert np.std(y[rate : rate + 2000]) > 0.0005
            x = y[round(0.32 * rate) : round(0.88 * rate)]
            ft = abs(np.fft.rfft(x * np.hanning(len(x)), rate * 8))
            lower, upper = round(hz * 7.6), round(hz * 8.4)
            peak = lower + ft[lower:upper].argmax()
            assert ft[peak] > 0.09 * ft.max()
            assert abs(1200 * np.log2(peak / 8 / hz)) < 8
            levels.append(np.std(x))
        assert levels[0] < levels[1] < levels[2]
        assert levels[2] > 3 * levels[0]


@pytest.mark.parametrize("model", sax.HORNS)
def test_gestures_and_tail(model):
    """The same written line responds to all controls without needing fingerings."""
    original = note(model, release=0.3)
    y = sax.voice(original, 24000)
    assert len(y) == 31200
    np.testing.assert_array_equal(y, sax.voice(original, 24000))
    assert not sax.voice(replace(original, play={"breath": 0}), 24000).any()
    for k in sax.KNOBS:
        z = sax.voice(replace(original, play={k: [1, 0]}), 24000)
        assert np.std(z - y) > 0.001


@pytest.mark.parametrize(
    "patch",
    [
        dict(model="soprano"),
        dict(model=[]),
        dict(air=True),
        dict(release=-1),
        dict(breath=1.01),
        dict(pressure=1),
        dict(growl=float("nan")),
    ],
)
def test_bad_preset(patch):
    with pytest.raises(ValueError, match=r"sax|synth"):
        Note("Call", "sax", 0, 1, 60, synth=patch)


def test_connected_bounds_and_chord(tmp_path):
    path = tmp_path / "test.toml"
    for p, msg in [("[50,41]", "42 to 74"), ("[[55,60]]", "one pitch")]:
        path.write_text(f"""title="One"
duration=3
[[phrases]]
instrument="sax"
member="Call"
legato=true
pitches={p}
""")
        with pytest.raises(ValueError, match=msg):
            PerformanceScore.load(path)
    n = PerformanceScore.load(CARD).notes[0]
    with pytest.raises(ValueError, match="30 to 62"):
        replace(n, synth={"model": "bass"}, line=replace(n.line, steps=((0, 50), (0.3, 68))))


def test_score_replay():
    """Keep the solo sample-identical when other players consume noise samples."""
    solo = PerformanceScore.load(CARD)
    cache = VoiceCache()
    x, _ = mix(solo, cache=cache)
    assert x.shape == (6 * 44100, 2) and np.std(x) > 0.01
    with_drum = replace(solo, notes=(Note("Kit", "drums", 0, 0.2, 36), *solo.notes))
    z, _ = mix(with_drum, solo="Call", cache=cache)
    np.testing.assert_array_equal(x, z)
    assert cache.hits == len(solo.notes)


def test_named_preset(tmp_path, capsys):
    """A band member can save, inspect and recall a sax line with a moving breath."""
    doc = tmp_path / "test.md"
    rig = tmp_path / "rigs/test.toml"
    rig.parent.mkdir()
    rig.write_text("""version=1
band="Test"
room_seconds=0.1
room_seed=7
[[members]]
name="Reed"
instrument="sax"
velocity=[0.02,1]
controls=["glide_from","glide_seconds"]
""")
    doc.write_text(
        '```toml\n[band]\nid="Test"\nrig="rigs/test.toml"\n[[members]]\nname="Reed"\nroles=["musician"]\n```\n'
    )
    assert (
        main(
            [
                "preset",
                "save",
                str(doc),
                "--member",
                "Reed",
                "--name",
                "Loft",
                "--synth",
                "model=bass",
                "--synth",
                "air=0.7",
            ]
        )
        == 0
    )
    capsys.readouterr()
    assert main(["preset", "list", str(doc), "--playable"]) == 0
    assert json.loads(capsys.readouterr().out)[0]["macros"] == list(sax.KNOBS)
    path = tmp_path / "phrase.toml"
    path.write_text("""title="Loft"
duration=2
[presets]
Reed="Loft"
[[phrases]]
member="Reed"
pitches=[41,47]
beats=1
legato=true
velocity=[0.3,0.85]
grid.breath=[[0,0.3],[0.7,0.9]]
""")

    def render():
        score = PerformanceScore.load(path, BandRig.load(rig))
        assert score.notes[0].synth == dict(model="bass", air=0.7)
        return mix(score)[0]

    a = render()
    assert np.std(a) > 0.01
    np.testing.assert_array_equal(a, render())


@pytest.mark.parametrize("model", sax.HORNS)
def test_steady_reed_trim_preserves_onset(monkeypatch, model):
    """Compare the printed noise bed against full and muted reference renders."""
    rate = 24000
    n = note(model, air=0.55)
    trimmed = sax.voice(n, rate)
    monkeypatch.setattr(sax, "STEADY_AIR", 1.0)
    original = sax.voice(n, rate)
    monkeypatch.setattr(sax, "STEADY_AIR", 0.0)
    reference = sax.voice(n, rate)
    # All three default attacks exceed 25 ms. Keep the initial articulation.
    np.testing.assert_array_equal(original[:600], trimmed[:600])
    bed = original[6000:18000] - reference[6000:18000]
    assert np.std(bed) > 0.001
    np.testing.assert_allclose(
        trimmed[6000:18000] - reference[6000:18000], bed * 10 ** (-1.5 / 20), atol=1e-12
    )
