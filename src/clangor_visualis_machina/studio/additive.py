"""Filigree, a playable bank of individually decaying sinusoidal partials."""

import numpy as np

from .arrangement import bounded
from .performance import pitch_path, values, velocity_path
from .subtractive import _env
from .wavetable import _stage

KNOBS = ("bright", "focus", "hollow", "drift")
# Ratio, amplitude and relative decay rate. Rows can be replaced in a member preset.
BANKS = {
    "pad": [(n, 0.76 * n**-1.22, 0.0) for n in range(1, 17)]
    + [(n * (1.003 if n % 2 else 0.997), 0.43 * n**-1.12, 0.05) for n in range(1, 17)],
    "bell": [
        (1, 1, 0.65),
        (1.004, 0.34, 1.1),
        (1.499, 0.13, 1.3),
        (2.01, 0.41, 1.7),
        (2.73, 0.53, 1.1),
        (3.81, 0.31, 2.9),
        (4.22, 0.45, 1.38),
        (5.44, 0.32, 4.7),
        (6.78, 0.29, 2.8),
        (8.94, 0.17, 8),
        (11.15, 0.12, 11),
        (13.1, 0.09, 14),
    ],
    "bass": [(n, n**-0.82, (n - 1) * 0.035) for n in range(1, 33)],
}
MODELS = {
    "pad": dict(
        attack=0.22,
        decay=0.72,
        sustain=0.83,
        release=1.14,
        bright=0.55,
        focus=0.38,
        hollow=0.34,
        drift=0.52,
    ),
    "bell": dict(
        attack=0.003,
        decay=0.27,
        sustain=0.54,
        release=1.9,
        bright=0.59,
        focus=0.25,
        hollow=0,
        drift=0.12,
    ),
    "bass": dict(
        attack=0.006,
        decay=0.26,
        sustain=0.69,
        release=0.14,
        bright=0.47,
        focus=0.31,
        hollow=0.12,
        drift=0.08,
    ),
}
LIMITS = {
    **dict.fromkeys(KNOBS, (0, 1)),
    "attack": (0.002, 5),
    "decay": (0.005, 6),
    "sustain": (0, 1),
    "release": (0.01, 6),
}


def validate(patch):
    """Require finite, bounded data, including hand-authored partial rows."""
    if not isinstance(patch, dict):
        raise ValueError("expected an additive synth table")
    for k, v in patch.items():
        if k == "model":
            if not isinstance(v, str) or v not in MODELS:
                raise ValueError("synth.model needs pad, bell or bass")
        elif k == "partials":
            if not isinstance(v, list) or not 1 <= len(v) <= 32:
                raise ValueError("synth.partials needs 1 to 32 [ratio, level, decay] rows")
            for i, row in enumerate(v):
                if not (
                    isinstance(row, list)
                    and len(row) == 3
                    and bounded(row[0], 0.25, 48)
                    and bounded(row[1], 0, 1)
                    and bounded(row[2], 0, 50)
                ):
                    raise ValueError(
                        f"synth.partials[{i}] needs ratio 0.25-48, level 0-1, decay 0-50"
                    )
            if v[0][0] != 1 or not v[0][1]:
                raise ValueError("synth.partials[0] needs a sounding fundamental at ratio 1")
        elif k in LIMITS:
            lo, hi = LIMITS[k]
            if not bounded(v, lo, hi):
                raise ValueError(f"synth.{k} needs a number in [{lo}, {hi}]")
        else:
            raise ValueError(f"unknown additive setting {k!r}")


def settings(patch):
    """Resolve a named bank plus optional envelope and partial overrides."""
    validate(patch)
    model = patch.get("model", "pad")
    return MODELS[model] | {"partials": BANKS[model]} | patch


def voice(note, rate):
    """Keep oscillator phase through pitch bends and fade partials before Nyquist."""
    p = settings(note.synth or {})
    t = np.arange(round((note.gate + p["release"]) * rate)) / rate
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
    phase = (2 * np.pi / rate) * np.cumsum(hz)
    lanes = dict(values(note, t))
    bright, focus, hollow, drift = (lanes.get(k, p[k]) for k in KNOBS)
    center = 0.8 + 4.0 * focus
    audio = np.zeros((len(t), 2))
    # Use the highest pitch of a connected line to keep upper partials from
    # switching abruptly on a key change. The partial bank never exceeds 32.
    top = hz.max() / rate
    for i, (ratio, level, loss) in enumerate(p["partials"]):
        edge = np.clip((0.46 - top * ratio) / 0.075, 0, 1)
        if not edge or not level:
            continue
        gain = level * edge * edge * (3 - 2 * edge)
        angle = ratio * phase + i * 2.39996
        if i:
            # Move one resonant band in log frequency. Keep the root steady.
            octave = np.log2(ratio)
            band = np.exp(-3.7 * (octave - center) ** 2)
            gain = gain * (0.15 + 1.5 * bright) * (0.32 + 1.48 * band)
            if round(ratio) % 2 == 0:
                gain = gain * (1 - 0.94 * hollow)
            angle += drift * 1.4 * np.sin(t * (1.45 + 0.51 * (i % 5)) + i * 1.93)
        if loss:
            gain = gain * np.exp(-loss * t)
        # Opposed partials add width while the fundamental stays in the center.
        side = drift * 0.82 * np.sin(i * 1.79)
        audio[:, 0] += gain * np.sin(angle - side)
        audio[:, 1] += gain * np.sin(angle + side)
    amp = 0.19 * _env(t, note.gate, p, "") * velocity_path(note, t) ** 1.1
    amp[-1] = 0
    return _stage(note, audio * amp[:, None], rate)
