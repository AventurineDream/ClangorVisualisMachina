"""Drawn modulations and offline, parallel three-band saturation for Studio."""

from __future__ import annotations

import numpy as np
from scipy import signal
from scipy.interpolate import PchipInterpolator

DRIVES = ("low_drive", "mid_drive", "high_drive")


def validate_points(name: str, points: list) -> None:
    """Require an ordered list spanning the note or a closed period."""
    if not isinstance(points, list) or not 2 <= len(points) <= 32:
        raise ValueError(f"synth.{name} needs 2 to 32 [time, value] points")
    previous = -1
    for point in points:
        if (
            not isinstance(point, list)
            or len(point) != 2
            or any(type(v) not in (int, float) for v in point)
            or not previous + 1e-6 <= point[0] <= 1
            or not -1 <= point[1] <= 1
        ):
            raise ValueError(
                f"synth.{name} needs times increasing by at least 0.000001 and values in [-1, 1]"
            )
        previous = point[0]
    if points[0][0] != 0 or previous != 1:
        raise ValueError(f"synth.{name} must start at time 0 and end at 1")
    if name == "loop" and points[0][1] != points[-1][1]:
        raise ValueError("synth.loop must end at its starting value")


def draw(points, phase, repeat=False):
    """Interpolate without overshooting. Borrow adjacent points across a loop seam."""
    times, values = np.asarray(points, dtype=float).T
    if repeat:
        phase = phase % 1
        times = np.r_[times[-2] - 1, times, 1 + times[1]]
        values = np.r_[values[-2], values, values[1]]
    return PchipInterpolator(times, values)(phase)


def saturate(x, rate, low, high, amounts):
    """Add only nonlinear differences to the dry signal, with no crossover delay."""

    def filter_band(samples, split, kind):
        return signal.sosfiltfilt(
            signal.butter(2, split, btype=kind, fs=rate, output="sos"), samples
        )

    bottom = filter_band(x, low, "lowpass")
    top = filter_band(x, high, "highpass")
    result = x.copy()
    for band, amount, trim, edge in zip(
        (bottom, x - bottom - top, top), amounts, (1.0, 0.67, 0.36), (0, low, high), strict=True
    ):
        if not np.any(amount):
            continue
        # Scale saturation by band so quieter high partials still have useful travel.
        driven = trim * np.tanh((1 + 12 * amount) * band / trim)
        delta = amount * (driven - band)
        if edge:
            # Keep new difference tones from masking the undriven bass.
            delta = filter_band(delta, edge, "highpass")
        result += delta
    return result
