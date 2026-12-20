"""Opt-in fretted bass for #94 using Vincent and their Astra's #88 public types."""

import tomllib
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
from clangor_visualis_machina.studio.strings.body import Body, Mode
from clangor_visualis_machina.studio.strings.performance import Gesture
from clangor_visualis_machina.studio.strings.pickups import PRESETS
from clangor_visualis_machina.studio.strings.setup import Contact, Setup, String, bounded
from electronics import KNOBS, BassTake, automation
from hands import attacks, points, resolve, shape

from clangor_visualis_machina.studio.score import Note, PerformanceScore

CARD = Path(__file__).with_name("voice.toml")
RIGS = {"hinge": CARD, **{p.stem: p for p in sorted(CARD.with_name("rigs").glob("*.toml"))}}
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
    "thumb": (
        replace(TOUCH, position=0.34, width_mm=8, attack_ms=2.7, noise=0.12),
        "normal",
        "normal",
    ),
    "pop": (
        replace(TOUCH, pick="nail", position=0.195, width_mm=0.9, attack_ms=0.24, noise=0.46),
        "slap",
        "normal",
    ),
    "harmonic": (replace(TOUCH, position=0.16), "harmonic", "harmonic"),
    "ghost": (replace(TOUCH, mute=1, noise=0.45, attack_ms=0.6), "palm-mute", "muted"),
}


@dataclass(frozen=True, slots=True)
class StoppedNote(Note):
    """Signal a left-hand stop to #88 while retaining the written duration."""

    stop: float = 1

    @property
    def gate(self):
        """Damp at the selected fraction of the beat length."""
        return self.duration * self.stop


@dataclass(frozen=True, slots=True)
class BassGesture(Gesture):
    """Keep the requested hand and control diagnostics alongside the shared gesture."""

    play: str = "fingerstyle"
    impact: float = 0
    blade: bool = False
    inactive: tuple[str, ...] = ()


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
    position=None,
    mute=None,
    finger=None,
    callus=None,
    nail=None,
    hardness=None,
    angle_deg=None,
    attack_ms=None,
    width_mm=None,
    noise=None,
    bend=None,
    vibrato_cents=0,
    vibrato_hz=None,
    delay_ms=None,
    offset_ms=0,
    slide_from=None,
    slide_ms=None,
    stop=None,
    release_ms=None,
    impact=None,
    original=False,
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
    if play == "harmonic" and fret is None:
        bounded("sounding midi", midi, 12, 127)
        midi -= 12
    if play not in STYLES:
        raise ValueError(f"choose play from {', '.join(STYLES)}")
    touch, technique, default = STYLES[play]
    inactive = []

    def warn(key, reason):
        inactive.append(f"{key}: {reason}")

    if play == "pick":
        for key, value in (("callus", callus), ("finger", finger), ("nail", nail)):
            if value is not None:
                warn(key, "pick uses hardness instead of finger controls")
    elif hardness is not None:
        warn("hardness", "only active for pick, use callus for fingers")
    if not original:
        if play == "pick":
            touch = replace(touch, width_mm=0.65, attack_ms=0.26)
        elif play == "fingerstyle":
            touch = replace(touch, width_mm=5.5, attack_ms=2.65)
    if impact is not None:
        bounded("impact", impact, 0, 1)
        if play not in ("slap", "pop"):
            warn("impact", "only active for slap and pop")
    elif not original:
        impact = 0.78
    if play not in ("slap", "pop"):
        impact = 0

    if link is not None:
        if link not in ("hammer", "pull", "legato") or play != "fingerstyle" or not voice:
            raise ValueError("use hammer, pull or legato with fingerstyle and a named voice")
        technique = link
    if articulation is None:
        articulation = default
    if play == "harmonic" and articulation != "harmonic":
        raise ValueError("leave articulation unset for an octave harmonic")
    if play != "harmonic" and articulation not in ("normal", "staccato", "muted"):
        raise ValueError("choose normal, staccato or muted articulation")
    if play == "ghost":
        velocity = max(0.001, velocity * 0.32)
        beats = min(beats, 0.095 / beat)
    if contact is not None and not isinstance(contact, dict):
        raise ValueError("use a contact table such as {pick='finger'}")
    edits = contact or {}
    if edits.keys() - {"position", "width_mm", "noise", "attack_ms", "angle_deg", "pick", "mute"}:
        raise ValueError("use pluck controls such as position, attack_ms or mute")
    raw = dict(angle_deg=angle_deg, attack_ms=attack_ms, width_mm=width_mm, noise=noise)
    curves = {}
    for key, v in (("position", position), ("mute", mute)):
        if isinstance(v, (list, tuple)):
            if not v or key in edits:
                raise ValueError(f"use one nonempty {key} curve or one constant")
            curves[key] = tuple(v)
        else:
            raw[key] = v
    raw = {k: v for k, v in raw.items() if v is not None}
    for key in sorted(raw.keys() & edits.keys()):
        warn(key, f"overridden by contact.{key}")
    if (
        play == "pick"
        and hardness is not None
        and {"width_mm", "noise", "attack_ms"} <= (raw | edits).keys()
    ):
        warn("hardness", "all derived pick parameters overridden")
    if (
        play != "pick"
        and callus is not None
        and {"width_mm", "noise", "attack_ms"} <= (raw | edits).keys()
    ):
        warn("callus", "all derived pad parameters overridden")
    touch = shape(
        touch, play, finger=finger, callus=callus, nail=nail, hardness=hardness, **(raw | edits)
    )
    if slide_ms is not None and slide_from is None:
        warn("slide_ms", "supply slide_from to enable a slide")
    if vibrato_hz is not None and not vibrato_cents:
        warn("vibrato_hz", "set vibrato_cents above zero")
    if delay_ms is not None and not vibrato_cents:
        warn("delay_ms", "set vibrato_cents above zero")
    slide_ms = 120 if slide_ms is None else slide_ms
    vibrato_hz = 5 if vibrato_hz is None else vibrato_hz
    delay_ms = 250 if delay_ms is None else delay_ms
    bounded("midi", midi, 0, 127)
    bounded("vibrato_cents", vibrato_cents, 0, 200)
    bounded("delay_ms", delay_ms, 0, 30000)
    bounded("offset_ms", offset_ms, -250, 250)
    bounded("slide_ms", slide_ms, 1, 30000)
    if at * beat + offset_ms / 1000 < 0:
        raise ValueError("delay the first note or reduce its negative offset_ms")
    if slide_from is not None:
        if play in ("pop", "slap", "ghost"):
            raise ValueError("use slide_from with fingerstyle, thumb, mute or pick")
        if link or bend is not None or play == "harmonic":
            raise ValueError("use slide_from without link, harmonic or bend")
        technique = "slide"
    if bend is not None:
        points("bend", bend, (-24, 24), 1)
        curves["pitch"] = tuple((f, midi + delta) for f, delta in bend)
    extra = {}
    if stop is not None:
        bounded("stop", stop, 0.05, 1)
        if articulation in ("staccato", "harmonic"):
            raise ValueError("choose stop without staccato or harmonic")
        extra["stop"] = stop
        articulation = "muted"
    note = (StoppedNote if extra else Note)(
        member,
        "electric-bass",
        at * beat,
        beats * beat,
        midi,
        velocity,
        voice,
        articulation=articulation,
        vibrato_rate=vibrato_hz,
        vibrato_depth=vibrato_cents / 100,
        vibrato_delay=delay_ms / 1000,
        microtiming=offset_ms / 1000,
        glide_from=slide_from,
        glide_seconds=slide_ms / 1000,
        **extra,
    )
    if vibrato_cents and (delay_ms >= note.gate * 1000 or not vibrato_hz):
        warn("vibrato_cents", "vibrato needs a positive rate and a delay shorter than the gate")
    if release_ms is not None:
        bounded("release_ms", release_ms, 1, 3000)
        if "mute" in curves:
            raise ValueError("choose release_ms or a mute curve")
        begin = max(0, 1 - release_ms / (1000 * note.gate))
        curves["mute"] = ((begin, touch.mute), (1, 1))
    return note, BassGesture(
        touch,
        technique,
        **curves,
        play=play,
        impact=impact or 0,
        blade=not original and play == "pick" and touch.pick in ("pick", "metal"),
        inactive=tuple(inactive),
    )


def phrase(
    notes,
    *,
    card=None,
    preset="hinge",
    tempo=100,
    seed=94,
    title="Fretted bass",
    member="Bass",
    tail=2,
    style=None,
    hand=None,
    cycle=None,
    touches=None,
    grid=None,
    knobs=None,
    sweep=None,
    response="refined",
    lock_gates=False,
):
    """Compile rows to a continuous dry take, keeping all defaults per player."""
    bounded("tempo", tempo, 20, 400)
    bounded("tail seconds", tail, 0.25, 30)
    beat = 60 / tempo
    if response not in ("refined", "original"):
        raise ValueError("choose response refined or original")
    if card is None:
        if preset not in RIGS:
            raise ValueError(f"choose preset from {', '.join(RIGS)}")
        card = RIGS[preset]
    try:
        build = read(card)
        build.pop("description", None)
        settings = build.pop("body", {})
        if "modes" in settings:
            settings["modes"] = tuple(Mode(*values) for values in settings["modes"])
        body = replace(BODY, **settings)
        player = build.pop("hand", {}) | (hand or {})
        panel = build.pop("knobs", {}) | (knobs or {})
        rig, pickups = _build(**build)
    except (TypeError, ValueError, AttributeError) as error:
        raise ValueError(f"{card}: {error}") from error
    if cycle is not None and (
        not isinstance(cycle, (list, tuple))
        or not cycle
        or any(not isinstance(n, str) or n not in (touches or {}) for n in cycle)
    ):
        raise ValueError("cycle needs a nonempty list of names from touches")
    sampled = attacks(grid or {}, beat)
    pairs = []
    moves = {}
    for i, row in enumerate(notes, 1):
        try:
            if cycle:
                row = {"touch": cycle[(i - 1) % len(cycle)]} | row
            row = resolve(row, player, touches or {}, sampled)
            changes = {k: row.pop(k) for k in KNOBS if k in row}
            change = style is not None and row.get("play") != "ghost"
            if lock_gates and (
                row.get("link") or "slide_from" in row or row.get("play") == "harmonic"
            ):
                change = False
            original = response == "original"
            if change and lock_gates:
                note, _ = _event(rig, beat, member, original=original, **row)
                # Keep the actual written Note including damping, release ramp and timing.
                row["play"] = style
                row.setdefault("articulation", note.articulation)
                _, gesture = _event(rig, beat, member, original=original, **row)
            else:
                if change:
                    row["play"] = style
                note, gesture = _event(rig, beat, member, original=original, **row)
            for k, v in changes.items():
                moves.setdefault(k, []).append((note.onset, v))
            pairs.append((note, gesture))
        except (TypeError, ValueError, AttributeError) as error:
            raise ValueError(f"note {i}: {error}") from error
    if not pairs:
        raise ValueError("supply at least one note")
    timed, gestures = zip(*pairs, strict=True)
    duration = max(n.onset + n.duration for n in timed) + tail
    score = PerformanceScore(title, duration, timed, tempo=tempo, seed=seed)
    controls = automation(panel, sweep or {}, moves, beat, pickups)
    return BassTake(score, member, rig, body, TOUCH, pickups, gestures, controls=controls)


def render(take, rate):
    """Return dry floating point samples without automatic gain or limiting."""
    stem = take.render(rate)
    if stem.shape != (round(rate * take.score.duration),) or not np.isfinite(stem).all():
        raise ValueError("invalid bass output, check setup and rate")
    return stem
