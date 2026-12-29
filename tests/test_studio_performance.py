"""Exercise the short performer surface and verify its sound and stage output."""

import json
from dataclasses import replace

import numpy as np
import pytest

from clangor_visualis_machina.cli import main
from clangor_visualis_machina.studio.audition import passage
from clangor_visualis_machina.studio.instruments import RATE
from clangor_visualis_machina.studio.performance import overrides, pitch_path, values
from clangor_visualis_machina.studio.render import score_payload
from clangor_visualis_machina.studio.rig import BandRig
from clangor_visualis_machina.studio.score import PerformanceScore
from clangor_visualis_machina.studio.wavetable import validate_synth, voice

SCORE = """title = "Open"
duration = 2
tempo = 120
[gestures.call]
mouth = [0, 1]
[[phrases]]
member = "Keys"
instrument = "wavetable"
synth.macros.mouth = ["cutoff 2", "vowel 0.7"]
synth.cutoff = 420
pitches = [55, 62]
beats = [1, 2]
gesture = "call"
"""


def load(tmp_path, contents, rig=None):
    path = tmp_path / "take.toml"
    path.write_text(contents)
    return PerformanceScore.load(path, rig)


def test_phrase_clock(tmp_path):
    a, b = load(tmp_path, SCORE).notes
    assert b.onset == a.duration == 0.5
    assert dict(values(a, np.array([0, 0.5, 0.6])))["mouth"] == pytest.approx([0, 1 / 3, 1 / 3])
    assert dict(values(b, np.array([0, 1, 1.1])))["mouth"] == pytest.approx([1 / 3, 1, 1])
    a, b = load(tmp_path, SCORE + "play.mouth = 0.3").notes
    assert a.play == b.play == {"mouth": 0.3}


def test_connected_pitch_and_stage(tmp_path):
    score = load(tmp_path, SCORE + "legato = true\nglide = 0.1")
    (n,) = score.notes
    assert pitch_path(n.line, np.array([0, 0.5, 0.55, 0.6, 1.7])) == pytest.approx(
        [55, 55, 58.5, 62, 62]
    )
    events = score_payload(score)["events"]["Keys"]
    assert [(e[0], e[2], e[1]) for e in events] == [(0, 55, 0.5), (0.5, 62, 1)]
    assert np.linalg.norm(voice(n, RATE) - voice(replace(n, play=None), RATE)) > 1


def test_no_second_attack_or_crop_retrigger(tmp_path):
    contents = (
        SCORE.replace("55, 62", "55, 55")
        .replace("1, 2", "8, 8")
        .replace("duration = 2", "duration = 9")
    )
    score = load(tmp_path, contents + "legato = true\nglide = 0")
    (n,) = score.notes
    assert np.array_equal(voice(n, RATE), voice(replace(n, line=None), RATE))
    clip, i, j = passage(score, 5, 1)
    assert clip.notes == (n,)
    assert (i, j) == (5 * RATE, 6 * RATE)


@pytest.mark.parametrize(
    "extra",
    [
        "glide = 1",
        "play.unknown = 0.4",
        "play.mouth = true",
        "play.mouth = [0,1.01]",
        "legato = 2",
        "beat = -1",
        "time = 0",
    ],
)
def test_invalid_phrases(tmp_path, extra):
    with pytest.raises(ValueError, match="phrase 1"):
        load(tmp_path, SCORE + extra)


@pytest.mark.parametrize(
    "mapping",
    [
        {},
        {"x": []},
        {"x": ["warp 2"]},
        {"x": ["cutoff 1"] * 17},
        {"x": ["partial_mix 0.3"]},
        {"x": ["banana 1"]},
    ],
)
def test_macro_limits(mapping):
    with pytest.raises(ValueError):
        validate_synth(dict(macros=mapping))


@pytest.mark.parametrize(
    "args",
    [["a=0", "a=1"], ["x=[true]"], ["x=NaN"], ["?=0"], ["x=[]"], ["x=" + json.dumps([0] * 33)]],
)
def test_bad_edits(args):
    with pytest.raises(ValueError):
        overrides(args)


def test_member_control_surface(tmp_path, capsys):
    doc = tmp_path / "lab.md"
    rig = tmp_path / "rigs/lab.toml"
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
rig = "rigs/lab.toml"
[[members]]
name = "Keys"
roles = ["musician"]
```
""")
    assert (
        main(
            [
                "preset",
                "save",
                str(doc),
                "--member",
                "Keys",
                "--name",
                "Jaw",
                "--synth",
                'macros={"mouth":["cutoff 2","warp .31"]}',
            ]
        )
        == 0
    )
    capsys.readouterr()
    assert main(["preset", "list", str(doc), "--playable"]) == 0
    assert json.loads(capsys.readouterr().out) == [
        dict(member="Keys", name="Jaw", macros=["mouth"])
    ]
    take = (
        SCORE[: SCORE.index("instrument =")]
        + 'preset = "Jaw"\n'
        + SCORE[SCORE.index("pitches =") :]
    )
    band = BandRig.load(rig)
    with pytest.raises(ValueError, match="legato needs"):
        load(tmp_path, take + "legato = true", band)
    with pytest.raises(ValueError, match="locked"):
        load(tmp_path, take + "synth.fm = 0.2", band)
    with pytest.raises(ValueError, match="locked"):
        load(tmp_path, take.replace('preset = "Jaw"', ""), band)
    load(tmp_path, take, band)
    out = tmp_path / "solo"
    args = [
        "audition",
        str(tmp_path / "take.toml"),
        "--member",
        "Keys",
        "--mode",
        "solo",
        "--rig",
        str(rig),
        "--output",
        str(out),
        "--play",
    ]
    original = doc.read_bytes()
    assert main([*args, "mouth=[0.1,1,0]"]) == 0
    results = json.loads((out / "audition.json").read_text())
    assert len({(out / r["file"]).read_bytes() for r in results}) == 2
    assert main([*args, "missing=1"]) == 2
    assert doc.read_bytes() == original


def test_macro_delay_tail_and_temporary_take_alignment(tmp_path):
    data = SCORE.replace('"cutoff 2", "vowel 0.7"', '"orbit .5"')
    n = load(tmp_path, data + "legato = true").notes[0]
    wet = voice(n, RATE)
    assert wet.ndim == 2 and np.linalg.norm(wet[2 * RATE :]) > 0
    n = replace(n, line=None, duration=8, play=None)
    a = PerformanceScore("A", 9, (n,))
    b = replace(a, notes=(replace(n, play={"mouth": 0.5}),))
    clips = [passage(take, 6, 1, preserve=frozenset({("Keys", 0)}), lead=5) for take in (a, b)]
    assert all(
        (i, j) == (6 * RATE, 7 * RATE) and clip.notes[0].duration == 8 for clip, i, j in clips
    )


def test_solo_skips_other_voices_but_preserves_take(monkeypatch):
    from clangor_visualis_machina.studio import mix as mixer
    from clangor_visualis_machina.studio.score import Note

    score = PerformanceScore(
        "A",
        1,
        (
            Note("Other", "wavetable", 0, 0.21, 56),
            Note("Other", "vibraphone", 0.15, 0.13, 55),
            Note("Other", "piano", 0.2, 0.14, 55, pedal=True),
            Note("Player", "drums", 0.3, 0.2, 38),
        ),
        seed=27,
    )
    draws = np.random.default_rng(27)
    for note in score.notes[:-1]:
        mixer.synthesize(note, draws, 12)
    expected = mixer.synthesize(score.notes[-1], draws, 12)
    synth = mixer.synthesize
    seen = []

    def capture(note, *args, **kwargs):
        seen.append(note.member)
        result = synth(note, *args, **kwargs)
        assert np.array_equal(result, expected)
        return result

    monkeypatch.setattr(mixer, "synthesize", capture)
    mixer.mix(score, solo="Player")
    assert seen == ["Player"]
