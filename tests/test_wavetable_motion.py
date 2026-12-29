"""Exercise Studio's moving patches through notes, a band card and listening files."""

import json
import shutil
from dataclasses import replace

import numpy as np
import pytest
from scipy.io import wavfile

from clangor_visualis_machina.cli import main
from clangor_visualis_machina.studio.audition import passage
from clangor_visualis_machina.studio.instruments import RATE
from clangor_visualis_machina.studio.mix import mix
from clangor_visualis_machina.studio.rig import BandRig
from clangor_visualis_machina.studio.score import Note, PerformanceScore
from clangor_visualis_machina.studio.tables import import_cycles
from clangor_visualis_machina.studio.wavetable import voice


def key(**patch):
    return Note("Keys", "wavetable", 0, 0.6, 53, synth=patch)


@pytest.mark.parametrize(
    "bad",
    [
        dict(harmonics=[]),
        dict(harmonics=[[1] * 65]),
        dict(harmonics=[[0]]),
        dict(harmonics=[[1]], cosines=[[1, 0]]),
        dict(cosines=[[1]]),
        dict(harmonics=[[1]], bank="prism"),
        dict(harmonics=[[True]]),
        dict(routes=["lfo cutoff 1"] * 17),
        dict(routes=["pitch width 1"]),
        dict(routes=["env fm nan"]),
        dict(routes=["amp level 1.1"]),
        dict(routes=["env pitch 25"]),
        dict(routes=["velocity cutoff 6.1"]),
        dict(routes=["lfo cutoff"]),
        dict(routes="env fm .3"),
        dict(shape="square"),
        dict(voices=1, width=2),
        dict(echo_beats=0),
        dict(beats=0.02),
        dict(formant=-0.01),
        dict(vowel=2),
    ],
)
def test_invalid_settings_fail_before_mix(bad):
    with pytest.raises(ValueError):
        key(**bad)


def test_moving_voice_reproducible_and_folds_to_center():
    params = dict(
        voices=5,
        detune=15,
        formant=0.65,
        warp=0.24,
        fold=0.39,
        sub=0.85,
        beats=0.375,
        routes=["env fm .41", "lfo2 cutoff 1.5", "lfo2 vowel .4", "progress position_b .5"],
    )
    n = key(**params, width=0.88)
    wet = voice(n, RATE, 94)
    assert wet.shape == (round(RATE * 0.85), 2)
    assert np.isfinite(wet).all() and np.std(wet[:, 1] - wet[:, 0]) > 0.001
    np.testing.assert_array_equal(wet, voice(n, RATE, 94))
    np.testing.assert_allclose(
        wet.mean(axis=1), voice(key(**params, width=0), RATE, 94), atol=1e-12
    )
    assert np.linalg.norm(wet - voice(n, RATE, 120)) > 1
    score = PerformanceScore(
        "Width", 1, (n, Note("Kit", "drums", 0.05, 0.25, 36)), room_seconds=0, tempo=94
    )
    centered = replace(score, notes=(key(**params, width=0), score.notes[1]))
    np.testing.assert_array_equal(mix(score, solo="Kit")[0], mix(centered, solo="Kit")[0])
    assert not np.allclose(mix(score)[0], mix(replace(score, tempo=120))[0])


def test_routes_have_an_audible_effect_with_b_muted():
    params = dict(position=0.64, blend=0, beats=0.5)
    plain = voice(key(**params), RATE)
    for route in (
        "lfo2 fm .5",
        "progress warp .9",
        "velocity fold .85",
        "lfo2 position .38",
        "env pitch -5",
        "lfo level .53",
        "amp blend .88",
        "pressure formant 1",
    ):
        assert np.linalg.norm(plain - voice(key(**params, routes=[route]), RATE)) > 0.1, route
    rounded, bright = [voice(key(formant=1, vowel=v, **params), RATE) for v in (0, 1)]
    assert min(np.std(rounded), np.std(bright)) > 0.001
    assert not np.allclose(rounded, bright)


def test_fixed_cutoff_matches_original_filter():
    plain = key(cutoff=325, resonance=0.7)
    np.testing.assert_allclose(
        voice(plain, RATE), voice(key(cutoff=325, resonance=0.7, width=0), RATE), atol=1e-11
    )


def test_three_taps_and_slow_tail_in_audition():
    n = replace(key(echo=0.51, echo_beats=1, release=0.09), duration=0.17)
    wet = voice(n, RATE, 30)
    dry = voice(replace(n, synth=dict(echo=0, release=0.09)), RATE, 30)
    assert len(wet) == len(dry) + 6 * RATE
    np.testing.assert_array_equal(wet[: len(dry), 0], dry)
    for tap in range(3):
        part = wet[(tap + 1) * 2 * RATE :][: len(dry)]
        assert np.std(part[:, tap % 2]) > 0.0001
        assert np.all(part[:, 1 - tap % 2] == 0)
    score = PerformanceScore("After", 7, (n,), tempo=30, room_seconds=0)
    excerpt, a, b = passage(score, 5.97, 0.7)
    np.testing.assert_allclose(mix(excerpt)[0][a:b], mix(score)[0][a:b], atol=1e-10)


def test_extreme_routes_are_finite_and_length_is_exact():
    n = replace(
        key(
            beats=0.125,
            voices=7,
            warp=1,
            fm=1,
            fold=1,
            width=1,
            resonance=1,
            shape="ramp",
            routes=["lfo2 cutoff 6", "lfo2 pitch -24", "lfo2 formant 1", "env cutoff -6"],
        ),
        duration=0.16001,
    )
    x = voice(n, RATE, 400)
    assert len(x) == round((n.duration + 0.25) * RATE)
    assert np.isfinite(x).all() and 0 < np.max(abs(x)) < 10


def test_unusable_cycles(tmp_path):
    src = tmp_path / "cycle.wav"
    for count, cycles in [(31, 1), (99, 2), (64, 0), (64, 1), (8193, 1)]:
        wavfile.write(src, RATE, np.zeros(count, dtype=np.int16))
        with pytest.raises(ValueError):
            import_cycles(src, cycles)


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_import_save_remove_source_and_try_temporary_patches(tmp_path):
    src = tmp_path / "cycle.wav"
    t = np.arange(256) * np.pi / 128
    data = np.r_[np.sin(t), np.cos(3 * t)]
    wavfile.write(src, RATE, np.column_stack((data, data)).astype("f"))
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
controls = []
""")
    doc = tmp_path / "probe.md"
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
    for invalid in (
        ["--route", "lfo2 cutoff 8"],
        ["--cycles", "2"],
        ["--cycle-wav", str(src), "--cycles", "3"],
    ):
        assert main([*cmd, "Bad", *invalid]) == 2
        assert doc.read_bytes() == before
    assert (
        main(
            [
                *cmd,
                "Air",
                "--cycle-wav",
                str(src),
                "--cycles",
                "2",
                "--route",
                "progress position .96",
                "--synth",
                "position=0",
            ]
        )
        == 0
    )
    src.unlink()
    assert str(src) not in doc.read_text()
    patch = BandRig.load(rig).sound("Keys", "Air")["synth"]
    assert patch["harmonics"][0][0] == 1 and patch["cosines"][1][2] == 1
    reference = dict(harmonics=[[1], [0, 0, 0]], cosines=[[0], [0, 0, 1]])
    np.testing.assert_allclose(
        voice(key(**patch), RATE), voice(key(**(patch | reference)), RATE), atol=1e-10
    )
    assert (
        main(
            [*cmd, "Ice", "--from-preset", "Air", "--synth", "bank=glass", "--route", "lfo fold .2"]
        )
        == 0
    )
    assert BandRig.load(rig).sound("Keys", "Ice")["synth"] == dict(
        bank="glass", position=0, routes=["lfo fold .2"]
    )
    path = tmp_path / "check.toml"
    path.write_text("""title="Check"
duration=1
[[notes]]
member="Keys"
time=0
duration=0.6
midi=53
""")
    before = doc.read_bytes(), path.read_bytes(), rig.read_bytes()
    out = tmp_path / "out"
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
                "Air",
                "--mode",
                "solo",
                "--output",
                str(out),
                "--synth",
                "beats=1",
                "--route",
                "lfo2 cutoff 3",
                "--route",
                "env fm .4",
            ]
        )
        == 0
    )
    assert before == (doc.read_bytes(), path.read_bytes(), rig.read_bytes())
    rows = json.loads((out / "audition.json").read_text())
    assert [r["preset"] for r in rows] == ["Air", "Air (edited)"]
    assert len({(out / r["file"]).read_bytes() for r in rows}) == 2
