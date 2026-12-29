"""Check the offline wavetable voice and its public preset workflow."""

import json
import shutil
from dataclasses import replace

import numpy as np
import pytest

from clangor_visualis_machina.cli import main
from clangor_visualis_machina.studio.audition import passage
from clangor_visualis_machina.studio.instruments import RATE, synthesize
from clangor_visualis_machina.studio.mix import mix
from clangor_visualis_machina.studio.rig import BandRig
from clangor_visualis_machina.studio.score import Note, PerformanceScore
from clangor_visualis_machina.studio.wavetable import BANKS, frames


def play(**patch):
    note = Note("Keys", "wavetable", 0, 0.3, 57, synth=patch)
    return synthesize(note, np.random.default_rng(23), 4)


@pytest.mark.parametrize("bank", BANKS)
def test_bounded_tables_move_and_reproduce(bank):
    table = frames(bank, 7)
    assert not table.flags.writeable
    assert np.max(abs(np.fft.rfft(table, axis=1)[:, 8:])) < 1e-9
    x = play(bank=bank, position=0.1)
    assert x[0] == 0 and abs(x[-1]) < 1e-6
    assert np.array_equal(x, play(bank=bank, position=0.1))
    assert np.linalg.norm(x - play(bank=bank, position=0.95)) > 1


@pytest.mark.parametrize(
    "settings",
    [
        dict(bank="missing"),
        dict(voices=True),
        dict(voices=3.4),
        dict(voices=8),
        dict(sweep=1.1),
        dict(attack=0),
        dict(pressure=1),
        dict(resonance=float("nan")),
        dict(cutoff=5),
        dict(depth=float("inf")),
    ],
)
def test_bad_patches_fail(settings):
    with pytest.raises(ValueError):
        play(**settings)


def test_pitch_blend_and_unison():
    a = play(bank="prism", position=0)

    def freq(x):
        return np.argmax(abs(np.fft.rfft(x, RATE)))

    assert freq(a) == pytest.approx(220, abs=1)
    assert freq(play(position=0, blend=1, second="prism", interval=12)) == pytest.approx(440, abs=1)
    x = play(
        bank="vowel",
        voices=7,
        sweep=0.72,
        depth=0.2,
        rate=6,
        cutoff=760,
        wobble=3,
        contour=-2,
        drive=0.8,
        sub=0.4,
        detune=21,
        resonance=0.75,
    )
    assert np.isfinite(x).all() and not np.allclose(a, x)
    with pytest.raises(ValueError, match="wavetable"):
        Note("Keys", "piano", 0, 0.3, synth={"bank": "glass"})


def test_chord_and_release_tail_preserve_the_drum_take():
    n = Note("Keys", "wavetable", 0, 0.5, 60, synth={"release": 2.8})
    score = PerformanceScore(
        "Tail", 4, (n, replace(n, midi=67), Note("Kit", "drums", 0.58, 0.3, 38)), room_seconds=0
    )
    clip, first, last = passage(score, 1.5, 1)
    assert np.linalg.norm(mix(clip, solo="Keys")[0][first:last]) > 0.01
    changed = replace(score, notes=(replace(n, synth={"release": 0.02}), *score.notes[1:]))
    assert np.array_equal(mix(score, solo="Kit")[0], mix(changed, solo="Kit")[0])


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_save_copy_and_audition_synth(tmp_path):
    doc = tmp_path / "probe.md"
    rig = tmp_path / "rigs/probe.toml"
    rig.parent.mkdir()
    rig.write_text("""version = 1
band = "Lab"
room_seconds = 0.2
room_seed = 2
[[members]]
name = "Keys"
instrument = "wavetable"
velocity = [0.01,1]
controls = ["bite"]
""")
    doc.write_text("""```toml
[band]
id = "Lab"
rig = "rigs/probe.toml"
[[members]]
name = "Keys"
roles = ["musician"]
```
""")
    cmd = ["preset", "save", str(doc), "--member", "Keys", "--name"]
    before = doc.read_bytes()
    assert main([*cmd, "Bad", "--synth", "voices=0"]) == 2 and doc.read_bytes() == before
    assert main([*cmd, "Soft", "--synth", "bank=reed", "--synth", "cutoff=350"]) == 0
    assert main([*cmd, "Bright", "--from-preset", "Soft", "--synth", "cutoff=7900"]) == 0
    band = BandRig.load(rig)
    assert band.sound("Keys", "Soft")["synth"]["cutoff"] == 350
    assert band.sound("Keys", "Bright")["synth"] == dict(bank="reed", cutoff=7900)
    path = tmp_path / "phrase.toml"
    path.write_text("""title = "Check"
duration = 1
[[notes]]
member = "Keys"
time = 0
duration = 0.7
midi = 57
""")
    out = tmp_path / "hear"
    assert (
        main(
            [
                "audition",
                str(path),
                "--rig",
                str(rig),
                "--member",
                "Keys",
                "--preset",
                "Soft",
                "--preset",
                "Bright",
                "--mode",
                "solo",
                "--output",
                str(out),
            ]
        )
        == 0
    )
    report = json.loads((out / "audition.json").read_text())
    assert len({(out / r["file"]).read_bytes() for r in report}) == 2
