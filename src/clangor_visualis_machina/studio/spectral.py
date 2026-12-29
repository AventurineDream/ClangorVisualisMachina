"""Offline spectral hold, frequency translation, linked dynamics and a diffuse delay."""

from __future__ import annotations

from functools import lru_cache

import numpy as np
from scipy import fft, signal

COMP = ("low_comp", "mid_comp", "high_comp")
TARGETS = (*COMP, "freeze", "shift", "shift_hz", "orbit")
LIMITS = {
    **dict.fromkeys(TARGETS, (0, 1)),
    "freeze_at": (0, 1),
    "shift_hz": (-1800, 1800),
    "comp_db": (-48, 0),
    "comp_attack": (0.001, 0.15),
    "comp_release": (0.01, 1),
    "lift": (0, 1),
    "orbit_beats": (0.0625, 1),
    "feedback": (0, 0.9),
    "diffusion": (0, 1),
    "orbit_width": (0, 1),
    "orbit_damping": (0, 1),
}


def hold(x, rate, gate, at, amount):
    """Propagate one window's peaks with phase increments estimated at capture."""
    size = 2 ** round(np.log2(rate * 0.046))
    hop = size // 4
    anchor = min(len(x) - 1, round(gate * at * rate))
    half = size // 2
    window = signal.windows.hann(size, sym=False)
    # Centre the selected window on the capture. Use its neighbour on the
    # side with more material, even when capture is near an endpoint.
    step = hop if anchor < len(x) // 2 else -hop
    padded = np.pad(x, half + hop)

    def frame(offset):
        i = anchor + hop + offset
        return fft.rfft(padded[i : i + size] * window)

    spectrum = frame(0)
    neighbor = frame(step)
    bins = np.arange(len(spectrum))
    expected = bins * (2 * np.pi * step / size)
    phase_error = np.angle(neighbor * spectrum.conj() * np.exp(-1j * expected))
    # Lock each lobe to one peak to keep a sustained off-bin sine coherent.
    peaks = signal.find_peaks(abs(spectrum))[0]
    if len(peaks):
        closest = peaks[np.searchsorted((peaks[:-1] + peaks[1:]) / 2, bins)]
        omega = ((expected + phase_error) / step)[closest]
    else:
        omega = expected / step
    spectrum[[0, -1]] = 0
    wet = np.zeros(len(x) - anchor + size)
    for offset in range(-hop, len(x) - anchor + half, hop):
        wave = fft.irfft(spectrum * np.exp(1j * omega * offset))
        start = half + offset
        # 'wet' starts half a window before capture.
        n = min(size, len(wet) - start)
        wet[start : start + n] += wave[:n] * window[:n]
    held = wet[half : half + len(x) - anchor] / 1.5
    fade = np.minimum(1, np.arange(len(held)) / hop)
    gain = fade * (amount[anchor:] if np.ndim(amount) else amount)
    result = x.copy()
    result[anchor:] += gain * (held - x[anchor:])
    return result


def translate(x, rate, output_rate, hz, blend):
    """Rotate an analytic signal in Hz. Reserve room below Nyquist before shifting."""
    peak = max(0, float(np.max(hz)))
    edge = 0.485 * output_rate - peak
    n = len(x)
    pad = min(n, round(rate * 0.025))
    data = np.pad(x, pad)
    size = fft.next_fast_len(len(data))
    freq = fft.rfftfreq(size, 1 / rate)
    bins = fft.rfft(data, size)
    bins *= np.clip((edge - freq) / (0.045 * output_rate), 0, 1)
    bins[1 : (size + 1) // 2] *= 2
    analytic = fft.ifft(bins, size)[pad : pad + n]
    turns = np.cumsum(hz) if np.ndim(hz) else hz * np.arange(1, n + 1)
    shifted = (analytic * np.exp(2j * np.pi / rate * turns)).real
    return x + blend * (shifted - x)


def _gain(band, rate, p):
    """Track linked mid/side RMS in two-millisecond blocks with a 6 dB soft knee."""
    hop = max(1, round(rate * 0.002))
    starts = np.arange(0, len(band), hop)
    power = np.add.reduceat(np.sum(band**2, axis=1), starts) / np.minimum(hop, len(band) - starts)
    db = 10 * np.log10(np.maximum(power, 1e-12))
    over = db - p.get("comp_db", -18)
    reduction = np.where(over > 3, over, np.maximum(over + 3, 0) ** 2 / 12)
    lift = p.get("lift", 0) * np.clip(-over * 0.45, 0, 9) * np.clip((db + 72) / 18, 0, 1)
    target = lift - 0.75 * reduction
    attack = np.exp(-hop / (rate * p.get("comp_attack", 0.008)))
    release = np.exp(-hop / (rate * p.get("comp_release", 0.085)))
    level = 0.0
    for j, value in enumerate(target):
        pole = attack if value < level else release
        level = value + (level - value) * pole
        target[j] = level
    return 10 ** (np.interp(np.arange(len(band)), starts, target) / 20)


def compress(mid, side, rate, p, amounts):
    """Mix only gain changes back into complementary low, middle and high bands."""
    pair = np.column_stack((mid, side))

    def split(hz, kind):
        return signal.sosfiltfilt(signal.butter(3, hz, kind, fs=rate, output="sos"), pair, axis=0)

    low = split(p.get("low_split", 160), "lowpass")
    high = split(p.get("high_split", 2200), "highpass")
    for band, depth in zip((low, pair - low - high, high), amounts, strict=True):
        if np.any(depth):
            pair += band * ((_gain(band, rate, p) - 1) * depth)[:, None]
    return pair[:, 0], pair[:, 1]


def orbit_tail(p, tempo, routed=False):
    """Bound recirculation and include the tail of sends opened only by a route."""
    if not (routed or p.get("orbit") or any(s.split()[1] == "orbit" for s in p.get("routes", []))):
        return 0
    beat = p.get("orbit_beats", 0.375) * 60 / tempo
    gain = max(p.get("feedback", 0.52), 0.001)
    trips = 1 + int(np.ceil(np.log(0.001) / np.log(gain))) if p.get("feedback", 0.52) else 1
    return min(7.0, beat * trips + 0.09)


def _scatter(x, lag, gain):
    """A Schroeder all-pass implemented one delay-length at a time."""
    y = -gain * x
    for i in range(lag, len(x), lag):
        n = min(lag, len(x) - i)
        y[i : i + n] += x[i - lag : i - lag + n] + gain * y[i - lag : i - lag + n]
    return y


@lru_cache(maxsize=12)
def _response(rate, delay, tail, feedback, diffusion, damping):
    """Four damped delay lines with a norm-preserving scattering junction."""
    count = round(tail * rate)
    delays = np.maximum(1, np.rint(delay * rate * np.array([1, 1, 0.733, 0.577])).astype(int))
    lines = np.zeros((4, count + max(delays)))
    lines[0, delays[0]] = 1
    # A pure swap at zero diffusion gives distinct left/right repeats.
    # Split energy into two shorter paths as diffusion increases.
    angle = diffusion * 1.07
    c, s = np.cos(angle), np.sin(angle)
    scatter = np.array([[0, c, s, 0], [c, 0, 0, s], [-s, 0, 0, c], [0, -s, c, 0]])
    block = min(delays)
    pole = np.exp(-2 * np.pi * (14500 * 0.1**damping) / rate)
    state = np.zeros((4, 1))
    for i in range(0, count, block):
        n = min(block, count - i)
        filtered, state = signal.lfilter(
            [1 - pole], [1, -pole], lines[:, i : i + n], axis=1, zi=state
        )
        routed = feedback * (scatter @ filtered)
        for channel, lag in enumerate(delays):
            lines[channel, i + lag : i + lag + n] += routed[channel]
    left = lines[0, :count] + lines[2, :count]
    right = lines[1, :count] - lines[3, :count]
    if diffusion:
        direct = left, right
        for seconds in (0.0113, 0.0071, 0.0047, 0.0031):
            left = _scatter(left, round(seconds * rate), diffusion * 0.72)
            right = _scatter(right, round(seconds * rate * 1.097), diffusion * 0.72)
        # Bring in the all-pass paths continuously from a punctual tap.
        dry, wet = np.cos(diffusion * np.pi / 2), np.sin(diffusion * np.pi / 2)
        left = dry * direct[0] + wet * left
        right = dry * direct[1] + wet * right
    # Keep recirculating bass out of the side channels and taper the finite tail.
    pair = np.column_stack((left, right))
    pair = signal.sosfilt(signal.butter(4, 185, "highpass", fs=rate, output="sos"), pair, axis=0)
    fade = round(rate * 0.035)
    pair[-fade:] *= np.linspace(1, 0, fade)[:, None]
    pair *= np.sqrt(1 - feedback**2)
    pair.flags.writeable = False
    return pair


def orbit(stereo, send, rate, tempo, p):
    """Return a stereo echo field in parallel with the existing room and delay."""
    ir = _response(
        rate,
        p.get("orbit_beats", 0.375) * 60 / tempo,
        orbit_tail(p, tempo, True),
        p.get("feedback", 0.52),
        p.get("diffusion", 0.64),
        p.get("orbit_damping", 0.48),
    )
    wet = signal.oaconvolve(send[:, None], ir, axes=0)
    mid = wet.mean(axis=1)
    side = (wet[:, 1] - wet[:, 0]) * 0.5 * p.get("orbit_width", 1)
    out = np.zeros((max(len(stereo), len(wet)), 2))
    out[: len(stereo)] = stereo
    out[: len(wet), 0] += mid - side
    out[: len(wet), 1] += mid + side
    return out
