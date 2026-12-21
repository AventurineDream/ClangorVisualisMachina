"""Exercise modal sound design through synthesis, saved sounds and listening files."""

import json
import shutil
from dataclasses import replace

import numpy as np
import pytest

from clangor_visualis_machina.cli import main
from clangor_visualis_machina.studio.instruments import RATE
from clangor_visualis_machina.studio.mix import mix
from clangor_visualis_machina.studio.modal import EXCITERS
from clangor_visualis_machina.studio.rig import BandRig
from clangor_visualis_machina.studio.score import Note, PerformanceScore
from clangor_visualis_machina.studio.wavetable import voice


def sound(**patch):
    return Note("Keys", "wavetable", 0, 0.32, 57, synth=patch)


@pytest.mark.parametrize(
    "bad",
    [
        dict(body="unknown"),
        dict(exciter="air"),
        dict(body="pipe", exciter="steam"),
        dict(body="string", body_to="custom"),
        dict(body="skin", morph=0.25),
        dict(body="skin", routes=["lfo morph .4"]),
        dict(routes=["env force .5"]),
        dict(body="string", contact=1),
        dict(body="skin", ring=0.001),
        dict(body="plate", roughness=float("nan")),
        dict(body="pipe", body_seed=True),
        dict(body="string", modes=[[1, 1, 1]]),
        dict(body="custom", modes=[]),
        dict(body="custom", modes=[[1, 0, 1]]),
        dict(body="custom", modes=[[True, 1, 1]]),
        dict(body="custom", modes=[[1, 1, 3]]),
        dict(body="custom", modes=[[1, 1, 1]] * 17),
        dict(body="plate", sym_interval=25),
        dict(body="string", force=2),
    ],
)
def test_invalid_body_fails_on_load(bad):
    with pytest.raises(ValueError):
        sound(**bad)


@pytest.mark.parametrize("kind", EXCITERS)
def test_excitation_is_repeatable(kind):
    p = dict(body="string", exciter=kind, roughness=0.79)
    x = voice(sound(**p), RATE)
    assert np.isfinite(x).all() and np.std(x) > 0.001
    np.testing.assert_array_equal(x, voice(sound(**p), RATE))
    assert np.linalg.norm(x - voice(sound(**p, body_seed=341), RATE)) > 0.00001
    assert not voice(sound(**p, force=0), RATE).any()


def test_mode_lifetimes_and_pitch():
    data = dict(body="custom", modes=[[1.5, 1, 1]], roughness=0, damping=0, sustain=1)
    a = voice(sound(**data, ring=3), RATE)
    b = voice(sound(**data, ring=0.11), RATE)
    assert np.argmax(abs(np.fft.rfft(a, RATE))) == pytest.approx(330, abs=1)
    assert np.std(a[8000:]) > 100 * np.std(b[8000:])


def test_morph_endpoints_and_continuous_motion():
    p = dict(
        body="string", body_to="custom", modes=[[1, 1, 0.6], [1.53, 0.82, 0.71], [3.17, 0.43, 1.3]]
    )
    start = voice(sound(body="string"), RATE)
    end = voice(sound(body="custom", modes=p["modes"]), RATE)
    np.testing.assert_allclose(voice(sound(**p, morph=0), RATE), start, atol=1e-10)
    np.testing.assert_allclose(voice(sound(**p, morph=1), RATE), end, atol=1e-10)
    moving = voice(sound(**p, routes=["progress morph 1"]), RATE)
    assert min(np.linalg.norm(moving - x) for x in (start, end)) > 0.1
    high = replace(sound(body="custom", modes=[[48, 1, 1]]), midi=96)
    assert not voice(high, RATE).any()


def test_materials_coupling_and_bypass():
    sounds = [voice(sound(body=k), RATE) for k in ("string", "skin", "plate", "pipe")]
    for i, a in enumerate(sounds):
        for b in sounds[i + 1 :]:
            assert np.linalg.norm(a - b) > 0.1
    linked = voice(sound(body="string", sympathy=1, sym_interval=0), RATE)
    assert np.linalg.norm(linked - sounds[0]) > 0.01
    np.testing.assert_array_equal(
        voice(sound(body="skin", body_mix=0, warp=0.14), RATE), voice(sound(warp=0.14), RATE)
    )
    x = voice(
        sound(
            body="plate",
            body_to="skin",
            sympathy=1,
            exciter="bow",
            ring=0.04,
            force=1,
            grain=0.6,
            space=0.4,
            grain_seed=2,
            body_seed=14,
            warp=0.6,
            stiffness=1,
            routes=[
                "lfo2 morph .86",
                "env force -.3",
                "progress body_mix -.31",
                "amp sympathy -.6",
            ],
        ),
        RATE,
    )
    assert x.ndim == 2 and np.isfinite(x).all() and 0.001 < abs(x).max() < 5


def test_seed_does_not_change_other_players():
    n = sound(body="pipe", exciter="air")
    sc = PerformanceScore("Check", 1, (n, Note("Player", "drums", 0.21, 0.17, 38)), room_seconds=0)
    other = replace(sc, notes=(sound(body="plate", exciter="bow", body_seed=21), sc.notes[1]))
    np.testing.assert_array_equal(mix(sc, solo="Player")[0], mix(other, solo="Player")[0])


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_member_body_workflow(tmp_path):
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
                "Wire",
                "--synth",
                "body=custom",
                "--synth",
                "modes=[[1,1,1],[2.1,0.8,1]]",
                "--synth",
                "exciter=pluck",
            ]
        )
        == 0
    )
    assert (
        main(
            [
                *cmd,
                "Bowl",
                "--from-preset",
                "Wire",
                "--synth",
                "body=plate",
                "--synth",
                "body_seed=32",
            ]
        )
        == 0
    )
    assert BandRig.load(rig).sound("Keys", "Bowl")["synth"] == dict(
        body="plate", exciter="pluck", body_seed=32
    )
    before = doc.read_bytes()
    assert main([*cmd, "Oops", "--synth", "body=custom"]) == 2
    path = tmp_path / "phrase.toml"
    path.write_text("""title = "Body"
duration = 1
[[notes]]
member = "Keys"
time = 0
duration = 0.6
midi = 57
""")
    out = tmp_path / "listen"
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
                "Bowl",
                "--mode",
                "solo",
                "--output",
                str(out),
                "--synth",
                "body_to=string",
                "--route",
                "progress morph 1",
            ]
        )
        == 0
    )
    rows = json.loads((out / "audition.json").read_text())
    assert len({(out / r["file"]).read_bytes() for r in rows}) == 2
    assert doc.read_bytes() == before
