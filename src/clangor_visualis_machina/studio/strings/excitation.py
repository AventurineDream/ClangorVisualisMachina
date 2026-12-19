"""Finite-width contact projected onto the standing waves of one speaking length."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import signal

from .setup import Contact, SpeakingLength


@dataclass(frozen=True, slots=True)
class Stroke:
    """A scheduled contact on a named string, with time in samples."""

    string: str
    start: int
    stop: int
    length: SpeakingLength
    contact: Contact
    velocity: float
    pressure: float
    damp: bool


def _bow(stroke: Stroke, rate: int, rng: np.random.Generator) -> np.ndarray:
    """Prescribe a rounded periodic slip, not a nonlinear rosin friction solve."""
    c = stroke.contact
    t = np.arange(stroke.stop - stroke.start) / rate
    gate = len(t) / rate
    attack = (c.attack_ms or 48) * 0.001
    envelope = np.minimum(1, t / min(attack, gate * 0.45))
    envelope *= np.minimum(1, (gate - t) / min(0.035, gate * 0.3))
    envelope *= 0.86 + 0.22 * np.sin(np.pi * t / gate)
    hz = stroke.length.hz
    # The series r^n/n rounds the slip corner before sampling. Higher pressure
    # sharpens it, but never at the expense of the Nyquist margin.
    rounding = max(16 * hz / rate, 0.15 - 0.12 * stroke.pressure)
    r = np.exp(-rounding)
    phase = 2 * np.pi * hz * t
    force = np.arctan2(r * np.sin(phase), 1 - r * np.cos(phase)) / r
    if c.noise:
        grain = signal.sosfilt(
            signal.butter(2, [450, 6000], "bandpass", fs=rate, output="sos"),
            rng.standard_normal(len(t)),
        )
        force += c.noise * (0.45 + 1.6 * np.exp(-t / 0.04)) * grain
        knots = np.arange(0, gate + 0.037, 0.037)
        envelope *= 1 + c.noise * np.interp(t, knots, rng.uniform(-0.25, 0.25, len(knots)))
    return force * envelope * (0.65 + 0.7 * stroke.pressure) * 64 / rate


def drive(
    stroke: Stroke, modes: np.ndarray, action_mm: float, rate: int, rng: np.random.Generator
) -> tuple[np.ndarray, np.ndarray]:
    """Return spatial energy weights and a scalar drive over the contact interval."""
    c, length = stroke.contact, stroke.length
    width = c.width_mm * 0.001 / length.length_m
    if width > 2 * min(c.position, 1 - c.position):
        raise ValueError(f"{stroke.string}: narrow contact width or move away from the end")
    shape = np.sin(np.pi * modes * c.position) * np.sinc(modes * width / 2)
    shape /= np.sin(np.pi * c.position)
    # In mass-normalized coordinates the same driving force accelerates a heavy
    # string less. Low action limits the available transverse excursion.
    strength = 0.005 * stroke.velocity**1.25 * (0.0006 / (length.kg_per_m * length.length_m)) ** 0.5
    strength /= np.sqrt(1 + (1.3 * stroke.velocity / action_mm) ** 2)
    if c.gesture == "bow":
        return strength * shape, _bow(stroke, rate, rng)
    # A triangular displacement falls as 1/n², or 1/n in energy coordinates.
    # Spread its release over the pick travel instead of stepping the bridge.
    count = min(stroke.stop - stroke.start, round((c.attack_ms or 0.65) * rate / 1000))
    release = np.hanning(count + 2)[1:-1]
    release /= release.sum()
    if c.noise:
        release *= 1 + c.noise * rng.uniform(-0.65, 0.65, count)
    return strength * shape / (modes * np.sqrt(1 + length.inharmonicity * modes**2)), release
