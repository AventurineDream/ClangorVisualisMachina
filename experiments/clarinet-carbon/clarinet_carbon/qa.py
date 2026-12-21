"""Deterministic acoustic QA measurements for clarinet-carbon renders.

Evaluates pitch accuracy, intra-note pitch drift, odd/even harmonic balance,
spectral centroid, peak/clipping headroom, non-finite samples, DC offset,
post-release tail decay, and register-break transition settling.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

import numpy as np

from .adapter import ClarinetNote, ClarinetScore


@dataclass(frozen=True, slots=True)
class NoteMetrics:
    """Measured acoustic behavior of one rendered clarinet note."""

    index: int
    midi: float
    target_hz: float
    measured_hz: float
    cents_error: float
    drift_cents: float
    rms_dbfs: float
    peak_dbfs: float
    h2_rel_db: float
    h3_rel_db: float
    h5_rel_db: float
    centroid_hz: float


@dataclass(frozen=True, slots=True)
class BreakTransitionMetrics:
    """Settling behavior across a legato chalumeau/throat <-> clarion break."""

    from_midi: float
    to_midi: float
    boundary_seconds: float
    settle_ms: float
    subharmonic_rel_db: float


@dataclass(frozen=True, slots=True)
class RenderReport:
    """Full signal-level QA report for one rendered WAV file."""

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
    tail_decay_to_minus60_ms: float
    notes: tuple[NoteMetrics, ...]
    break_transitions: tuple[BreakTransitionMetrics, ...]

    def to_dict(self) -> dict[str, object]:
        """Return JSON-serializable dictionary representation."""
        return asdict(self)


def _dbfs(linear: float, floor: float = 1e-12) -> float:
    """Convert linear amplitude or RMS to dBFS with a finite floor."""
    return 20.0 * math.log10(max(abs(linear), floor))


def estimate_f0_hz(
    segment: np.ndarray,
    sample_rate: int,
    fmin: float = 75.0,
    fmax: float = 2400.0,
) -> float:
    """Estimate fundamental frequency (Hz) via parabolic-interpolated autocorrelation.

    Selecting the earliest lag peak above 82% of the search-band maximum prevents
    octave/twelfth subharmonic lag errors on odd-harmonic cylindrical waveforms.
    """
    if len(segment) < 64:
        return 0.0
    centered = segment - float(np.mean(segment))
    if float(np.max(np.abs(centered))) < 1e-6:
        return 0.0

    n = len(centered)
    n_fft = 1 << (2 * n - 1).bit_length()
    spec = np.fft.rfft(centered, n=n_fft)
    acf = np.fft.irfft(spec * np.conj(spec), n=n_fft)[:n]
    if acf[0] <= 1e-15:
        return 0.0
    acf = acf / acf[0]

    min_lag = max(2, int(sample_rate / fmax))
    max_lag = min(n - 3, int(sample_rate / fmin))
    if max_lag <= min_lag + 2:
        return 0.0

    region = acf[min_lag : max_lag + 1]
    peak_val = float(np.max(region))
    if peak_val < 0.25:
        return 0.0

    threshold = 0.82 * peak_val
    chosen = min_lag + int(np.argmax(region))
    for idx in range(1, len(region) - 1):
        val = float(region[idx])
        if val >= threshold and val > region[idx - 1] and val >= region[idx + 1]:
            chosen = min_lag + idx
            break

    y0 = float(acf[chosen - 1])
    y1 = float(acf[chosen])
    y2 = float(acf[chosen + 1])
    denom = y0 - 2.0 * y1 + y2
    delta = 0.5 * (y0 - y2) / denom if abs(denom) > 1e-12 else 0.0
    lag = chosen + max(-0.5, min(0.5, delta))
    return sample_rate / lag if lag > 0.0 else 0.0


def _harmonic_levels(
    segment: np.ndarray, sample_rate: int, f0_hz: float
) -> tuple[float, float, float, float]:
    """Measure relative H2/H1, H3/H1, H5/H1 (dB) and power spectral centroid (Hz)."""
    if len(segment) < 64 or f0_hz <= 0.0:
        return (-120.0, -120.0, -120.0, 0.0)
    win = np.hanning(len(segment))
    spec = np.abs(np.fft.rfft(segment * win))
    freqs = np.fft.rfftfreq(len(segment), d=1.0 / sample_rate)
    power = spec * spec
    centroid = float(np.sum(freqs * power) / max(float(np.sum(power)), 1e-18))

    nyq = 0.5 * sample_rate
    search_hz = max(18.0, 0.06 * f0_hz)

    def partial_amp(mult: float) -> float:
        target = mult * f0_hz
        if target >= nyq - search_hz:
            return 1e-12
        mask = np.abs(freqs - target) <= search_hz
        return float(np.max(spec[mask])) if np.any(mask) else 1e-12

    h1 = max(partial_amp(1.0), 1e-12)
    h2_db = _dbfs(partial_amp(2.0) / h1)
    h3_db = _dbfs(partial_amp(3.0) / h1)
    h5_db = _dbfs(partial_amp(5.0) / h1)
    return (h2_db, h3_db, h5_db, centroid)


def _measure_note(
    idx: int, note: ClarinetNote, samples: np.ndarray, sample_rate: int
) -> NoteMetrics:
    """Measure steady-state pitch, drift, level, and harmonics of one note."""
    target_hz = 440.0 * (2.0 ** ((note.midi - 69.0) / 12.0))
    gate = note.gate_seconds
    # Trim attack and pre-release margins so pitch reflects steady oscillation.
    pad_in = min(0.055, 0.22 * gate)
    pad_out = min(0.035, 0.18 * gate)
    s0 = max(0, round((note.onset_seconds + pad_in) * sample_rate))
    s1 = min(len(samples), round((note.onset_seconds + gate - pad_out) * sample_rate))
    if s1 <= s0 + 64:
        s0 = max(0, round(note.onset_seconds * sample_rate))
        s1 = min(len(samples), round((note.onset_seconds + gate) * sample_rate))

    seg = samples[s0:s1]
    f0 = estimate_f0_hz(seg, sample_rate)
    cents_err = 1200.0 * math.log2(f0 / target_hz) if f0 > 0.0 else float("nan")

    # Drift compares the first half against the second half of the steady window.
    mid = len(seg) // 2
    if mid >= 256:
        f_early = estimate_f0_hz(seg[:mid], sample_rate)
        f_late = estimate_f0_hz(seg[mid:], sample_rate)
        drift = 1200.0 * math.log2(f_late / f_early) if f_early > 0.0 and f_late > 0.0 else 0.0
    else:
        drift = 0.0

    rms = float(np.sqrt(np.mean(seg * seg))) if len(seg) else 0.0
    peak = float(np.max(np.abs(seg))) if len(seg) else 0.0
    h2_db, h3_db, h5_db, centroid = _harmonic_levels(seg, sample_rate, f0 if f0 > 0 else target_hz)

    return NoteMetrics(
        index=idx,
        midi=note.midi,
        target_hz=round(target_hz, 3),
        measured_hz=round(f0, 3),
        cents_error=round(cents_err, 2),
        drift_cents=round(drift, 2),
        rms_dbfs=round(_dbfs(rms), 2),
        peak_dbfs=round(_dbfs(peak), 2),
        h2_rel_db=round(h2_db, 2),
        h3_rel_db=round(h3_db, 2),
        h5_rel_db=round(h5_db, 2),
        centroid_hz=round(centroid, 1),
    )


def _measure_break_transition(
    prev_note: ClarinetNote,
    curr_note: ClarinetNote,
    samples: np.ndarray,
    sample_rate: int,
) -> BreakTransitionMetrics:
    """Measure pitch-lock time and subharmonic residual across the 68.5 register break."""
    target_hz = 440.0 * (2.0 ** ((curr_note.midi - 69.0) / 12.0))
    boundary_s = curr_note.onset_seconds
    win_frames = max(256, round(0.032 * sample_rate))
    hop_frames = max(32, round(0.004 * sample_rate))
    start_f = round(boundary_s * sample_rate)
    max_search_f = min(
        len(samples) - win_frames,
        start_f + round(min(0.25, 0.8 * curr_note.gate_seconds) * sample_rate),
    )

    settle_ms = 250.0
    for pos in range(start_f, max_search_f + 1, hop_frames):
        f_est = estimate_f0_hz(samples[pos : pos + win_frames], sample_rate)
        if f_est > 0.0 and abs(1200.0 * math.log2(f_est / target_hz)) <= 15.0:
            settle_ms = 1000.0 * (pos - start_f) / sample_rate
            break

    # Measure residual m=1 subharmonic (f_target / 3) after settling on a clarion note.
    steady_0 = min(len(samples), start_f + round(0.06 * sample_rate))
    steady_1 = min(len(samples), start_f + round(min(0.35, curr_note.gate_seconds) * sample_rate))
    sub_db = -120.0
    if steady_1 > steady_0 + 128 and curr_note.midi >= 68.5:
        seg = samples[steady_0:steady_1]
        spec = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
        freqs = np.fft.rfftfreq(len(seg), d=1.0 / sample_rate)
        bw = max(18.0, 0.05 * target_hz)
        m_fund = np.abs(freqs - target_hz) <= bw
        m_sub = np.abs(freqs - (target_hz / 3.0)) <= bw
        a_fund = float(np.max(spec[m_fund])) if np.any(m_fund) else 1e-12
        a_sub = float(np.max(spec[m_sub])) if np.any(m_sub) else 1e-12
        sub_db = _dbfs(a_sub / max(a_fund, 1e-12))

    return BreakTransitionMetrics(
        from_midi=prev_note.midi,
        to_midi=curr_note.midi,
        boundary_seconds=round(boundary_s, 4),
        settle_ms=round(settle_ms, 1),
        subharmonic_rel_db=round(sub_db, 2),
    )


def analyze_render(score: ClarinetScore, samples: np.ndarray) -> RenderReport:
    """Compute a complete deterministic signal QA report for ``samples``."""
    sr = score.sample_rate
    finite_mask = np.isfinite(samples)
    non_finite_count = int(len(samples) - int(np.count_nonzero(finite_mask)))
    clean = np.where(finite_mask, samples, 0.0)

    clipped_count = int(np.count_nonzero(np.abs(clean) >= 1.0))
    peak_lin = float(np.max(np.abs(clean))) if len(clean) else 0.0
    dc_offset = float(np.mean(clean)) if len(clean) else 0.0

    last_note_end_s = max(n.onset_seconds + n.duration_seconds for n in score.notes)
    last_end_f = min(len(clean), round(last_note_end_s * sr))
    active_seg = clean[:last_end_f] if last_end_f > 0 else clean
    active_rms = float(np.sqrt(np.mean(active_seg * active_seg))) if len(active_seg) else 0.0

    tail_frames = min(len(clean), max(1, round(0.10 * sr)))
    tail_seg = clean[-tail_frames:]
    tail_rms = float(np.sqrt(np.mean(tail_seg * tail_seg))) if len(tail_seg) else 0.0

    # Measure time after final note end until 10 ms sliding RMS stays below -60 dBFS (1e-3).
    win = max(1, round(0.010 * sr))
    post = clean[last_end_f:]
    decay_ms = 0.0
    if len(post) >= win:
        sq = np.convolve(post * post, np.ones(win) / win, mode="valid")
        above = np.nonzero(np.sqrt(np.maximum(sq, 0.0)) > 1e-3)[0]
        if len(above) > 0:
            decay_ms = 1000.0 * float(above[-1] + win) / sr

    note_metrics = tuple(
        _measure_note(idx, note, clean, sr) for idx, note in enumerate(score.notes)
    )

    breaks: list[BreakTransitionMetrics] = []
    for idx in range(1, len(score.notes)):
        prev_n = score.notes[idx - 1]
        curr_n = score.notes[idx]
        crosses_break = (prev_n.midi < 68.5 <= curr_n.midi) or (curr_n.midi < 68.5 <= prev_n.midi)
        contiguous = (
            abs(curr_n.onset_seconds - (prev_n.onset_seconds + prev_n.duration_seconds)) < 0.02
        )
        if crosses_break and contiguous and curr_n.articulation == "legato":
            breaks.append(_measure_break_transition(prev_n, curr_n, clean, sr))

    return RenderReport(
        title=score.title,
        sample_rate=sr,
        duration_seconds=round(len(clean) / sr, 4),
        non_finite_count=non_finite_count,
        clipped_count=clipped_count,
        peak_linear=round(peak_lin, 5),
        peak_dbfs=round(_dbfs(peak_lin), 2),
        active_rms_dbfs=round(_dbfs(active_rms), 2),
        dc_offset=round(dc_offset, 7),
        tail_rms_dbfs=round(_dbfs(tail_rms), 2),
        tail_decay_to_minus60_ms=round(decay_ms, 1),
        notes=note_metrics,
        break_transitions=tuple(breaks),
    )
