"""Name each movement's key and the pitch classes that sound in it.

Play-along's key lock needs a set of pitch classes per movement. Most albums
declare a key per track ("D dorian", "E-flat Dorian", "G major / borrowed
minor"); `parse_key` reads those, and a compound key is the union of its modes.
Some archives store a root and mode as numbers, or only a root. When nothing is
declared, `estimate_key` reads the movement's own score: it finds the scale
collection holding the most note time, then the tonic its bass, fifths and
thirds lean on. A movement with no pitched score keeps its curated key, or none:
key lock is then unavailable and every note plays.

Pitch classes are integers 0 to 11 with C as 0. No I/O happens here.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from typing import Any

import numpy as np

# Interval sets in semitones above the tonic, keyed by the lowercase names
# that appear in track docs and archives.
MODES: dict[str, tuple[int, ...]] = {
    "major": (0, 2, 4, 5, 7, 9, 11),
    "dorian": (0, 2, 3, 5, 7, 9, 10),
    "phrygian": (0, 1, 3, 5, 7, 8, 10),
    "lydian": (0, 2, 4, 6, 7, 9, 11),
    "mixolydian": (0, 2, 4, 5, 7, 9, 10),
    "minor": (0, 2, 3, 5, 7, 8, 10),
    "locrian": (0, 1, 3, 5, 6, 8, 10),
    "harmonic minor": (0, 2, 3, 5, 7, 8, 11),
    "melodic minor": (0, 2, 3, 5, 7, 9, 11),
    "phrygian dominant": (0, 1, 4, 5, 7, 8, 10),
    "major pentatonic": (0, 2, 4, 7, 9),
    "minor pentatonic": (0, 3, 5, 7, 10),
    "blues": (0, 3, 5, 6, 7, 10),
}
_ALIASES = {
    "ionian": "major",
    "aeolian": "minor",
    "natural minor": "minor",
    "borrowed minor": "minor",
    "borrowed major": "major",
    "spanish phrygian": "phrygian dominant",
    "jazz minor": "melodic minor",
}
_LETTERS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
_TONIC = re.compile(
    r"^\s*([A-Ga-g])\s*(#|♯|b|♭|-?\s*flat|-?\s*sharp)?(?![a-z])\s*(.*)$", re.IGNORECASE
)
_SHARPS = ("C", "C♯", "D", "D♯", "E", "F", "F♯", "G", "G♯", "A", "A♯", "B")
_FLATS = ("C", "D♭", "D", "E♭", "E", "F", "G♭", "G", "A♭", "A", "B♭", "B")
# Semitones from a mode's tonic down to its parent major key, whose signature
# decides whether a black-key tonic is spelled sharp or flat.
_PARENT = {
    "major": 0,
    "dorian": 2,
    "phrygian": 4,
    "lydian": 5,
    "mixolydian": 7,
    "minor": 9,
    "locrian": 11,
    "harmonic minor": 9,
    "melodic minor": 9,
    "phrygian dominant": 4,
    "major pentatonic": 0,
    "minor pentatonic": 9,
    "blues": 9,
}
# Parent majors written with sharps; the rest (and F♯/G♭, written F♯) use flats.
_SHARP_PARENTS = frozenset({2, 4, 6, 7, 9, 11})
# Modes an estimate may choose, simplest first so ties keep the plainer name.
_ESTIMATED_MODES = (
    "major",
    "minor",
    "dorian",
    "mixolydian",
    "lydian",
    "phrygian",
    "harmonic minor",
    "phrygian dominant",
)
# Fraction of the pitched note time an estimate must place inside its scale
# before key lock trusts it. Below this the movement is too chromatic to lock.
# A stored root removes the tonic guess, so a looser fit is still meaningful.
_TRUST = 0.8
_ROOTED_TRUST = 0.7
# An out-of-scale pitch class holding at least this share of the note time is
# part of the band's vocabulary here (a jazz band's ♭7 in a major tune), not a
# passing note, so key lock keeps it playable.
_COLOR_SHARE = 0.07
# Reviewed keys, by archive and movement, for archives that declare none.
# Saturn Has a Dollar Store has no pitched score: its keys were read from the
# audio's chroma (harmonic-weighted pitch-class energy, checked against declared
# keys on other albums), and its fourth and sixth movements are too chromatic for
# any scale, so key lock stays off there. Every Path Leans Closer was published
# before Studio scores carried a key; its keys are copied from its track docs
# rather than re-releasing the album to add them.
CURATED: dict[str, tuple[str | None, ...]] = {
    "coupon-seance-saturn.html.gz": (
        "D major",
        "D mixolydian",
        "D dorian",
        None,
        "D dorian",
        None,
        "D mixolydian",
    ),
    "velvet-acacia-every-path-leans-closer.html.gz": (
        "Db major",
        "F minor",
        "Eb major",
        "A dorian",
        "G major",
        "Bb major",
    ),
}
# Score parts that carry no pitch, by name.
_UNPITCHED = re.compile(r"drum|perc|kit|kick|snare|hat|cymbal|noise|rain|air|click", re.I)


@dataclass(frozen=True, slots=True)
class MusicalKey:
    """A movement's key and the pitch classes key lock lets through.

    Attributes:
        tonic: Pitch class of the tonic, 0 (C) to 11 (B).
        mode: Mode name from `MODES`; compound keys join names with ``/``.
        pitch_classes: Pitch classes that belong to the key.
        label: Display name such as ``D dorian``.
        source: ``declared`` (written by the band), ``estimated`` (read from
            the score) or ``curated`` (a reviewed table for unscored audio).
        colors: Pitch classes outside the scale that the band itself leans on
            in this movement; key lock lets them through too.
    """

    tonic: int
    mode: str
    pitch_classes: frozenset[int]
    label: str
    source: str
    colors: frozenset[int] = frozenset()

    @property
    def allowed(self) -> frozenset[int]:
        """Pitch classes key lock lets through: the scale plus the band's colors."""
        return self.pitch_classes | self.colors

    def contains(self, midi: int) -> bool:
        """Return whether a MIDI note's pitch class is allowed by key lock."""
        return midi % 12 in self.allowed

    def nearest(self, midi: int) -> int:
        """Return the closest in-key MIDI note, preferring the one above on a tie."""
        if self.contains(midi):
            return midi
        for step in range(1, 7):
            if self.contains(midi + step):
                return midi + step
            if self.contains(midi - step):
                return midi - step
        return midi


def _pitch_class(letter: str, accidental: str | None) -> int:
    value = _LETTERS[letter.upper()]
    accidental = (accidental or "").lower().replace(" ", "").lstrip("-")
    if accidental in ("#", "♯", "sharp"):
        value += 1
    elif accidental in ("b", "♭", "flat"):
        value -= 1
    return value % 12


def _mode_name(text: str) -> str | None:
    words = re.sub(r"\(.*?\)", " ", text.lower())
    words = re.sub(r"\b(mode|key|scale|tonality|in)\b", " ", words)
    words = " ".join(re.sub(r"[^a-z ]", " ", words).split())
    if not words:
        return "major"
    words = _ALIASES.get(words, words)
    return words if words in MODES else None


def parse_key(text: str, *, source: str = "declared") -> MusicalKey | None:
    """Read a key name such as ``F# minor``, ``E-flat Dorian`` or ``G major / borrowed minor``.

    A part after ``/``, ``,`` or ``and`` without its own tonic shares the first
    part's tonic. Compound keys allow the union of their modes' pitch classes.

    Args:
        text: Key text from a track doc or archive.
        source: Provenance recorded on the result.

    Returns:
        The key, or None when the text names no tonic or an unknown mode.
    """
    parts = [part for part in re.split(r"/|,|\band\b|;", text) if part.strip()]
    if not parts:
        return None
    tonic: int | None = None
    spelled: str | None = None
    modes: list[str] = []
    classes: set[int] = set()
    for part in parts:
        match = _TONIC.match(part)
        if match:
            part_tonic = _pitch_class(match[1], match[2])
            mode = _mode_name(match[3])
        else:
            if tonic is None:
                return None
            part_tonic, mode = tonic, _mode_name(part)
        if mode is None:
            return None
        if tonic is None:
            tonic = part_tonic
            spelled = _written(match[1], match[2]) if match else None
        modes.append(mode if part_tonic == tonic else _label(part_tonic, mode))
        classes |= {(part_tonic + step) % 12 for step in MODES[mode]}
    assert tonic is not None
    mode_text = " / ".join(dict.fromkeys(modes))
    return MusicalKey(
        tonic, mode_text, frozenset(classes), _label(tonic, mode_text, spelled), source
    )


def _spell(tonic: int, mode: str) -> str:
    """Name a tonic the way its key signature writes it: C♯ minor, but D♭ major."""
    parent = (tonic - _PARENT.get(mode.split(" / ")[0], 0)) % 12
    return (_SHARPS if parent in _SHARP_PARENTS else _FLATS)[tonic]


def _label(tonic: int, mode: str, spelled: str | None = None) -> str:
    return f"{spelled or _spell(tonic, mode)} {mode}"


def _written(letter: str, accidental: str | None) -> str:
    """Keep a declared tonic's own spelling, with typographic accidentals."""
    accidental = (accidental or "").lower().replace(" ", "").lstrip("-")
    mark = {"#": "♯", "♯": "♯", "sharp": "♯", "b": "♭", "♭": "♭", "flat": "♭"}.get(accidental, "")
    return letter.upper() + mark


def key_from_classes(
    tonic: int, mode: str, pitch_classes: Iterable[int], *, source: str = "declared"
) -> MusicalKey:
    """Build a key from a stored root, mode name and allowed pitch classes.

    Args:
        tonic: Root as a pitch class or a MIDI note; only its pitch class counts.
        mode: Mode name; an unknown name is kept as display text.
        pitch_classes: Allowed pitch classes; empty means the mode's own set.
        source: Provenance recorded on the result.

    Returns:
        The key, whose pitch classes always include the tonic.
    """
    tonic %= 12
    name = _mode_name(mode) or mode.strip().lower() or "major"
    classes = {int(value) % 12 for value in pitch_classes}
    if not classes and name in MODES:
        classes = {(tonic + step) % 12 for step in MODES[name]}
    classes.add(tonic)
    return MusicalKey(tonic, name, frozenset(classes), _label(tonic, name), source)


def pitch_histogram(score: Any) -> tuple[np.ndarray, np.ndarray]:
    """Weigh each pitch class by note time and velocity across a movement's pitched parts.

    Args:
        score: A `viz.score.Score`; parts named like drums or noise are skipped.

    Returns:
        ``(all_parts, bass)`` 12-element histograms. ``bass`` counts only notes
        below MIDI 52, where a band's floor usually lives.
    """
    total = np.zeros(12)
    bass = np.zeros(12)
    for part, notes in score.notes.items():
        if not len(notes) or _UNPITCHED.search(part):
            continue
        kinds = getattr(score, "kinds", ())
        if kinds:
            unpitched = [i for i, kind in enumerate(kinds) if kind and _UNPITCHED.search(kind)]
            if unpitched:
                notes = notes[~np.isin(notes["kind"], unpitched)]
        midi = notes["midi"]
        pitched = (midi > 0) & (midi < 128) & np.isfinite(midi)
        notes = notes[pitched]
        if not len(notes):
            continue
        # Long notes define a key more than grace notes, but a held drone
        # should not drown a busy melody, so time is compressed.
        weight = np.sqrt(np.clip(notes["gate"], 0.05, 8.0)) * np.clip(notes["vel"], 0.05, 1.0)
        classes = np.round(notes["midi"]).astype(int) % 12
        np.add.at(total, classes, weight)
        low = notes["midi"] < 52
        np.add.at(bass, classes[low], weight[low])
    return total, bass


def estimate_key(score: Any, *, tonic: int | None = None) -> MusicalKey | None:
    """Estimate a movement's key from its score.

    The scale collection holding the most note time wins; among the modes that
    share it, the tonic is the degree the bass, the fifth above and the third
    support most. A known root (some archives store only one) fixes the tonic.

    Args:
        score: A `viz.score.Score`.
        tonic: Optional known root pitch class.

    Returns:
        An ``estimated`` key, or None when the score has too little pitched
        material or less than 80% of it fits any candidate scale.
    """
    total, bass = pitch_histogram(score)
    mass = float(total.sum())
    if mass <= 0 or np.count_nonzero(total) < 4:
        return None
    best: tuple[float, float, int, str] | None = None
    tonics = range(12) if tonic is None else (tonic % 12,)
    for root in tonics:
        for order, mode in enumerate(_ESTIMATED_MODES):
            classes = [(root + step) % 12 for step in MODES[mode]]
            fit = float(total[classes].sum()) / mass
            third = (root + (3 if 3 in MODES[mode] else 4)) % 12
            support = (
                total[root] * 1.0
                + total[(root + 7) % 12] * 0.6
                + total[third] * 0.4
                + bass[root] * 1.5
                + bass[(root + 7) % 12] * 0.3
            ) / mass
            # Fit decides the collection; support picks the tonic inside it; a
            # small cost per rarer mode keeps ties on the plainer name.
            candidate = (round(fit, 3), support - order * 0.004, root, mode)
            if best is None or candidate[:2] > best[:2]:
                best = candidate
    assert best is not None
    fit, _, root, mode = best
    if fit < (_TRUST if tonic is None else _ROOTED_TRUST):
        return None
    classes = frozenset((root + step) % 12 for step in MODES[mode])
    return MusicalKey(root, mode, classes, _label(root, mode), "estimated", _colors(total, classes))


def _colors(total: np.ndarray, classes: frozenset[int]) -> frozenset[int]:
    mass = float(total.sum())
    if mass <= 0:
        return frozenset()
    return frozenset(
        int(pc) for pc in range(12) if pc not in classes and total[pc] / mass >= _COLOR_SHARE
    )


def with_colors(key: MusicalKey, score: Any) -> MusicalKey:
    """Add the out-of-scale pitch classes a movement's score leans on to a declared key."""
    total, _ = pitch_histogram(score)
    colors = _colors(total, key.pitch_classes)
    return replace(key, colors=colors) if colors else key


def resolve_key(
    declared: Mapping[str, Any] | None, score: Any, *, curated: str | None = None
) -> MusicalKey | None:
    """Choose a movement's key from what its archive says, its score, or a curated name.

    Args:
        declared: The normalized payload's ``key`` entry: ``{"name": text}``,
            ``{"root": int, "mode": text, "pitch_classes": [...]}`` or
            ``{"root": int}``; None or empty when the archive declares nothing.
        score: The movement's `Score`, used when nothing usable is declared.
        curated: A reviewed key name for movements with no pitched score.

    Returns:
        The best available key, or None when key lock must stay off.
    """
    declared = declared or {}
    name = declared.get("name")
    if isinstance(name, str) and (key := parse_key(name)) is not None:
        return with_colors(key, score)
    root = declared.get("root")
    if isinstance(root, (int, float)) and not isinstance(root, bool):
        mode = declared.get("mode")
        classes = declared.get("pitch_classes") or ()
        if isinstance(mode, str) and mode.strip():
            return with_colors(key_from_classes(int(root), mode, classes), score)
        estimate = estimate_key(score, tonic=int(root) % 12)
        if estimate is not None:
            return estimate
    if curated and (key := parse_key(curated, source="curated")) is not None:
        return key
    return estimate_key(score)
