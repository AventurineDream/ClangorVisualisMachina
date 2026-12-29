"""Deterministic acoustic QA and EBU R128 / BS.1770 loudness metering for flute-carbon.

Measures fundamental pitch stability, intra-note drift, subharmonic rejection,
flute harmonic hierarchy (H2/H1, H3/H1, H4/H1), tonal-to-noise ratio across the
air-to-tone bifurcation, attack time, boundary seam smoothness, release decay,
and integrated LUFS / true-peak dBTP.
"""

from __future__ import annotations

import hashlib
import json
import math
import shutil
import subprocess
from dataclasses import asdict, dataclass

import numpy as np
from scipy import signal

from .adapter import FluteNote, FluteScore


@dataclass(frozen=True, slots=True)
class LoudnessMetrics:
    """Integrated mono loudness and true-peak headroom measurements."""

    lufs: float | None
    dbtp: float
    peak_dbfs: float
    pcm_sha256: str


@dataclass(frozen=True, slots=True)
class NoteMetrics:
    """Measured acoustic behavior of one rendered concert-flute note."""

    index: int
    midi: float
    joined: bool
    target_hz: float
    measured_hz: float | None
    cents_error: float | None
    drift_cents: float | None
    attack_ms: float | None
    rms_dbfs: float
    peak_dbfs: float
    h2_rel_db: float | None
    h3_rel_db: float | None
    h4_rel_db: float | None
    subharmonic_rel_db: float | None
    tonal_to_noise_db: float | None
    centroid_hz: float
    boundary_step_ratio: float


@dataclass(frozen=True, slots=True)
class RenderReport:
    """Complete signal-level QA report for one rendered flute audio buffer."""

    title: str
    sample_rate: int
    duration_seconds: float
    non_finite_count: int
    clipped_count: int
    peak_linear: float
    peak_dbfs: float
    active_rms_dbfs: float
    dc_offset: float
    tail_rms_dbfs: float
    last_100ms_dbfs: float
    tail_above_minus60_ms: float
    pcm_sha256: str
    notes: tuple[NoteMetrics, ...]

    def to_dict(self) -> dict[str, object]:
        """Return a JSON-serializable dictionary representation."""
        return asdict(self)


def dbfs(linear: float, floor: float = 1e-15) -> float:
    """Convert linear amplitude or RMS to dBFS with a finite silence floor."""
    return round(20.0 * math.log10(max(abs(float(linear)), floor)), 3)


def pcm_float32_sha256(audio: np.ndarray) -> str:
    """Hash little-endian float32 PCM bytes for deterministic replay checks."""
    return hashlib.sha256(np.asarray(audio, dtype="<f4").tobytes()).hexdigest()


def _scipy_bs1770_meter(samples: np.ndarray, sample_rate: int) -> tuple[float | None, float]:
    """Fallback ITU-R BS.1770-4 K-weighted mono LUFS + 4x polyphase true-peak meter."""
    tp_sig = signal.resample_poly(samples, 4, 1)
    dbtp = dbfs(float(np.max(np.abs(tp_sig))) if len(tp_sig) else 0.0)

    # Bilinear transform of BS.1770 pre-filter shelf (~1682 Hz, +4 dB) + RLB 38 Hz HPF.
    b_hp, a_hp = signal.butter(2, 38.0, btype="highpass", fs=sample_rate)
    # High-shelf biquad approximation normalized at sample_rate.
    f0 = 1681.974450955533
    g = 3.999843853973347
    q = 0.7071752369554196
    a_lin = 10.0 ** (g / 40.0)
    w0 = 2.0 * math.pi * f0 / sample_rate
    cos_w0 = math.cos(w0)
    alpha = math.sin(w0) / (2.0 * q)
    two_sqrt_a_alpha = 2.0 * math.sqrt(a_lin) * alpha
    b0 = a_lin * ((a_lin + 1) + (a_lin - 1) * cos_w0 + two_sqrt_a_alpha)
    b1 = -2.0 * a_lin * ((a_lin - 1) + (a_lin + 1) * cos_w0)
    b2 = a_lin * ((a_lin + 1) + (a_lin - 1) * cos_w0 - two_sqrt_a_alpha)
    a0 = (a_lin + 1) - (a_lin - 1) * cos_w0 + two_sqrt_a_alpha
    a1 = 2.0 * ((a_lin - 1) - (a_lin + 1) * cos_w0)
    a2 = (a_lin + 1) - (a_lin - 1) * cos_w0 - two_sqrt_a_alpha
    b_sh = np.array([b0 / a0, b1 / a0, b2 / a0])
    a_sh = np.array([1.0, a1 / a0, a2 / a0])

    weighted = signal.lfilter(b_hp, a_hp, signal.lfilter(b_sh, a_sh, samples))
    mean_sq = float(np.mean(weighted * weighted))
    if mean_sq <= 1e-14:
        return None, dbtp
    lufs = round(-0.691 + 10.0 * math.log10(mean_sq), 2)
    return lufs, dbtp


def measure_loudness(audio: np.ndarray, sample_rate: int = 44_100) -> LoudnessMetrics:
    """Measure integrated LUFS and true peak via FFmpeg loudnorm (with SciPy fallback)."""
    pcm = np.asarray(audio, dtype="<f4")
    sha = hashlib.sha256(pcm.tobytes()).hexdigest()
    peak = dbfs(float(np.max(np.abs(pcm))) if len(pcm) else 0.0)
    padded = np.pad(pcm, (0, sample_rate - len(pcm))) if len(pcm) < sample_rate else pcm

    if shutil.which("ffmpeg") is not None:
        run = subprocess.run(
            [
                "ffmpeg",
                "-hide_banner",
                "-nostats",
                "-f",
                "f32le",
                "-ar",
                str(sample_rate),
                "-ac",
                "1",
                "-i",
                "-",
                "-af",
                "loudnorm=print_format=json",
                "-f",
                "null",
                "-",
            ],
            input=padded.tobytes(),
            capture_output=True,
            check=True,
        )
        start = run.stderr.rindex(b"{")
        end = run.stderr.rindex(b"}") + 1
        payload = json.loads(run.stderr[start:end])
        raw_i = float(payload["input_i"])
        raw_tp = float(payload["input_tp"])
        lufs = round(raw_i, 2) if math.isfinite(raw_i) and raw_i > -70.0 else None
        dbtp = round(raw_tp, 2) if math.isfinite(raw_tp) else peak
        return LoudnessMetrics(lufs=lufs, dbtp=dbtp, peak_dbfs=peak, pcm_sha256=sha)

    lufs, dbtp = _scipy_bs1770_meter(padded.astype(np.float64), sample_rate)
    return LoudnessMetrics(lufs=lufs, dbtp=dbtp, peak_dbfs=peak, pcm_sha256=sha)


def estimate_f0_hz(
    segment: np.ndarray,
    sample_rate: int,
    expected_hz: float,
    search_ratio: float = 0.14,
) -> float | None:
    """Estimate fundamental pitch (Hz) with parabolic-interpolated 8x zero-padded FFT."""
    if len(segment) < round(0.08 * sample_rate):
        return None
    centered = segment - float(np.mean(segment))
    if float(np.max(np.abs(centered))) < 1e-6:
        return None

    n_fft = max(8 * sample_rate, 1 << (len(centered) + 1).bit_length())
    scale = n_fft / sample_rate
    spec = np.abs(np.fft.rfft(centered * np.hanning(len(centered)), n=n_fft))
    lo = max(1, round(scale * expected_hz * (1.0 - search_ratio)))
    hi = min(len(spec) - 2, round(scale * expected_hz * (1.0 + search_ratio)))
    if hi <= lo:
        return None

    pk = lo + int(np.argmax(spec[lo : hi + 1]))
    if spec[pk] < 0.12 * float(np.max(spec)):
        return None

    y0, y1, y2 = float(spec[pk - 1]), float(spec[pk]), float(spec[pk + 1])
    denom = y0 - 2.0 * y1 + y2
    delta = 0.5 * (y0 - y2) / denom if abs(denom) > 1e-12 else 0.0
    return (pk + delta) / scale


def spectral_profile(
    segment: np.ndarray,
    sample_rate: int,
    f0_hz: float,
) -> tuple[float, float, float, float, float, float]:
    """Return ``(h2_db, h3_db, h4_db, subharm_db, tonal_to_noise_db, centroid_hz)``."""
    centered = segment - float(np.mean(segment))
    n = len(centered)
    if n < 64 or float(np.max(np.abs(centered))) < 1e-7:
        return (-80.0, -80.0, -80.0, -80.0, 0.0, 0.0)

    n_fft = max(65_536, 1 << (n - 1).bit_length())
    mag = np.abs(np.fft.rfft(centered * np.hanning(n), n=n_fft))
    freqs = np.fft.rfftfreq(n_fft, d=1.0 / sample_rate)
    power = mag * mag
    total_power = float(np.sum(power))
    centroid = float(np.sum(freqs * power) / total_power) if total_power > 1e-20 else 0.0

    bin_hz = sample_rate / n_fft
    half_win = max(3, round(16.0 / bin_hz))

    def band_peak(freq: float) -> float:
        if freq <= 25.0 or freq >= 0.48 * sample_rate:
            return 1e-15
        c = round(freq / bin_hz)
        lo = max(1, c - half_win)
        hi = min(len(mag), c + half_win + 1)
        return float(np.max(mag[lo:hi])) if hi > lo else 1e-15

    h1 = max(band_peak(f0_hz), 1e-15)
    h2_db = round(20.0 * math.log10(max(band_peak(2.0 * f0_hz), 1e-15) / h1), 2)
    h3_db = round(20.0 * math.log10(max(band_peak(3.0 * f0_hz), 1e-15) / h1), 2)
    h4_db = round(20.0 * math.log10(max(band_peak(4.0 * f0_hz), 1e-15) / h1), 2)

    # Check both f0/2 and f0/3 so m=2 and m=3 overblown modes verify subharmonic rejection.
    sub_candidates = [band_peak(f0_hz / 2.0), band_peak(f0_hz / 3.0)]
    sub_db = round(20.0 * math.log10(max(*sub_candidates, 1e-15) / h1), 2)

    # Tonal-to-noise ratio: energy inside first 6 harmonic bins vs broadband 200..7000 Hz residual.
    band_mask = (freqs >= 200.0) & (freqs <= min(7000.0, 0.45 * sample_rate))
    harmonic_mask = np.zeros_like(band_mask)
    for mult in range(1, 7):
        hf = mult * f0_hz
        if hf < 0.46 * sample_rate:
            harmonic_mask |= np.abs(freqs - hf) <= 28.0
    tonal_energy = float(np.sum(power[band_mask & harmonic_mask]))
    noise_energy = float(np.sum(power[band_mask & (~harmonic_mask)]))
    tnr_db = round(10.0 * math.log10(max(tonal_energy, 1e-18) / max(noise_energy, 1e-18)), 2)

    return (h2_db, h3_db, h4_db, sub_db, tnr_db, round(centroid, 1))


def _measure_note(
    index: int,
    note: FluteNote,
    audio: np.ndarray,
    steps: np.ndarray,
    sr: int,
) -> NoteMetrics:
    """Measure pitch, drift, harmonics, attack time, and seam continuity of one note."""
    effective_midi = note.midi + (12.0 if note.overblow_octave else 0.0)
    target_hz = 440.0 * (2.0 ** ((effective_midi - 69.0) / 12.0))

    start = max(0, min(len(audio) - 1, round(note.onset_seconds * sr)))
    eff_dur = (
        max(0.045, 0.58 * note.duration_seconds)
        if note.articulation == "staccato"
        else note.duration_seconds
    )
    end = max(start + 1, min(len(audio), round((note.onset_seconds + eff_dur) * sr)))
    gate = audio[start:end]

    rms_val = float(np.sqrt(np.mean(gate * gate))) if len(gate) else 0.0
    pk_val = float(np.max(np.abs(gate))) if len(gate) else 0.0

    # Attack rise: first ~5 ms block exceeding 30% of peak block RMS (unjoined attacks).
    block_w = max(16, round(0.005 * sr))
    n_blocks = len(gate) // block_w
    attack_ms: float | None = None
    if not note.joined and n_blocks >= 2:
        blocks = gate[: n_blocks * block_w].reshape(n_blocks, block_w)
        b_rms = np.sqrt(np.mean(blocks * blocks, axis=1))
        hits = np.flatnonzero(b_rms > max(1e-6, 0.30 * float(np.max(b_rms))))
        if hits.size:
            attack_ms = round(float(hits[0] * block_w * 1000.0 / sr), 2)

    # Boundary seam smoothness ratio against 10 ms neighborhood slopes.
    win = max(8, round(0.010 * sr))
    seam_ratios: list[float] = []
    for k in (start, min(len(steps) - 1, end)):
        left = float(np.max(steps[max(0, k - win) : k])) if k > 0 else 0.0
        right = (
            float(np.max(steps[k + 1 : min(len(steps), k + win + 1)]))
            if k + 1 < len(steps)
            else 0.0
        )
        seam_ratios.append(float(steps[k]) / max(1e-10, left, right))
    seam_ratio = round(max(seam_ratios), 4)

    # Trim attack and release margins before steady-state pitch & harmonic analysis.
    trim = min(round(0.085 * sr), len(gate) // 4)
    steady = gate[trim : len(gate) - trim] if len(gate) - 2 * trim >= round(0.08 * sr) else gate

    f0 = estimate_f0_hz(steady, sr, target_hz)
    cents: float | None = None
    drift: float | None = None
    h2: float | None = None
    h3: float | None = None
    h4: float | None = None
    sub_db: float | None = None
    tnr_db: float | None = None

    if f0 is not None and f0 > 0.0:
        cents = round(1200.0 * math.log2(f0 / target_hz), 2)
        half = len(steady) // 2
        if half >= round(0.08 * sr):
            f_early = estimate_f0_hz(steady[:half], sr, target_hz)
            f_late = estimate_f0_hz(steady[half:], sr, target_hz)
            if f_early and f_late:
                drift = round(1200.0 * math.log2(f_late / f_early), 2)
        h2, h3, h4, sub_db, tnr_db, centroid = spectral_profile(steady, sr, f0)
    else:
        _, _, _, _, tnr_db, centroid = spectral_profile(steady, sr, target_hz)

    return NoteMetrics(
        index=index,
        midi=note.midi,
        joined=note.joined,
        target_hz=round(target_hz, 3),
        measured_hz=round(f0, 3) if f0 is not None else None,
        cents_error=cents,
        drift_cents=drift,
        attack_ms=attack_ms,
        rms_dbfs=dbfs(rms_val),
        peak_dbfs=dbfs(pk_val),
        h2_rel_db=h2,
        h3_rel_db=h3,
        h4_rel_db=h4,
        subharmonic_rel_db=sub_db,
        tonal_to_noise_db=tnr_db,
        centroid_hz=centroid,
        boundary_step_ratio=seam_ratio,
    )


def evaluate_render(score: FluteScore, audio: np.ndarray) -> RenderReport:
    """Audit a synthesized concert-flute buffer against ``score``."""
    sr = score.sample_rate
    non_finite = int(np.sum(~np.isfinite(audio)))
    safe = np.nan_to_num(audio, nan=0.0, posinf=0.0, neginf=0.0)
    clipped = int(np.sum(np.abs(safe) >= 1.0))
    peak_lin = float(np.max(np.abs(safe))) if len(safe) else 0.0
    dc = float(np.mean(safe)) if len(safe) else 0.0

    first_on = max(0, round(score.notes[0].onset_seconds * sr))
    last_off = min(len(safe), round(score.notes[-1].end_seconds * sr))
    active = safe[first_on:last_off] if last_off > first_on else safe
    active_rms = float(np.sqrt(np.mean(active * active))) if len(active) else 0.0

    tail = safe[last_off:]
    tail_rms = float(np.sqrt(np.mean(tail * tail))) if len(tail) else 0.0
    tail_100 = safe[-max(1, sr // 10) :]
    last_100_pk = float(np.max(np.abs(tail_100))) if len(tail_100) else 0.0

    above_60 = np.flatnonzero(np.abs(tail) >= 1e-3)
    decay_ms = round(float((above_60[-1] + 1) * 1000.0 / sr), 2) if above_60.size else 0.0

    steps = np.abs(np.diff(safe, prepend=0.0))
    note_reports = tuple(
        _measure_note(idx, note, safe, steps, sr) for idx, note in enumerate(score.notes)
    )

    return RenderReport(
        title=score.title,
        sample_rate=sr,
        duration_seconds=round(len(safe) / sr, 4),
        non_finite_count=non_finite,
        clipped_count=clipped,
        peak_linear=round(peak_lin, 6),
        peak_dbfs=dbfs(peak_lin),
        active_rms_dbfs=dbfs(active_rms),
        dc_offset=round(dc, 8),
        tail_rms_dbfs=dbfs(tail_rms),
        last_100ms_dbfs=dbfs(last_100_pk),
        tail_above_minus60_ms=decay_ms,
        pcm_sha256=pcm_float32_sha256(safe),
        notes=note_reports,
    )
