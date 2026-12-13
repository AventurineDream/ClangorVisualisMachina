"""Synthesize play-along notes block by block, fast enough to play live.

Every engine is additive or FM synthesis evaluated with numpy over one block
(256 frames at 48 kHz, 5.3 ms). Partials keep their own phase across blocks, so
pitch can bend, glide and vibrate without clicks; a block's pitch curve is one
cumulative sum shared by every partial of a note. Nothing here reads the clock
or touches a device: `Synth.render` turns the notes it was given into stereo
floats, and `engine.py` decides when to call it and where the samples go.

Units: seconds, Hz, MIDI note numbers and semitones. Amplitudes are linear with
full scale at 1. Velocity runs 0 to 1. A note's tone (brightness) and velocity
are fixed when it starts, like a struck or bowed note; bend, vibrato and the
room apply to sounding notes too.

The output stays below full scale: a peak limiter with 1 dB of headroom follows
the room, and a soft clipper catches anything the limiter's release lets through.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from scipy.signal import lfilter

from .patches import Patch

RATE = 48_000
BLOCK = 256
TAU = 2.0 * math.pi
# Voices past this many are cut, quietest released voice first, so a hammered
# chord on a long-ringing instrument cannot pile up past the CPU's block budget.
MAX_VOICES = 24
# Vibrato settings: off, the patch's natural depth, and a deep, singing one.
VIBRATO_LEVELS = (0.0, 1.0, 2.4)
VIBRATO_NAMES = ("off", "natural", "deep")
# Spaces: reverb send scale, reverb time in seconds, and echo send.
SPACES: dict[str, tuple[float, float, float]] = {
    "dry": (0.15, 1.2, 0.0),
    "room": (1.0, 1.4, 0.0),
    "hall": (1.3, 3.6, 0.0),
    "echo": (0.9, 1.4, 0.42),
}
SPACE_NAMES = tuple(SPACES)
# Partials stop well under Nyquist and fade in the octave's last tenth, so bends
# and vibrato never fold a partial back down as an alias.
_NYQUIST_FADE = (0.40, 0.45)
# A decaying partial this quiet (about -70 dB) is dropped; until this many
# seconds into a note its envelope is computed exactly, sample by sample.
_INAUDIBLE = 3e-4
_EXACT_S = 0.05
_BEND_HEADROOM = 2.5  # semitones a note may still rise after it starts
# Per-voice output scale. Patch levels are balanced so a mezzo-forte phrase
# measures about -22 LUFS on every instrument: six loudness units under a
# -16 LUFS album master, so the player sits in the band rather than over it.
_VOICE_GAIN = 0.6
_LIMIT = 0.89  # -1 dBFS
_LIMIT_RELEASE_S = 0.25


def midi_hz(midi: float) -> float:
    """Return the equal-tempered frequency of a MIDI note, A4 (69) = 440 Hz."""
    return 440.0 * 2.0 ** ((midi - 69.0) / 12.0)


def _band_limit(frequencies: np.ndarray, rate: int) -> np.ndarray:
    """Return 0..1 weights that fade partials out below the Nyquist frequency."""
    low, high = (edge * rate for edge in _NYQUIST_FADE)
    return np.clip((high - frequencies) / (high - low), 0.0, 1.0)


def _rms_normalize(amps: np.ndarray, target: float = 0.35) -> np.ndarray:
    """Scale partial amplitudes so their summed sine waves have the target RMS."""
    power = float(np.sum(amps**2)) / 2.0
    return amps * (target / math.sqrt(power)) if power > 0 else amps


class _Partials:
    """Sine partials at fixed ratios of a shared, moving fundamental phase."""

    def __init__(self, ratios: np.ndarray, phases: np.ndarray) -> None:
        self.ratios = np.asarray(ratios, dtype=np.float64)
        self.phase = np.asarray(phases, dtype=np.float64)

    def waves(self, cum: np.ndarray) -> np.ndarray:
        """Return a (partials, n) array of sines and advance each phase.

        The block's sines are taken in single precision, three times faster and
        within a thousandth of a radian; the phase carried to the next block
        stays in double precision, so pitch never drifts.
        """
        ratios = self.ratios.astype(np.float32)
        phases = self.phase.astype(np.float32)[:, None] + ratios[:, None] * cum.astype(np.float32)
        self.phase = np.mod(self.phase + self.ratios * cum[-1], TAU)
        return np.sin(phases)

    def render(self, cum: np.ndarray, amps: np.ndarray) -> np.ndarray:
        """Sum the partials with per-partial (K,) or per-sample (K, n) amplitudes."""
        waves = self.waves(cum)
        if amps.ndim == 1:
            return amps @ waves
        return np.einsum("kn,kn->n", amps, waves)

    def keep(self, mask: np.ndarray) -> None:
        """Stop computing the partials `mask` leaves out; they never return."""
        self.ratios = self.ratios[mask]
        self.phase = self.phase[mask]


class _Decaying:
    """Partials that each fall away exponentially: plucked strings and struck bars.

    Partials below `_INAUDIBLE` are dropped for good, so a long tail costs less
    as its upper partials die. After the attack, each partial's decay inside a
    block is interpolated linearly from its exact start and end values.
    """

    def __init__(self, ratios: np.ndarray, amps: np.ndarray, decays: np.ndarray) -> None:
        keep = amps > _INAUDIBLE
        self.partials = _Partials(ratios[keep], np.zeros(int(keep.sum())))
        self.amps, self.decays = amps[keep], decays[keep]

    def render(self, cum: np.ndarray, t: np.ndarray) -> np.ndarray:
        if t[0] < _EXACT_S:
            amps = self.amps[:, None] * np.exp(-t[None, :] / self.decays[:, None])
            return self.partials.render(cum, amps)
        start = self.amps * np.exp(-t[0] / self.decays)
        alive = start > _INAUDIBLE
        if not alive.all():
            self.partials.keep(alive)
            self.amps, self.decays, start = self.amps[alive], self.decays[alive], start[alive]
        if not len(start):
            self.partials.waves(cum)
            return np.zeros(len(t))
        end = self.amps * np.exp(-t[-1] / self.decays)
        frac = np.linspace(0.0, 1.0, len(t))
        amps = start[:, None] + (end - start)[:, None] * frac[None, :]
        return self.partials.render(cum, amps)


class _Filter:
    """An IIR filter whose state survives from block to block."""

    def __init__(self, b: np.ndarray, a: np.ndarray) -> None:
        self.b, self.a = np.asarray(b, float), np.asarray(a, float)
        self.zi = np.zeros(max(len(self.a), len(self.b)) - 1)

    def __call__(self, x: np.ndarray) -> np.ndarray:
        y, self.zi = lfilter(self.b, self.a, x, zi=self.zi)
        return y


def _bandpass(rate: int, center: float, q: float) -> _Filter:
    """RBJ constant-peak band-pass biquad centered on `center` Hz."""
    center = min(center, 0.45 * rate)
    w = TAU * center / rate
    alpha = math.sin(w) / (2 * q)
    b = np.array([alpha, 0.0, -alpha])
    a = np.array([1 + alpha, -2 * math.cos(w), 1 - alpha])
    return _Filter(b / a[0], a / a[0])


def _lowpass(rate: int, cutoff: float, q: float = 0.707) -> _Filter:
    """RBJ low-pass biquad."""
    cutoff = min(cutoff, 0.45 * rate)
    w = TAU * cutoff / rate
    alpha = math.sin(w) / (2 * q)
    cos = math.cos(w)
    b = np.array([(1 - cos) / 2, 1 - cos, (1 - cos) / 2])
    a = np.array([1 + alpha, -2 * cos, 1 - alpha])
    return _Filter(b / a[0], a / a[0])


def _highpass(rate: int, cutoff: float) -> _Filter:
    """One-pole high-pass, for taking the rumble out of noise and cabinets."""
    pole = math.exp(-TAU * cutoff / rate)
    return _Filter(np.array([(1 + pole) / 2, -(1 + pole) / 2]), np.array([1.0, -pole]))


@dataclass
class Expression:
    """Performer controls the synthesizer reads on every block.

    Attributes:
        tone: Brightness offset, -1 (darker) to 1 (brighter), for new notes.
        vibrato: Index into `VIBRATO_LEVELS`.
        bend: Target pitch bend in semitones for sounding notes.
        space: Key of `SPACES`.
        tempo: Track tempo in beats per minute, which times the echo.
    """

    tone: float = 0.0
    vibrato: int = 1
    bend: float = 0.0
    space: str = "room"
    tempo: float = 100.0


class _Engine:
    """Shared engine interface: `pitch` adds engine pitch gestures, `render` sounds."""

    sustained = False

    def __init__(self, voice: Voice) -> None:
        self.voice = voice

    def pitch(self, t: np.ndarray) -> np.ndarray | None:
        """Return an extra pitch curve in semitones, or None."""
        return None

    def render(self, cum: np.ndarray, t: np.ndarray) -> np.ndarray:
        """Return one mono block before the voice envelope and gain."""
        raise NotImplementedError


class _Pluck(_Engine):
    """Harmonic string partials shaped by the pluck point, highs dying first."""

    def __init__(self, voice: Voice) -> None:
        super().__init__(voice)
        p, f0 = voice.patch.params, voice.f0
        count = max(1, min(32, int(0.45 * voice.rate / f0)))
        k = np.arange(1, count + 1, dtype=np.float64)
        stretch = 4e-4 * p["stiffness"]
        ratios = k * np.sqrt(1 + stretch * k**2)
        tilt = 1.0 + (1.0 - voice.brightness) * 0.9
        amps = np.abs(np.sin(math.pi * k * p["position"])) / k**tilt + 1e-4 / k
        amps *= _band_limit(f0 * ratios * 2 ** (_BEND_HEADROOM / 12), voice.rate)
        base = p["decay"] * min(2.0, (220.0 / f0) ** 0.3)
        decays = base / (1 + p["damping"] * 0.45 * (k - 1) ** 1.15)
        self.string = _Decaying(ratios, _rms_normalize(amps) * 1.6, decays)
        self.noise = p["noise"]
        self.pick = _highpass(voice.rate, 1200.0)

    def render(self, cum: np.ndarray, t: np.ndarray) -> np.ndarray:
        out = self.string.render(cum, t)
        if self.noise and t[0] < 0.05:
            burst = self.voice.noise(len(t)) * np.exp(-t / 0.006)
            out += self.pick(burst) * self.noise * 0.5
        return out


class _Mallet(_Engine):
    """Struck modal partials: bars, bells and tines, with optional gamelan beating."""

    def __init__(self, voice: Voice) -> None:
        super().__init__(voice)
        p, f0 = voice.patch.params, voice.f0
        ratios = np.array(p["ratios"], dtype=np.float64)
        hardness = min(1.0, max(0.0, p["hardness"] + 0.35 * (voice.velocity - 0.5)))
        hardness = min(1.0, max(0.0, hardness + 0.4 * (voice.brightness - 0.5)))
        weights = ratios ** -(1.7 - 1.3 * hardness)
        decays = p["decay"] * min(2.0, (440.0 / f0) ** 0.25) / ratios ** p["damping"]
        if p["beat"] > 0:
            # A second, slightly sharp copy of the lowest two modes beats against
            # the first at `beat` Hz, the shimmer of a paired gamelan bar.
            pair = ratios[:2] * (1 + p["beat"] / f0)
            ratios = np.concatenate([ratios, pair])
            weights = np.concatenate([weights, weights[:2]])
            decays = np.concatenate([decays, decays[:2]])
        weights = weights * _band_limit(f0 * ratios * 2 ** (_BEND_HEADROOM / 12), voice.rate)
        self.bar = _Decaying(ratios, _rms_normalize(weights) * 1.5, decays)
        self.hardness = hardness
        self.strike = _lowpass(voice.rate, 1500 + 6000 * hardness)

    def render(self, cum: np.ndarray, t: np.ndarray) -> np.ndarray:
        out = self.bar.render(cum, t)
        if t[0] < 0.04:
            burst = self.voice.noise(len(t)) * np.exp(-t / (0.002 + 0.006 * self.hardness))
            out += self.strike(burst) * (0.15 + 0.45 * self.hardness)
        return out


class _FM(_Engine):
    """Two-operator FM: a carrier whose spectrum opens with velocity and fades."""

    def __init__(self, voice: Voice) -> None:
        super().__init__(voice)
        p, f0 = voice.patch.params, voice.f0
        self.sustained = p["sustain"] > 0.5
        self.ratio = p["ratio"]
        taming = min(1.0, (700.0 / f0) ** 0.6)
        self.index = p["index"] * (0.35 + 0.65 * voice.velocity) * (0.5 + voice.brightness) * taming
        self.index_decay = p["index_decay"]
        self.decay = p["decay"] * min(2.0, (262.0 / f0) ** 0.3)
        self.sustain = p["sustain"]
        self.click = p["click"] * voice.velocity
        self.phase = np.zeros(3)
        nyquist = _band_limit(np.array([f0 * 7.1]), voice.rate)[0]
        self.click *= nyquist

    def render(self, cum: np.ndarray, t: np.ndarray) -> np.ndarray:
        carrier = self.phase[0] + cum
        modulator = self.phase[1] + self.ratio * cum
        tine = self.phase[2] + 7.1 * cum
        self.phase = np.mod(np.array([carrier[-1], modulator[-1], tine[-1]]), TAU)
        index = self.index * (0.25 + 0.75 * np.exp(-t / self.index_decay))
        amp = self.sustain + (1 - self.sustain) * np.exp(-t / self.decay)
        out = np.sin(carrier + index * np.sin(modulator)) * amp * 0.5
        if self.click and t[0] < 0.1:
            out += np.sin(tine) * self.click * 0.25 * np.exp(-t / 0.012)
        return out


class _Bowed(_Engine):
    """A bowed harmonic stack shaped by one body formant, with bow hair noise."""

    sustained = True

    def __init__(self, voice: Voice) -> None:
        super().__init__(voice)
        p, f0 = voice.patch.params, voice.f0
        count = max(1, min(int(p["partials"]), int(0.45 * voice.rate / f0)))
        k = np.arange(1, count + 1, dtype=np.float64)
        tilt = p["tilt"] + (0.5 - voice.brightness) * 0.8 - (voice.velocity - 0.5) * 0.4
        amps = k ** -max(0.3, tilt)
        octaves = np.log2(k * f0 / p["formant"])
        amps *= 1 + p["formant_gain"] * np.exp(-(octaves**2) / (2 * 0.4**2))
        amps *= _band_limit(f0 * k * 2 ** (_BEND_HEADROOM / 12), voice.rate)
        self.amps = _rms_normalize(amps)
        self.partials = _Partials(k, voice.rng.uniform(0, TAU, count))
        self.noise = p["noise"]
        self.hair = _bandpass(voice.rate, max(p["formant"], 2.5 * f0), 0.9)

    def render(self, cum: np.ndarray, t: np.ndarray) -> np.ndarray:
        out = self.partials.render(cum, self.amps)
        if self.noise:
            out += self.hair(self.voice.noise(len(t))) * self.noise * 0.12
        return out


class _Wind(_Engine):
    """Soft harmonics over a breath band tuned to the note, chiffing at the start."""

    sustained = True

    def __init__(self, voice: Voice) -> None:
        super().__init__(voice)
        p, f0 = voice.patch.params, voice.f0
        harmonics = np.array(p["harmonics"], dtype=np.float64)
        k = np.arange(1, len(harmonics) + 1, dtype=np.float64)
        amps = harmonics * (0.55 + 0.9 * voice.brightness) ** (k - 1)
        amps *= _band_limit(f0 * k * 2 ** (_BEND_HEADROOM / 12), voice.rate)
        self.amps = _rms_normalize(amps)
        self.partials = _Partials(k, voice.rng.uniform(0, TAU, len(k)))
        self.noise = p["noise"]
        self.chiff = p["chiff"] * (0.5 + voice.velocity)
        self.breath = _bandpass(voice.rate, f0, 6.0)
        self.hiss = _highpass(voice.rate, 3000.0)
        self.chiff_band = _bandpass(voice.rate, min(3 * f0, 9000.0), 2.0)

    def render(self, cum: np.ndarray, t: np.ndarray) -> np.ndarray:
        out = self.partials.render(cum, self.amps)
        noise = self.voice.noise(len(t))
        if self.noise:
            out += self.breath(noise) * self.noise * 0.9
            out += self.hiss(noise) * self.noise * 0.04
        if self.chiff and t[0] < 0.12:
            out += self.chiff_band(noise) * self.chiff * 0.6 * np.exp(-t / 0.03)
        return out


class _Reed(_Engine):
    """Reeds and brass: odd/even balance, a spectrum that blooms then settles."""

    sustained = True

    def __init__(self, voice: Voice) -> None:
        super().__init__(voice)
        p, f0 = voice.patch.params, voice.f0
        count = max(2, min(int(p["partials"]), int(0.45 * voice.rate / f0)))
        self.k = np.arange(1, count + 1, dtype=np.float64)
        shape = np.where(self.k % 2 == 0, 1.0 - p["odd"] * 0.92, 1.0)
        shape *= _band_limit(f0 * self.k * 2 ** (_BEND_HEADROOM / 12), voice.rate)
        self.shape = shape
        self.tilt = p["tilt"] - (voice.velocity - 0.5) * 0.7 - (voice.brightness - 0.5) * 0.7
        self.bloom = p["bloom"]
        self.scoop = p["scoop"]
        self.partials = _Partials(self.k, voice.rng.uniform(0, TAU, count))
        self.noise = p["noise"]
        self.breath = _highpass(voice.rate, 1500.0)
        steady = self.shape * self.k ** -max(0.4, self.tilt)
        self.scale = 0.35 / math.sqrt(float(np.sum(steady**2)) / 2)

    def pitch(self, t: np.ndarray) -> np.ndarray | None:
        if not self.scoop:
            return None
        return -self.scoop * np.exp(-t / 0.045)

    def render(self, cum: np.ndarray, t: np.ndarray) -> np.ndarray:
        # The spectrum is darker while the note speaks, then opens: the
        # brassy "bloom" a player gets by pushing breath into the attack.
        speaking = np.clip(1.0 - t / 0.15, 0.0, 1.0)
        tilt = np.maximum(0.4, self.tilt + self.bloom * 0.9 * speaking)
        amps = self.shape[:, None] * np.exp(-tilt[None, :] * np.log(self.k)[:, None])
        out = self.partials.render(cum, amps) * self.scale
        if self.noise:
            out += self.breath(self.voice.noise(len(t))) * self.noise * 0.05
        return out


_DRAWBAR_RATIOS = np.array([0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0])


class _Organ(_Engine):
    """Drawbar partials with an optional rotor, percussion chime and glass air."""

    sustained = True

    def __init__(self, voice: Voice) -> None:
        super().__init__(voice)
        p, f0 = voice.patch.params, voice.f0
        bars = np.array(p["drawbars"], dtype=np.float64)
        upper = np.where(_DRAWBAR_RATIOS > 2, 0.4 + 1.2 * voice.brightness, 1.0)
        amps = bars * upper * _band_limit(f0 * _DRAWBAR_RATIOS * 1.2, voice.rate)
        if not amps.any():
            amps[1] = 1.0
        self.amps = _rms_normalize(amps)
        self.partials = _Partials(_DRAWBAR_RATIOS, voice.rng.uniform(0, TAU, len(amps)))
        self.rotary = p["rotary"]
        self.rotor_offsets = voice.rng.uniform(0, TAU, len(amps))
        self.chime = p["chime"] * voice.velocity
        chime_amps = np.array([0.0, 0.0, 0.0, 1.0, 0.7, 0, 0, 0, 0])
        self.chime_amps = chime_amps * _band_limit(f0 * _DRAWBAR_RATIOS * 1.2, voice.rate)
        self.air = p["air"]
        self.air_band = _bandpass(voice.rate, min(4 * f0, 8000.0), 1.2)

    def render(self, cum: np.ndarray, t: np.ndarray) -> np.ndarray:
        amps = self.amps
        if self.rotary:
            rotor = np.sin(TAU * 6.3 * t[None, :] + self.rotor_offsets[:, None])
            amps = amps[:, None] * (1 + self.rotary * 0.35 * rotor)
        if self.chime and t[0] < 1.2:
            chime = self.chime_amps[:, None] * self.chime * np.exp(-t[None, :] / 0.22)
            amps = (amps if amps.ndim == 2 else amps[:, None]) + chime
        out = self.partials.render(cum, amps)
        if self.air:
            swell = 0.6 + 0.4 * np.sin(TAU * 0.7 * t)
            out += self.air_band(self.voice.noise(len(t))) * self.air * 0.35 * swell
        return out


class _Pad(_Engine):
    """Detuned harmonic stacks whose brightness breathes slowly."""

    sustained = True

    def __init__(self, voice: Voice) -> None:
        super().__init__(voice)
        p, f0 = voice.patch.params, voice.f0
        stack = int(p["stack"])
        count = max(1, min(int(p["partials"]), 48 // stack, int(0.45 * voice.rate / f0)))
        spread = np.linspace(-1, 1, stack) * p["detune"] if stack > 1 else np.zeros(1)
        k = np.arange(1, count + 1, dtype=np.float64)
        ratios = (k[None, :] * 2 ** (spread[:, None] / 1200)).ravel()
        self.k = np.tile(k, stack)
        self.limit = _band_limit(f0 * ratios * 2 ** (_BEND_HEADROOM / 12), voice.rate)
        self.tilt = p["tilt"] + (0.5 - voice.brightness) * 0.8
        self.movement = p["movement"]
        self.lfo = voice.rng.uniform(0, TAU)
        self.partials = _Partials(ratios, voice.rng.uniform(0, TAU, len(ratios)))
        steady = self.limit * self.k**-self.tilt
        self.scale = 0.35 / math.sqrt(float(np.sum(steady**2)) / 2)

    def render(self, cum: np.ndarray, t: np.ndarray) -> np.ndarray:
        breathe = self.movement * 0.6 * math.sin(TAU * 0.11 * float(t[0]) + self.lfo)
        amps = self.limit * self.k ** -max(0.3, self.tilt + breathe)
        return self.partials.render(cum, amps) * self.scale


class _Pulse(_Engine):
    """A band-limited pulse wave, optionally falling into pitch like a scanner blip."""

    def __init__(self, voice: Voice) -> None:
        super().__init__(voice)
        p, f0 = voice.patch.params, voice.f0
        self.drop = p["drop"]
        self.drop_time = p["drop_time"]
        top = f0 * 2 ** ((self.drop + _BEND_HEADROOM) / 12)
        count = max(1, min(40, int(0.45 * voice.rate / top)))
        k = np.arange(1, count + 1, dtype=np.float64)
        amps = np.abs(np.sin(math.pi * k * p["width"])) / k
        amps *= np.exp(-(k - 1) * (1 - voice.brightness) * 0.12)
        amps *= _band_limit(top * k, voice.rate)
        self.amps = _rms_normalize(amps) * 0.8
        self.partials = _Partials(k, np.zeros(count))
        self.decay = p["decay"]
        self.sustain = p["sustain"]

    def pitch(self, t: np.ndarray) -> np.ndarray | None:
        if not self.drop:
            return None
        return self.drop * np.exp(-t / self.drop_time)

    def render(self, cum: np.ndarray, t: np.ndarray) -> np.ndarray:
        amp = self.sustain + (1 - self.sustain) * np.exp(-t / self.decay)
        return self.partials.render(cum, self.amps) * amp


class _Fuzz(_Engine):
    """A sawtooth stack through a soft clipper and a speaker-cabinet low-pass."""

    def __init__(self, voice: Voice) -> None:
        super().__init__(voice)
        p, f0 = voice.patch.params, voice.f0
        # Clipping makes harmonics several times the input's; the input stops
        # at 4 kHz and a steep cabinet keeps what folds past Nyquist far down.
        count = max(1, min(int(p["partials"]), int(4000.0 / f0)))
        k = np.arange(1, count + 1, dtype=np.float64)
        amps = 1.0 / k
        self.amps = amps / float(np.sum(amps)) * 1.4
        self.partials = _Partials(k, np.zeros(count))
        self.drive = p["drive"] * (0.4 + 0.6 * voice.velocity)
        self.norm = math.tanh(self.drive)
        self.decay = p["decay"]
        self.sustain = p["sustain"]
        cutoff = p["cab"] * (0.6 + 0.8 * voice.brightness)
        self.cab = (_lowpass(voice.rate, cutoff, 0.9), _lowpass(voice.rate, cutoff * 1.4, 0.6))
        self.low_cut = _highpass(voice.rate, 90.0)

    def render(self, cum: np.ndarray, t: np.ndarray) -> np.ndarray:
        amp = self.sustain + (1 - self.sustain) * np.exp(-t / self.decay)
        raw = self.partials.render(cum, self.amps) * amp
        clipped = np.tanh(self.drive * raw) / self.norm
        return self.low_cut(self.cab[1](self.cab[0](clipped))) * 0.45


ENGINE_CLASSES: dict[str, type[_Engine]] = {
    "pluck": _Pluck,
    "mallet": _Mallet,
    "fm": _FM,
    "bowed": _Bowed,
    "wind": _Wind,
    "reed": _Reed,
    "organ": _Organ,
    "pad": _Pad,
    "pulse": _Pulse,
    "fuzz": _Fuzz,
}


class Voice:
    """One sounding note: pitch curve, envelope, engine and stereo placement.

    Args:
        patch: Instrument to play.
        midi: MIDI note number.
        velocity: Strike strength, 0 to 1.
        brightness: Tone at the attack, 0 to 1 (patch tone plus the player's).
        rate: Sample rate in Hz.
        seed: Seeds the voice's noise and random phases.
        glide_from: For a legato mono note, the MIDI pitch it slides from.
    """

    def __init__(
        self,
        patch: Patch,
        midi: float,
        velocity: float,
        brightness: float,
        *,
        rate: int = RATE,
        seed: int = 0,
        glide_from: float | None = None,
    ) -> None:
        self.patch, self.midi, self.velocity = patch, float(midi), velocity
        self.brightness = min(1.0, max(0.0, brightness))
        self.rate = rate
        self.rng = np.random.default_rng(seed)
        self.f0 = midi_hz(self.midi)
        self.age = 0
        self.released: int | None = None
        self.release_s = patch.release
        self.finished = False
        self.stolen = False
        self.level = 1.0  # peak of the last rendered block, for voice stealing
        self.gain = patch.level * velocity**1.5 * _VOICE_GAIN
        angle = (patch.pan + 1.0) * math.pi / 4.0
        self.pan = np.array([math.cos(angle), math.sin(angle)]) * math.sqrt(2.0)
        self.vibrato_phase = self.rng.uniform(0, TAU)
        self.vibrato_rate = patch.vibrato_rate * self.rng.uniform(0.96, 1.04)
        self.bend = 0.0
        self.glide = 0.0 if glide_from is None else float(glide_from) - self.midi
        self.glide_age = 0
        self.engine = ENGINE_CLASSES[patch.engine](self)

    def noise(self, n: int) -> np.ndarray:
        """Return white noise for this voice's breath, bow and strike sounds."""
        return self.rng.standard_normal(n)

    def release(self, seconds: float | None = None) -> None:
        """Start the release; the voice finishes on its own when it is silent.

        Args:
            seconds: Release time override, such as a fast cut for a stolen voice.
        """
        if seconds is not None:
            self.release_s = min(self.release_s, seconds)
        if self.released is None:
            self.released = self.age

    def steal(self) -> None:
        """Fade out in 30 ms to make room for another note."""
        self.stolen = True
        self.release(0.03)

    def retarget(self, midi: float) -> None:
        """Slide a sounding mono voice to a new pitch without a new attack."""
        current = self.midi + self.glide * self._glide_left(self.glide_age)
        self.midi = float(midi)
        self.glide = current - self.midi
        self.glide_age = 0
        self.released = None

    def _glide_left(self, age: int | np.ndarray) -> float | np.ndarray:
        if not self.patch.glide:
            return 0.0 * age
        return np.exp(-np.asarray(age) / (self.patch.glide * self.rate / 3.0))

    def render(self, n: int, expression: Expression) -> np.ndarray:
        """Return an (n, 2) stereo block of this voice and advance its clock."""
        index = np.arange(n)
        t = (self.age + index) / self.rate
        # Bend eases toward its target over about 60 ms, as a finger would.
        target = expression.bend
        step = 1.0 - math.exp(-n / (0.06 * self.rate))
        bend_end = self.bend + (target - self.bend) * step
        semitones = self.bend + (bend_end - self.bend) * (index + 1) / n
        self.bend = bend_end
        if self.glide:
            semitones = semitones + self.glide * self._glide_left(self.glide_age + index)
        extra = self.engine.pitch(t)
        if extra is not None:
            semitones = semitones + extra
        depth = self.patch.vibrato_depth * VIBRATO_LEVELS[expression.vibrato]
        lfo = None
        if depth:
            # Vibrato arrives after the attack, the way a player settles a note.
            onset = np.clip((t - 0.12) / 0.35, 0.0, 1.0) if self.engine.sustained else 1.0
            phase = self.vibrato_phase + TAU * self.vibrato_rate * index / self.rate
            self.vibrato_phase = (
                self.vibrato_phase + TAU * self.vibrato_rate * n / self.rate
            ) % TAU
            lfo = np.sin(phase) * onset * depth
            if self.patch.vibrato == "pitch":
                semitones = semitones + lfo
        midi = self.midi + semitones
        increments = TAU * 440.0 * np.exp2((midi - 69.0) / 12.0) / self.rate
        cum = np.cumsum(increments)
        mono = self.engine.render(cum, t)
        if lfo is not None and self.patch.vibrato == "amplitude":
            mono = mono * (1.0 + 0.45 * lfo)
        envelope = np.minimum(1.0, t / self.patch.attack)
        envelope = 1.0 - (1.0 - envelope) ** 2
        if self.released is not None:
            since = (self.age + index - self.released) / self.rate
            # -40 dB at the patch's release time.
            fall = np.exp(-np.maximum(since, 0.0) * 4.6 / self.release_s)
            envelope = envelope * fall
            if since[-1] > self.release_s * 1.3:
                self.finished = True
        self.age += n
        if self.glide:
            self.glide_age += n
        out = mono * envelope * self.gain
        self.level = float(np.max(np.abs(out)))
        if self.age > self.rate * 0.5 and not self.engine.sustained and self.level < 1e-5:
            self.finished = True
        return out[:, None] * self.pan[None, :]


class _Delay:
    """A ring buffer read at least one block behind where it is written."""

    def __init__(self, length: int, channels: int) -> None:
        self.buffer = np.zeros((length, channels))
        self.write = 0

    def read(self, delay: int, n: int) -> np.ndarray:
        start = (self.write - delay) % len(self.buffer)
        return np.take(self.buffer, np.arange(start, start + n), axis=0, mode="wrap")

    def push(self, block: np.ndarray) -> None:
        index = np.arange(self.write, self.write + len(block)) % len(self.buffer)
        self.buffer[index] = block
        self.write = (self.write + len(block)) % len(self.buffer)


class Reverb:
    """An eight-line feedback delay network with damped, decorrelated tails.

    Every line is longer than a block, so a whole block can be read before any of
    it is written; the network stays vectorized with no per-sample loop.
    """

    _MS = (29.7, 37.1, 41.1, 43.7, 47.3, 53.1, 59.9, 67.7)

    def __init__(self, rate: int = RATE) -> None:
        self.rate = rate
        self.lengths = [int(ms * rate / 1000) for ms in self._MS]
        self.lines = [_Delay(length + 2 * BLOCK, 1) for length in self.lengths]
        hadamard = np.array([[1.0]])
        while len(hadamard) < 8:
            hadamard = np.block([[hadamard, hadamard], [hadamard, -hadamard]])
        self.mix = hadamard / math.sqrt(8)
        self.damping = [_Filter(np.array([0.55]), np.array([1.0, -0.45])) for _ in self.lengths]
        self.out_signs = np.array([[1, -1, 1, -1, 1, -1, 1, -1], [1, 1, -1, -1, 1, 1, -1, -1]])
        self.seconds = 1.4

    def process(self, send: np.ndarray) -> np.ndarray:
        """Return the (n, 2) wet signal for an (n, 2) send block."""
        n = len(send)
        outs = np.stack(
            [
                line.read(length, n)[:, 0]
                for line, length in zip(self.lines, self.lengths, strict=True)
            ]
        )
        feedback = self.mix @ outs
        mono = send.mean(axis=1)
        for i, (line, length) in enumerate(zip(self.lines, self.lengths, strict=True)):
            gain = 10 ** (-3 * length / (self.seconds * self.rate))
            line.push((self.damping[i](feedback[i] * gain) + mono * 0.35)[:, None])
        return (self.out_signs @ outs).T * 0.35


class Echo:
    """A tempo-locked stereo echo whose repeats darken as they fade."""

    def __init__(self, rate: int = RATE) -> None:
        self.rate = rate
        self.line = _Delay(rate * 2, 2)
        self.tone = [_Filter(np.array([0.4]), np.array([1.0, -0.6])) for _ in range(2)]
        self.delay = int(0.45 * rate)

    def set_tempo(self, bpm: float) -> None:
        """Repeat on the dotted eighth note at `bpm`, clamped to 0.18-0.9 s."""
        seconds = 0.75 * 60.0 / max(30.0, bpm)
        self.delay = max(BLOCK + 1, int(min(0.9, max(0.18, seconds)) * self.rate))

    def process(self, send: np.ndarray) -> np.ndarray:
        """Return the (n, 2) echo for an (n, 2) send block."""
        wet = self.line.read(self.delay, len(send))
        # Ping-pong: each repeat feeds the other side.
        fed = np.stack([self.tone[0](wet[:, 1]), self.tone[1](wet[:, 0])], axis=1)
        self.line.push(send + fed * 0.42)
        return wet


@dataclass
class Synth:
    """Polyphonic play-along synthesizer with shared room, echo and limiter.

    Notes are addressed by integer ids the performer chooses, so a key's release
    finds its own note even after octave or instrument changes.

    Attributes:
        rate: Sample rate in Hz.
        expression: Live performer controls.
        max_voices: Notes that may sound at once, ringing tails included; the
            engine lowers it on a machine too slow for the full count.
    """

    rate: int = RATE
    expression: Expression = field(default_factory=Expression)
    max_voices: int = MAX_VOICES
    voices: dict[int, Voice] = field(default_factory=dict)
    released: list[Voice] = field(default_factory=list)
    _seed: int = 0
    _gain: float = 1.0
    _mono: dict[str, list[tuple[int, float]]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.reverb = Reverb(self.rate)
        self.echo = Echo(self.rate)
        self.echo.set_tempo(self.expression.tempo)

    @property
    def active(self) -> int:
        """Return how many voices are still sounding, held or releasing."""
        return len(self.voices) + len(self.released)

    def note_on(self, note: int, patch: Patch, midi: float, velocity: float) -> None:
        """Start (or for a legato mono patch, slide to) a note.

        Args:
            note: Caller's id for the note; reusing a held id releases the old one.
            patch: Instrument that plays it.
            midi: MIDI note number.
            velocity: Strike strength, 0 to 1.
        """
        if note in self.voices:
            self.note_off(note)
        brightness = patch.brightness + 0.5 * self.expression.tone + 0.15 * (velocity - 0.6)
        if patch.voices == 1:
            # Mono patches play legato: a new key slides the sounding note to it,
            # and letting go returns to the key still held underneath.
            held = self._mono.setdefault(patch.name, [])
            current = next((i for i, v in self.voices.items() if v.patch.name == patch.name), None)
            held.append((note, float(midi)))
            if current is not None:
                voice = self.voices.pop(current)
                voice.retarget(midi)
                self.voices[note] = voice
                return
        else:
            same = [i for i, v in self.voices.items() if v.patch.name == patch.name]
            while len(same) >= patch.voices:
                self.note_off(same.pop(0), fast=True)
        self._seed += 1
        self.voices[note] = Voice(
            patch, midi, velocity, brightness, rate=self.rate, seed=self._seed
        )
        self._cap()

    def note_off(self, note: int, *, fast: bool = False) -> None:
        """Release a note; a mono patch slides back to the note still held under it.

        Args:
            note: The id given to `note_on`; unknown ids are ignored.
            fast: Release in 30 ms instead of the patch's time (voice stealing).
        """
        for held in self._mono.values():
            if any(entry[0] == note for entry in held):
                held[:] = [entry for entry in held if entry[0] != note]
                voice = self.voices.get(note)
                if voice is None:
                    # A lower held key let go; the sounding note carries on.
                    return
                if held:
                    del self.voices[note]
                    previous, midi = held[-1]
                    voice.retarget(midi)
                    self.voices[previous] = voice
                    return
                break
        voice = self.voices.pop(note, None)
        if voice is None:
            return
        if fast:
            voice.steal()
        else:
            voice.release()
        self.released.append(voice)

    def all_off(self) -> None:
        """Release every held note with its natural release.

        Mono legato memory is forgotten first, so a mono voice lets go instead
        of sliding back to a key held beneath it.
        """
        self._mono.clear()
        for note in list(self.voices):
            self.note_off(note)

    def silence(self) -> None:
        """Stop every voice and empty the room and echo at once."""
        self.voices.clear()
        self.released.clear()
        self._mono.clear()
        self.reverb = Reverb(self.rate)
        self.echo = Echo(self.rate)
        self.echo.set_tempo(self.expression.tempo)

    def set_tempo(self, bpm: float) -> None:
        """Retime the echo to a new track's tempo."""
        self.expression.tempo = bpm
        self.echo.set_tempo(bpm)

    def enforce_cap(self) -> None:
        """Apply a lowered `max_voices` now rather than at the next note."""
        self._cap()

    def _cap(self) -> None:
        """Fade the quietest ringing tails above `max_voices` in 30 ms, then the oldest notes.

        A voice is never cut off mid-wave: a stolen voice fades fast and stops
        counting at once, so the next note does not steal again for it.
        """
        ringing = [voice for voice in self.released if not voice.stolen]
        excess = len(self.voices) + len(ringing) - self.max_voices
        if excess <= 0:
            return
        ringing.sort(key=lambda voice: voice.level)
        for voice in ringing[:excess]:
            voice.steal()
        for note in list(self.voices)[: max(0, excess - len(ringing))]:
            self.note_off(note, fast=True)

    def render(self, n: int = BLOCK) -> np.ndarray:
        """Return an (n, 2) float32 block of the mix after room, echo and limiter."""
        dry = np.zeros((n, 2))
        send = np.zeros((n, 2))
        for voice in [*self.voices.values(), *self.released]:
            block = voice.render(n, self.expression)
            dry += block
            send += block * voice.patch.room
        self.released = [v for v in self.released if not v.finished]
        for note in [i for i, v in self.voices.items() if v.finished]:
            del self.voices[note]
        scale, seconds, echo = SPACES.get(self.expression.space, SPACES["room"])
        self.reverb.seconds = seconds
        mix = dry + self.reverb.process(send * scale)
        echoed = self.echo.process(dry * echo if echo else np.zeros((n, 2)))
        mix += echoed
        return self._limit(mix).astype(np.float32)

    def _limit(self, mix: np.ndarray) -> np.ndarray:
        peak = float(np.max(np.abs(mix))) if len(mix) else 0.0
        wanted = min(1.0, _LIMIT / peak) if peak > 0 else 1.0
        start = self._gain
        n = len(mix)
        if wanted < start:
            # Duck within a millisecond: fast enough to catch the peak, slow
            # enough not to click. The soft clip below catches that millisecond.
            ramp = np.full(n, wanted)
            edge = min(n, self.rate // 1000)
            ramp[:edge] = np.linspace(start, wanted, edge)
            end = wanted
        else:
            end = start + (wanted - start) * (1 - math.exp(-n / (_LIMIT_RELEASE_S * self.rate)))
            ramp = np.linspace(start, end, n)
        self._gain = end
        return np.tanh(mix * ramp[:, None] / 0.98) * 0.98
