"""Draft ``oto.ini`` labels from the guide's beat grid, refined by where the voice actually starts.

Every syllable was sung with its vowel on a known beat, so its labels can be placed from the grid
once the whole take is lined up with the guide (``recording.align``). Vowel onsets after unvoiced
consonants, and releases into silence, are then moved to the nearest voicing edge. The result is a
draft: open ``oto.ini`` in an oto editor (OpenUtau or vLabeler, for example) and correct anything
that sounds wrong. ``label_layer`` never overwrites an existing ``oto.ini`` unless asked.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from ..studio.instruments import RATE
from .audio import HOP, read_wav, rms_envelope, track_pitch
from .bank import OTO, OtoEntry, format_oto
from .phonemes import Inventory, consonant_seconds, is_unvoiced
from .reclist import Line, Timing, schedule
from .recording import align, expected_voicing

PAD = 0.03
"""Seconds kept before a consonant; also the crossfade with the sample before it."""
VC_VOWEL = 0.15
"""Seconds of vowel kept before the consonant in a VC transition."""
RELEASE = 0.25
"""Seconds of vowel kept before the voice stops in a release."""


def _voicing_edge(voiced: np.ndarray, near: float, reach: float, rising: bool) -> float | None:
    """Time of the voicing edge nearest ``near`` within ``reach`` seconds, if there is one."""
    centre = round(near * RATE / HOP)
    span = round(reach * RATE / HOP)
    best = None
    for frame in range(max(1, centre - span), min(len(voiced) - 4, centre + span)):
        if rising:
            edge = not voiced[frame - 1] and voiced[frame : frame + 4].all()
        else:
            edge = voiced[frame - 4 : frame].all() and not voiced[frame]
        if edge and (best is None or abs(frame - centre) < abs(best - centre)):
            best = frame
    return None if best is None else best * HOP / RATE


def label_take(
    audio: np.ndarray, file: str, line: Line, inventory: Inventory, timing: Timing
) -> list[OtoEntry]:
    """Draft the labels for one take."""
    f0 = track_pitch(audio)
    voiced = (f0 > 0) & (rms_envelope(audio) > 10 ** (-45 / 20))
    shift = align(voiced, expected_voicing(line, inventory, timing, len(f0)))
    slots = schedule(line, inventory, timing)
    beat = timing.beat
    entries: list[OtoEntry] = []

    def add(alias: str, start: float, consonant: float, end: float, pre: float, over: float):
        start = max(0.0, start)
        end = min(len(audio) / RATE, end)
        if end - start < max(consonant, pre) + 0.02:
            return
        entries.append(OtoEntry(file, alias, start, consonant, -(end - start), pre, over))

    onsets = []
    for slot in slots:
        vowel = shift + slot.vowel_beat * beat
        first = slot.syllable.onset[-1] if slot.syllable.onset else None
        if first is None or is_unvoiced(first):
            edge = _voicing_edge(voiced, vowel, 0.15, rising=True)
            vowel = edge if edge is not None else vowel
        onsets.append(vowel)

    for index, slot in enumerate(slots):
        syllable, vowel = slot.syllable, onsets[index]
        end_of_vowel = shift + (slot.vowel_beat + slot.beats) * beat
        if index + 1 < len(slots) and not slot.release:
            following = slots[index + 1].syllable
            consonant = following.onset[-1] if following.onset else None
            body_end = onsets[index + 1] - (consonant_seconds(consonant) if consonant else 0)
        else:
            consonant, body_end = None, end_of_vowel
        steady_end = body_end - 0.06
        alias = " ".join((*syllable.onset[-1:], syllable.vowel))
        lead = consonant_seconds(syllable.onset[-1]) if syllable.onset else 0.0
        if slot.attack:
            alias, lead = f"- {alias}", lead + 0.05
        start = vowel - lead - PAD
        pre = vowel - start
        add(alias, start, pre + 0.05, steady_end, pre, PAD if not slot.attack else 0.01)
        if consonant is not None:
            consonant_start = onsets[index + 1] - consonant_seconds(consonant)
            length = consonant_seconds(consonant)
            add(
                f"{syllable.vowel} {consonant}",
                consonant_start - VC_VOWEL,
                VC_VOWEL + length / 2,
                consonant_start + length,
                VC_VOWEL,
                0.05,
            )
        elif syllable.coda:
            coda = syllable.coda[0]
            closing = end_of_vowel
            if is_unvoiced(coda):
                edge = _voicing_edge(voiced, closing, 0.2, rising=False)
                closing = edge if edge is not None else closing
            length = consonant_seconds(coda)
            add(
                f"{syllable.vowel} {coda}",
                closing - VC_VOWEL,
                VC_VOWEL + length,
                closing + length + 0.08,
                VC_VOWEL,
                0.05,
            )
        else:
            edge = _voicing_edge(voiced, end_of_vowel, 0.4, rising=False)
            stop = edge if edge is not None else end_of_vowel
            add(f"{syllable.vowel} -", stop - RELEASE, RELEASE + 0.1, stop + 0.15, RELEASE, 0.05)
    return entries


def label_layer(
    directory: Path, lines: list[Line], inventory: Inventory, timing: Timing, force: bool = False
) -> tuple[Path, int, list[str]]:
    """Draft labels for every recorded take in a layer.

    Returns:
        The file written (``oto.ini``, or ``oto.draft.ini`` when ``oto.ini`` exists and ``force``
        is False), the number of aliases, and the line files that were missing.
    """
    entries: dict[str, OtoEntry] = {}
    missing = []
    for line in lines:
        path = directory / f"{line.id}.wav"
        if not path.is_file():
            missing.append(path.name)
            continue
        audio = read_wav(path).mono
        for entry in label_take(audio, path.name, line, inventory, timing):
            entries.setdefault(entry.alias, entry)
    target = directory / OTO
    if target.exists() and not force:
        target = directory / "oto.draft.ini"
    target.write_text(format_oto(list(entries.values())), encoding="utf-8")
    return target, len(entries), missing


def expected_aliases(inventory: Inventory) -> set[str]:
    """Every alias a complete voicebank labels (an attack ``- k aa`` stands in for ``k aa``)."""
    aliases = {f"{c} {v}" for c in inventory.onsets for v in inventory.vowels}
    aliases |= {f"{v} {c}" for v in inventory.vowels for c in inventory.consonants}
    aliases |= {f"- {v}" for v in inventory.vowels} | {f"{v} -" for v in inventory.vowels}
    return aliases


def missing_aliases(labelled: set[str], inventory: Inventory) -> list[str]:
    """Expected aliases that no layer labels yet."""
    have = labelled | {alias[2:] for alias in labelled if alias.startswith("- ")}
    return sorted(expected_aliases(inventory) - have)
