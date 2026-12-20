"""Read the pitches and spellings of a track doc's ABC heads (spec §9.4).

The validator in `notation.py` counts bars; this reader keeps what the score views need:
each note's MIDI pitch and the composer's own letter and accidental, after the key signature
and in-bar accidentals apply. It reads only the restricted ABC subset the spec allows and
skips what carries no pitch (decorations, chord symbols, grace notes).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from fractions import Fraction

from clangor_visualis_machina.scores.pitch import _FIFTH_ORDER, Spelled, parse_key

_NOTE = re.compile(r"(\^\^|\^|__|_|=)?([A-Ga-gz])([',]*)(\d*/*\d*)")
_SKIP = re.compile(r'"[^"]*"|![^!]*!|\{[^}]*\}|\[[KLMQV]:[^\]]*\]')


@dataclass(frozen=True, slots=True)
class HeadNote:
    """One pitched note of a head: its spelling and length in ``L:`` units."""

    spelled: Spelled
    length: Fraction


@dataclass(frozen=True, slots=True)
class Head:
    """One ABC head: title, key text and its notes in order (rests omitted)."""

    title: str
    key: str
    notes: tuple[HeadNote, ...]


def _signature(fifths: int) -> dict[str, int]:
    """Return the key signature's alteration per letter (sharps F C G…, flats B E A…)."""
    alters = dict.fromkeys("CDEFGAB", 0)
    for letter in _FIFTH_ORDER[: max(fifths, 0)]:
        alters[letter] += 1
    for letter in _FIFTH_ORDER[::-1][: max(-fifths, 0)]:
        alters[letter] -= 1
    return alters


def _length(text: str) -> Fraction:
    """Read an ABC length suffix (``2``, ``3/2``, ``/``, ``//``)."""
    if not text:
        return Fraction(1)
    if "/" not in text:
        return Fraction(int(text))
    head, _, tail = text.partition("/")
    numerator = int(head) if head else 1
    if tail.startswith("/") or not tail:
        slashes = text.count("/")
        return Fraction(numerator, 2**slashes)
    return Fraction(numerator, int(tail))


def read_head(text: str) -> Head:
    """Read one ``abc`` block.

    Raises:
        ValueError: The block has no ``K:`` line or its key is unknown.
    """
    title, key_text = "", ""
    body: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if len(stripped) > 1 and stripped[1] == ":" and stripped[0] in "XTMLQVK":
            if stripped[0] == "T":
                title = stripped[2:].strip()
            elif stripped[0] == "K":
                key_text = stripped[2:].strip()
            continue
        body.append(stripped)
    if not key_text:
        raise ValueError("ABC head has no K: line")
    signature = _signature(parse_key(key_text).fifths)
    notes: list[HeadNote] = []
    for line in body:
        for bar in re.split(r"\|+|\[\d|:\||\|:", _SKIP.sub(" ", line)):
            carried: dict[tuple[str, int], int] = {}
            for match in _NOTE.finditer(bar):
                accidental, letter, marks, length = match.groups()
                if letter == "z":
                    continue
                step = letter.upper()
                octave = 4 if letter.isupper() else 5
                octave += marks.count("'") - marks.count(",")
                if accidental:
                    alter = {"^^": 2, "^": 1, "__": -2, "_": -1, "=": 0}[accidental]
                    carried[(step, octave)] = alter
                else:
                    alter = carried.get((step, octave), signature[step])
                notes.append(HeadNote(Spelled(step, alter, octave), _length(length)))
    return Head(title, key_text, tuple(notes))
