"""Blackthorn • two cylindrical reeds with a continuously voiced register vent."""

from dataclasses import dataclass
from itertools import pairwise

import numpy as np
from scipy import signal

from .arrangement import bounded
from .performance import pitch_path, values, velocity_path
from .wavetable import _stage


@dataclass(frozen=True)
class Bore:
    """Sounding compass, vent thresholds and radiated bands of a particular build."""

    low: int
    high: int
    vent: int
    top: int
    body: float
    edge: float
    cutoff: float
    rise: float
    leak: float


# The bass has a low C extension. All pitches here are concert pitches.
BORES = {
    "soprano": Bore(50, 91, 69, 83, 1150, 2910, 4050, 0.036, 0.04),
    "bass": Bore(34, 79, 57, 71, 495, 1650, 2800, 0.059, 0.125),
}
DEFAULT = dict(breath=0.79, embouchure=0.5, tongue=0.52, bend=0.5, air=0.27, vibrato=0.14)
KNOBS = tuple(DEFAULT)
RELEASE = 0.125


def validate(patch):
    """Reject invalid reed controls at score load and preset edit time."""
    if not isinstance(patch, dict):
        raise ValueError("use synth.model and optional clarinet controls")
    for k, v in patch.items():
        if k == "model":
            if not isinstance(v, str) or v not in BORES:
                raise ValueError("clarinet synth.model needs soprano or bass")
        elif k == "release":
            if not bounded(v, 0.03, 0.5):
                raise ValueError("synth.release needs 0.03 to 0.5 seconds")
        elif k in KNOBS:
            if not bounded(v, 0, 1):
                raise ValueError(f"synth.{k} needs 0 to 1")
        else:
            raise ValueError(
                f"unknown clarinet setting {k!r}, use model, release or {', '.join(KNOBS)}"
            )


def check_key(patch, key):
    """Check every written key against the selected build before applying bends."""
    name = (patch or {}).get("model", "soprano")
    b = BORES[name]
    if not bounded(key, b.low, b.high):
        raise ValueError(f"{name} clarinet needs sounding MIDI {b.low} to {b.high}, got {key}")


def _ease(x):
    u = np.clip(x, 0, 1)
    return u * u * (3 - 2 * u)


def _spectrum(b, key, hz, drive, lip):
    """Approximate a pressure-switched reed feeding a lossy quarter-wave column."""
    vent = _ease((key - b.vent + 0.95) / 0.9)
    top = _ease((key - b.top + 0.95) / 0.9)
    throat = _ease((key - b.vent + 5) / 4) * (1 - vent)
    # Select the first, third or fifth mode. Distance to the first open
    # hole controls both the output band and the disturbance at the vent.
    length = 343 * (1 + 2 * vent + 2 * top) / (4 * hz)
    closed = np.clip(length * 4 * 440 * 2 ** ((b.vent - 19 - 69) / 12) / 343, 0, 1)
    n = np.arange(1, 49)
    f = hz[:, None] * n
    # A symmetric switch produces odd modes only. Offset the reed closing
    # point with lip load, pressure and vent leakage. Broaden the pulse
    # edges at low pressure to simulate incomplete closure.
    asym = b.leak + 0.13 * throat + 0.32 * vent + 0.095 * top
    duty = 0.5 - (asym + 0.026 + 0.105 * (lip - 0.5)) * (0.055 + 0.145 * drive)
    source = np.sin(np.pi * duty[:, None] * n) / n
    edge = (0.053 + 0.24 * (1 - drive) ** 2) * (1 + 0.3 * (lip - 0.5))
    source *= np.exp(-(n - 1) * edge[:, None])
    body = b.body * (1.31 - 0.44 * closed + 0.11 * vent)
    rim = b.edge * (0.87 + 0.23 * lip + 0.085 * drive)

    def band(center, width):
        return np.exp(-0.5 * (np.log(f / center[:, None]) / width) ** 2)

    color = 1 + (0.44 + 0.44 * drive[:, None]) * band(body, 0.31)
    color += (0.13 + 1.75 * drive[:, None] ** 2) * band(rim, 0.22)
    color *= 1 + 0.17 * np.cos(n * (1.3 + closed[:, None] * 1.84))
    cutoff = b.cutoff * (0.41 + 0.85 * drive + 0.18 * lip)
    response = 1 / (1 + 1j * f / cutoff[:, None]) ** 2
    modes = source * color * response * n ** (0.05 + 0.17 * drive[:, None])
    modes[:, 0] *= 1.29 + 0.34 * vent
    # Longer resonances gather more gradually than the direct radiation.
    modes[:, 2] *= (1.34 - 0.47 * vent - 0.30 * throat) * (0.75 + 0.44 * drive)
    modes[:, 1] *= 0.84 + 0.19 * top
    modes[:, 3:] *= (0.32 + 0.51 * drive - 0.12 * throat - 0.08 * vent)[:, None]
    # Retain spectral movement without level jumps at mode changes.
    return modes / np.sqrt(np.sum(abs(modes) ** 2, axis=1, keepdims=True))


def voice(note, rate, *, feed=None):
    """Render one player with a shared pressure envelope across finger changes."""
    p = DEFAULT | {"model": "soprano", "release": RELEASE} | (note.synth or {})
    b = BORES[p["model"]]
    size = round((note.gate + p["release"]) * rate)
    frames = np.arange(size)
    ticks = np.unique(np.r_[frames[:: max(1, rate // 600)], size - 1])
    t = ticks / rate

    def expand(x):
        return np.interp(frames, ticks, x)

    seed = round(1000 * note.midi) + int(100000 * (note.line.offset if note.line else 0))
    rng = np.random.default_rng(seed)

    def motion(speed):
        times = np.arange(0, t[-1] + 2 / speed, 1 / speed)
        return np.interp(t, times, rng.standard_normal(len(times)))

    lanes = dict(values(note, t))
    breath, lip, tongue, bend, air, vib = (
        np.broadcast_to(lanes.get(k, p[k]), t.shape) for k in KNOBS
    )
    key = np.full_like(t, note.sounding_midi)
    click = np.zeros_like(t)
    if note.line and note.line.steps:
        key = pitch_path(note.line, t)
        # A vent change unloads the reed briefly, with no free-running
        # remnant of the upper mode after a downward slur.
        for (_, old), (at, new) in pairwise(note.line.steps):
            if old == new:
                continue
            cross = any(min(old, new) < k <= max(old, new) for k in (b.vent, b.top))
            click += (1 if cross else 0.42) * np.exp(
                -(((t - at) / (0.014 if cross else 0.008)) ** 2)
            )
        click = np.minimum(click, 1)
    if note.glide_from is not None or note.articulation == "slide":
        start = note.glide_from if note.glide_from is not None else note.midi - 2
        key += (start - note.sounding_midi) * _ease(1 - t / note.glide_seconds)
    depth = breath * (0.085 + 0.96 * velocity_path(note, t))
    attack = min(note.gate * 0.78, b.rise * (1.94 - 1.53 * tongue[0]) * (1.24 - 0.53 * depth[0]))
    start = _ease(t / attack)
    tail = np.clip((t - note.gate) / p["release"], 0, 1)
    fall = _ease(1 - tail)
    shade = motion(4.8)
    flutter = motion(17)
    trem = np.sin(2 * np.pi * note.vibrato_rate * t + 0.19 * motion(3)) * _ease(
        (t - note.vibrato_delay) / 0.36
    )
    support = (1 + 0.038 * shade + 0.016 * flutter + 0.087 * trem * vib) * (1 - 0.27 * click)
    pressure = np.clip(depth * start * fall * support, 0, 1)
    if feed is not None:
        pressure, jaw = feed.at(ticks)
        pressure *= 1 - 0.27 * click
        depth = pressure
        trem = np.zeros_like(t)
        fall = np.ones_like(t)
    cents = (
        400 * (bend - 0.5)
        + 42 * (lip - 0.5)
        + (31 * vib + 100 * note.vibrato_depth) * trem
        + 2.2 * shade
        + 1.25 * flutter
        - 18 * tail**2
        - (7 + 32 * (1 - tongue[0])) * np.exp(-t / (0.57 * attack))
    )
    if feed is not None:
        cents += jaw
    hz = 440 * np.exp2((key - 69 + cents / 100) / 12)
    bite = np.clip(lip + 0.035 * shade + 0.018 * motion(8), 0, 1)
    drive = np.clip(pressure + 0.13 * start * np.exp(-t / 0.105) * tongue + 0.035 * shade, 0, 1)
    # The reed opens into the phrase and then relaxes. Let the overtone
    # balance drift under steady air without a periodic volume wobble.
    bloom = (1 - np.exp(-t / 0.14)) * np.exp(-t / 0.64)
    drive = np.clip(drive + 0.16 * bloom - 0.074 + 0.048 * motion(3.5), 0, 1)
    modes = _spectrum(b, key, hz, drive, bite)
    modes[:, 2:] *= (1 - 0.6 * np.exp(-t / attack) - 0.23 * click)[:, None]
    flutter_noise = signal.sosfilt(
        signal.butter(2, 390, fs=rate, output="sos"), rng.standard_normal(size)
    )
    phase = np.cumsum(expand(hz)) * (2 * np.pi / rate) + flutter_noise * expand(0.022 + 0.092 * air)
    tone = np.zeros(size)
    for i, coef in enumerate(modes.T, 1):
        fade = _ease((0.45 - i * hz / rate) / 0.11)
        if not fade.any():
            break
        angle = i * phase
        tone += expand(coef.real * fade) * np.cos(angle) - expand(coef.imag * fade) * np.sin(angle)
    noise = rng.standard_normal(size)

    def band(lo, hi):
        return signal.sosfilt(
            signal.butter(2, [lo, min(hi, 0.45 * rate)], fs=rate, btype="bandpass", output="sos"),
            noise,
        )

    # Breath turbulence leads the pitched sound and outlives the reed on
    # release. Separate, darker pad impacts follow individual fingers.
    wind = (
        band(920, 7200)
        + 1.9 * band(0.68 * b.body, 1.26 * b.body)
        + 1.22 * band(0.78 * b.edge, 1.28 * b.edge)
    )
    onset = np.exp(-t / 0.022) * (0.19 + 0.24 * tongue)
    hiss = depth * _ease(t / min(attack, 0.009)) * fall * (0.012 + 0.14 * air + onset + 0.19 * tail)
    # Short low knocks sit under the air as pads close.
    tap = click + np.exp(-t / 0.016) * tongue + 0.28 * np.exp(-(((t - note.gate) / 0.014) ** 2))
    pad = band(215, 1270) * expand(
        depth * fall * tap * (0.25 if b.low == 50 else 0.43) * _ease(t / 0.002)
    )
    voice = tone * expand(pressure * fall**0.64) * (1 + 0.14 * flutter_noise)
    audio = 0.255 * (voice + wind * expand(hiss) * (1 + 0.28 * np.sin(phase)) + pad)
    audio[0] = audio[-1] = 0
    return _stage(note, audio, rate)
