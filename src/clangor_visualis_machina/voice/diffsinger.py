"""Export a sung part as a DiffSinger ``.ds`` file, so a score can drive a neural voice later.

A ``.ds`` file is a JSON list of segments. Each segment has a start ``offset`` and space-separated
``ph_seq`` (phonemes), ``ph_dur`` (seconds), ``ph_num`` (phonemes per word), ``note_seq`` (pitches
or ``rest``), ``note_dur``, ``note_slur``, and an ``f0_seq`` sampled every ``f0_timestep`` seconds.
DiffSinger starts each word on its vowel, so a syllable's onset consonants belong to the word
before it, and silence is ``SP``. Durations here come from the score; consonants take typical
lengths and vowels the rest. ``cvm voice ds`` writes one segment per phrase.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from ..studio.score import Note
from .audio import pitch_name
from .phonemes import Inventory, consonant_seconds, parse_syllable
from .sing import LEGATO_GAP, pitch_curve

F0_STEP = 0.005
PHRASE_GAP = 0.5
"""A rest longer than this starts a new segment."""
JOIN_GAP = LEGATO_GAP
"""A gap shorter than this between notes is sung through, without an ``SP``, as Studio sings it."""
LEAD = 0.15


@dataclass
class _Word:
    phonemes: list[str]
    durations: list[float]
    note: str
    seconds: float


def _fit(consonants: Sequence[str], room: float) -> list[float]:
    """Typical consonant lengths, scaled down to fit in ``room`` seconds."""
    lengths = [consonant_seconds(c) for c in consonants]
    total = sum(lengths)
    return [length * min(1.0, room / total) for length in lengths] if total else []


def _word(head: str, consonants: Sequence[str], trailing: Sequence[str], seconds: float, note: str):
    """A word: its head (vowel or SP), its own coda, then the next syllable's onset."""
    tail = [*consonants, *trailing]
    lengths = _fit(tail, 0.6 * seconds if head != "SP" else 0.8 * seconds)
    return _Word([head, *tail], [seconds - sum(lengths), *lengths], note, seconds)


def phrases(notes: Sequence[Note]) -> list[list[Note]]:
    """Split a sung part into phrases at rests longer than ``PHRASE_GAP``."""
    groups: list[list[Note]] = []
    for note in sorted(notes, key=lambda item: item.onset):
        if groups and note.onset - (groups[-1][-1].onset + groups[-1][-1].gate) <= PHRASE_GAP:
            groups[-1].append(note)
        else:
            groups.append([note])
    return groups


def segment(notes: Sequence[Note], inventory: Inventory, prefix: str = "") -> dict:
    """One ``.ds`` segment for a phrase of sung notes."""
    syllables = [parse_syllable(note.lyric, inventory) for note in notes]
    first = notes[0]
    lead = max(LEAD, sum(consonant_seconds(c) for c in syllables[0].onset) / 0.8 + 0.02)
    offset = max(0.0, first.onset - lead)
    words = [_word("SP", (), syllables[0].onset, first.onset - offset, "rest")]
    for index, (note, syllable) in enumerate(zip(notes, syllables, strict=True)):
        end, pitch = note.onset + note.gate, pitch_name(note.sounding_midi)
        following = notes[index + 1] if index + 1 < len(notes) else None
        trailing = syllables[index + 1].onset if following is not None else ()
        if following is not None and following.onset - end < JOIN_GAP:
            seconds = following.onset - note.onset
            words.append(_word(syllable.vowel, syllable.coda, trailing, seconds, pitch))
        else:
            words.append(_word(syllable.vowel, syllable.coda, (), note.gate, pitch))
            rest = (following.onset - end) if following is not None else LEAD
            words.append(_word("SP", (), trailing, rest, "rest"))
    phonemes = [p for word in words for p in word.phonemes]
    if prefix:
        phonemes = [p if p in ("SP", "AP") else f"{prefix}/{p}" for p in phonemes]
    total = sum(word.seconds for word in words)
    times = offset + np.arange(round(total / F0_STEP) + 1) * F0_STEP
    f0 = np.empty(len(times))
    for index, t in enumerate(times):
        active = [note for note in notes if note.onset <= t] or [first]
        f0[index] = float(pitch_curve(active[-1])(np.array([t]))[0])

    def numbers(values: Sequence[float], digits: int = 6) -> str:
        return " ".join(f"{value:.{digits}f}".rstrip("0").rstrip(".") or "0" for value in values)

    return {
        "offset": round(offset, 6),
        "text": " ".join(["SP", *(note.lyric.replace(" ", "") for note in notes), "SP"]),
        "ph_seq": " ".join(phonemes),
        "ph_dur": numbers([d for word in words for d in word.durations]),
        "ph_num": " ".join(str(len(word.phonemes)) for word in words),
        "note_seq": " ".join(word.note for word in words),
        "note_dur": numbers([word.seconds for word in words]),
        "note_slur": " ".join("0" for _ in words),
        "f0_seq": numbers(f0.tolist(), 1),
        "f0_timestep": str(F0_STEP),
    }


def export(notes: Sequence[Note], inventory: Inventory, prefix: str = "") -> list[dict]:
    """A whole sung part as ``.ds`` segments, one per phrase."""
    return [segment(group, inventory, prefix) for group in phrases(notes)]
