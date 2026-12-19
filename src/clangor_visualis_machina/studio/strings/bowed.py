"""Estimated arch, cavity and afterlength modes for the bowed string family."""

from dataclasses import dataclass
from math import sqrt

from .body import Body, Instrument, Mode
from .setup import Contact, Setup, String, bounded


@dataclass(frozen=True, slots=True)
class Bowed:
    """Effective dimensions in mm, stock in GPa and kg/m³, relative support factors."""

    strings: tuple[String, ...]
    length_mm: float
    width_mm: float
    rib_mm: float
    plate_mm: float
    arch_mm: float
    afterlength_mm: float
    action_mm: float
    top_gpa: float = 10.5
    top_density: float = 416
    back_gpa: float = 12
    back_density: float = 650
    soundpost: float = 1
    fingerboard: float = 1
    bridge: float = 1
    tailpiece: float = 1
    damping: float = 1
    nut: str = "wood"

    def instrument(self) -> Instrument:
        """Scale the modes from cello proportions, keeping their losses independent."""
        for name in ("length_mm", "width_mm", "rib_mm", "plate_mm", "arch_mm", "afterlength_mm"):
            bounded(name, getattr(self, name), 1, 1500)
        for name in ("soundpost", "fingerboard", "bridge", "tailpiece", "damping"):
            bounded(name, getattr(self, name), 0.5, 2)
        for name in ("top", "back"):
            bounded(name + " density", getattr(self, name + "_density"), 200, 1000)
            bounded(name + " stiffness", getattr(self, name + "_gpa"), 3, 25)
        scale = 750 / self.length_mm
        width = 440 / self.width_mm
        air = 101 * sqrt(width * 116 / self.rib_mm)
        arch = 1 + 0.25 * (self.arch_mm / 28 * scale - 1)
        flex = self.plate_mm / 4.8 * (0.4 * scale**2 + 0.6 * width**2) * arch
        top = flex * sqrt(self.top_gpa / 10.5 * 416 / self.top_density)
        back = flex * sqrt(self.back_gpa / 12 * 650 / self.back_density)
        post = sqrt(self.soundpost)
        hill = 1950 * scale**0.52 * sqrt(self.bridge)
        modes = [
            (air, 12, 1.18),
            (142 * scale * sqrt(self.fingerboard), 18, 0.38),
            (171 * top, 16, 1.5 / post),
            (223 * back * post, 19, 1.3),
            (278 * top * post, 12, 0.79),
            (364 * back, 13, 1.04),
            (463 * top, 10, 0.92),
            (558 * back * post, 11, 0.74),
            (677 * top, 9, 0.62),
            (819 * back, 8, 0.73),
            (1070 * top, 6, 0.71),
            (hill * 0.71, 5, 0.88),
            (hill, 4, 1.35),
            (hill * 1.42, 5, 1.21),
            (hill * 1.91, 4, 0.78),
            (hill * 2.25, 3, 0.47),
        ]
        for string in self.strings:
            open_note = string.at(string.tuning_midi)
            modes.append(
                (
                    open_note.hz * string.scale_mm / self.afterlength_mm / sqrt(self.tailpiece),
                    28,
                    0.23,
                )
            )
        body = Body(
            tuple(Mode(f, q / self.damping, g) for f, q, g in modes if 20 <= f <= 7000),
            direct=0.095,
            mobility=0.78 * post / self.bridge,
        )
        return Instrument(
            Setup(self.strings, nut=self.nut, action_mm=self.action_mm),
            body,
            Contact("bow", 0.128, 7, 58),
        )


def _set(names, pitches, scale, gauges):
    return tuple(
        String(name, midi, scale, gauge, "steel", "flatwound", "nickel", 0.87, 0.09)
        for name, midi, gauge in zip(names, pitches, gauges, strict=True)
    )


PRESETS = {
    "violin": Bowed(
        (*_set("GDA", (55, 62, 69), 328, (0.77, 0.54, 0.38)), String("E", 76, 328, 0.255)),
        356,
        206,
        31,
        2.65,
        15,
        55,
        3.5,
        damping=0.93,
    ),
    "viola": Bowed(
        _set("CGDA", (48, 55, 62, 69), 372, (0.89, 0.66, 0.48, 0.34)), 411, 244, 38, 3.0, 16, 62, 4
    ),
    "cello": Bowed(
        _set("CGDA", (36, 43, 50, 57), 690, (1.46, 1.15, 0.86, 0.61)),
        750,
        440,
        116,
        4.8,
        28,
        115,
        6,
    ),
    "double-bass": Bowed(
        _set("EADG", (28, 33, 38, 43), 1050, (2.19, 1.74, 1.36, 1.06)),
        1110,
        668,
        205,
        7.3,
        44,
        175,
        8,
    ),
}
