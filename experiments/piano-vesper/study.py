"""Vesper with Vincent · CVM #109. Offline modal piano, 48 kHz stereo."""

import itertools
import math
import tomllib
from pathlib import Path

import numpy as np

from clangor_visualis_machina.studio.grand.engine import RATE as RATE
from clangor_visualis_machina.studio.grand.engine import perform

ROOT = Path(__file__).resolve().parent


def read(path):
    """Read one UTF-8 score or instrument."""
    return tomllib.loads(Path(path).read_text(encoding="utf-8"))


def number(x, name, lo, hi):
    """Validate a finite real number without accepting booleans."""
    if type(x) not in (float, int) or not math.isfinite(x) or not lo <= x <= hi:
        raise ValueError(f"{name}: expected {lo} through {hi}")
    return float(x)


def prepare(params, score):
    """Validate score coordinates and compile independent key and pedal timelines."""
    keys = params.get("keys")
    if (
        not isinstance(keys, list)
        or not 1 <= len(keys) <= 24
        or any(type(k) is not int or not 33 <= k <= 88 for k in keys)
        or len(set(keys)) != len(keys)
    ):
        raise ValueError("keys: need 1 to 24 unique MIDI integers from 33 to 88")
    if type(params.get("seed")) is not int or params["seed"] < 0:
        raise ValueError("seed: non-negative integer required")
    for name, lo, hi in [
        ("spread", 0, 2),
        ("hardness", 0.5, 1.65),
        ("bridge", 0, 1),
        ("gain", 0.01, 2),
    ]:
        number(params.get(name), name, lo, hi)
    notes = score.get("notes")
    if not isinstance(notes, list) or not 1 <= len(notes) <= 256:
        raise ValueError("notes: need 1 to 256 strikes")
    events = []
    for j, note in enumerate(notes):
        where = f"notes[{j}]"
        if not isinstance(note, dict):
            raise ValueError(where + ": expected a table")
        midi = note.get("midi")
        if type(midi) is not int or midi not in keys:
            raise ValueError(where + ".midi: key is not strung")
        at = round(RATE * number(note.get("time"), where + ".time", 0, 60))
        dur = round(RATE * number(note.get("duration"), where + ".duration", 1 / RATE, 60))
        vel = number(note.get("velocity"), where + ".velocity", 0, 1)
        if not vel:
            raise ValueError(where + ".velocity: zero is not a strike")
        events.append((at, keys.index(midi), at + dur, vel))
    events.sort()
    for a, b in itertools.pairwise(events):
        if a[:2] == b[:2]:
            raise ValueError("notes: simultaneous re-strike on the same key")
    points = score.get("pedal", [])
    if not isinstance(points, list):
        raise ValueError("pedal: expected a list")
    curve = []
    for j, point in enumerate(points):
        where = f"pedal[{j}]"
        if not isinstance(point, list) or len(point) != 2:
            raise ValueError(where + ": expected [time, lift]")
        at = round(RATE * number(point[0], where + "[0]", 0, 80))
        lift = number(point[1], where + "[1]", 0, 1)
        if curve and at <= curve[-1][0]:
            raise ValueError(where + "[0]: time must advance by at least a sample")
        curve.append((at, lift))
    release = max(e[2] for e in events)
    tail = number(score.get("tail", 3), "tail", 0.1, 20)
    frames = release + round(tail * RATE)
    if curve and curve[-1][0] >= frames:
        raise ValueError(f"pedal[{len(curve) - 1}]: beyond tail")
    if curve:
        times, lifts = zip(*curve, strict=True)
        pedal = np.interp(np.arange(frames), times, lifts, left=0)
    else:
        pedal = np.zeros(frames)
    return events, pedal


def render(params, score, *, single=0):
    """Drive the packaged kernel with the original selected-key study setup."""
    events, pedal = prepare(params, score)
    if single and single not in params["keys"]:
        raise ValueError("single: key is not strung")
    return perform(params, events, pedal, single=single)
