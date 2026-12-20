"""Offline spectral voices, granulation and stereo room responses for one Studio note."""

from __future__ import annotations

from functools import lru_cache

import numpy as np
from scipy import signal

LIMITS = {
    "partial_mix": (0, 1),
    "grain": (0, 1),
    "grain_ms": (8, 250),
    "grain_rate": (2, 120),
    "grain_pitch": (-24, 24),
    "grain_position": (0, 1),
    "grain_spray": (0, 1),
    "grain_reverse": (0, 1),
    "grain_spread": (0, 1),
    "grain_detune": (0, 100),
    "grain_seed": (0, 2**32 - 1),
    "space": (0, 1),
    "space_delay": (0, 0.2),
    "space_decay": (0.12, 5),
    "space_width": (0, 1),
    "space_damping": (0, 1),
}
TARGETS = (
    "partial_mix",
    "grain",
    "grain_position",
    "grain_spray",
    "grain_reverse",
    "grain_spread",
    "grain_pitch",
    "space",
)
PARTIALS = {f"partial_{n}" for n in range(1, 65)}


def validate_partials(rows):
    """Read harmonic number, two gain endpoints and optional fine tuning in cents."""
    if not isinstance(rows, list) or not 1 <= len(rows) <= 24:
        raise ValueError("synth.partials expects 1 to 24 rows")
    numbers = set()
    for row in rows:
        if (
            not isinstance(row, list)
            or len(row) not in (3, 4)
            or type(row[0]) is not int
            or not 1 <= row[0] <= 64
            or any(type(x) not in (int, float) for x in row[1:])
            or not all(0 <= x <= 1 for x in row[1:3])
            or (len(row) == 4 and not -100 <= row[3] <= 100)
        ):
            raise ValueError("expected [harmonic 1-64, start 0-1, end 0-1, optional cents ±100]")
        if row[0] in numbers:
            raise ValueError("use each harmonic number once")
        numbers.add(row[0])
    return numbers


def additive(rows, phase, hz, rate, progress, mods):
    """Track the performed pitch, fading each partial below the output Nyquist limit."""
    result = np.zeros_like(phase)
    power = sum(max(row[1:3]) ** 2 for row in rows)
    for row in rows:
        n, start, end = row[:3]
        ratio = n * 2 ** ((row[3] if len(row) == 4 else 0) / 1200)
        gain = np.clip(start + (end - start) * progress + mods.get(f"partial_{n}", 0), 0, 1)
        fade = np.clip((0.47 - hz * ratio / rate) / 0.04, 0, 1)
        result += gain * fade * np.sin((2 * np.pi * ratio) * phase)
    return result * (0.82 / max(1, power**0.5))


def granulate(source, rate, gate, p, mods):
    """Overlap seeded, pitch-shifted Hann grains from the current note before its sub."""
    size = round(rate * p.get("grain_ms", 78) / 1000)
    hop = rate / p.get("grain_rate", 36)
    length = len(source)
    end = max(1, min(length, round(gate * rate)))
    centers = np.arange(0, length + size // 2, hop).round().astype(int)
    indices = np.minimum(centers, length - 1)

    def sample(key, default, low=0, high=1):
        values = p.get(key, default)
        mod = mods.get(key, 0)
        return np.clip(values + (mod[indices] if np.ndim(mod) else mod), low, high)

    rng = np.random.default_rng(p.get("grain_seed", 0))
    jitter, pitch, reverse, pan = rng.uniform(-1, 1, (4, len(indices)))
    scan = sample("grain_position", indices / end)
    offsets = scan * (end - 1) + jitter * sample("grain_spray", 0.12) * end
    shift = sample("grain_pitch", 0, -24, 24) + pitch * p.get("grain_detune", 12) / 100
    speeds = np.exp2(shift / 12) * np.where((reverse + 1) / 2 < sample("grain_reverse", 0), -1, 1)
    # Prefilter before reading faster than the original waveform.
    fastest = np.max(abs(speeds))
    if fastest > 1:
        source = signal.sosfiltfilt(signal.butter(6, 0.88 / fastest, output="sos"), source)
    window = np.hanning(size)
    axis = np.arange(size) - size // 2
    mid = np.zeros(length)
    side = np.zeros(length)
    weight = np.zeros(length)
    for at, offset, speed, position in zip(centers, offsets, speeds, pan, strict=True):
        start = max(0, at - size // 2)
        stop = min(length, at + size - size // 2)
        if stop <= start:
            continue
        span = slice(start - at + size // 2, stop - at + size // 2)
        # Reflect reads at the gate boundaries, even for extremely short attacks.
        peak = max(1, end - 1)
        loc = peak - abs((offset + axis[span] * speed) % (2 * peak) - peak)
        i = loc.astype(int)
        sample_values = source[i] + (source[np.minimum(i + 1, end - 1)] - source[i]) * (loc - i)
        grain = sample_values * window[span]
        mid[start:stop] += grain
        side[start:stop] += grain * position
        weight[start:stop] += window[span] ** 2
    norm = np.sqrt(np.maximum(weight, 1))
    return mid / norm, side / norm


@lru_cache(maxsize=12)
def impulse(rate, decay, damping):
    """Generate mid and side responses with early reflections and a diffuse late field."""
    length = round(rate * decay)
    t = np.arange(length) / rate
    rng = np.random.default_rng(143)
    out = []
    for side in (False, True):
        noise = rng.standard_normal(length)
        low = signal.sosfilt(signal.butter(2, 2750, fs=rate, output="sos"), noise)
        tail = low + (noise - low) * np.exp(-t * (24 * damping) / decay)
        tail *= np.exp(-6.91 * t / decay) * np.minimum(t / 0.047, 1) ** 2
        tail *= 0.62 / np.linalg.norm(tail)
        for j, delay in enumerate((0.0091, 0.0149, 0.0217, 0.0307, 0.0379, 0.0511, 0.0643)):
            offset = delay + (0.0019 * (-1) ** j if side else 0)
            tail[round(rate * offset)] += (0.49 if j % 3 else -0.49) * np.exp(-delay * 21)
        tail = signal.sosfilt(signal.butter(3, 195, "highpass", fs=rate, output="sos"), tail)
        tail[-round(0.009 * rate) :] *= np.linspace(1, 0, round(0.009 * rate))
        tail.flags.writeable = False
        out.append(tail)
    return tuple(out)


def space_tail(p, routed=False):
    """Reserve space when the room send is set directly or opened by modulation."""
    if routed or p.get("space") or any(item.split()[1] == "space" for item in p.get("routes", [])):
        return p.get("space_decay", 1.55) + p.get("space_delay", 0.02)
    return 0


def ambience(stereo, send, rate, p):
    """Add a parallel convolution return without feeding the delay taps back into it."""
    early = round(rate * p.get("space_delay", 0.02))
    ir = impulse(rate, p.get("space_decay", 1.55), p.get("space_damping", 0.56))
    middle = signal.oaconvolve(send, ir[0])
    sides = signal.oaconvolve(send, ir[1]) * p.get("space_width", 0.8)
    end = early + len(middle)
    wet = np.zeros((max(len(stereo), end), 2))
    wet[: len(stereo)] = stereo
    wet[early:end, 0] += middle - sides
    wet[early:end, 1] += middle + sides
    return wet
