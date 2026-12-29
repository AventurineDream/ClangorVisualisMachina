"""Translate an optional string score and player card to ordinary timed Studio notes."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

from ..score import Note, PerformanceScore
from .section import Section
from .setup import Contact, Setup, String, bounded

if TYPE_CHECKING:
    from pathlib import Path

    import numpy as np

    from .body import Body, Instrument
    from .pickups import Pickup

Curve = tuple[tuple[float, float], ...]
_LIMITS = {
    "pitch": (0, 127),
    "position": (0.035, 0.95),
    "speed_m_s": (-2, 2),
    "force_n": (0, 8),
    "rosin": (0, 1),
    "hair": (0, 1),
    "mute": (0, 1),
    "bow_speed": (0, 2),
    "bow_weight": (0, 2),
    "vibrato_scale": (0, 1),
}
_TECHNIQUES = (
    "normal",
    "legato",
    "hammer",
    "pull",
    "harmonic",
    "slap",
    "spiccato",
    "tremolo",
    "slide",
    "bar",
    "bend",
    "palm-mute",
    "pizzicato",
    "arco",
    "detache",
)


@dataclass(frozen=True, slots=True)
class Gesture:
    """One note's contact and continuous controls, timed as fractions of its gate."""

    contact: Contact | None = None
    technique: str = "normal"
    pitch: Curve = ()
    position: Curve = ()
    speed_m_s: Curve = ()
    force_n: Curve = ()
    rosin: Curve = ()
    hair: Curve = ()
    mute: Curve = ()
    bow_speed: Curve = ()
    bow_weight: Curve = ()
    vibrato_scale: Curve = ()
    release_ms: float | None = None

    def __post_init__(self) -> None:
        if self.technique not in _TECHNIQUES:
            raise ValueError(f"technique must be one of: {', '.join(_TECHNIQUES)}")
        if self.contact is not None and not isinstance(self.contact, Contact):
            raise ValueError("gesture contact must be a Contact")
        if self.release_ms is not None:
            bounded("release_ms", self.release_ms, 1, 1000)
        if self.bow_speed and self.speed_m_s:
            raise ValueError("choose relative bow_speed or absolute speed_m_s")
        if self.bow_weight and self.force_n:
            raise ValueError("choose relative bow_weight or absolute force_n")
        for name, limits in _LIMITS.items():
            previous = -1
            for x, y in getattr(self, name):
                bounded(f"{name} gate fraction", x, 0, 1)
                if x <= previous:
                    raise ValueError(f"{name} gate fractions must increase strictly")
                bounded(name, y, *limits)
                previous = x


@dataclass(frozen=True, slots=True)
class Take:
    """A single member's dry performance, independent of Studio's installed voices."""

    score: PerformanceScore
    member: str
    setup: Setup
    body: Body
    contact: Contact
    pickups: tuple[Pickup, ...]
    gestures: tuple[Gesture, ...]
    section: Section | None = None
    harp: bool = False

    def render(self, rate: int = 44100) -> np.ndarray:
        """Render without normalizing away the instrument's output level."""
        from .engine import render

        if self.section is not None:
            from .section import ensemble

            return ensemble(self, rate)
        return render(self, rate)


def _table(value, name: str) -> dict:
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be a TOML table")
    return value


def _overlay(base: dict, edits: dict) -> dict:
    for key, value in edits.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _overlay(base[key], value)
        else:
            base[key] = value
    return base


def _strings(strings: tuple[String, ...], edits: dict) -> tuple[String, ...]:
    if not edits:
        return strings
    if unknown := edits.keys() - {s.name for s in strings}:
        raise ValueError(f"unknown strings: {', '.join(sorted(unknown))}")
    result = []
    for string in strings:
        changes = _table(edits.get(string.name, {}), string.name)
        if "name" in changes:
            raise ValueError("keep the original string name when retuning")
        if changes.get("construction") == "plain":
            changes.setdefault("winding", None)
        result.append(replace(string, **changes) if changes else string)
    return tuple(result)


def _instrument(name: str, build: dict, strings: dict) -> tuple[Instrument, str]:
    from . import acoustic, bowed, electric

    if "strings" in build:
        raise ValueError("edit [strings.NAME], not build.strings")
    name = acoustic.ALIASES.get(name, name)
    if name == "harp":
        from .harp import concert_harp

        if strings or build:
            raise ValueError("use body and contact to edit the concert harp")
        return concert_harp(), "harp"
    if name in bowed.PRESETS:
        # The afterlength resonances follow the edited courses, not the factory tuning.
        model = bowed.PRESETS[name]
        build["strings"] = _strings(model.strings, strings)
        voice = "upright-bass" if name == "double-bass" else "violin"
        return replace(model, **build).instrument(), voice
    if name in electric.PRESETS:
        model, voice = electric.PRESETS[name], "clean-guitar"
    elif name in acoustic.PRESETS:
        model, voice = acoustic.PRESETS[name], "acoustic-guitar"
        for part in ("top", "back", "sides", "neck"):
            if part in build:
                wood = build[part]
                if isinstance(wood, str):
                    if wood not in acoustic.WOODS:
                        raise ValueError(f"unknown {part} wood: {wood}")
                    build[part] = acoustic.WOODS[wood]
                else:
                    build[part] = replace(getattr(model, part), **_table(wood, part))
    else:
        raise ValueError(f"unknown string preset: {name!r}")
    instrument = replace(model, **build).instrument()
    if strings:
        courses = _strings(instrument.setup.strings, strings)
        instrument = replace(instrument, setup=replace(instrument.setup, strings=courses))
    return instrument, voice


def preset(name: str) -> Instrument:
    """Resolve one named build without reading a score or changing the shared preset."""
    return _instrument(name, {}, {})[0]


def _setup(setup: Setup, edits: dict, capo: int) -> Setup:
    if "strings" in edits:
        raise ValueError("edit [strings.NAME], not setup.strings")
    if type(capo) is not int or not 0 <= capo <= 12:
        raise ValueError("capo must be an integer fret from 0 to 12")
    if capo:
        # Moving the boundary instead of retuning keeps tension and stiffness consistent.
        edits.setdefault("nut", "steel")
        edits["strings"] = tuple(
            replace(
                string,
                tuning_midi=string.tuning_midi + capo,
                scale_mm=1000 * string.at(string.tuning_midi + capo).length_m,
            )
            for string in setup.strings
        )
    return replace(setup, **edits) if edits else setup


def _contact(base: Contact, edits: dict) -> Contact:
    if "gesture" in edits and edits["gesture"] != base.gesture:
        # Bow onset times can be much longer than a pick can stay on a string.
        edits.setdefault("attack_ms", None)
    return replace(base, **edits) if edits else base


def _stroke(base, pizzicato, edits):
    """Use soft fingertip contact on the fingerboard and hair near the bridge."""
    kind = "pluck" if pizzicato else "bow"
    if edits.setdefault("gesture", kind) != kind:
        raise ValueError(f"this technique needs {kind} contact")
    if base.gesture != kind:
        edits.setdefault("position", 0.28 if pizzicato else 0.128)
        edits.setdefault("width_mm", 5 if pizzicato else 7)
        edits.setdefault("attack_ms", 0.85 if pizzicato else 58)
    if pizzicato:
        edits.setdefault("pick", "finger")
    return _contact(base, edits)


def change_stroke(g, base, pizzicato):
    """Optionally assign the same line to separate plucking and bowing players."""
    touch = _stroke(g.contact or base, pizzicato, {})
    # Only the bowing chairs carry a slur over a split section's next note.
    if not pizzicato and g.technique == "legato":
        return replace(g, contact=touch)
    return replace(g, technique="pizzicato" if pizzicato else "arco", contact=touch)


def _pickups(selection) -> tuple[Pickup, ...]:
    from .pickups import PRESETS

    result = []
    for item in selection if isinstance(selection, list) else [selection]:
        edits = {"name": item} if isinstance(item, str) else _table(item, "pickup")
        name = edits.pop("name", None)
        if name not in PRESETS:
            raise ValueError(f"unknown pickup {name!r}; choose from {', '.join(PRESETS)}")
        if "balance" in edits:
            edits["balance"] = tuple(_table(edits["balance"], "balance").items())
        result.append(replace(PRESETS[name], **edits) if edits else PRESETS[name])
    return tuple(result)


def _voicing(row: dict, setup: Setup) -> list[tuple[str, float, float]]:
    """Expand one row to (course, fundamental MIDI, delay in seconds) in playing order."""
    strings = {s.name: s for s in setup.strings}
    if "frets" in row:
        if row.keys() & {"voice", "midi", "fret", "pitch", "glide_from"}:
            raise ValueError("use frets alone for a chord; use bend for relative pitch motion")
        frets = row.pop("frets")
        if not isinstance(frets, list) or len(frets) != len(strings):
            raise ValueError(f"give one fret per string ({', '.join(strings)}); -1 skips a string")
        spread = row.pop("strum_ms", 0)
        bounded("strum_ms", spread, -1000, 1000)
        struck = []
        for i, (string, fret) in enumerate(zip(setup.strings, frets, strict=True)):
            if fret != -1:
                bounded("fret", fret, 0, 24)
                struck.append((i, string.name, string.tuning_midi + fret))
        if not struck:
            raise ValueError("frets must sound at least one string")
        if spread < 0:
            struck.reverse()
        start, end = struck[0][0], struck[-1][0]
        step = abs(spread) / (1000 * (end - start)) if end != start else 0
        return [(name, midi, (i - start) * step) for i, name, midi in struck]
    voice = row.pop("voice", "")
    if voice and voice not in strings:
        raise ValueError(f"voice must be one of {', '.join(strings)}")
    if "fret" in row:
        if not voice or "midi" in row:
            raise ValueError("a fret needs a voice instead of midi")
        fret = row.pop("fret")
        bounded("fret", fret, 0, 24)
        midi = strings[voice].tuning_midi + fret
    elif "midi" in row:
        midi = row.pop("midi")
    else:
        raise ValueError("give midi or voice and fret")
    return [(voice, midi, 0)]


def _curve(name: str, points: list) -> Curve:
    if (
        not isinstance(points, list)
        or not points
        or any(not isinstance(p, list) or len(p) != 2 for p in points)
    ):
        raise ValueError(f"{name} must be a curve of [gate fraction, value] pairs")
    return tuple((x, y) for x, y in points)


def _events(row: dict, setup: Setup, contact: Contact, cursor: float):
    voicing = _voicing(row, setup)
    technique = row.pop("technique", "normal")
    edits = _table(row.pop("contact", {}), "contact")
    if technique == "harmonic" and row.setdefault("articulation", "harmonic") != "harmonic":
        raise ValueError("harmonic needs harmonic articulation")
    if technique in ("slap", "palm-mute"):
        if edits.setdefault("gesture", "pluck") != "pluck":
            raise ValueError(f"{technique} needs pluck contact")
        if technique == "palm-mute":
            edits.setdefault("mute", 0.65)
    if technique in ("pizzicato", "arco"):
        touch = _stroke(contact, technique == "pizzicato", edits)
    else:
        touch = _contact(contact, edits) if edits else None
    curves = {key: _curve(key, row.pop(key)) for key in _LIMITS if key in row}
    release = row.pop("release_ms", None)
    bend = _curve("bend", row.pop("bend")) if "bend" in row else ()
    if bend and "pitch" in curves:
        raise ValueError("choose bend (relative) or pitch (absolute), not both")
    time = row.pop("time", cursor)
    bounded("time", time, 0, 3600)
    row.setdefault("duration", 0.5)
    for voice, midi, delay in voicing:
        note = Note(**row, time=time + delay, voice=voice, midi=midi)
        if bend:
            for _, delta in bend:
                bounded("bend semitones", delta, -24, 24)
            curves["pitch"] = tuple((x, note.midi + delta) for x, delta in bend)
        yield note, Gesture(touch, technique, release_ms=release, **curves)


_CARD = {"preset", "build", "strings", "setup", "body", "contact", "capo", "pickups", "section"}


def load_take(path: Path, member: str | None = None, *, rig: Path | None = None) -> Take:
    """Read a compact score; a selected sidecar player overrides inline build defaults."""
    from .body import Mode

    try:
        with path.open("rb") as file:
            data = tomllib.load(file)
        rows = data.pop("notes")
        if not isinstance(rows, list) or not rows:
            raise ValueError("give at least one [[notes]] table")
        default = data.pop("member", _table(rows[0], "notes").get("member", "player"))
        if member is None:
            member = default
        card = {key: data.pop(key) for key in _CARD if key in data}
        if rig is not None:
            with rig.open("rb") as file:
                players = _table(tomllib.load(file)["players"], "players")
            if member not in players:
                raise ValueError(f"no [players.{member}] in rig")
            _overlay(card, _table(players[member], member))
            if unknown := card.keys() - _CARD:
                raise ValueError(f"unknown player fields: {', '.join(sorted(unknown))}")
        instrument, fallback = _instrument(
            card.get("preset", "om"),
            _table(card.get("build", {}), "build"),
            _table(card.get("strings", {}), "strings"),
        )
        setup = _setup(
            instrument.setup, _table(card.get("setup", {}), "setup"), card.get("capo", 0)
        )
        contact = _contact(instrument.contact, _table(card.get("contact", {}), "contact"))
        body = _table(card.get("body", {}), "body")
        if "modes" in body:
            body["modes"] = tuple(Mode(**mode) for mode in body["modes"])
        resonator = replace(instrument.body, **body) if body else instrument.body
        pickups = _pickups(card.get("pickups", instrument.pickup or []))
        notes, gestures = [], []
        cursor = 0
        for index, row in enumerate(rows, start=1):
            if _table(row, "notes").setdefault("member", member) != member:
                continue
            row.setdefault("instrument", fallback)
            try:
                for note, gesture in _events(row, setup, contact, cursor):
                    notes.append(note)
                    gestures.append(gesture)
                    cursor = note.time + note.duration
            except (TypeError, ValueError) as error:
                raise ValueError(f"note {index}: {error}") from error
        if not notes:
            raise ValueError(f"no notes for {member!r}")
        data.setdefault("title", path.stem)
        if "duration" not in data:
            data["duration"] = max(note.onset + note.duration for note in notes) + 2
        score = PerformanceScore(notes=tuple(notes), **data)
        section = Section(**_table(card["section"], "section")) if "section" in card else None
        harp = card.get("preset") == "harp"
        if harp and (
            pickups
            or "capo" in card
            or "setup" in card
            or (section and section.pizzicato not in (None, section.players))
        ):
            raise ValueError("harp uses plucked notes without capo, setup or pickups")
        return Take(
            score, member, setup, resonator, contact, pickups, tuple(gestures), section, harp
        )
    except (KeyError, TypeError, ValueError) as error:
        source = f"{path} with {rig}" if rig else str(path)
        raise ValueError(f"{source}: {error}") from error
