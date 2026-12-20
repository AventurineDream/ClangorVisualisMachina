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
