"""Check score shorthand, expressive timing, metering and bounded reuse."""

import json
import math
import shutil
from dataclasses import replace

import numpy as np
import pytest
from scipy.io import wavfile

from clangor_visualis_machina.cli import main
from clangor_visualis_machina.studio.arrangement import Clock
from clangor_visualis_machina.studio.instruments import RATE
from clangor_visualis_machina.studio.mix import mix
from clangor_visualis_machina.studio.performance import values, velocity_path
from clangor_visualis_machina.studio.render import score_payload
from clangor_visualis_machina.studio.score import Note, PerformanceScore
from clangor_visualis_machina.studio.takes import VoiceCache
from clangor_visualis_machina.studio.wavetable import voice

BASE = """title = "Tide"
duration = 3
tempo = 120
"""
CALL = """
[[phrases]]
id = "wind"
member = "Keys"
instrument = "wavetable"
synth.macros.rise = ["cutoff 3", "position .5"]
pitches = [[57,60],[60,64]]
velocity = [0.25,0.85]
grid.rise = [[0,0.1],[0.5,0.9],[0.75,0.1]]
"""
KIT = """
[[drums]]
member = "Kit"
instrument = "drums"
at = [0,0.5,1,1.5]
midi = [36,42,38,42]
velocity = [0.9,0.41,0.85,0.49]
articulation = ["normal","normal","drag","normal"]
"""


def load(tmp_path, s):
    f = tmp_path / "input.toml"
    f.write_text(BASE + s)
    return PerformanceScore.load(f)


def test_curve_hits_gates_grid_and_seconds(tmp_path):
    clock = Clock(120, [[2, 60]])
    assert clock.at(2) == pytest.approx(2 * math.log(2))
    assert clock.at(3) == pytest.approx(1 + 2 * math.log(2))
    score = load(
        tmp_path,
        "tempo_curve = [[2,60]]\n"
        + KIT
        + CALL
        + """
[[notes]]
member="Other"
instrument="piano"
time=0.87
duration=0.2
""",
    )
    assert score.notes[0].time == 0.87
    a, b, c, d = score.notes[1:5]
    assert (a.midi, c.articulation, d.velocity) == (36, "drag", 0.49)
    assert b.onset == pytest.approx(clock.at(0.5))
    e, f, g, h = score.notes[5:]
    assert [e.midi, f.midi, g.midi, h.midi] == [57, 60, 60, 64]
    assert g.onset == pytest.approx(c.onset)
    assert g.onset + g.gate == pytest.approx(clock.at(2))
    assert list(
        dict(values(e, np.array([b.onset - 0.01, b.onset + 0.01])))["rise"]
    ) == pytest.approx([0.1, 0.9])


def test_voice_leading_accents_and_answer(tmp_path):
    s = load(
        tmp_path,
        CALL
        + "legato = true\n"
        + """
[[phrases]]
member="Bass"
instrument="wavetable"
beat=2
pitches=[38]
beats=3
synth.macros.open=["cutoff 2"]
answer.open="wind.rise"
""",
    )
    a, b, c = s.notes
    assert a.line.steps == ((0, 57), (0.5, 60))
    assert b.line.steps == ((0, 60), (0.5, 64))
    assert velocity_path(a, np.array([0, 0.499, 0.505])) == pytest.approx([0.25, 0.25, 0.85])
    assert [e[3] for e in score_payload(s)["events"]["Keys"]] == pytest.approx(
        [0.25, 0.25, 0.85, 0.85]
    )
    assert dict(values(c, np.array([0.35, 0.39, 0.58])))["open"] == pytest.approx([0.1, 0.9, 0.1])
    assert np.all(np.isfinite(mix(s)[0]))


def test_swing_seed_and_chord_alignment(tmp_path):
    s = KIT + "humanize = 10\n" + CALL + "timing = [10, -20]\n"
    a = load(tmp_path, s)
    b = load(tmp_path, s)
    assert a == b
    assert 0 < abs(a.notes[1].time - 0.25) <= 0.01
    assert [n.onset for n in a.notes[-4:]] == pytest.approx([0.01, 0.01, 0.48, 0.48])


@pytest.mark.parametrize(
    "s",
    [
        CALL + "legato = true\nglide=5",
        CALL.replace("[60,64]", "[60]") + "legato=true",
        CALL.replace("0.5,0.9", "0.75,0.9"),
        CALL.replace("0.5,0.9", "2.5,0.9"),
        CALL.replace("0.5,0.9", "0.5,1.01"),
        CALL.replace("[0.25,0.85]", "[0.25]"),
        CALL.replace("[0.25,0.85]", "[0.25,false]") + "legato=true",
        CALL + 'answer.pan="later.missing"',
        CALL + "humanize=75",
        CALL + "timing=[0,251]",
        CALL + 'answer.pan="wind"',
        CALL + CALL,
        KIT.replace("0.5,1", "1.2,1"),
        KIT.replace("36,42,38,42", "36,38"),
        KIT.replace('"drums"', '"piano"'),
        KIT + "beats = -1",
        "tempo_curve=[[0,90]]\n" + CALL,
        "tempo_curve=[[4,90],[2,60]]\n" + CALL,
    ],
)
def test_invalid_shorthand(tmp_path, s):
    with pytest.raises(ValueError):
        load(tmp_path, s)


def test_stereo_controls_do_not_reset_patch():
    n = Note(
        "Keys",
        "wavetable",
        0,
        0.22,
        60,
        synth={"bank": "glass", "width": 0.9, "voices": 3, "space": 0.2},
    )
    a = voice(n, RATE)
    b = voice(replace(n, play={"width": 0}), RATE)
    assert a.shape == b.shape and np.linalg.norm(a[:, 0] - a[:, 1]) > 0.01
    assert np.allclose(b[:, 0], a.mean(axis=1)) and np.array_equal(b[:, 0], b[:, 1])
    c = voice(replace(n, play={"pan": 0}), RATE)
    assert not c[:, 1].any()
    d = voice(replace(n, synth={"macros": {"side": ["pan 1"]}}, play={"side": 1}), RATE)
    assert abs(d[:, 0]).max() < 1e-10 and abs(d[:, 1]).max() > 0.01


def test_reuse_matches_and_respects_limit():
    n = Note("Keys", "wavetable", 0, 0.15, 60, synth={"fm": 0.1})
    s = PerformanceScore(
        "Check",
        1,
        (
            n,
            replace(n, time=0.2),
            replace(n, time=0.4, synth={"fm": 0.3}),
            Note("Drums", "drums", 0.62, 0.1, 38),
        ),
    )
    cache = VoiceCache()
    a = mix(s, cache=cache)[0]
    assert cache.hits == 1
    b = VoiceCache(100)
    assert np.array_equal(a, mix(s, cache=b)[0])
    assert b.bytes == 0 and b.hits == 0


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs FFmpeg")
def test_standalone_mix_and_levels(tmp_path):
    load(tmp_path, KIT + CALL)
    out = tmp_path / "out"
    args = ["mix", str(tmp_path / "input.toml"), "--output", str(out)]
    assert main(args) == 0
    assert main(args) == 2
    assert json.loads((out / "mix.json").read_text())["seconds"] == 3
    assert (out / "mix.mp3").stat().st_size > 500
    assert main([*args[:-1], str(tmp_path / "cut"), "--seconds", "0.75"]) == 0
    rate, a = wavfile.read(tmp_path / "cut" / "mix.wav")
    assert len(a) == round(0.75 * rate)
    assert (
        main(
            [
                "audition",
                args[1],
                "--member",
                "Kit",
                "--mode",
                "mix",
                "--output",
                str(tmp_path / "test"),
            ]
        )
        == 0
    )
    row = json.loads((tmp_path / "test" / "audition.json").read_text())[0]
    assert set(row["member_levels"]) == {"Keys", "Kit"}
    for m in row["member_levels"].values():
        assert 0 < m["rms"] < 1 and m["lufs"] < 0
