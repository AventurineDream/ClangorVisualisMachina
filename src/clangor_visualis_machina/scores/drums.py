"""Drum pieces: General MIDI number, staff position, notehead, voice and tab row.

The archive names each kit hit (``kick``, ``china``) and gives its General MIDI number, so the
piece itself is source data. Where a piece sits on the five-line staff, its notehead and its
tab row are notation conventions chosen here; MusicXML carries them as ``display-step`` and
``display-octave`` plus an instrument whose ``midi-unpitched`` is the GM number + 1.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Piece:
    """One drum-kit piece.

    Attributes:
        key: Stable piece key used in score maps (the archive's hit name).
        gm: General MIDI percussion number (35-81).
        name: General MIDI name, used as the MusicXML instrument name.
        step: Staff display letter on a five-line percussion staff.
        octave: Staff display octave.
        notehead: MusicXML notehead (``normal``, ``x``, ``diamond``, ``circle-x``).
        voice: 1 for hands (stems up), 2 for feet (stems down).
        tab: Two-letter drum-tab row label.
        hit: Drum-tab glyph for an ordinary hit.
    """

    key: str
    gm: int
    name: str
    step: str
    octave: int
    notehead: str
    voice: int
    tab: str
    hit: str


PIECES: tuple[Piece, ...] = (
    Piece("crash", 49, "Crash Cymbal 1", "A", 5, "x", 1, "CC", "x"),
    Piece("china", 52, "Chinese Cymbal", "B", 5, "x", 1, "Ch", "x"),
    Piece("ride", 51, "Ride Cymbal 1", "F", 5, "x", 1, "Rd", "x"),
    Piece("ride-bell", 53, "Ride Bell", "F", 5, "diamond", 1, "RB", "x"),
    Piece("open-hat", 46, "Open Hi-Hat", "G", 5, "circle-x", 1, "HO", "o"),
    Piece("hat", 42, "Closed Hi-Hat", "G", 5, "x", 1, "HH", "x"),
    Piece("high-tom", 50, "High Tom", "E", 5, "normal", 1, "T1", "o"),
    Piece("mid-tom", 47, "Low-Mid Tom", "D", 5, "normal", 1, "T2", "o"),
    Piece("snare", 38, "Acoustic Snare", "C", 5, "normal", 1, "SD", "o"),
    Piece("side-stick", 37, "Side Stick", "C", 5, "x", 1, "SS", "x"),
    Piece("floor-tom", 43, "High Floor Tom", "A", 4, "normal", 1, "FT", "o"),
    Piece("kick", 36, "Bass Drum 1", "F", 4, "normal", 2, "BD", "o"),
    Piece("pedal-hat", 44, "Pedal Hi-Hat", "D", 4, "x", 2, "HF", "x"),
)
BY_KEY = {piece.key: piece for piece in PIECES}
# Archive hit names that mean a piece above under another name.
ALIASES = {"rim": "side-stick", "rimshot": "side-stick", "bass-drum": "kick", "closed-hat": "hat"}
BY_GM = {piece.gm: piece for piece in PIECES}
# Drum-tab and arrangement order, top row first.
TAB_ORDER = tuple(piece.key for piece in PIECES)


def piece_for(kind: str, gm: int) -> tuple[Piece | None, str]:
    """Find the piece for an archive hit name and GM number.

    Returns:
        ``(piece, status)``: ``source`` when the name and number agree, ``conflict`` when
        they name different pieces (the name wins), ``inferred`` when only the number is
        known, or ``(None, "missing")``.
    """
    by_name = BY_KEY.get(ALIASES.get(kind, kind))
    by_number = BY_GM.get(gm)
    if by_name is not None:
        return by_name, "source" if by_name.gm == gm else "conflict"
    if by_number is not None:
        return by_number, "inferred"
    return None, "missing"


def piece_for_display(step: str, octave: int, notehead: str = "") -> Piece | None:
    """Find a piece from its staff position (and notehead when two share a line)."""
    matches = [p for p in PIECES if p.step == step and p.octave == octave]
    if notehead:
        exact = [p for p in matches if p.notehead == notehead]
        if exact:
            return exact[0]
    return matches[0] if matches else None
