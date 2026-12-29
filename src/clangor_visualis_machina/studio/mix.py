"""Stereo mixing, room sends, and encoded loudness verification."""

from __future__ import annotations

import json
import math
import shutil
import subprocess
from collections import defaultdict
from dataclasses import dataclass

import numpy as np
from scipy import ndimage, signal

from . import grand, modal
from .drums import sympathetic
from .instruments import RATE, noise_frames, synthesize
from .score import Note, PerformanceScore
from .takes import VoiceCache

TARGET_LUFS = -16.0
PEAK_LIMIT = -1.2


@dataclass(frozen=True, slots=True)
class Loudness:
    """Integrated loudness, true peak, and loudness range of the encoded audio."""

    lufs: float
    true_peak: float
    lra: float


def _overheads(note: Note, voice: np.ndarray, pan: np.ndarray) -> np.ndarray:
    """Spaced pair above the kit, with interaural delays and two early reflections."""
    location = {
        42: -0.78,
        44: -0.78,
        46: -0.78,
        49: -0.52,
        57: 0.56,
        51: 0.74,
        53: 0.74,
        59: 0.74,
        38: -0.23,
        37: -0.23,
        40: -0.23,
        41: 0.69,
        43: 0.48,
        45: 0.26,
        47: 0.06,
        48: -0.12,
        50: -0.43,
    }
    x = location.get(round(note.midi), 0)
    filtered = signal.sosfilt(
        signal.butter(2, (104, 16600), "bandpass", fs=RATE, output="sos"), voice
    )
    pair = np.zeros((len(voice) + round(RATE * 0.017), 2))
    for ch, side in enumerate((-1, 1)):
        direct = 0.0037 - side * x * 0.00078
        for time, gain in (
            (direct, 0.93 + 0.2 * x * side),
            (0.0082 + side * 0.00093, 0.19),
            (0.0141 - side * 0.00131, -0.12),
        ):
            offset = round(time * RATE)
            pair[offset : offset + len(voice), ch] += filtered * gain * pan[ch]
    return pair * note.overhead


def mix(
    score: PerformanceScore,
    *,
    solo: str | None = None,
    stems: dict[str, np.ndarray] | None = None,
    cache: VoiceCache | None = None,
    buses: dict[str, np.ndarray] | None = None,
) -> tuple[np.ndarray, dict[str, float]]:
    """Render member buses, duck bass under the kick, and add stereo room decay."""
    if stems is not None and (
        solo is None or any(n.instrument != "drums" for n in score.notes if n.member == solo)
    ):
        raise ValueError("microphone stems require a drums-only solo")
    frames = round(score.duration * RATE)
    if cache is None:
        cache = VoiceCache()
    if buses is not None:
        buses.clear()

    def meter(member, region, signal):
        # Capture overlapping voices together, before shared room and limiter.
        if buses is not None:
            if member not in buses:
                buses[member] = np.zeros((frames, 2), dtype=np.float32)
            buses[member][region] += signal

    dry = np.zeros((frames, 2))
    wet = np.zeros_like(dry)
    if stems is not None:
        stems.clear()
        stems.update(close=np.zeros_like(dry), overhead=np.zeros_like(dry), room=np.zeros_like(dry))
    bass = np.zeros_like(dry)
    duck = np.ones(frames)
    rng = np.random.default_rng(score.seed)
    phrase = 6 * score.beats_per_bar * 60 / score.tempo
    energy: dict[str, float] = defaultdict(float)
    notes = sorted(score.notes, key=lambda item: item.onset)
    from .winds.session import performances

    wind = performances(score, notes, solo)
    pianos = grand.groups(notes)
    # A pedal closes only the same drummer's open hi-hats, including overlapping ones.
    coupled = defaultdict(list)
    closures: dict[str, int] = {}
    chokes: dict[int, int] = {}
    for index in reversed(range(len(notes))):
        hit = notes[index]
        if hit.instrument == "drums":
            if round(hit.midi) not in {42, 44, 46}:
                continue
            if hit.hat_gap == 0:
                closures[hit.member] = round(hit.onset * RATE)
            elif (hit.kit != "studio" or hit.uses_technique) and hit.member in closures:
                chokes[index] = closures[hit.member]
    for index, note in enumerate(notes):
        start = (
            round(note.contacts[0][0] * RATE) if note.uses_technique else round(note.onset * RATE)
        )
        if start >= frames or (solo is not None and note.member != solo):
            # Preserve the exact noise stream without rendering inaudible voices.
            rng.standard_normal(noise_frames(note))
            continue
        if note.instrument == "grand-piano":
            # A single stereo take includes every attack and the pedal tail.
            part = pianos.pop(note.member, None)
            if not part:
                continue
            start = 0
            voice = cache.piano(part, score.pedals.get(note.member, []), score.duration, RATE)
        elif index in wind:
            # The complete session, including previous notes, determines the
            # pressure. A note-only cache cannot represent its history.
            rng.standard_normal(noise_frames(note))
            voice = wind.pop(index)
        else:
            voice = cache.render(note, rng, phrase, score.tempo, synthesize)
        if note.parts:
            voice = sympathetic(note, voice)
        voice = voice[: frames - start]
        if index in chokes:
            close = chokes[index] - start
            if close < len(voice):
                voice = voice[: close + round(0.012 * RATE)]
                voice[close:] *= np.linspace(1, 0, len(voice) - close)
        if note.instrument == "wavetable" and (note.synth or {}).get("coupling"):
            # Use just the gated voice and release. Keep delay and reverb
            # tails from extending the lifetime of a sympathetic key.
            patch = note.synth
            part = voice[: round((note.gate + patch.get("release", 0.25)) * RATE)]
            center = part.mean(axis=1) if part.ndim == 2 else part
            fade = np.clip((note.gate - np.arange(len(center)) / RATE) / 0.008, 0, 1)
            coupled[note.member].append((start, note, center * fade * patch["coupling"]))
        stop = start + len(voice)
        is_bass = note.instrument in {"electric-bass", "sub-bass"}
        target = bass if is_bass else dry
        angle = np.pi / 4 * (1 + (0 if note.instrument == "sub-bass" else note.pan))
        pan = np.array([np.cos(angle), np.sin(angle)])
        stereo = voice * pan if voice.ndim == 2 else voice[:, None] * pan
        close = stereo if note.close_mic == 1 else stereo * note.close_mic
        target[start:stop] += close
        meter(note.member, slice(start, stop), close)
        if stems is not None:
            stems["close"][start:stop] += close
        if note.overhead:
            pair = _overheads(note, voice, pan)[: frames - start]
            region = slice(start, start + len(pair))
            target[region] += pair
            meter(note.member, region, pair)
            if stems is not None:
                stems["overhead"][region] += pair
        # Room send is pre-fader so a distant-only perspective remains possible.
        wet[start:stop] += stereo * (note.part or {}).get("room_send", note.room_send)
        energy[note.member] += (
            float(np.sum(voice**2)) / 2 if voice.ndim == 2 else float(np.dot(voice, voice))
        )
        if note.instrument == "drums" and round(note.midi) in {35, 36}:
            duration = min(round(0.25 * RATE), frames - start)
            envelope = np.exp(-np.arange(duration) / (0.05 * RATE))
            np.minimum(
                duck[start : start + duration],
                1 - 0.35 * envelope,
                out=duck[start : start + duration],
            )
    for member, voices in coupled.items():
        for start, note, response in modal.exchange(voices, RATE):
            region = slice(start, start + len(response))
            angle = np.pi / 4 * (1 + note.pan)
            stereo = response[:, None] * np.array([np.cos(angle), np.sin(angle)])
            dry[region] += stereo * note.close_mic
            meter(member, region, stereo * note.close_mic)
            wet[region] += stereo * note.room_send
            energy[member] += float(np.dot(response, response))
    dry += duck[:, None] * bass
    if score.room_seconds > 0:
        length = max(1, round(score.room_seconds * RATE))
        t = np.arange(length) / RATE
        decay = np.exp(-6 * t / score.room_seconds)
        room_rng = np.random.default_rng(score.room_seed) if score.room_seed is not None else rng
        ir = room_rng.standard_normal((length, 2)) * decay[:, None]
        ir /= max(1, np.linalg.norm(ir))
        room = 0.42 * signal.fftconvolve(wet, ir, axes=0)[:frames]
        dry += room
        if stems is not None:
            stems["room"][:] = room
    highpass = signal.butter(2, 30, "highpass", fs=RATE, output="sos")
    dry = signal.sosfilt(highpass, dry, axis=0)
    block = max(1, RATE // 50)
    peaks = ndimage.maximum_filter1d(np.max(np.abs(dry), axis=1), block)
    gain = np.minimum(1, np.power(0.55 / np.maximum(peaks, 0.55), 0.6))
    linked = ndimage.uniform_filter1d(gain, block)[:, None]
    dry *= linked
    fade = min(round(0.03 * RATE), frames)
    dry[-fade:] *= np.linspace(1, 0, fade)[:, None]
    if stems is not None:
        # Apply the same linear filter and the solo's linked gain to every channel.
        # The three arrays then sum back to the reference before PCM rounding.
        for name, channel in stems.items():
            stems[name] = signal.sosfilt(highpass, channel, axis=0) * linked
            stems[name][-fade:] *= np.linspace(1, 0, fade)[:, None]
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
