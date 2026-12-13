"""Map computer keys to play-along notes and expression controls.

The home row plays the naturals C D E F G A B C on ``a s d f j k l ;``; the row
above plays the five sharps C♯ D♯ F♯ G♯ A♯ on ``w e i o p``, in that order. ``g``
and ``h`` stay silent so the hands rest apart on the two groups of keys, as they
do on a piano's two groups of black keys. Shift (an uppercase letter, or ``:``)
plays the same note with an accent.

Numbers choose an instrument and the punctuation on the right of the keyboard
shapes the sound. Control keys accept their shifted forms too (``<`` for ``,``),
so a held Shift never turns a control into nothing. Everything here is a pure
lookup: no state, no terminal I/O.
"""

from __future__ import annotations

from dataclasses import dataclass

# Semitones above the play-along octave's C, in the order printed on the HUD strip.
NOTE_KEYS: tuple[tuple[str, int], ...] = (
    ("a", 0),
    ("w", 1),
    ("s", 2),
    ("e", 3),
    ("d", 4),
    ("f", 5),
    ("i", 6),
    ("j", 7),
    ("o", 8),
    ("k", 9),
    ("p", 10),
    ("l", 11),
    (";", 12),
)
_SEMITONES = dict(NOTE_KEYS)
# What Shift makes of each note key on a US layout; the kitty protocol reports
# Shift explicitly, but legacy terminals only send the shifted character.
_SHIFTED = {key.upper(): key for key, _ in NOTE_KEYS if key.isalpha()} | {":": ";"}
NAMES = ("C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B")
ASCII_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")

# Controls, each with the shifted character a held Shift produces on a US layout.
CONTROLS: dict[str, str] = {
    ",": "octave_down",
    "<": "octave_down",
    ".": "octave_up",
    ">": "octave_up",
    "-": "softer",
    "_": "softer",
    "=": "louder",
    "+": "louder",
    "[": "darker",
    "{": "darker",
    "]": "brighter",
    "}": "brighter",
    "'": "sustain",
    '"': "sustain",
    "/": "vibrato",
    "\\": "space",
    "|": "space",
    "?": "help",
    "0": "key_lock",
    ")": "key_lock",
    "backspace": "silence",
    "up": "bend_up",
    "down": "bend_down",
}
INSTRUMENT_KEYS = ("1", "2", "3", "4", "5")
# Shift+1..5 on a US layout; with legacy input these are all a held Shift can send.
_SHIFTED_DIGITS = {"!": "1", "@": "2", "#": "3", "$": "4", "%": "5"}


@dataclass(frozen=True, slots=True)
class NoteKey:
    """A key that plays a note.

    Attributes:
        key: The unshifted key, such as ``a`` or ``;``; releases match on it.
        semitone: Semitones above the play-along octave's C, 0 to 12.
        accent: Shift was held, so the note sounds stronger and brighter.
    """

    key: str
    semitone: int
    accent: bool


def note_for(key: str, *, shift: bool = False) -> NoteKey | None:
    """Return the note a key plays, or None when it is not a note key.

    Args:
        key: Decoded key text: a single character or a named key.
        shift: Shift reported separately, as the kitty keyboard protocol does.

    Returns:
        The unshifted key, its semitone, and whether to accent it.
    """
    if key in _SEMITONES:
        return NoteKey(key, _SEMITONES[key], shift)
    base = _SHIFTED.get(key)
    if base is not None:
        return NoteKey(base, _SEMITONES[base], True)
    return None


def instrument_for(key: str) -> int | None:
    """Return the zero-based instrument slot a number key selects, or None."""
    key = _SHIFTED_DIGITS.get(key, key)
    return INSTRUMENT_KEYS.index(key) if key in INSTRUMENT_KEYS else None


def control_for(key: str) -> str | None:
    """Return the expression control a key changes, or None."""
    return CONTROLS.get(key)


def note_name(midi: int, *, ascii_only: bool = False) -> str:
    """Name a MIDI note with its octave, such as ``C4`` for 60 or ``F♯3`` for 54."""
    names = ASCII_NAMES if ascii_only else NAMES
    return f"{names[midi % 12]}{midi // 12 - 1}"
