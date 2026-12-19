"""Damped stiff-string modes sharing a passive bridge and a dry radiating body."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from itertools import pairwise

import numpy as np
from scipy import signal

from .excitation import Stroke, drive
from .setup import Setup, SpeakingLength

_MAX_MODES = 80
_BOW_DRAG = 28


def _modes(length: SpeakingLength, setup: Setup, rate: int) -> tuple[np.ndarray, ...]:
    n = np.arange(1, _MAX_MODES + 1, dtype=float)
    b = length.inharmonicity
    hz = n * length.hz * np.sqrt((1 + b * n**2) / (1 + b))
    hz *= 2 ** (setup.tuning_cents / 1200)
    cutoff = min(14000, 0.41 * rate)
    count = np.searchsorted(hz, cutoff)
    n, hz = n[:count], hz[:count]
    # End losses accumulate per round trip; bending and material losses rise
    # with frequency. Values are amplitude decay rates in inverse seconds.
    ends = setup.end_loss(length.stopped) * length.hz / 150
    loss = ends + length.loss * (1.05 + 0.0015 * hz + 0.0000014 * hz**2 + 0.03 * b * n**2 * hz)
    poles = np.exp((2j * np.pi * hz - loss) / rate)
    # Force at the saddle per unit of mass-normalized modal displacement.
    bridge = np.sqrt(2 * length.tension_n / length.length_m / (1 + b * n**2))
    bridge *= np.minimum(1, (cutoff - hz) / (0.15 * cutoff))
    return n, poles, bridge


def body_response(force: np.ndarray, rate: int) -> np.ndarray:
    """Radiate the bridge force through a small generic wooden test body."""
    # Broad air, plate and bridge bands; not measurements of a particular instrument.
    out = 0.38 * force
    for hz, quality, level in (
        (112, 6, 0.65),
        (211, 5, 0.8),
        (390, 4, 0.62),
        (970, 3, 0.42),
        (2450, 2, 0.55),
    ):
        b, a = signal.iirpeak(hz, quality, fs=rate)
        out += level * signal.lfilter(b, a, force)
    return signal.sosfilt(
        signal.butter(2, [32, min(6800, 0.38 * rate)], "bandpass", fs=rate, output="sos"), out
    )


@dataclass(slots=True)
class _Drive:
    target: np.ndarray
    weights: np.ndarray
    samples: np.ndarray
    start: int


def bridge_force(
    setup: Setup, strokes: list[Stroke], frames: int, rate: int, seed: int
) -> np.ndarray:
    """Evolve one energy-normalized bank; only contacts can add energy."""
    starts = defaultdict(dict)
    ends = defaultdict(list)
    touches = defaultdict(list)
    previous = {}
    for stroke in sorted(strokes, key=lambda s: s.start):
        name = stroke.string
        last = previous.get(name)
        if last is not None:
            if last.stop > stroke.start:
                raise ValueError(f"{name}: overlapping gestures; shorten the gate or change string")
            if last.length != stroke.length:
                # Set the finger down just before changing length. Do not cut off
                # the body or other strings when changing this string's boundary.
                touches[max(last.start + 1, stroke.start - round(0.018 * rate))].append(name)
        if stroke.damp:
            touches[stroke.stop].append(name)
        starts[stroke.start][name] = stroke
        ends[stroke.stop].append(stroke)
        previous[name] = stroke

    # One slice per string. On stopping, fewer modes fit below Nyquist.
    size = len(setup.strings) * _MAX_MODES
    state = np.zeros(size, complex)
    poles = np.zeros_like(state)
    bridge = np.zeros(size)
    scratch = np.empty(size)
    slots = {}
    lengths = {}
    rngs = {}
    for i, string in enumerate(setup.strings):
        name = string.name
        slots[name] = slice(i * _MAX_MODES, (i + 1) * _MAX_MODES)
        lengths[name] = string.at(string.tuning_midi)
        rngs[name] = np.random.default_rng([seed, *name.encode()])
        starts[0].setdefault(name, None)

    active = {}
    output = np.zeros(frames)
    boundaries = sorted({0, frames, *starts, *touches, *ends})
    displacement = state.imag
    for first, end in pairwise(boundaries):
        for stroke in ends[first]:
            del active[stroke.string]
            if stroke.contact.gesture == "bow":
                poles[slots[stroke.string]] *= np.exp(_BOW_DRAG / rate)
        for name in touches[first]:
            poles[slots[name]] *= np.exp(-380 / rate)
        for name, stroke in starts[first].items():
            slot = slots[name]
            if stroke and lengths[name] != stroke.length:
                lengths[name] = stroke.length
                state[slot] = 0
            modes, rotation, weights = _modes(lengths[name], setup, rate)
            used = slice(slot.start, slot.start + len(modes))
            poles[slot] = bridge[slot] = 0
            poles[used], bridge[used] = rotation, weights
            if stroke:
                spatial, samples = drive(stroke, modes, setup.action_mm, rate, rngs[name])
                target = displacement if stroke.contact.gesture == "pluck" else state.real
                active[name] = _Drive(target[used], spatial, samples, first)
                if stroke.contact.gesture == "bow":
                    poles[used] *= np.exp(-_BOW_DRAG / rate)
        # Apply exp(-g bbᵀ / rate) as a rank-one update. Its single non-unit
        # eigenvalue lies in (0,1], including at maximum coupling and polyphony.
        norm = bridge @ bridge
        load = bridge * (-np.expm1(-0.012 * setup.coupling * norm / rate) / norm)
        for i in range(first, end):
            state *= poles
            for contact in active.values():
                k = i - contact.start
                if k < len(contact.samples):
                    work = scratch[: len(contact.weights)]
                    np.multiply(contact.weights, contact.samples[k], out=work)
                    contact.target += work
            output[i] = bridge @ displacement
            np.multiply(load, output[i], out=scratch)
            displacement -= scratch
    return output
