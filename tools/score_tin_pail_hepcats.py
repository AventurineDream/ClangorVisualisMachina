"""Realize the selected Tin Pail Hepcats takes as deterministic Studio note scores.

The track documents supply every form, chord chart and head. This arranger
supplies only the band decisions recorded there: who states each head, who takes
each open section, and the chosen feel of every part (stride, shell, waltz or pad
piano; banjo rolls, chops and clawhammer; guitar pompe, boom-chick or
fingerpicking; washboard and brush patterns; two-beat, walking or ostinato bass).
Solos are seeded improvisations over the charted changes, so a rerun is
identical. Run from any directory; --check verifies the checked-in scores.
"""

from __future__ import annotations

import argparse
import itertools
import math
import random
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALBUM = ROOT / "albums/B-06-tin-pail-hepcats/A-01-trotline-purridise"
MEMBERS = {
    "piano": "Juniper Pell",
    "banjo": "Rook Halliday",
    "guitar": "Marlo Fennick",
    "washboard": "Tansy Burl",
    "cajon": "Ossie Crane",
    "snare": "Ossie Crane",
    "bass": "Dorrie Mudd",
}
P, BJ, G, W, CJ, SN, BS = "piano", "banjo", "guitar", "washboard", "cajon", "snare", "bass"
NATURAL = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
LETTERS = "CDEFGAB"
# Mode name -> semitones above the parent major key's tonic, and its scale degree.
MODES = {"": (0, 0), "m": (9, 5), "minor": (9, 5), "dorian": (2, 1), "mixolydian": (7, 4)}
QUALITIES = {
    "": (0, 4, 7),
    "m": (0, 3, 7),
    "7": (0, 4, 7, 10),
    "maj7": (0, 4, 7, 11),
    "m7": (0, 3, 7, 10),
    "m6": (0, 3, 7, 9),
    "6": (0, 4, 7, 9),
    "dim7": (0, 3, 6, 9),
    "m7b5": (0, 3, 6, 10),
    "sus4": (0, 5, 7),
}
# Chord-scale choices used by the improvisers; dominants resolving to minor use b9/b13.
SCALES = {
    "": (0, 2, 4, 5, 7, 9, 11),
    "6": (0, 2, 4, 5, 7, 9, 11),
    "maj7": (0, 2, 4, 7, 9, 11),
    "m": (0, 2, 3, 5, 7, 9, 10),
    "m7": (0, 2, 3, 5, 7, 9, 10),
    "m6": (0, 2, 3, 5, 7, 9, 11),
    "7": (0, 2, 4, 5, 7, 9, 10),
    "dim7": (0, 2, 3, 5, 6, 8, 9, 11),
    "m7b5": (0, 1, 3, 5, 6, 8, 10),
    "sus4": (0, 2, 5, 7, 9, 10),
}
ALTERED = (0, 1, 4, 5, 7, 8, 10)
# Guitar grips as intervals above a low root: folk shapes ring open, jazz grips omit the fifth.
FOLK = {
    "": (0, 7, 12, 16, 19),
    "m": (0, 7, 12, 15, 19),
    "7": (0, 7, 10, 16, 19),
    "maj7": (0, 7, 11, 16, 19),
    "m7": (0, 7, 10, 15, 19),
    "m6": (0, 9, 15, 19),
    "6": (0, 9, 16, 19),
    "dim7": (0, 9, 15, 18),
    "m7b5": (0, 10, 15, 18),
    "sus4": (0, 7, 12, 17, 19),
}
JAZZ = FOLK | {"7": (0, 10, 16, 19), "maj7": (0, 11, 16, 19), "m7": (0, 10, 15, 19)}
RANGES = {P: (36, 90), BJ: (50, 76), G: (40, 76), BS: (28, 62)}


@dataclass(frozen=True)
class Chord:
    """A chart symbol resolved to a pitch-class root and its interval set."""

    symbol: str
    root: int
    quality: str

    @property
    def tones(self) -> tuple[int, ...]:
        """Return the chord's intervals above its root."""
        return QUALITIES[self.quality]

    def pcs(self) -> set[int]:
        """Return the chord's sounding pitch classes."""
        return {(self.root + interval) % 12 for interval in self.tones}


def chord(symbol: str) -> Chord:
    """Parse the chart vocabulary used on this album."""
    match = re.fullmatch(r"([A-G])([#b]?)(maj7|m7b5|dim7|sus4|m7|m6|m|7|6)?", symbol)
    if match is None:
        raise ValueError(f"unsupported chord symbol: {symbol}")
    name, accidental, quality = match.groups()
    root = (NATURAL[name] + {"": 0, "#": 1, "b": -1}[accidental]) % 12
    return Chord(symbol, root, quality or "")


def key_signature(key: str) -> tuple[dict[str, int], int, bool]:
    """Return the ABC key's accidentals by letter, its tonic and whether it is minor."""
    match = re.fullmatch(r"([A-G])([b#]?)\s*(m|minor|dorian|mixolydian)?", key.strip())
    if match is None:
        raise ValueError(f"unsupported key: {key}")
    letter, accidental, mode = match.groups()
    offset, degree = MODES[mode or ""]
    tonic = (NATURAL[letter] + {"": 0, "b": -1, "#": 1}[accidental]) % 12
    parent = (tonic - offset) % 12
    first = (LETTERS.index(letter) - degree) % 7
    signature = {}
    for index, step in enumerate((0, 2, 4, 5, 7, 9, 11)):
        name = LETTERS[(first + index) % 7]
        difference = ((parent + step) % 12 - NATURAL[name] + 6) % 12 - 6
        if difference:
            signature[name] = difference
    return signature, tonic, mode in ("m", "minor", "dorian")


def parse_abc(text: str) -> tuple[str, list[list[tuple[float, float, int | None]]]]:
    """Read one counted head as bars of (offset, length, MIDI or rest) in eighth units."""
    title = re.search(r"^T:(.*)$", text, re.M)[1].strip()
    key, music = re.search(r"^K:([^\n]+)\n(.*)", text, re.M | re.S).groups()
    signature, _, _ = key_signature(key)
    token = re.compile(r"\(3|([_^=]?)([A-Ga-gz])([',]*)(\d*)(/\d*)?|(\|+\]?)")
    bars: list[list[tuple[float, float, int | None]]] = [[]]
    offset = 0.0
    triplet = 0
    accidentals: dict[tuple[str, int], int] = {}
    for match in token.finditer(music):
        if match[0] == "(3":
            triplet = 3
            continue
        if match[6]:
            if bars[-1]:
                bars.append([])
            offset = 0.0
            accidentals = {}
            continue
        accidental, name, octave, number, fraction = match.groups()[:5]
        length = float(number or 1)
        if fraction:
            length /= float(fraction[1:] or 2)
        if triplet:
            length *= 2 / 3
            triplet -= 1
        pitch = None
        if name != "z":
            upper = name.upper()
            register = 1 if name.islower() else 0
            register += octave.count("'") - octave.count(",")
            if accidental:
                accidentals[(upper, register)] = {"^": 1, "_": -1, "=": 0}[accidental]
            shift = accidentals.get((upper, register), signature.get(upper, 0))
            pitch = 60 + NATURAL[upper] + shift + 12 * register
        bars[-1].append((offset, length, pitch))
        offset += length
    if not bars[-1]:
        bars.pop()
    return title.split()[-1], bars


@dataclass(frozen=True)
class Section:
    """One form row with its charted chords, or a free-time release."""

    name: str
    bars: int
    seconds: float
    chords: tuple[tuple[Chord, ...], ...]


@dataclass(frozen=True)
class Movement:
    """A track card, its form and its heads, read from the track document."""

    card: dict
    sections: tuple[Section, ...]
    heads: dict[str, list[list[tuple[float, float, int | None]]]]

    @property
    def number(self) -> int:
        """Return the track's album position."""
        return self.card["number"]

    @property
    def duration(self) -> int:
        """Return the delivered length in seconds, including the release."""
        minutes, seconds = map(int, self.card["length"].split(":"))
        return 60 * minutes + seconds

    @property
    def meter(self) -> tuple[int, int]:
        """Return the meter's numerator and denominator."""
        num, den = self.card["meter"].split("/")
        return int(num), int(den)

    @property
    def quarter(self) -> float:
        """Return seconds per quarter note from the card's tempo unit."""
        unit, bpm = self.card["tempo"].split("=")
        num, den = map(int, unit.split("/"))
        return 60 / float(bpm) * 0.25 / (num / den)

    @property
    def bar_quarters(self) -> float:
        """Return one bar's length in quarter notes."""
        num, den = self.meter
        return num * 4 / den

    @property
    def tonic(self) -> int:
        """Return the key's tonic pitch class."""
        return key_signature(self.key)[1]

    @property
    def key(self) -> str:
        """Return the card key in ABC spelling, such as 'Bb mixolydian' or 'Cm'."""
        name, _, mode = self.card["key"].partition(" ")
        return name + ({"major": "", "minor": "m"}.get(mode, " " + mode))


def read_movement(path: Path) -> Movement:
    """Read the track card, form table, chord chart and ABC heads."""
    text = path.read_text()
    card = tomllib.loads(re.search(r"```toml\n(.*?)\n```", text, re.S)[1])["track"]
    chart = re.search(r"```chords\n(.*?)\n```", text, re.S)[1]
    bars: dict[str, list[str]] = {}
    label = ""
    for line in chart.splitlines():
        prefix, *cells = line.split("|")
        if prefix.strip():
            label = prefix.strip()
            bars[label] = []
        bars[label].extend(cell.strip() for cell in cells if cell.strip())
    form = re.search(r"### Form\n(.*?)\n### Harmony", text, re.S)[1]
    sections = []
    for name, count in re.findall(r"^\| ([^|]+?) \| (\d+s?) \|", form, re.M):
        if count.endswith("s"):
            sections.append(Section(name, 0, float(count[:-1]), ()))
            continue
        if len(bars[name]) != int(count):
            raise ValueError(f"{path}: chord count does not match {name}")
        charted = tuple(tuple(chord(symbol) for symbol in bar.split()) for bar in bars[name])
        sections.append(Section(name, int(count), 0.0, charted))
    heads_text = re.search(r"### Heads\n(.*?)\n### Lyrics", text, re.S)[1]
    heads = dict(parse_abc(block) for block in re.findall(r"```abc\n(.*?)\n```", heads_text, re.S))
    return Movement(card, tuple(sections), heads)


# Each plan records the band decision: comping feel per part, then per-section roles.
# lead: parts stating the head; solo: the open-space part; trade: parts alternating
# every `turn` bars; only/enter/tacet: who plays; style: per-section feel changes.
PLANS: dict[int, dict] = {
    1: dict(
        feel="straight",
        style={P: "stride", BJ: "roll", G: "boomchick", W: "train", CJ: "backbeat", BS: "two"},
        backing={BJ: "chop"},
        sections={
            "Intro": dict(only={BJ, G, BS}, enter={G: 2, BS: 2}),
            "A1": dict(lead=(BJ,), tacet={P}),
            "A2": dict(lead=(BJ,)),
            "B1": dict(lead=(BJ,)),
            "B2": dict(lead=(P,)),
            "Solo1": dict(solo=P),
            "Solo2": dict(solo=BJ),
            "Solo3": dict(solo=G),
            "A3": dict(lead=(BJ, P)),
            "B3": dict(lead=(BJ,), level=0.74),
        },
    ),
    2: dict(
        feel="swing",
        swing=0.62,
        style={P: "shell", BJ: "chop", G: "pompe", SN: "sweep", BS: "walk"},
        sections={
            "Intro": dict(only={P, SN, BS}, enter={BS: 2}, style={BS: "two"}),
            "A1": dict(lead=(P,), tacet={BJ}, style={BS: "two"}),
            "A2": dict(lead=(P,), style={BS: "two"}),
            "B1": dict(lead=(P,)),
            "A3": dict(lead=(P,)),
            "Solo1": dict(solo=P),
            "Solo2": dict(solo=G),
            "B2": dict(lead=(P,)),
            "A4": dict(lead=(P, G)),
        },
    ),
    3: dict(
        feel="straight",
        style={G: "waltzpick", P: "waltz", W: "waltz", CJ: "waltz", BS: "waltz"},
        sections={
            "Intro": dict(only={G, BS}, enter={BS: 4}),
            "A1": dict(lead=(G,), tacet={P}),
            "A2": dict(lead=(P,)),
            "B1": dict(lead=(G,)),
            "A3": dict(lead=(G, P)),
            "Solo1": dict(solo=G),
            "Solo2": dict(solo=P),
            "B2": dict(lead=(G,)),
            "A4": dict(lead=(P, G)),
        },
    ),
    4: dict(
        feel="compound",
        style={BJ: "clawhammer", G: "arpeggio", P: "drips", W: "rain", CJ: "six", BS: "compound"},
        sections={
            "Intro": dict(only={BJ, W, G}, enter={G: 4}),
            "A1": dict(lead=(BJ,), tacet={P}),
            "A2": dict(lead=(BJ,)),
            "B1": dict(lead=(BJ,)),
            "B2": dict(lead=(P,), high={P}),
            "Solo1": dict(solo=G, tacet={P}),
            "Solo2": dict(solo=P),
            "Break": dict(only={W, CJ, BS, G}, trade=(W, CJ), turn=2),
            "A3": dict(lead=(BJ,)),
            "B3": dict(lead=(BJ,)),
            "A4": dict(lead=(G,)),
        },
    ),
    5: dict(
        feel="swing",
        swing=0.6,
        style={P: "shell", G: "pompe", W: "rainscrape", SN: "bebop", CJ: "thunder", BS: "walk"},
        sections={
            "Intro": dict(only={CJ, W, BS, G}, enter={BS: 4, G: 4}, style={BS: "pedal"}),
            "A1": dict(lead=(P,)),
            "A2": dict(lead=(P,)),
            "B1": dict(lead=(P,)),
            "A3": dict(lead=(P,), level=0.74),
            "Solo1": dict(solo=P),
            "Solo2": dict(solo=G),
            "Solo3": dict(solo=BS, tacet={W, G}, style={P: "sparse", SN: "sweep"}),
            "Break": dict(only={CJ, W, BS}, style={BS: "pedal"}),
            "A4": dict(lead=(P,), level=0.74),
            "B2": dict(lead=(P, G)),
            "A5": dict(lead=(P,)),
        },
    ),
    6: dict(
        feel="straight",
        style={G: "chop5", BJ: "roll5", W: "five", CJ: "five", BS: "ostinato5"},
        sections={
            "Intro": dict(only={BS, W, CJ}, enter={W: 2, CJ: 2}),
            "A1": dict(lead=(G,), tacet={BJ}),
            "A2": dict(lead=(BJ,)),
            "B1": dict(lead=(G,)),
            "A3": dict(lead=(G, BJ)),
            "Trades": dict(trade=(BJ, W), turn=2, tacet={G}),
            "Solo1": dict(solo=G),
            "Solo2": dict(solo=BJ),
            "A4": dict(lead=(G, BJ)),
            "B2": dict(lead=(BJ,)),
        },
    ),
    7: dict(
        feel="straight",
        style={BJ: "roll3", P: "pad", G: "harmonics", SN: "ballad", BS: "pedal"},
        sections={
            "Intro": dict(only={P, SN, G}, enter={G: 4}),
            "A1": dict(lead=(BJ,)),
            "B1": dict(lead=(BJ,)),
            "A2": dict(lead=(P,), high={P}),
            "B2": dict(lead=(P,), high={P}),
            "Solo1": dict(solo=G),
            "Solo2": dict(solo=P),
            "A3": dict(lead=(BJ, G)),
            "B3": dict(lead=(BJ,)),
            "A4": dict(lead=(P,), high={P}),
            "B4": dict(lead=(BJ,)),
        },
    ),
    8: dict(
        feel="swing",
        swing=0.6,
        style={P: "shell", BJ: "chop", G: "pompe", W: "swing", SN: "bebop", BS: "walk"},
        sections={
            "Intro": dict(only={BS, SN, P}, enter={P: 4}),
            "A1": dict(lead=(P,)),
            "A2": dict(lead=(P,)),
            "B1": dict(lead=(G,)),
            "A3": dict(lead=(P, G)),
            "Solo1": dict(solo=P),
            "Solo2": dict(solo=G),
            "Trades": dict(only={BS, SN, BJ, W}, trade=(BJ, W), turn=4),
            "A4": dict(lead=(P,)),
            "B2": dict(lead=(G,)),
            "A5": dict(lead=(P, G), level=0.74),
        },
    ),
    9: dict(
        feel="compound",
        style={G: "blues", P: "blues", BJ: "fills", CJ: "twelve", BS: "walk12"},
        sections={
            "Intro": dict(only={P, BS, CJ}, enter={CJ: 2}),
            "Head1": dict(lead=(G,), head="A"),
            "Solo1": dict(solo=G),
            "Solo2": dict(solo=P),
            "Solo3": dict(solo=BS, tacet={G, BJ}, style={P: "sparse"}),
            "Head2": dict(lead=(G, P), head="A"),
        },
    ),
    10: dict(
        feel="seven",
        style={BJ: "roll7", G: "chop7", P: "seven", W: "gust7", SN: "seven", BS: "ostinato7"},
        sections={
            "Intro": dict(only={BS, W, SN, G}, enter={SN: 4, G: 4}),
            "A1": dict(lead=(BJ,), tacet={P}),
            "A2": dict(lead=(BJ, G)),
            "B1": dict(lead=(P,)),
            "A3": dict(lead=(BJ,)),
            "Solo1": dict(solo=BJ),
            "Solo2": dict(solo=P),
            "Solo3": dict(solo=G),
            "Break": dict(only={W, SN, BS}, trade=(W, SN), turn=2),
            "A4": dict(lead=(BJ,)),
            "B2": dict(lead=(P,)),
            "A5": dict(lead=(BJ, G, P), level=0.74),
        },
    ),
    11: dict(
        feel="swing",
        swing=0.66,
        style={P: "stride", BJ: "chop", G: "boomchick", W: "swing", CJ: "backbeat", BS: "two"},
        sections={
            "Intro": dict(only={G, CJ, BS}, enter={CJ: 2, BS: 2}),
            "A1": dict(lead=(P,), tacet={BJ}),
            "A2": dict(lead=(BJ,)),
            "B1": dict(lead=(P, BJ)),
            "A3": dict(lead=(P, BJ, G)),
            "Solo1": dict(solo=W, only={W, BS, G}, style={BS: "walk"}),
            "Solo2": dict(solo=BJ, style={BS: "walk"}),
            "Solo3": dict(solo=P, style={BS: "walk"}),
            "A4": dict(lead=(P,)),
            "B2": dict(lead=(BJ,)),
            "A5": dict(lead=(P, BJ, G), level=0.76),
        },
    ),
    12: dict(
        feel="compound",
        style={G: "arpeggio", P: "pad", BJ: "harmonic", BS: "compound"},
        sections={
            "Intro": dict(only={G, P}, style={G: "harmonics"}),
            "A1": dict(lead=(G,), tacet={BJ}),
            "A2": dict(lead=(P,)),
            "B1": dict(lead=(G,)),
            "A3": dict(lead=(BJ,)),
            "Solo1": dict(solo=P, tacet={BJ}),
            "Solo2": dict(solo=BS),
            "A4": dict(lead=(G, P)),
            "B2": dict(lead=(G,)),
        },
    ),
}
PARTS = {
    1: (CJ, BS, G, W, BJ, P),
    2: (SN, BS, G, BJ, P),
    3: (CJ, BS, G, W, P),
    4: (CJ, BS, G, W, BJ, P),
    5: (CJ, SN, BS, G, W, P),
    6: (CJ, BS, G, W, BJ),
    7: (SN, BS, G, BJ, P),
    8: (SN, BS, G, W, BJ, P),
    9: (CJ, BS, G, BJ, P),
    10: (SN, BS, G, W, BJ, P),
    11: (CJ, BS, G, W, BJ, P),
    12: (BS, G, BJ, P),
}


@dataclass
class Bar:
    """One metered bar in performance order, with its harmony and role context."""

    start: float
    length: float
    chords: tuple[tuple[float, float, Chord], ...]
    section: Section
    local: int
    following: Chord
    level: float

    def chord_at(self, offset: float) -> Chord:
        """Return the chord sounding at an offset in quarters from the bar start."""
        current = self.chords[0][2]
        for start, _, item in self.chords:
            if offset + 1e-6 >= start:
                current = item
        return current


def place(pc: int, low: int, high: int, near: float | None = None) -> int:
    """Return the pitch of a pitch class inside a range, closest to a reference."""
    options = [pitch for pitch in range(low, high + 1) if pitch % 12 == pc % 12]
    if not options:
        raise ValueError(f"no pitch class {pc} in {low}..{high}")
    return options[0] if near is None else min(options, key=lambda pitch: abs(pitch - near))


def voicing(pcs: list[int], low: int, high: int, previous: tuple[int, ...]) -> tuple[int, ...]:
    """Choose close pitches for the classes with the smallest motion from the last grip."""
    candidates = [
        tuple(sorted(notes))
        for notes in itertools.product(
            *[[p for p in range(low, high + 1) if p % 12 == pc] for pc in pcs]
        )
        if max(notes) - min(notes) <= 14 and len(set(notes)) == len(notes)
    ]
    if not candidates:
        return tuple(sorted(place(pc, low, high) for pc in pcs))
    reference = (
        previous if len(previous) == len(pcs) else (sum(previous) / len(previous),) * len(pcs)
    )
    return min(
        candidates,
        key=lambda notes: (sum(abs(a - b) for a, b in zip(notes, reference, strict=True)), notes),
    )


class Session:
    """Arrange one movement into rig-ready note events."""

    def __init__(self, movement: Movement):
        self.movement = movement
        self.plan = PLANS[movement.number]
        self.parts = PARTS[movement.number]
        self.rng = random.Random(6000 + movement.number)
        self.notes: list[dict] = []
        self.q = movement.quarter
        self.feel = self.plan["feel"]
        self.swing = self.plan.get("swing", 0.5)
        self.memory: dict[str, tuple[int, ...]] = {}
        _, tonic, minor = key_signature(movement.key)
        self.minor = minor
        self.drone = (
            place(tonic, 64, 71)
            if any(p % 12 == tonic for p in range(64, 72))
            else (place(tonic + 7, 64, 71))
        )

    # Timing ---------------------------------------------------------------------------
    def _swung(self, q: float) -> float:
        if self.feel != "swing":
            return q
        beat = math.floor(q + 1e-9)
        fraction = q - beat
        if fraction <= 0.5:
            fraction = fraction / 0.5 * self.swing
        else:
            fraction = self.swing + (fraction - 0.5) / 0.5 * (1 - self.swing)
        return beat + fraction

    def note(self, part, q, length, midi, velocity, *, voice="", jitter=0.004, **controls):
        """Record one event at a position in quarter notes, clipped to the delivery."""
        member = MEMBERS[part]
        onset = max(0.0, self._swung(q) * self.q + self.rng.uniform(-jitter, jitter))
        seconds = min(length * self.q, self.movement.duration - onset - 0.06)
        if seconds < 0.02:
            return
        event = dict(
            member=member,
            time=round(onset, 6),
            duration=round(seconds, 6),
            midi=int(midi),
            velocity=round(max(0.02, min(0.98, velocity)), 5),
        )
        if part == SN:
            event["voice"] = "snare"
        elif voice:
            event["voice"] = voice
        event.update(controls)
        self.notes.append(event)

    def strum(self, part, q, length, pitches, velocity, *, down=True, spread=0.012, **controls):
        """Spread a chord across strings like a pick moving through them."""
        order = list(pitches) if down else list(reversed(pitches))
        for index, pitch in enumerate(order):
            shade = 1 - 0.04 * index if down else 0.8 + 0.04 * index
            self.note(
                part, q + index * spread / self.q, length, pitch, velocity * shade, **controls
            )

    # Roles ----------------------------------------------------------------------------
    def role(self, part: str, bar: Bar) -> str | None:
        """Return lead, solo, comp, or None when the part is silent in this bar."""
        if part not in self.parts:
            return None
        spec = self.plan["sections"].get(bar.section.name, {})
        if bar.local < spec.get("enter", {}).get(part, 0):
            return None
        if "only" in spec and part not in spec["only"] and part != spec.get("solo"):
            return None
        if part in spec.get("tacet", ()):
            return None
        if "trade" in spec:
            turn = spec["turn"]
            current = spec["trade"][(bar.local // turn) % len(spec["trade"])]
            if part in spec["trade"]:
                return "solo" if part == current else None
        if part in spec.get("lead", ()):
            return "lead"
        if spec.get("solo") == part:
            return "solo"
        return "comp"

    def style(self, part: str, bar: Bar) -> str:
        """Return the part's chosen feel for this bar, including backing changes."""
        spec = self.plan["sections"].get(bar.section.name, {})
        if part in spec.get("style", {}):
            return spec["style"][part]
        backing = (spec.get("solo") or spec.get("lead")) and part in self.plan.get("backing", {})
        if backing and part not in spec.get("lead", ()) and spec.get("solo") != part:
            return self.plan["backing"][part]
        return self.plan["style"][part]

    def head_bar(self, bar: Bar):
        """Return the head bar a lead plays here, repeating a short head if needed."""
        spec = self.plan["sections"].get(bar.section.name, {})
        letter = spec.get("head") or bar.section.name[0]
        head = self.movement.heads[letter]
        return head[bar.local % len(head)]

    # Shared harmony helpers --------------------------------------------------------------
    def scale(self, item: Chord, following: Chord) -> set[int]:
        """Return the improviser's chord scale, darkening dominants that resolve to minor."""
        intervals = SCALES[item.quality]
        if (
            item.quality == "7"
            and following.quality in ("m", "m6", "m7")
            and (following.root - item.root) % 12 == 5
        ):
            intervals = ALTERED
        return {(item.root + interval) % 12 for interval in intervals}

    def grip(self, item: Chord, jazz: bool) -> tuple[int, ...]:
        """Return a guitar grip with a low root between E2 and Eb3."""
        root = place(item.root, 40, 51)
        shape = (JAZZ if jazz else FOLK)[item.quality]
        return tuple(pitch for pitch in (root + interval for interval in shape) if pitch <= 72)

    def upper(self, part: str, item: Chord, low: int, high: int, size: int = 3) -> tuple[int, ...]:
        """Voice-lead three or four upper chord tones for piano or banjo comping."""
        tones = list(item.tones)
        order = [tones[1], tones[2], 0] if len(tones) == 3 else [tones[1], tones[3], tones[2], 0]
        pcs = [(item.root + interval) % 12 for interval in order[:size]]
        previous = self.memory.get(part + str(size), tuple(range(low + 4, low + 4 + size)))
        result = voicing(pcs, low, high, previous)
        self.memory[part + str(size)] = result
        return result

    def shell(self, item: Chord) -> tuple[int, ...]:
        """Return a left-hand third-and-seventh shell between Bb2 and D4."""
        tones = item.tones
        pcs = [(item.root + tones[1]) % 12, (item.root + tones[-1]) % 12]
        previous = self.memory.get("shell", (52, 58))
        result = voicing(pcs, 46, 62, previous)
        self.memory["shell"] = result
        return result

    def bass_root(self, item: Chord, near: float = 40) -> int:
        """Return the double bass root in its lower octave."""
        return place(item.root, 28, 50, near)

    # Improvisation -------------------------------------------------------------------
    def cells(self, bar: Bar, density: float) -> list[float]:
        """Choose onset offsets for one bar of a solo line."""
        rng = self.rng
        onsets: list[float] = []
        if self.feel == "compound":
            for pulse in range(int(bar.length / 1.5 + 1e-6)):
                pick = rng.random()
                cell = (
                    (0, 0.5, 1.0)
                    if pick < density * 0.7
                    else (0, 1.0)
                    if pick < 0.55 + density * 0.2
                    else (0,)
                    if pick < 0.85
                    else (0.5, 1.0)
                )
                onsets += [pulse * 1.5 + offset for offset in cell]
            return onsets
        if self.feel == "seven":
            start = 0.0
            for group in (2, 2, 3):
                cell = [i * 0.5 for i in range(group)] if rng.random() < density else [0.0]
                onsets += [start + offset for offset in cell]
                start += group * 0.5
            return onsets
        for beat in range(int(bar.length + 1e-6)):
            pick = rng.random()
            if pick < density * 0.75:
                cell = (0, 0.5)
            elif pick < density * 0.75 + 0.08 and self.feel == "swing":
                cell = (0, 1 / 3, 2 / 3)
            elif pick < 0.8:
                cell = (0,)
            elif pick < 0.9:
                cell = (0.5,)
            else:
                cell = ()
            onsets += [beat + offset for offset in cell]
        return onsets

    def improvise(self, part, bars, low, high, density, *, quote=None, phrases=(2, 4)):
        """Return a seeded phrase-shaped solo as (quarter, length, pitch, weight) tuples."""
        rng = self.rng
        line = []
        pitch = (low + high) // 2
        direction = 1
        phrase_left = 0
        quoted = 0
        if quote:
            for index, bar in enumerate(bars[: len(quote)]):
                for offset, length, written in quote[index]:
                    if written is None:
                        continue
                    sounding = written
                    while sounding > high:
                        sounding -= 12
                    while sounding < low:
                        sounding += 12
                    line.append((bar.start + offset / 2, length / 2 * 0.94, sounding, 1.0))
                    pitch = sounding
            quoted = len(quote)
        for index, bar in enumerate(bars):
            if index < quoted:
                continue
            if phrase_left <= 0:
                phrase_left = rng.choice(phrases)
                rest = rng.choice((1, 1, 2)) * (1.5 if self.feel == "compound" else 1)
                rest = rest * 0.5 if self.feel == "seven" else rest
            else:
                rest = 0.0
            phrase_left -= 1
            onsets = [offset for offset in self.cells(bar, density) if offset >= rest]
            for position, offset in enumerate(onsets):
                item = bar.chord_at(offset)
                strong = abs(offset - round(offset)) < 1e-6 and (
                    self.feel != "compound" or abs(offset % 1.5) < 1e-6
                )
                tones = item.pcs()
                scale = self.scale(item, bar.following) | tones
                if pitch >= high - 2:
                    direction = -1
                elif pitch <= low + 2:
                    direction = 1
                elif rng.random() < 0.22:
                    direction = -direction
                pool = tones if strong else scale
                step = 1
                if rng.random() < 0.14:
                    step = 3
                candidate = pitch + direction * step
                while candidate % 12 not in pool and low <= candidate <= high:
                    candidate += direction
                if not low <= candidate <= high:
                    direction = -direction
                    candidate = place(
                        min(pool, key=lambda pc: abs(pc - pitch % 12)), low, high, pitch
                    )
                nxt = onsets[position + 1] if position + 1 < len(onsets) else bar.length
                if position + 1 == len(onsets) and rng.random() < 0.35:
                    target = bar.following.root
                    candidate = place(target, low, high, candidate) + rng.choice((-1, 1))
                    candidate = min(high, max(low, candidate))
                length = max(0.2, (nxt - offset) * 0.92)
                if phrase_left == 0 and position + 1 == len(onsets):
                    length = min(length + 0.6, 2.0)
                weight = (1.0 if strong else 0.84) * rng.uniform(0.92, 1.04)
                line.append((bar.start + offset, length, candidate, weight))
                pitch = candidate
        return line

    # Parts ---------------------------------------------------------------------------
    def piano(self, bar: Bar, role: str):
        """Play Juniper Pell's head, solo or comp for one bar."""
        style = self.style(P, bar)
        level = bar.level
        if role == "lead":
            lift = 12 if P in self.plan["sections"].get(bar.section.name, {}).get("high", ()) else 0
            for offset, length, pitch in self.head_bar(bar):
                if pitch is not None:
                    self.note(
                        P,
                        bar.start + offset / 2,
                        length / 2 * 0.95,
                        pitch + lift,
                        level * 0.98,
                        voice="head",
                    )
            self.piano_left(bar, style, level * 0.72)
            return
        if role == "solo":
            if not hasattr(self, "_solo_cache") or self._solo_cache[0] != (P, bar.section.name):
                bars = [b for b in self.bars if b.section is bar.section]
                density = {"compound": 0.45, "seven": 0.55}.get(self.feel, 0.62)
                if self.movement.number in (7, 12):
                    density = 0.3
                line = self.improvise(P, bars, 62, 86, density)
                self._solo_cache = ((P, bar.section.name), line)
            for start, length, pitch, weight in self._solo_cache[1]:
                if bar.start <= start < bar.start + bar.length:
                    self.note(P, start, length, pitch, level * 0.95 * weight, voice="solo")
            self.piano_left(bar, style, level * 0.66)
            return
        self.piano_comp(bar, style, level * 0.78)

    def piano_left(self, bar: Bar, style: str, level: float):
        """Accompany the piano's own right hand in the track's chosen feel."""
        for start, length, item in bar.chords:
            if style == "stride":
                for beat in range(int(length)):
                    if beat % 2 == 0:
                        self.note(
                            P,
                            bar.start + start + beat,
                            0.9,
                            place(item.root, 36, 47),
                            level,
                            voice="left",
                        )
                    else:
                        for pitch in self.shell(item):
                            self.note(
                                P, bar.start + start + beat, 0.45, pitch, level * 0.8, voice="left"
                            )
            elif style in ("waltz", "blues", "seven"):
                self.note(
                    P,
                    bar.start + start,
                    min(length, 1.5) * 0.9,
                    place(item.root, 36, 47),
                    level,
                    voice="left",
                )
                for pitch in self.shell(item):
                    self.note(P, bar.start + start + 1.0, 0.5, pitch, level * 0.7, voice="left")
            elif style in ("pad", "drips", "sparse"):
                for pitch in (place(item.root, 36, 47), *self.shell(item)):
                    self.note(
                        P,
                        bar.start + start,
                        length * 0.96,
                        pitch,
                        level * 0.75,
                        voice="left",
                        pedal=True,
                    )
            else:
                for pitch in self.shell(item):
                    self.note(
                        P,
                        bar.start + start,
                        min(length, 2) * 0.55,
                        pitch,
                        level * 0.85,
                        voice="left",
                    )

    def piano_comp(self, bar: Bar, style: str, level: float):
        """Comp under another lead in the track's chosen piano feel."""
        rng = self.rng
        if style == "stride":
            self.piano_left(bar, "stride", level)
            return
        if style == "shell":
            patterns = ((0.0, 1.5), (0.0,), (1.5, 3.5), (0.0, 2.5), (-0.5, 2.0))
            for start, length, item in bar.chords:
                pattern = rng.choice(patterns[:3] if length < 4 else patterns)
                for hit in pattern:
                    if hit >= length:
                        continue
                    if hit < 0 and bar.local == 0:
                        continue
                    pitches = (*self.shell(item), *self.upper(P, item, 63, 76, 2))
                    for pitch in pitches:
                        self.note(
                            P,
                            bar.start + start + hit,
                            0.55,
                            pitch,
                            level * rng.uniform(0.85, 1.0),
                            voice="comp",
                        )
            return
        if style == "waltz":
            item = bar.chords[0][2]
            self.note(P, bar.start, 0.9, place(item.root, 38, 49), level, voice="comp")
            for beat in (1, 2):
                for pitch in self.upper(P, bar.chord_at(beat), 57, 72):
                    self.note(P, bar.start + beat, 0.42, pitch, level * 0.72, voice="comp")
            return
        if style in ("pad", "sparse"):
            for start, length, item in bar.chords:
                if style == "sparse" and bar.local % 2:
                    continue
                span = length * (2 if style == "sparse" else 1)
                pitches = (place(item.root, 40, 51), *self.upper(P, item, 55, 70, 3))
                for pitch in pitches:
                    self.note(
                        P,
                        bar.start + start,
                        span * 0.96,
                        pitch,
                        level * 0.62,
                        voice="pad",
                        pedal=True,
                    )
            return
        if style == "drips":
            # Answers sit in the bar's last pulse, every other bar, high and soft.
            if bar.local % 2 == 1:
                item = bar.chord_at(1.5)
                tones = sorted(self.upper(P, item, 74, 88, 3), reverse=True)
                for index, pitch in enumerate(tones):
                    self.note(
                        P, bar.start + 1.5 + index * 0.5, 0.6, pitch, level * 0.7, voice="drip"
                    )
            return
        if style == "blues":
            for pulse in range(4):
                item = bar.chord_at(pulse * 1.5)
                if pulse % 2 == 0:
                    self.note(
                        P,
                        bar.start + pulse * 1.5,
                        1.4,
                        place(item.root, 36, 47),
                        level * 0.85,
                        voice="comp",
                    )
                for eighth in (0.5, 1.0):
                    for pitch in self.upper(P, item, 58, 72):
                        self.note(
                            P,
                            bar.start + pulse * 1.5 + eighth,
                            0.4,
                            pitch,
                            level * (0.6 if eighth == 0.5 else 0.72),
                            voice="comp",
                        )
            return
        if style == "seven":
            item = bar.chords[0][2]
            self.note(P, bar.start, 0.9, place(item.root, 38, 49), level * 0.85, voice="comp")
            for hit in (1.0, 2.0):
                for pitch in self.upper(P, item, 58, 72):
                    self.note(
                        P,
                        bar.start + hit,
                        0.35,
                        pitch,
                        level * (0.65 if hit == 1.0 else 0.8),
                        voice="comp",
                    )
            return
        raise ValueError(f"unknown piano style {style}")

    def banjo_pitches(self, item: Chord) -> tuple[int, int, int]:
        """Return low, middle and high roll strings for a chord, below the drone."""
        low = place(item.root, 50, 61)
        tones = sorted(self.upper(BJ, item, 55, 70, 3))
        return low, tones[1], tones[2]

    def roll(self, bar: Bar, level: float, *, offsets=None, pattern=None, voice="roll"):
        """Play a forward roll of eighths over the chord and the fifth-string drone."""
        count = round(bar.length * 2)
        pattern = pattern or (0, 1, 2, 3, 1, 2, 0, 3, 1, 2)
        positions = offsets if offsets is not None else [i * 0.5 for i in range(count)]
        for index, offset in enumerate(positions):
            low, mid, high = self.banjo_pitches(bar.chord_at(offset))
            pitch = (low, mid, high, self.drone)[pattern[index % len(pattern)]]
            accent = 1.0 if abs(offset - round(offset)) < 1e-6 else 0.78
            self.note(BJ, bar.start + offset, 0.9, pitch, level * accent, voice=voice)

    def banjo(self, bar: Bar, role: str):
        """Play Rook Halliday's head, break or comp for one bar."""
        style = self.style(BJ, bar)
        level = bar.level
        if role == "lead":
            if style == "harmonic":
                for offset, length, pitch in self.head_bar(bar):
                    if pitch is not None:
                        self.note(
                            BJ,
                            bar.start + offset / 2,
                            length / 2,
                            self.fit(BJ, pitch - 24),
                            level * 0.95,
                            voice="head",
                            articulation="harmonic",
                        )
                return
            self.melody_with_rolls(
                bar,
                [(offset / 2, length / 2, pitch) for offset, length, pitch in self.head_bar(bar)],
                level,
            )
            return
        if role == "solo":
            if (
                self.movement.number in (6, 8)
                and "trade" in self.plan["sections"][bar.section.name]
            ):
                density = 0.5
            else:
                density = 0.35
            line = self.solo_line(BJ, bar, 55, 74, density)
            self.melody_with_rolls(
                bar,
                [(s - bar.start, length, pitch) for s, length, pitch, _ in line],
                level,
                written=False,
            )
            return
        self.banjo_comp(bar, style, level * 0.7)

    def fit(self, part: str, pitch: int) -> int:
        """Fold a pitch into the instrument's playable range."""
        low, high = RANGES[part]
        while pitch < low:
            pitch += 12
        while pitch > high:
            pitch -= 12
        return pitch

    def melody_with_rolls(self, bar: Bar, melody, level: float, *, written: bool = True):
        """Pick the melody on its beats and fill longer notes with soft roll strings."""
        for offset, length, pitch in melody:
            if pitch is None:
                continue
            sounding = self.fit(BJ, pitch - 12) if written else pitch
            self.note(
                BJ,
                bar.start + offset,
                max(length, 0.5) * 0.95,
                sounding,
                level,
                voice="head" if written else "solo",
            )
            step = 0.5
            fill = offset + step
            while fill < offset + length - 1e-6:
                _, mid, high = self.banjo_pitches(bar.chord_at(fill))
                options = [p for p in (mid, high, self.drone) if p != sounding]
                choice = options[round(fill * 2) % len(options)]
                self.note(BJ, bar.start + fill, 0.5, choice, level * 0.52, voice="fill")
                fill += step

    def banjo_comp(self, bar: Bar, style: str, level: float):
        """Roll, chop or clawhammer under another lead."""
        if style == "roll":
            self.roll(bar, level)
        elif style == "roll3":
            self.roll(bar, level * 0.8, pattern=(0, 1, 2, 3, 2, 1))
        elif style == "roll5":
            self.roll(bar, level, pattern=(0, 1, 3, 0, 2, 3, 1, 3, 2, 3))
        elif style == "roll7":
            self.roll(bar, level, pattern=(0, 3, 1, 3, 2, 1, 3))
        elif style == "chop":
            for beat in range(int(bar.length)):
                accent = 1.0 if beat % 2 else 0.8
                pitches = self.upper(BJ, bar.chord_at(beat), 57, 72)
                self.strum(
                    BJ,
                    bar.start + beat,
                    0.3,
                    pitches,
                    level * accent,
                    spread=0.008,
                    articulation="staccato",
                )
        elif style == "clawhammer":
            for pulse in range(int(bar.length / 1.5 + 1e-6)):
                item = bar.chord_at(pulse * 1.5)
                low, mid, high = self.banjo_pitches(item)
                start = bar.start + pulse * 1.5
                self.note(BJ, start, 0.6, (high, low)[pulse % 2], level)
                self.strum(BJ, start + 0.5, 0.4, (low, mid, high), level * 0.55, spread=0.006)
                self.note(BJ, start + 1.0, 0.5, self.drone, level * 0.6)
        elif style == "fills":
            chorus_bar = bar.local % 12
            if chorus_bar >= 8:
                self.roll(bar, level * 0.85, pattern=(2, 1, 0, 3, 1, 0))
            elif chorus_bar % 4 == 1:
                low, mid, _ = self.banjo_pitches(bar.chords[0][2])
                self.note(BJ, bar.start + 4.5, 0.6, mid, level * 0.8)
                self.note(BJ, bar.start + 5.0, 0.9, low, level * 0.8)
        elif style == "harmonic":
            if bar.local % 2 == 0:
                low, mid, high = self.banjo_pitches(bar.chords[0][2])
                for index, pitch in enumerate((mid, high)):
                    self.note(
                        BJ,
                        bar.start + index * 0.75,
                        2.5,
                        pitch - 12 if pitch - 12 >= 50 else pitch,
                        level * 0.75,
                        articulation="harmonic",
                    )
        else:
            raise ValueError(f"unknown banjo style {style}")

    def solo_line(self, part: str, bar: Bar, low: int, high: int, density: float, quote=None):
        """Return this bar's slice of a section-long improvised line."""
        key = (part, bar.section.name)
        cache = getattr(self, "_lines", {})
        if key not in cache:
            bars = [b for b in self.bars if b.section is bar.section]
            if "trade" in self.plan["sections"].get(bar.section.name, {}):
                bars = [b for b in bars if self.role(part, b) == "solo"]
            cache[key] = self.improvise(part, bars, low, high, density, quote=quote)
            self._lines = cache
        return [item for item in cache[key] if bar.start <= item[0] < bar.start + bar.length]

    def guitar(self, bar: Bar, role: str):
        """Play Marlo Fennick's head, solo or comp for one bar."""
        style = self.style(G, bar)
        level = bar.level
        slides = self.movement.number == 9
        if role == "lead":
            for index, (offset, length, pitch) in enumerate(self.head_bar(bar)):
                if pitch is None:
                    continue
                controls = {}
                if length >= 3 and (slides or index % 3 == 0):
                    controls = dict(glide_from=self.fit(G, pitch - 12) - 2, glide_seconds=0.09)
                self.note(
                    G,
                    bar.start + offset / 2,
                    length / 2 * 0.95,
                    self.fit(G, pitch - 12),
                    level * 1.05,
                    voice="head",
                    **controls,
                )
            return
        if role == "solo":
            quote = self.movement.heads.get("A")
            density = {"compound": 0.5, "seven": 0.55}.get(self.feel, 0.58)
            if self.movement.number in (7, 12):
                density = 0.32
            for start, length, pitch, weight in self.solo_line(
                G, bar, 50, 74, density, quote=quote[:2] if quote else None
            ):
                controls = (
                    dict(glide_from=pitch - 2, glide_seconds=0.08) if slides and length >= 1 else {}
                )
                self.note(
                    G,
                    start,
                    length,
                    self.fit(G, pitch) if pitch > 76 else pitch,
                    level * 1.02 * weight,
                    voice="solo",
                    **controls,
                )
            return
        self.guitar_comp(bar, style, level * 0.74)

    def guitar_comp(self, bar: Bar, style: str, level: float):
        """Strum, pick or chop under another lead."""
        if style in ("boomchick", "waltzpick"):
            beats = int(bar.length)
            for beat in range(beats):
                item = bar.chord_at(beat)
                grip = self.grip(item, False)
                if style == "waltzpick":
                    if beat == 0:
                        root = grip[0] if bar.local % 2 == 0 else grip[1]
                        self.note(G, bar.start, 0.95, root, level)
                    else:
                        self.strum(G, bar.start + beat, 0.6, grip[2:], level * 0.7, spread=0.004)
                    continue
                if beat % 2 == 0:
                    root = grip[0] if (beat // 2 + bar.local) % 2 == 0 else grip[1]
                    self.note(G, bar.start + beat, 0.9, root, level)
                else:
                    self.strum(G, bar.start + beat, 0.45, grip[1:], level * 0.82)
            return
        if style == "pompe":
            for beat in range(int(bar.length)):
                grip = self.grip(bar.chord_at(beat), True)
                if beat % 2:
                    self.strum(
                        G, bar.start + beat, 0.22, grip, level, spread=0.007, articulation="muted"
                    )
                    self.strum(
                        G,
                        bar.start + beat - 0.5,
                        0.15,
                        grip[1:],
                        level * 0.45,
                        down=False,
                        spread=0.005,
                        articulation="ghost",
                    )
                else:
                    self.strum(G, bar.start + beat, 0.45, grip, level * 0.8, spread=0.009)
            return
        if style == "arpeggio":
            pattern = (0, 2, 3, -1, 3, 2)
            for pulse in range(int(bar.length / 1.5 + 1e-6)):
                grip = self.grip(bar.chord_at(pulse * 1.5), False)
                for index, choice in enumerate(pattern):
                    pitch = grip[min(choice, len(grip) - 1)]
                    weight = 1.0 if index == 0 else 0.72
                    self.note(G, bar.start + pulse * 1.5 + index * 0.5, 1.2, pitch, level * weight)
            return
        if style == "harmonics":
            item = bar.chords[0][2]
            grip = self.grip(item, False)
            for index, pitch in enumerate(grip[1:3]):
                self.note(
                    G,
                    bar.start + index * 0.5,
                    bar.length * 0.9,
                    pitch,
                    level * 0.8,
                    articulation="harmonic",
                )
            return
        if style == "chop5":
            for hit, weight in ((0, 1.0), (1.5, 0.75), (3.0, 0.9), (4.0, 0.7)):
                grip = self.grip(bar.chord_at(hit), False)
                self.strum(
                    G,
                    bar.start + hit,
                    0.35,
                    grip[1:],
                    level * weight,
                    articulation="muted" if weight < 0.8 else "normal",
                )
            return
        if style == "chop7":
            for hit, weight in ((0, 1.0), (1.0, 0.72), (2.0, 0.88)):
                grip = self.grip(bar.chord_at(hit), False)
                self.strum(G, bar.start + hit, 0.3, grip[1:] if hit else grip, level * weight)
            return
        if style == "blues":
            item = bar.chords
            for pulse in range(4):
                current = bar.chord_at(pulse * 1.5)
                root = place(current.root, 40, 51)
                top = root + (7, 9, 10, 9)[pulse] if current.quality == "7" else root + 7
                for offset, length in ((0.0, 1.0), (1.0, 0.45)):
                    pitches = (
                        root,
                        top if offset == 0 else root + 9 if current.quality == "7" else root + 7,
                    )
                    for pitch in pitches:
                        self.note(
                            G,
                            bar.start + pulse * 1.5 + offset,
                            length,
                            pitch,
                            level * (0.9 if offset == 0 else 0.7),
                            articulation="muted",
                        )
            del item
            return
        raise ValueError(f"unknown guitar style {style}")

    def washboard(self, bar: Bar, role: str):
        """Play Tansy Burl's pattern, or a feature phrase when soloing."""
        level = bar.level * 0.9
        if role == "solo":
            self.washboard_solo(bar, level)
            return
        style = self.style(W, bar)
        rng = self.rng
        tap, scrape, long_scrape, bell = 69, 73, 74, 56
        if style == "train":
            for eighth in range(int(bar.length * 2)):
                offset = eighth * 0.5
                if offset in (1.0, 3.0):
                    self.note(W, bar.start + offset, 0.3, scrape, level)
                else:
                    self.note(
                        W, bar.start + offset, 0.2, tap, level * (0.62 if eighth % 2 else 0.8)
                    )
        elif style == "swing":
            for offset, stroke, weight in (
                (0, tap, 0.8),
                (1, scrape, 1.0),
                (1.5, tap, 0.55),
                (2, tap, 0.8),
                (3, scrape, 1.0),
                (3.5, tap, 0.55),
            ):
                self.note(W, bar.start + offset, 0.28, stroke, level * weight)
        elif style == "rainscrape":
            for beat in range(4):
                self.note(W, bar.start + beat, 0.4, scrape, level * (0.95 if beat % 2 else 0.7))
                self.note(W, bar.start + beat + 0.5, 0.15, tap, level * rng.uniform(0.35, 0.55))
        elif style == "rain":
            for eighth in range(int(bar.length * 2)):
                if rng.random() < 0.3:
                    self.note(
                        W,
                        bar.start + eighth * 0.5 + rng.uniform(0, 0.12),
                        0.2,
                        tap,
                        level * rng.uniform(0.4, 0.7),
                    )
            if bar.local % 8 == 7:
                self.note(W, bar.start + 1.5, 0.9, long_scrape, level * 0.55)
        elif style == "waltz":
            self.note(W, bar.start, 0.2, tap, level * 0.6)
            for beat in (1, 2):
                self.note(W, bar.start + beat, 0.35, scrape, level * (0.85 if beat == 1 else 0.7))
        elif style == "five":
            for offset, stroke, length, weight in (
                (0, long_scrape, 1.2, 0.9),
                (1.5, tap, 0.2, 0.6),
                (2.0, tap, 0.2, 0.5),
                (3.0, scrape, 0.4, 0.85),
                (4.0, tap, 0.2, 0.6),
            ):
                self.note(W, bar.start + offset, length, stroke, level * weight)
        elif style == "gust7":
            for offset, stroke, length, weight in (
                (0, long_scrape, 0.85, 0.9),
                (1.0, tap, 0.2, 0.6),
                (2.0, scrape, 0.4, 0.8),
                (3.0, tap, 0.2, 0.5),
            ):
                self.note(W, bar.start + offset, length, stroke, level * weight)
        else:
            raise ValueError(f"unknown washboard style {style}")
        if style in ("train", "swing", "waltz", "five") and bar.local % 8 == 7:
            self.note(
                W,
                bar.start + bar.length - 1.0,
                0.6,
                bell,
                level * 0.7,
            )

    def washboard_solo(self, bar: Bar, level: float):
        """Phrase taps, scrapes and the cup bell as a call and response."""
        rng = self.rng
        tap, scrape, long_scrape, bell = 69, 73, 74, 56
        step = 1.5 if self.feel == "compound" else 0.5 if self.feel == "seven" else 1.0
        beats = round(bar.length / step)
        answer = bar.local % 2 == 1
        for beat in range(beats):
            start = bar.start + beat * step
            if answer and beat == beats - 1:
                self.note(W, start, 0.8, bell, level * 0.9)
                continue
            pick = rng.random()
            if pick < 0.3:
                for index in range(3 if self.feel == "compound" else 2):
                    self.note(
                        W,
                        start + index * (0.5 if self.feel != "seven" else 0.25),
                        0.15,
                        tap,
                        level * (1.0 - 0.15 * index),
                    )
            elif pick < 0.52:
                self.note(W, start, 0.35, scrape, level * 0.95)
            elif pick < 0.66:
                self.note(W, start, min(step * 0.9, 1.0), long_scrape, level * 0.85)
            elif pick < 0.85:
                for index in range(3):
                    self.note(
                        W,
                        start + index * step / 3,
                        0.12,
                        tap,
                        level * (0.9 if index == 0 else 0.65),
                    )
            else:
                self.note(W, start, 0.2, tap, level * 0.8)

    def cajon(self, bar: Bar, role: str):
        """Play Ossie Crane's cajon pattern, or a trade phrase when soloing."""
        style = self.style(CJ, bar)
        level = bar.level * 0.9
        bass, slap, tip = 36, 38, 37
        if role == "solo":
            # Trades and breaks: the low tone answers the board with rolling bass strokes.
            for beat in range(int(bar.length / (1.5 if self.feel == "compound" else 1))):
                step = 1.5 if self.feel == "compound" else 1.0
                start = bar.start + beat * step
                self.note(
                    CJ,
                    start,
                    0.4,
                    bass if beat % 2 == 0 else slap,
                    level * (1.0 if beat == 0 else 0.8),
                )
                self.note(CJ, start + step / 2, 0.3, tip, level * 0.55)
                if bar.local % 2 == 1 and beat == int(bar.length / step) - 1:
                    for index in range(3):
                        self.note(
                            CJ, start + index * step / 3, 0.3, bass, level * (0.6 + 0.12 * index)
                        )
            return
        hits: tuple = ()
        if style == "backbeat":
            hits = (
                (0, bass, 1.0),
                (0.5, tip, 0.4),
                (1, slap, 0.9),
                (1.5, tip, 0.35),
                (2.5, bass, 0.7),
                (3, slap, 0.95),
                (3.5, tip, 0.4),
            )
        elif style == "waltz":
            hits = ((0, bass, 1.0), (1, tip, 0.45), (2, slap, 0.6))
        elif style == "six":
            hits = (
                (0, bass, 0.9),
                (0.5, tip, 0.35),
                (1.0, tip, 0.3),
                (1.5, slap, 0.65),
                (2.5, tip, 0.35),
            )
        elif style == "five":
            hits = (
                (0, bass, 1.0),
                (1.0, tip, 0.4),
                (1.5, slap, 0.8),
                (2.5, tip, 0.4),
                (3.0, bass, 0.75),
                (4.0, slap, 0.85),
            )
        elif style == "twelve":
            hits = tuple(
                item
                for pulse in range(4)
                for item in (
                    (
                        pulse * 1.5,
                        bass if pulse % 2 == 0 else slap,
                        1.0 if pulse % 2 == 0 else 0.85,
                    ),
                    (pulse * 1.5 + 1.0, tip, 0.45),
                )
            )
        elif style == "thunder":
            section = bar.section.name
            if section.startswith(("Intro", "Break")):
                # Rolls of low strokes swell and recede over two bars; no single loud hit.
                if bar.local % 2 == 0:
                    for index in range(10):
                        swell = math.sin(math.pi * (index + 0.5) / 10)
                        self.note(
                            CJ, bar.start + index * 0.4, 0.5, bass, level * (0.35 + 0.6 * swell)
                        )
                else:
                    self.note(CJ, bar.start + 2.0, 0.6, slap, level * 0.5)
            elif bar.local % 8 == 7:
                self.note(CJ, bar.start + 3.0, 0.8, bass, level * 0.85)
                self.note(CJ, bar.start + 3.5, 0.6, bass, level * 0.7)
            return
        else:
            raise ValueError(f"unknown cajon style {style}")
        for offset, stroke, weight in hits:
            self.note(
                CJ, bar.start + offset, 0.4, stroke, level * weight * self.rng.uniform(0.94, 1.04)
            )

    def snare(self, bar: Bar, role: str):
        """Play Ossie Crane's brushes, or a trade phrase when soloing."""
        style = self.style(SN, bar)
        level = bar.level * 0.85
        tap, accent, rim, sweep = 38, 40, 37, 39
        if role == "solo":
            for beat in range(round(bar.length * 2)):
                offset = beat * 0.5
                if self.rng.random() < 0.6 or beat == 0:
                    self.note(
                        SN,
                        bar.start + offset,
                        0.3,
                        accent if beat in (0, 4) else tap,
                        level * (0.95 if beat == 0 else 0.7),
                    )
            self.note(SN, bar.start, bar.length * 0.95, sweep, level * 0.5)
            return
        if style == "sweep":
            for half in range(2):
                self.note(SN, bar.start + half * 2, 1.9, sweep, level * 0.7)
                self.note(SN, bar.start + half * 2 + 1, 0.3, tap, level * 0.75)
        elif style == "bebop":
            for half in range(2):
                self.note(SN, bar.start + half * 2, 1.9, sweep, level * 0.65)
                self.note(SN, bar.start + half * 2 + 1, 0.3, tap, level * 0.8)
            for beat in range(4):
                if self.rng.random() < 0.16:
                    self.note(SN, bar.start + beat + 0.5, 0.2, tap, level * 0.45)
            if bar.local % 8 == 7:
                self.note(SN, bar.start + 3, 0.3, rim, level * 0.75)
        elif style == "ballad":
            self.note(SN, bar.start, bar.length * 0.95, sweep, level * 0.6)
            if bar.local % 2 == 0:
                self.note(SN, bar.start, 0.3, tap, level * 0.4)
        elif style == "seven":
            self.note(SN, bar.start, bar.length * 0.95, sweep, level * 0.55)
            for offset, weight in ((1.0, 0.6), (2.0, 0.85)):
                self.note(SN, bar.start + offset, 0.3, tap, level * weight)
        else:
            raise ValueError(f"unknown snare style {style}")

    def bass(self, bar: Bar, role: str):
        """Play Dorrie Mudd's line in the chosen feel, or a solo."""
        style = self.style(BS, bar)
        level = bar.level
        if role == "solo":
            density = 0.25 if self.feel != "swing" else 0.35
            if self.movement.number == 12:
                density = 0.18
            for start, length, pitch, weight in self.solo_line(BS, bar, 38, 60, density):
                self.note(BS, start, length, pitch, level * 1.05 * weight, voice="solo")
            return
        previous = self.memory.get("bass_note", (40,))[0]
        if style in ("two", "waltz", "compound", "pedal"):
            item = bar.chords[0][2]
            root = self.bass_root(item, previous)
            fifth = root + 7 if root + 7 <= 50 else root - 5
            if style == "two":
                if bar.local % 4 == 3 and len(bar.chords) == 1:
                    target = self.bass_root(bar.following, root)
                    walk = (
                        root,
                        root + (4 if 4 in item.tones else 3),
                        fifth,
                        target + (1 if target < root else -1),
                    )
                    for beat, pitch in enumerate(walk):
                        self.note(BS, bar.start + beat, 0.85, pitch, level * 0.85, voice="walk")
                else:
                    for start, length, current in bar.chords:
                        low = self.bass_root(current, root)
                        self.note(
                            BS,
                            bar.start + start,
                            min(1.8, length * 0.9),
                            low,
                            level,
                            voice="pocket",
                        )
                        if length >= 4:
                            self.note(
                                BS,
                                bar.start + start + 2,
                                1.8,
                                low + 7 if low + 7 <= 50 else low - 5,
                                level * 0.85,
                                voice="pocket",
                            )
            elif style == "waltz":
                self.note(
                    BS, bar.start, 1.4, root if bar.local % 2 == 0 else fifth, level, voice="pocket"
                )
                if bar.local % 8 == 7:
                    target = self.bass_root(bar.following, root)
                    self.note(
                        BS,
                        bar.start + 2,
                        0.9,
                        target + (1 if target < root else -1),
                        level * 0.7,
                        voice="walk",
                    )
            elif style == "compound":
                for pulse in range(int(bar.length / 1.5 + 1e-6)):
                    current = bar.chord_at(pulse * 1.5)
                    low = self.bass_root(current, root)
                    pitch = low if pulse % 2 == 0 else (low + 7 if low + 7 <= 50 else low - 5)
                    self.note(
                        BS,
                        bar.start + pulse * 1.5,
                        1.35,
                        pitch,
                        level * (1.0 if pulse % 2 == 0 else 0.8),
                        voice="pocket",
                    )
            else:
                tonic = self.movement.tonic
                pedal = tonic if tonic in item.pcs() and item.quality not in ("7",) else item.root
                self.note(
                    BS,
                    bar.start,
                    bar.length * 0.92,
                    place(pedal, 28, 45),
                    level * 0.9,
                    voice="pedal",
                )
            self.memory["bass_note"] = (root,)
            return
        if style == "walk":
            beats = []
            for start, length, current in bar.chords:
                beats += [(bar.start + start + beat, current) for beat in range(int(length))]
            pitch = previous
            for index, (position, current) in enumerate(beats):
                following = beats[index + 1][1] if index + 1 < len(beats) else bar.following
                if index == 0 or beats[index - 1][1] is not current:
                    pitch = self.bass_root(current, pitch)
                elif index + 1 == len(beats) or following is not current:
                    target = self.bass_root(following, pitch)
                    pitch = target + (1 if self.rng.random() < 0.5 else -1)
                else:
                    tones = sorted(current.pcs() | self.scale(current, following))
                    direction = 1 if pitch < 40 else -1 if pitch > 46 else self.rng.choice((1, -1))
                    candidate = pitch + direction
                    while candidate % 12 not in tones:
                        candidate += direction
                    pitch = candidate
                self.note(
                    BS,
                    position,
                    0.82,
                    pitch,
                    level * (1.0 if index % 2 == 0 else 0.88),
                    voice="walk",
                )
            self.memory["bass_note"] = (pitch,)
            return
        if style == "walk12":
            for pulse in range(4):
                current = bar.chord_at(pulse * 1.5)
                root = place(current.root, 28, 40)
                step = (0, 4, 7, 9)[pulse] if len(bar.chords) == 1 else (0, 4)[pulse % 2]
                self.note(
                    BS,
                    bar.start + pulse * 1.5,
                    1.3,
                    root + step,
                    level * (1.0 if pulse % 2 == 0 else 0.85),
                    voice="walk",
                )
            return
        if style in ("ostinato5", "ostinato7"):
            item = bar.chords[0][2]
            root = place(item.root, 31, 42)
            if style == "ostinato5":
                pattern = (
                    (0, 0, 0.9),
                    (1.0, 0, 0.45),
                    (1.5, 7, 0.9),
                    (2.5, 10, 0.45),
                    (3.0, 12, 0.9),
                    (4.0, 7, 0.9),
                )
            else:
                pattern = ((0, 0, 0.9), (1.0, 7, 0.9), (2.0, 12, 1.4))
            for offset, interval, length in pattern:
                pitch = root + (
                    interval if interval != 10 or 10 in item.tones or item.quality == "" else 10
                )
                self.note(
                    BS,
                    bar.start + offset,
                    length * 0.92,
                    pitch,
                    level * (1.0 if offset == 0 else 0.82),
                    voice="ostinato",
                )
            return
        raise ValueError(f"unknown bass style {style}")

    # Whole movement ------------------------------------------------------------------
    def level(self, section: Section, local: int) -> float:
        """Shape section dynamics without a master-volume pump."""
        ratio = local / max(1, section.bars - 1)
        spec = self.plan["sections"].get(section.name, {})
        name = section.name
        if "level" in spec:
            base = spec["level"]
        elif name == "Intro":
            base = 0.45 + 0.18 * ratio
        elif name.startswith("Solo"):
            base = 0.6
        elif name in ("Trades", "Break"):
            base = 0.62
        elif name == "Coda":
            base = 0.62 - 0.22 * ratio
        elif name == "Tag":
            base = 0.68
        else:
            base = 0.67
        quiet = {7: 0.82, 12: 0.78, 4: 0.9}.get(self.movement.number, 1.0)
        return base * quiet * (0.97 + 0.03 * math.sin(local * 0.7))

    def build_bars(self) -> list[Bar]:
        """Lay the metered form out in quarter notes with each bar's harmony."""
        bars = []
        position = 0.0
        metered = [section for section in self.movement.sections if section.bars]
        flat = [(section, local) for section in metered for local in range(section.bars)]
        for index, (section, local) in enumerate(flat):
            symbols = section.chords[local]
            share = self.movement.bar_quarters / len(symbols)
            if self.movement.meter == (5, 4) and len(symbols) == 2:
                share = 3.0
            chords = []
            for number, item in enumerate(symbols):
                start = number * share
                length = (
                    (self.movement.bar_quarters - start) if number == len(symbols) - 1 else share
                )
                chords.append((start, length, item))
            if index + 1 < len(flat):
                nxt_section, nxt_local = flat[index + 1]
                following = nxt_section.chords[nxt_local][0]
            else:
                following = chords[0][2]
            bars.append(
                Bar(
                    position,
                    self.movement.bar_quarters,
                    tuple(chords),
                    section,
                    local,
                    following,
                    self.level(section, local),
                )
            )
            position += self.movement.bar_quarters
        return bars

    def release(self, end: float, seconds: float):
        """Let every part that played the last section close on the final chord."""
        last = self.bars[-1]
        item = last.chords[-1][2]
        tail = seconds / self.q
        played = [part for part in self.parts if self.role(part, last) is not None]
        if P in played:
            for pitch in (place(item.root, 33, 44), *self.upper(P, item, 55, 72, 4)):
                self.note(P, end, tail * 0.9, pitch, 0.42, voice="release", pedal=True)
        if G in played:
            self.strum(G, end, tail * 0.9, self.grip(item, False), 0.45, spread=0.03)
        if BJ in played:
            low, mid, high = self.banjo_pitches(item)
            for index, pitch in enumerate((high, mid, low, self.drone)):
                self.note(
                    BJ, end + index * 0.16 / self.q, 1.5, pitch, 0.4 - 0.04 * index, voice="release"
                )
        if BS in played:
            self.note(
                BS,
                end,
                min(tail * 0.8, 4.0 / self.q),
                place(item.root, 28, 40),
                0.6,
                voice="release",
            )
        if W in played:
            self.note(W, end, 2.0 / self.q, 56, 0.45)
        if CJ in played:
            self.note(CJ, end, 0.6 / self.q, 36, 0.5)
        if SN in played:
            self.note(SN, end, 1.5 / self.q, 39, 0.35)
            self.note(SN, end, 0.4 / self.q, 40, 0.4)
        # Long releases keep a few free-time tones alive so the close never goes silent.
        moment = 2.6
        tones = {
            7: ((BJ, 57, "harmonic"), (P, 81, None), (BJ, 64, "harmonic"), (P, 76, None)),
            12: ((G, 55, "harmonic"), (P, 79, None), (G, 52, "harmonic"), (P, 84, None)),
        }
        for part, pitch, articulation in tones.get(self.movement.number, ()):
            if moment > seconds - 1.2:
                break
            controls = {"articulation": articulation} if articulation else {}
            self.note(
                part, end + moment / self.q, 2.2 / self.q, pitch, 0.3, voice="release", **controls
            )
            moment += 2.2

    def perform(self) -> list[dict]:
        """Arrange every bar, then the free-time release."""
        self.bars = self.build_bars()
        for bar in self.bars:
            for part in self.parts:
                role = self.role(part, bar)
                if role is None:
                    continue
                getattr(self, part)(bar, role)
        end = self.bars[-1].start + self.bars[-1].length
        free = [section for section in self.movement.sections if not section.bars]
        self.release(end, free[-1].seconds if free else 3.0)
        return sorted(self.notes, key=lambda note: (note["time"], note["member"], note["midi"]))


def score_text(movement: Movement) -> str:
    """Serialize a complete repeatable rig score."""
    notes = Session(movement).perform()
    num, _ = movement.meter
    lines = [
        f'title = "{movement.card["title"]}"',
        f"duration = {movement.duration}",
        f"tempo = {round(60 / movement.quarter, 4):g}",
        f"beats_per_bar = {movement.bar_quarters:g}",
        f"seed = {6000 + movement.number}",
        f'scene = "{movement.card["slug"]}"',
        f'key = "{movement.card["key"]}"',
    ]
    del num
    for note in notes:
        lines.extend(("", "[[notes]]"))
        for key, value in note.items():
            if isinstance(value, bool):
                lines.append(f"{key} = {'true' if value else 'false'}")
            elif isinstance(value, str):
                lines.append(f'{key} = "{value}"')
            else:
                lines.append(f"{key} = {value}")
    return "\n".join(lines) + "\n"


def main() -> int:
    """Generate the twelve Studio inputs, or compare them without modifying files."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--output", type=Path, default=ALBUM / "performance")
    args = parser.parse_args()
    if not args.check:
        args.output.mkdir(parents=True, exist_ok=True)
    for path in sorted((ALBUM / "tracks").glob("*.md")):
        movement = read_movement(path)
        text = score_text(movement)
        target = args.output / f"{movement.number:02}.toml"
        if args.check:
            if not target.exists() or target.read_text() != text:
                raise ValueError(f"stale performance: {target}")
        else:
            target.write_text(text)
        print(f"{target.name}: {text.count('[[notes]]')} events, {movement.duration}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
