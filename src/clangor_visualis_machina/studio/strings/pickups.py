"""Movable transducers and external loading downstream of a performed gesture."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import signal

from .setup import bounded


@dataclass(frozen=True, slots=True)
class Pickup:
    """Effective single-device specifications with placement measured from the saddle."""

    kind: str
    position_mm: float
    aperture_mm: float
    resistance_kohm: float = 6
    inductance_h: float = 2.5
    magnet: float = 1
    height_mm: float = 2.5
    spacing_mm: float = 0
    wiring: str = "series"
    load_kohm: float = 500
    cable_pf: float = 470
    tone: float = 1
    volume: float = 1
    phase: int = 1
    balance: tuple[tuple[str, float], ...] = ()
    noise: float = 0
    pressure: float = 1
    preamp_mohm: float = 5
    element_nf: float = 1

    def __post_init__(self):
        if self.kind not in ("humbucker", "single", "strip", "saddles", "contact"):
            raise ValueError("unknown transducer kind")
        if self.wiring not in ("series", "parallel", "split") or (
            self.kind != "humbucker" and self.wiring != "series"
        ):
            raise ValueError("only humbuckers support split or parallel wiring")
        if type(self.phase) is not int or self.phase not in (1, -1):
            raise ValueError("phase must be 1 or -1")
        for key, lo, hi in (
            ("position_mm", 0, 350),
            ("aperture_mm", 0.2, 80),
            ("height_mm", 0.5, 20),
            ("spacing_mm", 0, 45),
            ("magnet", 0, 4),
            ("resistance_kohm", 0.2, 40),
            ("inductance_h", 0.1, 20),
            ("load_kohm", 5, 3000),
            ("cable_pf", 10, 5000),
            ("tone", 0, 1),
            ("volume", 0, 1),
            ("noise", 0, 1),
            ("pressure", 0, 3),
            ("preamp_mohm", 0.02, 50),
            ("element_nf", 0.05, 30),
        ):
            bounded(key, getattr(self, key), lo, hi)
        if len(dict(self.balance)) != len(self.balance):
            raise ValueError("duplicate balance entries")
        for name, gain in self.balance:
            bounded(f"balance {name}", gain, 0, 2)
        if self.magnetic and self.position_mm <= self.spacing_mm / 2:
            raise ValueError("place both coils above the string")

    @property
    def magnetic(self):
        """Magnetic sensors measure transverse velocity, piezos measure pressure."""
        return self.kind in ("single", "humbucker")

    def weights(self, modes, length_mm):
        """Average standing-wave velocity over one or two rectangular pole windows."""
        k = modes / length_mm
        window = np.sinc(k * self.aperture_mm / 2)
        distance = self.spacing_mm / 2
        if self.wiring == "split":
            return window * np.sin(np.pi * k * (self.position_mm - distance)) / 2
        return (
            window
            * np.sin(np.pi * k * self.position_mm)
            * np.cos(np.pi * k * distance)
            * (0.5 if self.wiring == "parallel" else 1)
        )

    def filter(self, audio, rate):
        """Load a series RL source with a parallel RC, or bleed a capacitive piezo."""
        if self.magnetic:
            turns = {"series": 1, "parallel": 0.25, "split": 0.5}[self.wiring]
            r = self.resistance_kohm * 1000 * turns
            inductance = self.inductance_h * turns
            load = self.load_kohm * 1000
            capacitance = (self.cable_pf + 105 + 12000 * (1 - self.tone) ** 2) * 1e-12
            den = [inductance * capacitance, r * capacitance + inductance / load, 1 + r / load]
            b, a = signal.bilinear([1], den, fs=rate)
        else:
            tau = self.preamp_mohm * self.element_nf * 0.001
            b, a = signal.bilinear([tau, 0], [tau, 1], fs=rate)
        return signal.lfilter(b, a, audio) * self.volume * self.phase


PRESETS = {
    "vintage": Pickup("humbucker", 144, 8, 7.6, 4, 0.88, spacing_mm=18),
    "hot": Pickup("humbucker", 39, 10, 15.4, 8.1, 1.6, spacing_mm=18),
    "mini": Pickup("humbucker", 49, 6, 6.4, 3.1, 0.97, spacing_mm=12),
    "wide-range": Pickup("humbucker", 138, 10, 10.5, 4.9, 1.09, spacing_mm=25),
    "strat": Pickup("single", 91, 6, 5.8, 2.2, 0.74, load_kohm=250),
    "tele-bridge": Pickup("single", 37, 7, 7.1, 3.4, 1.03, load_kohm=250),
    "p90": Pickup("single", 150, 17, 8.6, 6.1, 1.19),
    "horseshoe": Pickup("single", 53, 22, 6.9, 4.2, 1.33),
    "strip": Pickup("strip", 0, 4, element_nf=1.6),
    "saddles": Pickup("saddles", 0, 2, element_nf=0.46),
    "contact": Pickup("contact", 93, 24, element_nf=4.5),
}


def sense(row, p, setup, slots, lengths, bridge, n):
    """Project the current string shapes and, for contact sensors, body motion."""
    balance = dict(p.balance)
    if balance.keys() - slots.keys():
        raise ValueError("balance must use existing string names")
    row.fill(0)
    for s in setup.strings:
        slot = slots[s.name]
        length = lengths[s.name]
        modes = np.arange(1, slot.stop - slot.start + 1)
        gain = balance.get(s.name, 1)
        if p.magnetic:
            if not {s.core, s.winding} & {"steel", "nickel"}:
                raise ValueError(f"{s.name}: nonmagnetic string; choose a piezo or remove pickup")
            # A shortened string no longer passes the sensor on the vibrating side.
            if p.position_mm + p.spacing_mm / 2 >= length.length_m * 1000:
                continue
            gain *= p.magnet * (2.5 / p.height_mm) ** 1.4
            row[slot] = (
                gain
                * p.weights(modes, length.length_m * 1000)
                * (0.32 / np.sqrt(length.kg_per_m * length.length_m))
            )
        else:
            k = modes / (length.length_m * 1000)
            row[slot] = (
                gain
                * p.pressure
                * bridge[slot]
                * np.cos(np.pi * k * p.position_mm)
                * np.sinc(k * p.aperture_mm / 2)
            )
    if not p.magnetic:
        # A common saddle hears more cross-feed than individual elements.
        share = {"strip": 0.28, "saddles": 0.025, "contact": 0.88}[p.kind]
        row[:n] *= 1 - share
        row[n:] = (
            -3.8
            * share
            * p.pressure
            * bridge[n:]
            * np.cos(np.arange(len(row) - n) * p.position_mm * 0.003)
        )


def finish(output, pickups, rate, seed):
    """Sum electrically loaded pickups, retaining phase and actual output differences."""
    out = np.zeros(output.shape[1])
    for i, p in enumerate(pickups, 1):
        raw = output[i]
        if p.noise:
            raw = raw + np.random.default_rng([seed, 714, i]).normal(0, p.noise * 0.00005, len(raw))
        out += p.filter(raw, rate)
    return out
