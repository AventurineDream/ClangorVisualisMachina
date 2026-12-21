"""Load and validate a track's timed performance instructions."""

from __future__ import annotations

import math
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from ..playalong.keys import parse_key

if TYPE_CHECKING:
    from .rig import BandRig

INSTRUMENTS = frozenset(
    [
        "piano",
        "tine-keys",
        "harp",
        "electric-bass",
        "upright-bass",
        "sub-bass",
        "marimba",
        "vibraphone",
        "violin",
        "theremin",
        "tenor-sax",
        "baritone-sax",
        "clarinet",
        "bass-clarinet",
        "flute",
        "drums",
        "percussion",
        "fuzz-guitar",
        "clean-guitar",
        "banjo",
        "acoustic-guitar",
        "washboard",
        "cajon",
        "brush-snare",
        "rain",
        "room-air",
        "piano-memory",
        "vocals",
    ]
)
ARTICULATIONS = frozenset(["normal", "staccato", "tenuto", "ghost", "muted", "harmonic", "slide"])


@dataclass(frozen=True, slots=True)
class Note:
    """One note or production-layer event, timed in seconds."""

    member: str
    instrument: str
    time: float
    duration: float
    midi: float = 60
    velocity: float = 0.7
    voice: str = ""
    pan: float = 0
    room_send: float = 0.2
    brightness: float = 0.5
    pressure: float = 0.5
    bite: float = 0
    bite_to: float | None = None
    vibrato_rate: float = 5
    vibrato_depth: float = 0
    vibrato_delay: float = 0.25
    glide_from: float | None = None
    glide_seconds: float = 0.15
    microtiming: float = 0
    articulation: str = "normal"
    pedal: bool = False
    lyric: str = ""
    voicebank: str = ""
    formant: float = 0

    def __post_init__(self) -> None:
        """Reject invalid input before handing the note to the renderer."""
        if not isinstance(self.member, str) or not self.member.strip():
            raise ValueError("note member must be a nonempty name")
        if self.instrument not in INSTRUMENTS:
            raise ValueError(f"unknown instrument: {self.instrument}")
        if self.articulation not in ARTICULATIONS:
            raise ValueError(f"unknown articulation: {self.articulation}")
        if not isinstance(self.voice, str) or type(self.pedal) is not bool:
            raise ValueError("note voice must be a string and pedal must be a boolean")
        if not isinstance(self.lyric, str) or not isinstance(self.voicebank, str):
            raise ValueError("note lyric and voicebank must be strings")
        if self.instrument == "vocals":
            # The lyric's phonemes are checked against the voicebank when it is sung.
            if not self.lyric.split() or not self.voicebank:
                raise ValueError("vocals notes need a lyric and a voicebank")
        elif self.lyric or self.voicebank or self.formant:
            raise ValueError("only vocals notes take a lyric, voicebank or formant")
        bounds = {
            "time": (0, 3600),
            "duration": (0.005, 3600),
            "midi": (0, 127),
            "velocity": (0.001, 1),
            "pan": (-1, 1),
            "room_send": (0, 1),
            "brightness": (0, 1),
            "pressure": (0, 1),
            "bite": (0, 1),
            "bite_to": (0, 1),
            "vibrato_rate": (0, 20),
            "vibrato_depth": (0, 2),
            "vibrato_delay": (0, 30),
            "glide_from": (0, 127),
            "glide_seconds": (0.001, 30),
            "microtiming": (-0.25, 0.25),
            "formant": (-6, 6),
        }
        for name, (low, high) in bounds.items():
            value = getattr(self, name)
            if value is None and name in {"bite_to", "glide_from"}:
                continue
            if type(value) not in (int, float) or not low <= value <= high:
                raise ValueError(f"note {name} must be in [{low}, {high}]")
        if self.sounding_midi > 127:
            raise ValueError("harmonic target exceeds the MIDI pitch range")

    @property
    def sounding_midi(self) -> float:
        """Return the target pitch shared by the synthesizer and the score export."""
        unpitched = {
            "drums",
            "percussion",
            "rain",
            "room-air",
            "washboard",
            "cajon",
            "brush-snare",
        }
        transposes = self.articulation == "harmonic" and self.instrument not in unpitched
        return self.midi + 12 if transposes else self.midi

    @property
    def gate(self) -> float:
        """Return the performed note length before its release tail."""
        return self.duration * {"staccato": 0.52, "muted": 0.65}.get(self.articulation, 1.0)

    @property
    def onset(self) -> float:
        """Return the performed onset, clamped to the beginning of the track."""
        return max(0, self.time + self.microtiming)


@dataclass(frozen=True, slots=True)
class PerformanceScore:
    """A bounded track with a series of explicitly arranged notes."""

    title: str
    duration: float
    notes: tuple[Note, ...]
    tempo: float = 120
    beats_per_bar: float = 4
    room_seconds: float = 0.7
    seed: int = 0
    room_seed: int | None = None
    scene: str = ""
    key: str = ""

    def __post_init__(self) -> None:
        """Validate track metadata and note bounds."""
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("score title must be a nonempty string")
        if not isinstance(self.scene, str):
            raise ValueError("scene must be a string")
        if not isinstance(self.key, str) or (self.key and parse_key(self.key) is None):
            raise ValueError(f"key must name a tonic and mode, such as 'D dorian': {self.key!r}")
        for name, low, high in (
            ("duration", 0.25, 3600),
            ("tempo", 20, 400),
            ("beats_per_bar", 1, 32),
            ("room_seconds", 0, 10),
        ):
            value = getattr(self, name)
            if (
                type(value) not in (float, int)
                or not math.isfinite(value)
                or not low <= value <= high
            ):
                raise ValueError(f"score {name} must be in [{low}, {high}]")
        if type(self.seed) is not int or not 0 <= self.seed < 2**32:
            raise ValueError("score seed must be an unsigned 32-bit integer")
        if self.room_seed is not None and (
            type(self.room_seed) is not int or not 0 <= self.room_seed < 2**32
        ):
            raise ValueError("room_seed must be an unsigned 32-bit integer")
        if not self.notes or any(note.onset + note.duration > self.duration for note in self.notes):
            raise ValueError("score must contain notes that fit within its duration")

    @classmethod
    def load(cls, path: Path, rig: BandRig | None = None) -> PerformanceScore:
        """Read a TOML score whose events are specified as [[notes]] tables."""
        try:
            with path.open("rb") as source:
                data = tomllib.load(source)
            rows = data.pop("notes")
            if rig is None:
                notes = tuple(Note(**row) for row in rows)
            else:
                notes = tuple(rig.note(row) for row in rows)
                data.update(room_seconds=rig.room_seconds, room_seed=rig.room_seed)
            return cls(notes=notes, **data)
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"{path}: {exc}") from exc
