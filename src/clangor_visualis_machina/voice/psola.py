"""Time-domain pitch-synchronous overlap-add (TD-PSOLA): new pitch and length, same voice.

Each grain is two periods of the recording around a pitch mark, Hann-windowed. Laying grains at a
new spacing changes the pitch while the grain shapes keep the vowel's formants; reusing or skipping
grains changes the length. Resampling each grain before laying it moves the formants (a smaller or
larger-sounding singer) without changing the pitch. Unvoiced grains are laid at their own spacing,
so consonant noise is stretched but never pitched.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np

from ..studio.instruments import RATE
from .bank import Sample

MAX_STRETCH = 2.0
"""Beyond this, the stretchable part plays back and forth at its own speed instead of slowing."""
DRIFT_LIMIT = 2 ** (1 / 12)
"""The singer's own pitch drift is kept, up to a semitone either way."""


def time_map(output: np.ndarray, fixed: float, length: float) -> np.ndarray:
    """Map output seconds to sample seconds: the fixed part 1:1, the rest stretched or looped.

    Args:
        output: Output times from the sample's start, in seconds.
        fixed: Seconds at the start that keep their own speed (the consonant).
        length: The sample's length in seconds.
    """
    available = max(length - fixed, 1e-3)
    needed = max(float(output[-1]) - fixed, 1e-3) if len(output) else 1e-3
    tail = np.maximum(output - fixed, 0)
    if needed <= MAX_STRETCH * available:
        mapped = fixed + tail * min(1.0, available / needed)
    else:
        phase = np.mod(tail / available, 2.0)
        mapped = fixed + np.where(phase <= 1, phase, 2 - phase) * available
    return np.where(output < fixed, output, np.minimum(mapped, length))


def resynthesize(
    sample: Sample,
    seconds: float,
    pitch: Callable[[np.ndarray], np.ndarray],
    fixed: float | None = None,
    formant: float = 0.0,
) -> np.ndarray:
    """Render a sample at a new pitch and length.

    Args:
        sample: The labelled, analysed sample.
        seconds: Output length.
        pitch: Target pitch in hertz for output times in seconds from the sample's start.
        fixed: Seconds that keep their own speed; defaults to the sample's consonant region.
        formant: Formant shift in semitones; positive sounds smaller and brighter.

    Returns:
        Mono audio of ``round(seconds * RATE)`` samples.
    """
    total = max(1, round(seconds * RATE))
    output = np.zeros(total + RATE // 10)
    marks = sample.marks
    if not len(marks.positions):
        return output[:total]
    fixed = sample.consonant if fixed is None else fixed
    reference = marks.median_f0
    ratio = 2 ** (formant / 12)
    position = 0.0
    while position < total:
        t_out = position / RATE
        t_in = float(time_map(np.array([t_out]), fixed, sample.length)[0])
        index = int(np.argmin(np.abs(marks.positions - t_in * RATE)))
        centre = int(marks.positions[index])
        period_in = int(marks.periods[index])
        if marks.voiced[index]:
            target = float(pitch(np.array([t_out]))[0])
            if reference > 0 and marks.f0[index] > 0:
                drift = float(np.clip(marks.f0[index] / reference, 1 / DRIFT_LIMIT, DRIFT_LIMIT))
                target *= drift
            hop = RATE / max(target, 20.0)
        else:
            hop = float(period_in)
        start, stop = centre - period_in, centre + period_in
        grain = np.zeros(stop - start)
        lo, hi = max(0, start), min(len(sample.audio), stop)
        if hi > lo:
            grain[lo - start : hi - start] = sample.audio[lo:hi]
        grain *= np.hanning(len(grain))
        if marks.voiced[index] and ratio != 1.0:
            length = max(4, round(len(grain) / ratio))
            grain = np.interp(np.linspace(0, len(grain) - 1, length), np.arange(len(grain)), grain)
        if marks.voiced[index]:
            grain *= min(1.0, hop / period_in) ** 0.5
        place = round(position) - len(grain) // 2
        lo, hi = max(0, place), min(len(output), place + len(grain))
        if hi > lo:
            output[lo:hi] += grain[lo - place : hi - place]
        position += max(hop, 8.0)
    return output[:total]
