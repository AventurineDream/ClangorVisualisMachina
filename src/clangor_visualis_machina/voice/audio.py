"""WAV input and output, pitch tracking, and the pitch marks that overlap-add resynthesis needs.

Recordings are read as float mono at Studio's 44.1 kHz. Pitch is tracked with YIN (de Cheveigné and
Kawahara, 2002) on 5 ms hops; pitch marks are placed one glottal period apart at the waveform
peaks of voiced stretches, and at a fixed spacing through unvoiced consonants.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

from ..studio.instruments import RATE

HOP = RATE // 200
"""Analysis hop in samples (5 ms)."""
UNVOICED_SPACING = HOP
F0_RANGE = (70.0, 1100.0)
_YIN_THRESHOLD = 0.2


@dataclass(frozen=True, slots=True)
class Recording:
    """A decoded WAV file and what the recording check needs to know about its format."""

    audio: np.ndarray
    rate: int
    channels: int
    bits: int

    @property
    def mono(self) -> np.ndarray:
        """Float mono at 44.1 kHz in [-1, 1]."""
        audio = self.audio if self.audio.ndim == 1 else self.audio.mean(axis=1)
        if self.rate != RATE:
            divisor = np.gcd(RATE, self.rate)
            audio = signal.resample_poly(audio, RATE // divisor, self.rate // divisor)
        return np.asarray(audio, dtype=np.float64)


def read_wav(path: Path) -> Recording:
    """Read a PCM or float WAV file, keeping its original rate, channels and bit depth."""
    rate, data = wavfile.read(path)
    if data.dtype == np.int16:
        bits, audio = 16, data / 32768.0
    elif data.dtype == np.int32:
        # scipy returns 24-bit PCM left-justified in int32.
        bits, audio = (24 if _is_24_bit(path) else 32), data / 2147483648.0
    elif data.dtype == np.uint8:
        bits, audio = 8, (data.astype(np.float64) - 128) / 128.0
    elif data.dtype in (np.float32, np.float64):
        bits, audio = 32, data.astype(np.float64)
    else:
        raise ValueError(f"{path}: unsupported WAV sample type {data.dtype}")
    channels = 1 if audio.ndim == 1 else audio.shape[1]
    return Recording(np.asarray(audio, dtype=np.float64), int(rate), channels, bits)


def _is_24_bit(path: Path) -> bool:
    with path.open("rb") as stream:
        header = stream.read(4096)
    index = header.find(b"fmt ")
    return index >= 0 and int.from_bytes(header[index + 22 : index + 24], "little") == 24


def write_wav(path: Path, audio: np.ndarray, bits: int = 16) -> None:
    """Write float mono audio at 44.1 kHz as 16-bit (or 24-bit) PCM."""
    clipped = np.clip(audio, -1.0, 1.0)
    path.parent.mkdir(parents=True, exist_ok=True)
    if bits == 16:
        wavfile.write(path, RATE, np.round(clipped * 32767).astype(np.int16))
        return
    if bits != 24:
        raise ValueError("bits must be 16 or 24")
    ints = np.round(clipped * 8388607).astype("<i4")
    payload = ints.view(np.uint8).reshape(-1, 4)[:, :3].tobytes()
    header = b"".join(
        [
            b"RIFF",
            (36 + len(payload)).to_bytes(4, "little"),
            b"WAVEfmt ",
            (16).to_bytes(4, "little"),
            (1).to_bytes(2, "little"),
            (1).to_bytes(2, "little"),
            RATE.to_bytes(4, "little"),
            (RATE * 3).to_bytes(4, "little"),
            (3).to_bytes(2, "little"),
            (24).to_bytes(2, "little"),
            b"data",
            len(payload).to_bytes(4, "little"),
        ]
    )
    path.write_bytes(header + payload)


def rms_envelope(audio: np.ndarray, window: int = 2 * HOP) -> np.ndarray:
    """RMS level per analysis hop."""
    frames = max(1, len(audio) // HOP)
    padded = np.pad(audio, (window // 2, window))
    power = np.convolve(padded**2, np.ones(window) / window, mode="valid")
    return np.sqrt(power[: frames * HOP : HOP][:frames])


def track_pitch(audio: np.ndarray) -> np.ndarray:
    """Return F0 in hertz per 5 ms hop, 0 where the audio is unvoiced or silent."""
    window = int(RATE / F0_RANGE[0]) * 2
    min_lag, max_lag = int(RATE / F0_RANGE[1]), int(RATE / F0_RANGE[0])
    frames = max(1, len(audio) // HOP)
    padded = np.pad(audio, (window // 2, window + max_lag))
    level = rms_envelope(audio)
    gate = max(1e-4, 10 ** (-50 / 20))
    f0 = np.zeros(frames)
    lags = np.arange(1, max_lag + 1)
    for frame in range(frames):
        if level[frame] < gate:
            continue
        chunk = padded[frame * HOP : frame * HOP + window + max_lag]
        spectrum = np.fft.rfft(chunk, 2 * len(chunk))
        auto = np.fft.irfft(spectrum * np.conj(np.fft.rfft(chunk[:window], 2 * len(chunk))))
        energy = np.cumsum(chunk**2)
        head = energy[window - 1]
        tail = energy[lags + window - 1] - energy[lags - 1]
        difference = head + tail - 2 * auto[lags]
        cumulative = np.cumsum(difference)
        normalized = difference * lags / np.maximum(cumulative, 1e-12)
        candidates = np.flatnonzero(normalized[min_lag - 1 :] < _YIN_THRESHOLD)
        if not len(candidates):
            continue
        index = candidates[0] + min_lag - 1
        while index + 1 < len(normalized) and normalized[index + 1] < normalized[index]:
            index += 1
        if 0 < index < len(normalized) - 1:
            left, mid, right = normalized[index - 1 : index + 2]
            shift = 0.5 * (left - right) / max(left - 2 * mid + right, 1e-12)
        else:
            shift = 0.0
        f0[frame] = RATE / (lags[index] + float(np.clip(shift, -1, 1)))
    return f0


@dataclass(frozen=True, slots=True)
class Marks:
    """Pitch marks of a sample: sample positions, the local period, and voicing per mark."""

    positions: np.ndarray
    periods: np.ndarray
    voiced: np.ndarray
    f0: np.ndarray

    @property
    def median_f0(self) -> float:
        """The sample's median voiced pitch, or 0 if it has none."""
        voiced = self.f0[self.voiced]
        return float(np.median(voiced)) if len(voiced) else 0.0


def pitch_marks(audio: np.ndarray, f0: np.ndarray | None = None) -> Marks:
    """Place pitch marks: one per period at waveform peaks where voiced, every 5 ms elsewhere."""
    f0 = track_pitch(audio) if f0 is None else f0
    smooth = signal.sosfiltfilt(signal.butter(2, 900, "lowpass", fs=RATE, output="sos"), audio)
    positions: list[int] = []
    periods: list[int] = []
    voiced: list[bool] = []
    pitches: list[float] = []
    position = 0
    while position < len(audio):
        frame = min(len(f0) - 1, position // HOP)
        hz = f0[frame]
        if hz > 0:
            period = round(RATE / hz)
            if positions and voiced[-1]:
                low = max(position - period // 3, positions[-1] + period // 2)
                high = min(len(audio), position + period // 3 + 1)
            else:
                low, high = position, min(len(audio), position + period)
            if high > low:
                position = low + int(np.argmax(smooth[low:high]))
            positions.append(position)
            periods.append(period)
            voiced.append(True)
            pitches.append(float(hz))
            position += period
        else:
            positions.append(position)
            periods.append(UNVOICED_SPACING)
            voiced.append(False)
            pitches.append(0.0)
            position += UNVOICED_SPACING
    return Marks(
        np.asarray(positions, dtype=np.int64),
        np.asarray(periods, dtype=np.int64),
        np.asarray(voiced, dtype=bool),
        np.asarray(pitches),
    )


def note_hz(midi: float) -> float:
    """Equal-tempered frequency of a (fractional) MIDI pitch."""
    return 440.0 * 2 ** ((midi - 69) / 12)


_NAMES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def parse_pitch(name: str) -> int:
    """MIDI number of a note name such as ``A3``, ``C#4`` or ``Eb4``."""
    text = name.strip()
    if len(text) < 2 or text[0].upper() not in _NAMES:
        raise ValueError(f"pitch {name!r} is not a note name like A3 or C#4")
    offset, rest = _NAMES[text[0].upper()], text[1:]
    if rest[0] in "#b":
        offset += 1 if rest[0] == "#" else -1
        rest = rest[1:]
    try:
        octave = int(rest)
    except ValueError as error:
        raise ValueError(f"pitch {name!r} is not a note name like A3 or C#4") from error
    return 12 * (octave + 1) + offset


def pitch_name(midi: float) -> str:
    """Note name of the nearest semitone, with sharps, as DiffSinger writes it."""
    number = round(midi)
    names = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
    return f"{names[number % 12]}{number // 12 - 1}"
