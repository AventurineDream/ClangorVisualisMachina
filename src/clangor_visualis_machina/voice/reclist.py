"""The recording list: which lines to sing, and when each syllable falls on the guide's beat.

A CVVC voicebank needs every consonant-vowel start ("k aa"), every vowel-consonant transition
("aa k"), and each vowel's attack ("- aa") and release ("aa -"). Recording them one by one would
take hours, so ``build_reclist`` packs them into legato lines of up to seven syllables: each
syllable gives a CV, and each join between syllables gives a VC. A greedy pass picks every next
syllable to cover the most transitions not yet recorded, so the list is short and deterministic.

Every syllable lands on a beat of the guide track, vowel on the beat and consonant just before it.
``schedule`` gives those beats; labelling and the recording check read the same schedule.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .phonemes import Inventory, Syllable, parse_syllable

STYLES = ("legato", "sustain")
LINE_SYLLABLES = 7
VOWELS_PER_SUSTAIN_LINE = 3


@dataclass(frozen=True, slots=True)
class Line:
    """One line of the recording list, saved as ``<id>.wav``.

    Attributes:
        id: Three-digit file stem, such as ``"001"``.
        style: ``legato`` (one syllable a beat, joined) or ``sustain`` (a vowel held two beats,
            then a beat of silence).
        syllables: Lyrics in phonemes, such as ``("k aa", "s iy", "t uw ng")``.
    """

    id: str
    style: str
    syllables: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Timing:
    """The guide's tempo and count-in; recordings must start with the guide."""

    bpm: float = 100.0
    count_in: int = 4

    @property
    def beat(self) -> float:
        """Seconds per beat."""
        return 60.0 / self.bpm


@dataclass(frozen=True, slots=True)
class Slot:
    """Where one syllable of a line falls, in beats from the start of the recording.

    Attributes:
        syllable: The parsed syllable.
        vowel_beat: The beat the vowel starts on.
        beats: How many beats the vowel is held.
        attack: True when the syllable starts from silence.
        release: True when the syllable ends in silence.
    """

    syllable: Syllable
    vowel_beat: float
    beats: float
    attack: bool
    release: bool


def schedule(line: Line, inventory: Inventory, timing: Timing) -> list[Slot]:
    """Place each syllable of a line on the guide's beats."""
    syllables = [parse_syllable(text, inventory) for text in line.syllables]
    last = len(syllables) - 1
    if line.style == "legato":
        return [
            Slot(syllable, timing.count_in + index, 1.0, index == 0, index == last)
            for index, syllable in enumerate(syllables)
        ]
    return [
        Slot(syllable, timing.count_in + 3 * index, 2.0, True, True)
        for index, syllable in enumerate(syllables)
    ]


def line_beats(line: Line, timing: Timing) -> int:
    """Length of a line's guide in beats: count-in, the syllables, then two beats to close."""
    sung = len(line.syllables) if line.style == "legato" else 3 * len(line.syllables)
    return timing.count_in + sung + 2


def build_reclist(inventory: Inventory, length: int = LINE_SYLLABLES) -> list[Line]:
    """Make a recording list covering every CV, VC, attack and release for an inventory.

    Sustain lines come first (each vowel's attack, steady tone and release), then legato lines.
    The result depends only on the inventory and the line length.
    """
    lines: list[Line] = []
    vowels = inventory.vowels
    for start in range(0, len(vowels), VOWELS_PER_SUSTAIN_LINE):
        chunk = vowels[start : start + VOWELS_PER_SUSTAIN_LINE]
        lines.append(Line(f"{len(lines) + 1:03d}", "sustain", tuple(chunk)))

    cv = {(c, v) for c in inventory.onsets for v in vowels}
    vc = {(v, c) for v in vowels for c in inventory.consonants}
    candidates = sorted(cv)

    def follow_on(vowel: str) -> int:
        return sum(1 for v, _ in vc if v == vowel)

    while cv or vc:
        syllables: list[tuple[str, str]] = []
        gained = 0
        previous: str | None = None
        while len(syllables) < length:
            best, best_key = None, None
            for c, v in candidates:
                gain = ((c, v) in cv) + (previous is not None and (previous, c) in vc)
                key = (gain, follow_on(v))
                if best_key is None or key > best_key:
                    best, best_key = (c, v), key
            assert best is not None and best_key is not None
            if best_key[0] == 0 and syllables:
                break
            if best_key == (0, 0):
                break
            c, v = best
            gained += best_key[0]
            cv.discard((c, v))
            if previous is not None:
                vc.discard((previous, c))
            syllables.append((c, v))
            previous = v
        texts = [f"{c} {v}" for c, v in syllables]
        if previous is not None:
            coda = next((c for v, c in sorted(vc) if v == previous and c in inventory.codas), None)
            if coda is not None:
                vc.discard((previous, coda))
                texts[-1] = f"{texts[-1]} {coda}"
                gained += 1
        if not syllables or not gained:
            # Every remaining transition needs a consonant that is neither onset nor coda.
            break
        lines.append(Line(f"{len(lines) + 1:03d}", "legato", tuple(texts)))
    return lines


def format_reclist(lines: list[Line]) -> str:
    """Write ``reclist.txt``: ``id<TAB>style<TAB>syllable | syllable | ...`` per line."""
    return "".join(f"{line.id}\t{line.style}\t{' | '.join(line.syllables)}\n" for line in lines)


def parse_reclist(text: str) -> list[Line]:
    """Read ``reclist.txt`` written by ``format_reclist``.

    Raises:
        ValueError: On a malformed line or a repeated id.
    """
    lines: list[Line] = []
    for number, raw in enumerate(text.splitlines(), 1):
        if not raw.strip() or raw.startswith("#"):
            continue
        parts = raw.split("\t")
        if len(parts) != 3 or parts[1] not in STYLES or not parts[0].isdigit():
            raise ValueError(f"reclist line {number}: expected id<TAB>style<TAB>syllables")
        syllables = tuple(part.strip() for part in parts[2].split("|"))
        if not all(syllables):
            raise ValueError(f"reclist line {number}: empty syllable")
        lines.append(Line(parts[0], parts[1], syllables))
    if len({line.id for line in lines}) != len(lines):
        raise ValueError("reclist ids must be unique")
    return lines


def load_reclist(path: Path) -> list[Line]:
    """Read a ``reclist.txt`` file."""
    return parse_reclist(path.read_text(encoding="utf-8"))
