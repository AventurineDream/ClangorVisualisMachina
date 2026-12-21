"""Learned support and jaw habits, plus an optional fictional cough reflex."""

import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
from scipy import signal

from .player import bounded

HABITS = Path(__file__).with_name("habits.toml")


@dataclass(frozen=True)
class Habit:
    """Two coordinated movements, with jaw lag in cycles and depth in cents."""

    support_hz: float
    support_depth: float
    jaw_hz: float
    bend: float
    lag: float
    swell: float
    surf: float = 0

    def __post_init__(self):
        for key in ("support_hz", "jaw_hz"):
            bounded(key, getattr(self, key), 0.25, 8)
        bounded("support_depth", self.support_depth, 0, 0.25)
        bounded("bend", self.bend, 0, 35)
        bounded("lag", self.lag, 0, 1)
        bounded("swell", self.swell, 0, 0.2)
        bounded("surf", self.surf, 0, 1)


def ease(x):
    """Smoothstep for entering and leaving a gesture."""
    u = np.clip(x, 0, 1)
    return u * u * (3 - 2 * u)


def phrases(line):
    """Keep motion running across slurs. A new articulation starts a new arc."""
    for i, n in enumerate(line.notes):
        if not n.join:
            start = n.start
        if i + 1 == len(line.notes) or not line.notes[i + 1].join:
            yield start / line.rate, n.end / line.rate


def reflexes(line, body, seed):
    """Sample on sustained playing time only, protecting attacks, rests and releases."""
    # Fictional studio calibration. At maximum, one opportunity per 2.5 eligible seconds.
    hazard = line.cough * 0.4 * float(ease((body.obstruction - 0.50) / 0.26))
    events = []
    if hazard:
        rng = np.random.default_rng([seed, 113, 6])
        ready = 0
        for start, end in phrases(line):
            cursor = max(ready, start + 0.32)
            # Even a stretched double needs up to 825 ms plus the 145 ms taper.
            while cursor < end - 1:
                cursor += rng.exponential(1 / hazard)
                if cursor >= end - 1:
                    break
                events.append(
                    dict(
                        start_s=round(cursor, 5),
                        double=bool(rng.random() < 0.38),
                        strength=round(rng.uniform(0.72, 1), 4),
                        stretch=round(rng.uniform(0.87, 1.13), 4),
                    )
                )
                cursor = ready = cursor + 2.5
    return hazard, events


class Motion:
    """Shared low-rate motor commands plus a glottal excitation on the audio clock."""

    def __init__(self, line, body, name, path, report):
        self.rate = line.rate
        self.count = line.frames
        self.voice = body.voice_hz
        self.seed = line.seed if line.cough_seed is None else line.cough_seed
        hazard, self.events = reflexes(line, body, self.seed)
        report["reflex"] = dict(
            seed=self.seed, cough=line.cough, rate_hz=hazard, events=self.events
        )
        self.time = np.arange(0, self.count, round(self.rate / 1000)) / self.rate
        self.support, self.jaw, self.interrupt, self.close, self.push = np.zeros(
            (5, len(self.time))
        )
        if line.motion:
            key = line.habit or name
            try:
                habit = Habit(**tomllib.loads(Path(path).read_text())[key])
            except (KeyError, TypeError) as error:
                raise ValueError(f"check habit {key!r} in {path}") from error
            report["habit"] = dict(name=key, motion=line.motion, **asdict(habit))
            self.sustain(line, habit)
        for event in self.events:
            self.interruption(**event)
        if self.events:
            report["reflex"]["fold_hz"] = self.voice

    def sustain(self, line, habit):
        """Share a slightly uneven clock. Each player splits it between air and jaw."""
        rng = np.random.default_rng([line.seed, 113, 5])
        for start, end in phrases(line):
            if end - start <= 0.34:
                continue
            a, b = np.searchsorted(self.time, [start, end])
            t = self.time[a:b] - start
            window = ease((t - 0.14) / 0.33) * ease((end - start - t - 0.16) / 0.28)
            # Smooth variation in motor rate and depth avoids repeating a fixed cycle.
            knots = np.arange(0, end - start + 0.34, 0.34)
            clock = np.cumsum(np.interp(t, knots, rng.uniform(0.9, 1.1, len(knots))))
            clock *= self.time[1]
            drift = np.interp(t, knots, rng.uniform(0.51, 1.23, len(knots)))
            phase = rng.random()
            breath = 2 * np.pi * (phase + clock * habit.support_hz)
            jaw = 2 * np.pi * (phase + clock * habit.jaw_hz - habit.lag)
            arc = np.sin(2 * np.pi * (0.38 * clock + phase))
            # Bias the push toward a short crest. Keep the intended pitch centre.
            pressure = drift * (np.sin(breath) - 0.19 * np.cos(2 * breath)) * habit.support_depth
            self.support[a:b] = line.motion * window * (pressure + habit.swell * arc)
            bend = drift * (0.84 + 0.23 * arc) * np.sin(jaw)
            if window.sum():
                bend -= np.average(bend, weights=window)
            self.jaw[a:b] = line.motion * window * habit.bend * bend

    def interruption(self, start_s, double, strength, stretch):
        """Close the folds under pressure, expel one or two pulses and recover."""
        end = 0.51 if double else 0.31
        a, b = np.searchsorted(self.time, [start_s, start_s + (end + 0.22) * stretch])
        t = (self.time[a:b] - start_s) / stretch
        self.interrupt[a:b] = ease(t / 0.04) * ease((end + 0.22 - t) / 0.24)
        for onset in [0, 0.21] if double else [0]:
            u = t - onset
            self.close[a:b] += ease(u / 0.03) * ease((0.072 - u) / 0.008)
            self.push[a:b] += strength * ease(u / 0.065) * ease((0.255 - u) / 0.16)

    def drive(self, target, areas):
        """Apply motor commands before pressure losses and reservoir integration."""
        change = self.jaw / 100
        areas[3] *= 1 - 0.45 * change
        areas[5] *= 1 - change + 0.65 * self.interrupt
        areas[4] *= 1 - 0.994 * self.close
        target = target * (1 + self.support) * (1 - 0.7 * self.interrupt)
        return np.clip(target + 0.85 * self.push, 0, 1)

    def couple(self, air):
        """Interpolate jaw and interruption. Generate noisy, irregular fold pulses."""
        source = np.zeros(self.count)
        rng = np.random.default_rng([self.seed, 113, 7])
        for event in self.events:
            for onset in [0, 0.21] if event["double"] else [0]:
                stretch = event["stretch"]
                start = round((event["start_s"] + (onset + 0.07) * stretch) * self.rate)
                t = np.arange(round(0.24 * stretch * self.rate)) / (self.rate * stretch)
                # Jittered, descending voiced portion follows the initial air burst.
                knots = np.arange(0, 0.26, 0.007)
                jitter = np.interp(t, knots, rng.uniform(-0.16, 0.16, len(knots)))
                hz = self.voice * (
                    0.54 + 0.93 * np.exp(-t / 0.075) + 0.09 * np.sin(143 * t) + jitter
                )
                angle = 2 * np.pi * np.cumsum(hz) / self.rate
                pulse = np.maximum(0, np.sin(angle)) ** 14
                noise = signal.sosfilt(
                    signal.butter(3, [220, 1370], fs=self.rate, btype="bandpass", output="sos"),
                    rng.normal(size=len(t)),
                )
                wave = 2.12 * (pulse - 0.105) * ease(t / 0.034) + noise * (
                    0.26 + 1.4 * pulse + 1.02 * np.exp(-t / 0.023)
                )
                weight = event["strength"] * (0.77 if onset else 1)
                source[start : start + len(t)] += (
                    weight * ease(t / 0.004) * ease((0.24 - t) / 0.13) * wave
                )
        return air.sample(self.jaw, self.count), air.sample(self.interrupt, self.count), source


def resolve(line, body, name, path, report):
    """Keep legacy takes and all zero-effect cases on the original path."""
    if line.cough or line.motion:
        motion = Motion(line, body, name, path, report)
        if line.motion or motion.events:
            return motion
    return None
