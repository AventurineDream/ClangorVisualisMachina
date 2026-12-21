"""Compile beat notation to the same member-owned events as longhand scores."""

from __future__ import annotations

import itertools
import math
import random
from dataclasses import dataclass

import numpy as np


def bounded(x, lo, hi):
    """TOML booleans must never count as MIDI keys or times."""
    return type(x) in (int, float) and lo <= x <= hi


class Clock:
    """Integrate a linear BPM ramp over beat positions, holding the last tempo."""

    def __init__(self, tempo, curve):
        if not bounded(tempo, 20, 400):
            raise ValueError("score tempo must be in [20, 400]")
        self.tempo = tempo
        self.points = [(0, tempo)]
        if not isinstance(curve, list) or len(curve) > 128:
            raise ValueError("tempo_curve expects up to 128 [beat, BPM] pairs")
        for pair in curve:
            if (
                not isinstance(pair, list)
                or len(pair) != 2
                or not bounded(pair[0], 0, 24000)
                or pair[0] <= self.points[-1][0]
                or not bounded(pair[1], 20, 400)
            ):
                raise ValueError("tempo_curve needs increasing positive beats and 20 to 400 BPM")
            self.points.append(tuple(pair))

    def at(self, beat):
        """Return elapsed seconds at this beat."""
        seconds = 0.0
        prev, base = self.points[0]
        for end, bpm in self.points[1:]:
            n = min(beat, end) - prev
            slope = (bpm - base) / (end - prev)
            seconds += 60 * math.log1p(n * slope / base) / slope if slope else n * 60 / base
            if beat <= end:
                return seconds
            prev, base = end, bpm
        return seconds + (beat - prev) * 60 / base

    def span(self, start, n):
        """Measure a gate including any tempo change it crosses."""
        if len(self.points) == 1:
            return n * 60 / self.tempo
        return self.at(start + n) - self.at(start)


def series(value, size, name):
    """Broadcast a scalar or require one setting per step."""
    if not isinstance(value, list):
        return [value] * size
    if len(value) != size:
        raise ValueError(f"{name} needs one value or one per step")
    return value


def timing(row, starts, seed):
    """Move attacks in milliseconds, keeping simultaneous chord tones together."""
    feel = series(row.pop("timing", 0), len(starts), "timing")
    jitter = row.pop("humanize", 0)
    if not bounded(jitter, 0, 50) or any(not bounded(x, -250, 250) for x in feel):
        raise ValueError("timing uses +/-250 ms and humanize uses 0 to 50 ms")
    rng = random.Random(seed)
    moved = [
        max(0, s + (v + rng.uniform(-jitter, jitter)) / 1000)
        for s, v in zip(starts, feel, strict=True)
    ]
    if any(a > b for a, b in itertools.pairwise(moved)):
        raise ValueError("timing would reverse the step order")
    return moved


def drums(rows, clock, resolve, seed):
    """One beat list can describe a whole kit lane, including individual articulations."""
    if not isinstance(rows, list):
        raise ValueError("expected [[drums]] tables")
    for i, raw in enumerate(rows, 1):
        try:
            if not isinstance(raw, dict):
                raise ValueError("expected a drum table")
            row = raw.copy()
            beat = row.pop("beat", 0)
            at = row.pop("at", [0])
            if (
                not bounded(beat, 0, 24000)
                or not isinstance(at, list)
                or not 1 <= len(at) <= 512
                or any(not bounded(x, 0, 24000) for x in at)
            ):
                raise ValueError("use 1 to 512 nonnegative beat offsets in at")
            starts = timing(row, [clock.at(beat + x) for x in at], seed + i)
            gates = series(row.pop("beats", 0.25), len(at), "beats")
            if "midi" not in row or set(row) - {
                "member",
                "preset",
                "instrument",
                "kit",
                "midi",
                "velocity",
                "articulation",
                "pedal_pressure",
                "openness",
                "stroke_rate",
                "pan",
            }:
                raise ValueError("provide midi and drum performance settings")
            keys = {k: series(v, len(at), k) for k, v in row.items()}
            for j, x in enumerate(at):
                if not bounded(gates[j], 0.0001, 24000):
                    raise ValueError("drum beats must be positive")
                note = resolve(
                    dict(
                        {k: v[j] for k, v in keys.items()},
                        time=starts[j],
                        duration=clock.span(beat + x, gates[j]),
                    )
                )
                if note.instrument != "drums":
                    raise ValueError("select a drum member")
                yield note
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"drum lane {i}: {exc}") from exc


@dataclass(frozen=True)
class Steps:
    """Discrete changes with a short edge to avoid clicks."""

    points: tuple

    def sample(self, x):
        """Smooth each change over four milliseconds."""
        times, levels = np.array(self.points).T
        i = np.maximum(0, np.searchsorted(times, x, side="right") - 1)
        prev = np.maximum(0, i - 1)
        u = np.clip((x - times[i]) / 0.004, 0, 1)
        return levels[prev] + (levels[i] - levels[prev]) * u * u * (3 - 2 * u)


def gestures_for(event, gestures, calls, clock, beat, length):
    """Share authored gestures across members without reading anyone else's patch."""
    name = event.pop("gesture", None)
    if name is not None and (not isinstance(name, str) or name not in gestures):
        raise ValueError(f"unknown gesture {name!r}")
    play = gestures.get(name, {}) | event.pop("play", {})
    grid = event.pop("grid", {})
    answer = event.pop("answer", {})
    if not isinstance(grid, dict) or not isinstance(answer, dict):
        raise ValueError("grid and answer need named controls")
    for key, ref in answer.items():
        if not isinstance(ref, str) or calls.get(ref) is None or key in play or key in grid:
            raise ValueError(f"answer.{key} needs a previous phrase id and control, once")
        value = calls[ref]
        if isinstance(value, Steps):
            grid[key] = [[pos * length, v] for pos, v in value.points]
        else:
            play[key] = value
    tag = event.pop("id", None)
    if tag is not None and (not isinstance(tag, str) or not tag.isidentifier() or tag in calls):
        raise ValueError("choose a unique phrase id")
    if tag:
        calls[tag] = None
    for key, pairs in grid.items():
        if key in play or not isinstance(pairs, list) or not 1 <= len(pairs) <= 128:
            raise ValueError(f"grid.{key} needs 1 to 128 [beat, value] pairs and no duplicate play")
        last = -1
        for i, pair in enumerate(pairs):
            if (
                not isinstance(pair, list)
                or len(pair) != 2
                or not bounded(pair[0], 0, length)
                or (last < 0 and pair[0] != 0)
                or pair[0] <= last
            ):
                raise ValueError(f"grid.{key} needs rising beats from zero and values in [0,1]")
            if not bounded(pair[1], 0, 1):
                raise ValueError(f"grid.{key}[{i}][1] received {pair[1]!r}, use a number in [0,1]")
            last = pair[0]
        play[key] = Steps(tuple((clock.span(beat, x), y) for x, y in pairs))
    if tag:
        for k, v in play.items():
            calls[f"{tag}.{k}"] = (
                Steps(tuple((x / length, y) for x, y in grid[k])) if k in grid else v
            )
    if play:
        event["play"] = play
