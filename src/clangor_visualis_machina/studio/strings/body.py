"""Mechanical admittance modes and a playable assembly, independent of Studio event timing."""

from dataclasses import dataclass

from .setup import Contact, Setup, bounded


@dataclass(frozen=True, slots=True)
class Mode:
    """One radiating resonance: center frequency, quality factor and relative peak gain."""

    hz: float
    q: float
    gain: float

    def __post_init__(self) -> None:
        bounded("frequency (Hz)", self.hz, 20, 7000)
        bounded("Q", self.q, 0.5, 150)
        bounded("gain", self.gain, 0.005, 3)


@dataclass(frozen=True, slots=True)
class Body:
    """The direct saddle path and a reciprocal bank of air and structural modes."""

    modes: tuple[Mode, ...]
    direct: float = 0.18
    mobility: float = 1

    def __post_init__(self) -> None:
        if not 1 <= len(self.modes) <= 64:
            raise ValueError("use 1 to 64 body modes")
        bounded("direct", self.direct, 0, 1)
        bounded("mobility", self.mobility, 0.01, 3)


@dataclass(frozen=True, slots=True)
class Instrument:
    """One family's starting setup, removable independently of its player and pickup."""

    setup: Setup
    body: Body
    contact: Contact
    pickup: str = ""
