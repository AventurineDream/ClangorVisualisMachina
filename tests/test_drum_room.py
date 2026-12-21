"""Exercise the optional plate, shell coupling and reconstructible mic channels."""

import json
import shutil
from dataclasses import replace

import numpy as np
import pytest
from scipy.io import wavfile

from clangor_visualis_machina.cli import main
from clangor_visualis_machina.studio.audition import demo
from clangor_visualis_machina.studio.drums import sympathetic
from clangor_visualis_machina.studio.instruments import RATE, synthesize
from clangor_visualis_machina.studio.mix import mix
from clangor_visualis_machina.studio.parts import BY_KEY
from clangor_visualis_machina.studio.score import Note, PerformanceScore


def stroke(key, **changes):
    return Note("Kit", "drums", 0, 0.18, key, kit="felt", parts={BY_KEY[key]: changes})


def render(n, seed=71):
    return synthesize(n, np.random.default_rng(seed), 4)


@pytest.mark.parametrize("key", (42, 44, 46, 49, 51, 53, 57, 59))
def test_plate_blend_and_range(key):
    old = render(stroke(key, damping=0.25))
    plate = render(stroke(key, damping=0.25, shimmer=1))
    assert np.array_equal(old, render(stroke(key, damping=0.25, shimmer=0)))
    assert np.isfinite(plate).all() and np.linalg.norm(plate - old) > 0.3 * np.linalg.norm(old)
    assert plate[0] == plate[-1] == 0
    mixed = render(stroke(key, damping=0.25, shimmer=0.5))
    np.testing.assert_allclose(mixed, (old + plate) * np.sqrt(0.5), atol=1e-12)
    assert np.array_equal(plate, render(stroke(key, damping=0.25, shimmer=1)))


@pytest.mark.parametrize("key", (36, 38, 41, 42, 51))
def test_variation_preserves_the_draw_and_onset(key):
    base = stroke(key, position=0.5)
    varied = stroke(key, position=0.5, variation=1)
    assert np.array_equal(render(base), render(stroke(key, position=0.5, variation=0)))
    assert np.array_equal(render(varied), render(varied))
    assert not np.array_equal(render(base), render(varied))
    assert not np.array_equal(render(varied), render(varied, 81))
    assert np.flatnonzero(render(base))[0] == np.flatnonzero(render(varied))[0]
    a, b = np.random.default_rng(17), np.random.default_rng(17)
    synthesize(base, a, 4)
    synthesize(varied, b, 4)
    assert a.random() == b.random()


def test_drum_head_couples_to_the_local_snare_only():
    for key in (36, 47):
        n = stroke(key, tension=0.25)
        raw = render(n)

        def coupled(n=n, raw=raw, **options):
            return sympathetic(replace(n, parts=n.parts | {"snare": options}), raw)

        assert np.array_equal(coupled(sympathy=0), raw)
        head = coupled(sympathy=1, wires=0)
        wires = coupled(sympathy=1, wires=32)
        assert np.array_equal(raw[:100], wires[:100])
        assert np.linalg.norm(head - raw) > 0.001
        assert np.linalg.norm(wires - head) > 0.001
        assert np.array_equal(wires, coupled(sympathy=1, wires=32))
    hat = stroke(42, shimmer=1)
    dry = render(hat)
    assert np.array_equal(sympathetic(replace(hat, parts={"snare": {"sympathy": 1}}), dry), dry)


@pytest.mark.parametrize(
    "piece,control,value",
    [
        ("kick", "sympathy", 0.2),
        ("tom_low", "shimmer", 0.4),
        ("ride", "shimmer", 1.1),
        ("snare", "sympathy", float("nan")),
        ("snare", "variation", True),
    ],
)
def test_reject_unsupported_parameters(piece, control, value):
    with pytest.raises(ValueError):
        Note("A", "drums", 0, 1, kit="chrome", parts={piece: {control: value}})


def test_mic_isolation_and_linked_gain():
    original = demo()
    live = replace(
        original,
        notes=tuple(
            replace(
                n,
                close_mic=0.74,
                overhead=0.53,
                room_send=0.8,
                kit="chrome",
                parts={"snare": {"sympathy": 0.9}, "hats": {"variation": 0.7, "shimmer": 1}},
            )
            if n.instrument == "drums"
            else n
            for n in original.notes
        ),
    )
    stems = {}
    solo = mix(live, solo="Kit", stems=stems)[0]
    assert np.array_equal(solo, mix(live, solo="Kit")[0])
    np.testing.assert_allclose(solo, sum(stems.values()), atol=1e-11)
    assert all(np.linalg.norm(x) > 0.001 for x in stems.values())
    assert np.array_equal(mix(original, solo="Keys")[0], mix(live, solo="Keys")[0])
    with pytest.raises(ValueError, match="drums-only"):
        mix(live, solo="Bass", stems={})


def test_overhead_depth_and_pan():
    n = replace(stroke(51, shimmer=1), overhead=1, close_mic=0)
    stems = {}
    x = mix(PerformanceScore("Ride", 1, (n,), room_seconds=0), solo="Kit", stems=stems)[0]
    assert not stems["room"].any() and not stems["close"].any()
    assert np.array_equal(x, stems["overhead"])
    assert np.flatnonzero(x[:, 0])[0] > np.flatnonzero(x[:, 1])[0] > int(RATE * 0.002)
    assert np.linalg.norm(x[:, 1]) > np.linalg.norm(x[:, 0])


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_cli_three_float_wavs_recombine_to_the_audition(tmp_path):
    dest = tmp_path / "listen"
    cmd = [
        "audition",
        "--kit",
        "felt",
        "--start",
        "1.2",
        "--seconds",
        "2",
        "--stems",
        "--output",
        str(dest),
    ]
    assert main([*cmd, "--mode", "mix"]) == 2
    assert main([*cmd, "--overhead", "nan"]) == 2
    assert not dest.exists()
    assert main([*cmd, "--overhead", ".55", "--close-mic", ".7", "--room-send", ".65"]) == 0
    solo, band = json.loads((dest / "audition.json").read_text())
    assert solo["levels"]["room_send"] == 0.65
    assert "stems" not in band and set(solo["stems"]) == {"close", "overhead", "room"}
    channels = [wavfile.read(dest / f)[1] for f in solo["stems"].values()]
    assert all(x.dtype == np.float32 and x.shape == (2 * RATE, 2) for x in channels)
    reference = wavfile.read(dest / solo["file"])[1]
    assert np.max(np.abs(sum(channels) * 32767 - reference)) < 0.51
    assert not list(dest.glob("*.npy"))
