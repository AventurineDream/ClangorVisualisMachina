"""Pitch rules: key signatures, spelling, note names and instrument transpositions.

Sounding pitch (MIDI) is what the audio plays and is authoritative. Written pitch is what a
player reads: for a transposing instrument it is the sounding pitch plus a fixed interval
(a tenor saxophone reads a major ninth above sounding). Spelling picks a letter and accidental
for a MIDI number in a key. The artist's own spelling wins where the track doc's ABC heads
supply it (`abc.py`); otherwise `spell` places the note on the line of fifths near the key.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# Position of each natural on the line of fifths (C = 0, G = 1, F = -1).
_STEP_FIFTH = {"F": -1, "C": 0, "G": 1, "D": 2, "A": 3, "E": 4, "B": 5}
_FIFTH_ORDER = "FCGDAEB"
_STEP_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
# Key-signature offset of each mode from the major key on the same tonic.
MODE_OFFSETS = {
    "major": 0,
    "ionian": 0,
    "dorian": -2,
    "phrygian": -4,
    "lydian": 1,
    "mixolydian": -1,
    "minor": -3,
    "aeolian": -3,
    "locrian": -5,
}
_MODE_ALIASES = {
    "": "major",
    "maj": "major",
    "m": "minor",
    "min": "minor",
    "dor": "dorian",
    "phr": "phrygian",
    "lyd": "lydian",
    "mix": "mixolydian",
    "aeo": "aeolian",
    "loc": "locrian",
    "ion": "ionian",
}
_KEY = re.compile(r"^\s*([A-Ga-g])([#b♯♭]?)\s*(.*?)\s*$")


@dataclass(frozen=True, slots=True)
class Spelled:
    """A spelled pitch: letter, alteration in semitones, and scientific octave."""

    step: str
    alter: int
    octave: int

    @property
    def midi(self) -> int:
        """MIDI number of this spelling (C4 = 60)."""
        return (self.octave + 1) * 12 + _STEP_PC[self.step] + self.alter

    def name(self, *, octave: bool = True, ascii_only: bool = False) -> str:
        """Return a readable name such as ``E♭4`` (``Eb4`` when `ascii_only`)."""
        flat, sharp = ("b", "#") if ascii_only else ("♭", "♯")
        accidental = flat * -self.alter if self.alter < 0 else sharp * self.alter
        return f"{self.step}{accidental}{self.octave if octave else ''}"


@dataclass(frozen=True, slots=True)
class Key:
    """A key: tonic spelling, mode name and signature (flats negative)."""

    tonic: str
    mode: str
    fifths: int

    @property
    def text(self) -> str:
        """The key as the track doc writes it (``Eb phrygian``)."""
        return f"{self.tonic} {self.mode}"


def parse_key(text: str) -> Key:
    """Read a track doc key such as ``Eb phrygian``, ``F# minor`` or ``Bb``.

    Raises:
        ValueError: The tonic or mode is not recognized.
    """
    match = _KEY.match(text)
    if match is None:
        raise ValueError(f"{text!r} is not a key like 'Eb phrygian'")
    letter, accidental, mode_text = match.groups()
    mode = mode_text.lower()
    mode = _MODE_ALIASES.get(mode, mode)
    if mode not in MODE_OFFSETS:
        raise ValueError(f"unknown mode {mode_text!r} in key {text!r}")
    alter = {"#": 1, "♯": 1, "b": -1, "♭": -1}.get(accidental, 0)
    step = letter.upper()
    fifths = _STEP_FIFTH[step] + 7 * alter + MODE_OFFSETS[mode]
    tonic = step + {1: "#", -1: "b"}.get(alter, "")
    return Key(tonic, mode, fifths)


def _from_fifth(position: int) -> tuple[str, int]:
    """Return ``(letter, alter)`` for a line-of-fifths position."""
    index = (position + 1) % 7
    return _FIFTH_ORDER[index], (position + 1) // 7


def spell(midi: int, fifths: int) -> Spelled:
    """Spell `midi` in a key whose signature is `fifths` (flats negative).

    Notes in the key take the key's letters. Other notes take the single-accidental
    spelling nearest the key's centre on the line of fifths, so a chromatic note leans
    the way the key does (flats in flat keys).
    """
    pc = midi % 12
    candidates = [f for f in range(-15, 20) if (7 * f) % 12 == pc]
    diatonic = [f for f in candidates if fifths - 1 <= f <= fifths + 5]
    if diatonic:
        position = diatonic[0]
    else:
        single = [f for f in candidates if -7 <= f <= 12]
        position = min(single, key=lambda f: (abs(f - (fifths + 2)), f))
    step, alter = _from_fifth(position)
    natural = midi - alter
    return Spelled(step, alter, natural // 12 - 1)


def note_name(midi: int, fifths: int, *, octave: bool = True, ascii_only: bool = False) -> str:
    """Spell and name `midi` in one call (``E♭4``)."""
    return spell(midi, fifths).name(octave=octave, ascii_only=ascii_only)


@dataclass(frozen=True, slots=True)
class Profile:
    """How one credited instrument is notated.

    Attributes:
        kind: ``pitched``, ``fretted``, ``percussion`` or ``production``.
        short: Abbreviation for narrow labels.
        written_offset: Semitones from sounding to written pitch.
        fifths_shift: Key-signature change from concert to written key.
        clef: ``(sign, line, octave change)``; sign ``percussion`` for unpitched staves.
        diatonic: MusicXML transpose diatonic steps (written to sounding).
        chromatic: MusicXML transpose semitones within the octave (written to sounding).
        octave_change: MusicXML transpose octaves (written to sounding).
        program: General MIDI program (0-based) for exchange files.
        studio: Studio instrument name for composition import.
        transposition: Plain-language reading note shown in the Parts tab.
    """

    kind: str
    short: str
    written_offset: int = 0
    fifths_shift: int = 0
    clef: tuple[str, int, int] = ("G", 2, 0)
    diatonic: int = 0
    chromatic: int = 0
    octave_change: int = 0
    program: int = 0
    studio: str = ""
    transposition: str = "written at sounding pitch"


# Notation conventions per credited part name (band cards spell them).
# These are conventions, not the artist's statement, and the map marks them so.
PROFILES: dict[str, Profile] = {
    "fuzz guitar": Profile(
        "fretted",
        "Gtr",
        12,
        0,
        ("G", 2, -1),
        0,
        0,
        -1,
        30,
        "fuzz-guitar",
        "guitar convention: written an octave above sounding (treble 8vb clef)",
    ),
    "acoustic drum kit": Profile(
        "percussion", "Dr", clef=("percussion", 2, 0), studio="drums", transposition="unpitched"
    ),
    "centered sub-bass": Profile(
        "pitched",
        "Sub",
        clef=("F", 4, 0),
        program=38,
        studio="sub-bass",
        transposition="synth sub-bass: written at sounding pitch in bass clef",
    ),
    "harp": Profile("pitched", "Hp", program=46, studio="harp"),
    "tenor saxophone": Profile(
        "pitched",
        "Ten",
        14,
        2,
        ("G", 2, 0),
        -1,
        -2,
        -1,
        66,
        "tenor-sax",
        "tenor saxophone in B♭: written a major ninth above sounding",
    ),
    "baritone saxophone": Profile(
        "pitched",
        "Bari",
        21,
        3,
        ("G", 2, 0),
        -5,
        -9,
        -1,
        67,
        "baritone-sax",
        "baritone saxophone in E♭: written an octave and a major sixth above sounding",
    ),
    "rain": Profile(
        "production",
        "Rain",
        clef=("percussion", 2, 0),
        program=122,
        studio="rain",
        transposition="production layer: unpitched noise on one line",
    ),
}


def profile_for(instrument: str) -> Profile | None:
    """Return the notation profile for a credited instrument name, or None if unknown."""
    return PROFILES.get(instrument.strip().lower())
