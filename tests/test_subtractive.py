"""Audible behavior, reproducibility and public workflow of Perihelion."""

import json
import shutil

import numpy as np
import pytest

from clangor_visualis_machina.cli import main
from clangor_visualis_machina.studio.rig import BandRig
from clangor_visualis_machina.studio.score import Note, PerformanceScore
from clangor_visualis_machina.studio.subtractive import MODELS, _filter, voice


def line(p, play=None):
    return Note("Keys", "subtractive", 0, 0.24, 48, synth=p, play=play)


@pytest.mark.parametrize("model", MODELS)
def test_patch_has_repeatable_attack_and_tail(model):
    n = line({"model": model})
    a = voice(n, 24000)
    np.testing.assert_array_equal(a, voice(n, 24000))
    assert np.isfinite(a).all() and np.max(abs(a)) < 0.8
    assert not a[0].any() and not a[-1].any()
    assert np.std(a[5800:6100]) > 1e-5
    assert np.std(a - voice(line(n.synth, {"open": [0.1, 0.88]}), 24000)) > 1e-4


@pytest.mark.parametrize(
    "p",
    [
        {"model": "cold"},
        {"wave_b": "x"},
        {"voices": 1.5},
        {"attack": 0},
        {"cutoff": float("nan")},
        {"cross": True},
        {"macros": {"tide": ["pulse .4"]}},
        {"routes": ["curve pulse .5"]},
        {"routes": ["lfo position .2"]},
        {"bank": "glass"},
    ],
)
def test_reject_bad_patch(p):
    with pytest.raises(ValueError):
        line(p)


def test_wave_routes_stay_separate():
    with pytest.raises(ValueError):
        Note("B", "wavetable", 0, 0.2, synth={"routes": ["lfo sync .5"]})
    with pytest.raises(ValueError, match="Available macros"):
        line({}, {"warp": 0.3})


@pytest.mark.parametrize("mode", ["lp12", "hp", "bp", "notch"])
def test_modulated_filter_matches_sample_integrators(mode):
    rng = np.random.default_rng(57)
    x = rng.standard_normal(4209)
    cutoff = np.exp(rng.uniform(np.log(28), np.log(9800), len(x)))
    resonance = rng.random(len(x))
    a = _filter(x, cutoff, resonance, 44100, mode)
    band = low = 0.0
    expected = []
    for i, s in enumerate(x):
        j = i // 64 * 64
        g = np.tan(np.pi * cutoff[j] / 44100)
        k = 1 / (0.69 + 8.6 * resonance[j] ** 2)
        b = (band + g * (s - low)) / (1 + g * (g + k))
        low_out = low + g * b
        band, low = 2 * b - band, 2 * low_out - low
        expected.append(
            {"lp12": low_out, "bp": b, "hp": s - k * b - low_out, "notch": s - k * b}[mode]
        )
    np.testing.assert_allclose(a, expected, atol=1e-9)


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="requires ffmpeg")
def test_public_design_recall_and_audition(tmp_path, capsys):
    assert main(["preset", "design", "claw"]) == 0
    assert json.loads(capsys.readouterr().out)["sub"] > 0
    doc = tmp_path / "p.md"
    rig = tmp_path / "rigs/p.toml"
    rig.parent.mkdir()
    rig.write_text("""version=1
band="Lab"
room_seconds=0.2
room_seed=2
[[members]]
name="Keys"
instrument="subtractive"
velocity=[0.01,1]
controls=["glide_from","glide_seconds"]
""")
    doc.write_text("""```toml
[band]
id="Lab"
rig="rigs/p.toml"
[[members]]
name="Keys"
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
                "Keys",
                "--name",
                "Sun",
                "--synth",
                "model=claw",
                "--synth",
                'macros={"growl":["pulse .31","cutoff 2"]}',
            ]
        )
        == 0
    )
    capsys.readouterr()
    assert main(["preset", "list", str(doc), "--playable"]) == 0
    assert {"growl", "open", "tear"} <= set(json.loads(capsys.readouterr().out)[0]["macros"])
    score = tmp_path / "phrase.toml"
    score.write_text("""title="Test"
duration=2
tempo=120
[presets]
Keys="Sun"
[[phrases]]
member="Keys"
pitches=[43,48,43]
beats=[0.5,0.5,1]
legato=true
glide=0.04
velocity=[0.84,0.67,0.78]
grid.growl=[[0,0.1],[0.5,0.8],[1,0.2]]
""")
    s = PerformanceScore.load(score, BandRig.load(rig))
    assert len(s.notes) == 1 and len(s.notes[0].line.steps) == 3
    assert (
        main(
            [
                "audition",
                str(score),
                "--rig",
                str(rig),
                "--member",
                "Keys",
                "--synth",
                "filter=bp",
                "--play",
                "heat=[0,0.8,0]",
                "--output",
                str(tmp_path / "hear"),
            ]
        )
        == 0
    )


def test_find_card_starter(tmp_path, capsys):
    assert main(["preset", "find"]) == 0
    assert len(json.loads(capsys.readouterr().out)) == 5
    assert main(["preset", "find", "Bell"]) == 0
    assert json.loads(capsys.readouterr().out)[0]["model"] == "glass"
    f = tmp_path / "take.toml"
    for model in MODELS:
        assert main(["preset", "card", model]) == 0
        card = json.loads(capsys.readouterr().out)
        assert {"sway", "spark", "pan"} <= set(card["play"])
        assert main(card["example"].split()[1:]) == 0
        f.write_text(capsys.readouterr().out)
        assert PerformanceScore.load(f).notes[0].synth == card["synth"]


def test_local_repair(tmp_path):
    from clangor_visualis_machina.studio.subtractive import starter

    f = tmp_path / "bad.toml"
    for expr, location in [
        ("play.sway=[0,1.2]", "play.sway[1]"),
        ("grid.sway=[[0,0],[1,1.2]]", "grid.sway[1][1]"),
    ]:
        content = starter() + "\n" + expr
        f.write_text(content)
        with pytest.raises(ValueError) as e:
            PerformanceScore.load(f)
        assert location in str(e.value) and "1.2" in str(e.value)
        assert f.read_text() == content


def test_second_draft_controls():
    p = {"model": "claw", "macros": {"spark": ["pulse .31"]}}
    a = voice(line(p, {"spark": 1}), 24000)
    np.testing.assert_array_equal(
        a, voice(line({"model": "claw", "macros": {"mine": ["pulse .31"]}}, {"mine": 1}), 24000)
    )
    for key in ["sway", "spark"]:
        b = voice(line({"model": "claw"}, {key: [0, 1, 0]}), 24000)
        if b.ndim == 2:
            b = b.mean(axis=1)
        assert np.std(b - voice(line({"model": "claw"}), 24000)) > 1e-4
    # Sub bypass only affects a patch with sub energy.
    for sub in [0, 1]:
        base = {"model": "claw", "sub": sub}
        diff = voice(line(base), 24000) - voice(line(base | {"foundation": 1}), 24000)
        assert (np.std(diff) > 1e-3) == bool(sub)

    def flare(midi, model):
        return voice(Note("Keys", "subtractive", 0, 0.4, midi, synth={"model": model}), 24000)

    np.testing.assert_array_equal(flare(48, "flare"), flare(48, "flare01"))
    assert np.std(flare(84, "flare") - flare(84, "flare01")) > 1e-3


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="requires ffmpeg")
def test_own_phrase_swap(tmp_path):
    from clangor_visualis_machina.studio.subtractive import starter

    f = tmp_path / "own.toml"
    content = starter("claw") + '\nsynth.cutoff=500\nsynth.macros.yip=["pulse .1"]\nplay.yip=0.4'
    f.write_text(content)
    out = tmp_path / "pair"
    cmd = ["audition", str(f), "--member", "Keys", "--swap", "glass", "--output", str(out)]
    assert main(cmd) == 0
    row = json.loads((out / "patches.json").read_text())[0]
    assert row["before"]["cutoff"] == 500 and "cutoff" in row["changed"]
    assert row["after"] == {"model": "glass", "macros": {"yip": ["pulse .1"]}}
    takes = json.loads((out / "audition.json").read_text())
    assert len(takes) == 4
    assert takes[0]["target_lufs"] == takes[1]["target_lufs"]
    assert (out / takes[0]["file"]).read_bytes() != (out / takes[1]["file"]).read_bytes()
    assert main(cmd) == 2
    assert f.read_text() == content
