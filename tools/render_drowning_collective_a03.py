#!/usr/bin/env python3
"""Render Drowning Collective's A-03, Buoyant, into procedural audio and an offline player archive.

Parse the eight authored track documents into bar timelines. Each `_track_N` function realizes
the takes named by that track's Band decision as note events for Iris Current's two piano
hands, Mica Low's pitched electronic bass and Pax Lilt's drum kit; the piano-derived texture
production layer follows the piano automatically. NumPy synthesizes those events from
oscillators, noise and envelopes, without samples. The same events feed the app's `undertow`
painters through `window.DC3_ALBUM`.

The Night Operator's mastering reuses the house measurement, limiter and MP3 code from
`render_coupon_seance_a03.py`: each track is brought to -16 LUFS integrated with linear gain
under a -1.5 dBTP raw ceiling, and falls back to the look-ahead true-peak limiter only when
linear gain would leave it more than 0.15 LU short. Encoded true peak stays at or below
-1.2 dBTP. Side openers (tracks 1 and 5) carry a one-second lead-in; tracks 1-3 and 5-7 carry
the album's 2, 2 and 3 second gaps as trailing room tone. Hole in the Reef's two silent bars
are the only digital silence.

Output is deterministic for the same Markdown, FFmpeg and Pillow versions. Only the archive and
cover paths under the repo root are written; scratch files go to a temporary directory that is
removed unless --keep-work is given. SELECTED_TAKES is checked against every Band decision so
the render cannot drift from the documents.
"""

from __future__ import annotations

import argparse
import base64
import bisect
import dataclasses
import gzip
import hashlib
import html
import json
import math
import random
import re
import shutil
import tempfile
import tomllib
from fractions import Fraction
from pathlib import Path

import numpy as np
import render_coupon_seance_a03 as house  # shared house mastering, measurement and MP3 code

SAMPLE_RATE = house.SAMPLE_RATE
ALBUM_ID = "A-03"
BAND = "Drowning Collective"
ALBUM_TITLE = "Buoyant"
MODEL = "anthropic/claude-opus-5-5"
HARNESS = "Claude Code"
ALBUM_DIR = Path("albums/B-02-drowning-collective/A-03-buoyant")
ARCHIVE_PATH = Path("src/clangor_visualis_machina/albums/drowning-collective-buoyant.html.gz")
COVER_PATH = Path("src/clangor_visualis_machina/artwork/drowning-collective-buoyant.jpg")
TRACK_FILES = (
    "01-borrowed-light.md",
    "02-shoal-in-sevens.md",
    "03-slack-water.md",
    "04-up-for-air.md",
    "05-lopsided-swim.md",
    "06-hole-in-the-reef.md",
    "07-three-moons-one-tide.md",
    "08-everybody-float.md",
)
# Album Mastery: a one-second lead-in opens each side; gaps of 2, 2 and 3 seconds follow
# tracks 1-3 and 5-7. Track 4 ends side A and track 8 the record, so neither has a gap.
LEAD_S = {1: 1.0, 5: 1.0}
TAIL_S = {1: 2.0, 2: 2.0, 3: 3.0, 5: 2.0, 6: 2.0, 7: 3.0}
# Linear gain is kept unless it leaves a track this far below target; then the limiter runs.
LIMITER_FALLBACK_LU = 0.15
# Raw true-peak target for linear masters: MP3 encoding has overshot a -1.5 dBTP raw peak by
# 0.4 dB on this album, so linear gain leaves more room under the -1.2 dBTP encoded ceiling.
LINEAR_TP_TARGET_RAW = -1.8
# Raw ceilings tried in turn for the limited master: MP3 encoding has overshot a -1.6 dBTP raw
# ceiling by up to 0.5 dB, so a track steps down until its encoded peak is under -1.2 dBTP.
LIMITER_CEILINGS_RAW = (-1.6, -2.0, -2.4, -2.8)
# Faint room tone keeps lead-ins and gaps from being digital silence (about -72 dBFS RMS).
ROOM_TONE = 2.5e-4
PART_FROM_CARD = {
    "acoustic piano": "piano",
    "pitched electronic bass": "bass",
    "drum kit": "drums",
}
# (round, take) per part, as each track's Band decision sets it. load_doc rejects any drift.
SELECTED_TAKES = {
    1: {"piano": (2, 2), "bass": (2, 3), "drums": (2, 1)},
    2: {"piano": (2, 2), "bass": (2, 1), "drums": (2, 3)},
    3: {"piano": (2, 1), "bass": (2, 2), "drums": (2, 2)},
    4: {"piano": (2, 1), "bass": (2, 2), "drums": (2, 2)},
    5: {"piano": (2, 1), "bass": (2, 2), "drums": (2, 1)},
    6: {"piano": (2, 2), "bass": (2, 2), "drums": (2, 1)},
    7: {"piano": (2, 2), "bass": (2, 1), "drums": (2, 2)},
    8: {"piano": (2, 1), "bass": (2, 2), "drums": (2, 2)},
}
# Per-track hall: reverb time in seconds and send scale. Up for Air closes side A with the most
# room on its side; Everybody Float's coda gets the longest hall on the record (Mastery notes).
HALL = {
    1: (1.5, 1.0),
    2: (1.1, 0.7),
    3: (1.3, 0.9),
    4: (2.4, 1.3),
    5: (1.5, 1.0),
    6: (1.3, 0.9),
    7: (1.7, 1.0),
    8: (2.2, 1.1),
}
# Form dynamics act twice. Velocity (touch, and so timbre) narrows to a soft-to-hard range;
# SECTION_DB moves the level of the whole mix, interpolated in dB from a section's first mark to
# its last and eased across section boundaries, so "p to f" is a real crescendo in loudness.
DYNAMICS = {"ppp": 0.55, "pp": 0.6, "p": 0.68, "mp": 0.76, "mf": 0.84, "f": 0.93, "ff": 1.0}
SECTION_DB = {"ppp": -13.0, "pp": -10.0, "p": -6.5, "mp": -3.0, "mf": 0.0, "f": 2.0, "ff": 3.5}
SECTION_EASE_S = 0.6
# Group starts in eighths per meter (the docs' groupings), for metric accents.
METRIC_SNAP_S = 0.02  # wider than any attack's timing looseness (at most 4 ms)
METER_GROUPS = {
    "4/4": (0, 4),
    "7/8": (0, 2, 4),
    "5/4": (0, 6),
    "9/8": (0, 2, 4, 6),
    "12/8": (0, 3, 6, 9),
    "7/4": (0, 8),
}
DYNAMIC_RE = re.compile(r"\b(ppp|pp|mp|mf|ff|p|f)\b")
# General MIDI drum numbers in the archive; the app's score normalizer maps 36/37/38/42/46.
GM = {
    "kick": 36,
    "rim": 37,
    "snare": 38,
    "hat": 42,
    "open-hat": 46,
    "ride": 51,
    "crash": 49,
    "tom-low": 45,
    "tom-mid": 47,
    "tom-high": 50,
}


class RenderError(RuntimeError):
    """Raised when a document, timeline or toolchain violates the renderer contract."""


# ---------------------------------------------------------------------------
# Markdown parsing
# ---------------------------------------------------------------------------

_LETTER_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
_LETTERS = "CDEFGAB"
_MODES = {
    "": (0, 2, 4, 5, 7, 9, 11),
    "major": (0, 2, 4, 5, 7, 9, 11),
    "m": (0, 2, 3, 5, 7, 8, 10),
    "minor": (0, 2, 3, 5, 7, 8, 10),
    "dorian": (0, 2, 3, 5, 7, 9, 10),
    "mixolydian": (0, 2, 4, 5, 7, 9, 10),
    "lydian": (0, 2, 4, 6, 7, 9, 11),
    "phrygian dominant": (0, 1, 4, 5, 7, 8, 10),
}
# Chord tones in semitones above the root: third (or suspension), fifth, seventh, extensions.
_QUALITY = {
    "": (4, 7),
    "6": (4, 7, 9),
    "7": (4, 7, 10),
    "9": (4, 7, 10, 14),
    "11": (5, 7, 10, 14),
    "13": (4, 7, 10, 14, 21),
    "13sus4": (5, 7, 10, 14, 21),
    "7sus4": (5, 7, 10),
    "7#11": (4, 7, 10, 18),
    "7#5": (4, 8, 10),
    "7#9": (4, 7, 10, 15),
    "7alt": (4, 8, 10, 13, 15),
    "7b13": (4, 7, 10, 20),
    "7b9": (4, 7, 10, 13),
    "dim7": (3, 6, 9),
    "m6": (3, 7, 9),
    "m7": (3, 7, 10),
    "m9": (3, 7, 10, 14),
    "m11": (3, 7, 10, 14, 17),
    "m7b5": (3, 6, 10),
    "maj7": (4, 7, 11),
    "maj7#11": (4, 7, 11, 18),
    "maj9": (4, 7, 11, 14),
}


@dataclasses.dataclass(frozen=True)
class Chord:
    """One chord symbol. `bass` is the slash note's pitch class, or the root."""

    name: str
    root: int
    intervals: tuple[int, ...]
    bass: int

    def pcs(self) -> tuple[int, ...]:
        """Return root and chord-tone pitch classes, root first."""
        return tuple((self.root + i) % 12 for i in (0, *self.intervals))

    def third(self) -> int:
        """Return the third (or the suspension standing in for it) as a pitch class."""
        return (self.root + self.intervals[0]) % 12

    def seventh(self) -> int:
        """Return the seventh, or the sixth when the chord has no seventh."""
        for i in self.intervals:
            if i in (9, 10, 11):
                return (self.root + i) % 12
        return (self.root + self.intervals[1]) % 12

    def fifth(self) -> int:
        """Return the fifth (perfect, diminished or augmented) as a pitch class."""
        for i in self.intervals:
            if i in (6, 7, 8):
                return (self.root + i) % 12
        return (self.root + 7) % 12


@dataclasses.dataclass(frozen=True)
class FormRow:
    """One Form row; `bars` is None for a free section with `seconds` set."""

    name: str
    bars: int | None
    seconds: float | None
    meter: str
    texture: str


@dataclasses.dataclass(frozen=True)
class Grid:
    """A core rhythm block: `cells` per bar on a 1/`step` grid, one or more bars per row."""

    meter: str
    step: int
    cells: int
    rows: dict[str, tuple[str, ...]]


@dataclasses.dataclass(frozen=True)
class Head:
    """An ABC head in eighth units: voice name ("" when single) -> bars of (midi|None, eighths)."""

    title: str
    meter: str
    voices: dict[str, tuple[tuple[tuple[int | None, int], ...], ...]]


@dataclasses.dataclass(frozen=True)
class Doc:
    """What the renderer reads from one track document.

    Attributes:
        number: Track number; title, key and meter as on the card.
        eighth_s: Seconds per eighth note at the card tempo.
        card_s: Card length in whole seconds.
        side: Record side from the card.
        form: Form rows in order; harmony gives each metered section's bars as chord lists.
        grids: Core rhythm grids keyed by meter; heads keyed by ABC title.
        takes: Band decision (round, take) per part.
        scene, label, palette: Scene block fields; palette is background, body, highlight.
    """

    number: int
    title: str
    key: str
    meter: str
    tempo: str
    eighth_s: float
    card_s: int
    side: str
    form: tuple[FormRow, ...]
    harmony: dict[str, tuple[tuple[str, ...], ...]]
    grids: dict[str, Grid]
    heads: dict[str, Head]
    takes: dict[str, tuple[int, int]]
    scene: str
    label: str
    palette: tuple[str, str, str]


def _fenced(text: str, lang: str) -> list[str]:
    """Return the bodies of every fenced block tagged `lang`, in document order."""
    return re.findall(rf"^```{lang}\s*\n(.*?)^```", text, re.S | re.M)


def _section(text: str, heading: str) -> str:
    """Return a `### heading` body up to the next level-two or level-three heading."""
    match = re.search(rf"^###\s+{re.escape(heading)}\s*$", text, re.M)
    if not match:
        raise RenderError(f"missing section {heading!r}")
    rest = text[match.end() :]
    following = re.search(r"^#{2,3}\s", rest, re.M)
    return rest[: following.start()] if following else rest


def parse_key(text: str) -> tuple[int, tuple[int, ...], dict[str, int]]:
    """Parse "D mixolydian", "Bbm" or "Ab" into tonic, scale and key-signature offsets."""
    match = re.match(r"^([A-G])([#b]?)\s*(.*)$", text.strip())
    if not match or match.group(3).strip().lower() not in _MODES:
        raise RenderError(f"unsupported key {text!r}")
    letter, accidental, mode = match.group(1), match.group(2), match.group(3).strip().lower()
    tonic = (_LETTER_PC[letter] + {"#": 1, "b": -1, "": 0}[accidental]) % 12
    scale = tuple((tonic + step) % 12 for step in _MODES[mode])
    start = _LETTERS.index(letter)
    signature: dict[str, int] = {}
    for degree, pc in enumerate(scale):
        name = _LETTERS[(start + degree) % 7]
        offset = (pc - _LETTER_PC[name] + 6) % 12 - 6
        if offset:
            signature[name] = offset
    return tonic, scale, signature


def _pc(letter: str, accidental: str) -> int:
    return (_LETTER_PC[letter] + {"#": 1, "b": -1, "": 0}[accidental]) % 12


def parse_chord(symbol: str) -> Chord | None:
    """Parse one chord symbol; `N.C.` returns None."""
    if symbol.upper().startswith("N.C"):
        return None
    body, _, bass_text = symbol.partition("/")
    match = re.match(r"^([A-G])([#b]?)(.*)$", body)
    if not match or match.group(3) not in _QUALITY:
        raise RenderError(f"unsupported chord symbol {symbol!r}")
    root = _pc(match.group(1), match.group(2))
    bass = root
    if bass_text:
        slash = re.match(r"^([A-G])([#b]?)$", bass_text)
        if not slash:
            raise RenderError(f"unsupported slash bass in {symbol!r}")
        bass = _pc(slash.group(1), slash.group(2))
    return Chord(symbol, root, _QUALITY[match.group(3)], bass)


def _parse_form(text: str) -> tuple[FormRow, ...]:
    rows = []
    for line in _section(text, "Form").splitlines():
        if not line.startswith("|") or set(line) <= set("|-: "):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if cells[0] == "Section":
            continue
        name, bars, meter, texture = cells[:4]
        if "@" in meter:
            raise RenderError("per-section tempo changes are not used on this album")
        if bars.endswith("s"):
            rows.append(FormRow(name, None, float(bars[:-1]), meter, texture))
        else:
            rows.append(FormRow(name, int(bars), None, meter, texture))
    return tuple(rows)


def _parse_harmony(text: str) -> dict[str, tuple[tuple[str, ...], ...]]:
    """Return section -> bars -> chord symbols; `%` repeats the previous bar."""
    rows: dict[str, list[tuple[str, ...]]] = {}
    aliases: dict[str, str] = {}
    current = None
    previous: tuple[str, ...] = ()
    for raw in "\n".join(_fenced(text, "chords")).splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        alias = re.match(r"^(\w+)\s*=\s*(\w+)\s*$", line)
        if alias:
            aliases[alias.group(1)] = alias.group(2)
            continue
        label = re.match(r"^(\w+)\s*\|", line)
        if label:
            current = label.group(1)
            rows.setdefault(current, [])
        if current is None:
            raise RenderError(f"harmony line has no section: {line!r}")
        for chunk in line.split("|")[1:]:
            tokens = tuple(chunk.split())
            if not tokens:
                continue
            if tokens == ("%",):
                tokens = previous
            rows[current].append(tokens)
            previous = tokens
    for alias, target in aliases.items():
        rows[alias] = list(rows[target])
    return {name: tuple(bars) for name, bars in rows.items()}


def _parse_grids(text: str) -> dict[str, Grid]:
    grids: dict[str, Grid] = {}
    for block in _fenced(text, "rhythm"):
        meta = re.search(r"meter:\s*(\d+)/(\d+)[^\n]*?step:\s*1/(\d+)", block)
        if not meta:
            raise RenderError("rhythm block without meter and step")
        numerator, denominator, step = (int(g) for g in meta.groups())
        cells = numerator * step // denominator
        rows: dict[str, tuple[str, ...]] = {}
        for line in block.splitlines():
            row = re.match(r"^\s*([a-zA-Z][\w ]*?)\s*(\|.*\|)\s*$", line)
            if not row or row.group(1).startswith("meter"):
                continue
            bars = tuple("".join(chunk.split()) for chunk in row.group(2).strip("|").split("|"))
            if any(len(bar) != cells for bar in bars):
                raise RenderError(f"rhythm row {row.group(1)!r} does not fill {cells} cells")
            rows[row.group(1)] = bars
        meter = f"{numerator}/{denominator}"
        if meter in grids:
            grids[meter].rows.update(rows)
        else:
            grids[meter] = Grid(meter, step, cells, rows)
    return grids


_ABC_TOKEN = re.compile(r"(\^\^|\^|__|_|=)?([A-Ga-gz])([,']*)(\d*)")


def _parse_head(block: str) -> Head:
    """Parse one ABC head (`L:1/8`, optional `V:` voices); accidentals hold to the bar's end."""
    fields: dict[str, str] = {}
    voices: dict[str, list[str]] = {}
    voice = ""
    for raw in block.splitlines():
        line = raw.split("%")[0].strip()
        if not line:
            continue
        field = re.match(r"^([A-Z]):\s*(.*)$", line)
        if field and field.group(1) == "V":
            voice = field.group(2).strip()
            voices.setdefault(voice, [])
            continue
        if field and not voices:
            fields[field.group(1)] = field.group(2).strip()
            continue
        voices.setdefault(voice, []).append(line)
    if fields.get("L") != "1/8":
        raise RenderError("ABC heads must use L:1/8")
    signature = parse_key(fields["K"])[2]
    numerator, denominator = (int(p) for p in fields["M"].split("/"))
    eighths = numerator * 8 // denominator
    parsed: dict[str, tuple[tuple[tuple[int | None, int], ...], ...]] = {}
    for name, lines in voices.items():
        bars = []
        for chunk in " ".join(lines).replace("|]", "|").split("|"):
            if not chunk.strip():
                continue
            held: dict[tuple[str, str], int] = {}
            notes: list[tuple[int | None, int]] = []
            for token in _ABC_TOKEN.finditer(chunk):
                accidental, letter, marks, length = token.groups()
                count = int(length) if length else 1
                if letter == "z":
                    notes.append((None, count))
                    continue
                key = (letter, marks)
                if accidental:
                    held[key] = {"^": 1, "^^": 2, "_": -1, "__": -2, "=": 0}[accidental]
                offset = held.get(key, signature.get(letter.upper(), 0))
                midi = _LETTER_PC[letter.upper()] + (60 if letter.isupper() else 72) + offset
                midi += 12 * (marks.count("'") - marks.count(","))
                notes.append((midi, count))
            if sum(n for _, n in notes) != eighths:
                raise RenderError(f"ABC bar does not fill {fields['M']}: {chunk.strip()!r}")
            bars.append(tuple(notes))
        parsed[name] = tuple(bars)
    return Head(fields["T"], fields["M"], parsed)


def _parse_takes(text: str) -> dict[str, tuple[int, int]]:
    takes = {}
    for match in re.finditer(
        r"^- .*?—\s*(.+?):\s*Round (\d), Take (\d)", _section(text, "Band decision"), re.M
    ):
        part = PART_FROM_CARD.get(match.group(1).strip())
        if part is None:
            raise RenderError(f"unknown part in Band decision: {match.group(1)!r}")
        takes[part] = (int(match.group(2)), int(match.group(3)))
    return takes


def load_doc(path: Path) -> Doc:
    """Read one track document into a `Doc`, rejecting any drift from SELECTED_TAKES."""
    text = path.read_text(encoding="utf-8")
    card = tomllib.loads(_fenced(text, "toml")[0])["track"]
    unit_text, bpm_text = card["tempo"].split("=")
    unit = Fraction(unit_text)
    eighth_s = 60.0 / float(bpm_text) * float(Fraction(1, 8) / unit)
    minutes, seconds = card["length"].split(":")
    takes = _parse_takes(text)
    if takes != SELECTED_TAKES[card["number"]]:
        raise RenderError(f"track {card['number']}: Band decision {takes} != SELECTED_TAKES")
    scene_text = _section(text, "Scene")
    palette = re.findall(r"#[0-9a-fA-F]{6}", re.search(r"\*\*Palette:\*\*(.+)", scene_text)[1])
    heads = {head.title: head for head in map(_parse_head, _fenced(text, "abc"))}
    return Doc(
        number=card["number"],
        title=card["title"],
        key=card["key"],
        meter=card["meter"],
        tempo=card["tempo"],
        eighth_s=eighth_s,
        card_s=int(minutes) * 60 + int(seconds),
        side=card["side"],
        form=_parse_form(text),
        harmony=_parse_harmony(text),
        grids=_parse_grids(text),
        heads=heads,
        takes=takes,
        scene=re.search(r"\*\*Scene:\*\*\s*(\S+)", scene_text)[1],
        label=re.search(r"\*\*Label:\*\*\s*(.+)", scene_text)[1].strip(),
        palette=(palette[0], palette[1], palette[2]),
    )


# ---------------------------------------------------------------------------
# Timeline
# ---------------------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Bar:
    """One metered bar: `eighths` long, starting at `start` seconds, with its chords."""

    index: int
    section: str
    local: int
    meter: str
    eighths: int
    start: float
    unit: float
    chords: tuple[Chord | None, ...]

    @property
    def dur(self) -> float:
        """Bar length in seconds."""
        return self.eighths * self.unit

    @property
    def end(self) -> float:
        """Bar end in movement-local seconds."""
        return self.start + self.dur

    def at(self, eighth: float) -> float:
        """Return the time of an eighth position inside the bar."""
        return self.start + eighth * self.unit

    def split(self) -> int:
        """Return the eighth where a two-chord bar changes chord (7/4 splits 4+3)."""
        return 8 if self.eighths == 14 else self.eighths // 2

    def chord(self, eighth: float = 0) -> Chord | None:
        """Return the chord sounding at an eighth position."""
        if len(self.chords) == 2 and eighth >= self.split():
            return self.chords[1]
        return self.chords[0]


@dataclasses.dataclass(frozen=True)
class Span:
    """A form section in movement-local seconds, as score records describe it."""

    name: str
    start: float
    end: float
    mode: str
    intensity: float
    dynamics: tuple[float, float]
    marks: tuple[str, str] = ("mf", "mf")


@dataclasses.dataclass
class Timeline:
    """Bars and spans for one track. `music_s` is the end of the form before card padding."""

    bars: list[Bar]
    spans: list[Span]
    music_s: float
    card_s: int

    def sec(self, name: str) -> list[Bar]:
        """Return one section's bars; a misspelled name raises instead of playing nothing."""
        bars = [bar for bar in self.bars if bar.section == name]
        if not bars:
            raise RenderError(f"no bars in section {name!r}")
        return bars

    def span(self, name: str) -> Span:
        """Return one section's span by name."""
        for span in self.spans:
            if span.name == name:
                return span
        raise RenderError(f"no section {name!r}")


def _mode(name: str) -> str:
    """Map a section name to the mode label the app's score sections use."""
    base = re.sub(r"\d+$", "", name).lower()
    return {"a": "head", "hook": "hook"}.get(base, base)


def build_timeline(doc: Doc) -> Timeline:
    """Lay the Form out in seconds; the card may run up to 20 s past the form (spec 9.5)."""
    bars: list[Bar] = []
    spans: list[Span] = []
    clock = 0.0
    for row in doc.form:
        marks = DYNAMIC_RE.findall(row.texture) or ["mf"]
        dyn = (DYNAMICS[marks[0]], DYNAMICS[marks[-1]])
        start = clock
        if row.bars is None:
            clock += row.seconds or 0.0
        else:
            symbols = doc.harmony.get(row.name)
            if symbols is None or len(symbols) != row.bars:
                raise RenderError(f"track {doc.number}: harmony for {row.name} != {row.bars} bars")
            numerator, denominator = (int(p) for p in row.meter.split("/"))
            eighths = numerator * 8 // denominator
            for local, bar_symbols in enumerate(symbols):
                chords = tuple(parse_chord(s) for s in bar_symbols)
                bars.append(
                    Bar(len(bars), row.name, local, row.meter, eighths, clock, doc.eighth_s, chords)
                )
                clock += eighths * doc.eighth_s
        intensity = (dyn[0] + dyn[1]) / 2
        spans.append(
            Span(
                row.name,
                start,
                clock,
                _mode(row.name),
                round(intensity, 3),
                dyn,
                (marks[0], marks[-1]),
            )
        )
    if not clock - 5 <= doc.card_s <= clock + 20:
        raise RenderError(f"track {doc.number}: card {doc.card_s}s does not fit form {clock:.2f}s")
    spans[-1] = dataclasses.replace(spans[-1], end=float(doc.card_s))
    return Timeline(bars, spans, clock, doc.card_s)


# ---------------------------------------------------------------------------
# Events and arrangement helpers
# ---------------------------------------------------------------------------


@dataclasses.dataclass
class Ev:
    """One realized note. Archive fields plus synthesis-only shaping.

    `part` is piano, bass, drums or memory; `voice` is right/left for the piano hands, a bass
    role, or the drum kind. `kind` picks the synthesis timbre. `bite` (bass) roughens the upper
    partials while the fundamental stays clean; `glide_from` slides into the pitch; `pedal`
    lets a piano note ring past its gate; `wet` scales its hall send.
    """

    part: str
    voice: str
    kind: str
    time: float
    duration: float
    midi: float
    velocity: float
    pan: float
    bite: float = 0.0
    bite_to: float | None = None
    glide_from: float | None = None
    glide_s: float = 0.0
    pedal: bool = False
    wet: float = 1.0


# Rhythmic cells per bar length in eighths, as (position, length) pairs, for generated lines.
_CELLS = {
    7: (((0, 2), (2, 2), (4, 3)), ((0, 1), (1, 1), (2, 2), (4, 1), (5, 2)), ((0, 3), (4, 3))),
    8: (
        ((0, 2), (2, 1), (3, 1), (4, 2), (6, 2)),
        ((0, 3), (3, 1), (4, 1), (5, 3)),
        ((1, 1), (2, 2), (4, 3), (7, 1)),
        ((0, 1), (1, 1), (2, 2), (5, 3)),
    ),
    9: (((0, 2), (2, 2), (4, 2), (6, 3)), ((0, 1), (1, 1), (2, 2), (4, 2), (6, 1), (7, 2))),
    10: (((0, 3), (3, 1), (4, 2), (6, 2), (8, 2)), ((0, 2), (2, 1), (3, 3), (6, 4))),
    12: (
        ((0, 3), (3, 2), (5, 1), (6, 3), (9, 3)),
        ((0, 2), (2, 1), (3, 3), (6, 2), (8, 1), (9, 3)),
    ),
    14: (((0, 3), (3, 1), (4, 4), (8, 3), (11, 3)), ((0, 2), (2, 2), (4, 4), (8, 2), (10, 4))),
}


def _in(midi: int, lo: int, hi: int) -> int:
    while midi < lo:
        midi += 12
    while midi > hi:
        midi -= 12
    return midi


def _nearest(pc: int, target: float, lo: int, hi: int) -> int:
    """Return the pitch of class `pc` in [lo, hi] nearest `target`."""
    options = [m for m in range(lo, hi + 1) if m % 12 == pc]
    if not options:
        return _in(pc + 48, lo, hi)
    return min(options, key=lambda m: (abs(m - target), m))


def _voicing(pcs: list[int], lo: int, hi: int) -> list[int]:
    """Stack pitch classes upward from `lo`, folding down while the top exceeds `hi`."""
    notes: list[int] = []
    for pc in pcs:
        midi = lo + (pc - lo) % 12
        while notes and midi <= notes[-1]:
            midi += 12
        notes.append(midi)
    while notes and notes[-1] > hi and notes[0] - 12 >= lo:
        notes = [n - 12 for n in notes]
    return notes


class Arr:
    """Accumulate one track's events against its timeline.

    The per-track functions decide which sections each helper touches; helpers only apply the
    section dynamics, a little deterministic timing and velocity looseness, and the voicing
    rules shared by the whole album.
    """

    def __init__(self, doc: Doc, timeline: Timeline):
        self.doc, self.tl = doc, timeline
        self.events: list[Ev] = []
        self.rng = random.Random(7000 + doc.number)
        self.tonic, self.scale, _ = parse_key(doc.key)
        self.muted: list[tuple[float, float]] = []

    # -- structure ---------------------------------------------------------------------------

    def bars(self, *names: str) -> list[Bar]:
        """Return the bars of the named sections, in the order given."""
        return [bar for name in names for bar in self.tl.sec(name)]

    def grid(self, meter: str) -> Grid:
        """Return the core rhythm grid written for a meter."""
        return self.doc.grids[meter]

    def dyn(self, t: float) -> float:
        """Return the Form dynamic at `t`, eased from a section's first mark to its last."""
        for span in self.tl.spans:
            if span.start <= t < span.end:
                frac = (t - span.start) / max(span.end - span.start, 1e-6)
                return span.dynamics[0] + (span.dynamics[1] - span.dynamics[0]) * frac
        return self.tl.spans[-1].dynamics[1]

    def add(self, part, voice, kind, t, dur, midi, vel, pan=0.0, *, loose=0.004, **shape):
        """Add one event at Form dynamics; `loose` is the timing looseness in seconds."""
        if dur <= 0 or vel <= 0 or midi is None:
            return
        jitter = (self.rng.random() - 0.5) * 2 * loose
        level = vel * self.dyn(t) * (0.96 + 0.08 * self.rng.random())
        self.events.append(
            Ev(
                part,
                voice,
                kind,
                max(0.0, t + jitter),
                dur,
                float(midi),
                min(level, 1.0),
                pan,
                **shape,
            )
        )

    def chord_scale(self, chord: Chord | None) -> list[int]:
        """Chord tones plus key-scale notes that are not a semitone above a chord tone."""
        if chord is None:
            return sorted(set(self.scale))
        tones = set(chord.pcs())
        extra = {pc for pc in self.scale if (pc - 1) % 12 not in tones}
        return sorted(tones | extra)

    # -- piano ------------------------------------------------------------------------------

    def head(
        self,
        title: str,
        voice: str,
        bars: list[Bar],
        *,
        order: list[int] | None = None,
        transpose: int = 0,
        delay: float = 0.0,
        vel: float = 0.62,
        legato: float = 0.95,
        hand: str | None = None,
        only=None,
        accent=None,
        skip_before: float = 0.0,
        pedal: bool = False,
    ) -> None:
        """Play a head voice over `bars`, cycling the head; `order` picks head bars explicitly.

        `delay` shifts in seconds (negative pushes ahead), `only(i)` filters bars, `accent(pos)`
        returns a velocity scale per eighth position, and `skip_before` trims notes that start
        before that eighth (the late right hand of Three Moons, One Tide).
        """
        source = self.doc.heads[title].voices[voice]
        side = hand or {"RH": "right", "LH": "left"}.get(voice, "right")
        pan = 0.22 if side == "right" else -0.22
        for i, bar in enumerate(bars):
            if only is not None and not only(i):
                continue
            notes = source[(order[i] if order else i) % len(source)]
            pos = 0
            for midi, length in notes:
                start, end = pos, pos + length
                pos = end
                if midi is None or end <= skip_before:
                    continue
                start = max(start, skip_before)
                scale = accent(start) if accent else 1.0
                self.add(
                    "piano",
                    side,
                    "note",
                    bar.at(start) + delay,
                    (end - start) * bar.unit * legato,
                    midi + transpose,
                    vel * scale,
                    pan,
                    pedal=pedal,
                )

    def chord_hits(
        self,
        bars: list[Bar],
        hits: list[tuple[float, float]],
        *,
        lo: int = 50,
        hi: int = 72,
        vel: float = 0.45,
        tones=None,
        hand: str = "left",
        pedal: bool = False,
        only=None,
    ) -> None:
        """Voice each bar's chord at (eighth, length) hits; `tones(chord)` picks pitch classes."""
        for i, bar in enumerate(bars):
            if only is not None and not only(i):
                continue
            for pos, length in hits:
                chord = bar.chord(pos)
                if chord is None:
                    continue
                pcs = tones(chord) if tones else [chord.third(), chord.fifth(), chord.seventh()]
                for midi in _voicing(pcs, lo, hi):
                    self.add(
                        "piano",
                        hand,
                        "note",
                        bar.at(pos),
                        length * bar.unit * 0.95,
                        midi,
                        vel,
                        -0.18 if hand == "left" else 0.18,
                        pedal=pedal,
                    )

    def line(
        self,
        bars: list[Bar],
        *,
        part: str,
        voice: str,
        lo: int,
        hi: int,
        vel: float,
        end_pc: int | None = None,
        rise: float = 0.0,
        transpose_bars: int = 0,
        bite=0.0,
        pan: float = 0.0,
        hand_kind: str = "note",
        rest_every: int = 3,
    ) -> set[int]:
        """Generate a melodic sentence over `bars`; return the bar indices left empty.

        Phrases of up to `rest_every` bars alternate with one empty bar, so the line breathes.
        Strong positions prefer chord tones; motion is mostly stepwise in the chord scale;
        `rise` biases the register upward across the sentence. The final bar lands on `end_pc`
        and holds it. `bite` is a constant or a callable of the sentence fraction (bass only).
        """
        rng = random.Random(f"{self.doc.number}-{part}-{voice}-{bars[0].index}-{len(bars)}")
        empty: set[int] = set()
        previous = (lo + hi) / 2 - (hi - lo) * 0.15
        run = 0
        for i, bar in enumerate(bars):
            last = i == len(bars) - 1
            if not last and run >= rest_every and len(bars) - i > 2:
                empty.add(i)
                run = 0
                continue
            run += 1
            frac = i / max(len(bars) - 1, 1)
            span_lo = int(lo + rise * frac * (hi - lo) * 0.5)
            span_hi = min(hi, span_lo + (hi - lo) - int(rise * (hi - lo) * 0.2))
            shape = bite(frac) if callable(bite) else bite
            if last and end_pc is not None:
                midi = _nearest(end_pc, previous, span_lo, span_hi)
                self.add(
                    part, voice, hand_kind, bar.at(0), bar.dur * 0.95, midi, vel, pan, bite=shape
                )
                previous = midi
                continue
            cells = _CELLS.get(bar.eighths) or (((0, bar.eighths),),)
            cell = cells[rng.randrange(len(cells))]
            for pos, length in cell:
                chord = bar.chord(pos)
                strong = pos == 0 or pos == bar.split()
                pool = list(chord.pcs()) if strong and chord else self.chord_scale(chord)
                candidates = [m for m in range(span_lo, span_hi + 1) if m % 12 in pool]
                if not candidates:
                    continue
                direction = 1 if rng.random() < 0.5 + 0.25 * (0.5 - frac) else -1
                ranked = sorted(
                    candidates,
                    key=lambda m: abs(m - previous - direction * 2) + rng.random() * 1.5,
                )
                midi = ranked[0]
                self.add(
                    part,
                    voice,
                    hand_kind,
                    bar.at(pos),
                    length * bar.unit * 0.92,
                    midi,
                    vel * (1.0 if strong else 0.85),
                    pan,
                    bite=shape,
                )
                previous = midi
        return empty

    # -- bass -------------------------------------------------------------------------------

    def bass(self, bar: Bar, pos: float, length: float, midi: float, vel: float = 0.72, **shape):
        """Add one bass note at an eighth position for `length` eighths."""
        self.add(
            "bass",
            shape.pop("voice", "line"),
            "bass",
            bar.at(pos),
            length * bar.unit,
            midi,
            vel,
            0.0,
            loose=0.002,
            **shape,
        )

    def bass_head(
        self,
        title: str,
        bars: list[Bar],
        *,
        order=None,
        transpose=0,
        vel=0.74,
        drop_last=None,
        keep=None,
        bite=None,
        voice="riff",
    ) -> None:
        """Play a single-voice bass head over `bars`, cycling the head.

        `drop_last(i)` omits a bar's last note, `keep(i)` caps the notes kept, and
        `bite(i, bar)` shapes the tone per bar.
        """
        source = self.doc.heads[title].voices[""]
        for i, bar in enumerate(bars):
            notes = source[(order[i] if order else i) % len(source)]
            sounding = [(n, p) for n, p in self._positions(notes) if n[0] is not None]
            if drop_last and drop_last(i):
                sounding = sounding[:-1]
            if keep is not None:
                sounding = sounding[: keep(i)]
            for (midi, length), pos in sounding:
                self.bass(
                    bar,
                    pos,
                    length * 0.94,
                    midi + transpose,
                    vel,
                    bite=bite(i, bar) if bite else 0.12,
                    voice=voice,
                )

    @staticmethod
    def _positions(notes):
        pos = 0
        for note in notes:
            yield note, pos
            pos += note[1]

    def bass_root(
        self,
        bar: Bar,
        pos: float,
        length: float,
        *,
        lo=28,
        hi=43,
        vel=0.72,
        degree="root",
        slide=False,
        bite=0.12,
        voice="root",
    ) -> int | None:
        """Play a chord degree (slash bass, fifth, third or seventh) and return its pitch."""
        chord = bar.chord(pos)
        if chord is None:
            return None
        pc = {
            "root": chord.bass,
            "fifth": chord.fifth(),
            "third": chord.third(),
            "seventh": chord.seventh(),
        }[degree]
        midi = _in(pc + 24, lo, hi)
        shape = {"glide_from": midi - 1, "glide_s": 0.06} if slide else {}
        self.bass(bar, pos, length, midi, vel, bite=bite, voice=voice, **shape)
        return midi

    # -- drums ------------------------------------------------------------------------------

    def hit(self, kind: str, t: float, vel: float, dur: float = 0.25) -> None:
        """Add one kit hit, panned as the kit sits."""
        pan = {
            "hat": 0.32,
            "open-hat": 0.32,
            "ride": -0.3,
            "snare": 0.06,
            "rim": 0.06,
            "tom-high": 0.35,
            "tom-mid": 0.05,
            "tom-low": -0.3,
            "crash": -0.2,
        }.get(kind, 0.0)
        self.add("drums", kind, kind, t, dur, GM[kind], vel, pan, loose=0.003)

    def groove(
        self, bars: list[Bar], meter: str | None = None, *, rows=None, mods=None, vel: float = 0.8
    ) -> None:
        """Play the core rhythm grid over `bars`, cycling the grid's bars.

        `rows` maps grid row names to kit pieces (default kick/snare/hat/ride as named);
        `mods(i, row, cell, token)` returns a replacement token or None to drop the hit.
        """
        grid = self.grid(meter or bars[0].meter)
        mapping = rows or {r: r for r in ("kick", "snare", "hat", "ride") if r in grid.rows}
        for i, bar in enumerate(bars):
            step_s = bar.dur / grid.cells
            for row, kind in mapping.items():
                pattern = grid.rows[row][i % len(grid.rows[row])]
                for cell, token in enumerate(pattern):
                    if mods is not None:
                        token = mods(i, row, cell, token)
                    if not token or token in ".-":
                        continue
                    piece = kind
                    if token == "O":  # an open hat requested by a modifier
                        piece, token = "open-hat", "x"
                    level = {"X": 1.0, "x": 0.78, "o": 0.32}[token]
                    self.hit(piece, bar.start + cell * step_s, vel * level)

    def fill(self, bar: Bar, start_eighth: float, kinds: list[str], vel=0.7, step=0.5) -> None:
        """Play a short fill: one piece per `step` eighths from `start_eighth`."""
        for n, kind in enumerate(kinds):
            self.hit(
                kind, bar.at(start_eighth + n * step), vel * (0.8 + 0.2 * (n == len(kinds) - 1))
            )

    # -- free time --------------------------------------------------------------------------

    def free(
        self,
        span_name: str,
        notes: list[tuple[float, float, int, float]],
        *,
        part="piano",
        voice="right",
        pedal=True,
        **shape,
    ) -> None:
        """Place (offset_s, length_s, midi, vel) notes inside a free section."""
        span = self.tl.span(span_name)
        for offset, length, midi, vel in notes:
            if part == "piano":
                self.add(
                    "piano",
                    voice,
                    "note",
                    span.start + offset,
                    length,
                    midi,
                    vel,
                    0.22 if voice == "right" else -0.22,
                    pedal=pedal,
                    loose=0.0,
                )
            else:
                self.add(
                    part,
                    voice,
                    part,
                    span.start + offset,
                    length,
                    midi,
                    vel,
                    0.0,
                    loose=0.0,
                    **shape,
                )

    # -- the production layer ---------------------------------------------------------------

    def memory(self) -> None:
        """Derive piano-derived texture: a delayed, blurred trace of the louder piano notes."""
        traces = []
        for ev in self.events:
            if ev.part != "piano" or ev.velocity < 0.22:
                continue
            onset = ev.time + 0.21
            if any(a <= onset < b for a, b in self.muted):
                continue
            traces.append(
                Ev(
                    "memory",
                    "piano-memory",
                    "memory",
                    onset,
                    max(ev.duration, 0.5) + 1.4,
                    ev.midi + (12 if ev.voice == "left" else 0),
                    ev.velocity * 0.34,
                    -0.55 if ev.voice == "right" else 0.55,
                )
            )
        self.events.extend(traces)

    def mute(self, start: float, end: float) -> None:
        """Mark a span that must sound as digital silence; events starting in it are dropped."""
        self.muted.append((start, end))
        self.events = [e for e in self.events if not start <= e.time < end]


def _shift(midi: int, steps: int, scale: tuple[int, ...]) -> int:
    """Move `midi` by `steps` scale degrees; a chromatic pitch starts from its nearest degree."""
    degrees = sorted(scale)
    pc = midi % 12
    nearest = min(degrees, key=lambda d: min((pc - d) % 12, (d - pc) % 12))
    base = midi + ((nearest - pc + 6) % 12 - 6)
    octave, index = divmod(degrees.index(base % 12) + steps, 7)
    return (base // 12 + octave) * 12 + degrees[index]


# ---------------------------------------------------------------------------
# Track realizations: one function per track, each naming the takes it plays
# ---------------------------------------------------------------------------


def _slow_head(
    a: Arr,
    title: str,
    voice: str,
    bars: list[Bar],
    head_bars: list[int],
    factor: int = 2,
    vel: float = 0.55,
    pedal: bool = True,
) -> None:
    """Play head bars `factor` times slower, each head bar spanning `factor` timeline bars."""
    source = a.doc.heads[title].voices[voice]
    side = {"RH": "right", "LH": "left"}.get(voice, "right")
    for n, head_bar in enumerate(head_bars):
        first = bars[n * factor]
        pos = 0
        for midi, length in source[head_bar]:
            if midi is not None:
                a.add(
                    "piano",
                    side,
                    "note",
                    first.at(pos * factor),
                    length * factor * first.unit,
                    midi,
                    vel,
                    0.22 if side == "right" else -0.22,
                    pedal=pedal,
                )
            pos += length


def _ostinato(a: Arr, bars: list[Bar], *, lo: int = 41, vel: float = 0.5, skip=None) -> None:
    """Seven-quarter lydian ostinato on each bar's chord (root, fifth, third, ...) in 7/4.

    `skip(i, pos)` drops a note at an eighth position (the Solo's missing three-groups).
    """
    for i, bar in enumerate(bars):
        chord = bar.chord()
        root = _in(chord.bass + 36, lo, lo + 11)
        fifth, third = chord.fifth(), chord.third()
        degrees = [
            root,
            _nearest(fifth, root + 7, root, root + 12),
            _nearest(third, root + 16, root + 12, root + 24),
            _nearest(fifth, root + 7, root, root + 12),
            root + 12,
            _nearest(third, root + 16, root + 12, root + 24),
            _nearest(fifth, root + 19, root + 12, root + 24),
        ]
        for n, midi in enumerate(degrees):
            pos = 2 * n
            if skip is not None and skip(i, pos):
                continue
            a.add(
                "piano", "left", "note", bar.at(pos), 2.1 * bar.unit, midi, vel, -0.22, pedal=True
            )


def _track_1(a: Arr) -> None:
    """Borrowed Light: piano R2 T2 (on R1 T2), bass R2 T3 (on R1 T2), kit R2 T1 (on R1 T2)."""
    grid = a.grid("4/4")
    push = [cell for cell, token in enumerate(grid.rows["piano LH"][0]) if token != "."]
    # Piano. The Intro is the left hand's pushes alone on the Intro changes.
    for bar in a.bars("Intro"):
        chord = bar.chord()
        root = _in(chord.bass + 36, 40, 51)
        tones = (root, _nearest(chord.fifth(), root + 7, root, root + 12), root + 12, root + 7)
        for n, cell in enumerate(push):
            a.add(
                "piano", "left", "note", bar.at(cell / 2), bar.unit * 1.4, tones[n % 4], 0.5, -0.22
            )
    late = a.doc.eighth_s / 2  # R1 T2: A1's right hand a sixteenth behind the kit
    a.head("Head A", "RH", a.bars("A1"), delay=late, legato=1.08)
    a.head("Head A", "LH", a.bars("A1"))
    a.head("Head A", "RH", a.bars("A2"), legato=1.04)
    a.head("Head A", "LH", a.bars("A2"), only=lambda i: i < 8)  # leaves bars 9-16 to the bass
    a.head("Head A", "RH", a.bars("A3"), legato=1.04)
    a.head("Head A", "LH", a.bars("A3"))
    for name in ("Hook1", "Hook2", "Hook3"):
        a.head("Hook", "RH", a.bars(name), transpose=12 if name == "Hook3" else 0, vel=0.66)
        a.head("Hook", "LH", a.bars(name), vel=0.58)
    # Hook4's last two bars are Cmaj7 to Emaj9: the hook's Cmaj7 and Emaj9 bars return there.
    a.head("Hook", "RH", a.bars("Hook4"), order=[0, 1, 2, 3, 4, 5, 0, 3], vel=0.66)
    a.head("Hook", "LH", a.bars("Hook4"), order=[0, 1, 2, 3, 4, 5, 0, 2], vel=0.58)
    # R2 T2: in the Breath the half-speed head plays alone; the left hand waits until bar 5.
    breath = a.bars("Breath")
    _slow_head(a, "Head A", "RH", breath, [0, 1, 2, 3], vel=0.5)
    a.chord_hits(
        breath,
        [(0, 8)],
        lo=45,
        hi=64,
        vel=0.34,
        pedal=True,
        only=lambda i: i >= 4,
        tones=lambda c: [c.bass, c.third(), c.seventh()],
    )
    # R2 T2: in the Outro the hands answer with two-bar hook fragments only where the snare
    # is gone (from bar 9), on the C and D bars of the loop.
    outro = a.bars("Outro")
    answers = [outro[i] for i in (10, 11, 14, 15, 18, 19, 22, 23)]
    a.head("Hook", "RH", answers, order=[0, 1] * 4, vel=0.5)
    a.head("Hook", "LH", answers, order=[0, 1] * 4, vel=0.42)

    # Bass, R1 T2: an octave low, sliding into each new chord from a semitone below.
    def verse(bars: list[Bar]) -> None:
        previous = None
        for bar in bars:
            chord = bar.chord()
            slide = previous is not None and chord.name != previous
            previous = chord.name
            root = a.bass_root(bar, 0, 3, lo=28, hi=39, slide=slide)
            a.bass(bar, 3, 0.9, root + 12, 0.6)
            a.bass(bar, 4, 2.8, root, 0.68)
            a.bass(bar, 7, 0.9, root + 7, 0.55)

    verse(a.bars("A1"))
    a2 = a.bars("A2")
    verse(a2[:8])
    # R1 T2: A2 bars 9-16 sing head A's right-hand line a tenth below.
    source = a.doc.heads["Head A"].voices["RH"]
    for i, bar in enumerate(a2[8:]):
        for (midi, length), pos in a._positions(source[i % 8]):
            if midi is not None:
                a.bass(bar, pos, length * 0.95, _shift(midi, -9, a.scale), 0.66, voice="tenth")
    verse(a.bars("A3"))

    def kick_roots(bars: list[Bar], cells: tuple[int, ...]) -> None:
        previous = None
        for bar in bars:
            for cell in cells:
                chord = bar.chord(cell / 2)
                slide = cell == 0 and previous is not None and chord.name != previous
                a.bass_root(bar, cell / 2, 1.8, lo=28, hi=39, slide=slide)
                previous = chord.name

    for name in ("Hook1", "Hook2", "Hook3"):
        kick_roots(a.bars(name), (0, 4, 8, 12))
    for bar in a.bars("Hook4"):  # R2 T3: a held, clean E pedal under Hook4
        a.bass(bar, 0, 7.9, 28, 0.7, bite=0.0, voice="pedal")
    brk = a.bars("Break")
    first = a.line(
        brk[4:14], part="bass", voice="sentence", lo=28, hi=50, vel=0.74, end_pc=8, bite=0.12
    )
    second = a.line(
        brk[14:24],
        part="bass",
        voice="sentence",
        lo=28,
        hi=52,
        vel=0.78,
        end_pc=4,
        bite=lambda f: 0.12 if f < 0.2 else 0.2 + 0.6 * (f - 0.2),
    )
    rests = set(range(4)) | {4 + i for i in first} | {14 + i for i in second}
    kick_roots(outro, (0, 4, 8))

    # Kit, R1 T2: the fourth kick is missing in the verses and filled in through every hook.
    a.groove(a.bars("Intro")[4:])
    for name in ("A1", "A2", "A3"):
        a.groove(a.bars(name))
    for name in ("Hook1", "Hook2", "Hook3", "Hook4"):
        a.groove(
            a.bars(name),
            mods=lambda i, row, cell, tok: (
                "x"
                if row == "kick" and cell == 12
                else ("O" if row == "hat" and cell == 14 and i == 7 else tok)
            ),
        )

    # R2 T1: in the Break the kick plays only where the bass rests; from bar 17 the snare
    # moves a sixteenth early.
    def break_mods(i: int, row: str, cell: int, tok: str) -> str | None:
        if row == "kick" and i not in rests:
            return None
        if row == "snare" and i >= 16:
            return {3: "X", 4: None, 11: "X", 12: None}.get(cell, tok)
        return tok

    a.groove(brk, mods=break_mods)
    a.groove(outro, mods=lambda i, row, cell, tok: None if row == "snare" and i >= 8 else tok)


def _track_2(a: Arr) -> None:
    """Shoal in Sevens: piano R2 T2 (on R1 T1), bass R2 T1 (on R1 T2), kit R2 T3 (on R1 T2)."""
    verses = ("A1", "A2", "A3")
    hooks = ("Hook1", "Hook2", "Hook3", "Hook4")
    # Bass. R1 T2: the riff, its last note left out every fourth bar.
    a.bass_head("Riff", a.bars("Intro"))
    for name in verses:
        a.bass_head("Riff", a.bars(name), drop_last=lambda i: i % 4 == 3)
    for name in hooks:  # long roots under the hooks
        for bar in a.bars(name):
            a.bass_root(bar, 0, 6.8, lo=31, hi=43, voice="long")
    for bar in a.bars("Bridge"):  # roots and thirds through the secondary dominants
        a.bass_root(bar, 0, 3.8, lo=31, hi=43)
        a.bass_root(bar, 4, 2.8, lo=31, hi=47, degree="third")
    drop = a.bars("Drop")
    for turn in range(6):  # R2 T3 kit: two bars of kit, then two bars of bass, six times
        pair = drop[turn * 4 + 2 : turn * 4 + 4]
        lo = 28 + 5 * turn  # the Drop starts low and finishes two octaves up
        a.line(
            pair,
            part="bass",
            voice="sentence",
            lo=lo,
            hi=lo + 14,
            vel=0.76,
            end_pc=pair[1].chord().root,
            bite=0.1 + 0.05 * turn,
            rest_every=9,
        )
    # R2 T1: the Outro takes the riff apart, one note fewer per bar, down to the downbeat G.
    a.bass_head("Riff", a.bars("Outro"), order=[0] * 8, keep=lambda i: max(1, 5 - i))

    # Piano, R1 T1: single left-hand notes on each bar's three-group; the hook as written.
    def answers(bars: list[Bar]) -> None:
        previous = 55
        for i, bar in enumerate(bars):
            chord = bar.chord(4)
            pc = chord.third() if i % 2 == 0 else chord.seventh()
            previous = _nearest(pc, previous, 50, 62)
            a.add("piano", "left", "note", bar.at(4), 2.8 * bar.unit, previous, 0.5, -0.22)

    answers(a.bars("A1")[8:])
    answers(a.bars("A2"))
    answers(a.bars("A3"))
    for name in hooks:
        a.head("Hook", "RH", a.bars(name), vel=0.64)
        a.head("Hook", "LH", a.bars(name), vel=0.56)
    # R2 T2: one guide tone per Bridge bar in the left hand; the right hand stays silent.
    previous = 56
    for i, bar in enumerate(a.bars("Bridge")):
        chord = bar.chord()
        previous = _nearest(chord.third() if i % 2 == 0 else chord.seventh(), previous, 50, 62)
        a.add("piano", "left", "note", bar.at(0), 6.6 * bar.unit, previous, 0.5, -0.22, pedal=True)
    # R2 T2: the Air is four short phrases of the riff's contour, two octaves up, right hand.
    riff = a.doc.heads["Riff"].voices[""]
    phrases, clock = [], 0.6
    for bar in riff[:4]:
        for midi, length in bar:
            if midi is not None:
                phrases.append((clock, length * 0.31, midi + 24, 0.5))
            clock += length * 0.31
        clock += 1.15
    a.free("Air", phrases)

    # Kit, R1 T2: every fourth verse bar leaves the riff's missing last note empty.
    for name in verses:
        a.groove(
            a.bars(name), mods=lambda i, row, cell, tok: None if i % 4 == 3 and cell == 6 else tok
        )
    for name in hooks:  # the hooks' snare moves from cell 3 to cell 4: a 3+4 lean
        a.groove(
            a.bars(name),
            mods=lambda i, row, cell, tok: (
                None
                if row == "snare" and cell == 2
                else "X"
                if row == "snare" and cell == 3
                else tok
            ),
        )
    a.groove(a.bars("Bridge"), vel=0.7)
    for turn in range(6):
        pair = drop[turn * 4 : turn * 4 + 2]
        a.groove(pair, vel=0.86)
        a.fill(pair[1], 4, ["tom-high", "tom-mid", "tom-low"], vel=0.6, step=1.0)


def _track_3(a: Arr) -> None:
    """Slack Water: piano R2 T1 (on R1 T2), bass R2 T2 (on R1 T2), kit R2 T2 (on R1 T2)."""
    offbeats = lambda pos: 1.15 if pos % 2 == 1 else 0.78  # R1 T2: offbeat accents  # noqa: E731
    a.head("Head A", "RH", a.bars("A1"), accent=offbeats)
    a.head("Head A", "LH", a.bars("A1"))
    a.head("Head A", "RH", a.bars("A2"), accent=offbeats)  # the left hand lays out in A2
    a.head("Head A", "RH", a.bars("A3"), accent=offbeats)
    a.head("Head A", "LH", a.bars("A3"))
    for name in ("Hook1", "Hook2", "Hook3", "Hook4"):
        a.head("Hook", "RH", a.bars(name), vel=0.66)
        a.head("Hook", "LH", a.bars(name), vel=0.56)
    # R2 T1: one right-hand note in each gap of the Stops: A, C, B flat, G, E, C, F, E.
    stops = a.bars("Stops")
    for i, (bar, midi) in enumerate(zip(stops, (69, 72, 70, 67, 76, 72, 77, 76), strict=True)):
        a.add(
            "piano",
            "right",
            "note",
            bar.at(2 if i < 4 else 8),
            3 * bar.unit,
            midi,
            0.58,
            0.22,
            pedal=True,
        )
    # R1 T2: the Solo's left hand alone for eight bars, then the hands trade four-bar phrases.
    solo = a.bars("Solo")
    a.line(solo[:8], part="piano", voice="left", lo=43, hi=64, vel=0.6, pan=-0.22, rest_every=3)
    for k, hand in enumerate(("right", "left", "right", "left")):
        lo, hi = (62, 86) if hand == "right" else (43, 64)
        a.line(
            solo[8 + 4 * k : 12 + 4 * k],
            part="piano",
            voice=hand,
            lo=lo,
            hi=hi,
            vel=0.62,
            pan=0.22 if hand == "right" else -0.22,
            rest_every=4,
        )
    outro = a.bars("Outro")
    a.head("Head A", "RH", outro[:4], vel=0.55)
    a.head("Head A", "LH", outro[:7], vel=0.5)
    for midi in (50, 54, 57, 62):  # the song's first plain D triad
        a.add(
            "piano",
            "left" if midi < 60 else "right",
            "note",
            outro[7].at(0),
            outro[7].dur,
            midi,
            0.48,
            -0.1,
            pedal=True,
        )

    # Bass, R1 T2: the D pedal, leaving verse bars 4 and 8 empty.
    def pedal(bars: list[Bar], last_held: bool = False) -> None:
        for i, bar in enumerate(bars):
            if last_held and i == len(bars) - 1:
                a.bass(bar, 0, bar.eighths - 0.2, 38, 0.66, voice="pedal")
            elif i % 4 != 3:
                a.bass(bar, 0, 5.8, 38, 0.7, voice="pedal")
                a.bass(bar, 6, 3.8, 38, 0.62, voice="pedal")

    for name in ("A1", "A2", "A3"):
        pedal(a.bars(name))
    pedal(outro, last_held=True)
    # R1 T2: the hook bass moves in contrary motion to the piano's hook.
    rh = a.doc.heads["Hook"].voices["RH"]
    for name in ("Hook1", "Hook2", "Hook3", "Hook4"):
        previous, melody = 40, None
        for i, bar in enumerate(a.bars(name)):
            top = next(m for m, _ in rh[i % 8] if m is not None)
            direction = 0 if melody is None else (1 if top < melody else -1 if top > melody else 0)
            melody = top
            chord = bar.chord()
            pool = [
                m for m in range(31, 48) if m % 12 in (chord.root, chord.third(), chord.fifth())
            ]
            pick = min(pool, key=lambda m: abs(m - (previous + 4 * direction)))
            a.bass(bar, 0, 5.8, pick, 0.72, voice="contrary")
            second = min(
                (m for m in pool if m != pick), key=lambda m: abs(m - (pick + 3 * (direction or 1)))
            )
            a.bass(bar, 6, 3.6, second, 0.62, voice="contrary")
            previous = second
    # Stops: hits only, with the kit (R2 T2 kit moves bars 5-8 to beat four).
    for i, bar in enumerate(stops):
        a.bass(bar, 0 if i < 4 else 6, 1.0, 38, 0.8, voice="hit")
    for start in (0, 8, 16):  # R2 T2: one four-bar sentence in every eight Solo bars
        a.line(
            solo[start : start + 4],
            part="bass",
            voice="sentence",
            lo=31,
            hi=50,
            vel=0.72,
            end_pc=2,
            rest_every=4,
        )

    # Kit, R1 T2: kick and hat alone in the Intro; the snare arrives at A1.
    a.groove(a.bars("Intro"), rows={"kick": "kick", "hat": "hat"})
    for name in ("A1", "A2", "Hook1", "A3", "Hook2", "Hook3"):
        a.groove(a.bars(name))
    hook4 = a.bars("Hook4")
    a.groove(hook4[:6])
    toms = ["tom-high", "tom-high", "tom-mid", "tom-mid", "tom-low", "tom-low"]
    for bar, kinds in zip(
        hook4[6:], (toms + ["tom-mid"] * 4, toms[2:] * 2 + ["snare"] * 2), strict=True
    ):
        a.hit("kick", bar.at(0), 0.8)
        a.fill(bar, 0, kinds[:10], vel=0.66, step=1.0)
    for i, bar in enumerate(stops):  # the hit and nothing else; R2 T2 moves 5-8 to beat four
        for kind in ("kick", "snare"):
            a.hit(kind, bar.at(0 if i < 4 else 6), 0.92)
    a.groove(solo, rows={"kick": "kick", "snare": "rim"}, vel=0.7)
    a.groove(outro)


def _track_4(a: Arr) -> None:
    """Up for Air: piano R2 T1 (on R1 T2), bass R2 T2 (on R1 T2), kit R2 T2 (on R1 T3)."""
    intro = a.bars("Intro")
    a.chord_hits(intro, [(0, 8)], lo=44, hi=72, vel=0.42, pedal=True, tones=lambda c: list(c.pcs()))
    for bar in intro[1::2]:  # the Dbm6's E natural at the top of the chord
        a.add("piano", "right", "note", bar.at(0), bar.dur, 76, 0.4, 0.22, pedal=True)
    late = a.doc.eighth_s  # R1 T2: the right hand an eighth behind in every verse bar
    for name in ("A1", "A2", "A3"):
        a.head("Head A", "RH", a.bars(name), delay=late, vel=0.6)
        a.head("Head A", "LH", a.bars(name), only=lambda i: i % 2 == 0, vel=0.52)
    for name, shift in (("Hook1", 0), ("Hook2", 0), ("Hook3", 3), ("Hook4", 3)):
        a.head("Hook", "RH", a.bars(name), transpose=shift, vel=0.64)
        a.head("Hook", "LH", a.bars(name), transpose=shift, vel=0.54)
    solo = a.bars("Solo")
    a.chord_hits(solo[:8], [(0, 4)], lo=50, hi=66, vel=0.34)
    a.line(solo[8:], part="piano", voice="right", lo=60, hi=79, vel=0.56, pan=0.22, rest_every=2)
    a.chord_hits(solo[8:], [(0, 6)], lo=48, hi=62, vel=0.36)
    # R2 T1: the verse melody's first four bars in B major, alone and slow, in the Space.
    head = a.doc.heads["Head A"].voices["RH"]
    notes, clock = [], 1.0
    for bar in head[:4]:
        for midi, length in bar:
            if midi is not None:
                notes.append((clock, length * 0.47, midi + 3, 0.5))
            clock += length * 0.47
    a.free("Space", notes)
    a.chord_hits(
        a.bars("Coda"), [(0, 8)], lo=47, hi=74, vel=0.36, pedal=True, tones=lambda c: list(c.pcs())
    )

    # Bass, R1 T2: sixteenth pickups into the half-time snare in the even bars.
    def sway(bars: list[Bar], skip_first: bool = False) -> None:
        for i, bar in enumerate(bars):
            if skip_first and i == 0:
                continue
            if i % 2 == 0:
                a.bass_root(bar, 0, 7.6, lo=32, hi=44)
                continue
            a.bass_root(bar, 0, 2.8, lo=32, hi=44)
            target = _in(bar.chord(4).bass + 24, 32, 44)
            a.bass(bar, 3.0, 0.45, _shift(target, -2, a.scale), 0.58, voice="pickup")
            a.bass(bar, 3.5, 0.45, _shift(target, -1, a.scale), 0.62, voice="pickup")
            a.bass(bar, 4, 3.6, target, 0.7)

    for name in ("A1", "A2", "Hook1", "A3", "Hook2", "Hook4"):
        sway(a.bars(name))
    sway(a.bars("Hook3"), skip_first=True)
    hook3 = a.bars("Hook3")
    a.bass(hook3[0], 2, 5.8, 28, 0.7)  # E on beat two, after the glide's B
    before = len(a.events)
    a.line(solo[:4], part="bass", voice="sentence", lo=32, hi=50, vel=0.74, rest_every=4)
    offset = solo[4].start - solo[0].start
    for ev in a.events[before:]:  # the answer: the same sentence a fourth higher
        a.events.append(dataclasses.replace(ev, time=ev.time + offset, midi=ev.midi + 5))
    for bar in solo[8:]:
        a.bass_root(bar, 0, 7.6, lo=32, hi=44)
    # R2 T2: over the Space's last two seconds the bass glides from A flat up to B.
    space = a.tl.span("Space")
    a.add(
        "bass",
        "glide",
        "bass",
        space.end - 2.0,
        2.0 + 2 * a.doc.eighth_s,
        35,
        0.7,
        loose=0.0,
        glide_from=32.0,
        glide_s=2.0,
    )
    for bar in a.bars("Coda"):
        a.bass_root(bar, 0, 7.8, lo=28, hi=40, vel=0.6, bite=0.0)

    # Kit, R1 T3: half time in the verses, a full-time backbeat in the hooks.
    for name in ("A1", "A2", "A3", "Solo"):
        a.groove(a.bars(name))

    def backbeat(first_beat_out: bool):
        def mods(i, row, cell, tok):
            if first_beat_out and i == 0 and cell < 4:
                return None
            if row == "snare":
                return "X" if cell in (4, 12) else ("o" if tok == "o" else None)
            return tok

        return mods

    for name in ("Hook1", "Hook2", "Hook4"):
        a.groove(a.bars(name), mods=backbeat(False))
    a.groove(hook3, mods=backbeat(True))  # R2 T2: the kit leaves out Hook3's first beat


def _track_5(a: Arr) -> None:
    """Lopsided Swim: piano R2 T1 (on R1 T2), bass R2 T2 (on R1 T2), kit R2 T1 (on R1 T3)."""
    bite = lambda i, bar: 0.55 if bar.chord().name == "Db/C" else 0.08  # noqa: E731
    a.bass_head("Riff", a.bars("Intro"), order=[0, 1, 2, 3, 0, 1, 2, 7], bite=bite)
    for name in ("A1", "A2", "Solo"):
        a.bass_head("Riff", a.bars(name), bite=bite)
    grid = a.grid("9/8").rows["bass"][0]
    hits = [(c, 2 if c < 6 else 3) for c, tok in enumerate(grid) if tok == "x"]
    for name in ("Hook1", "Hook2", "Hook3", "Hook4"):
        for bar in a.bars(name):
            for cell, length in hits:
                a.bass_root(bar, cell, length - 0.15, lo=29, hi=43)
    for i, bar in enumerate(a.bars("Bridge")):  # R2 T2: the falling roots, a whole bar each
        a.bass_root(bar, 0, 8.8, lo=31, hi=43, slide=i > 0, voice="fall")
    # R1 T2: the Drift is one long C with slowly swelling partials, then the riff's last bar.
    a.free("Drift", [(0.3, 15.6, 36, 0.62)], part="bass", voice="drift", bite=0.0, bite_to=0.75)
    last = a.doc.heads["Riff"].voices[""][7]
    clock, notes = 16.4, []
    for midi, length in last:
        if midi is not None:
            notes.append((clock, length * 0.3, midi, 0.66))
        clock += length * 0.3
    a.free("Drift", notes, part="bass", voice="riff", bite=0.1)
    a.bass_head("Riff", a.bars("Outro"), order=[0, 1, 2, 3, 0, 1, 2, 0], bite=bite)

    # Piano, R1 T2: silent through A1; in A2 the riff's bar 4 fall comes back in octaves.
    fall = a.doc.heads["Riff"].voices[""][3]
    a2, outro = a.bars("A2"), a.bars("Outro")
    for bar in (a2[3], a2[11], outro[3], outro[7]):
        for (midi, length), pos in a._positions(fall):
            a.add(
                "piano", "right", "note", bar.at(pos), length * bar.unit * 0.9, midi + 36, 0.6, 0.22
            )
            a.add(
                "piano",
                "left",
                "note",
                bar.at(pos),
                length * bar.unit * 0.9,
                midi + 24,
                0.56,
                -0.22,
            )
    for name in ("Hook1", "Hook2", "Hook3", "Hook4"):
        a.head("Hook", "RH", a.bars(name), vel=0.64)
        a.head("Hook", "LH", a.bars(name), vel=0.54)
    # R2 T1: one major-seventh shape for both hands, moved down a whole tone a bar.
    for k, bar in enumerate(a.bars("Bridge")):
        shape = (43, 53, 59, 68) if k == 7 else tuple(m - 2 * k for m in (51, 58, 62, 67))
        for midi in shape:
            hand = "left" if midi < 60 else "right"
            a.add(
                "piano",
                hand,
                "note",
                bar.at(0),
                bar.dur * 0.97,
                midi,
                0.5,
                -0.2 if hand == "left" else 0.2,
                pedal=True,
            )
    # R1 T2: in the Solo the left hand descends while the right hand climbs.
    solo = a.bars("Solo")
    a.line(
        solo, part="piano", voice="right", lo=60, hi=88, vel=0.6, rise=1.0, pan=0.22, rest_every=3
    )
    previous = 63
    for bar in solo:
        chord = bar.chord()
        below = [m for m in range(38, previous) if m % 12 in chord.pcs()]
        previous = max(below) if below else _nearest(chord.root, 50, 40, 60)
        a.add("piano", "left", "note", bar.at(0), 6 * bar.unit, previous, 0.5, -0.22, pedal=True)

    # Kit, R1 T3: a kick at the start of every group, four a bar with the last gap long.
    limp = lambda i, row, cell, tok: "x" if row == "kick" and cell in (0, 2, 4, 6) else tok  # noqa: E731
    for name in ("Intro", "A1", "Hook1", "A2", "Hook2", "Solo", "Hook3", "Hook4", "Outro"):
        a.groove(a.bars(name), mods=limp)
    # R2 T1: the Bridge has a kick on each downbeat only, so the sliding chords float.
    a.groove(
        a.bars("Bridge"),
        vel=0.66,
        mods=lambda i, row, cell, tok: (
            ("x" if cell == 0 else None) if row == "kick" else None if row == "snare" else tok
        ),
    )


def _track_6(a: Arr) -> None:
    """Hole in the Reef: piano R2 T2 (on R1 T2), bass R2 T2 (on R1 T2), kit R2 T1 (on R1 T2)."""
    early = -a.doc.eighth_s / 2  # R1 T2: the right hand a sixteenth ahead of the kit's threes
    for name in ("A1", "A2", "A3"):
        a.head("Head A", "RH", a.bars(name), delay=early, vel=0.62)
        a.head("Head A", "LH", a.bars(name), legato=0.45, vel=0.54)

    def roots(bars: list[Bar], vel: float) -> None:
        for bar in bars:
            for pos in (0, 2, 4, 6):
                chord = bar.chord(pos)
                a.add(
                    "piano",
                    "left",
                    "note",
                    bar.at(pos),
                    0.8 * bar.unit,
                    _in(chord.bass + 36, 39, 51),
                    vel,
                    -0.22,
                )

    for name in ("Hook1", "Hook2", "Hook3", "Hook4"):
        a.head("Hook", "", a.bars(name), hand="right", vel=0.64)
        if name == "Hook4":  # the hook in octaves only in Hook4
            a.head("Hook", "", a.bars(name), hand="right", transpose=-12, vel=0.5)
        roots(a.bars(name), 0.48)
    # R2 T2: the Ladder in contrary motion, meeting on B flat an octave apart at bar 7.
    ladder = a.bars("Ladder")
    for k, bar in enumerate(ladder[:6]):
        for pos, length in ((0, 3), (3, 3), (6, 2)):
            a.add(
                "piano",
                "right",
                "note",
                bar.at(pos),
                length * bar.unit * 0.95,
                58 + 2 * k,
                0.6,
                0.22,
            )
            a.add(
                "piano",
                "left",
                "note",
                bar.at(pos),
                length * bar.unit * 0.95,
                70 - 2 * k,
                0.56,
                -0.22,
            )
    a.add("piano", "right", "note", ladder[6].at(0), ladder[6].dur, 70, 0.66, 0.22, pedal=True)
    a.add("piano", "left", "note", ladder[6].at(0), ladder[6].dur, 58, 0.62, -0.22, pedal=True)
    a.chord_hits(
        [ladder[7]],
        [(0, 7.5)],
        lo=47,
        hi=72,
        vel=0.56,
        tones=lambda c: [c.root, c.third(), c.seventh(), (c.root + 6) % 12],
    )
    outro = a.bars("Outro")
    a.head("Head A", "RH", outro[:8], order=[0, 1, 2, 3] * 2, vel=0.54)
    a.head("Head A", "LH", outro, order=[0, 1, 2, 3] * 4, legato=0.45, vel=0.48)

    # Bass, R1 T2: straight quarters against the kick's threes; R2 T2 holds C, B and B flat.
    def quarters(bars: list[Bar]) -> None:
        held = False
        for bar in bars:
            name = bar.chord().name
            if name in ("Cm7b5", "B7#11") or held:
                a.bass_root(bar, 0, 7.8, lo=33, hi=45, voice="fall")
                held = name == "B7#11"
                continue
            for pos in (0, 2, 4, 6):
                a.bass_root(bar, pos, 1.7, lo=33, hi=45)

    for name in ("A1", "Hook1", "A2", "Hook2", "A3", "Hook3", "Hook4", "Outro"):
        quarters(a.bars(name))
    for bar in ladder:
        for pos in (0, 2, 4, 6):
            a.bass_root(bar, pos, 1.7, lo=33, hi=45)
    drop = a.bars("Drop")
    for bar in drop[::4]:  # one note on the first beat of each four-bar group
        a.bass_root(bar, 0, 3.8, lo=33, hi=45, vel=0.78)

    # Kit, R1 T2: the kick alone for four Intro bars, then snare and hat.
    intro = a.bars("Intro")
    a.groove(intro[:4], rows={"kick": "kick"})
    a.groove(intro[4:])
    for name in ("A1", "Hook1", "A2", "Hook2", "A3", "Hook3", "Hook4", "Outro"):
        a.groove(a.bars(name))
    a.groove(ladder[:7])
    a.hit("kick", ladder[7].at(0), 0.85)
    a.hit("crash", ladder[7].at(0), 0.72, dur=ladder[7].dur - a.doc.eighth_s / 2)  # choked
    # R1 T2: through the Drop the threes regroup, 3+3+2, until four on the floor.
    a.groove(drop[:6])
    a.groove(
        drop[6:12],
        mods=lambda i, row, cell, tok: (
            ("x" if cell in (0, 3, 6, 8, 11, 14) else None) if row == "kick" else tok
        ),
    )
    a.groove(
        drop[12:],
        mods=lambda i, row, cell, tok: (
            ("x" if cell in (0, 4, 8, 12) else None) if row == "kick" else tok
        ),
    )
    hole = a.tl.span("Hole")
    a.mute(hole.start, hole.end)


def _track_7(a: Arr) -> None:
    """Three Moons, One Tide: piano R2 T2, bass R2 T1, kit R2 T2 (each on its R1 T2)."""
    a.head("Head A", "LH", a.bars("Intro"), order=[0, 0, 0, 0], legato=1.02, pedal=True)
    for name in ("A1", "A2", "A3"):
        a.head("Head A", "LH", a.bars(name), legato=1.02, pedal=True, vel=0.52)
        a.head("Head A", "RH", a.bars(name), skip_before=2, vel=0.62)  # in on beat two
    for name in ("Hook1", "Hook2", "Hook3"):
        a.head("Hook", "", a.bars(name), hand="right", vel=0.64)
        _ostinato(a, a.bars(name))
    # R1 T2: one tune through three keys: head bar 1's shape on F, D flat and A.
    cycle = a.bars("Cycle")
    _ostinato(a, cycle)
    shape = a.doc.heads["Head A"].voices["RH"][0]
    for bar in cycle[::2]:
        move = (bar.chord().root - 5 + 6) % 12 - 6
        for (midi, length), pos in a._positions(shape):
            if midi is not None:
                a.add(
                    "piano", "right", "note", bar.at(pos), length * bar.unit, midi + move, 0.6, 0.22
                )
    # R1 T2: under the Solo the ostinato leaves out its three-group in every other bar.
    _ostinato(a, a.bars("Solo"), skip=lambda i, pos: i % 2 == 1 and pos >= 8)
    # R2 T2: in the Outro the right hand keeps the head in F while the ostinato moves.
    outro = a.bars("Outro")
    a.head("Head A", "RH", outro, vel=0.56)
    _ostinato(a, outro, vel=0.46)

    # Bass, R1 T2: only in each bar's three-group, silent in the four-group.
    def threes(bars: list[Bar]) -> None:
        for bar in bars:
            a.bass_root(bar, 8, 2.8, lo=29, hi=41)
            a.bass_root(bar, 11, 2.8, lo=29, hi=48, degree="fifth")

    for name in ("A1", "A2", "Hook1", "A3", "Hook2", "Hook3"):
        threes(a.bars(name))
    for k, pc in enumerate((5, 1, 9, 5)):  # the cycle's roots falling by major thirds
        bar = cycle[2 * k]
        midi = _in(pc + 24, 29, 41)
        a.bass(bar, 0, 27.5, midi, 0.7, voice="cycle", glide_from=midi + 1, glide_s=0.12)
    threes(outro[:7])  # R2 T1: the cycle's roots return under Dbmaj7 and Amaj7
    a.bass(outro[7], 0, 13.6, 29, 0.74, bite=0.6, voice="landing")

    # Kit, R1 T2: kick and hat in the verses; the snare saved for the hooks.
    kick_hat = {"kick": "kick", "hat": "hat"}
    for name in ("A1", "A2", "A3", "Cycle", "Outro"):
        a.groove(a.bars(name), rows=kick_hat)
    for name in ("Hook1", "Hook2", "Hook3"):
        a.groove(a.bars(name))
    solo = a.bars("Solo")
    a.groove(
        solo[:4],
        mods=lambda i, row, cell, tok: ("x" if cell == 0 else None) if row == "kick" else None,
    )
    a.groove(
        solo[4:8],
        mods=lambda i, row, cell, tok: (
            ("x" if cell == 0 else None) if row == "kick" else None if row == "snare" else tok
        ),
    )
    a.groove(
        solo[8:12],
        mods=lambda i, row, cell, tok: ("x" if cell == 0 else None) if row == "kick" else tok,
    )
    # R2 T2: the Solo's last four bars are seven straight kicks a bar into Hook3.
    a.groove(
        solo[12:],
        mods=lambda i, row, cell, tok: ("x" if cell % 2 == 0 else None) if row == "kick" else tok,
    )
    a.fill(solo[15], 10, ["tom-high", "tom-mid", "tom-mid", "tom-low"], vel=0.7, step=1.0)


def _track_8(a: Arr) -> None:
    """Everybody Float: piano R2 T1 (on R1 T2), bass R2 T2 (on R1 T2), kit R2 T2 (on R1 T2)."""
    a.chord_hits(
        a.bars("Intro"),
        [(0, 12)],
        lo=45,
        hi=74,
        vel=0.42,
        pedal=True,
        tones=lambda c: list(c.pcs()),
    )
    for name in ("A1", "A3"):
        a.head("Head A", "RH", a.bars(name), vel=0.62)
        a.head("Head A", "LH", a.bars(name), vel=0.52)
    # R1 T2: in A2 the hands swap lines; the left hand takes the melody an octave below.
    a.head("Head A", "RH", a.bars("A2"), hand="left", transpose=-12, vel=0.6)
    a.head("Head A", "LH", a.bars("A2"), hand="right", transpose=24, vel=0.5)
    for name in ("Hook1", "Hook2", "Hook3", "Hook4"):
        a.chord_hits(
            a.bars(name),
            [(0, 3), (6, 3)],
            lo=52,
            hi=76,
            vel=0.46,
            tones=lambda c: [c.third(), c.fifth(), c.seventh(), c.root],
        )
    breakdown = a.bars("Breakdown")
    a.chord_hits(breakdown[12:], [(3, 2), (9, 2)], lo=52, hi=74, vel=0.5)  # in at bar 13
    a.chord_hits(
        a.bars("Outro"),
        [(0, 12)],
        lo=50,
        hi=74,
        vel=0.36,
        pedal=True,
        tones=lambda c: list(c.pcs()),
    )
    # R2 T1 and R2 T2: the Coda trades the bass's riff bar and the head's first bar three
    # times, then a high E over a low D.
    riff = a.doc.heads["Riff"].voices[""][0]
    head_rh, head_lh = (a.doc.heads["Head A"].voices[v][0] for v in ("RH", "LH"))
    # The card runs 19.4 s past the 25 s Coda: the held ending and its natural decay fill it.
    coda_room = a.tl.card_s - a.tl.span("Coda").start
    unit, clock = 0.28, 0.4
    for _ in range(3):
        for (midi, length), pos in a._positions(riff):
            if midi is not None:
                a.free(
                    "Coda",
                    [(clock + pos * unit, length * unit * 0.95, midi, 0.62)],
                    part="bass",
                    voice="riff",
                    bite=0.08,
                )
        clock += 12 * unit + 0.35
        for source, voice in ((head_rh, "right"), (head_lh, "left")):
            for (midi, length), pos in a._positions(source):
                if midi is not None:
                    a.free("Coda", [(clock + pos * unit, length * unit, midi, 0.5)], voice=voice)
        clock += 12 * unit + 0.35
    hold = coda_room - clock - 8.0  # then about eight seconds of natural decay, no fade
    a.free("Coda", [(clock, hold, 26, 0.6)], part="bass", voice="hold", bite=0.0)
    a.free("Coda", [(clock, hold, 88, 0.46)])

    # Bass, R1 T2: walking dotted quarters through the verses; the riff under every hook.
    def walk(bars: list[Bar]) -> None:
        for i, bar in enumerate(bars):
            chord = bar.chord()
            root = _in(chord.bass + 24, 33, 45)
            nxt = bars[i + 1].chord() if i + 1 < len(bars) else chord
            target = _in(nxt.bass + 24, 33, 45)
            third = _nearest(chord.third(), root + 4, root, root + 12)
            fifth = _nearest(chord.fifth(), root + 7, root, root + 12)
            second = bar.chord(6)
            line = (
                root,
                third,
                _in(second.bass + 24, 33, 45) if second is not chord else fifth,
                target - 1 if target - 1 != root else target + 2,
            )
            for pos, midi in zip((0, 3, 6, 9), line, strict=True):
                a.bass(bar, pos, 2.7, midi, 0.68 if pos % 6 == 0 else 0.6, voice="walk")

    for name in ("A1", "A2", "A3", "Outro"):
        walk(a.bars(name))
    for name in ("Hook1", "Hook2", "Hook3", "Hook4"):
        a.bass_head("Riff", a.bars(name))
    a.bass_head("Riff", breakdown)  # the riff twice: eight bars alone, then the kit joins

    # Kit, R1 T2: cross-stick verses, the open kit and ride in the hooks.
    rim = {"kick": "kick", "snare": "rim"}
    for name in ("A1", "A2", "A3"):
        a.groove(a.bars(name), rows=rim)
    for name in ("Hook1", "Hook2", "Hook3", "Hook4"):
        a.groove(a.bars(name))
    a.groove(
        breakdown[8:],
        mods=lambda i, row, cell, tok: ("X" if cell == 9 else None) if row == "snare" else tok,
    )
    a.groove(a.bars("Outro"), rows={"snare": "rim", "ride": "ride"})  # R2 T2: no kick
    coda = a.tl.span("Coda")
    for ev in a.events:  # the longest hall on the record belongs to the coda
        if coda.start <= ev.time:
            ev.wet = 2.0


TRACK_BUILDERS = {
    1: _track_1,
    2: _track_2,
    3: _track_3,
    4: _track_4,
    5: _track_5,
    6: _track_6,
    7: _track_7,
    8: _track_8,
}


def _metric_db(bar: Bar, eighth: float) -> float:
    """Return a metric accent in dB: the downbeat leans, group starts lift, offbeats recede."""
    eighth = round(eighth * 2) / 2
    if eighth == 0:
        return 1.0
    groups = METER_GROUPS.get(bar.meter, (0,))
    if eighth in groups:
        return 0.5
    if eighth != int(eighth):
        return -1.0
    on_beat = eighth % 2 == 0 if bar.meter.endswith("/4") else False
    return -0.1 if on_beat else -0.5


def humanize(a: Arr) -> None:
    """Shape note velocities in place; pitches, onsets, gates and rests never change.

    Each part and voice (each kit piece for the drums) is its own deterministic stream. Notes
    struck together form one attack, and attacks form phrases that restart at a rest longer
    than most of a beat, at a section change, or after four bars. A phrase leans toward its
    middle and lets its ending go; a touch that wanders slowly from attack to attack keeps
    repeats from sounding identical; each meter's own groupings (2+2+3, 3+2, 4+3...) set the
    metric accents; the top of a piano chord sings over its inner voices; tom fills build. Bass
    notes that land harder bite harder, as Mica Low's tone roughens under pressure.
    """
    streams: dict[tuple[str, str], list[Ev]] = {}
    for ev in a.events:
        key = (ev.part, ev.kind if ev.part == "drums" else ev.voice)
        streams.setdefault(key, []).append(ev)
    beat = 2 * a.doc.eighth_s
    bars = a.tl.bars
    starts = [bar.start for bar in bars]
    for (part, voice), events in sorted(streams.items()):
        events.sort(key=lambda e: (e.time, e.midi))
        rng = random.Random(f"{ALBUM_ID}:{a.doc.number}:{part}:{voice}:touch-v2")
        attacks: list[list[Ev]] = []
        for ev in events:
            if attacks and ev.time - attacks[-1][0].time < 0.012:
                attacks[-1].append(ev)
            else:
                attacks.append([ev])
        phrases: list[list[list[Ev]]] = []
        span = None
        phrase_start = last_end = -math.inf
        for attack in attacks:
            onset = attack[0].time
            here = next((s for s in a.tl.spans if s.start <= onset < s.end), None)
            if (
                not phrases
                or here is not span
                or onset - last_end > 0.8 * beat
                or onset - phrase_start >= 16 * beat
            ):
                phrases.append([])
                phrase_start = onset
            phrases[-1].append(attack)
            span = here
            last_end = max(e.time + e.duration for e in attack)
        drums = part == "drums"
        touch = {"piano": 0.55, "bass": 0.6, "memory": 0.3}.get(part, 0.45)
        arch = 0.7 if drums else 1.5
        meter_scale = {"hat": 1.6, "ride": 1.4, "rim": 1.2}.get(voice, 1.2 if drums else 0.8)
        for phrase in phrases:
            bias = rng.uniform(-0.6, 0.6)
            wander = rng.uniform(-touch, touch)
            for index, attack in enumerate(phrase):
                position = index / max(1, len(phrase) - 1)
                wander = 0.45 * wander + 0.55 * rng.uniform(-touch, touch)
                if voice.startswith("tom"):
                    shape = 2.2 * position - 0.8  # a fill builds toward its last stroke
                else:
                    shape = arch * math.sin(math.pi * position) - 0.7 * position
                onset = attack[0].time
                # Look the bar up a little late, so an attack the timing looseness pulled a few
                # milliseconds early still counts as its own bar's downbeat.
                probe = onset + METRIC_SNAP_S
                index_bar = max(0, bisect.bisect_right(starts, probe) - 1)
                metric = 0.0
                if bars and bars[index_bar].start <= probe < bars[index_bar].end:
                    bar = bars[index_bar]
                    metric = _metric_db(bar, (onset - bar.start) / bar.unit) * meter_scale
                highest = max(e.midi for e in attack)
                for ev in attack:
                    voicing = 0.0
                    if part == "piano" and len(attack) > 1:
                        voicing = 0.6 if ev.midi == highest else -0.4
                    db = bias + shape + wander + metric + voicing + rng.uniform(-0.2, 0.2)
                    ev.velocity = min(0.99, max(0.002, ev.velocity * 10 ** (db / 20)))
                    if part == "bass" and ev.bite_to is None:
                        ev.bite = min(1.0, ev.bite + 0.05 * max(0.0, db))


def build_events(doc: Doc, timeline: Timeline) -> list[Ev]:
    """Realize one track, add the piano-derived texture, and return events in time order."""
    arrangement = Arr(doc, timeline)
    TRACK_BUILDERS[doc.number](arrangement)
    humanize(arrangement)
    arrangement.memory()
    for start, end in arrangement.muted:
        arrangement.events = [e for e in arrangement.events if not start <= e.time < end]
    events = [e for e in arrangement.events if e.time < timeline.card_s]
    for ev in events:
        ev.duration = min(ev.duration, timeline.card_s - ev.time)
    events.sort(key=lambda e: (e.time, e.part, e.midi))
    return events


# ---------------------------------------------------------------------------
# Synthesis: oscillators, noise and envelopes; no samples
# ---------------------------------------------------------------------------


def _hz(midi: float) -> float:
    return 440.0 * 2.0 ** ((midi - 69) / 12.0)


def _spectral(x: np.ndarray, lo: float = 0.0, hi: float | None = None, tilt: float = 0.0):
    """Band-limit `x` with a soft FFT mask; `tilt` darkens highs by dB per octave above 1 kHz."""
    spectrum = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), 1.0 / SAMPLE_RATE)
    mask = np.ones_like(freqs)
    if lo:
        mask *= 1 / (1 + (lo / np.maximum(freqs, 1e-3)) ** 4)
    if hi:
        mask *= 1 / (1 + (freqs / hi) ** 4)
    if tilt:
        mask *= 10 ** (-tilt * np.log2(np.maximum(freqs, 1000) / 1000) / 20)
    return np.fft.irfft(spectrum * mask, len(x))


_CACHE: dict[tuple, np.ndarray] = {}


def _piano(midi: float, vel: float, dur: float, pedal: bool) -> np.ndarray:
    """An acoustic piano tone from stretched, unevenly decaying partials and a hammer thump.

    Partials are slightly inharmonic (stretched upward) and decay faster as they rise; the
    lowest three use two detuned strings so the tone beats gently. Softer notes are darker.
    Every string starts at its own seeded phase, as real strings do, so a chord's partials do
    not line up into one sharp peak. The damper falls at the gate unless the pedal holds it.
    """
    key = ("piano", midi, round(vel, 2), round(dur, 2), pedal)
    if key in _CACHE:
        return _CACHE[key]
    f0 = _hz(midi)
    release = 1.4 if pedal else 0.22
    sustain = min(dur, 7.0)
    n = int((sustain + release + 0.05) * SAMPLE_RATE)
    t = np.arange(n, dtype=np.float64) / SAMPLE_RATE
    stretch = 0.00018 * 2 ** ((midi - 60) / 16)
    t60 = float(np.clip(7.5 * 2 ** (-(midi - 36) / 20), 0.55, 9.0))
    brightness = 0.35 + 1.05 * vel
    phases = np.random.default_rng(int(midi * 131)).uniform(0, 2 * np.pi, (20, 2))
    tone = np.zeros(n)
    for k in range(1, 20):
        fk = f0 * k * math.sqrt(1 + stretch * k * k)
        if fk > 11000:
            break
        amplitude = k**-1.15 * math.exp(-(k - 1) / (2.2 + 4.0 * brightness))
        decay = t60 / (1 + 0.45 * (k - 1)) / 6.91
        envelope = 0.62 * np.exp(-t / (decay * 0.22)) + 0.38 * np.exp(-t / decay)
        if k <= 3 and midi > 40:
            detune = 1.0 + 0.00045
            wave = 0.5 * (
                np.sin(2 * np.pi * fk * t + phases[k, 0])
                + np.sin(2 * np.pi * fk * detune * t + phases[k, 1])
            )
        else:
            wave = np.sin(2 * np.pi * fk * t + phases[k, 0])
        tone += amplitude * envelope * wave
    thump_n = int(0.012 * SAMPLE_RATE)
    rng = np.random.default_rng(int(midi * 7))
    thump = _spectral(rng.standard_normal(thump_n), 60, 900) * np.exp(-np.arange(thump_n) / 90)
    tone[:thump_n] += 0.05 * vel * thump
    attack = np.clip(t / 0.0025, 0, 1)
    damper = np.where(t < sustain, 1.0, np.exp(-(t - sustain) / (release / 4.5)))
    out = (tone * attack * damper * 0.3 * vel**1.25).astype(np.float32)
    _CACHE[key] = out
    return out


def _bass(ev: Ev) -> np.ndarray:
    """Pitched electronic bass: a centred sine fundamental with saturated upper partials.

    `bite` drives the upper-partial waveshaper; the fundamental is untouched, so the floor
    stays clear while the tone roughens (Mica Low). A glide slides from `glide_from`.
    """
    n = int((ev.duration + 0.09) * SAMPLE_RATE)
    t = np.arange(n, dtype=np.float64) / SAMPLE_RATE
    target = _hz(ev.midi)
    if ev.glide_from is not None:
        start = _hz(ev.glide_from)
        ramp = np.clip(t / max(ev.glide_s, 1e-3), 0, 1)
        freq = start * (target / start) ** (ramp * ramp * (3 - 2 * ramp))
    else:
        freq = np.full(n, target)
    phase = 2 * np.pi * np.cumsum(freq) / SAMPLE_RATE
    bite = (
        ev.bite
        if ev.bite_to is None
        else ev.bite + (ev.bite_to - ev.bite) * np.clip(t / max(ev.duration, 1e-3), 0, 1)
    )
    fundamental = np.sin(phase) + 0.22 * np.sin(2 * phase)
    drive = 1.2 + 7.0 * bite
    upper = np.tanh(drive * (0.55 * np.sin(2 * phase + 0.3) + 0.35 * np.sin(3 * phase)))
    upper = upper - np.tanh(drive * 0.0)
    tone = fundamental + (0.05 + 0.32 * bite) * upper
    attack = np.clip(t / 0.006, 0, 1)
    body = 0.82 + 0.18 * np.exp(-t / 0.25)
    if ev.duration > 1.2:  # a held note leans in and lets go: pressure, not a flat sustain
        body = body * (1 + 0.16 * np.sin(np.pi * np.clip(t / ev.duration, 0, 1)))
    release = np.clip((ev.duration + 0.08 - t) / 0.08, 0, 1)
    return (tone * attack * body * release * 0.5 * ev.velocity).astype(np.float32)


def _memory(ev: Ev) -> np.ndarray:
    """Piano-derived texture: a slow-blooming, softly beating trace of a remembered piano note."""
    n = int((ev.duration + 0.6) * SAMPLE_RATE)
    t = np.arange(n, dtype=np.float64) / SAMPLE_RATE
    f0 = _hz(ev.midi)
    tone = (
        np.sin(2 * np.pi * f0 * t)
        + 0.6 * np.sin(2 * np.pi * f0 * 1.0021 * t + 1.1)
        + 0.18 * np.sin(2 * np.pi * 2.001 * f0 * t + 0.4)
    )
    bloom = (1 - np.exp(-t / 0.35)) * np.exp(-t / (0.45 * ev.duration + 0.6))
    return (tone * bloom * 0.16 * ev.velocity).astype(np.float32)


def _drum(ev: Ev) -> np.ndarray:
    """One kit hit from noise and pitched sweeps: kick, snare, rim, hats, ride, crash, toms."""
    kind, vel = ev.kind, ev.velocity
    key = ("drum", kind, round(vel, 2), round(ev.duration, 2) if kind == "crash" else 0)
    if key in _CACHE:
        return _CACHE[key]
    rng = np.random.default_rng(abs(hash(kind)) % 2**32 if False else len(kind) * 101 + 7)
    length = {
        "kick": 0.55,
        "snare": 0.4,
        "rim": 0.12,
        "hat": 0.12,
        "open-hat": 0.6,
        "ride": 1.8,
        "crash": 2.6,
    }.get(kind, 0.7)
    n = int(length * SAMPLE_RATE)
    t = np.arange(n, dtype=np.float64) / SAMPLE_RATE
    noise = rng.standard_normal(n)
    if kind == "kick":
        freq = 46 + 92 * np.exp(-t / 0.032)
        body = np.sin(2 * np.pi * np.cumsum(freq) / SAMPLE_RATE) * np.exp(-t / 0.24)
        click = _spectral(noise, 1500, 6000) * np.exp(-t / 0.0025)
        out = 1.0 * body + 0.18 * click
    elif kind == "snare":
        tone = (np.sin(2 * np.pi * 186 * t) + 0.5 * np.sin(2 * np.pi * 332 * t)) * np.exp(-t / 0.07)
        wires = _spectral(noise, 1400, 9000) * np.exp(-t / (0.09 + 0.08 * vel))
        out = 0.45 * tone + 0.6 * wires
    elif kind == "rim":
        out = (_spectral(noise, 900, 3500) * 0.7 + np.sin(2 * np.pi * 1180 * t)) * np.exp(
            -t / 0.018
        )
    elif kind in ("hat", "open-hat"):
        decay = 0.032 if kind == "hat" else 0.24
        out = 0.5 * _spectral(noise, 6500, 15000) * np.exp(-t / decay)
    elif kind in ("ride", "crash"):
        partials = (412, 611, 739, 977, 1283, 1811, 2467)
        metal = sum(np.sin(2 * np.pi * f * t + i) for i, f in enumerate(partials)) / 4
        wash = _spectral(noise, 3500 if kind == "ride" else 2500, 14000)
        decay = 1.1 if kind == "ride" else 1.5
        out = (0.25 * metal + 0.45 * wash) * np.exp(-t / decay)
        out[: int(0.004 * SAMPLE_RATE)] *= 1.6
        if kind == "crash":
            choke = np.clip((ev.duration - t) / 0.03, 0, 1)
            out *= choke
    else:  # toms
        base = {"tom-low": 92, "tom-mid": 128, "tom-high": 172}[kind]
        freq = base * (1 + 0.35 * np.exp(-t / 0.05))
        out = np.sin(2 * np.pi * np.cumsum(freq) / SAMPLE_RATE) * np.exp(-t / 0.28)
        out += 0.08 * _spectral(noise, 200, 3000) * np.exp(-t / 0.02)
    attack = np.clip(t / 0.0008, 0, 1)
    result = (out * attack * 0.55 * vel).astype(np.float32)
    _CACHE[key] = result
    return result


def _render(ev: Ev) -> np.ndarray:
    if ev.part == "piano":
        return _piano(ev.midi, ev.velocity, ev.duration, ev.pedal)
    if ev.part == "bass":
        return _bass(ev)
    if ev.part == "memory":
        return _memory(ev)
    return _drum(ev)


def _pan(pan: float) -> tuple[float, float]:
    angle = (max(-1.0, min(1.0, pan)) + 1.0) * math.pi / 4
    return math.cos(angle), math.sin(angle)


# Part gains set from dry stem levels: the piano carries the heads, so it sits about level with
# the bass in RMS; the texture stays about 12 dB under the piano; the kick is held back a little
# so its transients do not set every track's true peak.
PART_GAIN = {"piano": 2.8, "memory": 0.9, "bass": 0.62, "drums": 1.0, "kick": 0.8}

# Bus send levels into the hall; the bass and kick stay dry and centred.
_SEND = {
    "piano": 0.24,
    "memory": 0.55,
    "snare": 0.14,
    "rim": 0.1,
    "ride": 0.08,
    "crash": 0.12,
    "hat": 0.04,
    "open-hat": 0.06,
    "tom-low": 0.1,
    "tom-mid": 0.1,
    "tom-high": 0.1,
}


def _hall(seconds: float, seed: int) -> np.ndarray:
    """A decorrelated stereo hall impulse: darkening noise with an exponential tail."""
    n = int((seconds * 1.2 + 0.03) * SAMPLE_RATE)
    rng = np.random.default_rng(seed)
    t = np.arange(n) / SAMPLE_RATE
    envelope = np.exp(-6.91 * t / seconds) * np.clip((t - 0.018) / 0.01, 0, 1)
    channels = []
    for _ in range(2):
        noise = _spectral(rng.standard_normal(n), 180, 7000, tilt=2.0)
        channels.append(noise * envelope)
    ir = np.stack(channels, axis=1)
    return (ir / np.sqrt(np.sum(ir**2) / 2)).astype(np.float32)


def _convolve(dry: np.ndarray, ir: np.ndarray) -> np.ndarray:
    """Overlap-add FFT convolution of a stereo bus with a stereo impulse, channel by channel."""
    block = 1 << 16
    size = 1 << math.ceil(math.log2(block + len(ir)))
    out = np.zeros((len(dry) + len(ir), 2), np.float32)
    for channel in range(2):
        kernel = np.fft.rfft(ir[:, channel], size)
        for start in range(0, len(dry), block):
            piece = dry[start : start + block, channel]
            wet = np.fft.irfft(np.fft.rfft(piece, size) * kernel, size)[: len(piece) + len(ir)]
            out[start : start + len(wet), channel] += wet.astype(np.float32)
    return out[: len(dry)]


def _highpass(x: np.ndarray, hz: float) -> np.ndarray:
    return _spectral(x.astype(np.float64), hz).astype(np.float32)


def render_audio(doc: Doc, timeline: Timeline, events: list[Ev]) -> np.ndarray:
    """Mix one track's events into a stereo float32 buffer with its lead-in and gap.

    Buses: piano, memory, bass and each kit piece mix dry; the hall send is convolved once.
    Per-track mastery notes from the documents: Borrowed Light ducks the bass 2 dB under the
    kick in the hooks; Shoal in Sevens and Three Moons, One Tide cut the kick's body at 60 and
    80 Hz; Hole in the Reef's two bars are digital silence, including the hall's tail.
    """
    lead = round(LEAD_S.get(doc.number, 0.0) * SAMPLE_RATE)
    music = round(timeline.card_s * SAMPLE_RATE)
    total = lead + music + round(TAIL_S.get(doc.number, 0.0) * SAMPLE_RATE)
    names = ("dry", "piano", "send", "kick", "bass")
    buses = {name: np.zeros((total, 2), np.float32) for name in names}
    for ev in events:
        mono = _render(ev) * PART_GAIN["kick" if ev.kind == "kick" else ev.part]
        start = lead + round(ev.time * SAMPLE_RATE)
        count = min(len(mono), lead + music - start)
        if count <= 0:
            continue
        left, right = _pan(ev.pan)
        stereo = np.stack((mono[:count] * left, mono[:count] * right), axis=1)
        bus = {"bass": "bass", "piano": "piano"}.get(ev.part, "dry")
        if ev.kind == "kick":
            bus = "kick"
        buses[bus][start : start + count] += stereo
        send = _SEND.get(ev.part if ev.part in ("piano", "memory") else ev.kind, 0.0)
        if send:
            buses["send"][start : start + count] += stereo * send * ev.wet
    gain = section_gain(timeline, total, lead)
    for bus in buses.values():
        bus *= gain[:, None]
    if doc.number == 1:
        _duck_bass(buses, events, timeline, lead)
    if doc.number in (2, 7):
        cut = 60.0 if doc.number == 2 else 80.0
        for channel in range(2):
            buses["kick"][:, channel] = _highpass(buses["kick"][:, channel], cut)
    buses["piano"] *= _peak_compressor(buses["piano"])[:, None]
    seconds, scale = HALL[doc.number]
    wet = _convolve(buses["send"], _hall(seconds, 300 + doc.number)) * (0.42 * scale)
    mix = buses["dry"] + buses["piano"] + buses["kick"] + buses["bass"] + wet
    rng = np.random.default_rng(900 + doc.number)
    room = _spectral(rng.standard_normal(total), 120, 4000, tilt=3.0).astype(np.float32)
    room *= ROOM_TONE / max(float(np.sqrt(np.mean(room**2))), 1e-9)
    mix += room[:, None]
    fade = int(0.04 * SAMPLE_RATE)
    mix[lead + music - fade : lead + music] *= np.linspace(1, 0, fade, dtype=np.float32)[:, None]
    mix[lead + music :] = room[lead + music :, None]
    if doc.number == 6:  # the Hole: absolute silence, the record's only digital silence
        hole = timeline.span("Hole")
        a, b = lead + round(hole.start * SAMPLE_RATE), lead + round(hole.end * SAMPLE_RATE)
        edge = int(0.006 * SAMPLE_RATE)
        mix[a - edge : a] *= np.linspace(1, 0, edge, dtype=np.float32)[:, None]
        mix[a:b] = 0
    return mix


def _peak_compressor(bus: np.ndarray) -> np.ndarray:
    """Return a gentle 3:1 gain curve for the piano bus's loudest half-percent of peaks.

    The envelope is a 10 ms sliding maximum smoothed over 60 ms, read ahead of the sound, so
    the reduction is in place before an attack arrives and fades after it; nothing below the
    bus's 99.5th-percentile envelope is touched. This keeps the master limiter's work small
    without flattening the phrase and section dynamics.
    """
    level = np.abs(bus).max(axis=1).astype(np.float64)
    width = int(0.01 * SAMPLE_RATE) | 1
    envelope = -house._sliding_min(-level, width)
    envelope = house._boxcar(envelope, int(0.06 * SAMPLE_RATE) | 1)
    sounding = envelope[envelope > 1e-4]
    if not len(sounding):
        return np.ones(len(bus), np.float32)
    threshold = float(np.quantile(sounding, 0.995))
    over = np.maximum(envelope / threshold, 1.0)
    return (over ** (1 / 3 - 1)).astype(np.float32)


def section_gain(timeline: Timeline, total: int, lead: int) -> np.ndarray:
    """Return the linear section-gain envelope for a mix of `total` samples.

    Each section moves in dB from its first Form mark to its last (SECTION_DB); boundaries are
    eased over SECTION_EASE_S so a new section arrives as a breath, not a step. The lead-in and
    trailing gap take their neighbouring section's level.
    """
    rate = 100
    frames = math.ceil(total / SAMPLE_RATE * rate) + 1
    times = np.arange(frames) / rate - lead / SAMPLE_RATE
    curve = np.zeros(frames)
    for span in timeline.spans:
        a, b = SECTION_DB[span.marks[0]], SECTION_DB[span.marks[1]]
        inside = (times >= span.start) & (times < span.end)
        frac = (times[inside] - span.start) / max(span.end - span.start, 1e-6)
        curve[inside] = a + (b - a) * frac
    first, last = timeline.spans[0], timeline.spans[-1]
    curve[times < first.start] = SECTION_DB[first.marks[0]]
    curve[times >= last.end] = SECTION_DB[last.marks[1]]
    width = int(SECTION_EASE_S * rate) | 1
    padded = np.pad(curve, width // 2, mode="edge")
    curve = np.convolve(padded, np.ones(width) / width, mode="valid")
    samples = np.arange(total) / SAMPLE_RATE * rate
    return (10 ** (np.interp(samples, np.arange(frames), curve) / 20)).astype(np.float32)


def _duck_bass(buses, events, timeline, lead) -> None:
    """Duck the bass bus up to 2 dB under each kick, in the hooks only (Borrowed Light)."""
    total = len(buses["bass"])
    envelope = np.zeros(total, np.float32)
    hooks = [s for s in timeline.spans if s.name.startswith("Hook")]
    for ev in events:
        if ev.kind != "kick" or not any(s.start <= ev.time < s.end for s in hooks):
            continue
        start = lead + round(ev.time * SAMPLE_RATE)
        n = min(int(0.18 * SAMPLE_RATE), total - start)
        envelope[start : start + n] = np.maximum(
            envelope[start : start + n], np.exp(-np.arange(n) / (0.07 * SAMPLE_RATE))
        )
    gain = 1 - (1 - 10 ** (-2 / 20)) * envelope
    buses["bass"] *= gain[:, None]


# ---------------------------------------------------------------------------
# Mastering: the house limiter, measurement and MP3 code
# ---------------------------------------------------------------------------


def master(raw: Path, work: Path, number: int) -> dict[str, object]:
    """Master linearly; use the look-ahead limiter only if linear gain cannot reach -16 LUFS.

    Linear gain is kept when it lands within LIMITER_FALLBACK_LU of target under the raw
    true-peak target; otherwise, or when its encoded peak still crosses -1.2 dBTP, the house
    look-ahead limiter masters the track.
    """
    try:
        linear = house.master_track(
            raw, work, number, house.Mastering(raw_tp_target=LINEAR_TP_TARGET_RAW)
        )
    except house.RenderError:  # the encoder pushed true peak over the ceiling
        linear = {"integrated_shortfall_lu": float("inf")}
    if linear["integrated_shortfall_lu"] <= LIMITER_FALLBACK_LU:
        return {**linear, "linear_shortfall_lu": linear["integrated_shortfall_lu"]}
    for ceiling in LIMITER_CEILINGS_RAW:
        try:
            limited = house.master_track(
                raw, work, number, house.Mastering(limiter_ceiling_raw=ceiling)
            )
            break
        except house.RenderError:  # encoded overshoot: try the next, lower raw ceiling
            if ceiling == LIMITER_CEILINGS_RAW[-1]:
                raise
    shortfall = linear["integrated_shortfall_lu"]
    return {**limited, "linear_shortfall_lu": None if math.isinf(shortfall) else shortfall}


# ---------------------------------------------------------------------------
# Archive and cover
# ---------------------------------------------------------------------------


def _num(value: float) -> int | float:
    rounded = round(float(value), 4)
    return int(rounded) if rounded.is_integer() else rounded


def _archive_kind(ev: Ev) -> str:
    return "hit" if ev.part == "drums" else ev.kind


def album_record(doc: Doc, timeline: Timeline, events: list[Ev], mp3: bytes) -> dict[str, object]:
    """Build one track's `window.DC3_ALBUM` record; times include the side's lead-in.

    The palette is background, body, highlight, as the undertow painters read it. Drum rows
    carry General MIDI numbers so the score normalizer names kick, snare, rim and hat.
    """
    lead = LEAD_S.get(doc.number, 0.0)
    eighth = doc.eighth_s
    return {
        "number": doc.number,
        "title": doc.title,
        "side": doc.side,
        "scene": doc.scene,
        "scene_label": doc.label,
        "key": doc.key,
        "tempo": doc.tempo,
        "bpm": _num(30.0 / eighth),
        "meter": doc.meter,
        "palette": list(doc.palette),
        "duration": _num(lead + doc.card_s),
        "lead_in": _num(lead),
        "sections": [
            {
                "name": span.name,
                "start": _num(lead + span.start),
                "end": _num(lead + span.end),
                "mode": span.mode,
                "intensity": span.intensity,
            }
            for span in timeline.spans
        ],
        "events": [
            {
                "part": ev.part,
                "kind": _archive_kind(ev),
                "voice": ev.voice,
                "time": _num(lead + ev.time),
                "duration": _num(ev.duration),
                "midi": _num(ev.midi),
                "velocity": round(ev.velocity, 3),
                "pan": round(ev.pan, 3),
            }
            for ev in events
        ],
        "audio": "data:audio/mpeg;base64," + base64.b64encode(mp3).decode("ascii"),
    }


_PAGE_STYLE = (
    ":root{color-scheme:dark}body{margin:0;background:#06121a;color:#e6e2d6;font:15px "
    "system-ui,sans-serif}main{max-width:880px;margin:0 auto;padding:32px 20px}"
    "h1{font-weight:500;margin:4px 0 12px}.eyebrow{color:#e3b660;letter-spacing:.08em;"
    "text-transform:uppercase;font-size:12px;margin:0}.note{color:#a9b0ad}"
    "audio{width:100%;margin:14px 0}button{font:inherit;color:inherit;background:#ffffff0d;"
    "border:1px solid #ffffff26;border-radius:100px;padding:8px 14px;margin:3px;cursor:pointer}"
    "button[aria-current=true]{border-color:#2fa39a}ol{padding-left:0;list-style:none}li{margin:0}"
    "h2{font-size:13px;color:#a9b0ad;font-weight:500;margin:18px 0 4px}"
    "#sections{margin-top:18px;color:#a9b0ad;font-size:13px}"
    "footer{margin-top:28px;color:#87908d;font-size:12px}"
)
_PAGE_SCRIPT = """(() => {
  const album = window.DC3_ALBUM;
  const audio = document.getElementById('player');
  const sides = document.getElementById('sides');
  const now = document.getElementById('now');
  const sections = document.getElementById('sections');
  const clock = (s) => Math.floor(s / 60) + ':' + String(Math.floor(s % 60)).padStart(2, '0');
  let current = -1;
  const buttons = [];
  function show(index) {
    current = index;
    const track = album.tracks[index];
    audio.src = track.audio;
    buttons.forEach((b, i) => b.setAttribute('aria-current', String(i === index)));
    now.textContent = 'Side ' + track.side + ' · ' + track.number + '. ' + track.title + ' · ' +
      track.scene_label + ' · ' + track.key + ' · ' + track.meter + ' · ' + clock(track.duration);
    sections.textContent = track.sections.map((s) => s.name + ' ' + clock(s.start)).join('  ·  ');
  }
  let side = '';
  let list = null;
  album.tracks.forEach((track, index) => {
    if (track.side !== side) {
      side = track.side;
      const heading = document.createElement('h2');
      heading.textContent = 'Side ' + side;
      list = document.createElement('ol');
      sides.appendChild(heading);
      sides.appendChild(list);
    }
    const li = document.createElement('li');
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = String(track.number).padStart(2, '0') + ' ' + track.title;
    button.addEventListener('click', () => { show(index); audio.play(); });
    buttons.push(button);
    li.appendChild(button);
    list.appendChild(li);
  });
  audio.addEventListener('ended', () => {
    if (current + 1 < album.tracks.length) { show(current + 1); audio.play(); }
  });
  show(0);
})();"""


def build_archive(records: list[dict[str, object]], album_seconds: int) -> bytes:
    """Return the gzip'd offline HTML page embedding `window.DC3_ALBUM` (gzip mtime 0)."""
    album = {
        "band": BAND,
        "title": ALBUM_TITLE,
        "album": ALBUM_ID,
        "scope": "LP",
        "album_duration": album_seconds,
        "instrumental": True,
        "rendering": "procedural synthesis of the score; no samples or human recordings",
        "made_with": {"model": MODEL, "harness": HARNESS},
        "tracks": records,
    }
    payload = json.dumps(album, ensure_ascii=True, separators=(",", ":")).replace("</", "<\\/")
    page = (
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{html.escape(ALBUM_TITLE)} — {html.escape(BAND)}</title>"
        f"<style>{_PAGE_STYLE}</style></head><body><main>"
        f'<p class="eyebrow">{html.escape(BAND)} · {ALBUM_ID} · LP</p>'
        f"<h1>{html.escape(ALBUM_TITLE)}</h1>"
        '<p class="note">Eight procedurally synthesized tracks rendered from the score, on two '
        "sides. The page plays audio and lists sections; the app draws the visuals from score "
        "events.</p>"
        '<audio id="player" controls preload="metadata"></audio><div id="now"></div>'
        '<div id="sides"></div><div id="sections"></div>'
        "<footer>Drowning Collective: Iris Current (acoustic piano), Mica Low (pitched electronic "
        "bass), Pax Lilt (drum kit); piano-derived texture as a production layer. Mastered by "
        "The Night Operator. Visuals: Silt Index and Nerve Current. "
        f"Made with {MODEL}.</footer></main>"
        f"<script>window.DC3_ALBUM={payload};</script>"
        f"<script>{_PAGE_SCRIPT}</script></body></html>"
    )
    return gzip.compress(page.encode("utf-8"), compresslevel=9, mtime=0)


def render_cover(path: Path, palette: tuple[str, str, str]) -> None:
    """Draw cover direction A as a metadata-free 1024-pixel JPEG.

    A cluster of rounded mineral-grey ink bodies lifts off a black sea floor toward a thin
    amber line near the top of a deep blue field. Ink-wash bodies are soft-edged fields with
    grain and darker cores; the clear water under the cluster shows it has left the floor.
    Rendered at 2048 pixels and downsampled; deterministic; no text, logos or people.
    """
    from PIL import Image

    size = 2048
    deep, body, amber = (
        np.array([int(c[i : i + 2], 16) for i in (1, 3, 5)], float) / 255 for c in palette
    )
    y, x = np.mgrid[0:size, 0:size].astype(np.float64) / size
    rng = np.random.default_rng(3)
    grain = _cover_noise(rng, size)
    depth = np.clip(y, 0, 1)
    image = (
        deep[None, None, :] * (1.25 - 0.55 * depth[..., None]) * (0.94 + 0.08 * grain[..., None])
    )
    # The sea floor: a black, uneven band along the bottom.
    floor = 0.86 + 0.018 * np.sin(x * 9.0 + 0.6) + 0.01 * np.sin(x * 23.0)
    floor_mask = np.clip((y - floor) * 140, 0, 1)
    image *= (1 - 0.96 * floor_mask)[..., None]
    # The cluster: rounded bodies, lifted clear of the floor, weighted left of centre.
    bodies = [
        (0.40, 0.56, 0.135, 0.105),
        (0.56, 0.52, 0.12, 0.098),
        (0.47, 0.42, 0.11, 0.085),
        (0.31, 0.47, 0.085, 0.072),
        (0.63, 0.62, 0.085, 0.07),
        (0.50, 0.66, 0.1, 0.075),
        (0.36, 0.64, 0.07, 0.06),
        (0.58, 0.38, 0.06, 0.05),
        (0.69, 0.47, 0.055, 0.048),
    ]
    coverage = np.zeros((size, size))
    shade = np.zeros((size, size))
    for i, (cx, cy, rx, ry) in enumerate(bodies):
        wobble = 0.03 * np.sin(np.arctan2(y - cy, x - cx) * (3 + i % 3) + i)
        r = np.hypot((x - cx) / rx, (y - cy) / ry) + wobble + 0.04 * (grain - 0.5)
        mask = np.clip((1.0 - r) * 9, 0, 1)
        coverage = np.maximum(coverage, mask)
        shade = np.maximum(shade, mask * (0.55 + 0.45 * np.clip(1 - r, 0, 1)))
    ink = body[None, None, :] * (0.55 + 0.6 * shade[..., None]) * (0.85 + 0.25 * grain[..., None])
    image = image * (1 - coverage[..., None]) + ink * coverage[..., None]
    # A thin amber line near the top edge, the surface the bodies rise toward.
    line_y = 0.13 + 0.006 * np.sin(x * 7.0 + 1.0)
    line = np.exp(-(((y - line_y) / 0.0024) ** 2)) * np.clip(1.15 - np.abs(x - 0.52) * 1.6, 0, 1)
    image = image * (1 - line[..., None]) + amber[None, None, :] * line[..., None]
    pixels = (np.clip(image, 0, 1) ** (1 / 1.0) * 255 + 0.5).astype(np.uint8)
    picture = Image.fromarray(pixels, "RGB").resize((1024, 1024), Image.Resampling.LANCZOS)
    picture.info.clear()
    path.parent.mkdir(parents=True, exist_ok=True)
    picture.save(path, format="JPEG", quality=92, optimize=True, subsampling=0)


def _cover_noise(rng: np.random.Generator, size: int) -> np.ndarray:
    """Smooth ink-wash grain in 0..1 from low-passed noise at a few scales."""
    out = np.zeros((size, size))
    for scale, weight in ((24, 0.5), (96, 0.3), (384, 0.2)):
        small = rng.random((scale, scale))
        spectrum = np.fft.rfft2(small)
        fy = np.fft.fftfreq(scale)[:, None]
        fx = np.fft.rfftfreq(scale)[None, :]
        small = np.fft.irfft2(spectrum * np.exp(-(fx**2 + fy**2) * 60), (scale, scale))
        index = np.arange(size) * scale // size
        out += weight * small[index][:, index]
    out -= out.min()
    return out / max(out.max(), 1e-9)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def _write_atomic(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(data)
    temporary.replace(path)


def file_seconds(doc: Doc) -> float:
    """Return one track's MP3 length: lead-in, card length and trailing gap."""
    return LEAD_S.get(doc.number, 0.0) + doc.card_s + TAIL_S.get(doc.number, 0.0)


def _plan_line(doc: Doc, timeline: Timeline, events: list[Ev]) -> str:
    counts: dict[str, int] = {}
    for ev in events:
        counts[ev.part] = counts.get(ev.part, 0) + 1
    parts = ", ".join(f"{p} {n}" for p, n in sorted(counts.items()))
    return (
        f"{doc.number} {doc.title} (side {doc.side}): {len(timeline.bars)} bars, form "
        f"{timeline.music_s:.2f}s, card {doc.card_s}s, file {file_seconds(doc):.0f}s, "
        f"events {len(events)} ({parts})"
    )


def main(argv: list[str] | None = None) -> int:
    """Render the album, print the plan with --plan-only, or audition tracks with --only."""
    parser = argparse.ArgumentParser(description="Render Drowning Collective A-03, Buoyant.")
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument(
        "--work-dir",
        type=Path,
        default=None,
        help="scratch directory; default is a temporary one that is removed",
    )
    parser.add_argument("--keep-work", action="store_true", help="keep the scratch directory")
    parser.add_argument(
        "--plan-only",
        action="store_true",
        help="parse, lay out and count events; skip audio, archive and cover",
    )
    parser.add_argument(
        "--only",
        type=int,
        nargs="*",
        default=None,
        help="render and master only these tracks into the work dir; no archive",
    )
    args = parser.parse_args(argv)

    album_dir = args.repo_root / ALBUM_DIR
    docs = [load_doc(album_dir / "tracks" / name) for name in TRACK_FILES]
    if len({doc.scene for doc in docs}) != len(docs):
        raise RenderError("scene IDs must be unique across the eight tracks")
    timelines = [build_timeline(doc) for doc in docs]
    events = [build_events(doc, tl) for doc, tl in zip(docs, timelines, strict=True)]
    for side in ("A", "B"):
        seconds = sum(file_seconds(d) for d in docs if d.side == side)
        if seconds > 22 * 60:
            raise RenderError(f"side {side} runs {seconds:.0f}s; flip the record by 22:00")
    if args.plan_only:
        for doc, tl, evs in zip(docs, timelines, events, strict=True):
            print(_plan_line(doc, tl, evs))
        print(f"album {sum(file_seconds(d) for d in docs):.0f}s")
        return 0

    work = args.work_dir or Path(tempfile.mkdtemp(prefix="dc3-a03-"))
    work.mkdir(parents=True, exist_ok=True)
    chosen = set(args.only) if args.only is not None else None
    report: dict[str, object] = {"tracks": []}
    try:
        records = []
        for doc, tl, evs in zip(docs, timelines, events, strict=True):
            if chosen is not None and doc.number not in chosen:
                continue
            _CACHE.clear()
            mix = render_audio(doc, tl, evs)
            raw = work / f"t{doc.number:02d}.f32"
            raw.write_bytes(mix.astype("<f4").tobytes())
            del mix
            mastered = master(raw, work, doc.number)
            mp3 = Path(str(mastered["mp3"])).read_bytes()
            records.append(album_record(doc, tl, evs, mp3))
            report["tracks"].append(
                {
                    "number": doc.number,
                    "title": doc.title,
                    "side": doc.side,
                    "card_s": doc.card_s,
                    "file_s": file_seconds(doc),
                    "duration_s": mastered["duration_s"],
                    "events": len(evs),
                    "mp3_bytes": len(mp3),
                    "mp3_sha256": hashlib.sha256(mp3).hexdigest(),
                    "gain_db": mastered["gain_db"],
                    "limited_by": mastered["limited_by"],
                    "linear_shortfall_lu": mastered["linear_shortfall_lu"],
                    "limiter": mastered["limiter"],
                    "raw": mastered["raw"],
                    "encoded": mastered["encoded"],
                }
            )
            print(json.dumps(report["tracks"][-1]), flush=True)
        if chosen is None:
            album_seconds = round(sum(file_seconds(d) for d in docs))
            archive = build_archive(records, album_seconds)
            archive_path = args.repo_root / ARCHIVE_PATH
            _write_atomic(archive_path, archive)
            cover_path = args.repo_root / COVER_PATH
            cover_tmp = work / "cover.jpg"
            render_cover(cover_tmp, docs[7].palette)
            shutil.copyfile(cover_tmp, cover_path)
            report["archive"] = {
                "path": str(ARCHIVE_PATH),
                "bytes": len(archive),
                "sha256": hashlib.sha256(archive).hexdigest(),
                "html_bytes": len(gzip.decompress(archive)),
                "html_sha256": hashlib.sha256(gzip.decompress(archive)).hexdigest(),
            }
            report["cover"] = {
                "path": str(COVER_PATH),
                "bytes": cover_path.stat().st_size,
                "sha256": hashlib.sha256(cover_path.read_bytes()).hexdigest(),
            }
            report["album_seconds"] = album_seconds
        (work / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps({k: v for k, v in report.items() if k != "tracks"}, indent=2))
    finally:
        if args.work_dir is None and not args.keep_work:
            shutil.rmtree(work, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
