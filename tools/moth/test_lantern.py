"""Regression checks for the standalone flight and note scales."""

import tomllib
from pathlib import Path

import numpy as np
import pytest
from lantern import RATE, check, performance


def score():
    """Load the editable study from this worktree."""
    return tomllib.loads(Path(__file__).with_name("flight.toml").read_text())


def test_flight():
    """Listen from both ears with a stable seed, crossing and full landing tail."""
    a, log = performance(score())
    np.testing.assert_array_equal(a, performance(score())[0])
    assert np.max(abs(a)) <= 0.751 and not a[-1].any()
    assert np.isfinite(a).all()
    assert np.std(a[RATE : 3 * RATE, 0]) > np.std(a[RATE : 3 * RATE, 1])
    assert np.std(a[6 * RATE : 8 * RATE, 0]) < np.std(a[6 * RATE : 8 * RATE, 1])
    trace = np.asarray(log["trace"])
    np.testing.assert_allclose(trace[:, 2], 8 * trace[:, 1], atol=0.00001)
    assert np.max(abs(a[-RATE // 3 :])) < 1e-6


@pytest.mark.parametrize("mode", ["body", "flight", "song"])
def test_constant_wing_frequency(mode):
    """Check the assigned spectrum and headroom at maximum wing speed."""
    event = dict(
        duration=1,
        tempo=60,
        seed=8,
        flight=[[0, 0, 0.8, 1, 52, 1], [1, 0, 0.8, 1, 52, 1]],
        notes=[[0, 1, 84, 1]],
    )
    a, _ = performance(event, mode)
    power = abs(np.fft.rfft(a[:, 0] * np.hanning(RATE))) ** 2
    peak = {"body": 104, "flight": 832, "song": 1046.5}[mode]
    assert abs(np.argmax(power) - peak) < 2
    assert power[18000:].sum() < 1e-6 * power.sum()


def test_flight_bounds():
    """Reject impossible jumps and ambiguous simultaneous note requests."""
    for value in [
        dict(duration=0),
        dict(flight=[[0, -6, 0, 1, 15, 1], [1, 6, 0, 1, 15, 1]], duration=1),
        dict(notes=[[0, 1, 65, 1], [0.5, 1, 62, 1]]),
        dict(seed=True),
    ]:
        with pytest.raises(ValueError):
            check(score() | value)


def test_decimal_beat_boundaries():
    """Touching beats such as 1.66 + 0.34 can differ by one floating-point step."""
    check(score() | dict(notes=[[1, 0.66, 60, 0.5], [1.66, 0.34, 62, 0.5]]))
    with pytest.raises(ValueError):
        check(score() | dict(notes=[[1, 0.66, 60, 0.5], [1.659, 0.34, 62, 0.5]]))


def hover(**kwargs):
    """Keep distance and wing speed fixed so the song controls can be heard alone."""
    return (
        dict(
            duration=1,
            tempo=60,
            seed=4,
            flight=[[0, 0, 0.8, 1, 30, 0.7], [1, 0, 0.8, 1, 30, 0.7]],
            notes=[[0, 0.5, 69, 0.7], [0.5, 0.5, 81, 0.8]],
        )
        | kwargs
    )


def test_join():
    """Keep the wing motion, bridge the silence and pass through the octave midpoint."""
    a, la = performance(hover(), "song")
    b, lb = performance(hover(joins=[[0.5, 0.2]]), "song")
    boundary = slice(round(0.5 * RATE), round(0.507 * RATE))
    assert b[boundary].std() > 3 * a[boundary].std()
    assert np.asarray(lb["trace"])[180, 2] == pytest.approx(440 * 2**0.5, rel=0.004)
    for column in (0, 1, 3, 4, 5, 6):
        np.testing.assert_array_equal(
            np.asarray(la["trace"])[:, column], np.asarray(lb["trace"])[:, column]
        )


@pytest.mark.parametrize("mode", ["body", "flight", "song"])
def test_neutral(mode):
    """Centered gestures are a null edit. Song gestures leave the other scales alone."""
    data = hover()
    plain = performance(data, mode)[0]
    v = 0.5 if mode == "song" else 1
    data["play"] = {key: [[0.2, v], [0.6, v]] for key in ("glow", "bend", "pulse")}
    if mode != "song":
        data["joins"] = [[0.5, 0.1]]
    np.testing.assert_array_equal(plain, performance(data, mode)[0])


def test_sustain():
    """Check the pitch endpoints, harmonic balance and sidebands of a single note."""

    def take(key, value):
        data = hover(notes=[[0, 1, 69, 1]], play={key: [[0.1, value], [0.9, value]]})
        audio, log = performance(data, "song")
        return abs(np.fft.rfft(audio[:, 0] * np.hanning(RATE))), np.array(log["trace"])[:, 2]

    assert take("bend", 1)[1][0] == pytest.approx(440 * 2 ** (2 / 12), rel=0.001)
    assert take("bend", 0)[1][-1] == pytest.approx(440 * 2 ** (-2 / 12), rel=0.004)
    dark, base = take("glow", 0)
    bright, other = take("glow", 1)
    np.testing.assert_array_equal(base, other)
    assert bright[880] / bright[440] > 5 * dark[880] / dark[440]
    assert take("pulse", 1)[0][470] > 8 * take("pulse", 0)[0][470]


@pytest.mark.parametrize(
    "change",
    [
        dict(play={"speed": []}),
        dict(play={"bend": [[0, 0], [0, 1]]}),
        dict(play={"pulse": [[0, 0], [1, True]]}),
        dict(play={"glow": [[0, 0], [1, 1.1]]}),
        dict(play={"bend": [[0, 0], [1.1, 1]]}),
        dict(joins=[[0, 0.1]]),
        dict(joins=[[0.5, 0.1], [0.5, 0.1]]),
        dict(joins=[[0.5, 0.38]]),
        dict(joins=[[0.5, 0.1]], notes=[[0, 0.4, 69, 0.8], [0.5, 0.5, 72, 1]]),
        dict(joins=[[0.5, 0.1]], notes=[[0, 0.5, 69, 0.8], [0.5, 0.08, 72, 1]]),
    ],
)
def test_reject_bad_gestures(change):
    """Do not slide across a rest or silently ignore bad score edits."""
    with pytest.raises(ValueError):
        check(hover(**change))


@pytest.mark.parametrize("name", ["lantern-waltz", "answer"])
def test_waltz(name):
    """Both sides of the duet stay playable."""
    check(tomllib.loads(Path(__file__).with_name(name + ".toml").read_text()))
