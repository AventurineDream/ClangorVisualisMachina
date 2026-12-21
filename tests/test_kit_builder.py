"""Check independent acoustic controls, natural tails and the drummer's workflow."""

import json
import shutil
from dataclasses import replace

import numpy as np
import pytest

from clangor_visualis_machina.cli import main
from clangor_visualis_machina.studio.audition import demo, passage
from clangor_visualis_machina.studio.instruments import RATE, synthesize
from clangor_visualis_machina.studio.mix import mix
from clangor_visualis_machina.studio.parts import BY_KEY, validate_parts
from clangor_visualis_machina.studio.score import Note, PerformanceScore


def hit(key, **controls):
    return Note("Kit", "drums", 0, 0.07, key, kit="felt", parts={BY_KEY[key]: controls})


def render(note):
    return synthesize(note, np.random.default_rng(58), 2)


@pytest.mark.parametrize("key", sorted(BY_KEY))
def test_custom_strokes_are_finite_repeatable_and_fade(key):
    note = hit(key, stick="nylon", position=0.72, mic=0.7)
    a = render(note)
    assert np.array_equal(a, render(note))
    assert np.isfinite(a).all() and np.max(np.abs(a)) > 0.001
    assert a[0] == a[-1] == 0


@pytest.mark.parametrize(
    "parts",
    [
        {},
        {"unknown": {"diameter": 12}},
        {"ride": {}},
        {"tom_low": {"alloy": "b20"}},
        {"crash": {"tension": 0.5}},
        {"kick": {"stick": "plastic"}},
        {"snare": {"wires": 14.1}},
        {"snare": {"wires": True}},
        {"hats": {"mic": float("nan")}},
        {"ride": {"level_db": 7}},
        {"kick": {"diameter": 9}},
        {"snare": {"wire_tension": -0.01}},
    ],
)
def test_invalid_builds_are_rejected(parts):
    with pytest.raises(ValueError):
        validate_parts(parts)


@pytest.mark.parametrize(
    ("key", "control", "a", "b"),
    [
        (36, "depth", 7, 20),
        (36, "diameter", 18, 24),
        (36, "tension", 0.1, 0.9),
        (38, "material", "maple", "steel"),
        (38, "wire_tension", 0.1, 0.9),
        (38, "wires", 0, 42),
        (38, "position", 0.1, 0.9),
        (38, "stick", "wood", "felt"),
        (41, "kit", "felt", "chrome"),
        (50, "mic", 0, 1),
        (42, "thickness", 0.1, 0.9),
        (49, "diameter", 14, 21),
        (51, "alloy", "brass", "b20"),
    ],
)
def test_each_control_changes_the_signal(key, control, a, b):
    x, y = (render(hit(key, **{control: value})) for value in (a, b))
    assert np.linalg.norm(x - y) > 0.04 * np.linalg.norm(x)


def test_tuning_decay_level_and_room():
    def fundamental(x):
        return np.argmax(abs(np.fft.rfft(x, RATE)))

    assert fundamental(render(hit(36, tension=0.9))) > fundamental(render(hit(36, tension=0.1)))
    open_ride = render(hit(51, damping=0))
    dry_ride = render(hit(51, damping=1))
    assert np.linalg.norm(open_ride[RATE:]) > 10 * np.linalg.norm(dry_ride[RATE:])
    np.testing.assert_allclose(render(hit(51, damping=0, level_db=-6)), open_ride * 10 ** (-6 / 20))
    dry = PerformanceScore("Room", 2, (hit(38, room_send=0),), room_seed=4)
    wet = replace(dry, notes=(hit(38, room_send=1),))
    assert not np.array_equal(mix(wet)[0], mix(dry)[0])


def test_changes_are_local_and_band_randomness_is_unchanged():
    original = demo()

    def change(n):
        return (
            replace(n, kit="felt", parts={"snare": {"wires": 0}}) if n.instrument == "drums" else n
        )

    changed = replace(original, notes=tuple(map(change, original.notes)))
    for name in ("Keys", "Bass"):
        assert np.array_equal(mix(original, solo=name)[0], mix(changed, solo=name)[0])
    for midi in (36, 42, 43, 51, 63):
        n = Note("Kit", "drums", 0, 0.1, midi, kit="felt")
        assert np.array_equal(render(change(n)), render(n))
    with pytest.raises(ValueError, match="custom parts"):
        replace(hit(38, wires=10), kit="studio")


def test_ringing_and_hat_choke_survive_short_notes():
    ride = PerformanceScore("Ride", 4, (hit(51, damping=0),), room_seconds=0)
    excerpt, start, stop = passage(ride, 1.6, 0.5)
    assert np.linalg.norm(mix(excerpt)[0][start:stop]) > 0.001
    opened = hit(46, damping=0)
    pedal = replace(hit(44, damping=0), time=0.24)
    same = PerformanceScore("Hats", 1, (opened, pedal), room_seconds=0)
    other = replace(same, notes=(opened, replace(pedal, member="Someone else")))
    assert np.linalg.norm(mix(same)[0][RATE * 2 // 3 :]) < 0.01 * np.linalg.norm(
        mix(other)[0][RATE * 2 // 3 :]
    )


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_try_before_saving(tmp_path, capsys):
    out = tmp_path / "ab"
    args = [
        "audition",
        "--part",
        "snare.wires=0",
        "--seconds",
        "2",
        "--mode",
        "solo",
        "--output",
        str(out),
    ]
    assert main(args) == 2
    assert main([*args, "--kit", "studio"]) == 2
    assert main([*args, "--kit", "felt", "--part", "ride.alloy=brass"]) == 0
    assert "no strikes in this passage for ride" in capsys.readouterr().err
    rows = json.loads((out / "audition.json").read_text())
    assert [r["preset"] for r in rows] == ["felt", "custom"]
    assert len({(out / r["file"]).read_bytes() for r in rows}) == 2
