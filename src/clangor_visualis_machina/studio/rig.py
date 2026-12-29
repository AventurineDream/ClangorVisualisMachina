"""Versioned band presets with per-member instruments and bounded expression."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from .presets import load_sounds
from .score import INSTRUMENTS, Note
from .winds import NEW

CORE = frozenset({"pan", "room_send", "microtiming", "kit", "brightness", "pressure", "bite"})
MODULATION = frozenset(
    {
        "brightness",
        "pressure",
        "bite",
        "pan",
        "bite_to",
        "vibrato_rate",
        "vibrato_depth",
        "vibrato_delay",
        "glide_from",
        "glide_seconds",
        "articulation",
        "openness",
        "pedal_pressure",
        "stroke_rate",
        "pedal",
    }
)
LAYERS = frozenset({"rain", "room-air", "piano-memory"})


@dataclass(frozen=True, slots=True)
class MemberRig:
    """Locked voice model, mix defaults and permitted expressive controls."""

    name: str
    instrument: str
    core: dict
    controls: frozenset[str]
    velocity_min: float
    velocity_max: float
    alternate_voices: dict[str, str]

    def note(self, note: dict, sound: dict | None = None) -> Note:
        """Resolve an event against the member's fixed instrument and sound."""
        note = dict(note)
        velocity = note.pop("velocity", 0.7)
        if type(velocity) not in (int, float) or not 0 < velocity <= 1:
            raise ValueError(f"{self.name}: velocity must be in (0, 1]")
        permitted = {"member", "time", "duration", "midi", "voice"} | self.controls
        spatial = note.get("play")
        if (
            self.instrument in ("subtractive", "vector", "additive", "sax", "blackthorn", *NEW)
            or (sound or {}).get("synth", {}).get("macros")
            or (
                self.instrument == "wavetable"
                and isinstance(spatial, dict)
                and spatial.keys() <= {"pan", "width"}
            )
        ):
            permitted.add("play")
        if forbidden := sorted(note.keys() - permitted):
            raise ValueError(f"{self.name}: locked parameters: {', '.join(forbidden)}")
        shaped = self.velocity_min + (self.velocity_max - self.velocity_min) * velocity
        instrument = self.alternate_voices.get(note.get("voice"), self.instrument)
        return Note(**(self.core | (sound or {}) | note), instrument=instrument, velocity=shaped)


@dataclass(frozen=True, slots=True)
class BandRig:
    """Band mix and member presets usable by a performance score."""

    band: str
    room_seconds: float
    room_seed: int
    members: dict[str, MemberRig]
    layers: dict[str, MemberRig]
    presets: dict[tuple[str, str], dict] = field(default_factory=dict)

    def sound(self, member: str, name: str) -> dict:
        """Only the owning player can recall a named tone."""
        if not isinstance(name, str) or (member, name) not in self.presets:
            raise ValueError(f"{member}: unknown preset {name!r}")
        return self.presets[member, name]

    def note(self, note: dict) -> Note:
        """Apply the rig belonging to the named performer or production layer."""
        name = note.get("member")
        selected = self.members.get(name) or self.layers.get(name)
        if selected is None:
            raise ValueError(f"{self.band}: no rig for {name!r}")
        if "preset" not in note:
            return selected.note(note)
        event = note.copy()
        return selected.note(event, self.sound(name, event.pop("preset")))

    @classmethod
    def load(cls, path: Path) -> BandRig:
        """Read the v1 TOML format and validate all production and member bounds."""
        try:
            with path.open("rb") as stream:
                data = tomllib.load(stream)
            if data.pop("version") != 1:
                raise ValueError("unsupported rig format version")
            band = data.pop("band")
            room_seconds = data.pop("room_seconds")
            room_seed = data.pop("room_seed")
            if not isinstance(band, str) or not band:
                raise ValueError("band must be a band ID")
            if type(room_seconds) not in (int, float) or not 0 <= room_seconds <= 10:
                raise ValueError("room_seconds must be between 0 and 10")
            if type(room_seed) is not int or not 0 <= room_seed < 2**32:
                raise ValueError("room_seed must be an unsigned 32-bit integer")
            members = _presets(data.pop("members"))
            layers = _presets(data.pop("layers", []))
            if not members:
                raise ValueError("members cannot be empty")
            if members.keys() & layers.keys() or any(
                p.instrument not in LAYERS for p in layers.values()
            ):
                raise ValueError("layers must have distinct names and production-layer instruments")
            if data:
                raise ValueError(f"unknown rig fields: {', '.join(sorted(data))}")
            sounds = load_sounds(path, band, {name: m.instrument for name, m in members.items()})
            return cls(band, room_seconds, room_seed, members, layers, sounds)
        except (KeyError, TypeError, ValueError, OSError) as error:
            raise ValueError(f"{path}: {error}") from error


def _presets(rows: list[dict]) -> dict[str, MemberRig]:
    """Validate each preset through the same bounds used during synthesis."""
    result = {}
    for row in rows:
        row = dict(row)
        name = row.pop("name")
        instrument = row.pop("instrument")
        controls = frozenset(row.pop("controls"))
        voices = row.pop("alternate_voices", {})
        if not isinstance(voices, dict) or not all(
            isinstance(voice, str) and voice and isinstance(model, str) and model in INSTRUMENTS
            for voice, model in voices.items()
        ):
            raise ValueError(f"{name}: alternate voices must name supported instruments")
        low, high = row.pop("velocity")
        core = CORE | {"synth"} if instrument == "grand-piano" else CORE
        if name in result or not controls <= MODULATION or not row.keys() <= core:
            raise ValueError(f"{name}: duplicate preset or unknown control/core parameter")
        if (
            not all(type(value) in (int, float) for value in (low, high))
            or not 0.001 <= low <= high <= 1
        ):
            raise ValueError(f"{name}: velocity bounds must be within [0.001, 1]")
        Note(name, instrument, 0, 1, **row)
        result[name] = MemberRig(name, instrument, row, controls, low, high, voices)
    return result
