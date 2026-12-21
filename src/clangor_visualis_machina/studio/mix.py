"""Stereo mixing, room sends, and encoded loudness verification."""

from __future__ import annotations

import json
import math
import shutil
import subprocess
from collections import defaultdict
from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np
from scipy import ndimage, signal

from .instruments import RATE, synthesize
from .score import Note, PerformanceScore

if TYPE_CHECKING:
    from ..voice.bank import VoicebankLibrary

TARGET_LUFS = -16.0
PEAK_LIMIT = -1.2


@dataclass(frozen=True, slots=True)
class Loudness:
    """Integrated loudness, true peak, and loudness range of the encoded audio."""

    lufs: float
    true_peak: float
    lra: float


def _voices(
    score: PerformanceScore, rng: np.random.Generator, voicebanks: VoicebankLibrary | None
) -> list[tuple[int, np.ndarray, Note]]:
    """Render every note as (start sample, mono audio, note); sung parts go through voicebanks."""
    phrase = 6 * score.beats_per_bar * 60 / score.tempo
    rendered = []
    singers: dict[tuple[str, str, str], list[Note]] = defaultdict(list)
    for note in sorted(score.notes, key=lambda item: item.onset):
        if note.instrument == "vocals":
            singers[(note.member, note.voice, note.voicebank)].append(note)
        else:
            rendered.append((round(note.onset * RATE), synthesize(note, rng, phrase), note))
    if singers:
        from ..voice.bank import VoicebankLibrary
        from ..voice.sing import sing

        library = voicebanks if voicebanks is not None else VoicebankLibrary()
        for (_, _, bank_id), notes in sorted(singers.items()):
            rendered.extend(sing(notes, library.get(bank_id)))
    return rendered


def mix(
    score: PerformanceScore, voicebanks: VoicebankLibrary | None = None
) -> tuple[np.ndarray, dict[str, float]]:
    """Render member buses, duck bass under the kick, and add stereo room decay.

    Args:
        score: The movement to render.
        voicebanks: Where sung parts find their voicebanks; defaults to the user's voicebank
            folder. Scores without vocals never touch it.
    """
    frames = round(score.duration * RATE)
    dry = np.zeros((frames, 2))
    wet = np.zeros_like(dry)
    bass = np.zeros_like(dry)
    duck = np.ones(frames)
    rng = np.random.default_rng(score.seed)
    energy: dict[str, float] = defaultdict(float)
    for start, voice, note in _voices(score, rng, voicebanks):
        if start >= frames:
            continue
        voice = voice[: frames - start]
        stop = start + len(voice)
        is_bass = note.instrument in {"electric-bass", "sub-bass"}
        target = bass if is_bass else dry
        angle = np.pi / 4 * (1 + (0 if note.instrument == "sub-bass" else note.pan))
        stereo = voice[:, None] * np.array([np.cos(angle), np.sin(angle)])
        target[start:stop] += stereo
        wet[start:stop] += stereo * note.room_send
        energy[note.member] += float(np.dot(voice, voice))
        if note.instrument == "drums" and round(note.midi) in {35, 36}:
            duration = min(round(0.25 * RATE), frames - start)
            envelope = np.exp(-np.arange(duration) / (0.05 * RATE))
            np.minimum(
                duck[start : start + duration],
                1 - 0.35 * envelope,
                out=duck[start : start + duration],
            )
    dry += duck[:, None] * bass
    if score.room_seconds > 0:
        length = max(1, round(score.room_seconds * RATE))
        t = np.arange(length) / RATE
        decay = np.exp(-6 * t / score.room_seconds)
        room_rng = np.random.default_rng(score.room_seed) if score.room_seed is not None else rng
        ir = room_rng.standard_normal((length, 2)) * decay[:, None]
        ir /= max(1, np.linalg.norm(ir))
        dry += 0.42 * signal.fftconvolve(wet, ir, axes=0)[:frames]
    highpass = signal.butter(2, 30, "highpass", fs=RATE, output="sos")
    dry = signal.sosfilt(highpass, dry, axis=0)
    block = max(1, RATE // 50)
    peaks = ndimage.maximum_filter1d(np.max(np.abs(dry), axis=1), block)
    gain = np.minimum(1, np.power(0.55 / np.maximum(peaks, 0.55), 0.6))
    dry *= ndimage.uniform_filter1d(gain, block)[:, None]
    fade = min(round(0.03 * RATE), frames)
    dry[-fade:] *= np.linspace(1, 0, fade)[:, None]
    rms = {member: math.sqrt(value / frames) for member, value in energy.items()}
    return dry, rms


def _ffmpeg(args: list[str], data: bytes) -> subprocess.CompletedProcess[bytes]:
    binary = shutil.which("ffmpeg")
    if binary is None:
        raise ValueError("Studio requires ffmpeg with libmp3lame on PATH")
    result = subprocess.run(
        [binary, "-hide_banner", "-nostdin", *args], input=data, capture_output=True, check=False
    )
    if result.returncode:
        raise ValueError(result.stderr.decode(errors="replace").strip())
    return result


def _measure(data: bytes, input_options: list[str]) -> Loudness:
    result = _ffmpeg(
        [*input_options, "-i", "pipe:0", "-af", "loudnorm=print_format=json", "-f", "null", "-"],
        data,
    )
    raw = result.stderr.decode(errors="replace")
    measured = json.loads(raw[raw.rfind("{") : raw.rfind("}") + 1])
    return Loudness(*(float(measured[key]) for key in ("input_i", "input_tp", "input_lra")))


def master(audio: np.ndarray) -> tuple[bytes, Loudness, float]:
    """Master linearly when possible and check the decoded MP3 against both limits."""
    raw = ["-f", "f32le", "-ar", str(RATE), "-ac", "2"]
    source = audio.astype("<f4").tobytes()
    initial = _measure(source, raw)
    if not math.isfinite(initial.lufs):
        raise ValueError("cannot master a silent track")
    gain = TARGET_LUFS - initial.lufs
    ceiling = -1.55
    for _ in range(9):
        filters = f"volume={gain:.4f}dB"
        if initial.true_peak + gain > ceiling:
            amplitude = 10 ** (ceiling / 20)
            filters += f",alimiter=limit={amplitude:.7f}:level=false:latency=true"
        payload = _ffmpeg(
            [
                *raw,
                "-i",
                "pipe:0",
                "-af",
                filters,
                "-map_metadata",
                "-1",
                "-c:a",
                "libmp3lame",
                "-b:a",
                "192k",
                "-write_xing",
                "0",
                "-f",
                "mp3",
                "pipe:1",
            ],
            source,
        ).stdout
        measured = _measure(payload, ["-f", "mp3"])
        if abs(measured.lufs - TARGET_LUFS) <= 0.15 and measured.true_peak <= PEAK_LIMIT:
            return payload, measured, 10 ** ((measured.lufs - initial.lufs) / 20)
        gain += TARGET_LUFS - measured.lufs
        if measured.true_peak > PEAK_LIMIT:
            ceiling -= max(0.1, measured.true_peak - PEAK_LIMIT + 0.08)
    raise ValueError(
        f"encoded track missed mastering targets ({measured.lufs} LUFS, {measured.true_peak} dBTP)"
    )


def decoded_audio(payload: bytes) -> np.ndarray:
    """Read the delivered encoder output for quiet-gap measurements."""
    result = _ffmpeg(
        ["-f", "mp3", "-i", "pipe:0", "-ar", str(RATE), "-ac", "2", "-f", "f32le", "pipe:1"],
        payload,
    )
    return np.frombuffer(result.stdout, dtype="<f4").reshape(-1, 2)
