"""Damped resonant bodies and exciters for the offline wavetable instrument."""

from __future__ import annotations

from functools import lru_cache

import numpy as np
from scipy import signal, special

BODIES = ("string", "skin", "plate", "pipe", "custom")
EXCITERS = ("strike", "pluck", "bow", "air", "oscillator")
CHOICES = {"body": BODIES, "body_to": BODIES, "exciter": EXCITERS}
LIMITS = {
    "friction": (0, 1),
    "breath": (0, 1),
    "strain": (0, 1),
    "rattle": (0, 1),
    "coupling": (0, 1),
    "body_mix": (0, 1),
    "morph": (0, 1),
    "contact": (0.02, 0.98),
    "hardness": (0, 1),
    "ring": (0.04, 8),
    "damping": (0, 1),
    "stiffness": (0, 1),
    "roughness": (0, 1),
    "force": (0, 1),
    "sympathy": (0, 1),
    "sym_interval": (-24, 24),
    "body_seed": (0, 2**32 - 1),
}
FIELDS = {*LIMITS, *CHOICES, "modes"}
TARGETS = ("morph", "body_mix", "force", "sympathy", "friction", "breath", "strain", "rattle")


def validate(p, targets):
    """Check dependencies after any inherited preset settings have been applied."""
    if not (FIELDS.intersection(p) or targets.intersection(TARGETS)):
        return
    if "body" not in p:
        raise ValueError("select synth.body before setting body controls")
    for key, choices in CHOICES.items():
        if key in p and p[key] not in choices:
            raise ValueError(f"synth.{key} expects one of {', '.join(choices)}")
    if ("morph" in targets or "morph" in p) and "body_to" not in p:
        raise ValueError("morph needs synth.body_to")
    for name, valid in (("friction", ("bow",)), ("breath", ("bow", "air"))):
        if (name in p or name in targets) and p.get("exciter") not in valid:
            raise ValueError(f"synth.{name} requires " + " or ".join(valid))
    if "custom" not in (p["body"], p.get("body_to")):
        if "modes" in p:
            raise ValueError("synth.modes needs a custom body")
        return
    rows = p.get("modes")
    if not isinstance(rows, list) or not 1 <= len(rows) <= 16:
        raise ValueError("a custom body requires 1 to 16 synth.modes rows")
    for row in rows:
        if (
            not isinstance(row, list)
            or len(row) != 3
            or any(type(x) not in (int, float) for x in row)
            or not 0.25 <= row[0] <= 48
            or not 0 < row[1] <= 1
            or not 0.1 <= row[2] <= 2
        ):
            raise ValueError("use [frequency ratio 0.25-48, gain above 0 to 1, decay factor 0.1-2]")


@lru_cache(maxsize=1)
def _skin_modes():
    """Circular membrane with a fixed rim, ordered by its lowest radial modes."""
    return sorted((root, m) for m in range(11) for root in special.jn_zeros(m, 5))[:14]


def modes(p, body):
    """Return frequency ratios, contact weights and relative decay times."""
    if body == "custom":
        return np.array(p["modes"], float)
    x = p.get("contact", 0.28)
    n = np.arange(1, 15, dtype=float)
    if body == "skin":
        roots, orders = np.array(_skin_modes()).T
        ratios = roots / roots[0]
        weights = special.jv(orders, x * roots)
    elif body == "plate":
        # Simply supported rectangular plate with a fixed aspect and pickup.
        pairs = sorted((i * i + 1.61 * j * j, i, j) for i in range(1, 7) for j in range(1, 7))
        sq, i, j = np.array(pairs[: len(n)]).T
        ratios = sq / sq[0]
        weights = np.sin(i * x * np.pi) * np.sin(j * 0.37 * np.pi)
    elif body == "pipe":
        ratios = 2 * n - 1
        weights = np.cos(ratios * np.pi * x / 2)
    else:
        ratios = n
        weights = np.sin(np.pi * x * n)
    b = 0.0025 * p.get("stiffness", 0) ** 2
    ratios = ratios * np.sqrt((1 + b * ratios**2) / (1 + b))
    return np.column_stack((ratios, weights / np.sqrt(ratios), np.ones_like(n)))


def _excitation(p, kind, note, t, phase, hz, osc, rate, knob):
    """Model the forcing gesture. A finite contact pulse rolls off high modes."""
    hard = p.get("hardness", 0.62)
    rough = p.get("roughness", 0.22)
    rng = np.random.default_rng(p.get("body_seed", 0))
    noise = rng.standard_normal(len(t))
    if kind in ("strike", "pluck"):
        duration = min(0.00016 + 0.0048 * (1 - hard) ** 2, 0.52 / hz[0])
        if kind == "pluck":
            duration *= 0.31
        count = min(len(t), max(3, round(duration * rate)))
        pulse = np.hanning(count)
        impact = np.zeros_like(t)
        impact[:count] = pulse / pulse.sum()
        return impact * (1 + rough * 0.46 * noise)
    tremor = np.interp(
        t, np.arange(int(t[-1] * 31) + 2) / 31, rng.standard_normal(int(t[-1] * 31) + 2)
    )
    pressure = (1 + 0.19 * rough * np.clip(tremor, -2, 2)) * np.clip((note.gate - t) / 0.009, 0, 1)
    if kind == "oscillator":
        return osc * pressure
    hiss = signal.sosfilt(signal.butter(2, 0.07 + 0.43 * hard, output="sos"), noise)
    if kind == "air":
        return pressure * hiss * (1 + rough * 0.36 * noise)
    # A bowed exciter approximates stick-slip by a periodic train of releases.
    width = 0.017 + 0.095 * (1 - hard)
    slip = (phase + 0.043 * rough * tremor + 0.003 * rough * hiss + 0.5) % 1 - 0.5
    pulses = np.exp(-0.5 * (slip / width) ** 2) / (width * np.sqrt(2 * np.pi)) - 1
    friction = knob("friction")
    if np.any(friction):
        # Increasing bow load first adds chatter, then skips alternate slips.
        # The period doubles without changing the pitch of the resonating body.
        load = np.clip(
            friction * (0.45 + knob("force", 0.8)) + rough * friction * tremor * 0.14, 0, 1
        )
        alternate = np.clip((load - 0.42) / 0.53, 0, 1)
        drag = np.sin(np.pi * phase + rough * tremor * 0.17)
        slip = (slip + 0.17 * load * drag + 0.021 * hiss * load + 0.5) % 1 - 0.5
        width = width * (1 - 0.52 * load)
        pulses = np.exp(-0.5 * (slip / width) ** 2) / (width * np.sqrt(2 * np.pi))
        pulses = pulses * (1 + alternate * np.cos(np.pi * phase)) - 1
        pulses += 2.4 * load * hiss
    return pressure * (pulses + rough * 2.6 * hiss)


def _resonate(driver, frequency, rate, output_rate, seconds, kind):
    """Integrate a damped complex oscillator in coordinates rotating with its mode."""
    angle = np.cumsum(frequency) * (2 * np.pi / rate)
    phase = np.exp(1j * angle)
    fade = np.clip((0.47 - frequency / output_rate) / 0.05, 0, 1)
    forcing = driver * fade * phase.conj()
    # Interpolate the modal pitch sample by sample. For moving losses, carry
    # the last resonator state across short blocks, always with a pole below 1.
    block = 256 if np.ndim(seconds) else len(driver)
    state = np.empty_like(phase)
    last = 0j
    for start in range(0, len(driver), block):
        section = slice(start, start + block)
        lifetime = seconds[start] if np.ndim(seconds) else seconds
        pole = np.exp(-np.log(1000) / (lifetime * rate))
        gain = {
            "bow": 1 - pole,
            "air": np.sqrt(1 - pole**2),
            "oscillator": 2 * (1 - pole),
            "pluck": 1,
            "strike": 1,
        }[kind]
        state[section], _ = signal.lfilter([gain], [1, -pole], forcing[section], zi=[last * pole])
        last = state[section][-1]
    return (state * phase).imag * fade


def render(note, t, phase, hz, osc, rate, output_rate, knob):
    """Excite the selected modes and optionally drive a second, sympathetic string."""
    p = note.synth
    kind = p.get("exciter", "strike")
    force = knob("force", 0.8)
    driver = _excitation(p, kind, note, t, phase, hz, osc, rate, knob) * force
    source = modes(p, p["body"])
    morph = knob("morph")
    dest = modes(p, p["body_to"]) if "body_to" in p else source
    ring = p.get("ring", 2)
    damping = p.get("damping", 0.37)
    strain = knob("strain")
    flex = np.any(strain)
    out = np.zeros_like(t)
    for i in range(max(len(source), len(dest))):
        r, g, d = source[i] if i < len(source) else (dest[i, 0], 0, dest[i, 2])
        target, weight, decay = dest[i] if i < len(dest) else (r, 0, d)
        ratio = r + (target - r) * morph
        # Pin the lowest row. Each higher mode bends at its own rate.
        if i and flex:
            drift = np.sin((2 * np.pi * (1.3 + 0.71 * i)) * t + i * 2.4)
            ratio = ratio * np.exp2(strain * (0.055 * drift + 0.023 * (-1) ** i))
        freq = hz * ratio
        if np.min(freq) >= 0.47 * output_rate:
            continue
        seconds = ring * (d + (decay - d) * morph) / (1 + damping * np.maximum(ratio - 1, 0) * 0.68)
        driver_scale = 1 / ratio if kind == "pluck" else 1
        mode = _resonate(driver * driver_scale, freq, rate, output_rate, seconds, kind)
        out += mode * (g + (weight - g) * morph)
    sympathy = knob("sympathy")
    if np.any(sympathy):
        # One-way bridge coupling. The receiving string cannot feed itself.
        other = np.zeros_like(out)
        root = hz * 2 ** (p.get("sym_interval", 7) / 12)
        for n in range(1, 6):
            other += _resonate(
                out, root * n, rate, output_rate, ring * 1.3 / n**0.34, "oscillator"
            ) / np.sqrt(n)
        out += 1.3 * sympathy * other
    breath = knob("breath")
    if np.any(breath):
        # Turbulence reaches the listener directly as well as through the body.
        rng = np.random.default_rng([p.get("body_seed", 0), 53])
        noise = rng.standard_normal(len(t))
        air = signal.sosfilt(
            signal.butter(
                2, [810, min(7200, output_rate * 0.43)], "bandpass", fs=rate, output="sos"
            ),
            noise,
        )
        out += (
            air
            * 0.42
            * np.sqrt(rate / 44100)
            * force
            * breath
            * np.clip((note.gate - t) / 0.012, 0, 1)
        )
    rattle = knob("rattle")
    if np.any(rattle):
        # A loose bridge touches only one side of the waveform. Remove DC
        # from the resulting impacts before mixing the buzz into the body.
        contact = np.maximum(0, out - (0.025 + 0.32 * (1 - rattle)))
        buzz = signal.sosfilt(
            signal.butter(
                2, [480, min(8100, output_rate * 0.43)], "bandpass", fs=rate, output="sos"
            ),
            np.tanh(8 * contact),
        )
        out += 1.2 * rattle * buzz
    return out


def exchange(notes, rate):
    """Yield pitched returns between overlapping notes of one member.

    Input is sorted by start sample. Keep only active receivers and excite
    both directions from the original voices, so no path feeds back.
    """
    active = []
    for start, note, source in notes:
        keep = []
        end = start + len(source)
        for prior, other, signal_in, received in active:
            if prior + len(signal_in) <= start:
                if received is not None:
                    yield prior, other, _return(other, received, rate)
            else:
                keep.append((prior, other, signal_in, received))
        active = keep
        incoming = None
        for i, (prior, other, signal_in, received) in enumerate(active):
            offset = start - prior
            count = min(end - start, len(signal_in) - offset)
            if received is None:
                received = np.zeros_like(signal_in)
                active[i] = prior, other, signal_in, received
            if incoming is None:
                incoming = np.zeros_like(source)
            received[offset : offset + count] += source[:count]
            incoming[:count] += signal_in[offset : offset + count]
        active.append((start, note, source, incoming))
    for start, note, _, received in active:
        if received is not None:
            yield start, note, _return(note, received, rate)


def _return(note, incoming, rate):
    """Pick up the first six resting modes while this key is free to ring."""
    p = note.synth
    t = np.arange(len(incoming)) / rate
    gate = np.clip((note.gate - t) / 0.012, 0, 1)
    pickup = incoming * gate
    root = 440 * 2 ** ((note.sounding_midi - 69) / 12)
    result = np.zeros_like(pickup)
    for ratio, weight, lifetime in modes(p, p["body"])[:6]:
        hz = root * ratio
        if hz >= 0.47 * rate:
            continue
        seconds = (
            p.get("ring", 2) * lifetime / (1 + p.get("damping", 0.37) * max(ratio - 1, 0) * 0.68)
        )
        # Use the in-phase component of a stationary resonator for energy
        # transfer at unison. Its radius determines both loss and input gain.
        pole = np.exp((-np.log(1000) / seconds + 2j * np.pi * hz) / rate)
        level = min(1, (0.47 - hz / rate) / 0.05)
        result += (
            abs(weight) * level * signal.lfilter([2 * (1 - abs(pole))], [1, -pole], pickup).real
        )
    release = p.get("release", 0.25)
    envelope = np.clip((note.gate + release - t) / release, 0, 1) ** 2
    envelope *= np.minimum(1, t / p.get("attack", 0.008))
    return 1.65 * p["coupling"] * note.velocity * envelope * result
