"""One Vesper grand per pianist, with a shared bridge and continuous damper pedal."""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np
from scipy import signal

from .engine import RATE, perform

if TYPE_CHECKING:
    from ..score import Note, PerformanceScore

_DEFAULT = {"seed": 1909, "spread": 1, "hardness": 1, "bridge": 0.265, "gain": 0.94}
_LIMITS = {"spread": (0, 2), "hardness": (0.5, 1.65), "bridge": (0, 1), "gain": (0.01, 2)}


def validate(patch: dict) -> None:
    """Check the physical setup before compiling or allocating audio."""
    if not isinstance(patch, dict) or patch.keys() - _DEFAULT.keys():
        raise ValueError("grand-piano synth accepts seed, spread, hardness, bridge and gain")
    if "seed" in patch and (type(patch["seed"]) is not int or not 0 <= patch["seed"] < 2**32):
        raise ValueError("grand-piano seed must be an unsigned 32-bit integer")
    for name, (low, high) in _LIMITS.items():
        value = patch.get(name, _DEFAULT[name])
        if type(value) not in (float, int) or not low <= value <= high:
            raise ValueError(f"grand-piano {name} must be in [{low}, {high}]")


def check_key(note: Note) -> None:
    """Accept real keys and key lengths, with pedal motion on its own clock."""
    if not 21 <= note.midi <= 108 or int(note.midi) != note.midi:
        raise ValueError("grand-piano requires a whole MIDI key from 21 to 108")
    if note.pedal:
        raise ValueError("use [pedals] for grand-piano, shared by all keys of a member")
    if (
        note.glide_from is not None
        or note.vibrato_depth
        or note.articulation not in {"normal", "tenuto", "muted", "staccato"}
    ):
        raise ValueError("use grand-piano key durations, velocities and [pedals] for articulation")


def groups(notes):
    """Collect the attacks belonging to each physical instrument."""
    pianos = {}
    for note in notes:
        if note.instrument == "grand-piano":
            pianos.setdefault(note.member, []).append(note)
    return pianos


def validate_score(score: PerformanceScore) -> None:
    """Reject ambiguous strikes, moving cabinets and malformed pedal timelines."""
    pianos = groups(score.notes)
    if not isinstance(score.pedals, dict) or score.pedals.keys() - pianos.keys():
        raise ValueError("[pedals] must name grand-piano members in this score")
    for member, notes in pianos.items():
        first = notes[0]
        setup = _DEFAULT | (first.synth or {})
        strikes = set()
        for note in notes:
            if (
                setup != _DEFAULT | (note.synth or {})
                or first.pan != note.pan
                or first.room_send != note.room_send
            ):
                raise ValueError(f"{member}: keep one grand-piano synth, pan and room_send")
            key = round(note.onset * RATE), note.midi
            if key in strikes:
                raise ValueError(f"{member}: simultaneous grand-piano strikes on key {note.midi}")
            strikes.add(key)
        points = score.pedals.get(member, [])
        if not isinstance(points, list):
            raise ValueError(f"pedals.{member} needs a list of [seconds, lift] pairs")
        last = -1
        for i, point in enumerate(points):
            if (
                not isinstance(point, list)
                or len(point) != 2
                or any(type(x) not in (float, int) for x in point)
                or not 0 <= point[0] <= score.duration
                or not 0 <= point[1] <= 1
                or round(point[0] * RATE) <= last
            ):
                raise ValueError(
                    f"pedals.{member}[{i}] needs increasing seconds within the score "
                    "and lift in [0, 1]"
                )
            last = round(point[0] * RATE)


def render(notes: list[Note], points: list, duration: float, rate: int) -> np.ndarray:
    """Resonate all 88 keys together, then convert the stereo microphones to Studio rate."""
    params = (_DEFAULT | (notes[0].synth or {})) | {"keys": range(21, 109)}
    frames = round(RATE * duration)
    if points:
        times, lifts = zip(*points, strict=True)
        pedal = np.interp(np.arange(frames), np.rint(np.array(times) * RATE), lifts, left=0)
    else:
        pedal = np.zeros(frames)
    events = []
    for note in notes:
        start = round(RATE * note.onset)
        events.append((start, int(note.midi) - 21, start + round(note.gate * RATE), note.velocity))
    stereo, _ = perform(params, sorted(events), pedal)
    output = signal.resample_poly(stereo, rate, RATE, axis=0)
    return output[: round(duration * rate)]


def prefix(score: PerformanceScore, end: float) -> PerformanceScore:
    """Keep the whole run-up and enough lookahead for the limiter and end fade."""
    from dataclasses import replace

    stop = end + 0.1
    if stop >= score.duration:
        return score
    notes = tuple(n for n in score.notes if n.onset < stop)
    if not notes:
        return score
    # Leave notes crossing the cut intact, including any non-piano gestures.
    stop = max(stop, max(n.onset + n.duration for n in notes))
    if stop >= score.duration:
        return score
    pedals = {}
    for member in groups(notes):
        points = score.pedals.get(member, [])
        if not points:
            continue
        kept = [point for point in points if round(point[0] * RATE) <= round(stop * RATE)]
        if kept and len(kept) < len(points) and round(kept[-1][0] * RATE) < round(stop * RATE):
            # Interpolate on the physical sample grid before discarding the future.
            times, lifts = zip(kept[-1], points[len(kept)], strict=True)
            lift = np.interp(round(stop * RATE), np.rint(np.array(times) * RATE), lifts)
            kept.append([stop, float(lift)])
        pedals[member] = kept
    return replace(score, duration=stop, notes=notes, pedals=pedals)
