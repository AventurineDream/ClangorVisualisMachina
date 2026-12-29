"""Member-defined controls and beat-based synth lines for small Studio scores."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, replace

import numpy as np

from .arrangement import Steps, bounded, gestures_for, series, timing
from .shaping import draw
from .winds import NEW


@dataclass(frozen=True, slots=True)
class Line:
    """Original phrase clock, plus pitch changes inside one connected attack."""

    offset: float
    seconds: float
    steps: tuple[tuple[float, float], ...] = ()
    glide: float = 0.0
    velocities: tuple[float, ...] = ()


def check_play(play, patch=None):
    """Check equally spaced gesture samples, optionally against the player's preset."""
    if not isinstance(play, dict) or not 1 <= len(play) <= 8:
        raise ValueError("play needs 1 to 8 named macro values or curves")
    for name, value in play.items():
        if not isinstance(name, str) or not name.isidentifier() or len(name) > 48:
            raise ValueError("use a macro name of up to 48 letters, digits or underscores")
        if (
            patch is not None
            and name not in patch.get("macros", {})
            and name not in ("pan", "width")
        ):
            options = ", ".join(patch.get("macros", {})) or "none"
            raise ValueError(f"unknown macro {name!r}. Available macros are {options}")
        if isinstance(value, Steps):
            continue
        points = value if isinstance(value, list) else [value]
        if not 1 <= len(points) <= 32:
            raise ValueError(f"play.{name} expects 1 to 32 values from 0 to 1")
        for i, x in enumerate(points):
            if type(x) not in (int, float) or not 0 <= x <= 1:
                path = f"play.{name}" + (f"[{i}]" if isinstance(value, list) else "")
                raise ValueError(f"{path} received {x!r}, use a number from 0 to 1")


def values(note, t):
    """Sample the same gesture across attacks, holding the last value on release."""
    line = note.line
    x = np.minimum(t, note.gate)
    progress = (x + line.offset) / line.seconds if line else x / note.gate
    for name, v in (note.play or {}).items():
        if isinstance(v, Steps):
            yield name, v.sample(x + (line.offset if line else 0))
            continue
        points = v if isinstance(v, list) else [v]
        if len(points) == 1:
            yield name, points[0]
        else:
            yield (
                name,
                draw(
                    np.column_stack((np.linspace(0, 1, len(points)), points)),
                    np.minimum(progress, 1),
                ),
            )


def pitch_path(line, t):
    """Glide in semitones at each key change without resetting phase or envelopes."""
    starts, keys = np.array(line.steps).T
    idx = np.searchsorted(starts, t, side="right") - 1
    if not line.glide:
        return keys[idx]
    spans = np.diff(np.append(starts, line.seconds))
    u = np.clip((t - starts[idx]) / np.minimum(line.glide, spans[idx]), 0, 1)
    prev = keys[np.maximum(0, idx - 1)]
    return prev + (keys[idx] - prev) * u * u * (3 - 2 * u)


def overrides(settings):
    """Read CLI knob edits as JSON scalars or lists."""
    result = {}
    for entry in settings or []:
        name, sep, value = entry.partition("=")
        if not sep or name in result:
            raise ValueError("use --play name=value once per macro")
        result[name] = json.loads(value)
    if result:
        check_play(result)
    return result


def velocity_path(note, t):
    """Accent connected keys while preserving oscillator and filter state."""
    line = note.line
    if not line or not line.velocities:
        return note.velocity
    return Steps(
        tuple((s, v) for (s, _), v in zip(line.steps, line.velocities, strict=True))
    ).sample(t)


def expand(rows, clock, gestures, resolve, seed):
    """Lower melodic and chord phrases into regular validated notes."""
    if not isinstance(rows, list) or not isinstance(gestures, dict):
        raise ValueError("expected [[phrases]] and [gestures.NAME] tables")
    for settings in gestures.values():
        check_play(settings)
    calls = {}
    for i, row in enumerate(rows, 1):
        try:
            yield from _phrase(row, clock, gestures, resolve, calls, seed - i)
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"phrase {i}: {exc}") from exc


def _phrase(row, clock, gestures, resolve, calls, seed):
    if not isinstance(row, dict):
        raise ValueError("expected a phrase table")
    event = row.copy()
    pitches = event.pop("pitches")
    if not isinstance(pitches, list) or not 1 <= len(pitches) <= 128:
        raise ValueError("pitches expects 1 to 128 steps")
    chords = [v if isinstance(v, list) else [v] for v in pitches]
    if any(
        not 1 <= len(keys) <= 16 or any(not bounded(k, 0, 127) for k in keys) for keys in chords
    ):
        raise ValueError("each step needs 1 to 16 MIDI numbers from 0 to 127")
    beat = event.pop("beat", 0)
    if not bounded(beat, 0, 24000):
        raise ValueError("beat must be between 0 and 24000")
    size = len(chords)
    beats = series(event.pop("beats", 1), size, "beats")
    if any(not bounded(n, 0.0001, 24000) for n in beats):
        raise ValueError("beats must be positive")
    legato = event.pop("legato", False)
    if type(legato) is not bool or ("glide" in event and not legato):
        raise ValueError("use legato = true to set a glide in seconds")
    if legato and len({len(c) for c in chords}) > 1:
        raise ValueError("legato chords need the same voice count at every step")
    glide = event.pop("glide", 0.06)
    if not bounded(glide, 0, 2):
        raise ValueError("glide must be in [0, 2] seconds")
    velocities = series(event.pop("velocity", None), size, "velocity")
    offsets = [0.0, *np.cumsum(beats[:-1]).tolist()]
    spans = [clock.span(beat + x, n) for x, n in zip(offsets, beats, strict=True)]
    if any(not 0.005 <= s <= 3600 for s in spans):
        raise ValueError("step duration needs at least 5 ms")
    total = math.fsum(spans)
    if legato and total > 32:
        raise ValueError("split a connected phrase longer than 32 seconds")
    starts = [clock.at(beat) + x for x in [0.0, *np.cumsum(spans[:-1]).tolist()]]
    moved = timing(event, starts, seed)
    positions = (
        [x - moved[0] for x in moved] if moved != starts else [0.0, *np.cumsum(spans[:-1]).tolist()]
    )
    if legato and any(
        b - a < 0.00499999 for a, b in zip(positions, [*positions[1:], total], strict=True)
    ):
        raise ValueError("leave 5 ms between connected steps")
    gestures_for(event, gestures, calls, clock, beat, math.fsum(beats))
    if set(event) - {"member", "preset", "play", "instrument", "synth", "pan"}:
        raise ValueError("unknown phrase setting")

    def make(i, key):
        attrs = dict(event, time=moved[i], duration=total if legato else spans[i], midi=key)
        if velocities[i] is not None:
            attrs["velocity"] = velocities[i]
        n = resolve(attrs, connected=legato)
        if n.instrument == "grand-piano":
            if legato:
                raise ValueError("use separate grand-piano strikes and [pedals] instead of legato")
            return n
        if n.instrument not in (
            "wavetable",
            "subtractive",
            "vector",
            "additive",
            "sax",
            "blackthorn",
            *NEW,
        ):
            raise ValueError(
                "phrases require a Studio synth, physical wind instrument or grand-piano"
            )
        if n.instrument in ("sax", "blackthorn", *NEW) and len(chords[i]) != 1:
            raise ValueError(
                f"use one pitch per {n.instrument} step and separate members for a section"
            )
        return n

    if legato:
        for voice in zip(*chords, strict=True):
            notes = [make(i, key) for i, key in enumerate(voice)]
            levels = tuple(n.velocity for n in notes)
            steps = tuple(zip(positions, voice, strict=True))
            line = Line(0, total, steps, glide, levels if len(set(levels)) > 1 else ())
            yield replace(notes[0], line=line)
    else:
        for i, keys in enumerate(chords):
            for key in keys:
                note = make(i, key)
                yield (
                    note
                    if note.instrument == "grand-piano"
                    else replace(note, line=Line(positions[i], total))
                )
