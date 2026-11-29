#!/usr/bin/env python3
"""Render Coupon Seance's A-03 album into procedural audio and an offline player archive.

Parse the six authored track documents into bar timelines. The `_track_N` functions realize
selected takes as note events; NumPy synthesizes those events from oscillators, noise and
envelopes, without samples. The same score records feed the app's `haunt` painters.

Tracks 2-5 use linear gain bounded by a raw -1.5 dBTP target: toward -16 LUFS for tracks 2-4,
and -16.1 LUFS under a -1.3 dBTP encoded ceiling for track 5. Tracks 1 and 6 use a minimal
look-ahead true-peak limiter; all encoded MP3s stay at or below -1.2 dBTP. MP3 is 192 kbps.
Tracks 1-5 carry 2 s of trailing silence; track 6 ends with its 18 s free coda. The archive
is gzip'd offline HTML with inline MP3 data URIs. The cover is a deterministic 1024 px JPEG
drawn with Pillow.

Output is deterministic for the same Markdown, FFmpeg and Pillow versions. Only the archive
and cover paths under the repo root are written. Scratch WAV and MP3 files go to a temporary
directory removed unless --keep-work is given. Musical decisions come from the Markdown or
from a `_track_N` function naming its chosen take; SELECTED_TAKES is checked against each
Band decision so the render cannot drift from the authored documents.
"""

from __future__ import annotations

import argparse
import base64
import dataclasses
import gzip
import hashlib
import html
import json
import math
import random
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np

SAMPLE_RATE = 44_100
GAP_S = 2.0
ALBUM_ID = "A-03"
BAND = "Coupon Seance"
ALBUM_TITLE = "More Room to Move"
CATALOG_DURATION_S = 1559
MODEL = "openai-codex/gpt-6.1-sol"
HARNESS = "OhMyPi"
ALBUM_DIR = Path("albums/B-01-coupon-seance/A-03-more-room-to-move")
ARCHIVE_PATH = Path("src/clangor_visualis_machina/albums/coupon-seance-more-room-to-move.html.gz")
COVER_PATH = Path("src/clangor_visualis_machina/artwork/coupon-seance-more-room-to-move.jpg")
MP3_BITRATE = "192k"
LOUDNESS_I = -16.0
# Linear masters reserve raw peak headroom for encoder overshoot. A peak-limited track may
# sit below the integrated-loudness reference; do not flatten its new expressive note dynamics.
TRUE_PEAK_TARGET_DBTP = -1.5
TRUE_PEAK_CEILING_DBTP = -1.2  # album card ceiling; the encoded MP3 must not exceed it
# Encoded integrated loudness may miss its target by this much when loudness sets the gain.
LOUDNESS_TOLERANCE_LU = 0.15
# The look-ahead limiter reads peaks at LIMITER_OVERSAMPLE x to catch inter-sample overshoot.
# Gain begins falling LIMITER_LOOKAHEAD_S before a peak.
LIMITER_OVERSAMPLE = 4
LIMITER_LOOKAHEAD_S = 0.005
# Limited tracks are re-gained after encoding until their integrated loudness is this close to
# target.
LIMITER_TOLERANCE_LU = 0.05
LIMITER_MAX_PASSES = 4


@dataclasses.dataclass(frozen=True)
class Mastering:
    """How one track is brought to level and checked against the ceiling.

    Attributes:
        target_lufs: Integrated loudness the encoded MP3 is brought to (LUFS).
        encoded_tp_ceiling: Highest accepted encoded true peak (dBTP).
        raw_tp_target: Raw mix true-peak ceiling for linear masters (dBTP).
        limiter_ceiling_raw: Raw mix ceiling for limited masters (dBTP); None selects
            the linear master.
    """

    target_lufs: float = LOUDNESS_I
    encoded_tp_ceiling: float = TRUE_PEAK_CEILING_DBTP
    raw_tp_target: float = TRUE_PEAK_TARGET_DBTP
    limiter_ceiling_raw: float | None = None


# Per-track policy: tracks 2-4 stay linear; track 5 is linear toward -16.1 LUFS with a
# -1.3 dBTP encoded ceiling. Tracks 1 and 6 need limiting to reach -16 LUFS under -1.2 dBTP.
MASTERING: dict[int, Mastering] = {
    1: Mastering(limiter_ceiling_raw=-1.0),
    5: Mastering(target_lufs=-16.1, encoded_tp_ceiling=-1.3),
    6: Mastering(limiter_ceiling_raw=-1.0),
}
TRACK_FILES = (
    "01-a-little-more-gravity.md",
    "02-leave-room-for-the-moon.md",
    "03-the-floor-has-other-plans.md",
    "04-one-step-outside.md",
    "05-velvet-has-a-memory.md",
    "06-nobody-closes-the-sky.md",
)
# Authored dynamic levels feed synthesis; visual brightness is independent of velocity.
DYNAMICS = {"pp": 0.2, "p": 0.3, "mp": 0.42, "mf": 0.55, "f": 0.72}
DYNAMIC_INTENSITY = {"pp": 0.15, "p": 0.25, "mp": 0.4, "mf": 0.6, "f": 0.8}
# Authored section-gain curve in dB, applied to each note's velocity in its section. A Form
# texture's first and last dynamic marks set the level at the section's start and end. Quiet
# marks sit deeper than the velocity table alone so quiet sections widen LRA. Loud marks stay at
# 0 dB: lifting them raised the true-peak-to-loudness ratio, which the -1.2 dBTP ceiling forbids.
SECTION_GAIN_DB = {"pp": -9.0, "p": -5.0, "mp": -2.0, "mf": 0.0, "f": 0.0}
DYNAMIC_MARK_RE = re.compile(r"\b(pp|mp|mf|p|f)\b")
PART_FROM_CARD = {
    "crooked keys": "keys",
    "haunted electronics": "ether",
    "electric bass": "bass",
    "violin": "violin",
}
# (round, take) per part, as set by each track's Band decision. parse_doc rejects any drift.
SELECTED_TAKES = {
    1: {"keys": (2, 2), "ether": (1, 1), "bass": (2, 1), "violin": (2, 3)},
    2: {"keys": (1, 3), "ether": (2, 1), "bass": (2, 2), "violin": (2, 1)},
    3: {"keys": (2, 1), "ether": (2, 3), "bass": (1, 2), "violin": (2, 2)},
    4: {"keys": (2, 3), "ether": (1, 2), "bass": (2, 3), "violin": (1, 1)},
    5: {"keys": (2, 2), "ether": (2, 2), "bass": (2, 1), "violin": (1, 3)},
    6: {"keys": (1, 1), "ether": (2, 3), "bass": (2, 2), "violin": (2, 1)},
}
PART_GAIN = {"keys": 0.9, "bass": 0.8, "violin": 0.8, "ether": 0.9}


class RenderError(RuntimeError):
    """Raised when an authored document, timeline, or toolchain violates the renderer contract."""


# ---------------------------------------------------------------------------
# Markdown parsing
# ---------------------------------------------------------------------------

_LETTER_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
_LETTERS = "CDEFGAB"
_MODES = {
    "": (0, 2, 4, 5, 7, 9, 11),
    "maj": (0, 2, 4, 5, 7, 9, 11),
    "major": (0, 2, 4, 5, 7, 9, 11),
    "min": (0, 2, 3, 5, 7, 8, 10),
    "minor": (0, 2, 3, 5, 7, 8, 10),
    "dorian": (0, 2, 3, 5, 7, 9, 10),
    "lydian": (0, 2, 4, 6, 7, 9, 11),
}
# Chord qualities as semitone intervals above the root: third, fifth, seventh, then extensions.
_QUALITY = {
    "": (4, 7),
    "maj": (4, 7),
    "m": (3, 7),
    "6": (4, 7, 9),
    "m6": (3, 7, 9),
    "maj7": (4, 7, 11),
    "maj9": (4, 7, 11, 2),
    "m7": (3, 7, 10),
    "m9": (3, 7, 10, 2),
    "m7b5": (3, 6, 10),
    "7": (4, 7, 10),
    "9": (4, 7, 10, 2),
    "13": (4, 7, 10, 2, 9),
    "7alt": (4, 6, 10, 1),
}


@dataclasses.dataclass(frozen=True)
class Chord:
    """One chord symbol from a harmony table.

    Attributes:
        name: The symbol exactly as written (after `%` repeats are resolved).
        root: Root pitch class, 0 to 11.
        intervals: Semitones above the root: third, fifth, seventh, then extensions.
        bass: Lowest written pitch class (the slash note, or the root).
    """

    name: str
    root: int
    intervals: tuple[int, ...]
    bass: int

    def pcs(self) -> tuple[int, ...]:
        """Return the pitch classes of the root and every chord tone."""
        return tuple((self.root + i) % 12 for i in (0, *self.intervals))


@dataclasses.dataclass(frozen=True)
class Rhythm:
    """A core rhythm for one meter: a slot grid of `step` slots per whole note with X/x/. tokens."""

    step: int
    bass: str
    keys: str


@dataclasses.dataclass(frozen=True)
class FormRow:
    """One row of a track's Form table. `bars` is None for a timed coda with `seconds` set."""

    name: str
    bars: int | None
    seconds: float | None
    meter: str
    texture: str


@dataclasses.dataclass(frozen=True)
class Head:
    """An ABC head in eighth-note units. Each bar is a tuple of (midi or None for rest, eighths)."""

    key: str
    meter: str
    bars: tuple[tuple[tuple[int | None, int], ...], ...]


@dataclasses.dataclass(frozen=True)
class Doc:
    """Everything the renderer reads from one track document.

    Attributes:
        number: Track number on the album.
        title: Track title.
        key: Card key name, e.g. "D dorian".
        meter: Card meter, e.g. "4/4" or "12/8".
        quarter_bpm: Tempo expressed as quarter notes per minute.
        card_s: Card length in whole seconds, as printed in the track card.
        form: Form rows in performance order.
        harmony: Chord symbols per section, one per bar, with aliases resolved.
        rhythms: Core rhythm per meter string.
        heads: ABC heads keyed "A" or "B".
        takes: Band decision (round, take) per part key.
        scene: Scene identifier from the Scene block.
        label: Scene label shown by the app.
        palette: Card palette as (background, body, highlight).
    """

    number: int
    title: str
    key: str
    meter: str
    quarter_bpm: float
    card_s: int
    form: tuple[FormRow, ...]
    harmony: dict[str, tuple[str, ...]]
    rhythms: dict[str, Rhythm]
    heads: dict[str, Head]
    takes: dict[str, tuple[int, int]]
    scene: str
    label: str
    palette: tuple[str, str, str]


def _fenced_blocks(text: str, lang: str) -> list[str]:
    """Return the bodies of every fenced code block tagged with `lang`, in document order."""
    return re.findall(rf"^```{lang}\s*\n(.*?)^```", text, re.S | re.M)


def _section_text(text: str, heading: str) -> str:
    """Return the body of a `### heading` section, up to the next heading of level two or three.

    Raises:
        RenderError: The heading is absent.
    """
    match = re.search(rf"^###\s+{re.escape(heading)}\s*$", text, re.M)
    if not match:
        raise RenderError(f"missing section {heading!r}")
    rest = text[match.end() :]
    following = re.search(r"^#{2,3}\s", rest, re.M)
    return rest[: following.start()] if following else rest


def parse_key(text: str) -> tuple[int, tuple[int, ...], dict[str, int]]:
    """Parse a card or ABC key name into its tonic, scale and key-signature offsets.

    Args:
        text: Key such as "D dorian", "Bb lydian", "Cmin", "F#min" or "Ab".

    Returns:
        (tonic pitch class, seven scale pitch classes, letter -> accidental semitones).
        The signature only lists letters whose natural pitch the scale alters.

    Raises:
        RenderError: The key or mode is unsupported.
    """
    match = re.match(r"^([A-G])([#b]?)\s*(.*)$", text.strip())
    if not match:
        raise RenderError(f"unsupported key {text!r}")
    letter, accidental, mode = match.group(1), match.group(2), match.group(3).strip().lower()
    if mode not in _MODES:
        raise RenderError(f"unsupported mode {mode!r} in {text!r}")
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


_CHORD_RE = re.compile(r"^([A-G])([#b]?)(.*)$")
_BASS_RE = re.compile(r"^([A-G])([#b]?)$")


def parse_chord(symbol: str) -> Chord | None:
    """Parse one chord symbol; `N.C.` returns None.

    Raises:
        RenderError: The symbol or its quality is not in the supported table.
    """
    if symbol.upper() in ("N.C.", "NC"):
        return None
    body, slash, bass_text = symbol.partition("/")
    match = _CHORD_RE.match(body)
    if not match or match.group(3) not in _QUALITY:
        raise RenderError(f"unsupported chord symbol {symbol!r}")
    root = (_LETTER_PC[match.group(1)] + {"#": 1, "b": -1, "": 0}[match.group(2)]) % 12
    bass = root
    if slash:
        bass_match = _BASS_RE.match(bass_text)
        if not bass_match:
            raise RenderError(f"unsupported slash bass in {symbol!r}")
        bass = (
            _LETTER_PC[bass_match.group(1)] + {"#": 1, "b": -1, "": 0}[bass_match.group(2)]
        ) % 12
    return Chord(symbol, root, _QUALITY[match.group(3)], bass)


def _parse_form(text: str) -> tuple[FormRow, ...]:
    """Parse the Form table; a bars cell ending in `s` is a timed section such as the coda."""
    rows: list[FormRow] = []
    for line in _section_text(text, "Form").splitlines():
        if not line.startswith("|") or set(line) <= set("|-: "):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if cells[0] == "Section":
            continue
        name, bars, meter, texture = cells[0], cells[1], cells[2], cells[3]
        if bars.endswith("s"):
            rows.append(FormRow(name, None, float(bars[:-1]), meter, texture))
        else:
            rows.append(FormRow(name, int(bars), None, meter, texture))
    if not rows:
        raise RenderError("Form table has no rows")
    return tuple(rows)


def _parse_harmony(text: str) -> dict[str, tuple[str, ...]]:
    """Parse the `chords` block into one chord symbol per bar per section.

    Label rows start at column zero (`A1 | Dm9 | ...`); continuation rows start with `|`.
    `%` repeats the previous symbol, including across rows of the same section.
    `A2 = A1` aliases share the target's list.
    """
    rows: dict[str, list[str]] = {}
    aliases: dict[str, str] = {}
    current: str | None = None
    previous: str | None = None
    for raw in "\n".join(_fenced_blocks(text, "chords")).splitlines():
        line = raw.rstrip()
        if not line.strip():
            continue
        alias = re.match(r"^([A-Za-z]\w*)\s*=\s*([A-Za-z]\w*)\s*$", line)
        if alias:
            aliases[alias.group(1)] = alias.group(2)
            current = None
            continue
        label = re.match(r"^([A-Za-z]\w*)\s*\|", line)
        if label:
            current = label.group(1)
            rows.setdefault(current, [])
        if current is None:
            raise RenderError(f"harmony line has no section: {line!r}")
        for chunk in line.split("|")[1:]:
            token = chunk.strip()
            if not token:
                continue
            if token == "%":
                token = previous or ""
            rows[current].append(token)
            previous = token
    for alias, target in aliases.items():
        rows[alias] = list(rows[target])
    return {name: tuple(symbols) for name, symbols in rows.items()}


_RHYTHM_META = re.compile(r"meter:\s*(\d+)/(\d+)[^\n]*?step:\s*1/(\d+)")


def _parse_rhythms(text: str) -> dict[str, Rhythm]:
    """Parse every `rhythm` block; each row must have one token per slot of its meter."""
    rhythms: dict[str, Rhythm] = {}
    for block in _fenced_blocks(text, "rhythm"):
        meta = _RHYTHM_META.search(block)
        if not meta:
            raise RenderError("rhythm block without meter and step")
        numerator, denominator, step = (int(group) for group in meta.groups())
        rows: dict[str, str] = {}
        for line in block.splitlines():
            row = re.match(r"^\s*(bass|keys)\s*\|(.*)\|\s*$", line)
            if row:
                rows[row.group(1)] = "".join(row.group(2).split())
        slots = numerator * step // denominator
        if set(rows) != {"bass", "keys"} or any(len(v) != slots for v in rows.values()):
            raise RenderError(f"rhythm rows do not match {numerator}/{denominator} step 1/{step}")
        rhythms[f"{numerator}/{denominator}"] = Rhythm(step, rows["bass"], rows["keys"])
    return rhythms


_ABC_TOKEN = re.compile(r"(\^\^|\^|__|_|=)?([A-Ga-gz])([,']*)(\d*)")


def _abc_midi(letter: str, marks: str, accidental: str, signature: dict[str, int]) -> int:
    """Return an ABC note's MIDI pitch, applying its key signature unless an accidental is written.

    ABC uppercase letters sit in octave 4 (C4 = 60) and lowercase in octave 5; commas and
    apostrophes move by octaves.
    """
    midi = _LETTER_PC[letter.upper()] + (60 if letter.isupper() else 72)
    midi += 12 * (marks.count("'") - marks.count(","))
    if accidental:
        midi += {"^": 1, "^^": 2, "_": -1, "__": -2, "=": 0}[accidental]
    else:
        midi += signature.get(letter.upper(), 0)
    return midi


def _parse_head(block: str) -> tuple[str, Head]:
    """Parse one ABC head with `L:1/8`; every bar must sum to its meter's eighths.

    Returns:
        ("A" or "B" from the T: field, parsed head).
    """
    fields: dict[str, str] = {}
    body: list[str] = []
    for raw in block.splitlines():
        line = raw.strip()
        if not line or line.startswith("%"):
            continue
        field = re.match(r"^([A-Z]):\s*(.*)$", line)
        if field and not body:
            fields[field.group(1)] = field.group(2).strip()
            continue
        body.append(line)
    if fields.get("L") != "1/8":
        raise RenderError("ABC head must use L:1/8")
    head_id = fields["T"].split()[-1]
    key, meter = fields["K"], fields["M"]
    signature = parse_key(key)[2]
    numerator, denominator = (int(part) for part in meter.split("/"))
    bar_eighths = numerator * 8 // denominator
    text = " ".join(body).replace("|]", "|")
    bars: list[tuple[tuple[int | None, int], ...]] = []
    for chunk in text.split("|"):
        if not chunk.strip():
            continue
        notes: list[tuple[int | None, int]] = []
        for token in _ABC_TOKEN.finditer(chunk):
            accidental, letter, marks, length = token.groups()
            count = int(length) if length else 1
            if letter.lower() == "z":
                notes.append((None, count))
            else:
                notes.append((_abc_midi(letter, marks, accidental or "", signature), count))
        if sum(count for _, count in notes) != bar_eighths:
            raise RenderError(f"ABC head {head_id} bar does not fill {meter}: {chunk.strip()!r}")
        bars.append(tuple(notes))
    return head_id, Head(key, meter, tuple(bars))


def _parse_takes(text: str) -> dict[str, tuple[int, int]]:
    """Parse the Band decision lines into part -> (round, take)."""
    takes: dict[str, tuple[int, int]] = {}
    for match in re.finditer(
        r"^- .*?—\s*(.+?):\s*Round (\d), Take (\d)", _section_text(text, "Band decision"), re.M
    ):
        part = PART_FROM_CARD.get(match.group(1).strip())
        if part is None:
            raise RenderError(f"unknown instrument in Band decision: {match.group(1)!r}")
        takes[part] = (int(match.group(2)), int(match.group(3)))
    return takes


def load_doc(path: Path) -> Doc:
    """Read one authored track document into a `Doc`.

    Args:
        path: Markdown file under `albums/.../tracks/`.

    Returns:
        Parsed card, form, harmony, rhythms, heads, band decision and scene metadata.

    Raises:
        RenderError: The document is missing a required field or disagrees with SELECTED_TAKES.
    """
    text = path.read_text(encoding="utf-8")
    number = int(re.search(r"^number = (\d+)", text, re.M).group(1))
    title = re.search(r'^title = "(.+)"', text, re.M).group(1)
    key = re.search(r'^key = "(.+)"', text, re.M).group(1)
    meter = re.search(r'^meter = "(.+)"', text, re.M).group(1)
    tempo = re.search(r'^tempo = "(\d+)/(\d+)=(\d+)"', text, re.M)
    if not tempo:
        raise RenderError(f"{path.name}: unreadable tempo")
    note_value = int(tempo.group(1)) / int(tempo.group(2))
    quarter_bpm = float(tempo.group(3)) * note_value / 0.25
    length = re.search(r'^length = "(\d+):(\d+)"', text, re.M)
    card_s = int(length.group(1)) * 60 + int(length.group(2))
    rhythms = _parse_rhythms(text)
    heads: dict[str, Head] = {}
    for block in _fenced_blocks(text, "abc"):
        head_id, head = _parse_head(block)
        heads[head_id] = head
    takes = _parse_takes(text)
    if takes != SELECTED_TAKES[number]:
        raise RenderError(f"track {number}: Band decision {takes} differs from SELECTED_TAKES")
    scene_text = _section_text(text, "Scene")
    scene = re.search(r"\*\*Scene:\*\*\s*(\S+)", scene_text).group(1)
    label = re.search(r"\*\*Label:\*\*\s*(.+)", scene_text).group(1).strip()
    palette = re.findall(
        r"#[0-9a-fA-F]{6}", re.search(r"\*\*Palette:\*\*(.+)", scene_text).group(1)
    )
    if len(palette) != 3:
        raise RenderError(f"track {number}: palette needs three colors")
    return Doc(
        number=number,
        title=title,
        key=key,
        meter=meter,
        quarter_bpm=quarter_bpm,
        card_s=card_s,
        form=_parse_form(text),
        harmony=_parse_harmony(text),
        rhythms=rhythms,
        heads=heads,
        takes=takes,
        scene=scene,
        label=label,
        palette=(palette[0], palette[1], palette[2]),
    )


# ---------------------------------------------------------------------------
# Timeline
# ---------------------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Bar:
    """One bar on the track timeline.

    Attributes:
        index: Global bar number from zero.
        section: Form section name, e.g. "A1" or "Open".
        local: Bar number inside its section, from zero.
        meter: Bar meter, e.g. "7/8".
        eighths: Eighth notes in the bar (8 for 4/4, 7 for 7/8, 12 for 12/8).
        start: Bar start in movement-local seconds.
        unit: Seconds per eighth note, 30 / quarter_bpm.
        chord: Parsed chord, or None for N.C. bars.
    """

    index: int
    section: str
    local: int
    meter: str
    eighths: int
    start: float
    unit: float
    chord: Chord | None

    @property
    def dur(self) -> float:
        """Bar length in seconds."""
        return self.eighths * self.unit

    @property
    def end(self) -> float:
        """Bar end in movement-local seconds."""
        return self.start + self.dur

    def slot_time(self, step: int, slot: int) -> float:
        """Return the start time of rhythm slot `slot` on a grid of `step` slots per whole note.

        Args:
            step: Slot grid denominator (8 for eighths, 16 for sixteenths).
            slot: Zero-based slot inside the bar.
        """
        return self.start + slot * self.unit * 8 / step


@dataclasses.dataclass(frozen=True)
class Span:
    """A form section in movement-local seconds, as the app's score records describe it."""

    name: str
    start: float
    end: float
    mode: str
    intensity: float


@dataclasses.dataclass
class Timeline:
    """Bars and spans for one track, plus the metered length before any padding.

    Attributes:
        bars: Every metered bar in order.
        spans: Sections in order, including the timed coda when present.
        metered_s: End of the last metered bar, before padding to the card length.
        card_s: Card length in seconds; events never extend past it.
    """

    bars: list[Bar]
    spans: list[Span]
    metered_s: float
    card_s: int

    def sec(self, name: str) -> list[Bar]:
        """Return the bars of one section by name.

        Raises:
            RenderError: No bar belongs to that section, so a misspelled name fails here
                instead of silently producing an empty realization.
        """
        bars = [bar for bar in self.bars if bar.section == name]
        if not bars:
            raise RenderError(f"no bars in section {name!r}")
        return bars

    def span(self, name: str) -> Span:
        """Return one section's span by name.

        Raises:
            RenderError: No section has that name.
        """
        for span in self.spans:
            if span.name == name:
                return span
        raise RenderError(f"no section {name!r}")


def _mode(name: str) -> str:
    """Map a section name to the mode label the app's score records use."""
    fixed = {
        "Intro": "intro",
        "Open": "open",
        "Break": "break",
        "Hush": "hush",
        "Out": "release",
        "Coda": "coda",
    }
    if name in fixed:
        return fixed[name]
    if name.startswith("A"):
        return "head"
    if name.startswith("B"):
        return "bridge"
    raise RenderError(f"unknown section {name!r}")


def _intensity(texture: str) -> float:
    """Average the first and last Form dynamics; use 0.5 when the texture has none."""
    marks = re.findall(r"\b(pp|mp|mf|p|f)\b", texture)
    if not marks:
        return 0.5
    return (DYNAMIC_INTENSITY[marks[0]] + DYNAMIC_INTENSITY[marks[-1]]) / 2


def build_timeline(doc: Doc) -> Timeline:
    """Lay out every metered bar from the Form table at the card's quarter-note tempo.

    The timed coda, if any, is placed so it ends exactly at the card length; the metered
    sections must end within one second before it, and that gap is silence.

    Raises:
        RenderError: A harmony list does not match its bar count, or the metered length
            does not fit the card.
    """
    unit = 30.0 / doc.quarter_bpm
    bars: list[Bar] = []
    spans: list[Span] = []
    clock = 0.0
    index = 0
    coda: Span | None = None
    for row in doc.form:
        if row.bars is None:
            coda = Span(
                row.name,
                doc.card_s - (row.seconds or 0.0),
                float(doc.card_s),
                _mode(row.name),
                _intensity(row.texture),
            )
            continue
        symbols = doc.harmony.get(row.name)
        if symbols is None or len(symbols) != row.bars:
            raise RenderError(
                f"track {doc.number}: harmony for {row.name} does not match {row.bars} bars"
            )
        numerator, denominator = (int(part) for part in row.meter.split("/"))
        eighths = numerator * 8 // denominator
        span_start = clock
        for local, symbol in enumerate(symbols):
            bars.append(
                Bar(index, row.name, local, row.meter, eighths, clock, unit, parse_chord(symbol))
            )
            clock += eighths * unit
            index += 1
        spans.append(Span(row.name, span_start, clock, _mode(row.name), _intensity(row.texture)))
    if coda is not None:
        if not -1e-6 <= coda.start - clock < 1.0:
            raise RenderError(
                f"track {doc.number}: metered {clock:.3f}s does not fit before "
                f"the coda at {coda.start:.3f}s"
            )
        spans.append(coda)
    elif not -1e-6 <= doc.card_s - clock < 1.0:
        raise RenderError(
            f"track {doc.number}: metered {clock:.3f}s does not round up to the {doc.card_s}s card"
        )
    # Each section runs to the next section's start and the last to the card end, so the
    # silence before a coda or the card end belongs to the section before it.
    ends = [span.start for span in spans[1:]] + [float(doc.card_s)]
    spans = [dataclasses.replace(span, end=end) for span, end in zip(spans, ends, strict=True)]
    return Timeline(bars, spans, clock, doc.card_s)


# ---------------------------------------------------------------------------
# Voicing helpers
# ---------------------------------------------------------------------------


def _stack(pcs: list[int], lo: int, hi: int) -> list[int]:
    """Voice pitch classes upward from `lo`, each note the next octave above the one before.

    The stack folds down an octave while its top exceeds `hi` and the bottom stays at or above `lo`.
    """
    notes: list[int] = []
    for pc in pcs:
        midi = lo + (pc - lo) % 12
        while notes and midi <= notes[-1]:
            midi += 12
        notes.append(midi)
    while notes and notes[-1] > hi and notes[0] - 12 >= lo:
        notes = [note - 12 for note in notes]
    return notes


def _near(pc: int, lo: int, hi: int) -> int:
    """Return the MIDI pitch with class `pc` closest to the middle of [lo, hi].

    Falls back to a window one octave wider when the range holds no such pitch.
    """
    candidates = [m for m in range(lo, hi + 1) if m % 12 == pc] or [
        m for m in range(lo - 12, hi + 13) if m % 12 == pc
    ]
    center = (lo + hi) / 2
    return min(candidates, key=lambda m: (abs(m - center), m))


def _comp_pcs(chord: Chord, style: str) -> list[int]:
    """Return chord tones for a comping style: rootless (third to ninth/thirteenth) or shell."""
    if style == "rootless":
        picks = chord.intervals[:4]
    elif style == "shell":
        picks = chord.intervals[:3]
    else:
        raise RenderError(f"unknown comping style {style!r}")
    return [(chord.root + i) % 12 for i in picks]


def _guide_pc(chord: Chord, alternate: int) -> int:
    """Return a chord's third or, for odd alternates, its seventh; fall back to the third."""
    picks = (
        chord.intervals[2]
        if alternate % 2 == 1 and len(chord.intervals) > 2
        else chord.intervals[0]
    )
    return (chord.root + picks) % 12


def _hits(pattern: str) -> list[tuple[int, bool]]:
    """Return (slot, accented) for every X or x in a rhythm row."""
    return [(slot, token == "X") for slot, token in enumerate(pattern) if token in "Xx"]


def _changed(timeline: Timeline, bar: Bar) -> bool:
    """Return True when a bar begins a new chord, including the track's first bar."""
    if bar.chord is None:
        return False
    if bar.index == 0:
        return True
    previous = timeline.bars[bar.index - 1].chord
    return previous is None or previous.name != bar.chord.name


# ---------------------------------------------------------------------------
# Events
# ---------------------------------------------------------------------------


@dataclasses.dataclass
class Ev:
    """One realized note. Fields match the archive's event schema.

    `kind` picks the synthesis timbre: tine (keys), pluck (bass), bow (violin), theremin,
    glide-up or glide-down (theremin with a pitch slide), blip (price-gun click).
    `voice` is the score voice the room painters read: head, feature, phrase, side-slip, blip.
    """

    part: str
    kind: str
    time: float
    duration: float
    midi: float
    velocity: float
    pan: float
    voice: str


class Score:
    """Accumulates one track's note events against its timeline and document.

    Realization methods here are shared by every track; the per-track functions decide
    which bars and voices each one touches.
    """

    def __init__(self, doc: Doc, timeline: Timeline):
        self.doc = doc
        self.tl = timeline
        self.section_marks = {row.name: row.texture for row in doc.form}
        self.events: list[Ev] = []
        self.rng = random.Random(f"{ALBUM_ID}:{doc.number}")
        self.scale = parse_key(doc.key)[1]

    def sec(self, name: str) -> list[Bar]:
        """Return the bars of one section."""
        return self.tl.sec(name)

    def span(self, name: str) -> Span:
        """Return one section's span."""
        return self.tl.span(name)

    def section_gain_db(self, time: float) -> float:
        """Return the authored section gain in dB at movement-local time `time`.

        Within a section the level runs linearly from the gain of its first dynamic mark at the
        section's start to the gain of its last mark at its end. A section with one mark, or none,
        is flat; time outside every section has no gain.

        Args:
            time: Movement-local seconds.

        Returns:
            Gain in dB from SECTION_GAIN_DB.
        """
        span = next((s for s in self.tl.spans if s.start <= time < s.end), None)
        if span is None:
            return 0.0
        marks = DYNAMIC_MARK_RE.findall(self.section_marks.get(span.name, ""))
        if not marks:
            return 0.0
        first, last = SECTION_GAIN_DB[marks[0]], SECTION_GAIN_DB[marks[-1]]
        if len(marks) == 1 or span.end <= span.start:
            return first
        x = min(1.0, max(0.0, (time - span.start) / (span.end - span.start)))
        return first + (last - first) * x

    def add(
        self,
        part: str,
        kind: str,
        time: float,
        duration: float,
        midi: float,
        velocity: float,
        pan: float = 0.0,
        voice: str = "",
    ) -> None:
        """Append an event, clipped to the card length and scaled by onset section gain.

        Args:
            part: keys, bass, violin or ether.
            kind: Synthesis timbre; see `Ev`.
            time: Onset in movement-local seconds.
            duration: Seconds; clipped so the note ends at or before the card.
            midi: Pitch; fractional values are kept for glides.
            velocity: Authored 0..1 note level; humanized after the complete score is assembled.
            pan: -1 (left) to 1 (right).
            voice: Score voice name, or "" for accompaniment.
        """
        if time < 0 or time >= self.tl.card_s:
            return
        end = min(time + duration, float(self.tl.card_s))
        if end <= time:
            return
        level = velocity * 10 ** (self.section_gain_db(time) / 20)
        self.events.append(
            Ev(
                part,
                kind,
                round(time, 6),
                round(end - time, 6),
                float(midi),
                min(1.0, max(0.01, level)),
                float(pan),
                voice,
            )
        )

    def overlaps(self, part: str, t0: float, t1: float) -> bool:
        """Return True when any event of `part` sounds within [t0, t1)."""
        return any(e.part == part and e.time < t1 and e.time + e.duration > t0 for e in self.events)

    def sounding(self, part: str, t: float) -> bool:
        """Return True when any event of `part` sounds at time t."""
        return any(e.part == part and e.time <= t < e.time + e.duration for e in self.events)

    def busy_end(self, part: str, t: float) -> float | None:
        """Return the latest end of `part` events sounding at t, or None when nothing sounds."""
        ends = [
            e.time + e.duration
            for e in self.events
            if e.part == part and e.time <= t < e.time + e.duration
        ]
        return max(ends) if ends else None

    def keys_hits(
        self,
        bar: Bar,
        *,
        lo: int,
        hi: int,
        style: str,
        vel: float,
        gate: float = 2.0,
        skip: tuple[int, ...] = (),
        first_only: bool = False,
        when=None,
        voice: str = "",
        pan: float = -0.25,
    ) -> None:
        """Comp the bar's chord on the keys core rhythm.

        Args:
            bar: Bar to comp; N.C. bars play nothing.
            lo: Lowest voicing pitch.
            hi: Highest voicing pitch.
            style: "rootless" or "shell".
            vel: Base velocity; accented hits play 12% louder.
            gate: Note length in rhythm slots.
            skip: Slot numbers to leave out.
            first_only: Play only the bar's first hit.
            when: Optional predicate on onset time; hits where it returns False are dropped.
            voice: Score voice name.
            pan: Stereo position.
        """
        if bar.chord is None:
            return
        rhythm = self.doc.rhythms[bar.meter]
        hits = [h for h in _hits(rhythm.keys) if h[0] not in skip]
        if first_only:
            hits = hits[:1]
        notes = _stack(_comp_pcs(bar.chord, style), lo, hi)
        slot_s = bar.unit * 8 / rhythm.step
        for slot, accent in hits:
            time = bar.slot_time(rhythm.step, slot)
            if when is not None and not when(time):
                continue
            level = vel * (1.12 if accent else 1.0)
            for midi in notes:
                self.add("keys", "tine", time, gate * slot_s, midi, level, pan, voice)

    def bass_hits(
        self,
        bar: Bar,
        *,
        lo: int,
        hi: int,
        vel: float,
        gate: float = 1.0,
        accent_gate: float | None = None,
        skip: tuple[int, ...] = (),
        first_only: bool = False,
        octave: int = 0,
        lag: float = 0.0,
        voice: str = "",
    ) -> None:
        """Play the bar's slash-bass root on the bass core rhythm.

        Args:
            bar: Bar to play; N.C. bars play nothing.
            lo: Lowest root pitch.
            hi: Highest root pitch.
            vel: Base velocity; accented hits play 15% louder.
            gate: Note length in rhythm slots.
            accent_gate: Length for accented hits; defaults to `gate`.
            skip: Slot numbers to leave out.
            first_only: Play only the bar's first hit.
            octave: Shift the root by this many octaves (answers sit an octave up).
            lag: Seconds the notes sit behind the grid ("just behind the keys").
            voice: Score voice name.
        """
        if bar.chord is None:
            return
        rhythm = self.doc.rhythms[bar.meter]
        hits = [h for h in _hits(rhythm.bass) if h[0] not in skip]
        if first_only:
            hits = hits[:1]
        midi = _near(bar.chord.bass, lo, hi) + 12 * octave
        slot_s = bar.unit * 8 / rhythm.step
        for slot, accent in hits:
            length = accent_gate if (accent and accent_gate is not None) else gate
            self.add(
                "bass",
                "pluck",
                bar.slot_time(rhythm.step, slot) + lag,
                length * slot_s,
                midi,
                vel * (1.15 if accent else 1.0),
                -0.02,
                voice,
            )

    def stab(
        self,
        time: float,
        duration: float,
        chord: Chord | None,
        *,
        lo: int,
        hi: int,
        vel: float,
        style: str = "rootless",
        voice: str = "",
        pan: float = -0.25,
    ) -> None:
        """Play one chord voicing at a given time, as a block on the keys."""
        if chord is None:
            return
        for midi in _stack(_comp_pcs(chord, style), lo, hi):
            self.add("keys", "tine", time, duration, midi, vel, pan, voice)

    def head(
        self,
        bars: list[Bar],
        head: Head,
        *,
        start: int,
        vel: float,
        gate: float = 1.0,
        transpose: int = 0,
        part: str = "keys",
        kind: str = "tine",
        voice: str = "head",
        pan: float = -0.2,
    ) -> None:
        """Play one statement of an ABC head starting at bar `start` of the section.

        Raises:
            RenderError: The head runs past the section or does not fill the bar it lands on.
        """
        for offset, head_bar in enumerate(head.bars):
            if start + offset >= len(bars):
                raise RenderError("head statement runs past its section")
            bar = bars[start + offset]
            cursor = 0
            for midi, count in head_bar:
                if midi is not None:
                    self.add(
                        part,
                        kind,
                        bar.start + cursor * bar.unit,
                        count * bar.unit * gate,
                        midi + transpose,
                        vel,
                        pan,
                        voice,
                    )
                cursor += count
            if cursor != bar.eighths:
                raise RenderError("head bar does not fill the section's bar")

    def line(
        self,
        bars: list[Bar],
        *,
        lo: int,
        hi: int,
        dens: float,
        pool: tuple[int, ...],
        vel: float,
        part: str = "violin",
        kind: str = "bow",
        voice: str = "feature",
        pan: float = 0.35,
        contour: int = 0,
        gate: float = 0.92,
    ) -> None:
        """Improvise a seeded melodic line over the bars, using chord tones and the key's scale.

        Each eighth starts a note with probability `dens`; durations come from `pool` in
        eighths. Chord tones weigh more on strong beats, steps are preferred to leaps, and
        `contour` (+1 rising, -1 descending) discourages motion against the direction.
        """
        previous: int | None = None
        for bar in bars:
            tones = set(bar.chord.pcs()) if bar.chord else set()
            cursor = 0
            while cursor < bar.eighths:
                if self.rng.random() >= dens:
                    cursor += 1
                    continue
                count = min(self.rng.choice(pool), bar.eighths - cursor)
                candidates = [
                    m for m in range(lo, hi + 1) if m % 12 in self.scale or m % 12 in tones
                ]
                weights = []
                for midi in candidates:
                    weight = 1.0
                    if midi % 12 in tones:
                        weight = 3.0 if cursor == 0 else 2.0
                    if previous is not None:
                        weight *= math.exp(-abs(midi - previous) / 3.0)
                        if contour > 0 and midi < previous:
                            weight *= 0.35
                        if contour < 0 and midi > previous:
                            weight *= 0.35
                    weights.append(weight)
                midi = self.rng.choices(candidates, weights)[0]
                self.add(
                    part,
                    kind,
                    bar.start + cursor * bar.unit,
                    count * bar.unit * gate,
                    midi,
                    vel,
                    pan,
                    voice,
                )
                previous = midi
                cursor += count

    def guide_tones(
        self,
        bars: list[Bar],
        *,
        lo: int,
        hi: int,
        every: int,
        vel: float,
        gate: float = 0.95,
        voice: str = "phrase",
    ) -> None:
        """Hold one chord tone per `every` bars, alternating third and seventh, as a bowed line."""
        for group_index, first in enumerate(range(0, len(bars), every)):
            group = bars[first : first + every]
            if group[0].chord is None:
                continue
            midi = _near(_guide_pc(group[0].chord, group_index), lo, hi)
            duration = sum(bar.dur for bar in group) * gate
            self.add("violin", "bow", group[0].start, duration, midi, vel, 0.35, voice)


# ---------------------------------------------------------------------------
# Track realizations. Each function names the selected take it realizes.
# ---------------------------------------------------------------------------


def _track_1(s: Score) -> None:
    """A Little More Gravity (D dorian, 4/4, q=120).

    Keys: Round 2 Take 2, head clipped in the middle register, accompaniment with every
    fourth bar empty, answers only in the violin's rests during Open.
    Electronics: Round 1 Take 1, one middle-register reply after each head and three
    isolated descending glides in Open.
    Bass: Round 2 Take 1, short low roots with upper-octave pickups delayed past the violin
    release and omitted in Open bars 9-16.
    Violin: Round 2 Take 3, bridges in the middle register at mp, Open sentences separated
    by four-bar rests, the last one late.
    """
    head = s.doc.heads["A"]
    open_ = s.sec("Open")
    for name in ("B1", "B2"):
        s.line(
            s.sec(name),
            lo=58,
            hi=72,
            dens=0.3,
            pool=(3, 4, 6),
            vel=DYNAMICS["mp"],
            voice="phrase",
            gate=0.95,
        )
    for first, last in ((0, 4), (8, 12), (19, 23)):
        s.line(open_[first:last], lo=62, hi=79, dens=0.55, pool=(1, 2, 3), vel=0.55)

    head_vel = {"A1": DYNAMICS["mf"], "A2": DYNAMICS["mf"], "A3": 0.72}
    for name, vel in head_vel.items():
        bars = s.sec(name)
        s.head(
            bars, head, start=0, vel=vel, gate=0.5, part="keys", kind="tine", voice="head", pan=-0.2
        )
        s.head(
            bars, head, start=8, vel=vel, gate=0.5, part="keys", kind="tine", voice="head", pan=-0.2
        )

    keys_vel = {"Intro": 0.36, "A1": 0.42, "B1": 0.36, "A2": 0.42, "B2": 0.36, "A3": 0.5}
    for bar in s.tl.bars:
        comp = bar.index % 4 != 3
        if bar.section == "Out":
            if bar.local < 8:
                if comp:
                    s.keys_hits(bar, lo=50, hi=64, style="rootless", vel=DYNAMICS["mp"] * 0.9)
            else:
                s.keys_hits(bar, lo=50, hi=64, style="rootless", vel=DYNAMICS["p"], first_only=True)
            continue
        if bar.section == "Open":
            if comp and not s.overlaps("violin", bar.start, bar.end):
                s.keys_hits(bar, lo=50, hi=64, style="rootless", vel=DYNAMICS["mp"])
            continue
        if comp:
            s.keys_hits(bar, lo=50, hi=64, style="rootless", vel=keys_vel[bar.section])
    last = s.sec("Out")[14]
    s.stab(last.start, 2 * last.dur, last.chord, lo=50, hi=64, vel=0.25)

    for name in ("A1", "A2", "A3"):
        bars = s.sec(name)
        s.add(
            "ether",
            "theremin",
            bars[8].start,
            1.5 * bars[8].dur,
            74,
            DYNAMICS["p"],
            -0.45,
            "phrase",
        )
        s.add(
            "ether",
            "theremin",
            s.span(name).end,
            1.5 * bars[-1].dur,
            69,
            DYNAMICS["p"],
            -0.45,
            "phrase",
        )
    for local in (2, 10, 18):
        bar = open_[local]
        s.add("ether", "glide-down", bar.start, bar.dur, 74, 0.35, -0.45, "side-slip")

    bass_vel = {"Intro": 0.4, "A1": 0.5, "B1": 0.42, "A2": 0.5, "Open": 0.46, "B2": 0.42, "A3": 0.7}
    for bar in s.tl.bars:
        if bar.section == "Out":
            s.bass_hits(bar, lo=36, hi=47, vel=0.42 - 0.17 * bar.local / 15, gate=0.6)
            continue
        s.bass_hits(bar, lo=36, hi=47, vel=bass_vel[bar.section], gate=0.6)
        following = s.tl.bars[bar.index + 1] if bar.index + 1 < len(s.tl.bars) else None
        if (
            following is None
            or following.chord is None
            or bar.chord is None
            or following.chord.root == bar.chord.root
        ):
            continue
        if bar.section == "Open" and 8 <= bar.local <= 15:
            continue
        time = bar.start + 7 * bar.unit
        release = s.busy_end("violin", time)
        if release is not None:
            if release >= bar.end - 0.05:
                continue
            time = release
        s.add("bass", "pluck", time, 0.6 * bar.unit, _near(bar.chord.root, 36, 47) + 12, 0.6, -0.02)


def _track_2(s: Score) -> None:
    """Leave Room for the Moon (F major, 4/4, q=112).

    Keys: Round 1 Take 3, soft low rootless offbeats with no head; the violin's Open
    statements leave the keys silent.
    Electronics: Round 2 Take 1, one soft upper-middle glide at the end of each bridge.
    Bass: Round 2 Take 2, short low roots just behind the keys; in Open the bass answers
    an octave up only after the violin releases.
    Violin: Round 2 Take 1, the head in the middle register with releases a little early,
    sustained bridge tones, alternating four-bar Open statements and silences, and a
    release that thins from mp to p.
    """
    head = s.doc.heads["A"]
    open_ = s.sec("Open")
    out = s.sec("Out")
    for name, vel in (("A1", DYNAMICS["mp"]), ("A2", DYNAMICS["mp"]), ("A3", DYNAMICS["mf"])):
        bars = s.sec(name)
        s.head(
            bars,
            head,
            start=0,
            vel=vel,
            gate=0.85,
            part="violin",
            kind="bow",
            voice="head",
            pan=0.35,
        )
        s.head(
            bars,
            head,
            start=8,
            vel=vel,
            gate=0.85,
            part="violin",
            kind="bow",
            voice="head",
            pan=0.35,
        )
    s.guide_tones(s.sec("B1"), lo=67, hi=79, every=2, vel=0.5)
    s.guide_tones(s.sec("B2"), lo=64, hi=76, every=2, vel=0.46)
    for first, last in ((0, 4), (8, 12)):
        s.line(open_[first:last], lo=67, hi=84, dens=0.6, pool=(2, 3, 4), vel=0.55)
    s.guide_tones(out[:8], lo=62, hi=74, every=2, vel=0.36)
    s.guide_tones(out[8:], lo=62, hi=74, every=4, vel=0.24)

    key_vel = {
        "Intro": 0.28,
        "A1": 0.34,
        "B1": 0.36,
        "A2": 0.34,
        "Open": 0.34,
        "B2": 0.36,
        "A3": 0.36,
    }
    for bar in s.tl.bars:
        if bar.section == "Out":
            s.keys_hits(
                bar, lo=46, hi=58, style="rootless", vel=0.3 - 0.08 * bar.local / 15, gate=1.0
            )
            continue
        if bar.section == "Open" and s.overlaps("violin", bar.start, bar.end):
            continue
        s.keys_hits(bar, lo=46, hi=58, style="rootless", vel=key_vel[bar.section], gate=1.0)

    for bar in s.tl.bars:
        if bar.section == "Open" and s.overlaps("violin", bar.start, bar.end):
            continue
        vel = 0.3 - 0.1 * bar.local / 15 if bar.section == "Out" else 0.42
        octave = 1 if bar.section == "Open" else 0
        s.bass_hits(bar, lo=36, hi=48, vel=vel, gate=0.6, lag=0.03, octave=octave)

    for name in ("B1", "B2"):
        pair = s.sec(name)[-2:]
        s.add(
            "ether",
            "glide-up",
            pair[0].start,
            pair[0].dur + pair[1].dur,
            74,
            DYNAMICS["p"],
            -0.4,
            "side-slip",
        )


def _track_3(s: Score) -> None:
    """The Floor Has Other Plans (C minor, 4/4 on a sixteenth grid, q=108).

    Keys: Round 2 Take 1, low-middle shells after bass phrases during Open 1-16, silence in
    Open 17-24 and Break bars 3-4.
    Electronics: Round 2 Take 3, one dry low blip at p at each eight-bar sentence start, none
    inside Open's feature or in Break bars 3-4.
    Bass: Round 1 Take 2, the head an octave down once per A, then a low groove;
    an improvised feature over Open 1-16, silence in Open 17-24 and Break bars 3-4.
    Violin: Round 2 Take 2, low answers at mp, then one rising sentence in Open 17-24;
    silent in Break bars 3-4.
    """
    head = s.doc.heads["A"]
    open_ = s.sec("Open")
    for name, vel in (("A1", DYNAMICS["mf"]), ("A2", DYNAMICS["f"])):
        s.head(
            s.sec(name),
            head,
            start=0,
            transpose=-12,
            vel=vel * 0.9,
            gate=0.8,
            part="bass",
            kind="pluck",
            voice="head",
            pan=-0.02,
        )
    for name in ("A1", "A2"):
        bars = s.sec(name)
        for first, last in ((4, 6), (12, 14)):
            s.line(
                bars[first:last],
                lo=55,
                hi=64,
                dens=0.4,
                pool=(2, 3, 4),
                vel=DYNAMICS["mp"],
                voice="phrase",
            )
    for name in ("B1", "B2"):
        bars = s.sec(name)
        for first, last in ((4, 6), (12, 14)):
            s.line(
                bars[first:last],
                lo=55,
                hi=64,
                dens=0.3,
                pool=(4, 6),
                vel=DYNAMICS["mp"],
                voice="phrase",
            )
    s.line(open_[16:24], lo=66, hi=81, dens=0.55, pool=(2, 3), vel=0.6, voice="feature", contour=1)
    s.line(
        open_[0:16],
        lo=40,
        hi=55,
        dens=0.5,
        pool=(1, 2),
        vel=0.6,
        part="bass",
        kind="pluck",
        voice="phrase",
        pan=-0.02,
    )

    for bar in s.tl.bars:
        section = bar.section
        if section == "Open":
            if bar.local < 16:
                s.keys_hits(
                    bar,
                    lo=48,
                    hi=60,
                    style="shell",
                    vel=0.42,
                    gate=2,
                    when=lambda t: not s.sounding("bass", t),
                )
            continue
        if section == "Break":
            if bar.local in (2, 3):
                continue
            s.keys_hits(bar, lo=48, hi=60, style="shell", vel=0.34, gate=2)
            s.bass_hits(bar, lo=36, hi=47, vel=0.36, gate=6)
            continue
        if section == "Out":
            if bar.local < 8:
                s.keys_hits(bar, lo=48, hi=60, style="shell", vel=0.36, gate=2)
                s.bass_hits(bar, lo=36, hi=47, vel=0.5 - 0.08 * bar.local / 7, gate=1.0)
            else:
                s.keys_hits(bar, lo=48, hi=60, style="shell", vel=0.26, gate=2, first_only=True)
                s.bass_hits(bar, lo=36, hi=47, vel=0.3, gate=1.0, first_only=True)
            continue
        keys_vel = {"Intro": 0.38, "A1": 0.42, "B1": 0.38, "A2": 0.42, "B2": 0.38}[section]
        gate = 6 if section.startswith("B") else 2
        s.keys_hits(bar, lo=48, hi=60, style="shell", vel=keys_vel, gate=gate)
        if section == "Intro":
            s.bass_hits(bar, lo=36, hi=47, vel=0.4, gate=1.0)
        elif section.startswith("A") and bar.local >= 8:
            s.bass_hits(bar, lo=36, hi=47, vel=0.55 if section == "A1" else 0.62, gate=1.0)
        elif section.startswith("B"):
            s.bass_hits(bar, lo=36, hi=47, vel=0.42, gate=6)

    for bar in s.tl.bars:
        if bar.index == 0 or bar.index % 8:
            continue
        if (bar.section == "Open" and bar.local >= 16) or (
            bar.section == "Break" and bar.local in (2, 3)
        ):
            continue
        s.add(
            "ether",
            "blip",
            bar.start,
            0.12,
            s.rng.choice((36, 38, 40, 41, 43)),
            DYNAMICS["p"],
            round(s.rng.uniform(-0.4, 0.4), 3),
            "blip",
        )


def _track_4(s: Score) -> None:
    """One Step Outside (Bb lydian, 4/4 with 7/8 B sections, q=124).

    Keys: Round 2 Take 3, the A head in the middle register at mf, a three-note rise in
    Open 1-16, silence in Open 17-24, and sparse answers in the violin's rests in Open 25-40.
    Electronics: Round 1 Take 2, a soft upper-middle reply after each A, and two short
    separated phrases in Open bars 18-22.
    Bass: Round 2 Take 3, low short roots that follow the 4/4 and 2+2+3 cores; slot 7 of
    Open bars 16 and 24 is empty.
    Violin: Round 1 Take 1, Head B at mp with long bows in each B,
    silence in A, and three separated weighted sentences in Open 25-40.
    """
    head_a = s.doc.heads["A"]
    head_b = s.doc.heads["B"]
    open_ = s.sec("Open")
    for name, vel in (("A1", 0.6), ("A2", 0.6), ("A3", 0.7)):
        bars = s.sec(name)
        s.head(
            bars,
            head_a,
            start=0,
            vel=vel,
            gate=0.8,
            part="keys",
            kind="tine",
            voice="head",
            pan=-0.2,
        )
        s.head(
            bars,
            head_a,
            start=8,
            vel=vel,
            gate=0.8,
            part="keys",
            kind="tine",
            voice="head",
            pan=-0.2,
        )
    for name in ("B1", "B2"):
        s.head(
            s.sec(name),
            head_b,
            start=0,
            vel=DYNAMICS["mp"],
            gate=1.0,
            part="violin",
            kind="bow",
            voice="head",
            pan=0.35,
        )
    for first, last in ((24, 28), (29, 32), (35, 39)):
        s.line(open_[first:last], lo=62, hi=79, dens=0.6, pool=(2, 3, 4), vel=0.6, gate=1.0)

    for name in ("A1", "A2", "A3"):
        bars = s.sec(name)
        s.add("ether", "theremin", s.span(name).end, 1.5 * bars[-1].dur, 76, 0.3, -0.45, "phrase")
    for first, pitches in ((17, (76, 72)), (20, (79, 74))):
        for offset, midi in enumerate(pitches):
            bar = open_[first + offset]
            s.add("ether", "theremin", bar.start, bar.dur, midi, 0.32, -0.45, "feature")

    for bar in s.tl.bars:
        section = bar.section
        if section == "Intro":
            s.keys_hits(bar, lo=52, hi=66, style="rootless", vel=0.38)
        elif section in ("B1", "B2"):
            s.keys_hits(bar, lo=52, hi=66, style="rootless", vel=0.42)
        elif section == "Open":
            if bar.local < 16 and bar.chord is not None:
                figure = _stack(_comp_pcs(bar.chord, "rootless")[:3], 60, 72)
                for start in (0, 4):
                    for k, midi in enumerate(figure):
                        s.add(
                            "keys",
                            "tine",
                            bar.start + (start + k) * bar.unit,
                            0.9 * bar.unit,
                            midi,
                            0.55,
                            -0.25,
                            "feature",
                        )
            elif bar.local in (28, 32, 39) and not s.overlaps("violin", bar.start, bar.end):
                s.stab(bar.start, 2 * bar.unit, bar.chord, lo=52, hi=66, vel=0.42)
        elif section == "Out":
            if bar.local < 8:
                s.keys_hits(bar, lo=52, hi=66, style="rootless", vel=0.36)
            else:
                s.keys_hits(bar, lo=52, hi=66, style="rootless", vel=0.26, first_only=True)

    for bar in s.tl.bars:
        section = bar.section
        if section == "Out":
            if bar.local < 8:
                s.bass_hits(bar, lo=36, hi=47, vel=0.44, gate=0.6)
            else:
                s.bass_hits(bar, lo=36, hi=47, vel=0.3, gate=0.6, first_only=True)
            continue
        skip = (7,) if section == "Open" and bar.local in (15, 23) else ()
        vel = {"Intro": 0.42, "A1": 0.5, "B1": 0.5, "A2": 0.5, "Open": 0.5, "B2": 0.5, "A3": 0.6}[
            section
        ]
        s.bass_hits(bar, lo=36, hi=47, vel=vel, gate=0.6, skip=skip)


def _track_5(s: Score) -> None:
    """Velvet Has a Memory (F# minor, 12/8, q=90; dotted quarter 60).

    Keys: Round 2 Take 2, middle-register rootless offbeats on alternate bars, with the last
    bar of each Open feature left clear.
    Bass: Round 2 Take 1, low short roots; after a released bow phrase it adds a late
    three-note triplet reply, never in the handover bars at Open 1 and 9.
    Violin: Round 1 Take 3, the head low and warm with wide releases in A, sustained low
    phrases in B, Open 1-8 as the feature, and a long low release through Out.
    Electronics: Round 2 Take 2, silent under the head; descending upper-middle phrases at
    mp in Open 9-16 with a full bar of breath between them.
    """
    head = s.doc.heads["A"]
    open_ = s.sec("Open")
    out = s.sec("Out")
    for name in ("A1", "A2"):
        s.head(
            s.sec(name),
            head,
            start=0,
            transpose=-12,
            vel=DYNAMICS["mp"],
            gate=1.15,
            part="violin",
            kind="bow",
            voice="head",
            pan=0.35,
        )
    for name, vel in (("B1", 0.4), ("B2", 0.46)):
        s.guide_tones(s.sec(name), lo=52, hi=62, every=2, vel=vel, gate=1.0)
    s.line(open_[0:8], lo=64, hi=78, dens=0.5, pool=(3, 4, 6), vel=0.5, contour=1, gate=0.95)
    s.guide_tones(out[0:8], lo=50, hi=60, every=2, vel=0.4, gate=1.0)
    s.guide_tones(out[8:12], lo=50, hi=60, every=4, vel=0.22, gate=1.0)

    for first, pitches in ((8, (79, 76, 74)), (11, (77, 74, 72)), (14, (76, 72, 69))):
        phrase = open_[first : first + 2]
        step = 2 * phrase[0].dur / 3
        for k, midi in enumerate(pitches):
            s.add(
                "ether",
                "theremin",
                phrase[0].start + k * step,
                0.9 * step,
                midi,
                0.4,
                -0.45,
                "feature",
            )

    for bar in s.tl.bars:
        if bar.index % 2 == 1:
            continue
        section = bar.section
        if section == "Open" and bar.local in (7, 15):
            continue
        if section == "Out":
            s.keys_hits(
                bar,
                lo=55,
                hi=70,
                style="rootless",
                vel=0.34 - 0.12 * bar.local / 11,
                gate=2,
                first_only=bar.local >= 8,
            )
            continue
        vel = {"Intro": 0.3, "A1": 0.36, "B1": 0.36, "A2": 0.36, "Open": 0.36, "B2": 0.4}[section]
        s.keys_hits(bar, lo=55, hi=70, style="rootless", vel=vel, gate=2)

    for bar in s.tl.bars:
        section = bar.section
        if section == "Out":
            if bar.local == 10:
                s.add(
                    "bass",
                    "pluck",
                    bar.start,
                    bar.dur + s.tl.bars[bar.index + 1].dur,
                    _near(bar.chord.bass, 36, 47),
                    0.22,
                    -0.02,
                )
                continue
            if bar.local > 10:
                continue
            s.bass_hits(bar, lo=36, hi=47, vel=0.4 - 0.18 * bar.local / 11, gate=1.0)
            continue
        s.bass_hits(bar, lo=36, hi=47, vel=0.45, gate=1.0)
        if bar.index == 0 or bar.chord is None:
            continue
        previous = s.tl.bars[bar.index - 1]
        handover = section == "Open" and bar.local in (0, 8)
        if handover or s.overlaps("violin", bar.start, bar.end):
            continue
        if s.overlaps("violin", previous.start, previous.end):
            top = _near(bar.chord.bass, 44, 56)
            for k, midi in enumerate((top, top - 2, top - 5)):
                s.add(
                    "bass",
                    "pluck",
                    bar.start + (9 + k) * bar.unit,
                    0.85 * bar.unit,
                    midi,
                    0.45,
                    -0.02,
                    "phrase",
                )


def _track_6(s: Score) -> None:
    """Nobody Closes the Sky (Ab major, 4/4, q=100; 104 metered bars then an 18 s coda).

    Keys: Round 1 Take 1, the A head clipped at mp (mf in A2), harmonic turns exposed at
    each change, sparse answers in Open, a sparse Hush, and silence through the Coda.
    Electronics: Round 2 Take 3, one soft falling upper-middle glide at the end of each
    bridge, silent in Open and the Coda.
    Bass: Round 2 Take 2, low roots clearly struck, descending sentences in Open 1-8, the
    roots carry on through Open 9-16, and the bass stops before the Coda.
    Violin: Round 2 Take 1, low bridge guide tones at mp, Open 9-16 as the feature, and the
    coda alone: Bb held, resolving to Ab near 16 s and released near 17 s.
    """
    head = s.doc.heads["A"]
    open_ = s.sec("Open")
    coda = s.span("Coda")
    for name in ("A1", "A2"):
        vel = DYNAMICS["mp"] if name == "A1" else DYNAMICS["mf"]
        bars = s.sec(name)
        s.head(
            bars,
            head,
            start=0,
            vel=vel,
            gate=0.55,
            part="keys",
            kind="tine",
            voice="head",
            pan=-0.2,
        )
        s.head(
            bars,
            head,
            start=8,
            vel=vel,
            gate=0.55,
            part="keys",
            kind="tine",
            voice="head",
            pan=-0.2,
        )

    for bar in s.tl.bars:
        section = bar.section
        changed = _changed(s.tl, bar)
        if section == "Open":
            if bar.local in (3, 7, 11, 15):
                s.stab(bar.start, bar.dur, bar.chord, lo=52, hi=66, vel=0.45)
            continue
        if not changed:
            continue
        if section in ("A1", "A2"):
            s.stab(bar.start, 1.5 * bar.dur, bar.chord, lo=46, hi=58, vel=0.28)
        elif section == "Out":
            s.stab(
                bar.start, 1.5 * bar.dur, bar.chord, lo=52, hi=66, vel=0.36 - 0.14 * bar.local / 7
            )
        else:
            vel = {"Intro": 0.3, "B1": 0.4, "Hush": 0.3, "B2": 0.46}[section]
            s.stab(bar.start, 1.5 * bar.dur, bar.chord, lo=52, hi=66, vel=vel)

    for bar in s.tl.bars:
        section = bar.section
        if section == "Open" and bar.local < 8:
            continue
        if section == "Out":
            s.bass_hits(
                bar, lo=36, hi=46, vel=0.42 - 0.2 * bar.local / 7, gate=1.0, accent_gate=2.0
            )
            continue
        vel = {
            "Intro": 0.36,
            "A1": 0.42,
            "B1": 0.42,
            "Open": 0.42,
            "Hush": 0.3,
            "B2": 0.46,
            "A2": 0.5,
        }[section]
        s.bass_hits(bar, lo=36, hi=46, vel=vel, gate=1.0, accent_gate=2.0)
    s.line(
        open_[0:4],
        lo=36,
        hi=52,
        dens=0.6,
        pool=(2, 3, 4),
        vel=0.5,
        part="bass",
        kind="pluck",
        voice="phrase",
        pan=-0.02,
        contour=-1,
    )
    s.line(
        open_[4:8],
        lo=36,
        hi=52,
        dens=0.6,
        pool=(2, 3, 4),
        vel=0.5,
        part="bass",
        kind="pluck",
        voice="phrase",
        pan=-0.02,
        contour=-1,
    )

    s.guide_tones(s.sec("B1"), lo=55, hi=66, every=2, vel=DYNAMICS["mp"], gate=0.95)
    s.guide_tones(s.sec("B2"), lo=55, hi=66, every=2, vel=0.46, gate=0.95)
    s.line(open_[8:16], lo=67, hi=82, dens=0.55, pool=(2, 3, 4), vel=0.55)
    s.add("violin", "bow", coda.start, 15.9, 70, 0.22, 0.35, "feature")
    s.add("violin", "bow", coda.start + 15.9, 1.1, 68, 0.2, 0.35, "feature")

    for name in ("B1", "B2"):
        pair = s.sec(name)[-2:]
        s.add(
            "ether",
            "glide-down",
            pair[0].start,
            pair[0].dur + pair[1].dur,
            76,
            0.3,
            -0.4,
            "side-slip",
        )


TRACK_BUILDERS = {1: _track_1, 2: _track_2, 3: _track_3, 4: _track_4, 5: _track_5, 6: _track_6}


def _humanize_dynamics(score: Score) -> None:
    """Shape note velocities in place without changing pitches, onsets, gates or rests.

    Each instrument/voice has its own deterministic stream. Chord attacks share a phrase curve
    and touch deviation; small note-specific deviations keep the upper line audible without
    breaking the chord into unrelated hits. Phrase gaps and four-bar breaths restart the curve.
    Existing accent ratios and section dynamics remain the foundation, not a quantized MIDI grid.
    """
    voices: dict[tuple[str, str], list[Ev]] = {}
    for event in score.events:
        voices.setdefault((event.part, event.voice), []).append(event)
    quarter = 60 / score.doc.quarter_bpm
    for (part, voice), events in voices.items():
        rng = random.Random(f"{ALBUM_ID}:{score.doc.number}:{part}:{voice}:touch-v1")
        attacks: list[list[Ev]] = []
        for event in events:
            if not attacks or abs(event.time - attacks[-1][0].time) > 0.00001:
                attacks.append([])
            attacks[-1].append(event)
        phrases: list[list[list[Ev]]] = []
        section = None
        phrase_start = -math.inf
        last_end = -math.inf
        for attack in attacks:
            onset = attack[0].time
            span = next((s for s in score.tl.spans if s.start <= onset < s.end), None)
            bar = next((b for b in score.tl.bars if b.start <= onset < b.end), None)
            breath = 4 * (bar.end - bar.start) if bar is not None else 16 * quarter
            if (
                not phrases
                or span is not section
                or onset - last_end > 0.8 * quarter
                or onset - phrase_start >= breath
            ):
                phrases.append([])
                phrase_start = onset
            phrases[-1].append(attack)
            section = span
            last_end = max(event.time + event.duration for event in attack)
        touch = {"keys": 0.55, "bass": 0.7, "violin": 0.4, "ether": 0.35}[part]
        for phrase in phrases:
            phrase_bias = rng.uniform(-0.65, 0.65)
            previous_touch = rng.uniform(-touch, touch)
            for index, attack in enumerate(phrase):
                position = index / max(1, len(phrase) - 1)
                # Lean toward the middle of a sentence, then let its ending go.
                arch_db = 1.45 * math.sin(math.pi * position) - 0.65 * position
                previous_touch = 0.45 * previous_touch + 0.55 * rng.uniform(-touch, touch)
                highest = max(event.midi for event in attack)
                for event in attack:
                    voicing_db = 0.0
                    if part == "keys" and len(attack) > 1:
                        voicing_db = 0.55 if event.midi == highest else -0.35
                    individual_db = rng.uniform(-0.18, 0.18)
                    db = phrase_bias + arch_db + previous_touch + voicing_db + individual_db
                    event.velocity = min(0.98, max(0.001, event.velocity * 10 ** (db / 20)))


def build_score(doc: Doc, timeline: Timeline) -> Score:
    """Realize a track, sort its note events, and apply reproducible phrase-aware dynamics.

    Raises:
        RenderError: No realization exists for the track number.
    """
    if doc.number not in TRACK_BUILDERS:
        raise RenderError(f"no realization for track {doc.number}")
    score = Score(doc, timeline)
    TRACK_BUILDERS[doc.number](score)
    score.events.sort(key=lambda e: (e.time, e.part, e.midi, e.voice, e.kind))
    _humanize_dynamics(score)
    return score


# ---------------------------------------------------------------------------
# Synthesis: one oscillator, noise or envelope model per timbre. No samples.
# ---------------------------------------------------------------------------


def _hz(midi: float) -> float:
    """Convert MIDI pitch to Hz at A4 = 440."""
    return 440.0 * 2.0 ** ((midi - 69) / 12.0)


def _bandpass(x: np.ndarray, sr: int, lo: float, hi: float) -> np.ndarray:
    """Band-limit a signal with an FFT mask; `x` keeps its length."""
    spectrum = np.fft.rfft(x)
    freqs = np.fft.rfftfreq(len(x), 1.0 / sr)
    spectrum[(freqs < lo) | (freqs > hi)] = 0
    return np.fft.irfft(spectrum, len(x))


def _tine(ev: Ev, sr: int) -> np.ndarray:
    """Electric-piano tine: phase-modulated sine with a decaying modulation index."""
    n = int((ev.duration + 1.1) * sr)
    t = np.arange(n) / sr
    freq = _hz(ev.midi)
    theta = 2 * np.pi * freq * t
    index = (0.5 + 1.4 * ev.velocity) * np.exp(-t / 0.4) + 0.06
    body = np.sin(theta + index * np.sin(theta))
    strike = 0.1 * ev.velocity * np.exp(-t / 0.03) * np.sin(2 * np.pi * 3.0 * freq * t)
    attack = 1 - np.exp(-t / 0.003)
    decay = np.exp(-t / (0.9 + 0.5 * ev.velocity))
    release = np.clip((ev.duration + 0.25 - t) / 0.25, 0, 1)
    return ((body + strike) * attack * decay * release * 0.5 * ev.velocity).astype(np.float32)


def _pluck(ev: Ev, sr: int) -> np.ndarray:
    """Electric-bass pluck: harmonics whose decay rates rise with partial number."""
    n = int((ev.duration + 0.5) * sr)
    t = np.arange(n) / sr
    theta = 2 * np.pi * _hz(ev.midi) * t
    body = np.zeros(n)
    for harmonic, amplitude in enumerate((1.0, 0.55, 0.32, 0.18, 0.10, 0.05), start=1):
        body += amplitude * np.sin(harmonic * theta) * np.exp(-t * (0.9 + 0.5 * harmonic))
    attack = np.clip(t / 0.004, 0, 1)
    release = np.clip((ev.duration + 0.12 - t) / 0.12, 0, 1)
    return (body * attack * release * 0.9 * ev.velocity).astype(np.float32)


def _bow(ev: Ev, sr: int, rng: np.random.Generator) -> np.ndarray:
    """Shape bowed violin harmonics with a fixed formant curve, vibrato and bow noise."""
    n = int((ev.duration + 0.2) * sr)
    t = np.arange(n) / sr
    f0 = _hz(ev.midi)
    ramp = np.clip(t / 0.4, 0, 1)
    vibrato = ramp * (
        0.0075 * np.sin(2 * np.pi * 5.2 * t) + 0.0015 * np.sin(2 * np.pi * 6.7 * t + 0.7)
    )
    phase = 2 * np.pi * np.cumsum(f0 * (1 + vibrato)) / sr
    body = np.zeros(n)
    for harmonic in range(1, 24):
        freq = f0 * harmonic
        if freq > 7500:
            break
        formant = (
            0.45
            + 0.9 * math.exp(-(((freq - 1900) / 900) ** 2))
            + 0.5 * math.exp(-(((freq - 3300) / 700) ** 2))
        )
        body += formant / harmonic**0.95 * (0.35 + 0.65 * ev.velocity) * np.sin(harmonic * phase)
    noise = _bandpass(rng.standard_normal(n), sr, 1800, 4200)
    attack = np.clip(t / 0.09, 0, 1)
    release = np.clip((ev.duration + 0.09 - t) / 0.09, 0, 1)
    # Bow pressure grows into the middle of a held note instead of sustaining a square plateau.
    progress = np.clip(t / max(ev.duration, 0.01), 0, 1)
    pressure = 0.78 + 0.22 * np.sin(np.pi * progress) ** 0.7
    pressure *= 1 + 0.025 * np.sin(2 * np.pi * 0.63 * t + ev.time * 0.73 + ev.midi)
    return (
        (0.2 * body + 0.05 * (0.3 + ev.velocity) * noise)
        * attack
        * release
        * pressure
        * ev.velocity
    ).astype(np.float32)


def _theremin(ev: Ev, sr: int) -> np.ndarray:
    """Synthesize a theremin tone with delayed vibrato; glide events start a major third away."""
    n = int((ev.duration + 0.4) * sr)
    t = np.arange(n) / sr
    target = _hz(ev.midi)
    if ev.kind == "glide-up":
        start = _hz(ev.midi - 4)
    elif ev.kind == "glide-down":
        start = _hz(ev.midi + 4)
    else:
        start = target
    freq = target + (start - target) * np.exp(-t / 0.12)
    vibrato = np.clip((t - 0.25) / 0.4, 0, 1) * 0.012 * np.sin(2 * np.pi * 5.6 * t)
    phase = 2 * np.pi * np.cumsum(freq * (1 + vibrato)) / sr
    tone = np.sin(phase) + 0.08 * np.sin(2 * phase)
    envelope = np.clip(t / 0.22, 0, 1) * np.clip((ev.duration + 0.3 - t) / 0.3, 0, 1)
    progress = np.clip(t / max(ev.duration, 0.01), 0, 1)
    hand = 0.84 + 0.16 * np.sin(np.pi * progress)
    hand *= 1 + 0.018 * np.sin(2 * np.pi * 0.41 * t + ev.time * 0.59)
    return (tone * envelope * hand * 0.45 * ev.velocity).astype(np.float32)


def _blip(ev: Ev, sr: int, rng: np.random.Generator) -> np.ndarray:
    """Dry price-gun blip: a short pitched click over a band-limited noise burst."""
    n = int(0.16 * sr)
    t = np.arange(n) / sr
    tone = np.sin(2 * np.pi * _hz(ev.midi + 12) * t) * np.exp(-t / 0.025)
    noise = _bandpass(rng.standard_normal(n) * np.exp(-t / 0.006), sr, 1500, 4000)
    return ((0.6 * tone + 0.9 * noise) * 0.7 * ev.velocity).astype(np.float32)


def _render_event(ev: Ev, sr: int, rng: np.random.Generator) -> np.ndarray:
    """Synthesize one event as a mono signal with its own release."""
    if ev.part == "keys":
        return _tine(ev, sr)
    if ev.part == "bass":
        return _pluck(ev, sr)
    if ev.part == "violin":
        return _bow(ev, sr, rng)
    if ev.kind == "blip":
        return _blip(ev, sr, rng)
    return _theremin(ev, sr)


def _pan_gains(pan: float) -> tuple[float, float]:
    """Constant-power left and right gains for a pan position in -1..1."""
    angle = (max(-1.0, min(1.0, pan)) + 1.0) * math.pi / 4
    return math.cos(angle), math.sin(angle)


def render_audio(score: Score, doc: Doc, timeline: Timeline) -> np.ndarray:
    """Mix a track's events into a stereo float32 buffer.

    Tracks 1-5 get GAP_S seconds of exact digital silence after the card length; track 6
    ends at its card length. The last 50 ms of music fade out so no tail is cut.
    """
    has_gap = doc.number <= 5
    music_n = round(timeline.card_s * SAMPLE_RATE)
    total = music_n + (round(GAP_S * SAMPLE_RATE) if has_gap else 0)
    buffer = np.zeros((total, 2), np.float32)
    rng = np.random.default_rng(1000 + doc.number)
    for ev in score.events:
        mono = _render_event(ev, SAMPLE_RATE, rng) * PART_GAIN[ev.part]
        start = round(ev.time * SAMPLE_RATE)
        count = min(len(mono), music_n - start)
        if count <= 0:
            continue
        left, right = _pan_gains(ev.pan)
        buffer[start : start + count, 0] += mono[:count] * left
        buffer[start : start + count, 1] += mono[:count] * right
    fade = int(0.05 * SAMPLE_RATE)
    buffer[music_n - fade : music_n] *= np.linspace(1, 0, fade, dtype=np.float32)[:, None]
    buffer[music_n:] = 0
    return buffer


# Audio mastering and measurement (FFmpeg)


def _ffmpeg(args: list[str]) -> subprocess.CompletedProcess:
    """Run ffmpeg non-interactively with stderr captured; a non-zero exit raises CalledProcessError.

    `-y` is required: under `-nostdin`, FFmpeg refuses to overwrite an existing output, prints
    "already exists. Exiting." and still returns 0, so a trim re-encode would silently keep the
    old MP3.
    """
    return subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostdin", "-y", *args],
        check=True,
        capture_output=True,
        text=True,
    )


def measure_file(path: Path, input_args: list[str] | None = None) -> dict[str, float]:
    """Measure integrated loudness, LRA and true peak using FFmpeg's EBU R128 filter.

    Args:
        path: File to measure.
        input_args: FFmpeg input options placed before the input, such as the raw float32 format
            of a headerless mix; None for a self-describing container.

    Returns:
        {"integrated_lufs", "lra_lu", "true_peak_dbtp"} from the filter's summary block.

    Raises:
        RenderError: The summary block is missing from FFmpeg's output.
    """
    stderr = _ffmpeg(
        [
            "-nostats",
            *(input_args or []),
            "-i",
            str(path),
            "-af",
            "ebur128=peak=true",
            "-f",
            "null",
            "-",
        ]
    ).stderr
    integrated = re.findall(r"\bI:\s+(-?\d+\.\d+)\s+LUFS", stderr)
    lra = re.findall(r"\bLRA:\s+(\d+\.\d+)\s+LU", stderr)
    if not integrated or not lra or "True peak:" not in stderr:
        raise RenderError(f"ebur128 summary missing for {path.name}")
    summary = stderr[stderr.rfind("True peak:") :]
    peak = re.search(r"Peak:\s+(-?\d+\.\d+)\s+dBFS", summary)
    if not peak:
        raise RenderError(f"true peak missing for {path.name}")
    return {
        "integrated_lufs": float(integrated[-1]),
        "lra_lu": float(lra[-1]),
        "true_peak_dbtp": float(peak.group(1)),
    }


def probe_duration(path: Path) -> float:
    """Return the container duration in seconds as reported by ffprobe."""
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        check=True,
        capture_output=True,
        text=True,
    )
    return float(result.stdout.strip())


def _encode_mp3(source: Path, destination: Path, input_args: list[str] | None = None) -> None:
    """Encode a stereo mix to 192 kbps stereo MP3 at SAMPLE_RATE with ID3 tags removed.

    Args:
        source: FFmpeg-readable stereo mix at SAMPLE_RATE.
        destination: MP3 path, overwritten if present.
        input_args: FFmpeg options before raw input (such as float32), or None for WAV.

    Raises:
        subprocess.CalledProcessError: FFmpeg exits non-zero.
    """
    _ffmpeg(
        [
            "-nostats",
            *(input_args or []),
            "-i",
            str(source),
            "-map_metadata",
            "-1",
            "-c:a",
            "libmp3lame",
            "-b:a",
            MP3_BITRATE,
            "-ar",
            str(SAMPLE_RATE),
            "-ac",
            "2",
            "-id3v2_version",
            "0",
            "-write_id3v1",
            "0",
            str(destination),
        ]
    )


def _upsample(mix: np.ndarray, up_path: Path) -> np.memmap:
    """Resample a stereo mix to LIMITER_OVERSAMPLE x SAMPLE_RATE through FFmpeg and map the result.

    Args:
        mix: Float32 stereo mix (frames, 2) at SAMPLE_RATE.
        up_path: Scratch file for the oversampled float32 output; the caller removes it.

    Returns:
        Read-only memory map shaped (upsampled frames, 2).
    """
    src = up_path.with_name(up_path.name + ".in")
    src.write_bytes(np.ascontiguousarray(mix, dtype="<f4").tobytes())
    try:
        _ffmpeg(
            [
                "-nostats",
                "-f",
                "f32le",
                "-ar",
                str(SAMPLE_RATE),
                "-ac",
                "2",
                "-i",
                str(src),
                "-af",
                f"aresample={SAMPLE_RATE * LIMITER_OVERSAMPLE}",
                "-f",
                "f32le",
                str(up_path),
            ]
        )
    finally:
        src.unlink(missing_ok=True)
    return np.memmap(up_path, dtype="<f4", mode="r").reshape(-1, 2)


def _align_offset(mix: np.ndarray, up: np.ndarray) -> int:
    """Return the upsampled offset that lines up up[offset + 4n] with mix[n].

    FFmpeg's resampler adds a fixed group delay, so the offset is found by correlation over a
    4096-frame segment near the middle of the mix.

    Raises:
        RenderError: The aligned upsampled samples fail to reproduce the mix within 1%.
    """
    start, span = len(mix) // 2, 4096
    target = mix[start : start + span].astype(np.float64)
    best_offset, best_score = 0, -np.inf
    for offset in range(LIMITER_OVERSAMPLE * 64):
        idx = offset + LIMITER_OVERSAMPLE * np.arange(start, start + span)
        if idx[-1] >= len(up):
            break
        score = float(np.sum(np.asarray(up[idx], dtype=np.float64) * target))
        if score > best_score:
            best_offset, best_score = offset, score
    observed = np.asarray(
        up[best_offset + LIMITER_OVERSAMPLE * np.arange(start, start + span)], dtype=np.float64
    )
    relative_error = float(np.sum((observed - target) ** 2) / max(float(np.sum(target**2)), 1e-30))
    if relative_error > 0.01:
        raise RenderError(f"limiter alignment failed: relative error {relative_error:.3g}")
    return best_offset


def _sample_peaks(mix: np.ndarray, up: np.ndarray, offset: int) -> np.ndarray:
    """Return each frame's maximum absolute upsampled sample over that frame's interval.

    Args:
        mix: Float32 stereo mix (frames, 2).
        up: Upsampled memory map from _upsample.
        offset: Alignment from _align_offset.

    Returns:
        Linear peak per frame, maximum over both channels.
    """
    frames = mix.shape[0]
    peaks = np.empty(frames, dtype=np.float64)
    chunk = 1 << 20
    for c0 in range(0, frames, chunk):
        c1 = min(frames, c0 + chunk)
        need = LIMITER_OVERSAMPLE * (c1 - c0)
        start = offset + LIMITER_OVERSAMPLE * c0
        seg = np.asarray(up[start : start + need])
        if seg.shape[0] < need:
            seg = np.concatenate([seg, np.zeros((need - seg.shape[0], 2), dtype=seg.dtype)])
        peaks[c0:c1] = np.abs(seg).reshape(-1, LIMITER_OVERSAMPLE, 2).max(axis=(1, 2))
    return peaks


def _sliding_min(values: np.ndarray, width: int) -> np.ndarray:
    """Return centred odd-width window minima using doubling in O(N log width) time."""
    pad = width // 2
    padded = np.pad(values, (pad, pad), mode="edge")
    span = 1 << (width.bit_length() - 1)
    minimum, step = padded, 1
    while step < span:
        minimum = np.minimum(minimum[:-step], minimum[step:])
        step *= 2
    n = values.shape[0]
    return np.minimum(minimum[:n], minimum[width - span : width - span + n])


def _boxcar(values: np.ndarray, width: int) -> np.ndarray:
    """Return the centred moving average of odd `width`, with edge padding."""
    pad = width // 2
    padded = np.pad(values, (pad, pad), mode="edge")
    cumulative = np.concatenate(([0.0], np.cumsum(padded)))
    return ((cumulative[width:] - cumulative[:-width]) / width)[: values.shape[0]]


def limit_true_peak(
    mix: np.ndarray, ceiling_dbtp: float, work: Path, number: int
) -> tuple[np.ndarray, dict[str, float]]:
    """Apply a minimal look-ahead true-peak limiter and return the limited mix and statistics.

    Each frame's peak is read at LIMITER_OVERSAMPLE x; the required gain is the ceiling divided
    by that peak, capped at 1. A centred moving average applies the sliding minimum of required
    gains over the look-ahead window. This keeps each frame at or below its required gain, with
    reduction beginning up to LIMITER_LOOKAHEAD_S before a peak. Peaks below the ceiling stay
    unchanged.

    Args:
        mix: Float32 stereo mix (frames, 2) at SAMPLE_RATE.
        ceiling_dbtp: Ceiling for the limited mix's estimated true peak (dBTP).
        work: Scratch directory for the oversampled copy, removed before returning.
        number: Track number, used in scratch file names.

    Returns:
        The limited float32 mix and statistics: largest and mean active gain reduction (dB),
        fraction of frames reduced by more than 0.1 dB, and estimated true peak after limiting
        (dBTP).

    Raises:
        RenderError: The estimated true peak after limiting exceeds the ceiling.
    """
    up_path = work / f"t{number:02d}-limit-up.f32"
    try:
        up = _upsample(mix, up_path)
        offset = _align_offset(mix, up)
        peaks = _sample_peaks(mix, up, offset)
        del up
    finally:
        up_path.unlink(missing_ok=True)
    ceiling = 10 ** (ceiling_dbtp / 20)
    required = np.minimum(1.0, ceiling / np.maximum(peaks, 1e-12))
    width = 2 * round(LIMITER_LOOKAHEAD_S * SAMPLE_RATE) + 1
    gain = _boxcar(_sliding_min(required, width), width)
    reduction_db = -20.0 * np.log10(gain)
    active = reduction_db > 0.01
    estimated_peak = float(20 * np.log10(np.max(peaks * gain) + 1e-12))
    if estimated_peak > ceiling_dbtp + 0.01:
        raise RenderError(
            f"track {number}: limited peak {estimated_peak:.3f} dBTP exceeds {ceiling_dbtp}"
        )
    stats = {
        "max_reduction_db": round(float(reduction_db.max()), 3),
        "mean_active_reduction_db": round(float(reduction_db[active].mean()), 3)
        if active.any()
        else 0.0,
        "fraction_over_0p1_db": round(float(np.mean(reduction_db > 0.1)), 6),
        "estimated_peak_dbtp": round(estimated_peak, 3),
    }
    return (mix * gain.astype(np.float32)[:, None]).astype(np.float32), stats


def _master_linear(
    raw: Path,
    work: Path,
    number: int,
    policy: Mastering,
    raw_measured: dict[str, float],
    fmt: list[str],
) -> dict[str, object]:
    """Linear master: apply one gain from loudness and raw true-peak limits, then one trim.

    The loudness step reaches policy.target_lufs; the peak step holds raw true peak at
    policy.raw_tp_target. If the peak step is lower, the track sits below target by design and
    reports the shortfall. Loudness-limited tracks get one post-encode trim for MP3 level shift.

    Raises:
        RenderError: Encoded true peak exceeds policy.encoded_tp_ceiling, or a loudness-limited
            track misses its target by more than LOUDNESS_TOLERANCE_LU after trim.
    """
    loudness_gain = policy.target_lufs - raw_measured["integrated_lufs"]
    peak_gain = policy.raw_tp_target - raw_measured["true_peak_dbtp"]
    gain = min(loudness_gain, peak_gain)
    limited_by = "true_peak" if peak_gain < loudness_gain else "loudness"
    applied = round(gain, 3)
    gained = work / f"t{number:02d}-gain.wav"
    _ffmpeg(
        [
            "-nostats",
            *fmt,
            "-i",
            str(raw),
            "-af",
            f"volume={applied}dB",
            "-c:a",
            "pcm_f32le",
            str(gained),
        ]
    )
    mp3 = work / f"t{number:02d}.mp3"
    _encode_mp3(gained, mp3)
    encoded = measure_file(mp3)
    trim = 0.0
    if limited_by == "loudness" and abs(policy.target_lufs - encoded["integrated_lufs"]) > 0.05:
        trim = round(policy.target_lufs - encoded["integrated_lufs"], 3)
        trimmed = work / f"t{number:02d}-trim.wav"
        _ffmpeg(
            [
                "-nostats",
                "-i",
                str(gained),
                "-af",
                f"volume={trim}dB",
                "-c:a",
                "pcm_f32le",
                str(trimmed),
            ]
        )
        _encode_mp3(trimmed, mp3)
        encoded = measure_file(mp3)
    if encoded["true_peak_dbtp"] > policy.encoded_tp_ceiling:
        raise RenderError(
            f"track {number}: encoded true peak {encoded['true_peak_dbtp']} dBTP "
            f"exceeds {policy.encoded_tp_ceiling}"
        )
    shortfall = (
        round(policy.target_lufs - encoded["integrated_lufs"], 3)
        if limited_by == "true_peak"
        else 0.0
    )
    if (
        limited_by == "loudness"
        and abs(policy.target_lufs - encoded["integrated_lufs"]) > LOUDNESS_TOLERANCE_LU
    ):
        raise RenderError(
            f"track {number}: encoded {encoded['integrated_lufs']} LUFS misses "
            f"{policy.target_lufs} after trim"
        )
    return {
        "mp3": str(mp3),
        "raw": {
            "integrated_lufs": raw_measured["integrated_lufs"],
            "lra_lu": raw_measured["lra_lu"],
            "true_peak_dbtp": raw_measured["true_peak_dbtp"],
        },
        "gain_db": applied,
        "limited_by": limited_by,
        "trim_db": trim,
        "integrated_shortfall_lu": shortfall,
        "limiter": None,
        "encoded": encoded,
        "duration_s": round(probe_duration(mp3), 4),
    }


def _master_limited(
    raw: Path,
    work: Path,
    number: int,
    policy: Mastering,
    raw_measured: dict[str, float],
    fmt: list[str],
) -> dict[str, object]:
    """Limited master: hold the raw mix to the look-ahead ceiling.

    Adjust gain before limiting until encoded integrated loudness reaches target.

    The limiter ceiling sets encoded true peak; MP3 encoding lowers peaks by a few tenths of a dB.
    Gain is adjusted before limiting, never after encoding, which would move the peak back up.

    Raises:
        RenderError: Encoded loudness misses target within LIMITER_MAX_PASSES, or encoded true
            peak exceeds policy.encoded_tp_ceiling.
    """
    mix = np.fromfile(raw, dtype="<f4").reshape(-1, 2)
    gain_db = policy.target_lufs - raw_measured["integrated_lufs"]
    limited_path = work / f"t{number:02d}-limited.f32"
    mp3 = work / f"t{number:02d}.mp3"
    converged = False
    for _ in range(LIMITER_MAX_PASSES):
        limited, stats = limit_true_peak(
            mix * np.float32(10 ** (gain_db / 20)), policy.limiter_ceiling_raw, work, number
        )
        limited_path.write_bytes(limited.astype("<f4").tobytes())
        del limited
        _encode_mp3(limited_path, mp3, fmt)
        encoded = measure_file(mp3)
        error = policy.target_lufs - encoded["integrated_lufs"]
        if abs(error) <= LIMITER_TOLERANCE_LU:
            converged = True
            break
        gain_db += error
    if not converged:
        raise RenderError(
            f"track {number}: encoded loudness did not reach {policy.target_lufs} LUFS "
            f"in {LIMITER_MAX_PASSES} passes"
        )
    if encoded["true_peak_dbtp"] > policy.encoded_tp_ceiling:
        raise RenderError(
            f"track {number}: encoded true peak {encoded['true_peak_dbtp']} dBTP "
            f"exceeds {policy.encoded_tp_ceiling}"
        )
    return {
        "mp3": str(mp3),
        "raw": {
            "integrated_lufs": raw_measured["integrated_lufs"],
            "lra_lu": raw_measured["lra_lu"],
            "true_peak_dbtp": raw_measured["true_peak_dbtp"],
        },
        "gain_db": round(gain_db, 3),
        "limited_by": "limiter",
        "trim_db": 0.0,
        "integrated_shortfall_lu": 0.0,
        "limiter": {"ceiling_raw_dbtp": policy.limiter_ceiling_raw, **stats},
        "encoded": encoded,
        "duration_s": round(probe_duration(mp3), 4),
    }


def master_track(
    raw: Path, work: Path, number: int, policy: Mastering = Mastering()
) -> dict[str, object]:
    """Master one raw float mix under its track's policy and encode it to MP3.

    Linear policies (no limiter_ceiling_raw) use _master_linear; others use _master_limited.

    Args:
        raw: Float32 little-endian stereo mix at SAMPLE_RATE.
        work: Scratch directory for intermediate WAV, limited and MP3 files.
        number: Track number, used in scratch file names.
        policy: Mastering targets and ceilings for this track.

    Returns:
        Raw measurements, pre-encode gain, limiting decision, post-encode trim (0.0 if none),
        integrated shortfall (0.0 if target was reached), limiter statistics or None for linear
        masters, post-encode measurements, MP3 path, and duration in seconds.

    Raises:
        RenderError: Encoded true peak exceeds the policy ceiling or encoded loudness misses target.
    """
    fmt = ["-f", "f32le", "-ar", str(SAMPLE_RATE), "-ac", "2"]
    raw_measured = measure_file(raw, fmt)
    if policy.limiter_ceiling_raw is None:
        return _master_linear(raw, work, number, policy, raw_measured, fmt)
    return _master_limited(raw, work, number, policy, raw_measured, fmt)


# ---------------------------------------------------------------------------
# Archive and cover
# ---------------------------------------------------------------------------


def _json_number(value: float) -> int | float:
    """Return whole values as ints; otherwise return the float rounded to six places."""
    rounded = round(float(value), 6)
    return int(rounded) if rounded.is_integer() else rounded


def album_record(doc: Doc, timeline: Timeline, score: Score, mp3: bytes) -> dict[str, object]:
    """Build one track's `window.CS3_ALBUM` record.

    Palette order follows the haunt family: background, highlight (warm), body (cool).
    Event `kind` is always "note", the family vocabulary of A-02 and the app's fixtures; the
    synthesis timbre stays inside the renderer and is not archived.
    """
    background, body, highlight = doc.palette
    return {
        "number": doc.number,
        "title": doc.title,
        "scene": doc.scene,
        "scene_label": doc.label,
        "key": doc.key,
        "bpm": _json_number(doc.quarter_bpm),
        "meter": doc.meter,
        "color": [background, highlight, body],
        "duration": doc.card_s,
        "sections": [
            {
                "name": span.name,
                "start": _json_number(span.start),
                "end": _json_number(span.end),
                "mode": span.mode,
                "intensity": round(span.intensity, 3),
            }
            for span in timeline.spans
        ],
        "events": [
            {
                "part": e.part,
                "kind": "note",
                "time": _json_number(e.time),
                "duration": _json_number(e.duration),
                "midi": _json_number(e.midi),
                "velocity": round(e.velocity, 6),
                "pan": round(e.pan, 3),
                "voice": e.voice,
            }
            for e in score.events
        ],
        "audio": "data:audio/mpeg;base64," + base64.b64encode(mp3).decode("ascii"),
    }


_PAGE_STYLE = (
    ":root{color-scheme:dark}body{margin:0;background:#071321;color:#eeeae0;font:15px "
    "system-ui,sans-serif}"
    "main{max-width:880px;margin:0 auto;padding:32px 20px}h1{font-weight:500;margin:4px 0 12px}"
    ".eyebrow{color:#efd29a;letter-spacing:.08em;text-transform:uppercase;font-size:12px;margin:0}"
    ".note{color:#b3b1a9}audio{width:100%;margin:14px 0}button{font:inherit;"
    "color:inherit;background:#ffffff0d;"
    "border:1px solid #ffffff26;border-radius:100px;padding:8px 14px;margin:3px;cursor:pointer}"
    "button[aria-current=true]{border-color:#efd29a}ol{padding-left:0;list-style:none}"
    "li{margin:0}#sections{margin-top:18px;color:#b3b1a9;font-size:13px}footer{margin-top:28px;color:#8f8d86;font-size:12px}"
)
_PAGE_SCRIPT = (
    """(() => {
  const album = window.CS3_ALBUM;
  const audio = document.getElementById('player');
  const list = document.getElementById('tracks');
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
    now.textContent = """
    "track.number + '. ' + track.title + ' · ' + track.scene_label + ' · ' "
    "+ track.meter + ' · ' + track.bpm + ' bpm · ' + clock(track.duration);\n"
    "    sections.textContent = track.sections.map((sec) => "
    "sec.name + ' ' + clock(sec.start)).join('  ·  ');\n"
    """  }
  album.tracks.forEach((track, index) => {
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
)


def build_archive(records: list[dict[str, object]]) -> bytes:
    """Return the gzip'd offline HTML page that embeds `window.CS3_ALBUM`.

    The gzip header carries mtime 0 so the archive bytes depend only on the content.
    """
    album = {
        "band": BAND,
        "title": ALBUM_TITLE,
        "album": ALBUM_ID,
        "album_duration": CATALOG_DURATION_S,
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
        f'<p class="eyebrow">{html.escape(BAND)} · {ALBUM_ID}</p>'
        f"<h1>{html.escape(ALBUM_TITLE)}</h1>"
        '<p class="note">Six procedurally synthesized tracks rendered from the score. '
        "The page plays the audio and "
        "lists the sections; the room visuals are drawn by the app from the score events.</p>"
        '<audio id="player" controls preload="metadata"></audio><div id="now"></div>'
        '<ol id="tracks"></ol><div id="sections"></div>'
        "<footer>Coupon Seance: Sid Spindle (crooked keys, haunted electronics), "
        "Dale Rebate (electric bass), Vera Rosin (violin). Visuals: "
        "June Orbit and Lena Memory. Mastering: The Night Operator. "
        f"Made with {MODEL}.</footer></main>"
        f"<script>window.CS3_ALBUM={payload};</script>"
        f"<script>{_PAGE_SCRIPT}</script></body></html>"
    )
    return gzip.compress(page.encode("utf-8"), compresslevel=9, mtime=0)


def render_cover(path: Path, palette: tuple[str, str, str]) -> None:
    """Draw direction A as a metadata-free 1024-pixel JPEG.

    Render at 2048 pixels, then downsample. Two incomplete orbital ellipses frame a suspended
    bowed ribbon and five square tine-note marks. `palette` gives background, body and highlight.
    The drawing is deterministic and contains no text, logos or people.
    """
    from PIL import Image, ImageDraw

    size, scale = 1024, 2
    canvas_px = size * scale
    channels = [tuple(int(color[i : i + 2], 16) for i in (1, 3, 5)) for color in palette]
    background, cool, warm = channels
    image = Image.new("RGB", (canvas_px, canvas_px), background)
    draw = ImageDraw.Draw(image)

    def ellipse_point(
        cx: float, cy: float, rx: float, ry: float, rot: float, angle: float
    ) -> tuple[float, float]:
        x, y = rx * math.cos(angle), ry * math.sin(angle)
        return cx + x * math.cos(rot) - y * math.sin(rot), cy + x * math.sin(rot) + y * math.cos(
            rot
        )

    def arc(
        cx: float,
        cy: float,
        rx: float,
        ry: float,
        rot_deg: float,
        start_deg: float,
        stop_deg: float,
        color: tuple[int, int, int],
        width: int,
    ) -> None:
        rot = math.radians(rot_deg)
        points = [
            ellipse_point(
                cx, cy, rx, ry, rot, math.radians(start_deg + (stop_deg - start_deg) * k / 360)
            )
            for k in range(361)
        ]
        draw.line(points, fill=color, width=width, joint="curve")

    left = (0.42 * canvas_px, 0.52 * canvas_px, 0.31 * canvas_px, 0.40 * canvas_px, -8.0)
    right = (0.60 * canvas_px, 0.50 * canvas_px, 0.31 * canvas_px, 0.40 * canvas_px, 8.0)
    arc(*left, 40.0, 320.0, cool, 18)
    arc(*right, 200.0, 470.0, cool, 18)

    ribbon = Image.new("RGBA", (canvas_px, canvas_px), (0, 0, 0, 0))
    ribbon_draw = ImageDraw.Draw(ribbon)
    top_edge, bottom_edge = [], []
    for k in range(241):
        x = 0.14 + 0.72 * k / 240
        u = (x - 0.5) / 0.36
        sag = 0.56 - 0.10 * (1 - u * u)
        half = (0.017 + 0.007 * (1 - u * u)) * canvas_px
        top_edge.append((x * canvas_px, sag * canvas_px - half))
        bottom_edge.append((x * canvas_px, sag * canvas_px + half))
    ribbon_draw.polygon(top_edge + bottom_edge[::-1], fill=(*warm, 228))
    image = Image.alpha_composite(image.convert("RGBA"), ribbon).convert("RGB")
    draw = ImageDraw.Draw(image)

    side = 0.024 * canvas_px
    for degrees in (70.0, 150.0, 215.0, 260.0, 300.0):
        cx, cy = ellipse_point(
            *left[:5][:2], left[2], left[3], math.radians(left[4]), math.radians(degrees)
        )
        draw.rectangle([cx - side / 2, cy - side / 2, cx + side / 2, cy + side / 2], fill=warm)

    image = image.resize((size, size), Image.Resampling.LANCZOS)
    image.info.clear()
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, format="JPEG", quality=92, optimize=True, subsampling=0)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


def _write_atomic(path: Path, data: bytes) -> None:
    """Write bytes to `path` through a sibling temporary file, then rename over it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_bytes(data)
    temporary.replace(path)


def _plan_line(doc: Doc, timeline: Timeline, score: Score) -> str:
    """Summarize one track's timeline and event counts for --plan-only."""
    by_part: dict[str, int] = {}
    for event in score.events:
        by_part[event.part] = by_part.get(event.part, 0) + 1
    pad = timeline.card_s - timeline.metered_s
    counts = ", ".join(f"{part} {count}" for part, count in sorted(by_part.items()))
    return (
        f"{doc.number} {doc.title}: {len(timeline.bars)} bars, metered {timeline.metered_s:.3f}s, "
        f"card {timeline.card_s}s (pad {pad:.3f}s), "
        f"q={doc.quarter_bpm:g}, events {len(score.events)} ({counts})"
    )


def main(argv: list[str] | None = None) -> int:
    """Render the album, or print the plan when --plan-only is given.

    Returns:
        0 on success.
    """
    parser = argparse.ArgumentParser(
        description="Render Coupon Seance A-03 audio, archive and cover."
    )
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
    args = parser.parse_args(argv)

    album_dir = args.repo_root / ALBUM_DIR
    docs = [load_doc(album_dir / "tracks" / name) for name in TRACK_FILES]
    if len({doc.scene for doc in docs}) != len(docs):
        raise RenderError("scene IDs must be unique across the six tracks")
    timelines = [build_timeline(doc) for doc in docs]
    scores = [build_score(doc, timeline) for doc, timeline in zip(docs, timelines, strict=True)]
    if args.plan_only:
        for doc, timeline, score in zip(docs, timelines, scores, strict=True):
            print(_plan_line(doc, timeline, score))
        return 0

    work = args.work_dir or Path(tempfile.mkdtemp(prefix="cs3-a03-"))
    work.mkdir(parents=True, exist_ok=True)
    report: dict[str, object] = {"tracks": []}
    try:
        records: list[dict[str, object]] = []
        for doc, timeline, score in zip(docs, timelines, scores, strict=True):
            buffer = render_audio(score, doc, timeline)
            raw = work / f"t{doc.number:02d}.f32"
            raw.write_bytes(buffer.astype("<f4").tobytes())
            del buffer
            mastered = master_track(raw, work, doc.number, MASTERING.get(doc.number, Mastering()))
            mp3_bytes = Path(str(mastered["mp3"])).read_bytes()
            records.append(album_record(doc, timeline, score, mp3_bytes))
            report["tracks"].append(
                {
                    "number": doc.number,
                    "title": doc.title,
                    "card_s": doc.card_s,
                    "gap_s": GAP_S if doc.number <= 5 else 0.0,
                    "expected_file_s": doc.card_s + (GAP_S if doc.number <= 5 else 0.0),
                    "duration_s": mastered["duration_s"],
                    "events": len(score.events),
                    "mp3_bytes": len(mp3_bytes),
                    "mp3_sha256": hashlib.sha256(mp3_bytes).hexdigest(),
                    "gain_db": mastered["gain_db"],
                    "limited_by": mastered["limited_by"],
                    "trim_db": mastered["trim_db"],
                    "integrated_shortfall_lu": mastered["integrated_shortfall_lu"],
                    "raw": mastered["raw"],
                    "limiter": mastered["limiter"],
                    "encoded": mastered["encoded"],
                }
            )
        archive = build_archive(records)
        archive_path = args.repo_root / ARCHIVE_PATH
        _write_atomic(archive_path, archive)
        cover_tmp = work / "cover.jpg"
        render_cover(cover_tmp, docs[0].palette)
        cover_path = args.repo_root / COVER_PATH
        cover_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(cover_tmp, cover_path)
        report["archive"] = {
            "path": str(archive_path),
            "bytes": len(archive),
            "sha256": hashlib.sha256(archive).hexdigest(),
        }
        report["cover"] = {
            "path": str(cover_path),
            "bytes": cover_path.stat().st_size,
            "sha256": hashlib.sha256(cover_path.read_bytes()).hexdigest(),
        }
        print(json.dumps(report, indent=2, ensure_ascii=False))
    finally:
        if args.work_dir is None and not args.keep_work:
            shutil.rmtree(work, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
