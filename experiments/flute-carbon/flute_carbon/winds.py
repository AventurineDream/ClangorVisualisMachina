"""Independent three-voice woodwind ensemble bed for flute mix evaluation (#99).

Synthesizes a deterministic clarinet, alto reed, and bass-clarinet accompaniment
from ``scores/winds_backing.toml`` with an independent RNG stream so matched
flute variations can be auditioned both in isolation and against the winds.
"""

from __future__ import annotations

import math
import tomllib
from pathlib import Path

import numpy as np
from scipy import signal

from .adapter import FluteScore

# Each profile stores harmonic ratios, harmonic weights, lowpass cutoff (Hz), and breath noise gain.
_VOICE_PROFILES: dict[str, tuple[tuple[float, ...], tuple[float, ...], float, float]] = {
    "clarinet": (
        (1.0, 2.0, 3.0, 4.0, 5.0, 7.0),
        (1.0, 0.05, 0.68, 0.06, 0.30, 0.16),
        3400.0,
        0.025,
    ),
    "alto_wind": ((1.0, 2.0, 3.0, 4.0, 5.0), (1.0, 0.64, 0.38, 0.22, 0.12), 2900.0, 0.030),
    "bass_clarinet": (
        (1.0, 2.0, 3.0, 4.0, 5.0, 7.0),
        (1.0, 0.06, 0.54, 0.04, 0.32, 0.14),
        1750.0,
        0.022,
    ),
}


def _ease(x: np.ndarray) -> np.ndarray:
    """Vectorized cubic Hermite smoothstep on ``[0, 1]``."""
    u = np.clip(x, 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def render_winds_backing(score: FluteScore, backing_toml: Path) -> np.ndarray:
    """Render the woodwind trio bed aligned to ``score``'s tempo, rate, and length."""
    data = tomllib.loads(backing_toml.read_text(encoding="utf-8"))
    sr = score.sample_rate
    total_frames = max(1, round(score.total_seconds * sr))
    bed = np.zeros(total_frames, dtype=np.float64)
    sec_per_beat = 60.0 / score.tempo

    rng = np.random.default_rng([score.seed, 9955])
    master_level = float(data.get("level", 0.34))

    for voice_name, (ratios, weights, cutoff_hz, air_gain) in _VOICE_PROFILES.items():
        events = data.get(voice_name, [])
        if not isinstance(events, list):
            raise ValueError(f"winds backing {voice_name!r} must be a list of note tables")
        sos_body = signal.butter(2, min(cutoff_hz, 0.43 * sr), btype="lowpass", fs=sr, output="sos")
        sos_air = signal.butter(
            2, [550.0, min(4200.0, 0.43 * sr)], btype="bandpass", fs=sr, output="sos"
        )

        for ev in events:
            beat = float(ev["beat"])
            beats = float(ev["beats"])
            midi = float(ev["midi"])
            vel = float(ev.get("velocity", 0.50))

            onset_s = beat * sec_per_beat
            dur_s = beats * sec_per_beat
            rel_s = 0.14
            n_frames = max(16, round((dur_s + rel_s) * sr))
            start_idx = round(onset_s * sr)
            if start_idx >= total_frames:
                continue

            t = np.arange(n_frames, dtype=np.float64) / sr
            f0 = 440.0 * (2.0 ** ((midi - 69.0) / 12.0))

            # Gentle delayed woodwind breath vibrato.
            vib_gate = _ease((t - 0.24) / 0.28)
            vib = 0.09 * vib_gate * np.sin(2.0 * math.pi * 4.9 * t)
            inst_hz = f0 * (2.0 ** (vib / 12.0))
            phase = 2.0 * math.pi * np.cumsum(inst_hz) / sr

            arch = 0.82 + 0.18 * np.sin(math.pi * np.clip(t / max(dur_s, 1e-3), 0.0, 1.0))
            tone = np.zeros(n_frames, dtype=np.float64)
            for ratio, weight in zip(ratios, weights, strict=True):
                if f0 * ratio >= 0.45 * sr:
                    continue
                dyn_w = 1.0 if ratio == 1.0 else (0.55 + 0.65 * vel)
                tone += weight * dyn_w * np.sin(ratio * phase)

            shaped = signal.sosfilt(sos_body, tone)
            breath_nz = signal.sosfilt(sos_air, rng.standard_normal(n_frames))
            env = _ease(t / 0.055) * _ease((dur_s + rel_s - t) / rel_s) * arch
            voice_sig = master_level * (vel**1.2) * env * (shaped + air_gain * breath_nz)

            end_idx = min(total_frames, start_idx + n_frames)
            bed[start_idx:end_idx] += voice_sig[: end_idx - start_idx]

    return bed
