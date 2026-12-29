"""Opt-in dry string rendering for one member of an existing Studio performance."""

from __future__ import annotations

import tomllib
from pathlib import Path

import numpy as np

from ..instruments import RATE
from ..score import PerformanceScore
from .excitation import Stroke
from .model import body_response, bridge_force
from .setup import Contact, Setup, String

_DEFAULT_SETUP = Setup()
_DEFAULT_CONTACT = Contact()


def load_setup(path: Path, member: str) -> Setup:
    """Read a player's physical setup from a separate TOML table keyed by member."""
    try:
        with path.open("rb") as file:
            data = tomllib.load(file)["players"][member]
        if "strings" in data:
            data["strings"] = tuple(String(**row) for row in data["strings"])
        return Setup(**data)
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(f"{path}: check [players.{member}] and its strings: {error}") from error


def render_player(
    score: PerformanceScore,
    member: str,
    setup: Setup = _DEFAULT_SETUP,
    contact: Contact = _DEFAULT_CONTACT,
    *,
    rate: int = RATE,
) -> np.ndarray:
    """Render a raw mono stem; voice selects a string, not a replacement Studio instrument."""
    if type(rate) is not int or not 16000 <= rate <= 96000:
        raise ValueError("use an integer sample rate between 16000 and 96000 Hz")
    if score.duration * rate > 12_000_000:
        raise ValueError(
            "split the study into parts of at most 12 million frames or lower the rate"
        )
    strings = {s.name: s for s in setup.strings}
    strokes = []
    for note in score.notes:
        if note.member != member:
            continue
        name = note.voice or setup.strings[0].name
        if name not in strings:
            raise ValueError(f"{member}: set voice to one of {', '.join(strings)}")
        strokes.append(
            Stroke(
                name,
                round(rate * note.onset),
                round(rate * (note.onset + note.gate)),
                strings[name].at(note.sounding_midi),
                contact,
                note.velocity,
                note.pressure,
                note.articulation in ("muted", "staccato"),
            )
        )
    if not strokes:
        raise ValueError(f"no notes for {member!r}; select a member of this score")
    force = bridge_force(setup, strokes, round(rate * score.duration), rate, score.seed)
    return body_response(force, rate)
