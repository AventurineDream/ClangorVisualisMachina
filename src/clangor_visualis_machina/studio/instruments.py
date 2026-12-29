"""Procedural instruments and performance expression for the Studio."""

from __future__ import annotations

import numpy as np
from scipy import signal

from . import additive, clarinet, sax, subtractive, vector
from .drums import RATE, perform
from .score import Note
from .wavetable import voice as wavetable_voice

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
    # A tight head and steel strings keep the banjo's upper partials almost as loud as its root.
    "banjo": ((1, 2, 3, 4, 5, 6, 7, 8), (1, 0.82, 0.66, 0.52, 0.4, 0.3, 0.21, 0.14)),
    "acoustic-guitar": (
        (1, 2.001, 3.003, 4.006, 5.01, 6.015, 7.02),
        (1, 0.62, 0.42, 0.3, 0.18, 0.12, 0.07),
    ),
}
# Unpitched hand percussion: MIDI numbers select a stroke rather than a pitch.
HAND_PERCUSSION = frozenset({"washboard", "cajon", "brush-snare"})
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


def _kit(note: Note, t: np.ndarray, noise: np.ndarray) -> np.ndarray:
    """Strike a damped felt kit or a brighter chrome kit with the same noise draw."""
    key = round(note.midi)
    chrome = note.kit == "chrome"
    force = note.velocity
    # A harder stroke excites the rim and high partials. Use the existing excitation
    # to vary tuning slightly without shifting the random stream for later players.
    edge = 0.5 * note.brightness + 0.32 * force + 0.18 * note.bite
    pitch = (1.06 if chrome else 0.94) * (1 + 0.008 * np.tanh(noise[0]))
    damp = (0.8 if chrome else 1.2) * (0.63 + 0.74 * note.pressure)
    if note.articulation == "muted":
        damp *= 2
    if key in {42, 44, 46, 49, 51, 53, 57, 59}:
        # Inharmonic modes under two bands of stick and wash noise.
        ride = key in {51, 53, 59}
        crash = key in {49, 57}
        decay = {42: 47, 44: 68, 46: 8}.get(key, 3.2 if crash else 4.5) * damp
        base = (610 if ride else 830 if crash else 1430) * pitch
        ring = sum(
            np.sin(TAU * base * ratio * t) * np.exp(-decay * ratio**0.4 * t)
            for ratio in (1, 1.49, 2.37, 3.81, 5.03, 6.42, 8.71)
        )
        wash = _filtered_noise(
            noise, (2000 if crash else 3700, 7400 + (10500 if chrome else 5700) * edge)
        )
        tick = _filtered_noise(noise, (1800, 6800)) * np.exp(-145 * t)
        bell = 0.24 * np.sin(TAU * 1510 * pitch * t) * np.exp(-7 * damp * t)
        return (
            (0.05 if ride else (0.048 if chrome else 0.019)) * ring
            + (0.42 if crash else 0.2 + 0.14 * edge) * wash * np.exp(-decay * t)
            + (0.15 + note.bite * 0.45) * tick
            + (bell if key == 53 else 0)
        )
    if key == 37:
        return (
            0.57 * np.sin(TAU * 489 * pitch * t) * np.exp(-60 * damp * t)
            + 0.35 * np.sin(TAU * 1590 * pitch * t) * np.exp(-120 * damp * t)
            + edge * noise * np.exp(-240 * t)
        )
    if key in {38, 40}:
        phase = TAU * ((207 if key == 40 else 177) * pitch * t + force * (1 - np.exp(-72 * t)))
        head = np.sin(phase) + 0.39 * np.sin(1.58 * phase) + edge * 0.4 * np.sin(2.14 * phase)
        wires = _filtered_noise(noise, (800, 3200 + edge * (11500 if chrome else 6800)))
        snap = _filtered_noise(noise, (2000, 11200))
        return (
            (0.76 if chrome else 0.9) * head * np.exp(-23 * damp * t)
            + (0.24 + edge * (0.8 if chrome else 0.56)) * wires * np.exp(-26 * damp * t)
            + (0.24 + note.bite) * snap * np.exp(-146 * t)
        )
    shells = {35: 44, 36: 52, 41: 74, 43: 92, 45: 114, 47: 130, 48: 155, 50: 185}
    if key in shells:
        kick = key in {35, 36}
        bend = (1.25 if kick else 0.68) * (0.52 + force)
        phase = TAU * (shells[key] * pitch * t + bend * (1 - np.exp(-49 * t)))
        decay = (11 if kick else 9) * damp
        body = np.sin(phase) + (0.18 + edge * 0.22) * np.sin((2 if kick else 1.56) * phase)
        beater = _filtered_noise(noise, (750, 2400 + edge * 6000))
        return np.tanh(body * (1.4 + note.bite)) * np.exp(-decay * t) + (
            0.09 + (0.52 if chrome else 0.18) * edge + 0.24 * note.bite
        ) * beater * np.exp(-165 * t)
    return _percussion(note, t, noise)


def _hand(note: Note, t: np.ndarray, noise: np.ndarray) -> np.ndarray:
    """Model thimbles on a washboard, a wired cajon box, and a brushed snare.

    Washboard strokes: 69 tap, 73 short scrape, 74 long scrape, 56 cup bell.
    Cajon strokes: 36 bass, 38 slap, 37 fingertip. Brush snare strokes: 38 tap,
    40 accent, 37 rim click, 39 sweep held for the note's gate.
    """
    midi = round(note.midi)
    gate = max(note.gate, 0.01)
    if note.instrument == "washboard":
        if midi == 56:
            return sum(
                level * np.sin(TAU * 1180 * ratio * t) * np.exp(-(9 + 4 * ratio) * t)
                for ratio, level in ((1, 0.7), (1.48, 0.38), (2.05, 0.2))
            )
        click = _filtered_noise(noise, (2500, 12000))
        if midi in {73, 74}:
            # Thimbles cross the ridges at a steady rate; each ridge is a tiny click.
            rate = 84 + (18 if midi == 74 else 6) * np.clip(t / gate, 0, 1)
            phase = np.remainder(np.cumsum(rate) / RATE, 1)
            pulses = np.exp(-phase * 7)
            shape = np.sin(np.pi * np.clip(t / gate, 0, 1)) ** 0.6
            return 1.5 * click * pulses * shape
        ring = sum(
            level * np.sin(TAU * frequency * t)
            for frequency, level in ((3150, 0.22), (4720, 0.14), (6930, 0.08))
        )
        return 1.9 * click * np.exp(-260 * t) + 1.6 * ring * np.exp(-70 * t)
    if note.instrument == "cajon":
        if midi == 36:
            frequency = 78 + 40 * np.exp(-60 * t)
            body = np.sin(TAU * np.cumsum(frequency) / RATE) * np.exp(-13 * t)
            return 1.15 * body + 0.35 * np.sin(TAU * 155 * t) * np.exp(-30 * t)
        wires = _filtered_noise(noise, (1800, 7500))
        if midi == 38:
            tone = 0.6 * np.sin(TAU * 290 * t) * np.exp(-34 * t)
            tone += 0.35 * np.sin(TAU * 520 * t) * np.exp(-50 * t)
            return tone + 0.8 * wires * np.exp(-18 * t)
        tip = _filtered_noise(noise, (900, 5200)) * np.exp(-55 * t)
        return 0.5 * tip + 0.3 * np.sin(TAU * 260 * t) * np.exp(-45 * t)
    bristles = _filtered_noise(noise, (1200, 9000))
    if midi == 39:
        # A sweep circles the head twice per gate; its level never jumps.
        circle = 0.62 + 0.38 * np.sin(TAU * 2 * t / gate) ** 2
        return 0.42 * bristles * circle * np.sin(np.pi * np.clip(t / gate, 0, 1)) ** 0.8
    if midi == 37:
        return 0.7 * np.sin(TAU * 1650 * t) * np.exp(-90 * t) + 0.3 * bristles * np.exp(-120 * t)
    body = 0.5 if midi == 40 else 0.25
    shell = np.sin(TAU * 190 * t) + 0.4 * np.sin(TAU * 330 * t)
    decay = 20 if midi == 40 else 26
    return bristles * np.exp(-decay * t) + body * shell * np.exp(-38 * t)


def _tail(note: Note) -> float:
    return 0.45 if note.pedal or note.instrument in {"vibraphone", "piano-memory"} else 0.08


def noise_frames(note: Note) -> int:
    """Size the shared noise draw even when a solo skips this voice."""
    if note.instrument == "grand-piano":
        return 0
    tail = _tail(note)
    return round((note.gate + tail) * RATE)


def synthesize(
    note: Note, rng: np.random.Generator, phrase_seconds: float, *, tempo: float = 120
) -> np.ndarray:
    """Render a declicked voice, optionally stereo for spatial synth patches."""
    noise = rng.standard_normal(noise_frames(note))
    from .winds import NEW

    if note.instrument == "grand-piano":
        from dataclasses import replace

        from .grand import render

        return render([replace(note, time=0, microtiming=0)], [], note.gate + 1, RATE)
    if note.instrument in NEW:
        from .winds.session import single

        return single(note, tempo)
    if note.instrument == "wavetable":
        return wavetable_voice(note, RATE, tempo)
    if note.instrument == "blackthorn":
        return clarinet.voice(note, RATE)
    if note.instrument == "sax":
        return sax.voice(note, RATE)
    if note.instrument == "additive":
        return additive.voice(note, RATE)
    if note.instrument == "vector":
        return vector.voice(note, RATE)
    if note.instrument == "subtractive":
        return subtractive.voice(note, RATE, tempo)
    gate = note.gate
    tail = _tail(note)
    t = np.arange(len(noise)) / RATE
    if note.part or note.uses_technique:
        # Consume exactly the legacy draw so retuning never re-rolls the band.
        sample = perform(note, int(noise.view(np.uint64)[0]))
        accent = {"ghost": 0.34, "muted": 0.65}.get(note.articulation, 1)
        return 0.32 * accent * note.velocity**1.25 * sample
    if note.kit != "studio":
        sample = _kit(note, t, noise)
    elif note.instrument in {"drums", "percussion"}:
        sample = _percussion(note, t, noise)
    elif note.instrument in HAND_PERCUSSION:
        sample = _hand(note, t, noise)
    elif note.instrument in {"rain", "room-air"}:
        rain = note.instrument == "rain"
        sample = _filtered_noise(noise, (460, 9200) if rain else (45, 430))
        sample *= (1 + 0.31 * np.sin(TAU * 0.7 * (t + note.onset))) * (0.20 if rain else 0.35)
    else:
        sample = _pitched(note, t, np.minimum(t / gate, 1), noise, phrase_seconds)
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
    if instrument == "banjo":
        # A plucked banjo string starts sharp and settles as the head stops ringing.
        pitch = pitch + 0.15 * np.exp(-45 * t)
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
        "banjo": 4.2,
        "acoustic-guitar": 2.4,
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
    if instrument == "banjo":
        # The drum head adds a nasal formant and a short plunk under every pluck.
        result = 0.75 * result + 0.6 * _filtered_noise(result, (900, 4800))
        result += 0.09 * np.sin(TAU * 410 * t) * np.exp(-28 * t)
        result += 0.09 * _filtered_noise(noise, (1500, 7000)) * np.exp(-180 * t)
        result = signal.sosfilt(signal.butter(2, 7000, fs=RATE, output="sos"), result)
    if instrument == "acoustic-guitar":
        # Air and top-plate modes give the wooden body without a pickup's lowpass.
        result += 0.10 * np.sin(TAU * 98 * t) * np.exp(-18 * t)
        result += 0.07 * np.sin(TAU * 205 * t) * np.exp(-26 * t)
        result += 0.05 * _filtered_noise(noise, (1100, 6000)) * np.exp(-160 * t)
        result = signal.sosfilt(
            signal.butter(2, 2800 + 3000 * note.brightness, fs=RATE, output="sos"), result
        )
    if instrument in {"piano", "tine-keys", "marimba", "harp"}:
        result += 0.16 * noise * np.exp(-190 * t)
    if instrument == "fuzz-guitar":
        cabinet = signal.firwin(65, (125, 4400), pass_zero=False, fs=RATE)
        result = signal.lfilter(cabinet, [1], np.tanh(3.2 * result))
    if instrument == "vibraphone":
        result *= 0.84 + 0.16 * np.sin(TAU * 5.1 * t)
    return result
