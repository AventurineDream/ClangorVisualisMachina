"""Parametric flat-top and archtop bodies with estimated, editable dimensions."""

from dataclasses import dataclass, replace
from math import pi, sqrt

from .body import Body, Instrument, Mode
from .setup import Contact, Setup, String, _choice, bounded


@dataclass(frozen=True, slots=True)
class Wood:
    """Effective longitudinal modulus, density and relative internal loss."""

    gpa: float
    kg_m3: float
    loss: float

    def __post_init__(self):
        bounded("gpa", self.gpa, 2, 30)
        bounded("kg_m3", self.kg_m3, 200, 1300)
        bounded("loss", self.loss, 0.4, 3)


WOODS = {
    "spruce": Wood(11, 415, 0.91),
    "cedar": Wood(8, 355, 1.25),
    "mahogany": Wood(10, 545, 1.1),
    "maple": Wood(12.5, 690, 0.92),
    "rosewood": Wood(15, 825, 0.8),
    "cypress": Wood(9, 480, 1.06),
}
_BRACES = {"x": 1, "scalloped": 0.92, "fan": 0.84, "parallel": 1.24, "ladder": 1.07}
_BRIDGES = {"pin": 1, "tie": 1.07, "floating": 1.19}
_TUNING = (("E2", 40), ("A2", 45), ("D3", 50), ("G3", 55), ("B3", 59), ("E4", 64))


@dataclass(frozen=True, slots=True)
class Acoustic:
    """One outline and its construction. Depth is at the tail, before taper."""

    upper_mm: float
    waist_mm: float
    lower_mm: float
    length_mm: float
    depth_mm: float
    scale_mm: float
    join: int = 14
    taper_mm: float = 17
    volume_l: float | None = None
    cutaway: bool = False
    hole_mm: float = 98
    f_holes: bool = False
    top_mm: float = 2.9
    back_mm: float = 2.8
    sides_mm: float = 2.1
    top: Wood = WOODS["spruce"]
    back: Wood = WOODS["rosewood"]
    sides: Wood = WOODS["rosewood"]
    neck: Wood = WOODS["mahogany"]
    bracing: str = "x"
    bridge: str = "pin"
    saddle: str = "bone"
    nut: str = "bone"
    action_mm: float = 2.5
    string_type: str = "steel"
    winding: str = "phosphor-bronze"

    def __post_init__(self):
        for name in ("upper_mm", "waist_mm", "lower_mm", "length_mm"):
            bounded(name, getattr(self, name), 120, 650)
        if not self.waist_mm < self.upper_mm <= self.lower_mm:
            raise ValueError("use waist < upper <= lower bout")
        bounded("depth_mm", self.depth_mm, 55, 170)
        bounded("taper_mm", self.taper_mm, 0, self.depth_mm - 40)
        bounded("hole_mm", self.hole_mm, 45, 135)
        bounded("scale_mm", self.scale_mm, 410, 700)
        for name in ("top_mm", "back_mm", "sides_mm"):
            bounded(name, getattr(self, name), 1, 6)
        if (
            self.join not in (12, 14)
            or type(self.cutaway) is not bool
            or type(self.f_holes) is not bool
        ):
            raise ValueError("join must be 12 or 14; cutaway and f_holes must be booleans")
        if self.volume_l is not None:
            bounded("volume_l", self.volume_l, 2, 35)
        _choice("bracing", self.bracing, _BRACES)
        _choice("bridge", self.bridge, _BRIDGES)
        if self.string_type not in ("steel", "nylon", "gut"):
            raise ValueError("choose steel, nylon or gut")
        for face in (self.top, self.back, self.sides, self.neck):
            if not isinstance(face, Wood):
                raise ValueError("each panel and neck needs a Wood")

    @property
    def air_l(self):
        """Approximate internal litres from three cross sections and the rim taper."""
        width = 0.31 * self.upper_mm + 0.22 * self.waist_mm + 0.47 * self.lower_mm
        depth = self.depth_mm - self.taper_mm / 2 - self.top_mm - self.back_mm
        area = 0.85 * (width - 2 * self.sides_mm) * self.length_mm
        return self.volume_l or area * depth * (0.956 if self.cutaway else 1) / 1e6

    def _body(self):
        radius = self.hole_mm / 2000
        area = pi * radius**2 * (0.39 if self.f_holes else 1)
        vent = self.top_mm / 1000 + radius * (0.91 if self.f_holes else 1.7)
        air = 343 / (2 * pi) * sqrt(area / (vent * self.air_l / 1000))
        # The flexible enclosure lowers the rigid-wall Helmholtz estimate.
        air *= 0.78
        rim = sqrt(self.sides.gpa / 15 * 825 / self.sides.kg_m3) * self.sides_mm / 2.1
        span = (385 / self.lower_mm) ** 1.45 * (490 / self.length_mm) ** 0.55
        span *= 0.89 + 0.11 * rim
        neck = 92 * (645 / self.scale_mm) ** 2 * sqrt(self.neck.gpa / 10 * 545 / self.neck.kg_m3)
        neck *= 1.15 if self.join == 12 else 1
        modes = [
            Mode(air, 9, 1.58),
            Mode(neck, 14 / self.neck.loss, 0.45),
            Mode(670 * rim * 490 / self.length_mm, 9 / self.sides.loss, 0.48),
        ]
        for face, base, thickness, support, gain in (
            (self.top, 192, self.top_mm, _BRACES[self.bracing] * _BRIDGES[self.bridge], 1.34),
            (self.back, 273, self.back_mm, 1, 0.87),
        ):
            first = base * span * support * thickness / 2.9 * sqrt(face.gpa / 11 * 415 / face.kg_m3)
            for ratio, q, weight in (
                (1, 18, 1),
                (1.83, 14, 0.76),
                (2.56, 11, 0.68),
                (3.91, 9, 0.61),
                (5.53, 7, 0.51),
                (7.7, 5, 0.48),
                (11.1, 4, 0.58),
                (16, 4, 0.38),
                (24, 3, 0.27),
            ):
                hz = first * ratio
                if 20 <= hz <= 7000:
                    modes.append(Mode(hz, q / face.loss, gain * weight))
        mobility = 1.05 * sqrt(415 / self.top.kg_m3) * 2.9 / self.top_mm / _BRIDGES[self.bridge]
        return Body(tuple(modes), 0.14, min(3, mobility))

    def instrument(self):
        """Start with light steel or low-tension classical courses."""
        metal = self.string_type == "steel"
        gauges = (
            (1.35, 1.07, 0.81, 0.61, 0.41, 0.305) if metal else (1.1, 0.9, 0.72, 1.02, 0.81, 0.71)
        )
        courses = []
        for i, ((name, midi), gauge) in enumerate(zip(_TUNING, gauges, strict=True)):
            wound = i < (4 if metal else 3)
            courses.append(
                String(
                    name,
                    midi,
                    self.scale_mm,
                    gauge,
                    self.string_type if metal or not wound else "synthetic",
                    "roundwound" if wound else "plain",
                    self.winding if wound else None,
                    core_flex=0.37 if wound else 1,
                )
            )
        setup = Setup(
            tuple(courses),
            nut=self.nut,
            saddle=self.saddle,
            action_mm=self.action_mm,
            stop_loss=0.24,
        )
        return Instrument(
            setup, self._body(), Contact(pick="pick" if metal else "finger", position=0.21)
        )


_CLASSICAL = Acoustic(
    283,
    238,
    367,
    486,
    99,
    650,
    12,
    10,
    hole_mm=85,
    top_mm=2.4,
    top=WOODS["cedar"],
    bracing="fan",
    bridge="tie",
    action_mm=3.6,
    string_type="nylon",
    winding="bronze",
)
PRESETS = {
    "travel": Acoustic(225, 182, 304, 395, 83, 580, 12, hole_mm=83),
    "parlor": Acoustic(235, 193, 323, 465, 96, 610, 12, hole_mm=88),
    "0": Acoustic(241, 200, 343, 483, 104, 632, 12, hole_mm=90),
    "00": Acoustic(259, 216, 363, 480, 105, 632),
    "000": Acoustic(286, 235, 381, 492, 105, 632),
    "om": Acoustic(286, 235, 381, 492, 105, 645, bracing="scalloped"),
    "grand-auditorium": Acoustic(292, 229, 406, 508, 117, 648, cutaway=True),
    "0000": Acoustic(298, 245, 406, 511, 105, 645),
    "grand-symphony": Acoustic(305, 245, 413, 508, 119, 648),
    "grand-orchestra": Acoustic(311, 260, 419, 524, 127, 648),
    "dreadnought": Acoustic(292, 273, 397, 508, 124, 645),
    "slope-shoulder": Acoustic(284, 265, 406, 512, 123, 629, bracing="scalloped"),
    "advanced-jumbo": Acoustic(288, 259, 406, 515, 123, 648),
    "jumbo": Acoustic(305, 248, 420, 521, 122, 648, back=WOODS["maple"]),
    "super-jumbo": Acoustic(318, 260, 432, 533, 127, 648, back=WOODS["maple"]),
    "classical": _CLASSICAL,
    "flamenco": replace(
        _CLASSICAL,
        depth_mm=91,
        action_mm=2.6,
        top=WOODS["spruce"],
        sides=WOODS["cypress"],
        back=WOODS["cypress"],
    ),
    "archtop": Acoustic(
        305,
        248,
        432,
        524,
        92,
        648,
        f_holes=True,
        bracing="parallel",
        bridge="floating",
        top_mm=4.1,
        back=WOODS["maple"],
        saddle="wood",
        winding="nickel",
    ),
}
ALIASES = {
    "mini": "travel",
    "concert": "0",
    "grand-concert": "00",
    "auditorium": "000",
    "m": "0000",
    "square-shoulder": "dreadnought",
    "rounded-jumbo": "advanced-jumbo",
    "slope-shoulder-dreadnought": "slope-shoulder",
    "orchestra-model": "om",
}
