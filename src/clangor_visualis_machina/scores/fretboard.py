"""Guitar string and fret inference for parts whose source gives only sounding pitch.

No catalog source records which string a guitarist used, so every string and fret here is
inferred and the score map says so. The search keeps the hand in one region: dynamic
programming over onset groups chooses positions that minimize hand movement, string skips and
high frets, with open strings cheap. Chords take distinct strings.
"""

from __future__ import annotations

import itertools
from collections.abc import Sequence
from dataclasses import dataclass

# Standard tuning, string 1 (high E) to string 6 (low E), as sounding MIDI numbers.
STANDARD = (64, 59, 55, 50, 45, 40)
MAX_FRET = 22
# Most fingering combinations tried per onset group.
_COMBINATIONS = 96


@dataclass(frozen=True, slots=True)
class Fingering:
    """A string (1 = highest) and fret for one note."""

    string: int
    fret: int


def positions(midi: int, tuning: Sequence[int] = STANDARD) -> list[Fingering]:
    """Return every playable ``(string, fret)`` for a sounding pitch."""
    return [
        Fingering(index + 1, midi - open_pitch)
        for index, open_pitch in enumerate(tuning)
        if 0 <= midi - open_pitch <= MAX_FRET
    ]


def _shape_cost(shape: tuple[Fingering, ...]) -> float:
    """Cost of holding one chord shape: high frets and wide stretches."""
    fretted = [f.fret for f in shape if f.fret > 0]
    span = (max(fretted) - min(fretted)) if fretted else 0
    return 0.04 * sum(f.fret for f in shape) + (0.0 if span <= 4 else 2.0 * (span - 4))


def _centre(shape: tuple[Fingering, ...], previous: float) -> float:
    """Hand position of a shape; open strings leave the hand where it was."""
    fretted = [f.fret for f in shape if f.fret > 0]
    return sum(fretted) / len(fretted) if fretted else previous


def infer(
    groups: Sequence[Sequence[int]], tuning: Sequence[int] = STANDARD
) -> list[list[Fingering]]:
    """Choose a fingering for each onset group of sounding pitches.

    Args:
        groups: Pitches sounding together, in time order (one item per onset).
        tuning: Open-string pitches from string 1 down.

    Returns:
        One fingering per pitch, in each group's order. A pitch outside the instrument's
        range gets no fingering and is skipped (the caller reports it missing).
    """
    lattice: list[list[tuple[Fingering, ...]]] = []
    for group in groups:
        options = [positions(m, tuning) or [Fingering(0, -1)] for m in group]
        shapes = []
        for combo in itertools.islice(itertools.product(*options), _COMBINATIONS * 8):
            strings = [f.string for f in combo if f.string]
            if len(strings) != len(set(strings)):
                continue
            shapes.append(combo)
            if len(shapes) >= _COMBINATIONS:
                break
        lattice.append(shapes or [tuple(Fingering(0, -1) for _ in group)])
    # Viterbi over shapes: (cost, hand position, back-pointer) per candidate.
    costs: list[list[tuple[float, float, int]]] = []
    for step, shapes in enumerate(lattice):
        row: list[tuple[float, float, int]] = []
        for shape in shapes:
            base = _shape_cost(shape)
            if step == 0:
                centre = _centre(shape, 3.0)
                row.append((base + 0.05 * centre, centre, -1))
                continue
            best = (float("inf"), 0.0, -1)
            for index, (cost, hand, _) in enumerate(costs[-1]):
                centre = _centre(shape, hand)
                previous = lattice[step - 1][index]
                skip = abs(
                    min((f.string for f in shape if f.string), default=0)
                    - min((f.string for f in previous if f.string), default=0)
                )
                total = cost + base + abs(centre - hand) + 0.25 * skip
                if total < best[0]:
                    best = (total, centre, index)
            row.append(best)
        costs.append(row)
    choice = min(range(len(costs[-1])), key=lambda i: costs[-1][i][0]) if costs else 0
    picked: list[tuple[Fingering, ...]] = []
    for step in range(len(lattice) - 1, -1, -1):
        picked.append(lattice[step][choice])
        choice = costs[step][choice][2]
    picked.reverse()
    return [list(shape) for shape in picked]
