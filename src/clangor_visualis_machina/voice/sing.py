"""Sing a member's notes with a voicebank, CVVC style.

Each note's lyric is one syllable. A note is built from up to four samples:

- the head: ``- k aa`` from silence or ``k aa`` after a joined note (``- aa`` with no consonant),
  timed so the vowel starts on the note's onset;
- consonants before the head's own (``s t`` in ``s t r iy``), cut from other samples;
- the body: the head's vowel, stretched to the note's length at the note's pitch;
- the tail: a coda (``aa t``), a transition into the next note's consonant (``aa k``) when the
  notes join, or a release into silence (``aa -``).

Pieces overlap and crossfade by their labelled overlaps. Pitch follows the note's MIDI pitch, glide
and vibrato exactly as Studio's other sustained instruments do, plus the singer's recorded drift.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

import numpy as np

from ..studio.instruments import RATE, TAU
from ..studio.score import Note
from .audio import note_hz
from .bank import Sample, Voicebank
from .phonemes import parse_syllable
from .psola import resynthesize

LEGATO_GAP = 0.08
"""Notes closer than this (seconds from one's end to the next's onset) are sung joined."""
VC_KEEP = 0.04
"""Seconds of consonant a VC transition keeps before handing over to the next note's head."""
LEVEL = 0.12
"""RMS of a sung vowel at full velocity, matching Studio's sustained instruments."""


@dataclass(frozen=True, slots=True)
class Piece:
    """One sample placed in the track, to be resynthesized at the note's pitch."""

    sample: Sample
    start: float
    seconds: float
    fade_in: float
    fade_out: float
    note: Note
    fixed: float | None = None
    repitch: bool = True


def pitch_curve(note: Note) -> Callable[[np.ndarray], np.ndarray]:
    """Hertz at absolute track times: the note's pitch with its glide and delayed vibrato."""

    def curve(times: np.ndarray) -> np.ndarray:
        t = np.maximum(times - note.onset, 0)
        vibrato = note.vibrato_depth * np.clip((t - note.vibrato_delay) * 4, 0, 1)
        midi = note.sounding_midi + vibrato * np.sin(TAU * note.vibrato_rate * t)
        if note.glide_from is not None or note.articulation == "slide":
            origin = note.glide_from if note.glide_from is not None else note.midi - 2
            midi = midi + (origin - note.midi) * np.clip(1 - t / note.glide_seconds, 0, 1) ** 2
        return note_hz(69) * np.exp2((midi - 69) / 12)

    return curve


def _pick(bank: Voicebank, midi: float, *aliases: str) -> Sample:
    for alias in aliases:
        if bank.has(alias):
            return bank.sample(alias, midi)
    raise ValueError(f"voicebank {bank.id} has no sample for {' or '.join(map(repr, aliases))}")


def _consonant(bank: Voicebank, consonant: str, midi: float) -> Sample:
    """A sample whose opening is the consonant, for consonants clustered before a head."""
    for vowel in bank.inventory.vowels:
        for alias in (f"- {consonant} {vowel}", f"{consonant} {vowel}"):
            if bank.has(alias):
                return bank.sample(alias, midi)
    raise ValueError(f"voicebank {bank.id} has no sample starting with {consonant!r}")


def _joined(note: Note, following: Note | None) -> bool:
    return following is not None and following.onset - (note.onset + note.gate) < LEGATO_GAP


def plan(notes: Sequence[Note], bank: Voicebank) -> list[Piece]:
    """Choose and time every sample for one singer's notes (sorted by onset)."""
    ordered = sorted(notes, key=lambda item: item.onset)
    syllables = [parse_syllable(note.lyric, bank.inventory) for note in ordered]
    pieces: list[Piece] = []
    heads: list[Sample] = []
    for index, (note, syllable) in enumerate(zip(ordered, syllables, strict=True)):
        midi = note.sounding_midi
        after_join = index > 0 and _joined(ordered[index - 1], note)
        if syllable.onset:
            cv = f"{syllable.onset[-1]} {syllable.vowel}"
            order = (cv, f"- {cv}") if after_join else (f"- {cv}", cv)
            heads.append(_pick(bank, midi, *order))
        else:
            heads.append(_pick(bank, midi, f"- {syllable.vowel}"))
    for index, (note, syllable) in enumerate(zip(ordered, syllables, strict=True)):
        midi, head = note.sounding_midi, heads[index]
        head_start = note.onset - head.preutterance
        following = ordered[index + 1] if index + 1 < len(ordered) else None
        joined = _joined(note, following)
        lead_in = head_start
        for consonant in reversed(syllable.onset[:-1]):
            sample = _consonant(bank, consonant, midi)
            seconds = max(0.02, sample.preutterance - 0.01)
            lead_in -= seconds - 0.01
            pieces.append(Piece(sample, lead_in, seconds, 0.01, 0.01, note, seconds, False))
        end = note.onset + note.gate
        tail: Piece | None = None
        if syllable.coda:
            sample = _pick(bank, midi, f"{syllable.vowel} {syllable.coda[0]}")
            start = max(note.onset + 0.05, end - sample.length)
            tail = Piece(sample, start, sample.length, sample.overlap, 0.02, note)
            closing = start + sample.length
            for consonant in syllable.coda[1:]:
                extra = _pick(bank, midi, f"{syllable.vowel} {consonant}")
                seconds = max(0.02, extra.length - extra.preutterance)
                clip = Sample(
                    extra.alias,
                    extra.audio[round(extra.preutterance * RATE) :],
                    seconds,
                    0.0,
                    0.01,
                    extra.marks,
                    extra.layer_midi,
                )
                if len(clip.audio) >= RATE // 100:
                    pieces.append(
                        Piece(clip, closing - 0.01, seconds, 0.01, 0.02, note, None, False)
                    )
                    closing += seconds - 0.01
        elif joined and following is not None and syllables[index + 1].onset:
            nxt = heads[index + 1]
            consonant = syllables[index + 1].onset[0]
            alias = f"{syllable.vowel} {consonant}"
            next_start = following.onset - nxt.preutterance
            if bank.has(alias):
                sample = bank.sample(alias, midi)
                start = next_start + nxt.overlap - sample.preutterance
                seconds = sample.preutterance + VC_KEEP
                if start > note.onset + 0.03:
                    tail = Piece(sample, start, seconds, sample.overlap, VC_KEEP, note)
            if tail is None:
                end = next_start + nxt.overlap
        elif joined and following is not None:
            end = following.onset - heads[index + 1].preutterance + heads[index + 1].overlap
        elif bank.has(f"{syllable.vowel} -"):
            sample = bank.sample(f"{syllable.vowel} -", midi)
            start = max(note.onset + 0.05, end - sample.preutterance)
            tail = Piece(sample, start, sample.length, sample.overlap, 0.03, note)
        body_end = tail.start + tail.fade_in if tail is not None else end
        seconds = max(head.preutterance + 0.02, body_end - head_start)
        fade_in = head.overlap if after_join else min(head.overlap, 0.01)
        fade_out = tail.fade_in if tail is not None else 0.03
        pieces.append(Piece(head, head_start, seconds, fade_in, fade_out, note))
        if tail is not None:
            pieces.append(tail)
    return pieces


def _level(sample: Sample) -> float:
    """RMS of the sample's voiced part (its vowel), used to even out recorded loudness."""
    voiced = sample.marks.positions[sample.marks.voiced]
    if not len(voiced):
        return float(np.sqrt(np.mean(sample.audio**2))) or 1.0
    region = sample.audio[int(voiced[0]) : int(voiced[-1]) + 1]
    return float(np.sqrt(np.mean(region**2))) or 1.0


def render_piece(piece: Piece, formant: float = 0.0) -> np.ndarray:
    """Resynthesize one piece with its fades and level."""
    curve = pitch_curve(piece.note)
    if piece.repitch:
        audio = resynthesize(
            piece.sample,
            piece.seconds,
            lambda t: curve(piece.start + t),
            fixed=piece.fixed,
            formant=formant,
        )
    else:
        audio = np.zeros(max(1, round(piece.seconds * RATE)))
        clip = piece.sample.audio[: len(audio)]
        audio[: len(clip)] = clip
    t = np.arange(len(audio)) / RATE
    envelope = np.ones(len(audio))
    if piece.fade_in > 0:
        envelope *= np.clip(t / piece.fade_in, 0, 1)
    if piece.fade_out > 0:
        envelope *= np.clip((t[-1] - t) / piece.fade_out, 0, 1)
    accent = {"ghost": 0.34, "muted": 0.65}.get(piece.note.articulation, 1)
    gain = LEVEL / _level(piece.sample) * accent * piece.note.velocity**1.25
    return audio * envelope * gain


def sing(notes: Sequence[Note], bank: Voicebank) -> list[tuple[int, np.ndarray, Note]]:
    """Render one singer's notes as (start sample, mono audio, note) pieces for the mixer."""
    rendered = []
    for piece in plan(notes, bank):
        audio = render_piece(piece, piece.note.formant)
        start = round(piece.start * RATE)
        if start < 0:
            audio, start = audio[-start:], 0
        rendered.append((start, audio, piece.note))
    return rendered
