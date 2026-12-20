"""Listen through the public CLI and verify spectral and stereo behavior numerically."""

import json
import shutil
from dataclasses import replace

import numpy as np
import pytest

from clangor_visualis_machina.cli import main
from clangor_visualis_machina.studio.audition import passage
from clangor_visualis_machina.studio.instruments import RATE
from clangor_visualis_machina.studio.mix import mix
from clangor_visualis_machina.studio.rig import BandRig
from clangor_visualis_machina.studio.score import Note, PerformanceScore
from clangor_visualis_machina.studio.wavetable import voice


def key(**patch):
    return Note("Keys", "wavetable", 0, 1, 45, synth=patch)


@pytest.mark.parametrize(
    "bad",
    [
        dict(partials=[]),
        dict(partials=[[1, 1, 0], [1, 0, 1]]),
        dict(partials=[[True, 0, 1]]),
        dict(partials=[[65, 1, 1]]),
        dict(partials=[[1, 1, 1, 101]]),
        dict(partials=[[1, 0.2]]),
        dict(partials=[[1, -0.1, 0]]),
        dict(partials=[[1, float("nan"), 0]]),
        dict(partial_mix=0.3),
        dict(partials=[[1, 1, 1]], routes=["loop partial_2 1"]),
        dict(routes=["env partial_3 .7"]),
        dict(routes=["env grain_pitch 25"]),
        dict(grain=1.1),
        dict(grain_rate=0),
        dict(grain_ms=7),
        dict(grain_seed=5.0),
        dict(grain_seed=True),
        dict(grain_seed=2**32),
        dict(grain_reverse=1.1),
        dict(space=-0.3),
        dict(space_decay=5.1),
        dict(space_width=float("inf")),
    ],
)
def test_bad_texture_fails_at_load(bad):
    with pytest.raises(ValueError):
        key(**bad)


def test_partial_levels_move_and_track_tuning():
    x = voice(key(partials=[[1, 1, 0], [3, 0, 1]], sustain=1), RATE)

    def energy(at, hz):
        t = np.arange(RATE // 5) / RATE
        window = x[round(at * RATE) :][: len(t)]
        return abs(np.dot(window, np.exp(2j * np.pi * hz * t)))

    assert energy(0.04, 110) > 4 * energy(0.04, 330)
    assert energy(0.76, 330) > 4 * energy(0.76, 110)
    muted = key(partials=[[4, 0, 0, 90]])
    assert not voice(muted, RATE).any()
    pitched = key(partials=[[4, 0, 0, 90]], routes=["amp partial_4 .89"])
    assert np.argmax(abs(np.fft.rfft(voice(pitched, RATE), RATE))) == pytest.approx(
        440 * 2 ** (90 / 1200), abs=1
    )
    assert not voice(replace(pitched, midi=127), RATE).any()


def test_seeded_cloud_is_repeatable_with_monophonic_center():
    p = dict(
        position=0.75,
        sweep=-0.64,
        grain=1,
        grain_pitch=12,
        grain_seed=759,
        grain_spread=1,
        grain_reverse=0.36,
        grain_spray=0.37,
    )
    n = key(**p)
    a = voice(n, RATE)
    np.testing.assert_array_equal(a, voice(n, RATE))
    assert a.shape == (round(RATE * 1.25), 2)
    assert np.std(a[:, 0] - a[:, 1]) > 0.005
    np.testing.assert_allclose(
        a.mean(axis=1), voice(key(**(p | dict(grain_spread=0))), RATE), atol=1e-12
    )
    for change in [
        dict(grain_seed=760),
        dict(grain_reverse=1),
        dict(grain_position=0.7),
        dict(grain_ms=35),
        dict(grain_rate=74),
        dict(grain_pitch=-12),
    ]:
        assert np.linalg.norm(a - voice(key(**(p | change)), RATE)) > 1


def test_cloud_leaves_sub_and_drum_draw_alone():
    base = key(sub=1, warp=0.27, cutoff=489, grain=0)
    cloud = replace(base, synth=base.synth | dict(grain=0.9, grain_spread=0, grain_reverse=1))

    def sub(n):
        return voice(n, RATE) - voice(replace(n, synth=n.synth | dict(sub=0)), RATE)

    np.testing.assert_allclose(sub(base), sub(cloud), atol=1e-11)
    score = PerformanceScore(
        "Repeat", 2, (base, Note("Kit", "drums", 0.2, 0.1, 38)), room_seconds=0
    )
    np.testing.assert_array_equal(
        mix(score, solo="Kit")[0],
        mix(replace(score, notes=(cloud, score.notes[-1])), solo="Kit")[0],
    )


def test_minimum_note_and_extreme_grain_parameters():
    x = voice(
        replace(
            key(
                grain=1,
                grain_ms=250,
                grain_seed=2**32 - 1,
                grain_rate=120,
                grain_detune=100,
                grain_pitch=24,
                grain_spray=1,
                grain_position=1,
                release=0.01,
                routes=[
                    "env grain_reverse 1",
                    "lfo2 grain_pitch -24",
                    "amp grain_position .9",
                    "env grain_spread -.7",
                    "progress grain_spray -.8",
                ],
            ),
            duration=0.005,
        ),
        RATE,
    )
    assert np.isfinite(x).all() and len(x) == round(0.015 * RATE)


def test_space_preserves_dry_onset_and_mono_return():
    p = dict(
        space=0.55,
        space_delay=0.12,
        space_decay=0.87,
        space_width=1,
        grain=0.33,
        warp=0.24,
        routes=["progress grain .6", "env space .2"],
    )
    a = voice(key(**p), RATE)
    b = voice(key(**(p | dict(space_width=0))), RATE)
    dry = voice(key(**(p | dict(routes=["progress grain .6"], space=0))), RATE)
    np.testing.assert_allclose(a.mean(axis=1), b.mean(axis=1), atol=1e-12)
    np.testing.assert_array_equal(a[:4800], dry[:4800])
    assert len(a) == len(dry) + round(0.87 * RATE) + round(0.12 * RATE) - 1
    assert np.linalg.norm(a[len(dry) :] - b[len(dry) :]) > 0.01
    assert np.max(abs(a[-4:])) < 1e-7
    assert len(voice(key(**p, echo=0.5, echo_beats=1), RATE, 60)) == len(dry) + 3 * RATE


def test_room_send_route_survives_audition_cut():
    n = replace(key(routes=["velocity space 1"], space_decay=5, release=0.55), duration=0.35)
    score = PerformanceScore("Tail", 7, (n,), room_seconds=0)
    clip, first, last = passage(score, 4.56, 0.9)
    actual = mix(clip)[0][first:last]
    assert np.linalg.norm(actual) > 0.00001
    np.testing.assert_allclose(actual, mix(score)[0][first:last], atol=1e-11)


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_member_can_edit_and_audition_a_spectral_voice(tmp_path):
    doc = tmp_path / "lab.md"
    rig = tmp_path / "rigs/lab.toml"
    rig.parent.mkdir()
    doc.write_text("""```toml
[band]
id = "Lab"
rig = "rigs/lab.toml"
[[members]]
name = "Keys"
roles = ["musician"]
```
""")
    rig.write_text("""version = 1
band = "Lab"
room_seconds = 0.25
room_seed = 23
[[members]]
name = "Keys"
instrument = "wavetable"
controls = []
velocity = [0.01,1]
""")
    cmd = ["preset", "save", str(doc), "--member", "Keys", "--name"]
    assert (
        main(
            [
                *cmd,
                "Bell",
                "--synth",
                "partials=[[1,1,1],[7,0.6,0,-13]]",
                "--route",
                "env partial_7 0.31",
            ]
        )
        == 0
    )
    assert (
        main(
            [
                *cmd,
                "Cloud",
                "--from-preset",
                "Bell",
                "--synth",
                "grain=0.73",
                "--synth",
                "grain_seed=7",
                "--synth",
                "space=0.44",
            ]
        )
        == 0
    )
    assert BandRig.load(rig).sound("Keys", "Cloud")["synth"]["grain_seed"] == 7
    before = doc.read_bytes()
    assert main([*cmd, "Lost", "--from-preset", "Bell", "--synth", "partials=[[1,1,0]]"]) == 2
    score = tmp_path / "score.toml"
    score.write_text("""title = "Test"
duration = 1.8
[[notes]]
member = "Keys"
time = 0
duration = 0.7
midi = 63
""")
    out = tmp_path / "out"
    assert (
        main(
            [
                "audition",
                str(score),
                "--rig",
                str(rig),
                "--member",
                "Keys",
                "--preset",
                "Cloud",
                "--mode",
                "solo",
                "--output",
                str(out),
                "--synth",
                "grain_position=0.1",
                "--route",
                "lfo2 partial_7 0.6",
            ]
        )
        == 0
    )
    rows = json.loads((out / "audition.json").read_text())
    assert len({(out / r["file"]).read_bytes() for r in rows}) == 2
    assert doc.read_bytes() == before
