"""Perihelion, two oversampled oscillators and a resonant multimode filter."""

import numpy as np
from scipy import signal

from .modulation import bindings, routes
from .performance import pitch_path, values, velocity_path
from .wavetable import _stage

WAVES = ("saw", "pulse", "triangle", "sine")
CHOICES = dict(wave_a=WAVES, wave_b=WAVES, filter=("lp12", "lp24", "bp", "hp", "notch"))
# Minimum, maximum and default. Discovery reads the actual bounds.
RANGES = dict(
    mix=(0, 1, 0.46),
    semitones=(-24, 36, 0),
    cents=(-100, 100, 7),
    pulse=(0.05, 0.95, 0.44),
    pwm=(0, 0.45, 0.13),
    sync=(0, 1, 0),
    cross=(0, 1, 0),
    ring=(0, 1, 0),
    noise=(0, 1, 0.012),
    sub=(0, 1, 0),
    voices=(1, 5, 1),
    spread=(0, 50, 10),
    drift=(0, 1, 0.32),
    highpass=(10, 5000, 28),
    cutoff=(25, 20000, 730),
    resonance=(0, 1, 0.26),
    drive=(0, 1, 0.12),
    track=(-1, 1, 0.47),
    sensitivity=(-4, 4, 1.25),
    contour=(-8, 8, 2.7),
    wobble=(-6, 6, 0),
    rate=(0.01, 35, 0.51),
    beats=(0.0625, 64, 2),
    attack=(0.001, 8, 0.026),
    decay=(0.005, 10, 0.44),
    sustain=(0, 1, 0.77),
    release=(0.01, 8, 0.46),
    f_attack=(0.001, 8, 0.058),
    f_decay=(0.005, 10, 0.48),
    f_sustain=(0, 1, 0.28),
    f_release=(0.01, 8, 0.35),
    chorus=(0, 1, 0.24),
    level=(0, 2, 1),
)
DEFAULTS = {k: d for k, (_, _, d) in RANGES.items()} | dict(
    wave_a="saw", wave_b="saw", filter="lp24"
)
MODELS = {
    "brass": {},
    "velvet": dict(
        wave_b="pulse",
        voices=3,
        spread=11,
        drift=0.64,
        filter="lp12",
        chorus=0.46,
        attack=0.32,
        release=1.8,
        f_attack=0.77,
        f_decay=1.8,
        f_sustain=0.54,
        f_release=1.4,
        cutoff=485,
        contour=2.35,
        highpass=87,
        rate=0.27,
    ),
    "needle": dict(
        wave_a="pulse",
        wave_b="triangle",
        semitones=12,
        mix=0.37,
        attack=0.002,
        decay=0.36,
        sustain=0.09,
        release=0.23,
        f_attack=0.002,
        f_decay=0.21,
        f_sustain=0.04,
        cutoff=380,
        contour=4.8,
        resonance=0.48,
        pwm=0.21,
        chorus=0.14,
    ),
    "claw": dict(
        wave_b="pulse",
        cents=-4,
        pwm=0.06,
        sub=0.62,
        drive=0.53,
        chorus=0,
        cutoff=235,
        contour=3.3,
        track=0.26,
        resonance=0.48,
        attack=0.003,
        f_attack=0.009,
        f_decay=0.24,
        f_sustain=0.04,
        release=0.11,
        sustain=0.91,
        level=0.84,
    ),
    "flare": dict(
        semitones=7,
        mix=0.85,
        sync=1,
        cutoff=1350,
        contour=1.7,
        drive=0.27,
        attack=0.006,
        release=0.24,
        f_attack=0.035,
        f_decay=0.61,
        resonance=0.34,
        routes=["env sweep 0.72"],
    ),
    "glass": dict(
        wave_a="sine",
        wave_b="triangle",
        semitones=29,
        cents=-38,
        cross=0.06,
        ring=0.43,
        filter="lp12",
        cutoff=1230,
        track=1,
        resonance=0.43,
        contour=1.4,
        attack=0.003,
        sustain=0.2,
        decay=1.25,
        release=1.4,
        f_attack=0.002,
        f_decay=0.25,
        chorus=0.34,
        noise=0.008,
        level=1.12,
    ),
}
BUILTINS = {
    "open": ["cutoff 3.5"],
    "heat": ["drive .54", "resonance .21", "level -.20"],
    "tide": ["cutoff -1", "pulse .34", "chorus .45", "ring .28"],
    "tear": ["cross .38", "sync .75", "sweep .64"],
}
SOURCES = ("lfo", "lfo2", "env", "amp", "velocity", "pressure", "bite", "progress")
TARGETS = (
    "cutoff",
    "resonance",
    "drive",
    "mix",
    "pulse",
    "sync",
    "cross",
    "ring",
    "noise",
    "sub",
    "sweep",
    "pitch",
    "chorus",
    "level",
    "pan",
)


def settings(p):
    """Expand a sound, preserving explicit overrides including empty routes."""
    return DEFAULTS | MODELS[p.get("model", "brass")] | p


def knobs(p):
    """Expose stable built-ins plus the player's own mapping names."""
    return BUILTINS | p.get("macros", {})


def describe(model=None):
    """Return concise discovery data or one expanded editable patch."""
    if model:
        return settings({"model": model})
    return dict(
        models=list(MODELS),
        play=[*BUILTINS, "pan", "width"],
        macros=BUILTINS,
        choices=CHOICES,
        ranges={k: [lo, hi] for k, (lo, hi, _) in RANGES.items()},
        sources=SOURCES,
        targets=TARGETS,
    )


def validate(p):
    """Reject out-of-range controls and routes from other instruments."""
    if not isinstance(p, dict):
        raise ValueError("expected a subtractive synth table")
    for key, value in p.items():
        if key in ("macros", "routes"):
            continue
        if key in RANGES:
            lo, hi, _ = RANGES[key]
            if (
                type(value) not in (int, float)
                or not lo <= value <= hi
                or (key == "voices" and type(value) is not int)
            ):
                kind = "an integer" if key == "voices" else "a number"
                raise ValueError(f"synth.{key} needs {kind} in [{lo}, {hi}]")
        elif key == "model" or key in CHOICES:
            choices = MODELS if key == "model" else CHOICES[key]
            if not isinstance(value, str) or value not in choices:
                raise ValueError(f"synth.{key} expects one of {', '.join(choices)}")
        else:
            raise ValueError(f"unknown subtractive setting {key!r}. See cvm preset design")
    routes(p.get("routes", []), targets=TARGETS, sources=SOURCES)
    if set(bindings(p, targets=TARGETS)) & {*BUILTINS, "pan", "width"}:
        raise ValueError("use a fresh name for a subtractive macro")


def _blep(x, step):
    return np.maximum(1 - x / step, 0) ** 2 - np.maximum(1 - (1 - x) / step, 0) ** 2


def _wave(kind, phase, step, width):
    x = phase % 1
    if kind == "saw":
        return 2 * x - 1 + _blep(x, step)
    if kind == "pulse":
        return 1.6 * ((x < width).astype(float) - width) - 0.8 * (
            _blep(x, step) - _blep((x - width) % 1, step)
        )
    if kind == "triangle":
        return 1 - 4 * np.abs(x - 0.5)
    return 0.84 * np.sin(2 * np.pi * x)


def _pair(p, t, hz, rate, m, rng, offset):
    """Integrate B independently, interpolating its phase at each master reset."""
    a0, b0 = rng.random(2)
    drift = p["drift"] * np.sin(2 * np.pi * (0.147 * t + a0))
    da = np.minimum(0.45, hz * np.exp2((offset + 3 * drift) / 1200) / rate)
    phase = np.cumsum(da) + a0
    a = _wave(p["wave_a"], phase, da, m["pulse"])
    ratio = np.exp2((p["semitones"] + m["sweep"] * 24 + (p["cents"] - 4 * drift) / 100) / 12)
    db = np.clip(da * ratio * (1 + 0.93 * m["cross"] * np.tanh(2 * a)), 1e-7, 0.45)
    free = np.cumsum(db) + b0
    b = _wave(p["wave_b"], free, db, 1 - m["pulse"])
    if np.any(m["sync"]):
        frac = phase % 1
        resets = np.maximum.accumulate(np.where(frac < da, free - frac * db / da, 0))
        locked = _wave(p["wave_b"], free - resets, db, 1 - m["pulse"])
        b = b + (locked - b) * m["sync"]
    dry = a + (b - a) * m["mix"]
    return dry + (1.5 * a * b - dry) * m["ring"]


def _filter(x, cutoff, resonance, rate, mode):
    """Transform delay states back to trapezoidal integrators between blocks."""
    size = 64
    g = np.tan(np.pi * np.clip(cutoff[::size], 22, rate * 0.42) / rate)
    k = 1 / (0.69 + 8.6 * np.broadcast_to(resonance, x.shape)[::size] ** 2)
    a = 1 / (1 + g * (g + k))
    h = g * a
    b = g * h
    # The output is u*input + v*band + w*low.
    u, v, w = {"lp12": (0, 0, 1), "bp": (0, 1, 0), "hp": (1, -k, -1), "notch": (1, -k, 0)}[mode]
    c0 = v * a + w * h
    c1 = -v * h + w * (1 - b)
    d0 = c0 * (2 * b - 1) + 2 * h * c1
    d1 = c1 * (1 - 2 * a) - 2 * h * c0
    det = c0 * d1 - c1 * d0
    den = np.column_stack((np.ones_like(g), 2 * (b - a), 1 - 2 * h * k))
    num = u * den + np.column_stack((v * h + w * b, 2 * w * b, -v * h + w * b))
    y = np.empty_like(x)
    band = low = 0.0
    for i, start in enumerate(range(0, len(x), size)):
        sl = slice(start, start + size)
        state = [c0[i] * band + c1[i] * low, d0[i] * band + d1[i] * low]
        y[sl], z = signal.lfilter(num[i], den[i], x[sl], zi=state)
        band = (z[0] * d1[i] - z[1] * c1[i]) / det[i]
        low = (c0[i] * z[1] - d0[i] * z[0]) / det[i]
    return y


def _env(t, gate, p, prefix):
    a, d, s, r = (p[prefix + k] for k in ("attack", "decay", "sustain", "release"))
    held = np.minimum(t, gate)
    rise = np.minimum(held / a, 1)
    decay = s + (1 - s) * np.exp(-4 * np.maximum(held - a, 0) / d)
    return rise * (2 - rise) * decay * np.clip(1 - (t - gate) / r, 0, 1) ** 2


def _chorus(x, t, amount, rate):
    """Use complementary modulated taps above the bass register."""
    band = signal.sosfilt(signal.butter(2, 165, fs=rate, btype="highpass", output="sos"), x)
    frames = np.arange(len(t))
    offset = 0.0026 * np.sin(0.32 * 2 * np.pi * t) + 0.00055 * np.sin(0.89 * 2 * np.pi * t)

    def tap(sign):
        return np.interp(frames - rate * (0.013 + sign * offset), frames, band, left=0)

    return np.column_stack([x + amount * (tap(s) - 0.25 * band) for s in (1, -1)])


def voice(note, rate, tempo=120):
    """Render one deterministic performance including the full amplifier release."""
    p = settings(note.synth or {})
    mapped = bindings({"macros": BUILTINS}, targets=TARGETS) | bindings(p, targets=TARGETS)
    paths = routes(p.get("routes", []), targets=TARGETS, sources=SOURCES)
    hot = {dest for _, dest, _ in paths}
    hot.update(d for name in note.play or {} for d, _ in mapped.get(name, ()))
    factor = 4 if p["sync"] or p["cross"] or {"sync", "cross"} & hot else 2
    fs = rate * factor
    n = round(rate * (note.gate + p["release"]))
    t = np.arange(n * factor) / fs
    rng = np.random.default_rng(round(97 * note.midi) + 137)
    amp = _env(t, note.gate, p, "")
    env = _env(t, note.gate, p, "f_")
    progress = np.minimum(1, t / note.gate)
    vel = velocity_path(note, t)
    bite = note.bite if note.bite_to is None else note.bite + (note.bite_to - note.bite) * progress
    lfo = np.sin(2 * np.pi * t * p["rate"])
    slow = np.sin(
        2 * np.pi * (t + (note.line.offset if note.line else 0)) * tempo / (60 * p["beats"])
    )
    sources = dict(
        lfo=lfo,
        lfo2=slow,
        env=env,
        amp=amp,
        velocity=vel,
        pressure=note.pressure,
        bite=bite,
        progress=progress,
    )
    mods = {}
    for source, target, amount in paths:
        mods[target] = mods.get(target, 0) + sources[source] * amount
    for name, value in values(note, t):
        for target, depth in mapped.get(name, ()):
            mods[target] = mods.get(target, 0) + value * depth
    m = {
        k: np.clip(p[k] + mods.get(k, 0), 0, 1)
        for k in ("mix", "sync", "cross", "ring", "noise", "sub", "resonance", "drive", "chorus")
    }
    m["sweep"] = np.clip(mods.get("sweep", 0), -1, 1)
    m["pulse"] = np.clip(p["pulse"] + mods.get("pulse", 0) + p["pwm"] * lfo, 0.045, 0.955)
    key = (
        pitch_path(note.line, t)
        if note.line and note.line.steps
        else np.full_like(t, note.sounding_midi)
    )
    if note.glide_from is not None or note.articulation == "slide":
        start = note.glide_from if note.glide_from is not None else note.midi - 2
        key += (start - note.sounding_midi) * np.maximum(0, 1 - t / note.glide_seconds) ** 2
    vibrato = note.vibrato_depth * np.sin(2 * np.pi * note.vibrato_rate * t)
    key += vibrato * np.clip((t - note.vibrato_delay) / 0.08, 0, 1) + np.clip(
        mods.get("pitch", 0), -48, 48
    )
    hz = 440 * np.exp2((key - 69) / 12)
    count = p["voices"]
    offsets = np.linspace(-1, 1, count) if count > 1 else [0]
    tone = np.zeros_like(t)
    for offset in offsets:
        tone += _pair(p, t, hz, fs, m, rng, offset * p["spread"])
    tone /= count**0.62
    tone += m["sub"] * 0.85 * np.sin(np.pi * np.cumsum(hz) / fs)
    if np.any(m["noise"]):
        tone += m["noise"] * rng.standard_normal(len(t)) * 0.48 * np.sqrt(factor)
    tone = signal.sosfilt(signal.butter(1, p["highpass"], "highpass", fs=fs, output="sos"), tone)
    drive = m["drive"]
    tone = np.tanh((0.85 + 5 * drive) * tone) / (1 + drive)
    motion = p["contour"] * env + p["wobble"] * slow + p["track"] * (key - 60) / 12
    motion += p["sensitivity"] * (vel - 0.65) + mods.get("cutoff", 0) + 3 * (note.brightness - 0.5)
    cutoff = np.clip(p["cutoff"] * np.exp2(motion), 25, rate * 0.43)
    mode = p["filter"]
    if mode == "lp24":
        tone = _filter(tone, cutoff, 0.08, fs, "lp12")
        tone = np.tanh(tone * (1 + 2.6 * drive)) / (1 + drive)
        mode = "lp12"
    tone = _filter(tone, cutoff, m["resonance"], fs, mode)
    tone = signal.resample_poly(np.tanh(tone * 1.15), 1, factor)[:n]
    if np.any(m["chorus"]):
        tone = _chorus(tone, t[::factor], np.broadcast_to(m["chorus"], t.shape)[::factor], rate)
    accent = {"ghost": 0.34, "muted": 0.65}.get(note.articulation, 1)
    level = np.clip(p["level"] + mods.get("level", 0), 0, 2)
    gain = amp * vel**1.2 * accent * level * (0.18 + 0.15 * note.pressure)
    gain = gain[::factor].copy()
    gain[-1] = 0
    return _stage(
        note, tone * (gain[:, None] if tone.ndim > 1 else gain), rate, mods.get("pan"), factor
    )
