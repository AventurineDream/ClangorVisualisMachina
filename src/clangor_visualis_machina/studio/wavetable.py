"""Offline wavetable voice with original harmonic frames and member-owned patches."""

from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np
from scipy import signal

from . import modal, spectral, texture, winds
from .modulation import active_targets, bindings, matrix, routes
from .performance import pitch_path, values, velocity_path
from .shaping import DRIVES, saturate, validate_points
from .tables import SIZE, custom_frames, import_cycles, validate_table

if TYPE_CHECKING:
    from .score import Note

BANKS = ("prism", "reed", "glass", "vowel")
LIMITS = {
    "position": (0, 1),
    "sweep": (-1, 1),
    "blend": (0, 1),
    "interval": (-24, 24),
    "voices": (1, 7),
    "detune": (0, 45),
    "rate": (0, 18),
    "depth": (0, 1),
    "cutoff": (40, 18000),
    "resonance": (0, 1),
    "contour": (-6, 6),
    "wobble": (-5, 5),
    "attack": (0.001, 4),
    "decay": (0.005, 4),
    "sustain": (0, 1),
    "release": (0.01, 4),
    "drive": (0, 1),
    "sub": (0, 1),
}
ADDITIONS = {
    **spectral.LIMITS,
    **texture.LIMITS,
    **modal.LIMITS,
    **dict.fromkeys(DRIVES, (0, 1)),
    "low_split": (70, 450),
    "high_split": (700, 6500),
    "position_b": (0, 1),
    "beats": (0.125, 16),
    "rise": (0.001, 8),
    "fall": (0.005, 8),
    "width": (0, 1),
    "fm": (0, 1),
    "warp": (0, 1),
    "fold": (0, 1),
    "formant": (0, 1),
    "vowel": (0, 1),
    "echo": (0, 1),
    "echo_beats": (0.125, 1),
}
LIMITS.update(ADDITIONS)
MOTION = {
    *ADDITIONS,
    *modal.FIELDS,
    "partials",
    "curve",
    "loop",
    "shape",
    "harmonics",
    "cosines",
    "routes",
}


def validate_synth(patch: dict) -> None:
    """Keep numeric parameters finite and oscillator choices local to the engine."""
    if not isinstance(patch, dict) or not patch:
        raise ValueError("synth must contain at least one setting")
    if "harmonics" in patch or "cosines" in patch:
        validate_table(patch)
        if "bank" in patch:
            raise ValueError("choose bank or harmonics for oscillator A")
    targets = {target for _, target, _ in routes(patch.get("routes", []))}
    targets.update(k for group in bindings(patch).values() for k, _ in group)
    modal.validate(patch, targets)
    numbers = texture.validate_partials(patch["partials"]) if "partials" in patch else set()
    for target in targets:
        if target in texture.PARTIALS and int(target.split("_")[1]) not in numbers:
            raise ValueError(f"route needs {target} in synth.partials")
    if ("partial_mix" in patch or "partial_mix" in targets) and not numbers:
        raise ValueError("partial_mix needs synth.partials")
    for field, value in patch.items():
        if field in ("macros", "harmonics", "cosines", "partials", "modes", *modal.CHOICES):
            continue
        if field in ("curve", "loop"):
            validate_points(field, value)
            continue
        if field == "routes":
            for source, _, _ in routes(value):
                if source in ("curve", "loop") and source not in patch:
                    raise ValueError(f"route requires synth.{source} points")
            continue
        if field == "shape":
            if value not in ("sine", "triangle", "ramp"):
                raise ValueError("synth.shape must be sine, triangle or ramp")
            continue
        if field in ("bank", "second"):
            if value not in BANKS:
                raise ValueError(f"synth.{field}: choose from {', '.join(BANKS)}")
            continue
        if field not in LIMITS:
            raise ValueError(f"unknown synth control {field!r}")
        low, high = LIMITS[field]
        if (
            (field in ("voices", "grain_seed", "body_seed") and type(value) is not int)
            or type(value) not in (float, int)
            or not low <= value <= high
        ):
            raise ValueError(f"synth.{field} must be in [{low}, {high}]")


def parse_synth(settings: list[str], *, partial: bool = False) -> dict:
    """Parse compact CLI assignments without evaluating expressions."""
    patch = {}
    for item in settings:
        key, sep, value = item.partition("=")
        if not sep or key in patch:
            raise ValueError("use each --synth control=value once")
        if key in (
            "macros",
            "harmonics",
            "corners",
            "cosines",
            "modes",
            "routes",
            "curve",
            "loop",
            "partials",
        ):
            patch[key] = json.loads(value)
        elif key in (
            "bank",
            "second",
            "shape",
            "model",
            "wave_a",
            "wave_b",
            "filter",
            *modal.CHOICES,
        ):
            patch[key] = value
        else:
            patch[key] = (
                int(value) if key in ("voices", "grain_seed", "body_seed", "seed") else float(value)
            )
    if not partial:
        validate_synth(patch)
    return patch


def synth_options(parser):
    """Use the same patch edits for listening and saving."""
    parser.add_argument(
        "--synth",
        action="append",
        metavar="CONTROL=VALUE",
        help="repeat for wavetable edits such as bank=glass",
    )
    parser.add_argument(
        "--route", action="append", help="replace routing, repeat for each 'source target depth'"
    )
    parser.add_argument(
        "--cycle-wav", type=Path, help="embed consecutive WAV cycles as oscillator A"
    )
    parser.add_argument(
        "--resample", metavar="PRESET", help="use a render of this member's sound as oscillator A"
    )
    parser.add_argument(
        "--frames", type=int, help="number of spectral snapshots (1 to 9, default 7)"
    )
    parser.add_argument(
        "--capture-tempo", type=float, help="tempo for the two-second source note (default 120)"
    )
    parser.add_argument("--cycles", type=int, help="number of equal cycles in the WAV (1 to 9)")


def synth_edits(args, rig=None, member=None) -> dict:
    """Read explicit CLI edits once, even when changing a whole score."""
    patch = parse_synth(args.synth, partial=True) if args.synth else {}
    if args.route:
        if "routes" in patch:
            raise ValueError("use either --route or --synth routes=...")
        patch["routes"] = args.route
    if args.resample is not None:
        if rig is None:
            raise ValueError("--resample needs a band rig")
        if args.cycle_wav or {"bank", "harmonics", "cosines"} & patch.keys():
            raise ValueError("choose one oscillator A source")
        patch.update(
            capture(
                rig,
                member,
                args.resample,
                7 if args.frames is None else args.frames,
                120 if args.capture_tempo is None else args.capture_tempo,
            )
        )
    elif args.frames is not None or args.capture_tempo is not None:
        raise ValueError("--frames and --capture-tempo require --resample")
    if args.cycle_wav:
        if {"harmonics", "cosines", "bank"} & patch.keys():
            raise ValueError("choose one oscillator A source")
        patch.update(import_cycles(args.cycle_wav, 1 if args.cycles is None else args.cycles))
    elif args.cycles is not None:
        raise ValueError("--cycles needs --cycle-wav")
    # An inherited curve can satisfy an edited route. Validate the complete patch at merge.
    return patch


def edit_synth(base: dict | None, edits: dict, instrument="wavetable") -> dict:
    """Replace both halves of an imported table when switching sources."""
    result = dict(base or {})
    if instrument in (
        "subtractive",
        "vector",
        "additive",
        "sax",
        "blackthorn",
        "grand-piano",
        *winds.NEW,
    ):
        from . import additive, clarinet, grand, sax, subtractive, vector

        validate = {
            "grand-piano": grand.validate,
            "vector": vector.validate,
            "subtractive": subtractive.validate,
            "additive": additive.validate,
            "sax": sax.validate,
            "blackthorn": clarinet.validate,
            **dict.fromkeys(winds.NEW, winds.validate),
        }[instrument]

        result.update(edits)
        validate(result)
        return result
    if "harmonics" in edits or "bank" in edits:
        for k in ("bank", "harmonics", "cosines"):
            result.pop(k, None)
    result.update(edits)
    if (
        ("body" in edits or "body_to" in edits)
        and "modes" not in edits
        and "custom" not in (result.get("body"), result.get("body_to"))
    ):
        result.pop("modes", None)
    validate_synth(result)
    return result


@lru_cache(maxsize=128)
def frames(bank: str, harmonics: int) -> np.ndarray:
    """Build nine periodic frames with no harmonics above the note's pitch limit."""
    h = np.arange(1, harmonics + 1, dtype=float)
    out = []
    for x in np.linspace(0, 1, 9):
        if bank == "prism":
            weights = h ** (-1.14 + 0.42 * x) * np.exp(-(h - 1) * (1 - x) ** 3 * 3.5)
        elif bank == "reed":
            weights = np.sin(np.pi * h * (0.5 - 0.42 * x)) / h**0.92
        elif bank == "glass":
            weights = (0.06 + 0.94 * np.cos(h * (0.62 + 1.3 * x)) ** 8) * h**-0.48
            weights[0] = 0.54
        else:
            weights = (
                0.08
                + np.exp(-(((h - 2 - 9 * x) / 1.7) ** 2))
                + 0.75 * np.exp(-(((h - 20 + 8 * x) / 2.9) ** 2))
            ) / h**0.42
            weights[0] = 0.32
        spectrum = np.zeros(SIZE // 2 + 1, dtype=complex)
        spectrum[1 : harmonics + 1] = -1j * weights
        wave = np.fft.irfft(spectrum, n=SIZE)
        out.append(0.58 * wave / np.std(wave))
    result = np.array(out)
    result.flags.writeable = False
    return result


def _osc(bank, phase, position, max_frequency, rate, recipe=None):
    count = min(192, int(0.46 * rate / max_frequency))
    if count < 1:
        return np.zeros_like(phase)
    if recipe and "harmonics" in recipe:
        table = custom_frames(
            tuple(map(tuple, recipe["harmonics"])),
            tuple(map(tuple, recipe.get("cosines", []))),
            count,
        )
    else:
        table = frames(bank, count)
    index = (phase % 1) * SIZE
    i = index.astype(int)
    frac = index - i
    i %= SIZE  # A tiny negative phase can round up to one cycle.
    if len(table) == 1:
        return table[0, i] * (1 - frac) + table[0, (i + 1) % SIZE] * frac
    scan = position * (len(table) - 1)
    j = np.minimum(scan.astype(int), len(table) - 2)
    k = scan - j
    a = table[j, i] * (1 - frac) + table[j, (i + 1) % SIZE] * frac
    b = table[j + 1, i] * (1 - frac) + table[j + 1, (i + 1) % SIZE] * frac
    return a + (b - a) * k


def _filter(x, cutoff, resonance, rate):
    """Move a resonant low-pass in short blocks, preserving both sample histories."""
    size = 64
    w = 2 * np.pi * np.clip(cutoff[::size], 32, 0.43 * rate) / rate
    c = np.cos(w)
    alpha = np.sin(w) / (2 * (0.68 + 5.6 * resonance**2))
    b = (1 - c) / (2 * (1 + alpha))
    a1 = -2 * c / (1 + alpha)
    a2 = (1 - alpha) / (1 + alpha)
    y = np.empty_like(x)
    for n, at in enumerate(range(0, len(x), size)):
        # Reconstruct the delay state from actual samples at each coefficient change.
        g, u, v = b[n], a1[n], a2[n]
        state = (
            [0.0, 0.0]
            if not at
            else [
                2 * g * x[at - 1] + g * x[at - 2] - u * y[at - 1] - v * y[at - 2],
                g * x[at - 1] - v * y[at - 1],
            ]
        )
        y[at : at + size], _ = signal.lfilter([g, 2 * g, g], [1, u, v], x[at : at + size], zi=state)
    return y


def voice(note: Note, rate: int, tempo: float = 120) -> np.ndarray:
    """Render one note with independent oscillator, scan and filter envelopes."""
    p = note.synth or {}
    output_rate = rate
    targets = {target for _, target, _ in routes(p.get("routes", []))}
    targets.update(active_targets(note))
    # Oversample nonlinear oscillator processing before the low-pass and sub.
    if any(
        p.get(k, 0) or k in targets for k in ("fm", "warp", "fold", "rattle", "friction", *DRIVES)
    ):
        rate *= 2
    release = p.get("release", 0.25)
    frames_out = round((note.gate + release) * output_rate)
    t = np.arange(frames_out * (rate // output_rate)) / rate
    held = np.minimum(t, note.gate)
    progress = held / note.gate
    attack, decay, sustain = p.get("attack", 0.008), p.get("decay", 0.25), p.get("sustain", 0.72)
    amp = np.minimum(1, held / attack) * (
        sustain + (1 - sustain) * np.exp(-4 * np.maximum(0, held - attack) / decay)
    )
    amp *= np.clip((note.gate + release - t) / release, 0, 1) ** 2
    pitch = (
        pitch_path(note.line, t)
        if note.line and note.line.steps
        else np.full_like(t, note.sounding_midi)
    )
    if note.glide_from is not None or note.articulation == "slide":
        origin = note.glide_from if note.glide_from is not None else note.midi - 2
        pitch += (origin - note.sounding_midi) * np.maximum(0, 1 - t / note.glide_seconds) ** 2
    pitch += (
        note.vibrato_depth
        * np.sin(2 * np.pi * note.vibrato_rate * t)
        * np.clip((t - note.vibrato_delay) / 0.08, 0, 1)
    )
    hz = 440 * np.exp2((pitch - 69) / 12)
    phase = np.cumsum(hz) / rate
    lfo = np.sin(2 * np.pi * p.get("rate", 1) * t)
    bite = (
        note.bite + (note.bite_to - note.bite) * progress if note.bite_to is not None else note.bite
    )
    pos = np.clip(
        p.get("position", 0.38)
        + p.get("sweep", 0) * progress
        + p.get("depth", 0) * lfo
        + 0.35 * bite,
        0,
        1,
    )
    if active_targets(note) or MOTION.intersection(p):
        mods = matrix(note, p, t, progress, amp, bite, lfo, tempo)
        if "pitch" in mods:
            hz *= np.exp2(np.clip(mods["pitch"], -24, 24) / 12)
            phase = np.cumsum(hz) / rate
        rendered = _moving(note, rate, output_rate, tempo, hz, phase, pos, amp, lfo, t, mods)
        return _stage(note, rendered, output_rate, mods.get("pan"), rate // output_rate)
    count = p.get("voices", 1)
    voices = np.linspace(-1, 1, count) if count > 1 else [0]
    blend = p.get("blend", 0)
    tone = np.zeros_like(t)
    maximum = np.max(hz)
    for bank, trans, gain in (
        (p.get("bank", "prism"), 0, 1 - blend),
        (p.get("second", "reed"), p.get("interval", 0), blend),
    ):
        if not gain:
            continue
        for index, side in enumerate(voices):
            mult = 2 ** ((trans + side * p.get("detune", 9) / 100) / 12)
            tone += gain * _osc(bank, phase * mult + index * 0.137, pos, maximum * mult, rate)
    tone /= math.sqrt(count)
    tone += p.get("sub", 0) * np.sin(np.pi * phase)
    if drive := p.get("drive", 0):
        # Oversample the nonlinearity to reduce foldback.
        hot = signal.resample_poly(tone, 2, 1)
        tone = signal.resample_poly(np.tanh((1 + 6 * drive) * hot), 1, 2)[: len(t)]
    motion = p.get("contour", 0) * np.exp(-4 * t / decay) + p.get("wobble", 0) * lfo
    cutoff = p.get("cutoff", 7600) * np.exp2(motion + 3 * (note.brightness - 0.5))
    result = _filter(tone, cutoff, p.get("resonance", 0.12), rate)
    accent = {"ghost": 0.34, "muted": 0.65}.get(note.articulation, 1)
    rendered = result * amp * accent * (0.16 + 0.14 * note.pressure) * velocity_path(note, t) ** 1.2
    return _stage(note, rendered, output_rate)


def _stage(note, audio, rate, pan=None, stride=1):
    """Control final width and balance after unison, grains and delay returns."""
    controls = ({"pan", "width"} & set(note.play or {})) - set((note.synth or {}).get("macros", {}))
    if not controls and pan is None:
        return audio
    lanes = dict(values(note, np.arange(len(audio)) / rate)) if controls else {}
    if "width" in controls and audio.ndim == 2:
        mid = audio.mean(axis=1, keepdims=True)
        audio = mid + (audio - mid) * np.asarray(lanes["width"])[..., None]
    if pan is not None or "pan" in controls:
        if pan is None:
            pan = 0.0
        elif np.ndim(pan):
            pan = pan[::stride][: len(audio)]
            pan = np.pad(pan, (0, len(audio) - len(pan)), mode="edge")
        if "pan" in controls:
            pan = pan + 2 * lanes["pan"] - 1
        theta = (1 + np.clip(pan, -1, 1)) * np.pi / 4
        gains = np.stack([np.cos(theta), np.sin(theta)], axis=-1) * math.sqrt(2)
        audio = (audio if audio.ndim == 2 else audio[:, None]) * gains
    return audio


def _vowels(x, position, rate):
    """Sweep three parallel resonances across rounded and open vowel shapes."""
    peaks = (
        (330, 490, 770, 510, 285),
        (790, 930, 1240, 1850, 2300),
        (2190, 2400, 2590, 2550, 3050),
    )
    out = np.zeros_like(x)
    for formants, bandwidth, gain in zip(peaks, (82, 112, 151), (4.6, 4.0, 2.8), strict=True):
        # Translate a moving band to DC and back so the filter poles stay fixed.
        freq = np.interp(position, np.linspace(0, 1, 5), formants)
        phase = 2 * np.pi / rate * (np.cumsum(freq) if np.ndim(freq) else freq * np.arange(len(x)))
        carrier = np.exp(1j * phase)
        pole = math.exp(-np.pi * bandwidth / rate)
        base = signal.lfilter([1 - pole], [1, -pole], x * carrier.conj())
        band = signal.lfilter([1 - pole], [1, -pole], base)
        out += 2 * gain * (band * carrier).real
    return out


def _sweep_filter(x, cutoff, resonance, rate):
    """Use trapezoidal state-variable integrators to keep fast cutoff jumps stable."""
    size = 64
    g = np.tan(np.pi * np.clip(cutoff[::size], 32, 0.43 * rate) / rate)
    q = 0.68 + 5.6 * resonance**2
    inv = 1 / (1 + g * (g + 1 / q))
    result = np.empty_like(x)
    band = low = 0.0
    for i, at in enumerate(range(0, len(x), size)):
        a = inv[i]
        h = g[i] * a
        b = g[i] * h
        # Convert the two integrator states to scipy's transposed direct form.
        # Keeping previous output samples instead can amplify a downward sweep.
        state = [h * band + (1 - b) * low, h * band - a * low]
        result[at : at + size], z = signal.lfilter(
            [b, 2 * b, b], [1, 2 * (b - a), 1 - 2 * h / q], x[at : at + size], zi=state
        )
        low = (z[0] - z[1]) / (1 - b + a)
        band = (z[1] + a * low) / h
    return result


def _moving(note, rate, output_rate, tempo, hz, phase, pos, amp, lfo, t, mods):
    """Route oscillator B into A and build a mono-compatible detuned side channel."""
    p = note.synth

    def knob(name, default=0):
        return np.clip(p.get(name, default) + mods.get(name, 0), 0, 1)

    a_pos = np.clip(pos + mods.get("position", 0), 0, 1)
    b_pos = knob("position_b", pos)
    blend = knob("blend")
    warp, fm, fold = knob("warp"), knob("fm"), knob("fold")
    width = knob("width")
    n = p.get("voices", 1)
    peak = np.max(hz)
    mid = np.zeros_like(t)
    side = np.zeros_like(t)
    amount = knob("partial_mix", 1) if "partials" in p else 0
    body_mix = knob("body_mix", 1) if "body" in p else 0
    need_source = p.get("exciter") == "oscillator" or not np.all(body_mix == 1)
    if need_source and not np.all(amount == 1):
        for j, spread in enumerate(np.linspace(-1, 1, n) if n > 1 else [0]):
            ratio = 2 ** (spread * p.get("detune", 9) / 1200)
            shifted = ratio * 2 ** (p.get("interval", 0) / 12)
            b = _osc(
                p.get("second", "reed"),
                phase * shifted + j * 0.137,
                b_pos,
                peak * shifted,
                output_rate,
            )
            base = phase * ratio + j * 0.137
            if np.any(fm):
                # Linear through-zero FM. B can drive A with the B mixer fader down.
                base = base + np.cumsum(3 * fm * np.tanh(b) * hz * ratio / rate)
            if np.any(warp):
                base += 0.155 * warp * np.sin(2 * np.pi * base)
            a = _osc(p.get("bank", "prism"), base, a_pos, peak * ratio, output_rate, p)
            pair = ((1 - blend) * a + blend * b) / math.sqrt(n)
            mid += pair
            side += spread * pair
    if need_source and "partials" in p:
        progress = np.minimum(t / note.gate, 1)
        partials = texture.additive(p["partials"], phase, hz, output_rate, progress, mods)
        mid = mid * (1 - amount) + amount * partials
        side *= 1 - amount
    if np.any(body_mix):
        response = modal.render(note, t, phase, hz, mid, rate, output_rate, knob)
        mid = mid * (1 - body_mix) + response * body_mix
        side *= 1 - body_mix
    if np.any(fold):
        folded = 1 - abs(((mid * (1 + 5 * fold) + 1) % 4) - 2)
        mid = mid * (1 - fold) + folded * fold
    # The sub stays out of the folding and clipping circuits.
    if drive := p.get("drive", 0):
        if rate == output_rate:
            hot = signal.resample_poly(mid, 2, 1)
            mid = signal.resample_poly(np.tanh((1 + 6 * drive) * hot), 1, 2)[: len(t)]
        else:
            mid = np.tanh((1 + 6 * drive) * mid)
    formant = knob("formant")
    if np.any(formant):
        mid = (1 - formant) * mid + formant * _vowels(mid, knob("vowel", 0.5), rate)
    amounts = [knob(name) for name in DRIVES]
    if any(np.any(a) for a in amounts):
        mid = saturate(mid, rate, p.get("low_split", 160), p.get("high_split", 2200), amounts)
    freeze = knob("freeze")
    if np.any(freeze):
        mid = spectral.hold(mid, rate, note.gate, p.get("freeze_at", 0.25), freeze)
    shift = knob("shift", 1)
    shift_hz = np.clip(p.get("shift_hz", 0) + mods.get("shift_hz", 0), -1800, 1800)
    if np.any(shift) and np.any(shift_hz):
        mid = spectral.translate(mid, rate, output_rate, shift_hz, shift)
    grain = knob("grain")
    unison = n > 1 and np.any(width)
    if unison:
        side *= width
    else:
        side.fill(0)
    grain_side = False
    if np.any(grain):
        grains, edges = texture.granulate(mid, rate, note.gate, p, mods)
        grain_width = knob("grain_spread", 0.75)
        mid = mid * (1 - grain) + grains * grain
        side = side * (1 - grain) + edges * grain * grain_width
        grain_side = np.any(grain_width)
    dynamics = [knob(name) for name in spectral.COMP]
    if any(np.any(depth) for depth in dynamics):
        mid, side = spectral.compress(mid, side, rate, p, dynamics)
    mid += p.get("sub", 0) * np.sin(np.pi * phase)
    motion = p.get("contour", 0) * np.exp(-4 * t / p.get("decay", 0.25)) + p.get("wobble", 0) * lfo
    cutoff = p.get("cutoff", 7600) * np.exp2(
        motion + 3 * (note.brightness - 0.5) + mods.get("cutoff", 0)
    )
    scale = amp * np.clip(1 + mods.get("level", 0), 0, 2)
    scale *= (
        velocity_path(note, t) ** 1.2
        * (0.16 + 0.14 * note.pressure)
        * {"ghost": 0.34, "muted": 0.65}.get(note.articulation, 1)
    )

    def finish(x):
        result = _sweep_filter(x, cutoff, p.get("resonance", 0.12), rate) * scale
        if rate != output_rate:
            result = signal.resample_poly(result, 1, 2)[
                : round((note.gate + p.get("release", 0.25)) * output_rate)
            ]
        return result

    center = finish(mid)
    echo = p.get("echo", 0)
    space = knob("space")
    orbit = knob("orbit")
    if (
        not np.any(width)
        and not echo
        and not grain_side
        and not texture.space_tail(p, "space" in mods)
        and not spectral.orbit_tail(p, tempo, "orbit" in mods)
    ):
        return center
    if unison or grain_side:
        spread = finish(side)
        spread = signal.sosfilt(
            signal.butter(2, 155, "highpass", fs=output_rate, output="sos"), spread
        )
    else:
        spread = np.zeros_like(center)
    stereo = np.column_stack([center - spread, center + spread])
    if echo:
        delay = round(p.get("echo_beats", 0.5) * 60 / tempo * output_rate)
        wet = np.zeros((len(center) + 3 * delay, 2))
        wet[: len(center)] = stereo
        repeats = signal.sosfilt(
            signal.butter(2, (175, 6100), "bandpass", fs=output_rate, output="sos"), center
        )
        for k in range(1, 4):
            wet[k * delay : k * delay + len(center), (k - 1) % 2] += (
                echo * 0.55 ** (k - 1) * repeats
            )
        stereo = wet
    if spectral.orbit_tail(p, tempo, "orbit" in mods):
        send = orbit[:: rate // output_rate] if np.ndim(orbit) else orbit
        stereo = spectral.orbit(stereo, center * send, output_rate, tempo, p)
    if texture.space_tail(p, "space" in mods):
        send = space[:: rate // output_rate] if np.ndim(space) else space
        return texture.ambience(stereo, center * send, output_rate, p)
    return stereo


def capture(rig, member, name, count=7, tempo=120):
    """Freeze a member's two-second A2 into editable, phase-aligned harmonic frames."""
    from .instruments import RATE

    if type(count) is not int or not 1 <= count <= 9 or not 20 <= tempo <= 400:
        raise ValueError("capture needs 1 to 9 frames and a tempo in [20, 400]")
    sound = rig.sound(member, name)
    if rig.members[member].instrument != "wavetable":
        raise ValueError("only wavetable presets can be resampled")
    note = rig.members[member].note(
        dict(member=member, time=0, duration=2, midi=45, velocity=0.8), sound
    )
    samples = voice(note, RATE, tempo)[: 2 * RATE]
    if samples.ndim == 2:
        samples = samples.mean(axis=1)
    # Sample six periods at a time. Refer every window to the original note onset.
    f0 = 110
    width = round(RATE * 6 / f0)
    time = np.arange(width) / RATE
    harmonics = np.arange(1, 65)
    basis = np.exp(-2j * np.pi * f0 * np.outer(time, harmonics)) * np.hanning(width)[:, None]
    offsets = np.linspace(0, len(samples) - width, count).round().astype(int)
    coefficients = np.stack([samples[i : i + width] for i in offsets]) @ basis
    coefficients *= np.exp(-2j * np.pi * f0 / RATE * np.outer(offsets, harmonics))
    peaks = abs(coefficients).max(axis=1)
    if peaks.max() < 1e-7:
        raise ValueError("no usable harmonics in this capture")
    # Skip rests by holding the nearest audible colour instead of normalizing noise.
    audible = np.flatnonzero(peaks >= peaks.max() * 1e-4)
    for i in range(count):
        if i not in audible:
            coefficients[i] = coefficients[audible[np.argmin(abs(audible - i))]]
    # Anchor the strongest shared partial, unwrapping its phase across frames.
    coefficients /= abs(coefficients).max(axis=1, keepdims=True)
    anchor = np.argmax(np.median(abs(coefficients), axis=0))
    angle = np.unwrap(np.angle(coefficients[:, anchor]) + np.pi / 2) / (anchor + 1)
    coefficients *= np.exp(-1j * np.outer(angle, harmonics))
    return dict(
        harmonics=(-coefficients.imag).round(6).tolist(),
        cosines=coefficients.real.round(6).tolist(),
    )
