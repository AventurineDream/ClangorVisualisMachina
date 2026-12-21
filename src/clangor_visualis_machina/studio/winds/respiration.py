"""Instrument-independent air delivery. Adapters supply their own demand and loads."""

from copy import copy

import numpy as np
from scipy import signal

from .habits import HABITS, Motion, ease, phrases
from .player import Step, Timeline, bounded, perform


def curve(key, value, beats):
    """Resolve a unit scalar or ordered absolute beat/value pairs on the control clock."""
    if type(value) in (int, float):
        bounded(key, value, 0, 1)
        return np.full(len(beats), value, dtype=float)
    if not isinstance(value, list) or not value:
        raise ValueError(f"use {key}=0.5 or [[0,0],[8,1]]")
    last = -1
    for row in value:
        if not isinstance(row, list) or len(row) != 2:
            raise ValueError(f"check {key} beat/value pairs")
        bounded("beat", row[0], 0, 24000)
        bounded(key, row[1], 0, 1)
        if row[0] <= last:
            raise ValueError(f"order {key} by increasing beat")
        last = row[0]
    return np.interp(beats, *zip(*value, strict=True))


class Playing(Motion):
    """Transient jaw, air, rasp and reflex controls. No note oscillator lives here."""

    def drive(self, target, areas):
        """Apply player opening before the inlet loss calculation."""
        areas[5] *= self.opening
        return super().drive(target, areas)

    def couple(self, air):
        """Send glottal roughness and jaw motion to the adapter even on a single hold."""
        jaw, interrupt, source = super().couple(air)
        if self.rasp.any():
            rng = np.random.default_rng([self.music_seed, 113, 11])
            breath = signal.sosfilt(
                signal.butter(2, [220, 2400], btype="bandpass", fs=self.rate, output="sos"),
                rng.normal(size=self.count),
            )
            # Intermittent constriction breaks up otherwise stationary hiss.
            t = np.arange(self.count) / self.rate
            rough = (
                np.maximum(0, np.sin(2 * np.pi * 0.63 * self.voice * t + 1.8 * np.sin(72 * t))) ** 4
            )
            source += (
                0.29
                * air.sample(self.rasp, self.count)
                * (breath * (0.7 + rough) + 0.45 * (rough - 0.19))
            )
        return jaw, interrupt, source

    def schedule(self, line, air, timeline, body):
        """Draw on cumulative risk from a clean rehearsal, including pressure and debt."""
        rng = np.random.default_rng([self.seed, 113, 6])
        exposure = body.obstruction + (1 - body.obstruction) * timeline.smoke
        hazard = (
            line.cough
            * ease((exposure - 0.5) / 0.4)
            * (0.08 + 0.52 * air.pressure / timeline.scale + 0.4 * air.strain)
        )
        ready = 0
        for start, end in phrases(line):
            cursor = max(ready, start + 0.32)
            while cursor < end - 1:
                a, b = np.searchsorted(self.time, [cursor, end - 1])
                integral = np.cumsum(hazard[a:b]) * self.time[1]
                k = a + np.searchsorted(integral, rng.exponential())
                if k >= b:
                    break
                event = dict(
                    start_s=float(self.time[k]),
                    double=bool(rng.random() < 0.38),
                    strength=round(rng.uniform(0.72, 1), 4),
                    stretch=round(rng.uniform(0.87, 1.13), 4),
                )
                self.events.append(event)
                self.interruption(**event)
                ready = cursor = event["start_s"] + 2.5


def deliver(line, name, body, demand, loads, tempo, *, edges=(), lanes=None):
    """One inlet load per note and a normalized mono request on the performance clock."""
    if demand.shape != (line.frames,) or len(loads) != len(line.notes):
        raise ValueError("supply one load per note and demand for the complete line")
    controls = {"smoke": 0, "tension": 0.5, "aperture": 0.5, "rasp": 0}
    if lanes and lanes.keys() - controls.keys():
        raise ValueError("use smoke, tension, aperture or rasp")
    lanes = controls | (lanes or {})
    rate = line.rate
    info = {}
    beats = np.arange(0, line.frames, round(rate / 1000)) / rate * tempo / 60
    smoke = curve("smoke", lanes["smoke"], beats)
    smoke_control = bool(smoke.any())
    # A separately seeded hazard pass is needed only for the new exposure mapping.
    control_line = copy(line)
    if smoke_control:
        control_line.cough = 0
    motion = Playing(control_line, body, name, HABITS, info)
    motion.music_seed = line.seed
    motion.jaw += 32 * (curve("tension", lanes["tension"], beats) - 0.5)
    motion.opening = 0.5 + curve("aperture", lanes["aperture"], beats)
    initial = loads[0]
    attacks = [n.start for n in line.notes if not n.join]
    timeline = Timeline(rate, line.frames, initial, smoke, attacks, edges)
    for n, load in zip(line.notes, loads, strict=True):
        k = np.searchsorted(timeline.frame, n.start)
        timeline.scale[k:] = load.pressure_kpa
        timeline.area[k:] = load.area_mm2
    steps = [Step(n.start, n.end, n.gesture) for n in line.notes]

    def solve():
        return perform(
            body, initial, rate, demand, steps, fill=line.fill, motion=motion, timeline=timeline
        )

    air = solve()
    if line.cough and smoke_control:
        motion.schedule(line, air, timeline, body)
        info["reflex"] = dict(seed=motion.seed, cough=line.cough, events=motion.events)
        if motion.events:
            air = solve()
    low = ease((0.42 - air.air / timeline.capacity) / 0.38)
    motion.rasp = np.maximum(smoke, curve("rasp", lanes["rasp"], beats)) * low
    wheeze = line.inhale_sound * smoke * np.minimum(1, air.intake / 0.6) * np.sqrt(air.strain)
    return timeline, air, motion, wheeze, info
