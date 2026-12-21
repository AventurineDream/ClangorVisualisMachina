"""Physical inputs and the stiff-string tuning solution, independent of Studio timing."""

from __future__ import annotations

import math
from dataclasses import dataclass

# Representative density (kg/m³), Young's modulus (GPa), relative internal loss.
_MATERIAL = {
    "steel": (7850, 200, 0.72),
    "nickel": (8900, 200, 0.85),
    "bronze": (8800, 110, 0.95),
    "phosphor-bronze": (8860, 115, 1.05),
    "nylon": (1150, 3, 1.55),
    "gut": (1300, 5, 1.85),
    "synthetic": (1380, 9, 1.25),
}
# Wound strings bend mostly at the core; the wrap fills only part of the annulus.
_WRAP = {"plain": (1, 0), "roundwound": (0.56, 0.76), "flatwound": (0.56, 0.93)}
_END_LOSS = {"brass": 0.08, "steel": 0.05, "bone": 0.16, "wood": 0.31, "polymer": 0.44}


def bounded(name: str, value: float, low: float, high: float) -> None:
    """Reject non-numeric and non-finite controls before allocating audio buffers."""
    if type(value) not in (int, float) or not low <= value <= high:
        raise ValueError(f"{name} must be in [{low}, {high}]")


def _choice(name: str, value: str, choices: dict) -> None:
    if not isinstance(value, str) or value not in choices:
        raise ValueError(f"{name} must be one of: {', '.join(choices)}")


@dataclass(frozen=True, slots=True)
class SpeakingLength:
    """SI properties of the section between the saddle and the current stop."""

    hz: float
    length_m: float
    kg_per_m: float
    tension_n: float
    rigidity_nm2: float
    inharmonicity: float
    loss: float
    stopped: bool


@dataclass(frozen=True, slots=True)
class String:
    """One open course. Gauge means outside diameter, not core diameter."""

    name: str = "D"
    tuning_midi: float = 50
    scale_mm: float = 650
    gauge_mm: float = 0.36
    core: str = "steel"
    construction: str = "plain"
    winding: str | None = None
    damping: float = 1
    core_flex: float = 1

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("give each string a nonempty name")
        bounded("tuning_midi", self.tuning_midi, 23, 88)
        bounded("scale_mm", self.scale_mm, 250, 1150)
        bounded("gauge_mm", self.gauge_mm, 0.15, 3.5)
        bounded("damping", self.damping, 0.25, 5)
        bounded("core_flex", self.core_flex, 0.01, 1)
        _choice("core", self.core, _MATERIAL)
        _choice("construction", self.construction, _WRAP)
        if self.construction == "plain":
            if self.winding is not None:
                raise ValueError("remove winding for a plain string or select a wound construction")
        else:
            _choice("winding", self.winding, _MATERIAL)
        self.at(self.tuning_midi)

    def at(self, midi: float) -> SpeakingLength:
        """Retain open tension and solve for length, including bending at the fundamental."""
        bounded(
            f"{self.name} midi (retune or change string)",
            midi,
            self.tuning_midi,
            self.tuning_midi + 24,
        )
        length = self.scale_mm * 0.001
        radius = self.gauge_mm * 0.0005
        fraction, fill = _WRAP[self.construction]
        density, modulus, loss = _MATERIAL[self.core]
        mass = density * fraction**2
        if self.winding:
            wrap_density, _, wrap_loss = _MATERIAL[self.winding]
            mass += wrap_density * fill * (1 - fraction**2)
            wrap_loss_term = 0.22 if self.construction == "flatwound" else 0.08
            loss = 0.6 * loss + 0.4 * wrap_loss + wrap_loss_term
        mass *= math.pi * radius**2
        # Strands sliding against each other lower flexural rigidity, not tensile area.
        rigidity = self.core_flex * modulus * 1e9 * math.pi * (fraction * radius) ** 4 / 4
        fundamental = 440 * 2 ** ((self.tuning_midi - 69) / 12)
        bend = math.pi**2 * rigidity / length**2
        tension = mass * (2 * length * fundamental) ** 2 - bend
        if not 3 <= tension <= 350:
            raise ValueError(
                f"{self.name}: {tension:.2f} N outside 3-350 N; change gauge or tuning"
            )
        strain = tension / (modulus * 1e9 * math.pi * (fraction * radius) ** 2)
        if strain > (0.35 if modulus < 10 else 0.015):
            raise ValueError(f"{self.name}: excessive core strain; shorten scale or tune lower")
        ratio = 2 ** ((midi - self.tuning_midi) / 12)
        b = bend / tension
        # Positive root of b*y² + y = (1+b)*ratio², y = (open/speaking length)².
        target = (1 + b) * ratio**2
        y = 2 * target / (1 + math.sqrt(1 + 4 * b * target))
        if b * y > 0.02:
            raise ValueError(f"{self.name}: too stiff at this stop; use a thinner or wound string")
        return SpeakingLength(
            fundamental * ratio,
            length / math.sqrt(y),
            mass,
            tension,
            rigidity,
            b * y,
            loss * self.damping,
            midi > self.tuning_midi,
        )


@dataclass(frozen=True, slots=True)
class Setup:
    """A set of strings terminating on a common bridge."""

    strings: tuple[String, ...] = (String(),)
    nut: str = "bone"
    saddle: str = "wood"
    action_mm: float = 2.5
    coupling: float = 0.35
    stop_loss: float = 0.68
    tuning_cents: float = 0

    def __post_init__(self) -> None:
        count = len(self.strings)
        if not 1 <= count <= 12 or len({s.name for s in self.strings}) != count:
            raise ValueError("supply 1-12 uniquely named strings")
        _choice("nut", self.nut, _END_LOSS)
        _choice("saddle", self.saddle, _END_LOSS)
        bounded("action_mm", self.action_mm, 0.5, 12)
        bounded("tuning_cents", self.tuning_cents, -100, 100)
        bounded("stop_loss", self.stop_loss, 0, 2)
        bounded("coupling", self.coupling, 0, 1)

    def end_loss(self, stopped: bool) -> float:
        """Replace the nut by a lossy finger when a note is stopped."""
        return _END_LOSS[self.saddle] + (self.stop_loss if stopped else _END_LOSS[self.nut])


@dataclass(frozen=True, slots=True)
class Contact:
    """Contact geometry and timing shared by the two gestures."""

    gesture: str = "pluck"
    position: float = 0.18
    width_mm: float = 2
    attack_ms: float | None = None
    noise: float = 0.35
    speed_m_s: float | None = None
    force_n: float | None = None
    direction: int = 1
    rosin: float = 0.5
    hair: float = 0.5
    pick: str = "pick"
    angle_deg: float = 12
    mute: float = 0

    def __post_init__(self) -> None:
        if self.gesture not in ("pluck", "bow"):
            raise ValueError("choose gesture 'pluck' or 'bow'")
        bounded("position", self.position, 0.035, 0.95)
        bounded("width_mm", self.width_mm, 0.2, 15)
        bounded("noise", self.noise, 0, 1)
        if self.speed_m_s is not None:
            bounded("speed_m_s", self.speed_m_s, 0, 2)
        if self.force_n is not None:
            bounded("force_n", self.force_n, 0, 8)
        if type(self.direction) is not int or self.direction not in (-1, 1):
            raise ValueError("bow direction must be -1 or 1")
        bounded("rosin", self.rosin, 0, 1)
        bounded("hair", self.hair, 0, 1)
        bounded("mute", self.mute, 0, 1)
        bounded("angle_deg", self.angle_deg, -85, 85)
        if self.pick not in ("pick", "finger", "nail", "felt", "metal"):
            raise ValueError("pick must be pick, finger, nail, felt or metal")
        if self.attack_ms is not None:
            bounded("attack_ms", self.attack_ms, 0.1, 5 if self.gesture == "pluck" else 300)
