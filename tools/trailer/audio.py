"""Mix the trailer's sound: records, play-along notes, the read and the master.

Each segment's record is decoded from the player's own cache and resampled
along its read-head (`plan.read_head`), so tape-stops and scratches are made
from the music itself. Segments are matched in loudness before they meet,
the play-along notes are rendered offline by the player's own synth from the
events the capture recorded, and the music ducks under the voice. The master
is gained to the target loudness and held under the true-peak ceiling with
ffmpeg's limiter, then measured independently with ffmpeg's EBU R128 meter.
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path
from typing import Any

import numpy as np
from plan import Plan, Segment, gain, read_head, span
from scipy.signal import butter, lfilter, resample_poly, sosfilt, sosfilt_zi

# BS.1770 K-weighting at 48 kHz: the head shelf, then the high-pass.
_SHELF = (
    [1.53512485958697, -2.69169618940638, 1.19839281085285],
    [1.0, -1.69065929318241, 0.73248077421585],
)
_RLB = ([1.0, -2.0, 1.0], [1.0, -1.99004745483398, 0.99007225036621])
_MAX_BOOST_DB = 12.0  # a near-silent segment is lifted no further than this
_SWEEP_HZ = (30.0, 3000.0)
_DUCK_ATTACK_S, _DUCK_RELEASE_S, _DUCK_LEAD_S = 0.06, 0.35, 0.08
_VOICE_LOUDNESS = -16.0
PLAYALONG_BELOW_DB = 3.0  # notes sit this far under the record they join
_TAKE_SUFFIXES = (".wav", ".flac", ".aif", ".aiff", ".mp3", ".m4a", ".ogg")


def decode(path: Path, start: float, length: float, rate: int) -> np.ndarray:
    """Decode a stretch of an audio file to float stereo.

    Args:
        path: Any file ffmpeg reads.
        start: Seconds into the file (output seeking, so sample-accurate).
        length: Seconds to read.
        rate: Sample rate to resample to.

    Returns:
        ``(samples, 2)`` float32, zero-padded to the full length.
    """
    raw = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(path),
            "-ss",
            f"{max(0.0, start):.6f}",
            "-t",
            f"{length:.6f}",
            "-f",
            "f32le",
            "-ac",
            "2",
            "-ar",
            str(rate),
            "-",
        ],
        capture_output=True,
        check=True,
    ).stdout
    audio = np.frombuffer(raw, dtype="<f4").reshape(-1, 2)
    want = round(length * rate)
    if start < 0:
        audio = np.concatenate([np.zeros((round(-start * rate), 2), np.float32), audio])
    if len(audio) < want:
        audio = np.concatenate([audio, np.zeros((want - len(audio), 2), np.float32)])
    return audio[:want]


def loudness(audio: np.ndarray, rate: int = 48000) -> float:
    """Return BS.1770-4 gated integrated loudness in LUFS.

    Args:
        audio: ``(samples, channels)`` float audio at 48 kHz.
        rate: Sample rate; the K-weighting coefficients are for 48 kHz.

    Returns:
        Loudness, or ``-inf`` for silence.
    """
    weighted = lfilter(*_RLB, lfilter(*_SHELF, audio, axis=0), axis=0)
    block, hop = int(0.4 * rate), int(0.1 * rate)
    if len(weighted) < block:
        return -np.inf
    power = np.square(weighted).sum(axis=1)
    cumulative = np.concatenate([[0.0], np.cumsum(power)])
    starts = np.arange(0, len(power) - block + 1, hop)
    means = (cumulative[starts + block] - cumulative[starts]) / block
    with np.errstate(divide="ignore"):
        levels = -0.691 + 10 * np.log10(means)
    gated = means[levels > -70.0]
    if not len(gated):
        return -np.inf
    relative = -0.691 + 10 * np.log10(gated.mean()) - 10.0
    final = means[(levels > -70.0) & (levels > relative)]
    return float(-0.691 + 10 * np.log10(final.mean()))


def _resample_along(source: np.ndarray, positions: np.ndarray) -> np.ndarray:
    """Read `source` at fractional sample `positions` by linear interpolation.

    Where the needle runs at speed one, positions are rounded to whole samples
    so plain playback is bit-exact rather than gently low-passed.
    """
    speed = np.gradient(positions)
    plain = np.abs(speed - 1.0) < 1e-6
    positions = np.where(plain, np.round(positions), positions)
    positions = np.clip(positions, 0, len(source) - 2)
    low = np.floor(positions).astype(np.int64)
    frac = (positions - low)[:, None].astype(np.float32)
    return source[low] * (1 - frac) + source[low + 1] * frac


def _sweep(audio: np.ndarray, rate: int, start: int, stop: int) -> np.ndarray:
    """High-pass `audio[start:stop]` with a cutoff rising exponentially, DJ-style."""
    out = audio.copy()
    chunk = 512
    count = max(1, (stop - start) // chunk)
    state = None
    for index in range(count):
        a, b = start + index * chunk, min(stop, start + (index + 1) * chunk)
        if index == count - 1:
            b = stop
        x = index / max(1, count - 1)
        cutoff = _SWEEP_HZ[0] * (_SWEEP_HZ[1] / _SWEEP_HZ[0]) ** x
        sos = butter(2, cutoff, "highpass", fs=rate, output="sos")
        if state is None:
            state = sosfilt_zi(sos)[:, :, None] * audio[a][None, None, :]
        out[a:b], state = sosfilt(sos, audio[a:b], axis=0, zi=state)
    return out


def segment_audio(
    plan: Plan, segment: Segment, source: Path, offset_s: float, rate: int
) -> tuple[int, np.ndarray]:
    """Render one segment's record along its read-head, at unit loudness match.

    Args:
        plan: The edit.
        segment: The segment.
        source: The track's audio file (a whole-album mix for Coupon Seance).
        offset_s: Where the track starts in that file.
        rate: Sample rate.

    Returns:
        First trailer sample index and the segment's stereo samples.
    """
    start, end = span(plan, segment)
    first, last = int(np.floor(start * rate)), int(np.ceil(end * rate))
    times = np.arange(first, last) / rate
    media = read_head(segment, times)
    lead = 0.05
    origin = float(media.min()) - lead
    # Pin the decode to the sample grid of plain playback so rounding is exact.
    origin = segment.media - (round((segment.media - origin) * rate)) / rate
    source_audio = decode(source, offset_s + origin, float(media.max()) - origin + lead, rate)
    body = decode(source, offset_s + segment.media, segment.end - segment.start, rate)
    match_db = plan.config["trailer"]["segment_loudness"] - loudness(body, rate)
    level = 10 ** (min(match_db, _MAX_BOOST_DB) / 20)
    audio = _resample_along(source_audio, (media - origin) * rate)
    audio *= (gain(plan, segment, times) * level)[:, None].astype(np.float32)
    _, after = plan.neighbours(segment.id)
    if after is not None and after.enter == "sweep":
        sweep_from = int((after.start - after.enter_s) * rate) - first
        audio = _sweep(audio, rate, max(0, sweep_from), len(audio))
    return first, audio


def render_playalong(events: Sequence[Sequence[Any]], length: float, rate: int) -> np.ndarray:
    """Render recorded play-along events with the player's own synth.

    Args:
        events: ``[seconds, event]`` pairs from a capture, in the player's
            engine protocol.
        length: Seconds to render.
        rate: Output rate; the synth's own rate is resampled to it.

    Returns:
        ``(samples, 2)`` float32.
    """
    from clangor_visualis_machina.playalong.engine import Engine
    from clangor_visualis_machina.playalong.synth import BLOCK, RATE

    class _Collect:
        def __init__(self) -> None:
            self.chunks: list[bytes] = []

        def write(self, data: bytes) -> None:
            self.chunks.append(data)

    sink = _Collect()
    now = [0.0]
    engine = Engine(sink, clock=lambda: now[0], paced=False)  # type: ignore[arg-type]
    queue = sorted(events, key=lambda pair: pair[0])
    index = 0
    blocks = int(np.ceil(length * RATE / BLOCK))
    for block in range(blocks):
        now[0] = block * BLOCK / RATE
        while index < len(queue) and queue[index][0] <= now[0]:
            event = dict(queue[index][1])
            if "t" in event:
                event["t"] = now[0]  # recorded in capture time; due now
            engine.apply(event)
            index += 1
        engine.step()
    pcm = np.frombuffer(b"".join(sink.chunks), dtype="<i2").astype(np.float32) / 32767.0
    channels = max(1, round(len(pcm) / (blocks * BLOCK)))
    audio = pcm.reshape(-1, channels)
    if channels == 1:
        audio = np.repeat(audio, 2, axis=1)
    if rate != RATE:
        audio = resample_poly(audio, rate, RATE, axis=0).astype(np.float32)
    return audio[: round(length * rate)]


def _flite(text: str, voice: str, rate: int) -> np.ndarray:
    """Speak `text` with ffmpeg's flite source; mono float."""
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as handle:
        handle.write(text)
        script = handle.name
    try:
        raw = subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-f",
                "lavfi",
                "-i",
                f"flite=textfile={script}:voice={voice}",
                "-f",
                "f32le",
                "-ac",
                "1",
                "-ar",
                str(rate),
                "-",
            ],
            capture_output=True,
            check=True,
        ).stdout
    finally:
        Path(script).unlink()
    return np.frombuffer(raw, dtype="<f4").copy()


def _tempo(audio: np.ndarray, factor: float, rate: int) -> np.ndarray:
    """Speed speech up by `factor` without changing pitch (ffmpeg atempo)."""
    if factor <= 1.0:
        return audio
    stages = []
    while factor > 2.0:
        stages.append("atempo=2.0")
        factor /= 2.0
    stages.append(f"atempo={factor:.4f}")
    raw = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "f32le",
            "-ar",
            str(rate),
            "-ac",
            "1",
            "-i",
            "-",
            "-af",
            ",".join(stages),
            "-f",
            "f32le",
            "-",
        ],
        input=audio.astype("<f4").tobytes(),
        capture_output=True,
        check=True,
    ).stdout
    return np.frombuffer(raw, dtype="<f4").copy()


def trim(audio: np.ndarray, rate: int, floor_db: float = -45.0) -> np.ndarray:
    """Cut leading and trailing silence from a take, keeping 30 ms of air."""
    window = int(0.01 * rate)
    count = len(audio) // window
    if not count:
        return audio
    rms = np.sqrt(np.mean(np.square(audio[: count * window]).reshape(count, window), axis=1))
    loud = np.flatnonzero(20 * np.log10(rms + 1e-9) > floor_db)
    if not len(loud):
        return audio[:0]
    pad = int(0.03 * rate)
    return audio[max(0, loud[0] * window - pad) : min(len(audio), (loud[-1] + 1) * window + pad)]


def find_take(folder: Path, line_id: str) -> Path | None:
    """Return the take for `line_id` in `folder` (``<id>.wav`` and friends), if any."""
    for suffix in _TAKE_SUFFIXES:
        path = folder / f"{line_id}{suffix}"
        if path.is_file():
            return path
    return None


def voice_track(
    plan: Plan, rate: int, takes: Path | None = None, note: Callable[[str], None] = print
) -> tuple[np.ndarray, dict[str, str]]:
    """Lay the read on the timeline.

    Aven's takes, when given, replace the placeholder line by line; a line
    without a take keeps the placeholder. Placeholder lines are sped up to fit
    their slot; real takes are never stretched, only trimmed and reported.

    Args:
        plan: The edit.
        rate: Sample rate.
        takes: Folder of ``<line id>.wav`` takes, or None for the placeholder read.
        note: Where to report a take that overruns its slot.

    Returns:
        Mono voice track for the full trailer length, and line id to source
        (``take`` or ``placeholder``).
    """
    total = round(float(plan.config["trailer"]["duration"]) * rate)
    track = np.zeros(total, np.float32)
    sources = {}
    voice = plan.config["trailer"].get("voice", "rms")
    for line in plan.lines:
        take = find_take(takes, line.id) if takes else None
        if take is not None:
            audio = trim(decode(take, 0.0, media_duration(take), rate).mean(axis=1), rate)
            if len(audio) / rate > line.target + 0.25:
                note(
                    f"take {take.name} runs {len(audio) / rate:.2f} s; slot is {line.target:.2f} s"
                )
            sources[line.id] = "take"
        else:
            audio = trim(_flite(line.say, voice, rate), rate)
            audio = _tempo(audio, len(audio) / rate / line.target, rate)
            sources[line.id] = "placeholder"
        level = loudness(np.repeat(audio[:, None], 2, axis=1), rate)
        if np.isfinite(level):
            audio = audio * 10 ** ((_VOICE_LOUDNESS - level) / 20)
        at = round(line.start * rate)
        audio = audio[: max(0, total - at)]
        track[at : at + len(audio)] += audio
    return track, sources


def media_duration(path: Path) -> float:
    """Return a media file's duration in seconds (ffprobe)."""
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)],
        capture_output=True,
        check=True,
        text=True,
    ).stdout
    return float(json.loads(out)["format"]["duration"])


def duck(voice: np.ndarray, rate: int, depth_db: float) -> np.ndarray:
    """Return the music's gain curve under `voice`.

    The duck starts a little before each phrase, so the first syllable is
    clear, and releases slowly after it.

    Args:
        voice: Mono voice track.
        rate: Sample rate.
        depth_db: Gain under the voice, negative.

    Returns:
        Linear gain per sample.
    """
    hop = int(0.005 * rate)
    count = len(voice) // hop + 1
    padded = np.zeros(count * hop, np.float32)
    padded[: len(voice)] = voice
    rms = np.sqrt(np.mean(np.square(padded).reshape(count, hop), axis=1))
    active = (20 * np.log10(rms + 1e-9) > -50.0).astype(np.float64)
    lead, hold = round(_DUCK_LEAD_S / 0.005), round(0.12 / 0.005)
    spread = np.convolve(active, np.ones(lead + hold + 1), mode="full")[hold : hold + count]
    target = np.where(spread > 0, 1.0, 0.0)
    level = np.zeros(count)
    rise = 1 - np.exp(-0.005 / _DUCK_ATTACK_S)
    fall = 1 - np.exp(-0.005 / _DUCK_RELEASE_S)
    current = 0.0
    for index, want in enumerate(target):
        current += (want - current) * (rise if want > current else fall)
        level[index] = current
    gain_db = depth_db * level
    curve = 10 ** (np.repeat(gain_db, hop)[: len(voice)] / 20)
    return curve.astype(np.float32)


def master(
    mix: np.ndarray,
    rate: int,
    target: float,
    ceiling: float,
    work: Path,
    limiter: Callable[[np.ndarray, int, float, Path], np.ndarray] | None = None,
) -> np.ndarray:
    """Gain the mix to `target` LUFS and limit it under `ceiling` dBTP.

    The limiter lowers loudness a little, so the gain is raised by what it
    cost and the limit applied again.

    Args:
        mix: ``(samples, 2)`` float.
        rate: Sample rate.
        target: Integrated loudness, LUFS.
        ceiling: True-peak ceiling, dBTP.
        work: Folder for intermediate files.
        limiter: Peak limiter; defaults to `limit`, tests inject one.

    Returns:
        The mastered mix.
    """
    limiter = limiter or limit
    # `current` is the loudness the gain is computed from; lowering it raises the gain.
    current = loudness(mix, rate)
    out = mix
    for _ in range(4):
        trial = mix * 10 ** ((target - current) / 20)
        out = limiter(trial, rate, ceiling - 0.6, work)
        measured = loudness(out, rate)
        if abs(measured - target) < 0.1:
            break
        current += measured - target
    return out


def limit(mix: np.ndarray, rate: int, ceiling_db: float, work: Path) -> np.ndarray:
    """Run ffmpeg's look-ahead limiter at `ceiling_db` with 4x oversampling."""
    source, target = work / "limit-in.f32", work / "limit-out.f32"
    source.write_bytes(mix.astype("<f4").tobytes())
    level = 10 ** (ceiling_db / 20)
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "f32le",
            "-ar",
            str(rate),
            "-ac",
            "2",
            "-i",
            str(source),
            "-af",
            f"aresample={rate * 4},alimiter=limit={level:.5f}:attack=1:release=60:level=0,"
            f"aresample={rate}",
            "-f",
            "f32le",
            str(target),
        ],
        check=True,
    )
    out = np.frombuffer(target.read_bytes(), dtype="<f4").reshape(-1, 2).copy()
    source.unlink()
    target.unlink()
    if len(out) < len(mix):
        out = np.concatenate([out, np.zeros((len(mix) - len(out), 2), np.float32)])
    return out[: len(mix)]


def measure(path: Path) -> dict[str, float]:
    """Measure a file with ffmpeg's EBU R128 meter.

    Returns:
        ``integrated`` LUFS, ``range`` LU and ``true_peak`` dBTP.
    """
    log = subprocess.run(
        ["ffmpeg", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True,
        text=True,
        check=True,
    ).stderr
    summary = log[log.rfind("Summary:") :]
    found = {
        "integrated": re.search(r"I:\s+(-?[\d.]+) LUFS", summary),
        "range": re.search(r"LRA:\s+(-?[\d.]+) LU", summary),
        "true_peak": re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", summary),
    }
    return {key: float(match.group(1)) for key, match in found.items() if match}


def windows(
    mix: np.ndarray, rate: int, spans: Iterable[tuple[str, float, float]]
) -> dict[str, float]:
    """Return the loudness of the final mix inside each named window."""
    return {
        name: round(loudness(mix[int(start * rate) : int(end * rate)], rate), 1)
        for name, start, end in spans
    }


def write_wav(path: Path, audio: np.ndarray, rate: int) -> None:
    """Write float audio to a 24-bit WAV with ffmpeg."""
    channels = 1 if audio.ndim == 1 else audio.shape[1]
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "f32le",
            "-ar",
            str(rate),
            "-ac",
            str(channels),
            "-i",
            "-",
            "-c:a",
            "pcm_s24le",
            str(path),
        ],
        input=audio.astype("<f4").tobytes(),
        check=True,
    )
