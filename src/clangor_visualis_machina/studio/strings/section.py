"""Perform one line on independent instruments with a shared musical clock."""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

from .setup import bounded


@dataclass(frozen=True, slots=True)
class Section:
    """An optional stereo desk. Omit pizzicato to follow the written strokes."""

    players: int = 4
    pizzicato: int | None = None
    width: float = 0.78
    timing_ms: float = 16
    tuning_cents: float = 6
    variation: float = 0.7

    def __post_init__(self):
        if type(self.players) is not int or not 1 <= self.players <= 16:
            raise ValueError("section players must be an integer from 1 to 16")
        if self.pizzicato is not None and (
            type(self.pizzicato) is not int or not 0 <= self.pizzicato <= self.players
        ):
            raise ValueError("section pizzicato must be a player count from zero to players")
        bounded("section width", self.width, 0, 1)
        bounded("section timing_ms", self.timing_ms, 0, 60)
        bounded("section tuning_cents", self.tuning_cents, 0, 25)
        bounded("section variation", self.variation, 0, 1)


def _seat(take, index, cents):
    """Vary construction and stroke, preserving all authored fingerings and curves."""
    from .performance import change_stroke

    group = take.section
    seed = [take.score.seed, *take.member.encode(), index]
    rng = np.random.default_rng(seed)
    variation = group.variation
    scale = 1 + variation * rng.uniform(-0.035, 0.035)
    modes = tuple(
        replace(
            m,
            hz=min(7000, max(20, m.hz * scale)),
            q=min(150, max(0.5, m.q * (1 + variation * rng.uniform(-0.14, 0.14)))),
        )
        for m in take.body.modes
    )
    gestures = []
    point = rng.uniform(-0.022, 0.022) * variation
    for g in take.gestures:
        if group.pizzicato is not None:
            g = change_stroke(g, take.contact, index < group.pizzicato)
        touch = g.contact or take.contact
        attack = touch.attack_ms
        if attack is not None:
            limit = 5 if touch.gesture == "pluck" else 300
            attack = max(0.1, min(limit, attack * (1 + variation * rng.uniform(-0.3, 0.3))))
        touch = replace(
            touch, position=max(0.035, min(0.95, touch.position + point)), attack_ms=attack
        )
        gestures.append(replace(g, contact=touch))
    notes = []
    rate = 1 + variation * rng.uniform(-0.12, 0.12)
    for n in take.score.notes:
        if n.member == take.member:
            n = replace(
                n,
                velocity=max(
                    0.001, min(1, n.velocity * (1 + variation * rng.uniform(-0.12, 0.12)))
                ),
                vibrato_rate=min(20, n.vibrato_rate * rate),
                vibrato_delay=min(30, n.vibrato_delay * (1 + variation * rng.uniform(-0.32, 0.32))),
            )
        notes.append(n)
    draw = int(rng.integers(2**32)) if variation else take.score.seed
    return replace(
        take,
        section=None,
        body=replace(take.body, modes=modes),
        setup=replace(
            take.setup, tuning_cents=max(-100, min(100, take.setup.tuning_cents + float(cents)))
        ),
        score=replace(take.score, seed=draw, notes=tuple(notes)),
        gestures=tuple(gestures),
    )


def humanize(events, rate, frames, timing_ms, seed):
    """Warp shared sample boundaries monotonically so chords and slurs stay together."""
    if not timing_ms:
        return events
    rng = np.random.default_rng(seed)
    times = sorted({t for e in events for t in (e.start, e.stop)})
    limit = rate * timing_ms / 1000
    bias = rng.uniform(-0.55, 0.55)
    mapping = {}
    for i, t in enumerate(times):
        left = t - times[i - 1] if i else t
        right = times[i + 1] - t if i + 1 < len(times) else frames - t
        delta = limit * (bias + rng.uniform(-0.45, 0.45))
        mapping[t] = t + round(max(-0.33 * left, min(0.33 * right, delta)))
    return [replace(e, start=mapping[e.start], stop=mapping[e.stop]) for e in events]


def ensemble(take, rate):
    """Sum independent mono solves with constant-power seating and a fixed gain law."""
    from .engine import render

    group = take.section
    count = group.players
    seats = np.linspace(-1, 1, count) if count > 1 else np.zeros(1)
    rng = np.random.default_rng([take.score.seed, *take.member.encode(), 7301])
    pitches = rng.permutation(seats) * group.tuning_cents
    # Alternate sides when splitting the desk between pizzicato and arco.
    order = sorted(range(count), key=lambda i: abs(seats[i]))
    result = None
    for index, seat in enumerate(order):
        player = _seat(take, index, pitches[index])
        stem = render(player, rate, timing_ms=group.timing_ms, chair=index)
        angle = math.pi / 4 * (1 + group.width * seats[seat])
        if result is None:
            result = np.zeros((len(stem), 2))
        result[:, 0] += stem * math.cos(angle)
        result[:, 1] += stem * math.sin(angle)
    return result / math.sqrt(count)
