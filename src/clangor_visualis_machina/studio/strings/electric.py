"""Electric instruments as string terminations; no pickup or output filtering here."""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

from .body import Body, Instrument, Mode
from .setup import Contact, Setup, String, _choice, bounded

# Rounded stock estimates (not measurements): density in kg/m³, longitudinal
# modulus in GPa, relative loss. Laminates take the dominant face material.
_STOCK = {
    "alder": (450, 9.5, 1.12),
    "ash": (630, 12, 0.96),
    "maple": (690, 12.5, 0.92),
    "mahogany": (540, 10, 1.06),
    "spruce": (420, 11, 0.9),
    "birch": (640, 13, 1.0),
    "poplar": (450, 10, 1.15),
    "aluminum": (2700, 69, 0.6),
}
# Effective spanning skin (mm), supporting web participation, bridge mobility,
# number of open f-holes. The hollow arch has curvature but no central spine.
_SECTIONS = {
    "solid": (4, 1, 0.30, 0),
    "chambered": (5, 0.78, 0.39, 1),
    "center-block": (6, 0.65, 0.50, 2),
    "hollow": (10, 0, 0.80, 2),
    "lap-steel": (5, 0.75, 0.22, 0),
}
# Neck support (frequency ratio, loss), bridge and tail hardware (local
# resonance in Hz, relative admittance). A pivot includes the spring load.
_JOINTS = {"bolt-on": (0.94, 1.15), "set": (1, 1), "integral": (1.13, 0.88)}
_BRIDGES = {
    "plate": (2640, 0.96),
    "pivot": (1880, 1.08),
    "tune-o-matic": (2240, 1),
    "floating": (1590, 1.17),
    "integral": (3090, 0.90),
}
_TAILS = {
    "through": (1470, 0.93),
    "vibrato": (235, 1.15),
    "stopbar": (1030, 1),
    "trapeze": (418, 1.10),
    "integral": (1750, 0.90),
}

_TUNINGS = {
    "standard": (("E2", 40), ("A2", 45), ("D3", 50), ("G3", 55), ("B3", 59), ("E4", 64)),
    "c6": (("C3", 48), ("E3", 52), ("G3", 55), ("A3", 57), ("C4", 60), ("E4", 64)),
}
# Count of wound strings starting at the bass, outside diameters in mils.
_SETS = {
    "light": (3, (42, 32, 24, 16, 11, 9)),
    "regular": (3, (46, 36, 26, 17, 13, 10)),
    "medium": (3, (49, 38, 28, 18, 14, 11)),
    "heavy": (4, (52, 42, 32, 24, 16, 12)),
    "jazz": (4, (56, 44, 34, 24, 17, 13)),
    "steel-sixth": (3, (36, 30, 24, 20, 17, 14)),
}


def _speed(material: str) -> float:
    density, modulus, _ = _STOCK[material]
    return math.sqrt(modulus * 1e9 / density)


@dataclass(frozen=True, slots=True)
class Electric:
    """A six-string build. Dimensions are external; mass includes the hardware."""

    construction: str = "solid"
    scale_mm: float = 647.7
    width_mm: float = 324
    depth_mm: float = 44.5
    mass_kg: float = 3.4
    neck_joint: str = "bolt-on"
    neck: str = "maple"
    top: str = "ash"
    back: str = "ash"
    core: str = "ash"
    cavity_l: float = 0
    damping: float = 1
    bridge: str = "plate"
    tailpiece: str = "through"
    saddle: str = "brass"
    nut: str = "bone"
    action_mm: float = 1.8
    tuning: str = "standard"
    string_set: str = "regular"
    string_type: str = "roundwound"
    winding: str = "nickel"
    string_damping: float = 0.69
    pick: str = "pick"
    position: float = 0.18
    pickup: str = "tele-bridge"

    def __post_init__(self) -> None:
        _choice("construction", self.construction, _SECTIONS)
        _choice("neck_joint", self.neck_joint, _JOINTS)
        for face in ("neck", "top", "back", "core"):
            _choice(face, getattr(self, face), _STOCK)
        _choice("bridge", self.bridge, _BRIDGES)
        _choice("tailpiece", self.tailpiece, _TAILS)
        _choice("tuning", self.tuning, _TUNINGS)
        _choice("string_set", self.string_set, _SETS)
        bounded("scale_mm", self.scale_mm, 500, 700)
        bounded("width_mm", self.width_mm, 200, 460)
        bounded("depth_mm", self.depth_mm, 25, 115)
        bounded("mass_kg", self.mass_kg, 1.5, 6)
        bounded("damping", self.damping, 0.5, 3)
        # Leave room for walls, hardware and bracing in the projected outline.
        minimum = 0.2 if _SECTIONS[self.construction][3] else 0
        bounded("cavity_l", self.cavity_l, minimum, self._volume_l * 0.90)

    @property
    def _volume_l(self) -> float:
        return 0.92 * self.width_mm**2 * self.depth_mm / 1e6

    def _body(self) -> Body:
        skin, web, transfer, ports = _SECTIONS[self.construction]
        joint, joint_loss = _JOINTS[self.neck_joint]
        bridge_hz, bridge_load = _BRIDGES[self.bridge]
        tail_hz, tail_load = _TAILS[self.tailpiece]
        void = self.cavity_l / self._volume_l
        loading = math.sqrt(3.4 / self.mass_kg)
        loss = self.damping

        # First cantilever mode of a 23 mm equivalent neck beam. Higher modes
        # are compressed from ideal beam ratios by the head and body motion.
        length = 0.55 * self.scale_mm / 1000
        neck = (
            1.875**2 * 0.023 * _speed(self.neck) * joint / (2 * math.pi * math.sqrt(12) * length**2)
        )
        neck_loss = loss * joint_loss * _STOCK[self.neck][2]
        modes = [
            Mode(neck, 23 / neck_loss, 0.61),
            Mode(3.87 * neck, 16 / neck_loss, 0.48),
            Mode(7.31 * neck, 11 / neck_loss, 0.37),
            Mode(bridge_hz, 8 / loss, 0.88 * bridge_load),
            Mode(1.81 * bridge_hz, 5 / loss, 0.46),
            Mode(tail_hz, 15 / loss, 0.47 * tail_load),
        ]
        if ports:
            # Effective aperture per f-hole, including both end corrections.
            area = 0.00135
            port_length = 0.005 + 1.55 * math.sqrt(area / math.pi)
            air = (
                343 / (2 * math.pi) * math.sqrt(ports * area / (port_length * self.cavity_l / 1000))
            )
            modes.append(Mode(air, 8 / loss, 0.92 * void))

        # Rectangular plate dispersion with a 1.25:1 outline. The web stiffens
        # both skins; routing removes some of that support, not the mass twice.
        span = self.width_mm / 1000
        thickness = (skin + 0.34 * self.depth_mm * web * (1 - void)) / 1000
        flex = math.pi * thickness * (1 + 1 / 1.25**2) / (2 * math.sqrt(12) * span**2)
        core_speed = _speed(self.core)
        modes.append(
            Mode(0.21 * core_speed * loading / span, 9 / (loss * _STOCK[self.core][2]), 0.58)
        )
        for face, support, gain in ((self.top, 1, 1.28), (self.back, 1.22, 0.73)):
            speed = _speed(face) + 0.48 * web * (core_speed - _speed(face))
            first = flex * speed * support
            face_loss = loss * _STOCK[face][2]
            for ratio, q, weight in ((1, 19, 1), (2.15, 12, 0.73), (3.67, 8, 0.49)):
                hz = first * ratio
                if 20 <= hz <= 7000:
                    modes.append(Mode(hz, q / face_loss, gain * weight))

        mobility = transfer * bridge_load * tail_load * loading * (1 + 0.4 * void) / math.sqrt(loss)
        return Body(tuple(modes), direct=0.16, mobility=min(3, mobility))

    def instrument(self) -> Instrument:
        """Resolve the construction and string set, leaving pickup selection independent."""
        wound, gauges = _SETS[self.string_set]
        strings = tuple(
            String(
                name,
                midi,
                self.scale_mm,
                gauge * 0.0254,
                construction=self.string_type if i < wound else "plain",
                winding=self.winding if i < wound else None,
                damping=self.string_damping,
            )
            for i, ((name, midi), gauge) in enumerate(
                zip(_TUNINGS[self.tuning], gauges, strict=True)
            )
        )
        setup = Setup(
            strings,
            nut=self.nut,
            saddle=self.saddle,
            action_mm=self.action_mm,
            stop_loss=0.065 if self.construction == "lap-steel" else 0.18,
        )
        contact = Contact(position=self.position, pick=self.pick)
        return Instrument(setup, self._body(), contact, self.pickup)


_TELE = Electric()
_LP = Electric(
    scale_mm=628.65,
    width_mm=330,
    depth_mm=56,
    mass_kg=4.15,
    neck_joint="set",
    neck="mahogany",
    top="maple",
    back="mahogany",
    core="mahogany",
    bridge="tune-o-matic",
    tailpiece="stopbar",
    pickup="vintage",
)
_ARCH = replace(
    _LP,
    construction="hollow",
    width_mm=413,
    depth_mm=86,
    mass_kg=2.95,
    top="spruce",
    back="maple",
    core="maple",
    cavity_l=9.6,
    bridge="floating",
    tailpiece="trapeze",
    saddle="wood",
    action_mm=2.3,
    string_set="heavy",
    position=0.25,
    pickup="p90",
)

PRESETS = {
    "stratocaster": replace(
        _TELE,
        width_mm=318,
        mass_kg=3.5,
        top="alder",
        back="alder",
        core="alder",
        bridge="pivot",
        tailpiece="vibrato",
        saddle="steel",
        string_set="light",
        pickup="strat",
    ),
    "telecaster": _TELE,
    "sg": replace(
        _LP,
        depth_mm=35,
        mass_kg=2.95,
        top="mahogany",
        action_mm=1.6,
        pickup="hot",
    ),
    "les-paul": _LP,
    "es-335": replace(
        _LP,
        construction="center-block",
        width_mm=406,
        depth_mm=43,
        mass_kg=3.65,
        back="maple",
        core="maple",
        cavity_l=3.6,
        string_set="medium",
        position=0.21,
    ),
    "es-150": _ARCH,
    "es-175": replace(
        _ARCH,
        width_mm=410,
        depth_mm=83,
        mass_kg=3.2,
        top="maple",
        cavity_l=9.1,
        string_set="jazz",
        string_type="flatwound",
        pickup="vintage",
    ),
    "thinline-telecaster": replace(
        _TELE,
        construction="chambered",
        mass_kg=3.05,
        cavity_l=1.45,
        saddle="steel",
        pickup="wide-range",
    ),
    "frying-pan": Electric(
        construction="lap-steel",
        scale_mm=571.5,
        width_mm=222,
        depth_mm=38,
        mass_kg=3.1,
        neck_joint="integral",
        neck="aluminum",
        top="aluminum",
        back="aluminum",
        core="aluminum",
        cavity_l=0.55,
        bridge="integral",
        tailpiece="integral",
        saddle="steel",
        nut="steel",
        action_mm=9,
        tuning="c6",
        string_set="steel-sixth",
        string_damping=0.37,
        pick="metal",
        position=0.12,
        pickup="horseshoe",
    ),
}
