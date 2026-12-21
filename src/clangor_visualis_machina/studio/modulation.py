"""Bounded, additive modulation routes shared by Studio patches and auditions."""

from __future__ import annotations

import numpy as np

from . import modal, spectral, texture
from .performance import check_play, values, velocity_path
from .shaping import DRIVES, draw

SOURCES = ("curve", "loop", "lfo", "lfo2", "env", "amp", "velocity", "pressure", "bite", "progress")
TARGETS = (
    *DRIVES,
    *texture.TARGETS,
    *modal.TARGETS,
    *spectral.TARGETS,
    "position",
    "position_b",
    "blend",
    "warp",
    "fm",
    "fold",
    "width",
    "pan",
    "cutoff",
    "level",
    "pitch",
    "vowel",
    "formant",
)


def routes(items: list, *, targets=None, sources=SOURCES) -> list[tuple[str, str, float]]:
    """Parse plain source, destination and signed depth triples."""
    if not isinstance(items, list) or len(items) > 16:
        raise ValueError("synth.routes expects a list of up to 16 routes")
    result = []
    allowed = (*TARGETS, *texture.PARTIALS) if targets is None else targets
    for item in items:
        if not isinstance(item, str) or len(item.split()) != 3:
            raise ValueError("expected a route such as 'lfo2 cutoff 2'")
        source, target, depth = item.split()
        if source not in sources or target not in allowed:
            raise ValueError(
                f"unknown route {item!r}, use {', '.join(sources)} to {', '.join(allowed)}"
            )
        amount = float(depth)
        bound = {"cutoff": 6, "pitch": 24, "grain_pitch": 24, "shift_hz": 1800}.get(target, 1)
        if not -bound <= amount <= bound:
            raise ValueError(f"route depth for {target} must be in [-{bound}, {bound}]")
        result.append((source, target, amount))
    return result


def bindings(p, *, targets=None):
    """Validate public names and reuse the normal route limits for every mapping."""
    result = {}
    if "macros" not in p:
        return result
    knobs = p["macros"]
    if not isinstance(knobs, dict) or not 1 <= len(knobs) <= 8:
        raise ValueError("synth.macros needs 1 to 8 named mappings")
    check_play(dict.fromkeys(knobs, 0))
    for name, items in knobs.items():
        if not isinstance(items, list) or not items or not all(isinstance(s, str) for s in items):
            raise ValueError(f"macro {name} needs a list like ['cutoff 2', 'fm .3']")
        result[name] = [
            (target, delta)
            for _, target, delta in routes(["amp " + s for s in items], targets=targets)
        ]
    return result


def active_targets(note):
    """Include only macros requested by this performance in render planning."""
    p = note.synth or {}
    assigned = bindings(p)
    return {k for name in note.play or {} for k, _ in assigned.get(name, ())}


def matrix(note, p, t, progress, amp, bite, lfo, tempo):
    """Sum routes before clamping at the destination. LFO 2 follows score tempo."""
    result = {}
    if note.play:
        assigned = bindings(p)
        for name, value in values(note, t):
            for target, depth in assigned.get(name, ()):
                result[target] = result.get(target, 0) + value * depth
    if not p.get("routes"):
        return result
    cycles = t * tempo / (60 * p.get("beats", 2))
    shape = p.get("shape", "sine")
    if shape == "triangle":
        slow = 1 - 4 * np.abs(cycles % 1 - 0.5)
    elif shape == "ramp":
        slow = 2 * (cycles % 1) - 1
    else:
        slow = np.sin(2 * np.pi * cycles)
    rise = p.get("rise", 0.04)
    env = np.minimum(t / rise, 1) * np.exp(-4 * np.maximum(t - rise, 0) / p.get("fall", 0.65))
    inputs = dict(
        lfo=lfo,
        lfo2=slow,
        env=env,
        amp=amp,
        velocity=velocity_path(note, t),
        pressure=note.pressure,
        bite=bite,
        progress=progress,
    )
    if "curve" in p:
        inputs["curve"] = draw(p["curve"], progress)
    if "loop" in p:
        inputs["loop"] = draw(p["loop"], cycles, repeat=True)
    for source, target, amount in routes(p["routes"]):
        result[target] = result.get(target, 0) + inputs[source] * amount
    return result
