"""Phoneme inventories and sung-syllable parsing.

A lyric on a sung note is one syllable in space-separated phonemes, such as ``"s t r iy t"``:
zero or more onset consonants, exactly one vowel, then zero or more coda consonants. The default
inventory is a lowercase ARPAbet subset for English, the phoneme set most English DiffSinger
dictionaries also use, so the same lyrics can drive a neural model later.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

# Seconds a consonant usually takes when sung, by manner. Labelling uses these as starting points.
_STOPS = {"b", "d", "g", "k", "p", "t"}
_AFFRICATES = {"ch", "jh"}
_FRICATIVES = {"dh", "f", "s", "sh", "th", "v", "z", "zh"}
_NASALS = {"m", "n", "ng"}
_UNVOICED = {"ch", "f", "hh", "k", "p", "s", "sh", "t", "th"}


@dataclass(frozen=True, slots=True)
class Inventory:
    """The phonemes a voicebank covers.

    Attributes:
        name: Identifier recorded in ``voicebank.toml``, such as ``arpabet-en-1``.
        vowels: Syllable nuclei, diphthongs included.
        onsets: Consonants that may start a syllable.
        codas: Consonants that may end a syllable.
    """

    name: str
    vowels: tuple[str, ...]
    onsets: tuple[str, ...]
    codas: tuple[str, ...]

    def __post_init__(self) -> None:
        """Reject overlapping or empty phoneme sets."""
        consonants = set(self.onsets) | set(self.codas)
        if not self.vowels or not consonants:
            raise ValueError(f"{self.name}: an inventory needs vowels and consonants")
        if set(self.vowels) & consonants:
            raise ValueError(f"{self.name}: a phoneme cannot be both a vowel and a consonant")
        for phoneme in (*self.vowels, *consonants):
            if not phoneme.isascii() or not phoneme.isalpha() or not phoneme.islower():
                raise ValueError(
                    f"{self.name}: phoneme {phoneme!r} must be lowercase ASCII letters"
                )

    @property
    def consonants(self) -> tuple[str, ...]:
        """Every consonant, onsets first, in a stable order."""
        return tuple(dict.fromkeys((*self.onsets, *self.codas)))

    @classmethod
    def from_table(cls, table: dict[str, Any]) -> Inventory:
        """Build a custom inventory from a ``[phonemes]`` TOML table."""
        try:
            return cls(
                str(table["name"]),
                tuple(table["vowels"]),
                tuple(table["onsets"]),
                tuple(table["codas"]),
            )
        except (KeyError, TypeError) as error:
            raise ValueError(f"[phonemes] needs name, vowels, onsets and codas: {error}") from error


ARPABET_EN = Inventory(
    "arpabet-en-1",
    vowels=(
        "aa",
        "ae",
        "ah",
        "ao",
        "aw",
        "ay",
        "eh",
        "er",
        "ey",
        "ih",
        "iy",
        "ow",
        "oy",
        "uh",
        "uw",
    ),
    onsets=(
        "b",
        "ch",
        "d",
        "dh",
        "f",
        "g",
        "hh",
        "jh",
        "k",
        "l",
        "m",
        "n",
        "p",
        "r",
        "s",
        "sh",
        "t",
        "th",
        "v",
        "w",
        "y",
        "z",
    ),
    codas=(
        "b",
        "ch",
        "d",
        "dh",
        "f",
        "g",
        "jh",
        "k",
        "l",
        "m",
        "n",
        "ng",
        "p",
        "r",
        "s",
        "sh",
        "t",
        "th",
        "v",
        "z",
        "zh",
    ),
)
INVENTORIES = {ARPABET_EN.name: ARPABET_EN}

# A word with each sound, for reading the recording list aloud. Only the default inventory has one.
EXAMPLES = {
    "aa": "father",
    "ae": "cat",
    "ah": "cup",
    "ao": "law",
    "aw": "cow",
    "ay": "my",
    "eh": "bed",
    "er": "bird",
    "ey": "say",
    "ih": "sit",
    "iy": "see",
    "ow": "go",
    "oy": "boy",
    "uh": "book",
    "uw": "blue",
    "b": "bee",
    "ch": "chin",
    "d": "day",
    "dh": "this",
    "f": "fan",
    "g": "go",
    "hh": "hat",
    "jh": "joy",
    "k": "key",
    "l": "low",
    "m": "me",
    "n": "no",
    "ng": "sing",
    "p": "pay",
    "r": "red",
    "s": "sea",
    "sh": "she",
    "t": "tea",
    "th": "thin",
    "v": "van",
    "w": "we",
    "y": "yes",
    "z": "zoo",
    "zh": "beige",
}


@dataclass(frozen=True, slots=True)
class Syllable:
    """A parsed sung syllable."""

    onset: tuple[str, ...]
    vowel: str
    coda: tuple[str, ...]

    @property
    def phonemes(self) -> tuple[str, ...]:
        """All phonemes in order."""
        return (*self.onset, self.vowel, *self.coda)


def parse_syllable(text: str, inventory: Inventory) -> Syllable:
    """Split a lyric such as ``"s t r iy t"`` into onset, vowel and coda.

    Raises:
        ValueError: If the lyric does not have exactly one vowel, or uses a phoneme in a position
            the inventory does not allow.
    """
    phonemes = text.split()
    vowels = [index for index, phoneme in enumerate(phonemes) if phoneme in inventory.vowels]
    if len(vowels) != 1:
        raise ValueError(f"lyric {text!r} needs exactly one vowel from {inventory.name}")
    index = vowels[0]
    onset, coda = tuple(phonemes[:index]), tuple(phonemes[index + 1 :])
    for phoneme in onset:
        if phoneme not in inventory.onsets:
            raise ValueError(f"lyric {text!r}: {phoneme!r} cannot start a syllable")
    for phoneme in coda:
        if phoneme not in inventory.codas:
            raise ValueError(f"lyric {text!r}: {phoneme!r} cannot end a syllable")
    return Syllable(onset, phonemes[index], coda)


def consonant_seconds(phoneme: str) -> float:
    """Typical sung length of a consonant, used for draft labels and DiffSinger timing."""
    if phoneme in _STOPS:
        return 0.07
    if phoneme in _AFFRICATES:
        return 0.12
    if phoneme in _FRICATIVES:
        return 0.13
    if phoneme == "hh":
        return 0.1
    return 0.08 if phoneme in _NASALS else 0.07


def is_unvoiced(phoneme: str) -> bool:
    """Whether the consonant is made without the vocal folds (its onset shows as a voicing gap)."""
    return phoneme in _UNVOICED
