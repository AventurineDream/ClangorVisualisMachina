"""A deterministic stand-in singer for voicebank tests.

It "sings" a recording-list line the way a person would against the guide: vowels as a glottal
pulse train through three formant resonators, starting on the beat; unvoiced consonants as
band-passed noise just before it; voiced consonants as a low, nasal buzz. Tests use it to check
recording, labelling and resynthesis without real takes.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy import signal

from clangor_visualis_machina.studio.instruments import RATE
from clangor_visualis_machina.voice.audio import note_hz, write_wav
from clangor_visualis_machina.voice.phonemes import Inventory, consonant_seconds, is_unvoiced
from clangor_visualis_machina.voice.reclist import Line, Timing, line_beats, schedule

FORMANTS = {
    "aa": (730, 1090, 2440),
    "ae": (660, 1720, 2410),
    "ah": (520, 1190, 2390),
    "iy": (270, 2290, 3010),
    "uw": (300, 870, 2240),
    "eh": (530, 1840, 2480),
    "ow": (570, 840, 2410),
    "ao": (570, 840, 2410),
    "aw": (730, 1090, 2440),
    "ay": (730, 1090, 2440),
    "er": (490, 1350, 1690),
    "ey": (530, 1840, 2480),
    "ih": (390, 1990, 2550),
    "oy": (570, 840, 2410),
    "uh": (440, 1020, 2240),
}
"""Steady formants per vowel; diphthongs use their first vowel's."""
SMALL = Inventory("test-small-1", ("aa", "iy"), ("l", "s", "t"), ("t", "n"))


def _resonate(source: np.ndarray, formants: tuple[int, ...]) -> np.ndarray:
    out = np.zeros_like(source)
    for index, frequency in enumerate(formants):
        bandwidth = 80 + 40 * index
        radius = np.exp(-np.pi * bandwidth / RATE)
        theta = 2 * np.pi * frequency / RATE
        a = [1, -2 * radius * np.cos(theta), radius**2]
        out += signal.lfilter([1 - radius], a, source) / (index + 1)
    return out


def voiced(seconds: float, hz: float, formants: tuple[int, ...], seed: int) -> np.ndarray:
    """A sung vowel: a jittered pulse train with gentle vibrato, through formant resonators."""
    rng = np.random.default_rng(seed)
    n = max(1, round(seconds * RATE))
    t = np.arange(n) / RATE
    wobble = hz * (1 + 0.004 * np.sin(2 * np.pi * 5.2 * t) + 0.002 * rng.standard_normal())
    phase = np.cumsum(wobble) / RATE
    pulses = np.diff(np.floor(phase), prepend=0.0)
    source = signal.lfilter([1, -0.97], [1], pulses)
    audio = _resonate(source, formants)
    return audio / (np.max(np.abs(audio)) or 1.0)


def noise(seconds: float, band: tuple[int, int], seed: int) -> np.ndarray:
    """An unvoiced consonant."""
    rng = np.random.default_rng(seed)
    raw = rng.standard_normal(max(1, round(seconds * RATE)))
    sos = signal.butter(2, band, "bandpass", fs=RATE, output="sos")
    audio = signal.sosfilt(sos, raw)
    return audio / (np.max(np.abs(audio)) or 1.0)


def _consonant(phoneme: str, hz: float, seed: int) -> np.ndarray:
    seconds = consonant_seconds(phoneme)
    if is_unvoiced(phoneme):
        band = (3500, 9000) if phoneme in {"s", "sh"} else (1500, 5000)
        return 0.25 * noise(seconds, band, seed)
    return 0.3 * voiced(seconds, hz, (250, 1200, 2500), seed)


def _fade(audio: np.ndarray, seconds: float = 0.01) -> np.ndarray:
    n = min(len(audio) // 2, round(seconds * RATE))
    if n:
        ramp = np.linspace(0, 1, n)
        audio[:n] *= ramp
        audio[-n:] *= ramp[::-1]
    return audio


def sing_line(
    line: Line,
    inventory: Inventory,
    timing: Timing,
    midi: float,
    *,
    late: float = 0.0,
    level: float = 0.5,
    seed: int = 1,
) -> np.ndarray:
    """A take of one line, starting ``late`` seconds after the guide."""
    beat = timing.beat
    audio = np.zeros(round((line_beats(line, timing) * beat + max(0.0, late)) * RATE))
    hz = note_hz(midi)
    slots = schedule(line, inventory, timing)

    def place(at: float, clip: np.ndarray) -> None:
        start = round((at + late) * RATE)
        stop = min(len(audio), start + len(clip))
        if stop > start >= 0:
            audio[start:stop] += _fade(clip.copy())[: stop - start]

    for index, slot in enumerate(slots):
        syllable = slot.syllable
        vowel_at = slot.vowel_beat * beat
        lead = vowel_at
        for consonant in reversed(syllable.onset):
            clip = _consonant(consonant, hz, seed + index)
            lead -= len(clip) / RATE
            place(lead, clip)
        if index + 1 < len(slots) and not slot.release:
            following = slots[index + 1].syllable.onset
            end = slots[index + 1].vowel_beat * beat - sum(map(consonant_seconds, following))
        else:
            end = vowel_at + slot.beats * beat
        place(vowel_at, voiced(end - vowel_at + 0.01, hz, FORMANTS[syllable.vowel], seed + index))
        closing = end
        for consonant in syllable.coda:
            clip = _consonant(consonant, hz, seed + 50 + index)
            place(closing, clip)
            closing += len(clip) / RATE
    floor = np.random.default_rng(seed + 999).standard_normal(len(audio)) * 10 ** (-72 / 20)
    return level * audio + floor


def record_bank(
    root: Path, lines: list[Line], inventory: Inventory, timing: Timing, pitch: str, midi: float
) -> None:
    """Write a take for every line into ``root/pitch`` at 24-bit."""
    for line in lines:
        write_wav(root / pitch / f"{line.id}.wav", sing_line(line, inventory, timing, midi), 24)
