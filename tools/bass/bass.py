"""Opt-in fretted bass for #94 using Vincent and their Astra's #88 public types."""

import tomllib
from dataclasses import replace
from pathlib import Path

import numpy as np
from clangor_visualis_machina.studio.strings.body import Body, Mode
from clangor_visualis_machina.studio.strings.performance import Gesture, Take
from clangor_visualis_machina.studio.strings.pickups import PRESETS
from clangor_visualis_machina.studio.strings.setup import Contact, Setup, String, bounded

from clangor_visualis_machina.studio.score import Note, PerformanceScore

CARD = Path(__file__).with_name("voice.toml")
# Neck, bridge and slab resonances are voicing choices for a solid body.
BODY = Body(
    (
        Mode(78, 19, 0.48),
        Mode(217, 15, 0.37),
        Mode(461, 9, 0.55),
        Mode(923, 8, 0.30),
        Mode(1820, 6, 0.17),
    ),
    mobility=0.24,
)
TOUCH = Contact(pick="finger", position=0.24, noise=0.22)
STYLES = {
    "fingerstyle": (TOUCH, "normal", "normal"),
    "pick": (replace(TOUCH, pick="pick", position=0.14), "normal", "normal"),
    "mute": (replace(TOUCH, mute=0.65), "palm-mute", "muted"),
    "slap": (replace(TOUCH, position=0.30, attack_ms=0.56, noise=0.23), "slap", "normal"),
    "ghost": (replace(TOUCH, mute=1, noise=0.45, attack_ms=0.6), "palm-mute", "muted"),
}


def read(path):
    """Read a card or score without overlaying changes onto other members."""
    with Path(path).open("rb") as file:
        return tomllib.load(file)


def _pickup(name, **edits):
    if name not in PRESETS:
        raise ValueError(f"choose pickup from {', '.join(PRESETS)}")
    if "balance" in edits:
        edits["balance"] = tuple(edits["balance"].items())
    return replace(PRESETS[name], **edits)


def _build(strings, pickups, setup=None, defaults=None):
    courses = tuple(String(**((defaults or {}) | row)) for row in strings)
    rig = Setup(strings=courses, **(setup or {}))
    if not pickups:
        raise ValueError("choose a pickup, e.g. [{name='strat'}]")
    if isinstance(pickups, str):
        pickups = [pickups]
    return rig, tuple(_pickup(p) if isinstance(p, str) else _pickup(**p) for p in pickups)


def _event(
    rig,
    beat,
    member,
    *,
    at,
    beats=0.5,
    voice="",
    fret=None,
    midi=None,
    velocity=0.72,
    play="fingerstyle",
    articulation=None,
    link=None,
    contact=None,
    position=(),
    mute=(),
):
    bounded("at (beats)", at, 0, 3600 / beat)
    bounded("beats", beats, 0.005 / beat, 3600 / beat)
    bounded("velocity", velocity, 0.001, 1)
    if fret is not None:
        if not voice or midi is not None:
            raise ValueError("a fret needs a voice instead of midi")
        if type(fret) is not int or not 0 <= fret <= 24:
            raise ValueError("use integer fret 0-24")
        tuning = {s.name: s.tuning_midi for s in rig.strings}
        if voice not in tuning:
            raise ValueError(f"choose voice from {', '.join(tuning)}")
        midi = tuning[voice] + fret
    if midi is None:
        raise ValueError("supply midi or voice and fret")
    if play not in STYLES:
        raise ValueError(f"choose play from {', '.join(STYLES)}")
    touch, technique, default = STYLES[play]
    if link is not None:
        if link not in ("hammer", "pull", "legato") or play != "fingerstyle" or not voice:
            raise ValueError("use hammer, pull or legato with fingerstyle and a named voice")
        technique = link
    if articulation is None:
        articulation = default
    if articulation not in ("normal", "staccato", "muted"):
        raise ValueError("choose normal, staccato or muted articulation")
    if play == "ghost":
        velocity = max(0.001, velocity * 0.32)
        beats = min(beats, 0.095 / beat)
    edits = contact or {}
    if edits.keys() - {"position", "width_mm", "noise", "attack_ms", "angle_deg", "pick", "mute"}:
        raise ValueError("use pluck controls such as position, attack_ms or mute")
    gesture = Gesture(
        replace(touch, **edits), technique, position=tuple(position), mute=tuple(mute)
    )
    note = Note(
        member,
        "electric-bass",
        at * beat,
        beats * beat,
        midi,
        velocity,
        voice,
        articulation=articulation,
    )
    return note, gesture


def phrase(
    notes, *, card=CARD, tempo=100, seed=94, title="Fretted bass", member="Bass", tail=2, style=None
):
    """Compile beat rows to one continuous dry Take with an explicit duration hint."""
    bounded("tempo", tempo, 20, 400)
    bounded("tail seconds", tail, 0.25, 30)
    try:
        rig, pickups = _build(**read(card))
    except (TypeError, ValueError, AttributeError) as error:
        raise ValueError(f"{card}: {error}") from error
    pairs = []
    for i, row in enumerate(notes, 1):
        try:
            if style is not None and row.get("play") != "ghost":
                row = dict(row, play=style)
            pairs.append(_event(rig, 60 / tempo, member, **row))
        except (TypeError, ValueError, AttributeError) as error:
            raise ValueError(f"note {i}: {error}") from error
    if not pairs:
        raise ValueError("supply at least one note")
    timed, gestures = zip(*pairs, strict=True)
    duration = max(n.onset + n.duration for n in timed) + tail
    score = PerformanceScore(title, duration, timed, tempo=tempo, seed=seed)
    return Take(score, member, rig, BODY, TOUCH, pickups, gestures)


def render(take, rate):
    """Return dry floating point samples without automatic gain or limiting."""
    stem = take.render(rate)
    if stem.shape != (round(rate * take.score.duration),) or not np.isfinite(stem).all():
        raise ValueError("invalid bass output, check setup and rate")
    return stem
