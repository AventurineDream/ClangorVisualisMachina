"""Bass hand positions and normalized gestures, translated to #88 pluck contacts."""

from dataclasses import replace

import numpy as np

from clangor_visualis_machina.studio.strings.setup import bounded

# Pad width in mm, nominal release time in ms, rake angle in degrees.
FINGERS = {
    "index": (2.0, 1.7, 12),
    "middle": (2.8, 1.5, -10),
    "ring": (1.7, 1.85, 24),
    "thumb": (7.5, 2.6, 38),
}
# Lower and upper bounds for attack controls, also used by the beat grid.
ATTACK = {
    "impact": (0, 1),
    "callus": (0, 1),
    "nail": (0, 1),
    "hardness": (0, 1),
    "angle_deg": (-85, 85),
    "width_mm": (0.2, 15),
    "attack_ms": (0.1, 5),
    "noise": (0, 1),
    "position": (0.035, 0.95),
    "mute": (0, 1),
    "vibrato_cents": (0, 200),
    "vibrato_hz": (0, 30),
    "delay_ms": (0, 30000),
    "stop": (0.05, 1),
    "release_ms": (1, 3000),
    "offset_ms": (-250, 250),
    "velocity": (0.001, 1),
}


def points(key, values, limits, end):
    """Validate ordered pairs before interpolation, including unsampled points."""
    if (
        not isinstance(values, (list, tuple))
        or not values
        or any(not isinstance(p, (list, tuple)) or len(p) != 2 for p in values)
    ):
        raise ValueError(f"{key} needs [[time,value], ...]")
    previous = -1
    for t, value in values:
        bounded(f"{key} time", t, 0, end)
        if t <= previous:
            raise ValueError(f"{key} times must increase strictly")
        bounded(key, value, *limits)
        previous = t
    return values


def attacks(grid, beat):
    """Interpolate player controls in beats, sampled at each written onset."""
    result = {}
    for key, path in grid.items():
        if key not in ATTACK:
            raise ValueError(f"unknown grid control {key}, choose from {', '.join(ATTACK)}")
        points(key, path, ATTACK[key], 3600 / beat)
        result[key] = tuple(zip(*path, strict=True))
    return result


def resolve(row, hand, touches, grid):
    """Resolve card and score defaults, timed controls, named touch, then row edits."""
    if "at" not in row:
        raise ValueError("give at in beats")
    values = dict(hand)
    for key, path in grid.items():
        values[key] = float(np.interp(row["at"], *path))
    row = dict(row)
    if "touch" in row:
        name = row.pop("touch")
        if name not in touches:
            raise ValueError(f"unknown touch {name}, define [touches.{name}]")
        values.update(touches[name])
    return values | row


def shape(base, play, *, finger=None, callus=None, nail=None, hardness=None, **edits):
    """Approximate a harder pad as a narrower, faster release with more scrape."""
    for key, value in (("callus", callus), ("nail", nail), ("hardness", hardness)):
        if value is not None:
            bounded(key, value, 0, 1)
    if finger is not None and finger not in FINGERS:
        raise ValueError(f"choose finger from {', '.join(FINGERS)}")
    if play == "pick":
        if hardness is not None:
            base = replace(
                base,
                width_mm=5.5 - 5 * hardness,
                attack_ms=2.4 - 2.2 * hardness,
                noise=0.07 + 0.53 * hardness,
            )
    elif finger is not None or callus is not None or nail is not None:
        width, ms, angle = FINGERS[finger or ("thumb" if play == "thumb" else "index")]
        pad = 0.5 if callus is None else callus
        edge = nail or 0
        if play in ("slap", "pop", "ghost"):
            ms = base.attack_ms
        base = replace(
            base,
            pick="nail" if edge >= 0.5 else base.pick,
            width_mm=max(0.2, width * (1.7 - 1.4 * pad) * (1 - 0.78 * edge)),
            attack_ms=max(0.1, ms * (1.6 - 1.2 * pad) * (1 - 0.76 * edge)),
            noise=min(1, base.noise * (0.4 + 1.2 * pad) + 0.34 * edge),
            angle_deg=angle if finger else base.angle_deg,
        )
    return replace(base, **edits)
