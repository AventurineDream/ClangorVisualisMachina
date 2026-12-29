"""Procedural one-shots for individually built kit pieces.

These are musical mappings, not measured acoustic transfer functions. Membrane,
air, shell, stick and wire components decay separately. Cymbals scatter energy
across narrow inharmonic bands so the stick can speak above a diffuse wash.
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np
from scipy import signal

from .parts import BY_KEY, METALS
from .score import RUDIMENTS, Note

RATE = 44_100
TAU = 2 * np.pi
# Nominal head pitch in Hz, diameter and depth in inches.
HEADS = {
    35: (45, 22, 16),
    36: (53, 22, 16),
    37: (183, 14, 6),
    38: (183, 14, 6),
    40: (207, 14, 6),
    41: (76, 18, 16),
    43: (92, 16, 14),
    45: (111, 14, 12),
    47: (132, 12, 9),
    48: (155, 10, 8),
    50: (185, 8, 7),
}
# Material sets shell resonance ratio, relative projection and loss.
WOOD_METAL = {
    "maple": (2.18, 0.16, 1.15),
    "birch": (2.63, 0.24, 1.05),
    "brass": (3.21, 0.31, 0.78),
    "steel": (3.84, 0.37, 0.64),
}
ALLOYS = {"brass": (0.88, 1.38, 0.58), "b8": (1.11, 0.94, 1.2), "b20": (1, 0.77, 0.92)}
HARDNESS = {"felt": 0.04, "wood": 0.47, "nylon": 0.76, "steel": 1.0}


def length(key: int) -> float:
    """Bound natural tails independently of written gate and other players' noise draws."""
    if key in (42, 44, 37):
        return 0.31
    if key in (49, 51, 53, 57, 59):
        return 2.4
    return 1.1


def _band(x: np.ndarray, low: float, high: float) -> np.ndarray:
    return signal.sosfilt(signal.butter(2, (low, high), "bandpass", fs=RATE, output="sos"), x)


def _drum(key, p, t, noise, bright, hard, pos, force, tune, loss, chrome):
    root, diameter, depth = HEADS[key]
    kick = key in (35, 36)
    snare = key in (37, 38, 40)
    ratio, projection, friction = WOOD_METAL[p.get("material", "steel" if chrome else "maple")]
    depth_scale = (p.get("depth", depth) / depth) ** 0.5
    tension = 2 ** (1.44 * (p.get("tension", 0.5) - 0.5))
    f = root * tune * (diameter / p.get("diameter", diameter)) ** 0.86 * tension
    decay = (9 if kick else 17 if snare else 7.4) * loss / depth_scale**0.55
    # A stretched head starts sharp. Off-centre blows excite asymmetric modes.
    bend = (1.75 if kick else 0.65) * (0.42 + force) / tension**0.5
    phase = TAU * (f * t + bend * (1 - np.exp(-55 * t)))
    head = (1 - 0.55 * pos) * np.sin(phase)
    head += (0.1 + 0.54 * pos) * np.sin(1.594 * phase) * np.exp(-decay * 0.38 * t)
    head += (0.09 + 0.31 * bright) * np.sin(2.136 * phase) * np.exp(-decay * t)
    head += 0.17 * (1 - pos) * np.sin(2.296 * phase) * np.exp(-decay * 1.18 * t)
    air = np.sin(TAU * f * 0.93 / depth_scale**0.4 * t) * (1 - np.exp(-63 * t))
    body = (head + 0.45 * depth_scale * air) * np.exp(-decay * t)
    shell = np.sin(TAU * f * ratio / depth_scale**0.32 * t)
    shell += 0.48 * np.sin(TAU * f * ratio * 1.71 * t)
    shell *= np.exp(-decay * 1.5 * friction * t)
    tap = _band(noise, 400 + 1750 * hard, 2400 + 8700 * hard + 3700 * bright)
    tap *= (0.08 + 0.88 * hard * bright) * np.exp(-(102 + 105 * hard) * t)
    if key == 37:
        return (0.5 + projection) * shell * np.exp(-48 * t) + tap
    tone = body + projection * (0.31 + pos) * shell
    if kick:
        return np.tanh(1.68 * tone) + 0.85 * tap
    if not snare:
        return 0.89 * tone + tap
    count = p.get("wires", 20)
    slack = 1 - p.get("wire_tension", 0.55)
    # A loose strainer starts late, rattles against the bottom head and rings longer.
    contact = np.maximum(0, np.sin(phase * 0.52) + 0.55 * np.sin(1.27 * phase))
    excite = noise * (0.46 + (0.61 + 0.52 * slack) * contact)
    buzz = _band(excite, 580 + 1170 * (1 - slack), 3900 + 11200 * bright)
    # Two short wire resonances color the noisy contacts. A hard stroke also
    # excites a brief, broad band of upper drumhead modes above the body.
    for center in (1580, 3520):
        freq = center * (1.26 - 0.46 * slack)
        buzz += 0.92 * signal.lfilter(*signal.iirpeak(freq, 6, fs=RATE), excite)
    if spread := p.get("variation", 0):
        # The point of contact changes how much energy reaches the strainer.
        transfer = np.tanh(noise[5]) * spread
        buzz *= 1 + 0.34 * transfer
        tap *= 1 - 0.24 * transfer
        tone += 0.3 * spread * np.tanh(noise[6]) * shell
    buzz *= 1 - np.exp(-t / (0.00055 + 0.005 * slack))
    buzz *= np.exp(-(32 - 19 * slack) * loss * t)
    crack = _band(noise, 540, 2700 + 4500 * hard) * np.exp(-99 * t)
    return (
        0.9 * tone
        + tap
        + (0.18 + 0.62 * force * hard) * crack
        + (count / 20) ** 0.6 * (0.32 + 0.57 * bright) * buzz
    )


def _cymbal(key, p, t, noise, bright, hard, pos, force, tune, loss, chrome):
    name = BY_KEY[key]
    hats, ride = name == "hats", name == "ride"
    width = 14 if hats else 21 if ride else 18
    size = width / p.get("diameter", width)
    mass = p.get("thickness", 0.58 if chrome else 0.42)
    pitch, friction, sheen = ALLOYS[p.get("alloy", "b8" if chrome else "b20")]
    base = (910 if hats else 405 if ride else 535) * tune * size**1.36 * (0.61 + mass) * pitch
    decay = {42: 45, 44: 66, 46: 7.2}.get(key, 3.25 if ride else 2.8)
    decay *= loss * friction * size**0.5 / (0.78 + 0.45 * mass)
    blend = p.get("shimmer", 0)
    if blend:
        plate = _plate(key, t, noise, base, mass, decay, hard, bright, force, pos, sheen)
        if blend == 1:
            return plate
    # A small bank of resonators follows the struck plate. The highest modes
    # drop out before Nyquist even on a tiny, thick, high-pitched build.
    shimmer = np.zeros_like(t)
    for i, ratio in enumerate(
        (1, 1.43, 1.78, 2.38, 3.13, 3.87, 4.93, 6.24, 7.88, 9.69, 12.1, 15.7)
    ):
        freq = base * ratio
        if freq > RATE * 0.44:
            break
        q = 32 + 13 * (i % 4) + 110 * mass
        mode = signal.lfilter(*signal.iirpeak(freq, q, fs=RATE), noise)
        shimmer += mode * (q * RATE / (np.pi * freq)) ** 0.5 * (0.55 + 0.45 * np.cos(i * pos * 3))
    cloud = _band(noise, 3100 if hats else 1250, 6250 + 10700 * bright)
    bloom = 1 - np.exp(-t * (480 if hats else 50 + 90 * force))
    wash = 0.05 * shimmer + (0.11 + 0.23 * pos) * sheen * cloud
    wash *= bloom * np.exp(-decay * t)
    ping = np.sin(TAU * base * 2.92 * t) + 0.46 * np.sin(TAU * base * 4.136 * t)
    bell = (0.32 if key == 53 else 0.14 if ride else 0.035) * (1.28 - pos) * (0.45 + mass)
    tick = _band(noise, 1150, 3400 + 11600 * hard) * (0.14 + 0.47 * hard) * np.exp(-163 * t)
    original = (0.74 if hats else 0.86) * wash + tick + bell * ping * np.exp(-1.8 * decay * t)
    if blend:
        return np.sqrt(1 - blend) * original + np.sqrt(blend) * plate
    return original


def perform(note: Note, seed: int) -> np.ndarray:
    """Play each contact on a private stream, preserving the rest of the take."""
    if note.articulation not in RUDIMENTS:
        return strike(note, seed)
    hits = note.contacts
    start = round(hits[0][0] * RATE)
    offsets = [round(at * RATE) - start for at, _ in hits]
    result = np.zeros(offsets[-1] + round(length(round(note.midi)) * RATE))
    # Reuse up to sixteen alternating strikes for sustained rolls. The accent
    # of a flam or drag has the same excitation as a standalone stroke.
    bank = {}
    for i, ((at, velocity), offset) in enumerate(zip(hits, offsets, strict=True)):
        index = i % 16 if note.articulation == "roll" else i
        if index not in bank:
            sub = replace(note, velocity=max(0.001, velocity))
            draw = seed if at == note.onset else seed + index + 1
            bank[index] = strike(sub, draw) * (velocity / note.velocity) ** 1.25
        hit = bank[index]
        result[offset : offset + len(hit)] += hit
    return result


def _sweep(t, gate, noise, p, force, hard, bright, loss):
    """Brush bristles travel across the head and slow at the turn of the wrist."""
    phase = np.minimum(t / gate, 1)
    speed = np.sin(np.pi * phase) ** 0.65
    texture = {"clear": 0.66, "coated": 1.26, "double-ply": 0.84}[p.get("head", "clear")]
    grain = _band(noise, 470, 3400 + 6200 * bright)
    scratches = _band(noise, 4200, 10000 + 4000 * hard)
    ripple = 1 + 0.19 * np.sin(TAU * (9 * t + 3 * phase**2))
    root = 185 * (14 / p.get("diameter", 14)) ** 0.86 * 2 ** (1.44 * (p.get("tension", 0.5) - 0.5))
    head = signal.lfilter(*signal.iirpeak(root, 9, fs=RATE), noise)
    rub = (0.32 * grain + 0.12 * scratches * speed) * texture * ripple + 0.78 * head
    return rub * speed * (0.64 + 0.36 * force) / loss**0.36


def strike(note: Note, seed: int) -> np.ndarray:
    """Build a complete stroke from a private excitation, including mic coloration."""
    key = round(note.midi)
    p = note.part or {}
    gesture = note.articulation
    chrome = p.get("kit", note.kit) == "chrome"
    if gesture == "cross-stick":
        key = 37
    elif gesture in {"edge", "bow", "bell"} and key == 53:
        key = 51
    if key in (42, 46) and note.uses_technique:
        key = 46 if note.hat_gap > 0 else 42
    seconds = note.gate + 0.08 if gesture == "sweep" else length(key)
    if note.uses_technique and key in (42, 44, 46):
        seconds = 1.1
    t = np.arange(round(seconds * RATE)) / RATE
    noise = np.random.default_rng(seed).standard_normal(len(t))
    tune = (1.055 if chrome else 0.94) * (1 + 0.007 * np.tanh(noise[0]))
    loss = (0.84 if chrome else 1.13) * (0.65 + 0.7 * note.pressure)
    loss *= 2 ** (3.3 * (p.get("damping", 0.42) - 0.42))
    if note.articulation in {"muted", "staccato"}:
        loss *= 3
    metal = BY_KEY[key] in METALS
    pos = p.get("position", 0.69 if metal else 0.23)
    default = "nylon" if chrome else "felt" if key in (35, 36) else "wood"
    hard = HARDNESS[p.get("stick", default)]
    if gesture in {"edge", "bow", "bell"}:
        pos = {"edge": 0.97, "bow": 0.46, "bell": 0.075}[gesture]
        hard = min(1, hard + (0.22 if gesture == "bell" else 0.06))
        if gesture == "edge":
            loss *= 0.82
    elif gesture == "rimshot":
        pos, hard = 0.71, max(hard, 0.65)
    if note.uses_technique and key in (42, 44, 46):
        # Tune the gap continuously even if the same key plays the whole phrase.
        gap = note.hat_gap
        pressure = note.pedal_pressure if note.pedal_pressure is not None else 0.5
        loss *= (45 * (7.2 / 45) ** gap) / {42: 45, 44: 66, 46: 7.2}[key]
        loss *= 2 ** (1.8 * (pressure - 0.5))
        hard = np.clip(hard + 0.23 * (pressure - 0.5), 0, 1)
    if not metal:
        surface = p.get("head", "clear")
        if surface == "coated":
            hard *= 0.61
            loss *= 1.22
        elif surface == "double-ply":
            tune *= 0.89
            loss *= 1.46
            hard *= 0.77
        loss *= 1 + 2.6 * p.get("muffle", 0)
    if spread := p.get("variation", 0):
        # The private draw changes contact, not timing, accents or the band's RNG.
        dx, dh, df, dl = np.tanh(noise[1:5]) * spread
        pos = np.clip(pos + 0.22 * dx, 0, 1)
        hard = np.clip(hard + 0.21 * dh, 0, 1)
        tune *= 1 + 0.016 * df
        loss *= 1 + 0.21 * dl
    bright = 0.4 * note.brightness + 0.24 * note.velocity + 0.16 * note.bite + 0.2 * hard
    model = _cymbal if metal else _drum
    if gesture == "sweep":
        sound = _sweep(t, note.gate, noise, p, note.velocity, hard, bright, loss)
    else:
        sound = model(key, p, t, noise, bright, hard, pos, note.velocity, tune, loss, chrome)
    if gesture == "rimshot":
        rim = _drum(37, p, t, noise, bright, hard, pos, note.velocity, tune, loss, chrome)
        sound = 0.86 * sound + 0.96 * rim
    elif gesture == "cross-stick":
        click = np.sin(TAU * 1680 * t * tune) + 0.59 * np.sin(TAU * 2470 * t * tune)
        sound = 0.65 * sound + 0.63 * click * np.exp(-95 * t)
    elif gesture == "bell":
        width = 21 if key in {51, 59} else 18
        f = (1260 if width == 21 else 1620) * tune * width / p.get("diameter", width)
        phase = TAU * f * t
        sound = 0.55 * sound + 0.29 * (np.sin(phase) + 0.52 * np.sin(1.614 * phase)) * np.exp(
            -5.8 * loss * t
        )
    elif gesture == "edge":
        swell = _band(noise, 1550, 12700) * (1 - np.exp(-62 * t))
        sound += 0.21 * swell * np.exp(-4.3 * loss * t)
    if not metal and (surface != "clear" or p.get("muffle", 0)):
        # A second ply and surface muffling absorb upper partials preferentially.
        cutoff = {"coated": 7800, "double-ply": 5600, "clear": 18000}[surface]
        cutoff /= 1 + 5 * p.get("muffle", 0)
        sound = signal.sosfilt(signal.butter(2, cutoff, fs=RATE, output="sos"), sound)
    mic = p.get("mic", 0)
    if mic:
        # Blend a close pickup with a band-limited distant pickup and three early returns.
        far = _band(sound, 95, 6100)
        distant = far.copy()
        for delay, gain in ((0.0061, 0.41), (0.0113, -0.23), (0.0187, 0.22)):
            n = round(delay * RATE)
            distant[n:] += gain * far[:-n]
        sound = (1 - mic) * sound + mic * distant
    sound *= np.minimum(t / (0.0016 - 0.0013 * hard), 1)
    sound[-2205:] *= np.linspace(1, 0, 2205) ** 2
    return sound * 10 ** (p.get("level_db", 0) / 20)


def _plate(key, t, noise, base, mass, decay, hard, bright, force, pos, sheen):
    """Synthesize three overlapping mode clusters with independent rise and decay."""
    hats = key in (42, 44, 46)
    crash = key in (49, 57)
    # Stable irregular spacing gives each plate a repeatable set of beating
    # partials. Excitation phases vary per strike. An inverse transform keeps
    # the cost independent of the number of modes in a cluster.
    shape = np.random.default_rng(413 if hats else 827 if crash else 213)
    wash = np.zeros_like(t)
    for band, (ratio, count, spread, loss) in enumerate(
        ((2.6, 41, 0.42, 0.84), (6.3, 211, 0.53, 1.21), (14.8, 751, 0.52, 2.06))
    ):
        freq = base * ratio * np.exp(spread * shape.standard_normal(count))
        freq = np.concatenate([freq, freq * (1.003 + 0.012 * shape.random(count))])
        bins = np.rint(freq * len(t) / RATE).astype(int)
        weights = shape.uniform(0.3, 1, len(freq)) * np.sin((freq / base) ** 0.5 * (pos + 0.31) * 3)
        weights *= (freq > 280) & (freq < 19000)
        weights *= np.clip((19100 - freq) / 5000, 0, 1)
        # A sparse midrange below the edge noise keeps a ride's pitch legible.
        phases = TAU * noise[100 * band : 100 * band + len(freq)]
        spectrum = np.zeros(len(t) // 2 + 1, complex)
        np.add.at(spectrum, bins.clip(0, len(spectrum) - 1), weights * np.exp(1j * phases))
        modes = np.fft.irfft(spectrum, n=len(t))
        modes /= max(np.std(modes), 1e-5)
        gain = (0.057 if hats else 0.085, 0.088, 0.145 * bright * sheen)[band]
        rise = (650 if hats else 40 if crash else 105) * (0.62 + force)
        wash += gain * modes * (1 - np.exp(-rise * t)) * np.exp(-decay * loss * t)
    edge = _band(noise, 4200 if hats else 2600, 7800 + 10500 * bright)
    wash += edge * (0.07 + 0.16 * pos) * sheen * np.exp(-2.2 * decay * t)
    wash *= (0.52 + pos * 0.69) * (1.28 if crash else 0.88 if hats else 0.78)
    # The bell speaks immediately. A pair of close modes outlasts the attack.
    phase = TAU * base * t
    ping = np.sin(2.92 * phase) + 0.49 * np.sin(2.947 * phase) + 0.34 * np.sin(4.136 * phase)
    gain = 0.25 if key == 53 else 0.018 if hats or crash else 0.092
    ring = gain * (1.32 - pos) * (0.6 + mass) * ping * np.exp(-1.23 * decay * t)
    tip = _band(noise, 930, 3900 + 12000 * hard) * (0.2 + 0.41 * hard) * np.exp(-182 * t)
    return tip + ring + wash


def sympathetic(note: Note, voice: np.ndarray) -> np.ndarray:
    """Let the kick and toms drive the same kit's snare head and strainer."""
    key = round(note.midi)
    p = (note.parts or {}).get("snare", {})
    if key not in HEADS or BY_KEY[key] == "snare" or not (amount := p.get("sympathy", 0)):
        return voice
    chrome = p.get("kit", note.kit) == "chrome"
    root = 183 * (1.055 if chrome else 0.94) * (14 / p.get("diameter", 14)) ** 0.86
    root *= 2 ** (1.44 * (p.get("tension", 0.5) - 0.5))
    loss = (0.84 if chrome else 1.13) * (0.65 + 0.7 * note.pressure)
    loss *= 2 ** (3.3 * (p.get("damping", 0.42) - 0.42))
    # Shell conduction brings a short pressure pulse as well as airborne tone.
    delay = round(0.0027 * RATE)
    n = min(len(voice) - delay, round(0.55 * RATE))
    source = voice[:n]
    drive = np.abs(source) + 0.55 * source
    ring = signal.lfilter(*signal.iirpeak(root, np.pi * root / (18 * loss), fs=RATE), drive)
    envelope = signal.lfilter([0.012], [1, -0.988], abs(ring))
    tension = p.get("wire_tension", 0.55)
    grain = np.random.default_rng(int(source.view(np.uint64)[7])).standard_normal(n)
    wires = _band(grain, 820 + 1100 * tension, 7100 + 5300 * tension)
    buzz = wires * envelope * (p.get("wires", 20) / 20) ** 0.6 * (1.42 - tension)
    answer = amount * (0.67 * ring + 1.82 * buzz) * 10 ** (p.get("level_db", 0) / 20)
    answer[-220:] *= np.linspace(1, 0, 220)
    result = voice.copy()
    result[delay : delay + n] += answer
    return result
