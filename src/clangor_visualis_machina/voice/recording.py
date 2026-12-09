"""Start a voicebank folder, write its guide tracks, and check the takes recorded against them.

The guide for each line is a click track with a quiet reference tone at the layer's pitch. Sing the
vowel of each syllable on the click and put the consonant just before it; the recording must start
at the same instant as the guide (record both on one timeline in any DAW). ``check_layer`` then
reports what would spoil the labels or the sound: missing or cut-off takes, clipping, noise in the
count-in, drift off pitch, and takes that start far from the guide.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from ..studio.instruments import RATE
from .audio import HOP, note_hz, parse_pitch, read_wav, rms_envelope, track_pitch, write_wav
from .bank import MANIFEST
from .phonemes import INVENTORIES, Inventory
from .reclist import Line, Timing, build_reclist, format_reclist, line_beats, schedule

GUIDE = "guide"
RECLIST = "reclist.txt"


def _db(value: float) -> float:
    return 20 * np.log10(max(value, 1e-9))


def guide_audio(line: Line, inventory: Inventory, timing: Timing, midi: int) -> np.ndarray:
    """Click track for one line, with the reference pitch before and during each sung syllable."""
    beat = round(timing.beat * RATE)
    total = line_beats(line, timing) * beat
    audio = np.zeros(total)
    click_t = np.arange(round(0.03 * RATE)) / RATE
    for index in range(line_beats(line, timing)):
        counting = index < timing.count_in
        hz = 1500 if index == 0 else 1000
        level = 0.5 if counting else 0.18
        click = level * np.sin(2 * np.pi * hz * click_t) * np.exp(-click_t / 0.006)
        audio[index * beat : index * beat + len(click)] += click
    hz = note_hz(midi)

    def tone(start: float, beats: float, level: float) -> None:
        first = round(start * beat)
        length = min(round(beats * beat), total - first)
        t = np.arange(length) / RATE
        wave = np.sin(2 * np.pi * hz * t) + 0.3 * np.sin(4 * np.pi * hz * t)
        ramp = np.minimum(1, np.minimum(t, t[-1] - t) / 0.02)
        audio[first : first + length] += level * wave * ramp

    tone(timing.count_in - 2, 1.6, 0.12)
    for slot in schedule(line, inventory, timing):
        tone(slot.vowel_beat, slot.beats * 0.9, 0.05)
    return audio


def init_voicebank(
    root: Path,
    ident: str,
    name: str,
    pitches: list[str],
    inventory: Inventory,
    timing: Timing,
) -> list[Line]:
    """Create a voicebank folder: manifest, recording list, layer folders and guide tracks.

    Raises:
        FileExistsError: If the folder already has a manifest; existing takes are never replaced.
    """
    if (root / MANIFEST).exists():
        raise FileExistsError(f"{root / MANIFEST} already exists")
    midis = [parse_pitch(pitch) for pitch in pitches]
    if len(set(midis)) != len(midis):
        raise ValueError("each pitch layer must be a different pitch")
    lines = build_reclist(inventory)
    root.mkdir(parents=True, exist_ok=True)
    # json.dumps writes a valid TOML basic string, quotes and backslashes escaped.
    layers = "".join(
        f"\n[[layers]]\npitch = {json.dumps(p)}\ndirectory = {json.dumps(p)}\n" for p in pitches
    )
    phonemes = ""
    if INVENTORIES.get(inventory.name) != inventory:

        def listed(values: tuple[str, ...]) -> str:
            return "[" + ", ".join(f'"{value}"' for value in values) + "]"

        phonemes = (
            f'\n[phonemes]\nname = "{inventory.name}"\nvowels = {listed(inventory.vowels)}\n'
            f"onsets = {listed(inventory.onsets)}\ncodas = {listed(inventory.codas)}\n"
        )
    (root / MANIFEST).write_text(
        f"format = 1\n"
        f"id = {json.dumps(ident)}\n"
        f"name = {json.dumps(name)}\n"
        f"inventory = {json.dumps(inventory.name)}\n"
        f"bpm = {timing.bpm:g}\n"
        f"count_in = {timing.count_in}\n"
        f"{layers}{phonemes}",
        encoding="utf-8",
    )
    (root / RECLIST).write_text(format_reclist(lines), encoding="utf-8")
    for pitch, midi in zip(pitches, midis, strict=True):
        (root / pitch).mkdir(exist_ok=True)
        for line in lines:
            write_wav(
                root / GUIDE / pitch / f"{line.id}.wav", guide_audio(line, inventory, timing, midi)
            )
    return lines


@dataclass(frozen=True, slots=True)
class Finding:
    """One problem with a take. ``level`` is ``error`` (re-record) or ``warning`` (listen)."""

    level: str
    file: str
    message: str

    def __str__(self) -> str:
        """Format as ``level: file: message``."""
        return f"{self.level}: {self.file}: {self.message}"


def expected_voicing(line: Line, inventory: Inventory, timing: Timing, frames: int) -> np.ndarray:
    """Per hop: +1 where a vowel should sound, -1 where the take should be silent, 0 otherwise."""
    template = np.zeros(frames)
    per_beat = timing.beat * RATE / HOP
    count_in_end = min(frames, round((timing.count_in - 0.5) * per_beat))
    template[:count_in_end] = -1
    for slot in schedule(line, inventory, timing):
        start = round((slot.vowel_beat + 0.15) * per_beat)
        stop = round((slot.vowel_beat + slot.beats - 0.25) * per_beat)
        template[max(0, start) : max(0, min(frames, stop))] = 1
        if line.style == "sustain":
            rest = round((slot.vowel_beat + slot.beats + 0.4) * per_beat)
            template[max(0, stop) : max(0, min(frames, rest))] = 0
            silent = round((slot.vowel_beat + slot.beats + 0.9) * per_beat)
            template[max(0, rest) : max(0, min(frames, silent))] = -1
    return template


def align(voiced: np.ndarray, template: np.ndarray, reach: float = 0.6) -> float:
    """Seconds by which the take lags the guide, found by matching voicing to the template."""
    limit = round(reach * RATE / HOP)
    signal = np.where(voiced, 1.0, -1.0)
    shifts = np.arange(-limit, limit + 1)
    scores = np.empty(len(shifts))
    for index, shift in enumerate(shifts):
        shifted = np.zeros_like(signal)
        if shift >= 0:
            shifted[: len(signal) - shift] = signal[shift:]
        else:
            shifted[-shift:] = signal[: len(signal) + shift]
        scores[index] = float(np.dot(shifted, template))
    # Voiced consonants blur the edges, so several shifts tie; the middle of the tie is the best
    # estimate of where the take sits.
    best = shifts[scores >= scores.max() - 1e-9]
    return float(np.median(best)) * HOP / RATE


def check_take(
    path: Path, line: Line, inventory: Inventory, timing: Timing, midi: int
) -> list[Finding]:
    """Check one take against its line's guide."""
    name = f"{path.parent.name}/{path.name}"
    try:
        recording = read_wav(path)
    except (OSError, ValueError) as error:
        return [Finding("error", name, f"cannot read WAV: {error}")]
    findings: list[Finding] = []
    if recording.rate not in (44_100, 48_000):
        findings.append(Finding("error", name, f"{recording.rate} Hz; record at 44.1 or 48 kHz"))
    if recording.channels != 1:
        findings.append(Finding("warning", name, "stereo take; record one mono microphone"))
    if recording.bits < 16:
        findings.append(Finding("error", name, f"{recording.bits}-bit; record at 24-bit"))
    elif recording.bits == 16:
        findings.append(Finding("warning", name, "16-bit; 24-bit leaves more headroom"))
    audio = recording.mono
    expected = line_beats(line, timing) * timing.beat
    seconds = len(audio) / RATE
    if seconds < expected - 0.5:
        findings.append(Finding("error", name, f"{seconds:.1f} s; the line runs {expected:.1f} s"))
    elif seconds > expected + 3:
        findings.append(
            Finding("warning", name, f"{seconds:.1f} s; trim to about {expected:.1f} s")
        )
    peak = float(np.max(np.abs(audio))) if len(audio) else 0.0
    if int(np.sum(np.abs(audio) >= 0.999)) > 2:
        findings.append(Finding("error", name, "clipped; lower the input gain"))
    elif _db(peak) > -1:
        findings.append(Finding("warning", name, f"peaks at {_db(peak):.1f} dBFS; aim for -6"))
    elif _db(peak) < -24:
        findings.append(Finding("warning", name, f"peaks at {_db(peak):.1f} dBFS; too quiet"))
    if abs(float(np.mean(audio))) > 0.01:
        findings.append(Finding("warning", name, "DC offset; check the interface"))
    quiet = audio[round(0.1 * RATE) : round((timing.count_in - 1) * timing.beat * RATE)]
    if len(quiet):
        floor = _db(float(np.sqrt(np.mean(quiet**2))))
        if floor > -40:
            findings.append(Finding("error", name, f"count-in noise at {floor:.0f} dBFS"))
        elif floor > -55:
            findings.append(Finding("warning", name, f"count-in noise at {floor:.0f} dBFS"))
    f0 = track_pitch(audio)
    voiced = (f0 > 0) & (rms_envelope(audio) > 10 ** (-45 / 20))
    template = expected_voicing(line, inventory, timing, len(f0))
    shift = align(voiced, template)
    if abs(shift) > 0.25:
        findings.append(
            Finding("warning", name, f"starts {shift:+.2f} s from the guide; line up the takes")
        )
    sung = f0[voiced & (np.roll(template, round(shift * RATE / HOP)) > 0)]
    if len(sung) < 10:
        findings.append(Finding("error", name, "no sung vowels where the guide expects them"))
    else:
        cents = 1200 * np.log2(float(np.median(sung)) / note_hz(midi))
        if abs(cents) > 100:
            findings.append(Finding("error", name, f"sung {cents:+.0f} cents from the layer pitch"))
        elif abs(cents) > 40:
            findings.append(Finding("warning", name, f"sung {cents:+.0f} cents from the pitch"))
    return findings


def check_layer(
    directory: Path, lines: list[Line], inventory: Inventory, timing: Timing, midi: int
) -> list[Finding]:
    """Check every take in a pitch layer, plus missing and unexpected files."""
    findings: list[Finding] = []
    expected = {f"{line.id}.wav": line for line in lines}
    for file, line in expected.items():
        path = directory / file
        if not path.is_file():
            findings.append(Finding("error", f"{directory.name}/{file}", "not recorded yet"))
            continue
        findings.extend(check_take(path, line, inventory, timing, midi))
    for path in sorted(directory.glob("*.wav")):
        if path.name not in expected:
            findings.append(
                Finding("warning", f"{directory.name}/{path.name}", "not in reclist.txt")
            )
    return findings
