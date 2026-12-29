"""Blackthorn player checks, with the two descending slurs from Carbon's studies."""

import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from clangor_visualis_machina.cli import main
from clangor_visualis_machina.studio import clarinet
from clangor_visualis_machina.studio.mix import mix
from clangor_visualis_machina.studio.performance import Line
from clangor_visualis_machina.studio.rig import BandRig
from clangor_visualis_machina.studio.score import Note, PerformanceScore
from clangor_visualis_machina.studio.takes import VoiceCache

RATE = 24000
ROOT = Path(__file__).parents[1]


def note(model, key, velocity=0.75, **patch):
    """Build a sounding-pitch note with an explicit model."""
    return Note("Bridge", "blackthorn", 0, 1, key, velocity, synth=dict(model=model, **patch))


@pytest.mark.parametrize("model", clarinet.BORES)
def test_registers(model):
    """Measure pitch and raw dynamics below and above both vent changes."""
    b = clarinet.BORES[model]
    for key in (b.low, b.vent - 1, b.vent, b.top - 1, b.top, b.high):
        f = 440 * 2 ** ((key - 69) / 12)
        levels = []
        for v in (0.18, 0.54, 0.94):
            y = clarinet.voice(note(model, key, v, vibrato=0, breath=0.96), RATE)
            assert np.isfinite(y).all() and 0 < abs(y).max() < 1
            assert y[0] == y[-1] == 0 and abs(y[-100:]).max() < 0.002
            x = y[round(0.29 * RATE) : round(0.92 * RATE)]
            levels.append(x.std())
            fft = abs(np.fft.rfft(x * np.hanning(len(x)), RATE * 8))
            peak = np.argmax(fft) / 8
            assert abs(1200 * np.log2(peak / f)) < 8
        assert levels[0] < levels[1] < levels[2]
        assert levels[2] > 3 * levels[0]


@pytest.mark.parametrize(("model", "high"), [("soprano", 72), ("bass", 60)])
@pytest.mark.parametrize("drop", [4, 5])
def test_no_trapped_upper_mode(model, high, drop):
    """The new fundamental must win the first 50 ms, even at a loud slur."""
    low = high - drop
    line = Line(0, 1, ((0, high), (0.5, low)))
    y = clarinet.voice(replace(note(model, high, 0.95), line=line), RATE)
    x = y[RATE // 2 : round(0.55 * RATE)]
    fft = abs(np.fft.rfft(x * np.hanning(len(x)), RATE))
    target = 440 * 2 ** ((low - 69) / 12)
    assert abs(fft.argmax() - target) < 5
    assert fft[round(target)] > 1.2 * fft[round(3 * target)]


@pytest.mark.parametrize(("model", "key"), [("soprano", 57), ("bass", 45)])
def test_color_and_gestures(model, key):
    """Keep the third stronger than the second in the low register."""
    n = note(model, key)
    y = clarinet.voice(n, RATE)
    np.testing.assert_array_equal(y, clarinet.voice(n, RATE))
    hz = 440 * 2 ** ((key - 69) / 12)
    ft = abs(np.fft.rfft(y[:RATE] * np.hanning(RATE)))
    assert ft[round(3 * hz)] > 3 * ft[round(2 * hz)]
    assert not clarinet.voice(replace(n, play={"breath": 0}), RATE).any()
    for key in clarinet.KNOBS:
        changed = clarinet.voice(replace(n, play={key: [1, 0]}), RATE)
        assert np.std(changed - y) > 0.001


@pytest.mark.parametrize(
    "patch",
    [
        {"model": []},
        {"model": "tenor"},
        {"tongue": False},
        {"release": 0},
        {"growl": 0.5},
        {"bend": 1.04},
    ],
)
def test_invalid_settings(patch):
    """Surface corrections at load time."""
    with pytest.raises(ValueError, match=r"clarinet|synth"):
        Note("Bridge", "blackthorn", 0, 1, 60, synth=patch)


def test_bounds_and_score(tmp_path):
    """Reject impossible keys within connected lines and chord requests."""
    path = tmp_path / "a.toml"
    for pitches, msg in [("[50,49]", "50 to 91"), ("[[52,56]]", "one pitch")]:
        path.write_text(f"""title="A"
duration=3
[[phrases]]
member="Bridge"
instrument="blackthorn"
legato=true
pitches={pitches}
""")
        with pytest.raises(ValueError, match=msg):
            PerformanceScore.load(path)
    with pytest.raises(ValueError, match="34 to 79"):
        replace(note("bass", 59), line=Line(0, 1, ((0, 59), (0.5, 80))))
    with pytest.raises(ValueError, match="50 to 91"):
        replace(note("soprano", 55), glide_from=47)


def test_cache_and_legacy():
    """Play both new chairs and preserve both old score names outside the patch path."""
    both = PerformanceScore.load(ROOT / "docs/examples/blackthorn.toml")
    notes = (note("bass", 34), note("soprano", 84))
    solo = replace(both, notes=notes, duration=2)
    cache = VoiceCache()
    y = mix(solo, cache=cache)[0]
    np.testing.assert_array_equal(y, mix(solo, cache=cache)[0])
    assert cache.hits == 2 and y.std() > 0.005
    for instrument in ("clarinet", "bass-clarinet"):
        old = Note("Bridge", instrument, 0, 1, 46)
        assert np.isfinite(mix(replace(solo, notes=(old,)))[0]).all()
        with pytest.raises(ValueError, match="synth"):
            replace(old, synth={"model": "bass"})


def test_named_preset(tmp_path, capsys):
    """A band member can save, inspect and recall a bass clarinet line with a moving breath."""
    doc = tmp_path / "test.md"
    rig = tmp_path / "rigs/test.toml"
    rig.parent.mkdir()
    rig.write_text("""version=1
band="Test"
room_seconds=0.1
room_seed=7
[[members]]
name="Reed"
instrument="blackthorn"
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
                "Underpass",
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
    assert json.loads(capsys.readouterr().out)[0]["macros"] == list(clarinet.KNOBS)
    path = tmp_path / "phrase.toml"
    path.write_text("""title="Underpass"
duration=2
[presets]
Reed="Underpass"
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
