"""Load and validate a track's timed performance instructions."""

from __future__ import annotations

import math
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

from ..playalong.keys import parse_key
from . import additive, clarinet, grand, sax, subtractive, vector, winds
from .arrangement import Clock, drums
from .parts import BY_KEY, validate_parts
from .performance import Line, check_play, expand
from .wavetable import validate_synth

if TYPE_CHECKING:
    from .rig import BandRig

KITS = ("studio", "felt", "chrome")
INSTRUMENTS = frozenset(
    [
        "piano",
        "grand-piano",
        "wavetable",
        "subtractive",
        "vector",
        "additive",
        "tine-keys",
        "harp",
        "electric-bass",
        "upright-bass",
        "sub-bass",
        "marimba",
        "vibraphone",
        "violin",
        "theremin",
        *winds.NEW,
        "blackthorn",
        "sax",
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
    ]
)
# Drum techniques are performance instructions. The same plan drives the
# synth and stage so a roll remains one short line in a score.
RUDIMENTS = {"flam", "drag", "roll", "rebound"}
STROKES = {
    "rimshot": {38, 40},
    "cross-stick": {37, 38, 40},
    "sweep": {38, 40},
    **{name: {49, 51, 53, 57, 59} for name in ("edge", "bow", "bell")},
    **{name: {38, 40, 41, 43, 45, 47, 48, 50} for name in RUDIMENTS},
}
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
    kit: str = "studio"
    close_mic: float = 1
    overhead: float = 0
    parts: dict | None = field(default=None, hash=False)
    openness: float | None = None
    pedal_pressure: float | None = None
    stroke_rate: float | None = None
    synth: dict | None = field(default=None, hash=False)
    play: dict | None = field(default=None, hash=False)
    line: Line | None = None

    @property
    def uses_technique(self) -> bool:
        """Select the physical voice for an explicit gesture, even on a stock kit."""
        return (
            self.articulation in STROKES
            or self.openness is not None
            or self.pedal_pressure is not None
        )

    @property
    def hat_gap(self) -> float:
        """Resolve a continuous gap, preserving open and closed MIDI defaults."""
        return self.openness if self.openness is not None else float(round(self.midi) == 46)

    @property
    def contacts(self) -> tuple[tuple[float, float], ...]:
        """Absolute contact times and velocities, with grace notes before the accent."""
        onset = self.onset
        hits = ((0, 1),)
        if self.articulation == "flam":
            hits = ((-0.031, 0.58), (0, 1))
        elif self.articulation == "drag":
            hits = ((-0.062, 0.46), (-0.034, 0.55), (0, 1))
        elif self.articulation == "rebound":
            hits = tuple(
                (t, v)
                for t, v in ((0, 1), (0.078, 0.76), (0.133, 0.55), (0.171, 0.38), (0.197, 0.25))
                if t < self.gate
            )
        elif self.articulation == "roll":
            rate = self.stroke_rate or 16
            hits = tuple(
                (i / rate, (1, 0.82, 0.93, 0.78)[i % 4])
                for i in range(math.ceil(self.gate * rate))
                if i / rate < self.gate
            )
        return tuple((onset + t, self.velocity * v) for t, v in hits if onset + t >= 0)

    @property
    def part(self) -> dict | None:
        """Only the selected piece can change the current stroke."""
        return self.parts.get(BY_KEY.get(round(self.midi))) if self.parts else None

    def __post_init__(self) -> None:
        """Reject invalid input before handing the note to the renderer."""
        if not isinstance(self.member, str) or not self.member.strip():
            raise ValueError("note member must be a nonempty name")
        if self.instrument not in INSTRUMENTS:
            raise ValueError(f"unknown instrument: {self.instrument}")
        if self.kit not in KITS or (self.kit != "studio" and self.instrument != "drums"):
            raise ValueError(f"invalid drum kit {self.kit!r} for {self.instrument}")
        if self.instrument != "drums" and (self.close_mic != 1 or self.overhead != 0):
            raise ValueError("only drums have close and overhead microphones")
        if (
            self.instrument
            in ("subtractive", "vector", "additive", "sax", "blackthorn", *winds.NEW)
            and self.duration > 32
        ):
            raise ValueError(f"split a {self.instrument} note longer than 32 seconds")
        if self.synth is not None:
            if self.instrument not in (
                "grand-piano",
                "wavetable",
                "subtractive",
                "vector",
                "additive",
                "sax",
                "blackthorn",
                *winds.NEW,
            ):
                raise ValueError(
                    "synth requires wavetable, subtractive, vector, additive, "
                    "a physical wind instrument (including sax or blackthorn) or grand-piano"
                )
            {
                "subtractive": subtractive.validate,
                "vector": vector.validate,
                "additive": additive.validate,
                **dict.fromkeys(winds.NEW, winds.validate),
                "sax": sax.validate,
                "blackthorn": clarinet.validate,
                "wavetable": validate_synth,
                "grand-piano": grand.validate,
            }[self.instrument](self.synth)
        if self.play is not None:
            if self.instrument not in (
                "wavetable",
                "subtractive",
                "vector",
                "additive",
                "sax",
                "blackthorn",
                *winds.NEW,
            ):
                raise ValueError(
                    "macros require wavetable, subtractive, vector, additive, sax or blackthorn"
                )
            patch = self.synth or {}
            if self.instrument == "subtractive":
                patch = {"macros": subtractive.knobs(patch)}
            elif self.instrument in winds.NEW:
                patch = {"macros": winds.KNOBS}
            elif self.instrument == "blackthorn":
                patch = {"macros": clarinet.KNOBS}
            elif self.instrument == "sax":
                patch = {"macros": sax.KNOBS}
            elif self.instrument == "additive":
                patch = {"macros": additive.KNOBS}
            elif self.instrument == "vector":
                patch = {"macros": vector.KNOBS}
            check_play(self.play, patch)
        if self.line is not None and (
            not isinstance(self.line, Line)
            or self.instrument
            not in (
                "wavetable",
                "subtractive",
                "vector",
                "additive",
                "sax",
                "blackthorn",
                *winds.NEW,
            )
        ):
            raise ValueError("use [[phrases]] for connected lines")
        if self.parts is not None:
            if self.kit == "studio":
                raise ValueError("custom parts require a felt or chrome kit")
            validate_parts(self.parts)
        if self.articulation not in ARTICULATIONS and self.articulation not in STROKES:
            raise ValueError(f"unknown articulation: {self.articulation}")
        if not isinstance(self.voice, str) or type(self.pedal) is not bool:
            raise ValueError("note voice must be a string and pedal must be a boolean")
        bounds = {
            "time": (0, 3600),
            "duration": (0.005, 3600),
            "midi": (0, 127),
            "velocity": (0.001, 1),
            "pan": (-1, 1),
            "room_send": (0, 1),
            "close_mic": (0, 1),
            "overhead": (0, 1),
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
        }
        for name, (low, high) in bounds.items():
            value = getattr(self, name)
            if value is None and name in {"bite_to", "glide_from"}:
                continue
            if type(value) not in (int, float) or not low <= value <= high:
                raise ValueError(f"note {name} must be in [{low}, {high}]")
        key = round(self.midi)
        if self.articulation in STROKES and (
            self.instrument != "drums" or key not in STROKES[self.articulation]
        ):
            raise ValueError(f"{self.articulation} cannot be played on {self.instrument} key {key}")
        for param, low, high in (
            ("openness", 0, 1),
            ("pedal_pressure", 0, 1),
            ("stroke_rate", 4, 32),
        ):
            value = getattr(self, param)
            if value is None:
                continue
            if type(value) not in (int, float) or not low <= value <= high:
                raise ValueError(f"{param} must be in [{low}, {high}]")
            if param == "stroke_rate":
                if self.articulation != "roll":
                    raise ValueError("stroke_rate requires a roll")
            elif self.instrument != "drums" or key not in {42, 44, 46}:
                raise ValueError(f"{param} requires hi-hats")
        if self.instrument in ("blackthorn", "sax"):
            reed = clarinet if self.instrument == "blackthorn" else sax
            reed.check_key(self.synth, self.sounding_midi)
            if self.glide_from is not None:
                reed.check_key(self.synth, self.glide_from)
            if self.line:
                for _, key in self.line.steps:
                    reed.check_key(self.synth, key)
        if self.instrument in winds.NEW:
            winds.check_keys(self)
        if self.instrument == "grand-piano":
            grand.check_key(self)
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
    players: dict = field(default_factory=dict, hash=False)
    pedals: dict = field(default_factory=dict, hash=False)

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
        if not self.notes or any(
            note.onset + note.duration > self.duration + 1e-9 for note in self.notes
        ):
            raise ValueError("score must contain notes that fit within its duration")

        from .winds.session import validate_players

        validate_players(self)
        grand.validate_score(self)

    @classmethod
    def load(
        cls,
        path: Path,
        rig: BandRig | None = None,
        *,
        audition_preset: tuple[str, str] | None = None,
    ) -> PerformanceScore:
        """Read a TOML score whose events are specified as [[notes]] tables."""
        return cls.load_with_clock(path, rig, audition_preset=audition_preset)[0]

    @classmethod
    def load_with_clock(
        cls,
        path: Path,
        rig: BandRig | None = None,
        *,
        audition_preset: tuple[str, str] | None = None,
    ) -> tuple[PerformanceScore, Clock]:
        """Keep the same beat clock used to compile the score for rehearsal cues."""
        try:
            with path.open("rb") as source:
                data = tomllib.load(source)
            rows = data.pop("notes", [])
            phrases = data.pop("phrases", [])
            gestures = data.pop("gestures", {})
            if not isinstance(rows, list) or not all(isinstance(r, dict) for r in rows):
                raise ValueError("expected [[notes]] tables")
            defaults = data.pop("presets", {})
            if not isinstance(defaults, dict):
                raise ValueError("expected a [presets] table")
            if rig is None and (defaults or audition_preset):
                raise ValueError("member presets require a band rig")
            if rig is not None:
                for member, name in defaults.items():
                    rig.sound(member, name)
                data.update(room_seconds=rig.room_seconds, room_seed=rig.room_seed)

            def resolve(row, connected=False):
                if rig is None:
                    if "preset" in row:
                        raise ValueError("member presets require a band rig")
                    return Note(**row)
                member = row["member"]
                if member in defaults:
                    row.setdefault("preset", defaults[member])
                if audition_preset and member == audition_preset[0]:
                    row["preset"] = audition_preset[1]
                note = rig.note(row)
                if connected:
                    player = rig.members.get(member) or rig.layers[member]
                    if not {"glide_from", "glide_seconds"} <= player.controls:
                        raise ValueError(
                            f"{member}: legato needs glide_from and glide_seconds in the rig"
                        )
                return note

            clock = Clock(data.get("tempo", 120), data.pop("tempo_curve", []))
            if "players" in data and len(clock.points) > 1:
                from .winds.session import map_beats

                map_beats(data["players"], clock)
            seed = data.get("seed", 0)
            notes = (
                tuple(map(resolve, rows))
                + tuple(drums(data.pop("drums", []), clock, resolve, seed))
                + tuple(expand(phrases, clock, gestures, resolve, seed))
            )
            return cls(notes=notes, **data), clock
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"{path}: {exc}") from exc
