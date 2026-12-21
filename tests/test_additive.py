"""Filigree playback, automation, recall and output bandwidth."""

import json
from pathlib import Path

import numpy as np
import pytest

from clangor_visualis_machina.cli import main
from clangor_visualis_machina.studio import additive
from clangor_visualis_machina.studio.mix import mix
from clangor_visualis_machina.studio.rig import BandRig
from clangor_visualis_machina.studio.score import Note, PerformanceScore


def line(p, play=None, key=53):
    return Note("Loom", "additive", 0, 0.36, key, synth=p, play=play)


@pytest.mark.parametrize("model", additive.MODELS)
def test_repeatable_controls_and_tails(model):
    n = line(dict(model=model))
    a = additive.voice(n, 24000)
    assert np.isfinite(a).all() and not a[0].any() and not a[-1].any()
    assert np.std(a[8640:9600]) > 0.001
    np.testing.assert_array_equal(a, additive.voice(n, 24000))
    for k in additive.KNOBS:
        b = additive.voice(line(n.synth, {k: [0, 1]}), 24000)
        assert np.std(a - b) > 0.0001


def test_above_band_components_never_fold_down():
    a = additive.voice(line({"partials": [[1, 1, 0], [11, 1, 0], [48, 0.9, 0]]}, key=96), 44100)
    b = additive.voice(line({"partials": [[1, 1, 0]]}, key=96), 44100)
    np.testing.assert_array_equal(a, b)
    for name in additive.MODELS:
        top = additive.voice(line({"model": name}, key=127), 44100)
        assert np.std(top) > 0.001
        power = abs(np.fft.rfft(np.hanning(8192) * top[5200:13392, 0])) ** 2
        assert power[:1800].sum() < 1e-6 * power.sum()


@pytest.mark.parametrize(
    "p",
    [
        {"model": "no"},
        {"bright": True},
        {"drift": 1.1},
        {"attack": float("nan")},
        {"partials": []},
        {"partials": [[2, 1, 0]]},
        {"partials": [[1, 1, 0]] * 33},
        {"partials": [[1, 1, -2]]},
        {"bank": "reed"},
    ],
)
def test_errors(p):
    with pytest.raises(ValueError):
        line(p)


def test_card_plays():
    path = Path(__file__).parents[1] / "docs/examples/filigree.toml"
    result, _ = mix(PerformanceScore.load(path))
    assert np.std(result) > 0.01 and np.isfinite(result).all()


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
instrument="additive"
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
                "partials=[[1,1,0],[2.9,0.34,0.82]]",
            ]
        )
        == 0
    )
    capsys.readouterr()
    assert main(["preset", "list", str(doc), "--playable"]) == 0
    assert json.loads(capsys.readouterr().out)[0]["macros"] == list(additive.KNOBS)
    path = tmp_path / "phrase.toml"
    path.write_text("""title="Sky"
duration=2
[presets]
Kite="Sky"
[[phrases]]
member="Kite"
pitches=[60]
beats=1
grid.bright=[[0,0],[0.5,1]]
""")
    n = PerformanceScore.load(path, BandRig.load(rig)).notes[0]
    assert n.synth["partials"] == [[1, 1, 0], [2.9, 0.34, 0.82]]
    assert np.std(additive.voice(n, 24000)) > 0.01
