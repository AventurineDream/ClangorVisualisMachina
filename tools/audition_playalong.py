"""Audition a band's play-along instruments: render a phrase each, measure, and compare.

Every instrument plays the same seeded improvisation (32 eighth notes at mf with
the room on) and a six-note chord. The report gives the phrase's loudness
(K-weighted as in ITU-R BS.1770, ungated, so a bass and a bell compare the way
ears hear them), peak, and how much of a real-time budget the synthesizer used.
The run fails when an instrument sits more than `BALANCE_LU` from the set's
median, peaks above -0.5 dBFS, or takes more than `MAX_REALTIME` of real time,
which is what a new band's instruments file must pass before review.

    uv run python tools/audition_playalong.py B-03
    uv run python tools/audition_playalong.py path/to/B-06.toml --out audition-b06

With ``--out`` each phrase is written as a 48 kHz stereo WAV for listening.
"""

from __future__ import annotations

import argparse
import math
import statistics
import sys
import time
import wave
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.signal import lfilter

from clangor_visualis_machina.playalong.patches import (
    BandInstruments,
    Patch,
    PatchError,
    bundled_sets,
    load_file,
)
from clangor_visualis_machina.playalong.synth import BLOCK, RATE, Synth

BALANCE_LU = 2.0
MAX_REALTIME = 0.4  # share of real time a loud six-note chord may take on average
_STEPS = (0, 2, 4, 7, 9, 12)
_CHORD = (0, 4, 7, 11, 14, 17)
# BS.1770 K-weighting at 48 kHz: a high shelf for the head, then a low cut.
_SHELF = (
    [1.53512485958697, -2.69169618940638, 1.19839281085285],
    [1, -1.69065929318241, 0.73248077421585],
)
_LOW_CUT = ([1.0, -2.0, 1.0], [1, -1.99004745483398, 0.99007225036621])


@dataclass(frozen=True)
class Audition:
    """One instrument's measurements.

    Attributes:
        name: Instrument name.
        loudness: Ungated K-weighted loudness of the improvisation, LUFS.
        peak: Highest sample of either phrase, dBFS.
        realtime: Mean share of real time spent rendering the loud chord, 0 to 1.
    """

    name: str
    loudness: float
    peak: float
    realtime: float


def improvisation(patch: Patch, *, velocity: float = 0.64, seed: int = 3) -> np.ndarray:
    """Render the shared seeded phrase: 32 eighth notes at 100 BPM, room on."""
    synth = Synth()
    synth.expression.space = "room"
    rng = np.random.default_rng(seed)
    blocks = []
    for note in range(1, 33):
        synth.note_on(note, patch, patch.base + int(rng.choice(_STEPS)), velocity)
        blocks += [synth.render(BLOCK) for _ in range(int(0.27 * RATE / BLOCK))]
        synth.note_off(note)
        blocks += [synth.render(BLOCK) for _ in range(int(0.03 * RATE / BLOCK))]
    blocks += [synth.render(BLOCK) for _ in range(RATE // BLOCK)]
    return np.concatenate(blocks)


def chord(patch: Patch, *, velocity: float = 0.95) -> tuple[np.ndarray, float]:
    """Render a loud six-note chord and return it with its mean real-time share.

    The mean, not the slowest block: one block delayed by the system is absorbed
    by the sound process's lead, while a sustained cost is not.
    """
    synth = Synth()
    synth.expression.space = "hall"
    for note, step in enumerate(_CHORD):
        synth.note_on(note, patch, patch.base + step, velocity)
    blocks = []
    started = time.perf_counter()
    for index in range(int(3.0 * RATE / BLOCK)):
        if index == int(2.0 * RATE / BLOCK):
            synth.all_off()
        blocks.append(synth.render(BLOCK))
    share = (time.perf_counter() - started) / (len(blocks) * BLOCK / RATE)
    return np.concatenate(blocks), share


def loudness(audio: np.ndarray) -> float:
    """Return ungated BS.1770 loudness of 48 kHz stereo audio, in LUFS."""
    weighted = lfilter(*_LOW_CUT, lfilter(*_SHELF, audio.astype(np.float64), axis=0), axis=0)
    power = float(np.sum(np.mean(weighted**2, axis=0)))
    return -0.691 + 10 * math.log10(power) if power > 0 else -math.inf


def audition(band: BandInstruments, out: Path | None = None) -> list[Audition]:
    """Measure every instrument of a band, writing WAVs to `out` when given."""
    results = []
    for patch in band.instruments:
        phrase = improvisation(patch)
        stack, realtime = chord(patch)
        peak = float(20 * np.log10(max(np.abs(phrase).max(), np.abs(stack).max()) + 1e-12))
        results.append(Audition(patch.name, loudness(phrase), peak, realtime))
        if out is not None:
            out.mkdir(parents=True, exist_ok=True)
            _write_wav(out / f"{patch.name.lower().replace(' ', '-')}.wav", phrase, stack)
    return results


def problems(results: list[Audition]) -> list[str]:
    """Name every instrument that is out of balance, clips, or is too slow."""
    median = statistics.median(result.loudness for result in results)
    found = []
    for result in results:
        if abs(result.loudness - median) > BALANCE_LU:
            found.append(f"{result.name}: {result.loudness - median:+.1f} LU from the set")
        if result.peak > -0.5:
            found.append(f"{result.name}: peaks at {result.peak:.1f} dBFS")
        if result.realtime > MAX_REALTIME:
            found.append(f"{result.name}: a chord takes {result.realtime:.0%} of real time")
    return found


def _write_wav(path: Path, *parts: np.ndarray) -> None:
    gap = np.zeros((RATE // 2, 2), dtype=np.float32)
    audio = np.concatenate([part for item in parts for part in (item, gap)])
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(2)
        handle.setsampwidth(2)
        handle.setframerate(RATE)
        handle.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())


def main(argv: list[str] | None = None) -> int:
    """Audition a bundled band (``B-03``) or an instruments file; 1 when it fails."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("band", help="bundled band ID such as B-03, or an instruments .toml")
    parser.add_argument("--out", type=Path, help="write each instrument's phrases as WAV here")
    args = parser.parse_args(argv)
    try:
        path = Path(args.band)
        band = load_file(path) if path.suffix == ".toml" else bundled_sets()[args.band]
    except (KeyError, PatchError) as error:
        print(f"audition: {error}", file=sys.stderr)
        return 2
    results = audition(band, args.out)
    print(f"{band.name} ({band.band or 'generic'})")
    for result in results:
        print(
            f"  {result.name:20} {result.loudness:6.1f} LUFS  peak {result.peak:5.1f} dBFS"
            f"  chord {result.realtime:4.0%} of real time"
        )
    found = problems(results)
    for problem in found:
        print(f"  problem: {problem}")
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main())
