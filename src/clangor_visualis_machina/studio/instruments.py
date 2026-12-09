"""Procedural instruments and performance expression for the Studio."""

from __future__ import annotations

import numpy as np
from scipy import signal

from .score import Note

RATE = 44_100
TAU = 2 * np.pi

# Frequency ratios and levels capture the different bore, bar and tine resonances.
MODES = {
    "piano": ((1, 2.003, 3.012, 4.032, 5.065, 6.11), (1, 0.57, 0.3, 0.24, 0.12, 0.09)),
    "piano-memory": ((1, 2.003, 3.012, 4.032), (1, 0.16, 0.11, 0.06)),
    "tine-keys": ((1, 2, 4, 7.08, 9), (1, 0.19, 0.23, 0.33, 0.07)),
    "harp": ((1, 2, 3, 4.002, 5.004), (1, 0.62, 0.19, 0.14, 0.08)),
    "marimba": ((1, 3.98, 9.08, 15.9), (1, 0.47, 0.19, 0.09)),
    "vibraphone": ((1, 4, 9.1, 14.4), (1, 0.15, 0.27, 0.07)),
    "theremin": ((1, 2, 3, 5), (1, 0.08, 0.19, 0.05)),
    "violin": ((1, 2, 3, 4, 5, 6, 7, 8), (1, 0.76, 0.68, 0.32, 0.48, 0.30, 0.24, 0.16)),
    "tenor-sax": ((1, 2, 3, 4, 5, 6), (1, 0.86, 0.43, 0.37, 0.26, 0.21)),
    "baritone-sax": ((1, 2, 3, 4, 5, 6), (1, 0.38, 0.73, 0.13, 0.44, 0.16)),
    "clarinet": ((1, 2, 3, 4, 5, 7), (1, 0.045, 0.72, 0.065, 0.31, 0.19)),
    "bass-clarinet": ((1, 2, 3, 4, 5, 7, 9), (1, 0.065, 0.51, 0.035, 0.36, 0.20, 0.11)),
    "flute": ((1, 2, 3, 4, 5), (1, 0.32, 0.085, 0.026, 0.012)),
    "electric-bass": ((1, 2, 3, 4, 5), (1, 0.58, 0.36, 0.19, 0.07)),
    "upright-bass": ((1, 2.002, 3.008, 4.019, 5.036), (1, 0.44, 0.24, 0.16, 0.07)),
    "sub-bass": ((1, 2, 3, 4, 5), (1, 0.15, 0.18, 0.08, 0.07)),
    "fuzz-guitar": ((1, 2, 3, 4, 5, 6, 7), (1, 0.59, 0.33, 0.22, 0.12, 0.08, 0.07)),
    "clean-guitar": ((1, 2.001, 3.004, 4.009, 5.016, 6.026), (1, 0.48, 0.19, 0.13, 0.06, 0.025)),
}
SUSTAINED = frozenset(
    {
        "violin",
        "theremin",
        "tenor-sax",
        "baritone-sax",
        "clarinet",
        "bass-clarinet",
        "flute",
        "sub-bass",
    }
)


def _filtered_noise(noise: np.ndarray, band: tuple[float, float]) -> np.ndarray:
    return signal.sosfilt(signal.butter(2, band, "bandpass", fs=RATE, output="sos"), noise)


def _percussion(note: Note, t: np.ndarray, noise: np.ndarray) -> np.ndarray:
    """Separate membrane, wire and metallic resonances with velocity-dependent decay."""
    midi = round(note.midi)
    if midi in {35, 36}:
        phase = TAU * (48 * t + 1.3 * (1 - np.exp(-55 * t)))
        return np.sin(phase) * np.exp(-12 * t) + 0.12 * noise * np.exp(-125 * t)
    if midi in {38, 40}:
        membrane = np.sin(TAU * 180 * t) + 0.4 * np.sin(TAU * 319 * t)
        return 0.46 * membrane * np.exp(-32 * t) + noise * np.exp(-19 * t)
    if midi in {42, 44, 46, 49, 51}:
        return _filtered_noise(noise, (4300, 14000)) * np.exp(
            -(7 if midi in {46, 49, 51} else 42) * t
        )
    if midi in {62, 63, 64, 65, 66}:
        # Conga membranes and timbale shells remain available without prescribing a clave.
        timbale = midi in {65, 66}
        fundamental = {62: 240, 63: 190, 64: 155, 65: 290, 66: 220}[midi]
        ratios = (1, 1.59, 2.14) if timbale else (1, 1.50, 2.03)
        decay = 19 if timbale or midi == 62 else 11
        membrane = sum(
            level * np.sin(TAU * fundamental * ratio * t) * np.exp(-decay * ratio * t)
            for ratio, level in zip(ratios, (0.8, 0.31, 0.18), strict=True)
        )
        return membrane + (0.18 if timbale else 0.08) * noise * np.exp(-110 * t)
    frequency = 130 + (midi % 12) * 23
    return (0.8 * np.sin(TAU * frequency * t) + 0.35 * noise) * np.exp(-27 * t)


def synthesize(note: Note, rng: np.random.Generator, phrase_seconds: float) -> np.ndarray:
    """Generate a band-limited mono voice with a declicked release."""
    gate = note.gate
    tail = 0.45 if note.pedal or note.instrument in {"vibraphone", "piano-memory"} else 0.08
    t = np.arange(round((gate + tail) * RATE)) / RATE
    progress = np.minimum(t / gate, 1)
    noise = rng.standard_normal(len(t))
    if note.instrument in {"drums", "percussion"}:
        sample = _percussion(note, t, noise)
    elif note.instrument in {"rain", "room-air"}:
        rain = note.instrument == "rain"
        sample = _filtered_noise(noise, (460, 9200) if rain else (45, 430))
        sample *= (1 + 0.31 * np.sin(TAU * 0.7 * (t + note.onset))) * (0.20 if rain else 0.35)
    else:
        sample = _pitched(note, t, progress, noise, phrase_seconds)
    attack = 0.04 if note.instrument in SUSTAINED or note.instrument == "piano-memory" else 0.003
    envelope = np.minimum(t / attack, 1) * np.clip((gate + tail - t) / tail, 0, 1) ** 2
    accent = {"ghost": 0.34, "muted": 0.65}.get(note.articulation, 1)
    return 0.32 * accent * note.velocity**1.25 * envelope * sample


def _pitched(
    note: Note, t: np.ndarray, progress: np.ndarray, noise: np.ndarray, phrase_seconds: float
) -> np.ndarray:
    instrument = note.instrument
    vibrato = note.vibrato_depth * np.clip((t - note.vibrato_delay) * 4, 0, 1)
    pitch = note.sounding_midi + vibrato * np.sin(TAU * note.vibrato_rate * t)
    if note.glide_from is not None or note.articulation == "slide":
        origin = note.glide_from if note.glide_from is not None else note.midi - 2
        pitch += (origin - note.midi) * np.clip(1 - t / note.glide_seconds, 0, 1) ** 2
    frequency = 440 * np.exp2((pitch - 69) / 12)
    phase = TAU * np.cumsum(frequency) / RATE
    drift = 0.12 * np.sin(TAU * (note.onset + t) / phrase_seconds)
    pressure = note.pressure * (0.68 + 0.52 * np.sin(np.pi * progress))
    brightness = np.clip(note.brightness + drift + 0.25 * note.velocity, 0, 1)
    ratios, levels = MODES[instrument]
    result = np.zeros_like(t)
    damping = {
        "vibraphone": 0.6,
        "harp": 2.6,
        "marimba": 2.3,
        "piano-memory": 0.85,
        "clean-guitar": 2.8,
        "upright-bass": 3.4,
    }
    for ratio, level in zip(ratios, levels, strict=True):
        cutoff = np.clip((RATE * 0.47 - frequency * ratio) / 1200, 0, 1)
        partial = np.sin(ratio * phase)
        if instrument in {"piano", "piano-memory"}:
            partial = 0.6 * partial + 0.4 * np.sin(ratio * phase + TAU * (0.42 * ratio) * t)
        if instrument not in SUSTAINED:
            partial *= np.exp(-damping.get(instrument, 1.65) * ratio**0.43 * t)
        bite_to = note.bite if note.bite_to is None else note.bite_to
        bite = note.bite + (bite_to - note.bite) * progress
        weight = 1 if ratio == 1 else (0.4 + brightness + 0.5 * bite) * ratio ** (-0.3)
        result += level * weight * partial * cutoff
    if instrument in SUSTAINED:
        breath = _filtered_noise(noise, (760, 6200))
        result = result * (0.62 + pressure) + 0.13 * pressure * breath
    if instrument == "bass-clarinet":
        # The long bore favors a darker chalumeau register and a soft reed onset.
        result = signal.sosfilt(
            signal.butter(2, 2300 + 1900 * note.brightness, fs=RATE, output="sos"), result
        )
        result *= 1 - 0.17 * np.exp(-18 * t)
    if instrument in {"clean-guitar", "upright-bass"}:
        pick = _filtered_noise(noise, (900, 5200)) * np.exp(-150 * t)
        result += (0.055 if instrument == "clean-guitar" else 0.11) * pick
        if instrument == "upright-bass":
            # Short fixed body resonances add wood without sustaining another pitched part.
            result += 0.11 * np.sin(TAU * 96 * t) * np.exp(-24 * t)
            result += 0.06 * np.sin(TAU * 183 * t) * np.exp(-34 * t)
        else:
            result = signal.sosfilt(
                signal.butter(2, 2200 + 2200 * note.brightness, fs=RATE, output="sos"), result
            )
    if instrument in {"piano", "tine-keys", "marimba", "harp"}:
        result += 0.16 * noise * np.exp(-190 * t)
    if instrument == "fuzz-guitar":
        cabinet = signal.firwin(65, (125, 4400), pass_zero=False, fs=RATE)
        result = signal.lfilter(cabinet, [1], np.tanh(3.2 * result))
    if instrument == "vibraphone":
        result *= 0.84 + 0.16 * np.sin(TAU * 5.1 * t)
    return result
