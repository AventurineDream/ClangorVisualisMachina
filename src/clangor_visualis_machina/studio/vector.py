"""Parallax, four phase-locked sources on a continuous two-axis pad."""

import numpy as np
from scipy.ndimage import uniform_filter1d

from .arrangement import bounded
from .performance import pitch_path, values, velocity_path
from .subtractive import _env
from .wavetable import _stage

KNOBS = ("x", "y")
SOURCES = {
    "ember": [1, 0.19, 0.07],
    "pipe": [0.82, 0, 0.67, 0, 0.36, 0, 0.12, 0, 0.06],
    "ice": [0.51, 0.14, 0, 0.54, 0, 0.11, 0, 0.31, 0, 0, 0.17, 0.1],
    "wire": [1 / n**0.72 for n in range(1, 33)],
    "choir": [0.54, 0.36, 0.18, 0.28, 0.53, 0.49, 0.16, 0.06, 0, 0.07],
    "organ": [0.8, 1, 0.23, 0.33, 0, 0.18, 0, 0.08],
}
DEFAULT = ["ember", "pipe", "ice", "wire"]
RANGES = dict(
    x=(0, 1, 0.5),
    y=(0, 1, 0.5),
    spread=(0, 1, 0.56),
    under=(0, 1, 0),
    attack=(0.002, 5, 0.075),
    decay=(0.005, 5, 0.44),
    sustain=(0, 1, 0.76),
    release=(0.01, 6, 0.65),
)
SIZE = 4096


def validate(patch):
    """Identify the corner or setting to correct before rendering."""
    if not isinstance(patch, dict):
        raise ValueError("expected a vector synth table")
    for key, v in patch.items():
        if key == "corners":
            if not isinstance(v, list) or len(v) != 4:
                raise ValueError("synth.corners needs four sources, bottom row first")
            for i, src in enumerate(v):
                if isinstance(src, str) and src in SOURCES:
                    continue
                if not (
                    isinstance(src, list)
                    and 1 <= len(src) <= 32
                    and all(bounded(a, 0, 1) for a in src)
                    and src[0] >= 0.001
                ):
                    raise ValueError(
                        f"synth.corners[{i}] needs one of {', '.join(SOURCES)} or "
                        "1 to 32 amplitudes in [0,1] starting at 0.001 or more"
                    )
        elif key in RANGES:
            lo, hi, _ = RANGES[key]
            if not bounded(v, lo, hi):
                raise ValueError(f"synth.{key} needs a value in [{lo}, {hi}]")
        else:
            raise ValueError(f"unknown vector setting {key!r}")


def settings(patch):
    """Return fresh editable settings with all defaults filled in."""
    validate(patch)
    return {"corners": DEFAULT.copy(), **{k: r[2] for k, r in RANGES.items()}, **patch}


def _tables(corners, top, rate):
    # Limit partials for the highest key across a glide. Switching tables
    # during a pitch sweep would make the crossing audible.
    spectra = np.zeros((4, 32))
    for i, src in enumerate(corners):
        amps = SOURCES[src] if isinstance(src, str) else src
        spectra[i, : len(amps)] = amps
    h = np.arange(1, 33)
    spectra[:, 1:] *= np.clip((0.47 - h[1:] * top / rate) / 0.07, 0, 1)
    spectra /= np.linalg.norm(spectra, axis=1, keepdims=True)
    # All four oscillators share the same phase for a given harmonic.
    bins = np.zeros((4, SIZE // 2 + 1), dtype=complex)
    bins[:, 1:33] = spectra * np.exp(-1j * (0.19 * h * (h - 1) + np.pi / 2))
    waves = np.fft.irfft(bins, axis=1) * (SIZE / 2)
    return np.pad(waves, ((0, 0), (0, 1)), mode="wrap"), spectra @ spectra.T


def _pad(phase, x, y, tables, gram):
    # Bilinear gain alone dips for unrelated corners. Account for shared
    # partials too, so four identical sources stay exactly the same level.
    weights = np.stack(((1 - x) * (1 - y), x * (1 - y), (1 - x) * y, x * y))
    weights = weights / np.sqrt(np.sum(weights * (gram @ weights), axis=0))
    pos = (phase % 1) * SIZE
    idx = pos.astype(int)
    return np.sum(
        weights * (tables[:, idx] * (1 - (pos - idx)) + tables[:, idx + 1] * (pos - idx)), axis=0
    )


def voice(note, rate):
    """Read the pad without retriggering during direction or pitch changes."""
    p = settings(note.synth or {})
    t = np.arange(round(rate * (note.gate + p["release"]))) / rate
    key = (
        pitch_path(note.line, t).astype(float)
        if note.line and note.line.steps
        else np.full_like(t, note.sounding_midi)
    )
    if note.glide_from is not None or note.articulation == "slide":
        start = note.glide_from if note.glide_from is not None else note.midi - 2
        key += (start - note.sounding_midi) * np.maximum(0, 1 - t / note.glide_seconds) ** 2
    key += (
        note.vibrato_depth
        * np.sin(2 * np.pi * note.vibrato_rate * t)
        * np.clip((t - note.vibrato_delay) / 0.08, 0, 1)
    )
    hz = 440 * np.exp2((key - 69) / 12)
    tables, gram = _tables(p["corners"], hz.max(), rate)
    phase = np.cumsum(hz) / rate
    lanes = dict(values(note, t))
    x, y = (np.broadcast_to(lanes.get(k, p[k]), t.shape) for k in KNOBS)
    # Limit stereo phase to keep the fundamental in mono. Use the opening
    # pitch throughout so a connected key change cannot jump the read head.
    side = (
        p["spread"]
        * min(0.09, 0.00023 * hz[0])
        * np.sin(2 * np.pi * (0.23 * t + note.midi * 0.618))
    )

    def rank(scale, bank, correlation):
        stereo = np.empty((len(t), 2))
        for start in range(0, len(t), 16384):
            s = slice(start, start + 16384)
            for channel, sign in enumerate((-1, 1)):
                position = scale * (phase[s] + sign * side[s])
                stereo[s, channel] = _pad(position, x[s], y[s], bank, correlation)
        return stereo

    stereo = rank(1, tables, gram)
    if p["under"] and hz.max() > 590:
        # Support high keys with a quieter octave rank on the same path.
        # The 12 ms glide on its gain also covers instantaneous key changes.
        u = np.clip(np.log2(hz / 590) / 1.25, 0, 1)
        gain = uniform_filter1d(u * u * (3 - 2 * u), max(1, round(rate * 0.012)), mode="nearest")
        gain *= 0.68 * p["under"]
        low, low_gram = _tables(p["corners"], hz.max() / 2, rate)
        stereo += gain[:, None] * rank(0.5, low, low_gram)
        stereo /= np.sqrt(1 + gain[:, None] ** 2)
    amp = 0.215 * velocity_path(note, t) ** 1.15 * _env(t, note.gate, p, "")
    amp[-1] = 0
    return _stage(note, stereo * amp[:, None], rate)
