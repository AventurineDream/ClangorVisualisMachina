"""Nightjar • a pressure-driven reed and a reduced conical bore for Studio."""

from dataclasses import dataclass

import numpy as np
from scipy import signal

from .arrangement import bounded
from .performance import pitch_path, values, velocity_path
from .wavetable import _stage


@dataclass(frozen=True)
class Horn:
    """Concert compass, vent change, reed resonance, radiation bands and response."""

    low: int
    high: int
    vent: int
    reed: float
    throat: float
    bell: float
    rise: float
    air: float


# Voicing parameters are design choices. The model stops short of altissimo.
HORNS = {
    "alto": Horn(49, 81, 65, 3400, 890, 2420, 0.030, 0.52),
    "tenor": Horn(42, 74, 58, 2750, 590, 1660, 0.044, 0.67),
    "baritone": Horn(36, 69, 52, 2130, 460, 1370, 0.056, 0.63),
    "bass": Horn(30, 62, 46, 1720, 310, 1040, 0.069, 0.60),
}
DEFAULT = dict(
    breath=0.8, embouchure=0.5, tongue=0.55, bend=0.5, air=0.32, vibrato=0.28, growl=0.085
)
KNOBS = tuple(DEFAULT)
RELEASE = 0.16
STEADY_AIR = 10 ** (-1.5 / 20)


def validate(p):
    """Allow static controls in a reusable preset and dynamic ones on the phrase."""
    if not isinstance(p, dict):
        raise ValueError("use synth.model and optional sax controls")
    for name, value in p.items():
        if name == "model":
            if not isinstance(value, str) or value not in HORNS:
                raise ValueError("synth.model needs alto, tenor, baritone or bass")
        elif name == "release":
            if not bounded(value, 0.035, 0.6):
                raise ValueError("synth.release needs 0.035 to 0.6 seconds")
        elif name in KNOBS:
            if not bounded(value, 0, 1):
                raise ValueError(f"synth.{name} needs 0 to 1")
        else:
            raise ValueError(
                f"unknown sax setting {name!r}, try model, release or {', '.join(KNOBS)}"
            )


def check_key(patch, key):
    """Reject notes outside the selected instrument in concert pitch."""
    name = (patch or {}).get("model", "tenor")
    h = HORNS[name]
    if not bounded(key, h.low, h.high):
        raise ValueError(f"{name} sax needs sounding MIDI {h.low} to {h.high}, got {key}")


def _ease(x):
    u = np.clip(x, 0, 1)
    return u * u * (3 - 2 * u)


def _modes(h, hz, key, drive, lip):
    """Sample a reed cycle at each control tick and project its flow onto the cone."""
    # The vent selects the next octave on a longer tube. Estimate the distance
    # to the first open hole with cone end corrections folded into the length.
    vent = _ease((key - h.vent + 0.9) / 0.8)
    length = 171.5 * (1 + vent) / hz
    covered = np.clip(length * (440 * 2 ** ((h.low - 69) / 12)) / 171.5, 0, 1)
    # A periodic approximation of the returning bore pressure. Reed travel
    # clips the opening, and the jet scales with the square root of pressure.
    phase = np.arange(192) * 2 * np.pi / 192
    wave = np.cos(phase) + 0.23 * np.sin(2 * phase + 0.4) - 0.065 * np.cos(3 * phase)
    drop = (0.49 + 0.25 * drive[:, None]) + (0.35 + 0.44 * drive[:, None]) * wave
    opening = np.maximum(0, 1.23 - 0.36 * lip[:, None] - drop)
    flow = opening * np.sign(drop) * np.sqrt(abs(drop))
    source = np.fft.rfft(flow, axis=1)[:, 1:49] / 96
    n = np.arange(1, 49)
    f = hz[:, None] * n
    # Relative modal losses and the pressure-dependent radiation of open
    # holes and bell. Each bank tracks concert pitch through the vent change.
    throat = h.throat * (1.15 - 0.28 * covered + 0.13 * vent)
    bell = h.bell * (0.94 + 0.19 * lip + 0.085 * drive)
    reed = h.reed * (0.8 + 0.35 * lip)
    low = np.exp(-0.5 * (np.log(f / throat[:, None]) / 0.385) ** 2)
    ring = np.exp(-0.5 * (np.log(f / bell[:, None]) / 0.245) ** 2)
    x = f / reed[:, None]
    response = 1 / (1 - x * x + 0.79j * x)
    radiation = 0.62 + 1.38 * low + (0.72 + 2.18 * drive[:, None]) * ring
    losses = np.exp(-f / (h.reed * (0.48 + 1.85 * drive[:, None] ** 2)))
    modes = source * response * radiation * losses * n**0.27
    # Direct reflection supplies the lower harmonics even below reed beating.
    # Small departures from a perfect cone scatter higher modes differently
    # as the length to the open tone hole changes.
    ripple = np.cos(n * (1.53 + covered[:, None] * 1.65) + 0.5)
    modes *= 1 + 0.43 * ripple
    modes[:, 0] -= 0.16 - 0.088 * drive
    modes[:, 1] += 0.075j
    modes[:, 2] -= 0.044 * drive
    # A broad tenor subtone, an alto edge and low-horn reed buzz give the
    # players different responses even in their shared concert register.
    if h is HORNS["tenor"]:
        modes[:, 0] *= 1.19
        modes[:, 1] *= 1.43
        modes[:, 3:] *= 0.39 + 1.1 * drive[:, None]
    elif h is HORNS["alto"]:
        modes[:, 2] *= 1.24
        modes[:, 3:] *= 1.12
    else:
        modes[:, 1] *= 0.57
        modes[:, 2] *= 1.37
        modes[:, 4:] *= 1.19
    return modes


def voice(note, rate, *, feed=None):
    """Render a continuous breath, with spectral updates at about 500 Hz."""
    p = DEFAULT | {"model": "tenor", "release": RELEASE} | (note.synth or {})
    h = HORNS[p["model"]]
    size = round((note.gate + p["release"]) * rate)
    frames = np.arange(size)
    ticks = np.unique(np.r_[frames[:: max(1, rate // 500)], size - 1])
    t = ticks / rate

    def up(x):
        return np.interp(frames, ticks, x)

    # Stable motion follows the position in the written phrase. Repeated
    # tonguings need not reset the pressure and noise to the same instant.
    seed = round(note.midi * 1000) + int(1e5 * (note.line.offset if note.line else 0))
    rng = np.random.default_rng(seed)

    def motion(speed):
        anchors = np.arange(0, t[-1] + 2 / speed, 1 / speed)
        return np.interp(t, anchors, rng.standard_normal(len(anchors)))

    lanes = dict(values(note, t))
    breath, lip, tongue, bend, air, vib, growl = (
        np.broadcast_to(lanes.get(k, p[k]), t.shape) for k in KNOBS
    )
    key = (
        pitch_path(note.line, t)
        if note.line and note.line.steps
        else np.full_like(t, note.sounding_midi)
    )
    if note.glide_from is not None or note.articulation == "slide":
        start = note.glide_from if note.glide_from is not None else note.midi - 2
        key = key + (start - note.sounding_midi) * _ease(1 - t / note.glide_seconds)
    velocity = velocity_path(note, t)
    depth = breath * (0.21 + 0.86 * velocity)
    rise_time = h.rise * (1.85 - 1.1 * tongue[0]) * (1.26 - 0.52 * depth[0])
    attack = min(rise_time, note.gate * 0.83)
    rise = _ease(t / attack)
    end = np.maximum(0, (t - note.gate) / p["release"])
    fall = _ease(1 - end)
    trem = np.sin(2 * np.pi * note.vibrato_rate * t + 0.2 * motion(2.6)) * _ease(
        (t - note.vibrato_delay) / 0.34
    )
    rasp = np.sin(2 * np.pi * 67 * t + 1.5 * motion(6)) * growl
    pressure = np.clip(
        depth
        * rise
        * fall
        * (1 + 0.036 * motion(8) + 0.018 * motion(27) + 0.11 * trem * vib + 0.19 * rasp),
        0,
        1,
    )
    if feed is not None:
        pressure, jaw = feed.at(ticks)
        trem = np.zeros_like(t)
    # Each fingering change briefly unloads the reed. Crossing the vent
    # costs more pressure than moving between two neighboring open holes.
    key_noise = np.zeros_like(t)
    if note.line and note.line.steps:
        for (_, old), (at, new) in zip(note.line.steps, note.line.steps[1:], strict=False):
            if new == old:
                continue
            center = at + min(note.line.glide * 0.38, 0.022)
            crossing = (new >= h.vent) != (old >= h.vent)
            key_noise += (0.95 if crossing else 0.52) * np.exp(-(((t - center) / 0.015) ** 2))
        key_noise = np.minimum(1, key_noise)
        pressure *= 1 - 0.26 * key_noise
    offset = (
        4 * (bend - 0.5)
        + 0.56 * (lip - 0.5)
        + (0.42 * vib + note.vibrato_depth) * trem
        - (0.11 + 0.62 * (1 - tongue[0])) * np.exp(-t / (0.64 * attack))
        - 0.31 * end**1.5
        + 0.038 * motion(11)
        + 0.13 * rasp
    )
    if feed is not None:
        offset += jaw / 100
    hz = 440 * np.exp2((key + offset - 69) / 12)
    modes = _modes(
        h, hz, key, pressure, np.clip(lip + 0.11 * (bend - 0.5) + 0.036 * motion(13), 0, 1)
    )
    # Weak cycle jitter and turbulent pressure flutter widen the upper teeth
    # of the spectrum more than the fundamental.
    jitter = signal.sosfilt(signal.butter(2, 530, fs=rate, output="sos"), rng.standard_normal(size))
    phase = 2 * np.pi / rate * np.cumsum(up(hz)) + jitter * up(0.036 + 0.16 * air + 0.1 * growl)
    tone = np.zeros(size)
    for i, coef in enumerate(modes.T, 1):
        edge = _ease((0.45 - i * hz / rate) / 0.12)
        if not edge.any():
            break
        wave = i * phase
        tone += up(coef.real * edge) * np.cos(wave) - up(coef.imag * edge) * np.sin(wave)

    # Air precedes tongue release and outlasts the radiated harmonics.
    noise = rng.standard_normal(size)

    def band(lo, hi):
        return signal.sosfilt(
            signal.butter(2, [lo, hi], btype="bandpass", fs=rate, output="sos"), noise
        )

    hiss = (
        band(1100, min(6900, rate * 0.43))
        + 2.15 * band(0.75 * h.throat, 1.35 * h.throat)
        + 2.24 * band(h.bell * 0.77, h.bell * 1.12)
    )
    chiff = _ease(t / 0.004) * np.exp(-t / 0.024)
    # Leave the attack intact. Ease only the steady air bed down by
    # 1.5 dB over the next 50 ms, keeping tongue, key and release accents.
    air_trim = 1 + (STEADY_AIR - 1) * _ease((t - attack) / 0.05)
    wind = (
        air_trim * (0.013 + 0.15 * air) * h.air * (1.35 - pressure)
        + (0.052 + 0.12 * tongue) * chiff
        + 0.054 * end
        + 0.057 * key_noise
    )
    wind *= pressure if feed is not None else depth * _ease(t / min(0.012, attack)) * fall
    sound = 0.42 * (
        tone * up(pressure) * (1 + 0.21 * jitter) + hiss * up(wind) * (1 + 0.33 * np.sin(phase))
    )
    sound[0] = sound[-1] = 0
    return _stage(note, sound, rate)
