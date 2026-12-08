#!/usr/bin/env python3
"""Render Coupon Seance A-04 (Antiphons for Heavy Shoes).

Parses the album's authored track docs under ``albums/``, realizes the form, harmony, core
rhythms, and ABC heads into movement-local score events, synthesizes stereo procedural audio
at 44.1 kHz without samples, masters each track to -16 LUFS integrated (<= -1.2 dBTP true
peak) into 192 kbps MP3, writes the gzip'd offline HTML player archive, and renders a
deterministic 1024x1024 JPEG cover from the album's chosen Cover Direction A.

The trio is Sid Spindle (crooked keys and haunted electronics), Dale Rebate (electric
bass), and Vera Rosin (violin and bowed strings); there is no drummer, so the pulse comes
from tresillo and surdo bass, bow chops, iron-bell keys, and price-gun blips. The visual
family is vellum: Silt Index's contorting stain pressure bodies and Nerve Current's
separate score currents and fractures (V-02) repainted as a soft-color rave lightshow on
worn paper, per the commission's visual direction.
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
MP3_BITRATE = "192k"
TARGET_LUFS = -16.0
RAW_TP_TARGET_DBTP = -1.8

_LETTER_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
_LETTERS = "CDEFGAB"
_MODES = {
    "": (0, 2, 4, 5, 7, 9, 11),
    "m": (0, 2, 3, 5, 7, 8, 10),
    "maj": (0, 2, 4, 5, 7, 9, 11),
    "major": (0, 2, 4, 5, 7, 9, 11),
    "min": (0, 2, 3, 5, 7, 8, 10),
    "minor": (0, 2, 3, 5, 7, 8, 10),
    "dor": (0, 2, 3, 5, 7, 9, 10),
    "dorian": (0, 2, 3, 5, 7, 9, 10),
    "lyd": (0, 2, 4, 6, 7, 9, 11),
    "lydian": (0, 2, 4, 6, 7, 9, 11),
    "mix": (0, 2, 4, 5, 7, 9, 10),
    "mixolydian": (0, 2, 4, 5, 7, 9, 10),
    "phr": (0, 1, 3, 5, 7, 8, 10),
    "phrygian": (0, 1, 3, 5, 7, 8, 10),
    "phrygian dominant": (0, 1, 4, 5, 7, 8, 10),
}
_DYNAMIC_INTENSITY = {"pp": 0.15, "p": 0.25, "mp": 0.4, "mf": 0.6, "f": 0.78, "ff": 0.9}
_DYNAMIC_GAIN = {"pp": 0.35, "p": 0.5, "mp": 0.68, "mf": 0.85, "f": 1.0, "ff": 1.12}
_PART_PAN = {"keys": -0.25, "ether": -0.45, "bass": 0.0, "violin": 0.35, "bowed": 0.15}
_PART_REGISTER = {
    "keys": (60, 84),
    "ether": (65, 88),
    "bass": (36, 57),
    "violin": (62, 88),
    "bowed": (50, 72),
}
_SIDES = {1: "A", 2: "A", 3: "B", 4: "B"}
_AXES = {1: "diagonal", 2: "orbital", 3: "radial", 4: "depth"}


@dataclasses.dataclass(frozen=True)
class Chord:
    """Parsed chord symbol with root, intervals above root, and bass pitch class."""

    name: str
    root: int
    intervals: tuple[int, ...]
    bass: int

    def pcs(self) -> tuple[int, ...]:
        """Return pitch classes of the chord tones."""
        return tuple((self.root + i) % 12 for i in (0, *self.intervals))


@dataclasses.dataclass(frozen=True)
class FormRow:
    """One row of a track's Form table."""

    name: str
    bars: int | None
    seconds: float | None
    meter: str
    texture: str
    tempo_bpm: float | None = None
    open_space: str = ""


@dataclasses.dataclass(frozen=True)
class Bar:
    """One metered bar on a track timeline."""

    index: int
    section: str
    local: int
    meter: str
    eighths: float
    start: float
    unit: float
    chords: tuple[Chord | None, ...]

    @property
    def dur(self) -> float:
        """Return the bar duration in seconds."""
        return self.eighths * self.unit

    @property
    def end(self) -> float:
        """Return the bar end time in seconds."""
        return self.start + self.dur

    @property
    def primary_chord(self) -> Chord | None:
        """Return the first non-None chord in the bar, or None for N.C."""
        for chord in self.chords:
            if chord is not None:
                return chord
        return None

    def chord_at(self, fraction: float) -> Chord | None:
        """Return the chord sounding at a 0..1 fraction through the bar."""
        if not self.chords:
            return None
        slot = min(len(self.chords) - 1, int(fraction * len(self.chords)))
        return self.chords[slot] or self.primary_chord


@dataclasses.dataclass(frozen=True)
class Span:
    """One section span in movement-local seconds."""

    name: str
    start: float
    end: float
    mode: str
    intensity: float
    texture: str
    open_space: str = ""


@dataclasses.dataclass(frozen=True)
class Ev:
    """One realized score event."""

    part: str
    kind: str
    time: float
    duration: float
    midi: float
    velocity: float
    pan: float
    voice: str


@dataclasses.dataclass(frozen=True)
class TrackDoc:
    """Parsed track document metadata and musical structures."""

    number: int
    title: str
    key: str
    meter: str
    quarter_bpm: float
    card_s: int
    form: tuple[FormRow, ...]
    harmony: dict[str, list[tuple[Chord | None, ...]]]
    rhythm_blocks: tuple[tuple[str, int, dict[str, str]], ...]
    heads: list[dict[str, list[list[tuple[int | None, float]]]]]
    scene: str
    label: str
    palette: tuple[str, ...]


def parse_key(text: str) -> tuple[int, tuple[int, ...], dict[str, int]]:
    """Parse a key signature string into tonic pitch class, scale, and letter offsets."""
    cleaned = text.strip()
    match = re.match(r"^([A-G])([#b]?)\s*(.*)$", cleaned)
    if not match:
        return 0, _MODES["major"], {}
    letter, accidental, mode = match.group(1), match.group(2), match.group(3).strip().lower()
    intervals = _MODES.get(mode, _MODES["major"])
    tonic = (_LETTER_PC[letter] + {"#": 1, "b": -1, "": 0}[accidental]) % 12
    scale = tuple((tonic + step) % 12 for step in intervals)
    start = _LETTERS.index(letter)
    signature: dict[str, int] = {}
    for degree, pc in enumerate(scale):
        name = _LETTERS[(start + degree) % 7]
        offset = (pc - _LETTER_PC[name] + 6) % 12 - 6
        if offset:
            signature[name] = offset
    return tonic, scale, signature


def parse_chord(symbol: str) -> Chord | None:
    """Parse any chord token into a Chord, or None for N.C."""
    if not symbol or symbol.upper() in ("N.C.", "NC"):
        return None
    body, slash, bass_text = symbol.partition("/")
    match = re.match(r"^([A-G])([#b]?)(.*)$", body)
    if not match:
        return None
    root = (_LETTER_PC[match.group(1)] + {"#": 1, "b": -1, "": 0}[match.group(2)]) % 12
    qual = match.group(3)
    if qual == "5":
        intervals: list[int] = [7]
    elif "dim" in qual:
        intervals = [3, 6, 9]
    elif "m7b5" in qual:
        intervals = [3, 6, 10]
    elif qual.startswith("m") and not qual.startswith("maj"):
        intervals = [3, 7]
        if "9" in qual or "11" in qual or "7" in qual:
            intervals.append(10)
        if "6" in qual:
            intervals.append(9)
        if "9" in qual or "11" in qual:
            intervals.append(2)
    else:
        intervals = [5 if "sus" in qual else 4, 8 if "#5" in qual else 7]
        if "maj" in qual:
            intervals.append(11)
            if "9" in qual or "13" in qual:
                intervals.append(2)
        elif any(k in qual for k in ("7", "9", "11", "13", "alt")):
            intervals.append(10)
        elif "6" in qual:
            intervals.append(9)
        if "#11" in qual:
            intervals.append(6)
        elif ("9" in qual or "13" in qual) and 2 not in intervals:
            intervals.append(2)
        if "b9" in qual:
            intervals.append(1)
        if "#9" in qual:
            intervals.append(3)
    bass = root
    if slash:
        bm = re.match(r"^([A-G])([#b]?)$", bass_text)
        if bm:
            bass = (_LETTER_PC[bm.group(1)] + {"#": 1, "b": -1, "": 0}[bm.group(2)]) % 12
    return Chord(symbol, root, tuple(intervals), bass)


def _fenced(text: str, tag: str) -> list[str]:
    return re.findall(rf"^```{tag}\s*\n(.*?)^```", text, re.S | re.M)


def _section_body(text: str, heading: str) -> str:
    match = re.search(rf"^###\s+{re.escape(heading)}\s*$", text, re.M)
    if not match:
        return ""
    rest = text[match.end() :]
    nxt = re.search(r"^#{2,3}\s", rest, re.M)
    return rest[: nxt.start()] if nxt else rest


def _parse_form(text: str) -> tuple[FormRow, ...]:
    rows: list[FormRow] = []
    for line in _section_body(text, "Form").splitlines():
        stripped = line.strip()
        if not stripped.startswith("|") or set(stripped) <= set("|-: "):
            continue
        cells = [c.strip() for c in stripped.strip("|").split("|")]
        if cells[0] == "Section":
            continue
        name, bars_s, meter_s, texture = cells[0], cells[1], cells[2], cells[3]
        open_space = cells[4] if len(cells) > 4 else ""
        meter_clean = meter_s.partition("@")[0].strip()
        tempo_bpm = None
        tempo_m = re.search(r"@\s*1/(\d+)=(\d+(?:\.\d+)?)", meter_s)
        if tempo_m:
            tempo_bpm = float(tempo_m.group(2)) * (4.0 / int(tempo_m.group(1)))
        if bars_s.endswith("s"):
            rows.append(FormRow(name, None, float(bars_s[:-1]), "free", texture, None, open_space))
        else:
            rows.append(
                FormRow(name, int(bars_s), None, meter_clean, texture, tempo_bpm, open_space)
            )
    return tuple(rows)


def _parse_harmony(text: str) -> dict[str, list[tuple[Chord | None, ...]]]:
    rows: dict[str, list[tuple[Chord | None, ...]]] = {}
    aliases: dict[str, str] = {}
    current: str | None = None
    previous: tuple[Chord | None, ...] = (None,)
    for raw in "\n".join(_fenced(text, "chords")).splitlines():
        line = raw.strip()
        if not line:
            continue
        alias = re.match(r"^([A-Za-z]\w*)\s*=\s*([A-Za-z]\w*)\s*$", line)
        if alias:
            aliases[alias.group(1)] = alias.group(2)
            current = None
            continue
        if not line.startswith("|"):
            m = re.match(r"^([A-Za-z]\w*)\s*(\|.*)$", line)
            if not m:
                continue
            current, cells = m.group(1), m.group(2)
            rows.setdefault(current, [])
        else:
            cells = line
        if current is None:
            continue
        segments = [seg.strip() for seg in cells.split("|")]
        if segments and not segments[0]:
            segments = segments[1:]
        if segments and not segments[-1]:
            segments = segments[:-1]
        for seg in segments:
            if seg == "%":
                bar_chords = previous
            else:
                tokens = seg.split()
                bar_chords = tuple(parse_chord(tok) for tok in tokens) or (None,)
            rows[current].append(bar_chords)
            previous = bar_chords
    for alias, target in aliases.items():
        rows[alias] = list(rows.get(target, []))
    return rows


def _parse_rhythm_blocks(text: str) -> tuple[tuple[str, int, dict[str, str]], ...]:
    """Parse every rhythm fence into (meter, step denominator, rows) blocks."""
    blocks: list[tuple[str, int, dict[str, str]]] = []
    for block in _fenced(text, "rhythm"):
        # A fence may hold several meter groups separated by blank lines.
        groups = re.split(r"\n\s*\n", block.strip())
        for group in groups:
            meter_m = re.search(r"meter:\s*(\d+/\d+)", group)
            step_m = re.search(r"step:\s*1/(\d+)", group)
            rows: dict[str, str] = {}
            for line in group.splitlines():
                stripped = line.strip()
                if not stripped or stripped.startswith("meter:"):
                    continue
                m = re.match(r"^([^|]+?)\s*\|(.*)\|\s*$", stripped)
                if m:
                    name = m.group(1).strip().lower()
                    rows[name] = "".join(c for c in m.group(2) if c in "xXo-.")
            if rows:
                blocks.append(
                    (
                        meter_m.group(1) if meter_m else "",
                        int(step_m.group(1)) if step_m else 8,
                        rows,
                    )
                )
    return tuple(blocks)


_ABC_NOTE_RE = re.compile(r"(\^\^|\^|__|_|=)?([A-Ga-gzZ])([,']*)(\d*(?:/\d+)?)")


def _abc_midi(letter: str, marks: str, accidental: str, signature: dict[str, int]) -> int:
    midi = _LETTER_PC[letter.upper()] + (60 if letter.isupper() else 72)
    midi += 12 * (marks.count("'") - marks.count(","))
    if accidental:
        midi += {"^": 1, "^^": 2, "_": -1, "__": -2, "=": 0}[accidental]
    else:
        midi += signature.get(letter.upper(), 0)
    return max(24, min(96, midi))


def _parse_abc_head(block: str) -> dict[str, list[list[tuple[int | None, float]]]]:
    headers: dict[str, str] = {}
    voices_raw: dict[str, list[str]] = {}
    current_voice = "main"
    in_body = False
    for raw in block.splitlines():
        line = raw.strip()
        if not line or line.startswith("%"):
            continue
        fm = re.match(r"^([A-Za-z]):\s*(.*)$", line)
        if fm and not in_body:
            k, v = fm.group(1), fm.group(2).strip()
            headers[k] = v
            if k == "K":
                in_body = True
            continue
        if fm and fm.group(1) == "V":
            current_voice = fm.group(2).split()[0] if fm.group(2).split() else "main"
            continue
        voices_raw.setdefault(current_voice, []).append(line)
    signature = parse_key(headers.get("K", "C"))[2]
    meter_s = headers.get("M", "4/4")
    num, den = (int(x) for x in meter_s.split("/"))
    bar_eighths = num * 8.0 / den
    parsed: dict[str, list[list[tuple[int | None, float]]]] = {}
    for vname, lines in voices_raw.items():
        text = " ".join(lines).replace("|]", "|").replace("|:", "|").replace(":|", "|")
        text = re.sub(r"\"[^\"]*\"|![^!]*!|\{[^}]*\}", "", text)
        bars: list[list[tuple[int | None, float]]] = []
        for chunk in text.split("|"):
            if not chunk.strip():
                continue
            notes: list[tuple[int | None, float]] = []
            for m in _ABC_NOTE_RE.finditer(chunk):
                acc, letter, marks, length_s = m.groups()
                if not length_s:
                    mult = 1.0
                elif "/" in length_s:
                    p0, _, p1 = length_s.partition("/")
                    n0 = float(p0) if p0 else 1.0
                    n1 = float(p1) if p1 else 2.0
                    mult = n0 / n1
                else:
                    mult = float(length_s)
                if letter == "Z":
                    notes.append((None, bar_eighths * mult))
                elif letter.lower() == "z":
                    notes.append((None, mult))
                else:
                    notes.append((_abc_midi(letter, marks, acc or "", signature), mult))
            if notes:
                bars.append(notes)
        if bars:
            parsed[vname] = bars
    return parsed


def load_track_doc(path: Path) -> TrackDoc:
    """Parse one track Markdown file into a TrackDoc."""
    text = path.read_text(encoding="utf-8")
    number = int(re.search(r"^number = (\d+)", text, re.M).group(1))
    title = re.search(r'^title = "(.+)"', text, re.M).group(1)
    key = re.search(r'^key = "(.+)"', text, re.M).group(1)
    meter = re.search(r'^meter = "(.+)"', text, re.M).group(1)
    tempo = re.search(r'^tempo = "(\d+)/(\d+)=(\d+(?:\.\d+)?)"', text, re.M)
    note_val = int(tempo.group(1)) / int(tempo.group(2))
    quarter_bpm = float(tempo.group(3)) * note_val / 0.25
    length_m = re.search(r'^length = "(\d+):(\d+)"', text, re.M)
    card_s = int(length_m.group(1)) * 60 + int(length_m.group(2))
    heads = [_parse_abc_head(b) for b in _fenced(text, "abc")]
    scene_body = _section_body(text, "Scene")
    scene = re.search(r"\*\*Scene:\*\*\s*(\S+)", scene_body).group(1).strip("`")
    label = re.search(r"\*\*Label:\*\*\s*(.+)", scene_body).group(1).strip()
    pal_line = re.search(r"\*\*Palette:\*\*(.+)", scene_body).group(1)
    pal = re.findall(r"#[0-9a-fA-F]{6}", pal_line)
    if len(pal) != 6:
        raise ValueError(f"{path.name}: scene palette needs six colors, got {pal}")
    return TrackDoc(
        number=number,
        title=title,
        key=key,
        meter=meter,
        quarter_bpm=quarter_bpm,
        card_s=card_s,
        form=_parse_form(text),
        harmony=_parse_harmony(text),
        rhythm_blocks=_parse_rhythm_blocks(text),
        heads=heads,
        scene=scene,
        label=label,
        palette=tuple(pal),
    )


def _section_mode(name: str) -> str:
    low = name.lower()
    if low.startswith(("intro", "chant", "bell", "kotekan")):
        return "intro"
    if low.startswith(("a", "trance", "gong1", "gong2", "carnival")):
        return "head"
    if low.startswith(("b", "lift", "batucada", "bembe", "hemiola", "summit")):
        return "bridge"
    if low.startswith(("out", "gongout", "reliquary", "ison")):
        return "release"
    return "open"


def _section_intensity(texture: str) -> float:
    marks = re.findall(r"\b(pp|mp|mf|ff|p|f)\b", texture)
    if not marks:
        return 0.55
    return (_DYNAMIC_INTENSITY[marks[0]] + _DYNAMIC_INTENSITY[marks[-1]]) / 2


def build_timeline(doc: TrackDoc) -> tuple[list[Bar], list[Span]]:
    """Build metered bars and section spans across the track's duration."""
    unit = 30.0 / doc.quarter_bpm
    bars: list[Bar] = []
    spans: list[Span] = []
    clock = 0.0
    bar_idx = 0
    for row in doc.form:
        mode = _section_mode(row.name)
        intensity = _section_intensity(row.texture)
        if row.bars is None:
            dur = float(row.seconds or 0.0)
            spans.append(
                Span(row.name, clock, clock + dur, mode, intensity, row.texture, row.open_space)
            )
            clock += dur
            continue
        row_unit = 30.0 / row.tempo_bpm if row.tempo_bpm else unit
        num, den = (int(x) for x in row.meter.split("/"))
        eighths = num * 8.0 / den
        chords_list = doc.harmony.get(row.name, [(None,)] * row.bars)
        start = clock
        for local in range(row.bars):
            chords = chords_list[local % len(chords_list)] if chords_list else (None,)
            bars.append(Bar(bar_idx, row.name, local, row.meter, eighths, clock, row_unit, chords))
            clock += eighths * row_unit
            bar_idx += 1
        spans.append(Span(row.name, start, clock, mode, intensity, row.texture, row.open_space))
    if spans and spans[-1].end < doc.card_s:
        spans[-1] = dataclasses.replace(spans[-1], end=float(doc.card_s))
    return bars, spans


def _near_midi(pc: int, lo: int, hi: int) -> int:
    cands = [m for m in range(lo, hi + 1) if m % 12 == pc]
    if not cands:
        cands = [m for m in range(lo - 12, hi + 13) if m % 12 == pc]
    mid = (lo + hi) / 2
    return min(cands, key=lambda m: abs(m - mid))


# Section plans: (head index or None, flags). Flags name the written behaviors the
# arrangement must keep: rhythm rows per part, drones, chops, solos, and entries.
_PLANS: dict[tuple[int, str], tuple[int | None, frozenset[str]]] = {
    (1, "Chant"): (0, frozenset({"organum", "bass-late"})),
    (1, "Lift"): (None, frozenset({"bass-rhythm", "keys-rhythm", "blips", "bow-chop"})),
    (1, "A1"): (1, frozenset({"bass-rhythm", "keys-rhythm", "blips", "bow-chop"})),
    (1, "B1"): (2, frozenset({"bass-rhythm", "keys-rhythm", "theremin", "bow-chop"})),
    (1, "A2"): (1, frozenset({"bass-rhythm", "bass-octaves", "keys-rhythm", "blips", "bow-chop"})),
    (1, "Solo1"): (None, frozenset({"bass-rhythm", "keys-comp", "bow-chop", "blips"})),
    (1, "Reliquary"): (0, frozenset({"organum", "bass-growl"})),
    (1, "B2"): (2, frozenset({"bass-rhythm", "keys-rhythm", "theremin", "bow-chop"})),
    (1, "Solo2"): (None, frozenset({"bass-rhythm", "keys-rhythm", "bow-chop", "blips"})),
    (1, "A3"): (1, frozenset({"bass-rhythm", "keys-rhythm", "blips", "bow-fifths"})),
    (1, "Out"): (None, frozenset({"bass-rhythm", "bow-chop", "sparks"})),
    (2, "Intro"): (None, frozenset({"bass-rhythm", "intro-entries"})),
    (2, "A1"): (0, frozenset({"bass-rhythm", "ison-drone", "blips"})),
    (2, "A2"): (0, frozenset({"bass-rhythm", "bass-octaves", "ison-drone", "theremin"})),
    (2, "B1"): (1, frozenset({"bass-rhythm", "keys-rhythm", "bow-chop"})),
    (2, "Solo1"): (None, frozenset({"bass-rhythm", "bow-chop", "keys-comp"})),
    (2, "A3"): (0, frozenset({"bass-rhythm", "ison-drone", "blips", "clipped"})),
    (2, "B2"): (1, frozenset({"bass-rhythm", "keys-rhythm", "bow-chop"})),
    (2, "A4"): (0, frozenset({"bass-rhythm", "ison-drone", "blips", "vamp"})),
    (2, "Out"): (None, frozenset({"bass-rhythm", "bow-fifths", "keys-comp"})),
    (3, "Bell"): (None, frozenset({"bell", "bass-late"})),
    (3, "Trance1"): (0, frozenset({"bass-rhythm", "bow-fifths", "bell"})),
    (3, "Trance2"): (0, frozenset({"bass-rhythm", "bass-double", "bow-fifths", "theremin"})),
    (3, "Hemiola"): (None, frozenset({"dub", "bell-sparse"})),
    (3, "Bembe1"): (1, frozenset({"bass-rhythm", "bow-chop", "blips", "keys-comp"})),
    (3, "Solo1"): (None, frozenset({"bass-rhythm", "bell", "bow-chop"})),
    (3, "Solo2"): (None, frozenset({"bass-rhythm", "bell", "bow-chop"})),
    (3, "Bembe2"): (1, frozenset({"bass-rhythm", "bass-tenths", "bow-chop", "blips"})),
    (3, "TranceBembe"): (0, frozenset({"bass-rhythm", "bow-chop", "theremin", "blips"})),
    (3, "Out"): (None, frozenset({"bell", "bass-rhythm", "strip"})),
    (4, "Kotekan"): (0, frozenset({"hocket", "pizz-late"})),
    (4, "Gong1"): (0, frozenset({"hocket", "gong-bass"})),
    (4, "Batucada"): (None, frozenset({"bass-rhythm", "kotekan-rhythm", "violin-accents"})),
    (4, "Carnival1"): (1, frozenset({"bass-rhythm", "kotekan-rhythm", "blips"})),
    (4, "Solo1"): (None, frozenset({"bass-rhythm", "kotekan-rhythm"})),
    (4, "Gong2"): (0, frozenset({"hocket", "bass-rhythm"})),
    (4, "Solo2"): (None, frozenset({"bass-rhythm", "kotekan-rhythm"})),
    (4, "Carnival2"): (1, frozenset({"bass-rhythm", "bass-tenths", "kotekan-rhythm", "blips"})),
    (4, "Summit"): (None, frozenset({"bass-rhythm", "collective-hocket"})),
    (4, "GongOut"): (None, frozenset({"gong-out"})),
}

# Solo assignments: (part, first bar, last bar exclusive) within the section.
_SOLOS: dict[tuple[int, str], tuple[tuple[str, int, int], ...]] = {
    (1, "Solo1"): (("bass", 0, 16), ("keys", 16, 32)),
    (1, "Solo2"): (("violin", 0, 8), ("ether", 8, 16), ("violin", 16, 24), ("ether", 24, 32)),
    (2, "Solo1"): (("keys", 0, 12), ("ether", 12, 24), ("violin", 24, 48)),
    (2, "B2"): (("bass", 8, 16),),
    (3, "Solo1"): (("violin", 0, 24),),
    (3, "Solo2"): (("keys", 0, 12), ("ether", 12, 24)),
    (4, "Solo1"): (("bass", 0, 12), ("keys", 12, 24)),
    (4, "Solo2"): (("violin", 0, 12), ("ether", 12, 24)),
}


def realize_track(doc: TrackDoc) -> tuple[list[Bar], list[Span], list[Ev]]:
    """Realize an Antiphons for Heavy Shoes TrackDoc into movement-local events.

    Written heads state on violin and crooked keys (the chant as bowed organum, the
    kotekan head as its two hocket voices); core rhythm rows drive bass, keys, blips,
    bell, and bow chops slot for slot; open-space solos improvise deterministically
    over the section harmony in the named bars. Quiet entries stay quiet: parts enter
    only where the form text brings them in.
    """
    bars, spans = build_timeline(doc)
    events: list[Ev] = []
    rng = random.Random(f"cs4:{doc.number}:{doc.title}")
    tonic, scale, _ = parse_key(doc.key)

    def add(
        part: str,
        kind: str,
        t: float,
        dur: float,
        midi: float,
        vel: float,
        voice: str = "",
    ) -> None:
        if t < 0 or t >= doc.card_s or dur <= 0:
            return
        end = min(t + dur, float(doc.card_s) - 0.02)
        if end <= t:
            return
        events.append(
            Ev(
                part,
                kind,
                round(t, 4),
                round(end - t, 4),
                float(midi),
                min(0.95, max(0.06, vel)),
                _PART_PAN[part],
                voice,
            )
        )

    def emit_head(
        sec_bars: list[Bar],
        head: dict[str, list[list[tuple[int | None, float]]]],
        assignments: tuple[tuple[str, str, str, int, float], ...],
        gate: float = 0.88,
    ) -> None:
        """Emit a written head; assignments are (abc voice, part, kind, transpose, vel)."""
        for voice_name, part, kind, transpose, vel in assignments:
            head_bars = head.get(voice_name) or head.get("main") or []
            if not head_bars:
                continue
            for idx, bar in enumerate(sec_bars):
                if bar.primary_chord is None:
                    continue
                cursor = bar.start
                for midi, eighths in head_bars[idx % len(head_bars)]:
                    dur = eighths * bar.unit
                    if midi is not None:
                        add(part, kind, cursor, dur * gate, midi + transpose, vel, "head")
                    cursor += dur

    def solo_line(sec_bars: list[Bar], part: str, vel: float) -> None:
        """Improvise a breath-gapped line for `part` over the section's bars."""
        lo, hi = _PART_REGISTER[part]
        degree = rng.randrange(len(scale))
        for bar in sec_bars:
            chord = bar.primary_chord
            if chord is None:
                continue
            pcs = sorted(set(scale) | set(chord.pcs()))
            steps = max(2, int(bar.eighths))
            for step in range(steps):
                if bar.local % 4 == 3 and step >= steps - 2:
                    continue  # breath gap at each four-bar phrase end
                if rng.random() < 0.22:
                    continue
                degree = (degree + rng.choice((-2, -1, 1, 2, 3))) % len(pcs)
                midi = _near_midi(pcs[degree], lo, hi)
                t = bar.start + step * bar.unit
                kind = {"ether": "theremin", "violin": "bow", "keys": "tine"}.get(part, "note")
                add(part, kind, t, bar.unit * rng.choice((0.9, 1.4, 1.9)), midi, vel, "solo")

    def rhythm_block(meter: str) -> tuple[int, dict[str, str]]:
        for block_meter, step, rows in doc.rhythm_blocks:
            if block_meter == meter:
                return step, rows
        if doc.rhythm_blocks:
            _, step, rows = doc.rhythm_blocks[0]
            return step, rows
        return 8, {}

    def rhythm_hits(bar: Bar, row_name: str) -> list[tuple[float, str, float]]:
        """Return (time, mark, slot seconds) for one rhythm row in one bar."""
        step, rows = rhythm_block(bar.meter)
        row = rows.get(row_name, "")
        if not row:
            return []
        slots = max(1, round(bar.eighths * step / 8.0))
        slot_dur = bar.dur / slots
        hits = []
        for slot in range(slots):
            mark = row[(bar.local * slots + slot) % len(row)]
            if mark in "xXo-":
                hits.append((bar.start + slot * slot_dur, mark, slot_dur))
        return hits

    by_sec: dict[str, list[Bar]] = {}
    for bar in bars:
        by_sec.setdefault(bar.section, []).append(bar)

    for span in spans:
        sec_bars = by_sec.get(span.name, [])
        marks = re.findall(r"\b(pp|mp|mf|ff|p|f)\b", span.texture)
        gain = _DYNAMIC_GAIN.get(marks[-1], 0.8) if marks else 0.8
        if marks and marks[0] != marks[-1]:
            gain = (_DYNAMIC_GAIN[marks[0]] + _DYNAMIC_GAIN[marks[-1]]) / 2
        head_idx, flags = _PLANS.get((doc.number, span.name), (None, frozenset({"bass-rhythm"})))

        # Free-time Ison: bowed drone, rubato lament, sub-bass pedal.
        if not sec_bars:
            dur = span.end - span.start
            add("bowed", "bow", span.start, dur * 0.98, _near_midi(tonic, 43, 55), 0.5, "ison")
            add(
                "bowed",
                "bow",
                span.start,
                dur * 0.98,
                _near_midi((tonic + 7) % 12, 50, 62),
                0.34,
                "ison-fifth",
            )
            add("bass", "note", span.start, dur * 0.9, _near_midi(tonic, 31, 43), 0.55, "sub-ison")
            cursor = span.start + 0.4
            degree = 4
            while cursor < span.end - 1.2:
                degree = (degree + rng.choice((-2, -1, 1, 2))) % len(scale)
                note_dur = rng.choice((1.6, 2.2, 3.0))
                add(
                    "violin",
                    "bow",
                    cursor,
                    note_dur,
                    _near_midi(scale[degree], 67, 86),
                    0.5,
                    "lament",
                )
                cursor += note_dur * rng.choice((0.75, 0.9, 1.05))
            continue

        # Written heads.
        if head_idx is not None and head_idx < len(doc.heads):
            head = doc.heads[head_idx]
            if "organum" in flags:
                emit_head(
                    sec_bars,
                    head,
                    (
                        ("main", "violin", "bow", 0, 0.42 * gain),
                        ("main", "bowed", "bow", -7, 0.4 * gain),
                    ),
                    gate=0.96,
                )
            elif "hocket" in flags:
                emit_head(
                    sec_bars,
                    head,
                    (
                        ("KEYS", "keys", "tine", 0, 0.55 * gain),
                        ("ELEC", "ether", "blip", 0, 0.5 * gain),
                    ),
                    gate=0.8,
                )
                if doc.number == 4 and span.name == "Gong1":
                    emit_head(
                        sec_bars, head, (("KEYS", "violin", "bow", 12, 0.4 * gain),), gate=0.9
                    )
            elif doc.number == 3 and span.name in ("Trance1", "Trance2"):
                # Call-and-response: violin calls, keys answer on alternate bars.
                emit_head(sec_bars[0::2], head, (("main", "violin", "bow", 0, 0.58 * gain),))
                emit_head(sec_bars[1::2], head, (("main", "keys", "tine", 0, 0.52 * gain),))
            else:
                gate = 0.62 if "clipped" in flags else 0.88
                emit_head(
                    sec_bars,
                    head,
                    (
                        ("main", "violin", "bow", 0, 0.6 * gain),
                        ("main", "keys", "tine", 0, 0.42 * gain),
                    ),
                    gate=gate,
                )
                if doc.number == 4 and span.name.startswith("Carnival"):
                    emit_head(
                        sec_bars, head, (("main", "violin", "bow", 12, 0.34 * gain),), gate=gate
                    )

        # Open-space solos in their named bars.
        solo_parts: set[str] = set()
        for part, first, last in _SOLOS.get((doc.number, span.name), ()):
            solo_parts.add(part)
            solo_line(sec_bars[first:last], part, 0.62 * gain)

        for bar in sec_bars:
            chord = bar.primary_chord
            if chord is None:
                continue
            pcs = chord.pcs()
            strip = 1.0
            if "strip" in flags:
                strip = max(0.25, 1.0 - 0.75 * bar.local / max(1, len(sec_bars) - 1))
            if "gong-out" in flags:
                decay = max(0.12, 1.0 - bar.local / max(1, len(sec_bars)))
                if bar.local % 2 == 0:
                    add(
                        "bass",
                        "gong",
                        bar.start,
                        bar.dur * 1.9,
                        _near_midi(chord.bass, 30, 42),
                        0.62 * decay,
                        "gong-bloom",
                    )
                if bar.local >= 4 and bar.local % 2 == 1:
                    add(
                        "violin",
                        "harmonic",
                        bar.start + bar.unit * 2,
                        bar.dur * 0.7,
                        _near_midi(pcs[-1], 74, 88),
                        0.3 * decay,
                        "harmonic-reply",
                    )
                    add(
                        "keys",
                        "tine",
                        bar.start + bar.unit * 4,
                        bar.dur * 0.5,
                        _near_midi(pcs[0], 66, 80),
                        0.28 * decay,
                        "tine-reply",
                    )
                continue
            if "intro-entries" in flags and doc.number == 2:
                if bar.local >= 4 and bar.local % 4 == 0:
                    add(
                        "bowed",
                        "bow",
                        bar.start,
                        bar.dur * 3.8,
                        _near_midi(tonic, 43, 55),
                        0.5,
                        "ison-entry",
                    )
                    add(
                        "ether",
                        "theremin",
                        bar.start + bar.unit,
                        bar.dur * 2.5,
                        _near_midi(scale[4], 72, 84),
                        0.36,
                        "drone-entry",
                    )
                if bar.local >= 8:
                    for i, pc in enumerate(pcs[:3]):
                        add(
                            "keys",
                            "tine",
                            bar.start + i * bar.unit,
                            bar.unit * 1.6,
                            _near_midi(pc, 62, 78),
                            0.44 * gain,
                            "keys-entry",
                        )
            if "bass-late" in flags:
                entry = 4
                if bar.local >= entry and bar.local % 2 == 0:
                    kind = "thumb" if doc.number == 3 else "note"
                    add(
                        "bass",
                        kind,
                        bar.start,
                        bar.dur * 1.8,
                        _near_midi(chord.bass, 33, 45),
                        0.6 * gain,
                        "late-entry",
                    )
            if "ison-drone" in flags and bar.local % 2 == 0:
                add(
                    "bowed",
                    "bow",
                    bar.start,
                    bar.dur * 1.95,
                    _near_midi(tonic, 43, 55),
                    0.44 * gain,
                    "ison",
                )
            if "gong-bass" in flags and bar.local % 2 == 0:
                add(
                    "bass",
                    "gong",
                    bar.start,
                    bar.dur * 1.9,
                    _near_midi(chord.bass, 30, 42),
                    0.66 * gain,
                    "gong-bloom",
                )
            if "dub" in flags:
                if bar.local % 2 == 0:
                    add(
                        "bass",
                        "note",
                        bar.start,
                        bar.dur * 1.7,
                        _near_midi(chord.bass, 29, 41),
                        0.78 * gain,
                        "sub-drop",
                    )
                for step in (3, 6, 9):
                    if (bar.local + step) % 3 == 0:
                        add(
                            "ether",
                            "blip",
                            bar.start + step * bar.unit,
                            bar.unit,
                            _near_midi(pcs[step % len(pcs)], 74, 88),
                            0.42 * gain,
                            "cross-rhythm",
                        )
                if bar.local % 4 == 2:
                    add(
                        "violin",
                        "bow",
                        bar.start + bar.unit * 4,
                        bar.dur * 0.5,
                        _near_midi(pcs[-1], 70, 84),
                        0.4 * gain,
                        "dub-answer",
                    )
            if "vamp" in flags and bar.local >= 16:
                # Hijaz rave vamp: collective unison riff on chord tones.
                for step in range(int(bar.eighths)):
                    pc = pcs[(step + bar.local) % len(pcs)]
                    add(
                        "violin",
                        "bow",
                        bar.start + step * bar.unit,
                        bar.unit * 0.8,
                        _near_midi(pc, 70, 86),
                        0.55 * gain,
                        "vamp-unison",
                    )
                    add(
                        "keys",
                        "tine",
                        bar.start + step * bar.unit,
                        bar.unit * 0.8,
                        _near_midi(pc, 62, 78),
                        0.45 * gain,
                        "vamp-unison",
                    )
            if "collective-hocket" in flags:
                parts_cycle = ("keys", "ether", "violin")
                for step in range(int(bar.eighths)):
                    part = parts_cycle[(step + bar.local) % 3]
                    pc = pcs[(step * 2 + bar.local) % len(pcs)]
                    lo, hi = _PART_REGISTER[part]
                    kind = {"keys": "tine", "ether": "blip", "violin": "pizz"}[part]
                    add(
                        part,
                        kind,
                        bar.start + step * bar.unit,
                        bar.unit * 0.85,
                        _near_midi(pc, lo, hi),
                        0.55 * gain,
                        "summit-hocket",
                    )
            if "pizz-late" in flags and bar.local >= 4:
                for step in (0, 3, 6, 8):
                    add(
                        "violin",
                        "pizz",
                        bar.start + step * bar.unit,
                        bar.unit * 0.9,
                        _near_midi(pcs[step % len(pcs)], 66, 82),
                        0.44 * gain,
                        "pizz-entry",
                    )
            if "violin-accents" in flags:
                for step in (0, 4, 7):
                    add(
                        "violin",
                        "bow",
                        bar.start + step * bar.unit,
                        bar.unit * 1.6,
                        _near_midi(pcs[step % len(pcs)], 70, 86),
                        0.52 * gain,
                        "batucada-accent",
                    )
            if "sparks" in flags:
                for _ in range(3):
                    step = rng.randrange(int(bar.eighths * 2))
                    part = rng.choice(("keys", "ether"))
                    pc = rng.choice(pcs)
                    lo, hi = _PART_REGISTER[part]
                    kind = "tine" if part == "keys" else "blip"
                    add(
                        part,
                        kind,
                        bar.start + step * bar.unit / 2,
                        bar.unit * 0.8,
                        _near_midi(pc, lo, hi),
                        0.46 * gain,
                        "spark",
                    )
            if "theremin" in flags and "ether" not in solo_parts and bar.local % 2 == 0:
                add(
                    "ether",
                    "theremin",
                    bar.start + bar.unit,
                    bar.dur * 1.4,
                    _near_midi(pcs[-1], 72, 86),
                    0.38 * gain,
                    "theremin-arc",
                )
            if "keys-comp" in flags and "keys" not in solo_parts:
                for step in (0, int(bar.eighths // 2)):
                    for pc in pcs[1:4]:
                        add(
                            "keys",
                            "tine",
                            bar.start + step * bar.unit,
                            bar.unit * 2.2,
                            _near_midi(pc, 60, 76),
                            0.36 * gain,
                            "comp",
                        )
            if "bow-fifths" in flags and bar.local % 2 == 0:
                add(
                    "bowed",
                    "bow",
                    bar.start,
                    bar.dur * 1.9,
                    _near_midi(chord.bass, 43, 55),
                    0.46 * gain,
                    "fifth-floor",
                )
                add(
                    "bowed",
                    "bow",
                    bar.start,
                    bar.dur * 1.9,
                    _near_midi((chord.bass + 7) % 12, 50, 62),
                    0.38 * gain,
                    "fifth-floor",
                )

            # Core rhythm rows, slot for slot. Dale's Solo1 bars drop the rhythm row.
            bass_soloing = (
                "bass" in solo_parts and span.name == "Solo1" and bar.local < 16 and doc.number == 1
            )
            if ("bass-rhythm" in flags or "bass-growl" in flags) and not bass_soloing:
                for hit_i, (t, mark, slot_dur) in enumerate(rhythm_hits(bar, "bass")):
                    frac = (t - bar.start) / bar.dur
                    active = bar.chord_at(frac) or chord
                    if mark == "-":
                        continue
                    if mark == "o":
                        add(
                            "bass",
                            "thumb",
                            t,
                            slot_dur * 0.7,
                            _near_midi(active.bass, 36, 48),
                            0.3 * gain,
                            "ghost",
                        )
                        continue
                    pc = active.bass if hit_i % 3 == 0 else active.pcs()[hit_i % len(active.pcs())]
                    midi = _near_midi(pc, 33, 47)
                    if "bass-octaves" in flags and hit_i % 4 == 3:
                        midi += 12
                    if "bass-tenths" in flags and hit_i % 4 == 2:
                        midi = _near_midi((active.root + 4) % 12, 48, 60)
                    kind = "growl" if "bass-growl" in flags else "note"
                    vel = (0.78 if mark == "X" else 0.56) * gain * strip
                    add("bass", kind, t, slot_dur * 1.5, midi, vel, "core-rhythm")
                    if "bass-double" in flags and mark == "X":
                        add(
                            "bass",
                            "thumb",
                            t + slot_dur / 2,
                            slot_dur * 0.8,
                            midi,
                            vel * 0.7,
                            "double-thumb",
                        )
            if "keys-rhythm" in flags and "keys" not in solo_parts:
                for hit_i, (t, mark, slot_dur) in enumerate(rhythm_hits(bar, "keys")):
                    if mark == "-":
                        continue
                    active = bar.chord_at((t - bar.start) / bar.dur) or chord
                    pc = active.pcs()[(hit_i + 1) % len(active.pcs())]
                    vel = (0.62 if mark == "X" else 0.44) * gain
                    add(
                        "keys",
                        "tine",
                        t,
                        slot_dur * 1.7,
                        _near_midi(pc, 64, 82),
                        vel,
                        "steelpan-offbeat",
                    )
            if "kotekan-rhythm" in flags:
                for row_name, part, kind in (
                    ("polos", "keys", "tine"),
                    ("sangsih", "ether", "blip"),
                ):
                    if part in solo_parts:
                        continue
                    for hit_i, (t, mark, slot_dur) in enumerate(rhythm_hits(bar, row_name)):
                        if mark == "-":
                            continue
                        active = bar.chord_at((t - bar.start) / bar.dur) or chord
                        pc = active.pcs()[hit_i % len(active.pcs())]
                        lo, hi = _PART_REGISTER[part]
                        vel = (0.58 if mark == "X" else 0.42) * gain
                        add(part, kind, t, slot_dur * 1.2, _near_midi(pc, lo, hi), vel, row_name)
            if "blips" in flags and "ether" not in solo_parts:
                row = "blips" if doc.number == 1 else "keys"
                hits = rhythm_hits(bar, row)
                if doc.number != 1:
                    hits = hits[::2]
                for hit_i, (t, mark, slot_dur) in enumerate(hits):
                    if mark == "-":
                        continue
                    active = bar.chord_at((t - bar.start) / bar.dur) or chord
                    pc = active.pcs()[hit_i % len(active.pcs())]
                    vel = (0.5 if mark == "X" else 0.36) * gain
                    add("ether", "blip", t, slot_dur, _near_midi(pc, 76, 90), vel, "price-gun-iron")
            if "bell" in flags or "bell-sparse" in flags:
                for hit_i, (t, mark, slot_dur) in enumerate(rhythm_hits(bar, "bell")):
                    if mark == "-":
                        continue
                    if "bell-sparse" in flags and hit_i % 2:
                        continue
                    active = bar.chord_at((t - bar.start) / bar.dur) or chord
                    pc = active.pcs()[hit_i % len(active.pcs())]
                    part = "keys" if hit_i % 2 == 0 else "ether"
                    if part in solo_parts:
                        part = "keys" if part == "ether" else "ether"
                    vel = (0.6 if mark == "X" else 0.42) * gain * strip
                    add(part, "bell", t, slot_dur * 2.4, _near_midi(pc, 72, 88), vel, "iron-bell")
            if "bow-chop" in flags:
                hits = rhythm_hits(bar, "bow")
                if not hits:
                    hits = [
                        (bar.start + step * bar.unit, "x", bar.unit)
                        for step in range(1, int(bar.eighths), 2)
                    ]
                for hit_i, (t, mark, slot_dur) in enumerate(hits):
                    if mark == "-":
                        continue
                    active = bar.chord_at((t - bar.start) / bar.dur) or chord
                    pc = (active.bass + 7) % 12 if hit_i % 2 == 0 else active.bass
                    vel = (0.56 if mark == "X" else 0.4) * gain
                    add("bowed", "chop", t, slot_dur * 1.1, _near_midi(pc, 50, 64), vel, "bow-chop")

    events.sort(key=lambda e: (e.time, e.part, e.midi))
    return bars, spans, events


def _hz(midi: float) -> float:
    return 440.0 * (2.0 ** ((midi - 69.0) / 12.0))


def _bandpass(noise: np.ndarray, low: float, high: float) -> np.ndarray:
    """Crude deterministic band-limiting by FFT masking (small one-shots only)."""
    if len(noise) < 8:
        return noise
    spectrum = np.fft.rfft(noise)
    freqs = np.fft.rfftfreq(len(noise), 1.0 / SAMPLE_RATE)
    spectrum[(freqs < low) | (freqs > high)] = 0
    return np.fft.irfft(spectrum, len(noise)).astype(np.float32)


def synthesize_track(events: list[Ev], card_s: int, has_gap: bool, track_num: int) -> np.ndarray:
    """Synthesize movement events into a 44.1 kHz stereo float32 buffer."""
    music_n = round(card_s * SAMPLE_RATE)
    total_n = music_n + (round(GAP_S * SAMPLE_RATE) if has_gap else 0)
    buf = np.zeros((total_n, 2), dtype=np.float32)
    rng = np.random.default_rng(20261205 + track_num * 101)

    for ev in events:
        start = round(ev.time * SAMPLE_RATE)
        if start >= music_n:
            continue
        tail = 0.25
        if ev.kind in ("gong", "bell"):
            tail = 1.6
        dur = min(ev.duration + tail, 6.0)
        n = min(int(dur * SAMPLE_RATE), music_n - start)
        if n <= 0:
            continue
        t = np.arange(n, dtype=np.float32) / SAMPLE_RATE
        f0 = _hz(ev.midi)
        w = 2.0 * np.pi * f0 * t
        if ev.part == "bass":
            if ev.kind == "gong":
                sig = (
                    np.sin(w) * np.exp(-t / 1.5)
                    + 0.4 * np.sin(2.76 * w) * np.exp(-t / 0.7)
                    + 0.22 * np.sin(5.4 * w) * np.exp(-t / 0.35)
                )
                env = np.clip(t / 0.01, 0, 1)
                mono = sig * env * (ev.velocity * 0.72)
            elif ev.kind == "thumb":
                sig = np.sin(w) * np.exp(-t / 0.16) + 0.3 * np.sin(2 * w) * np.exp(-t / 0.08)
                env = np.clip(t / 0.004, 0, 1) * np.clip((dur - t) / 0.05, 0, 1)
                mono = sig * env * (ev.velocity * 0.66)
            else:
                drive = 2.2 if ev.kind == "growl" else 1.15
                raw = (
                    np.sin(w) * np.exp(-t / 0.65)
                    + 0.5 * np.sin(2 * w) * np.exp(-t / 0.38)
                    + 0.28 * np.sin(3 * w) * np.exp(-t / 0.2)
                    + 0.12 * np.sin(4 * w) * np.exp(-t / 0.12)
                )
                sig = np.tanh(raw * drive) / math.tanh(drive)
                env = np.clip(t / 0.005, 0, 1) * np.clip((dur - t) / 0.07, 0, 1)
                mono = sig * env * (ev.velocity * 0.74)
        elif ev.part == "keys":
            if ev.kind == "bell":
                sig = (
                    np.sin(w) * np.exp(-t / 0.9)
                    + 0.55 * np.sin(2.74 * w) * np.exp(-t / 0.5)
                    + 0.3 * np.sin(5.43 * w) * np.exp(-t / 0.25)
                    + 0.16 * np.sin(8.21 * w) * np.exp(-t / 0.12)
                )
                mono = sig * np.clip(t / 0.002, 0, 1) * (ev.velocity * 0.4)
            else:
                # Crooked tine / steelpan bark: bright inharmonic partials, fast decay.
                sig = (
                    np.sin(w) * np.exp(-t / 0.55)
                    + 0.45 * np.sin(2.99 * w) * np.exp(-t / 0.28)
                    + 0.22 * np.sin(4.16 * w) * np.exp(-t / 0.16)
                    + 0.1 * np.sin(6.3 * w) * np.exp(-t / 0.09)
                )
                env = np.clip(t / 0.003, 0, 1) * np.clip((dur - t) / 0.1, 0, 1)
                mono = sig * env * (ev.velocity * 0.44)
        elif ev.part == "ether":
            if ev.kind == "blip":
                tone = np.sin(2.0 * np.pi * _hz(ev.midi + 12) * t) * np.exp(-t / 0.025)
                noise = _bandpass(
                    (rng.standard_normal(n) * np.exp(-t / 0.006)).astype(np.float32), 1500, 4000
                )
                mono = (0.6 * tone + 0.9 * noise) * (ev.velocity * 0.5)
            elif ev.kind == "bell":
                sig = np.sin(w) * np.exp(-t / 0.8) + 0.4 * np.sin(3.9 * w) * np.exp(-t / 0.3)
                mono = sig * np.clip(t / 0.002, 0, 1) * (ev.velocity * 0.36)
            else:
                glide = _hz(ev.midi - 3) + (f0 - _hz(ev.midi - 3)) * (1 - np.exp(-t / 0.14))
                vib = 1.0 + 0.01 * np.clip((t - 0.25) / 0.4, 0, 1) * np.sin(2 * np.pi * 5.6 * t)
                phase = 2.0 * np.pi * np.cumsum(glide * vib) / SAMPLE_RATE
                sig = np.sin(phase) + 0.08 * np.sin(2 * phase)
                env = np.clip(t / 0.18, 0, 1) * np.clip((ev.duration + 0.25 - t) / 0.25, 0, 1)
                mono = sig * env * (ev.velocity * 0.42)
        else:
            # Violin and bowed strings share a bow model; bowed sits lower and slower.
            if ev.kind == "pizz":
                sig = np.sin(w) * np.exp(-t / 0.22) + 0.35 * np.sin(2 * w) * np.exp(-t / 0.12)
                mono = sig * np.clip(t / 0.002, 0, 1) * (ev.velocity * 0.5)
            elif ev.kind == "harmonic":
                sig = np.sin(w) * np.exp(-t / 1.1) + 0.12 * np.sin(2 * w) * np.exp(-t / 0.5)
                mono = sig * np.clip(t / 0.05, 0, 1) * (ev.velocity * 0.4)
            elif ev.kind == "chop":
                noise = _bandpass(
                    (rng.standard_normal(n) * np.exp(-t / 0.05)).astype(np.float32), 900, 3600
                )
                sig = np.sin(w) * np.exp(-t / 0.14) + 0.5 * np.sin(2 * w) * np.exp(-t / 0.08)
                mono = (sig + 0.55 * noise) * np.clip(t / 0.006, 0, 1) * (ev.velocity * 0.42)
            else:
                attack = 0.14 if ev.part == "bowed" else 0.07
                vib = 1.0 + 0.006 * np.clip(t / 0.4, 0, 1) * np.sin(2 * np.pi * 5.2 * t)
                phase = 2.0 * np.pi * f0 * np.cumsum(vib) / SAMPLE_RATE
                sig = np.zeros(n, dtype=np.float64)
                for harmonic in range(1, 14):
                    if f0 * harmonic > 7500:
                        break
                    formant = 0.5 + 0.8 * math.exp(-(((f0 * harmonic - 1900) / 1000) ** 2))
                    sig += formant / harmonic**0.95 * np.sin(harmonic * phase)
                noise = _bandpass(rng.standard_normal(n).astype(np.float32), 1800, 4200)
                env = np.clip(t / attack, 0, 1) * np.clip((ev.duration + 0.12 - t) / 0.12, 0, 1)
                progress = np.clip(t / max(ev.duration, 0.01), 0, 1)
                pressure = 0.8 + 0.2 * np.sin(np.pi * progress)
                mono = (0.22 * sig + 0.04 * noise) * env * pressure * (ev.velocity * 0.9)
        mono = np.asarray(mono, dtype=np.float32)
        count = min(len(mono), music_n - start)
        if count <= 0:
            continue
        angle = (max(-1.0, min(1.0, ev.pan)) + 1.0) * (math.pi / 4.0)
        left, right = math.cos(angle), math.sin(angle)
        buf[start : start + count, 0] += mono[:count] * left
        buf[start : start + count, 1] += mono[:count] * right

    fade = min(music_n, int(0.05 * SAMPLE_RATE))
    if fade > 0:
        buf[music_n - fade : music_n] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)[:, None]
    buf[music_n:] = 0.0
    return buf


def _ffmpeg(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostdin", "-y", *args],
        check=True,
        capture_output=True,
        text=True,
    )


def _measure_raw(raw_path: Path) -> tuple[float, float]:
    stderr = _ffmpeg(
        [
            "-nostats",
            "-f",
            "f32le",
            "-ar",
            str(SAMPLE_RATE),
            "-ac",
            "2",
            "-i",
            str(raw_path),
            "-af",
            "ebur128=peak=true",
            "-f",
            "null",
            "-",
        ]
    ).stderr
    integ = re.findall(r"\bI:\s+(-?\d+\.\d+)\s+LUFS", stderr)
    summary = stderr[stderr.rfind("True peak:") :] if "True peak:" in stderr else stderr
    peak = re.search(r"Peak:\s+(-?\d+\.\d+)\s+dBFS", summary)
    return (float(integ[-1]) if integ else -20.0), (float(peak.group(1)) if peak else -6.0)


def master_and_encode_mp3(buf: np.ndarray, work: Path, prefix: str) -> bytes:
    """Normalize buffer toward -16 LUFS under -1.2 dBTP true peak and encode to 192 kbps MP3."""
    peak = float(np.max(np.abs(buf)))
    if peak > 1e-6:
        buf = (buf / peak * 0.72).astype(np.float32)
    rms = float(np.sqrt(np.mean(buf**2)) + 1e-9)
    target_rms = 10.0 ** (TARGET_LUFS / 20.0)
    scaled = np.tanh(buf * (target_rms / rms * 1.15)) * 0.80
    raw_path = work / f"{prefix}.f32"
    raw_path.write_bytes(scaled.astype("<f4").tobytes())
    lufs, tp = _measure_raw(raw_path)
    gain_db = min(TARGET_LUFS - lufs, RAW_TP_TARGET_DBTP - tp)
    mp3_path = work / f"{prefix}.mp3"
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
            str(raw_path),
            "-af",
            f"volume={gain_db:.3f}dB,alimiter=limit=0.84:attack=5:release=50:level=disabled",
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
            str(mp3_path),
        ]
    )
    return mp3_path.read_bytes()


def build_track_record(
    doc: TrackDoc, spans: list[Span], events: list[Ev], mp3_bytes: bytes
) -> dict[str, object]:
    """Build one track JSON object for window.CS4_ALBUM."""
    return {
        "number": doc.number,
        "title": doc.title,
        "side": _SIDES[doc.number],
        "scene": doc.scene,
        "scene_label": doc.label,
        "scene_axis": _AXES[doc.number],
        "key": doc.key,
        "bpm": round(doc.quarter_bpm, 2),
        "meter": doc.meter,
        "color": list(doc.palette),
        "palette": list(doc.palette),
        "duration": doc.card_s,
        "sections": [
            {
                "name": s.name,
                "start": round(s.start, 4),
                "end": round(s.end, 4),
                "mode": s.mode,
                "intensity": round(s.intensity, 3),
            }
            for s in spans
        ],
        "events": [
            {
                "part": e.part,
                "kind": e.kind,
                "time": e.time,
                "duration": e.duration,
                "midi": e.midi,
                "velocity": round(e.velocity, 3),
                "pan": round(e.pan, 3),
                "voice": e.voice,
            }
            for e in events
        ],
        "audio": "data:audio/mpeg;base64," + base64.b64encode(mp3_bytes).decode("ascii"),
    }


def build_html_archive(records: list[dict[str, object]], duration_s: int) -> bytes:
    """Wrap the album payload and offline HTML player into deterministic gzip bytes."""
    album_obj = {
        "band": "Coupon Seance",
        "title": "Antiphons for Heavy Shoes",
        "album": "A-04",
        "scope": "EP",
        "visual_group": "V-02",
        "album_duration": duration_s,
        "instrumental": True,
        "made_with": {"model": "antigravity/carbon-4", "harness": "Antigravity"},
        "rendering": "procedural synthesis of the score; no samples or human recordings",
        "tracks": records,
    }
    payload = json.dumps(album_obj, ensure_ascii=True, separators=(",", ":")).replace("</", "<\\/")
    style = (
        ":root{color-scheme:light}body{margin:0;background:#e8dec8;color:#3d3428;font:15px "
        "system-ui,sans-serif}main{max-width:880px;margin:0 auto;padding:32px 20px}"
        "h1{font-weight:500;margin:4px 0 12px}.eyebrow{color:#9e5a68;letter-spacing:.08em;"
        "text-transform:uppercase;font-size:12px;margin:0}.note{color:#6d5f4c}"
        "audio{width:100%;margin:14px 0}button{font:inherit;color:inherit;background:#ffffff55;"
        "border:1px solid #b89f82;border-radius:100px;padding:8px 14px;margin:3px;cursor:pointer}"
        "button[aria-current=true]{border-color:#e07a68}ol{padding-left:0;list-style:none}"
        "li{margin:0}#sections{margin-top:18px;color:#6d5f4c;font-size:13px}"
        "footer{margin-top:28px;color:#85765f;font-size:12px}"
    )
    script = (
        "(() => { const album = window.CS4_ALBUM;"
        " const audio = document.getElementById('player');"
        " const list = document.getElementById('tracks');"
        " const now = document.getElementById('now');"
        " const sections = document.getElementById('sections');"
        " const clock = (s) => Math.floor(s / 60) + ':' +"
        " String(Math.floor(s % 60)).padStart(2, '0');"
        " let current = -1; const buttons = [];"
        " function show(index) { current = index; const track = album.tracks[index];"
        " audio.src = track.audio;"
        " buttons.forEach((b, i) => b.setAttribute('aria-current', String(i === index)));"
        " now.textContent = track.number + '. ' + track.title + ' · ' + track.scene_label"
        " + ' · ' + track.meter + ' · ' + track.bpm + ' bpm · ' + clock(track.duration);"
        " sections.textContent = track.sections.map((sec) => sec.name + ' '"
        " + clock(sec.start)).join('  ·  '); }"
        " album.tracks.forEach((track, index) => { const li = document.createElement('li');"
        " const button = document.createElement('button'); button.type = 'button';"
        " button.textContent = String(track.number).padStart(2, '0') + ' ' + track.title;"
        " button.addEventListener('click', () => { show(index); audio.play(); });"
        " buttons.push(button); li.appendChild(button); list.appendChild(li); });"
        " audio.addEventListener('ended', () => { if (current + 1 < album.tracks.length)"
        " { show(current + 1); audio.play(); } });"
        " show(0); })();"
    )
    footer = (
        "Coupon Seance: Sid Spindle (crooked keys, haunted electronics), "
        "Dale Rebate (electric bass), Vera Rosin (violin, bowed strings). "
        "Visuals: Silt Index and Nerve Current (V-02). Mastering: The Night Operator."
    )
    page = (
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        "<title>Antiphons for Heavy Shoes — Coupon Seance</title>"
        f"<style>{style}</style></head><body><main>"
        '<p class="eyebrow">Coupon Seance · A-04</p>'
        "<h1>Antiphons for Heavy Shoes</h1>"
        '<p class="note">Procedurally synthesized tracks rendered from the score.</p>'
        '<audio id="player" controls preload="metadata"></audio><div id="now"></div>'
        '<ol id="tracks"></ol><div id="sections"></div>'
        f"<footer>{html.escape(footer)}</footer></main>"
        f"<script>window.CS4_ALBUM={payload};</script>"
        f"<script>{script}</script></body></html>"
    )
    return gzip.compress(page.encode("utf-8"), compresslevel=9, mtime=0)


def render_cover(path: Path) -> None:
    """Draw chosen Cover Direction A as a deterministic 1024x1024 JPEG.

    Direction A: on a worn, deckle-edged rag-paper sheet stained with a contorting
    tea-and-indigo blot, four pastel prism cones of coral, seafoam, magenta-rose and
    marigold cross an unpainted central arch where bowed filaments and bass-wave rings
    meet, with no text, logos or people.
    """
    from PIL import Image, ImageDraw

    size, scale = 1024, 2
    px = size * scale
    paper = (232, 222, 200)
    tea = (184, 159, 130)
    indigo = (111, 120, 154)
    coral = (224, 122, 104)
    seafoam = (100, 182, 164)
    magenta = (207, 126, 184)
    marigold = (232, 184, 86)
    ink = (84, 70, 58)

    img = Image.new("RGB", (px, px), paper)
    draw = ImageDraw.Draw(img, "RGBA")
    rng = random.Random(20261205)

    # Rag-paper grain and deckle edge.
    for _ in range(2600):
        x, y = rng.randrange(px), rng.randrange(px)
        shade = rng.choice(((216, 203, 176), (242, 234, 214), (205, 190, 160)))
        draw.line(
            [(x, y), (x + rng.randrange(4, 26), y + rng.randrange(-3, 4))], fill=shade, width=2
        )
    for edge in range(0, px, 14):
        wobble = rng.randrange(4, 20)
        draw.rectangle([edge, 0, edge + 14, wobble], fill=(214, 200, 172))
        draw.rectangle([edge, px - wobble, edge + 14, px], fill=(214, 200, 172))
        draw.rectangle([0, edge, wobble, edge + 14], fill=(214, 200, 172))
        draw.rectangle([px - wobble, edge, px, edge + 14], fill=(214, 200, 172))

    # Contorting tea-and-indigo stain blot behind the arch.
    cx, cy = int(0.46 * px), int(0.54 * px)
    for ring_i, (radius, color, alpha) in enumerate(
        ((0.42, tea, 70), (0.34, indigo, 60), (0.26, tea, 80), (0.18, indigo, 70))
    ):
        points = []
        for step in range(72):
            angle = step / 72 * 2 * math.pi
            wobble = 1 + 0.16 * math.sin(3 * angle + ring_i * 1.7) + 0.09 * math.sin(7 * angle)
            points.append(
                (
                    cx + radius * px * wobble * math.cos(angle),
                    cy + radius * px * 0.82 * wobble * math.sin(angle),
                )
            )
        draw.polygon(points, fill=(*color, alpha))

    # Four pastel prism cones crossing toward the central arch.
    apex = (int(0.5 * px), int(0.52 * px))
    cones = (
        ((0.02, 0.96), (0.30, 0.98), coral),
        ((0.98, 0.90), (0.74, 1.0), seafoam),
        ((0.04, 0.08), (0.34, 0.02), magenta),
        ((0.96, 0.14), (0.70, 0.0), marigold),
    )
    for (x0, y0), (x1, y1), color in cones:
        draw.polygon([(x0 * px, y0 * px), (x1 * px, y1 * px), apex], fill=(*color, 118))

    # Unpainted central arch: paper reserve with an ink outline.
    arch_w, arch_h = int(0.30 * px), int(0.52 * px)
    left, top = int(0.5 * px) - arch_w // 2, int(0.52 * px) - arch_h // 2
    draw.pieslice([left, top, left + arch_w, top + arch_w], 180, 360, fill=(*paper, 255))
    draw.rectangle([left, top + arch_w // 2, left + arch_w, top + arch_h], fill=(*paper, 255))
    draw.arc([left, top, left + arch_w, top + arch_w], 180, 360, fill=ink, width=7)
    draw.line([(left, top + arch_w // 2), (left, top + arch_h)], fill=ink, width=7)
    draw.line(
        [(left + arch_w, top + arch_w // 2), (left + arch_w, top + arch_h)], fill=ink, width=7
    )

    # Bowed filaments and bass-wave rings meeting inside the arch.
    for offset, color in ((-0.05, coral), (0.0, seafoam), (0.05, magenta)):
        points = []
        for step in range(61):
            frac = step / 60
            x = (0.5 + offset + 0.07 * math.sin(frac * 5.2 + offset * 20)) * px
            y = (0.30 + 0.44 * frac) * px
            points.append((x, y))
        draw.line(points, fill=(*color, 235), width=6)
    for radius, color in ((0.05, indigo), (0.09, tea), (0.13, indigo)):
        r = int(radius * px)
        draw.ellipse(
            [apex[0] - r, apex[1] - r // 2, apex[0] + r, apex[1] + r // 2],
            outline=(*color, 220),
            width=6,
        )

    img = img.convert("RGB").resize((size, size), Image.Resampling.LANCZOS)
    img.info.clear()
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, format="JPEG", quality=92, optimize=True, subsampling=0)


def main() -> int:
    """Render Coupon Seance A-04, Antiphons for Heavy Shoes."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    repo = args.repo_root
    album_dir = repo / "albums/B-01-coupon-seance/A-04-antiphons-for-heavy-shoes"
    docs = [load_track_doc(p) for p in sorted((album_dir / "tracks").glob("*.md"))]
    if len(docs) != 4:
        raise ValueError(f"expected four track docs, got {len(docs)}")
    work = Path(tempfile.mkdtemp(prefix="cs4-"))
    records: list[dict[str, object]] = []
    starts: list[tuple[int, str]] = []
    offset_s = 0
    try:
        for doc in docs:
            starts.append((offset_s, doc.title))
            has_gap = doc.number < len(docs)
            _, spans, events = realize_track(doc)
            buf = synthesize_track(events, doc.card_s, has_gap, doc.number)
            mp3_bytes = master_and_encode_mp3(buf, work, f"t{doc.number:02d}")
            records.append(build_track_record(doc, spans, events, mp3_bytes))
            offset_s += doc.card_s + (int(GAP_S) if has_gap else 0)
        archive_bytes = build_html_archive(records, offset_s)
        archive_rel = (
            "src/clangor_visualis_machina/albums/coupon-seance-antiphons-for-heavy-shoes.html.gz"
        )
        cover_rel = (
            "src/clangor_visualis_machina/artwork/coupon-seance-antiphons-for-heavy-shoes.jpg"
        )
        archive_path = repo / archive_rel
        archive_path.parent.mkdir(parents=True, exist_ok=True)
        archive_path.write_bytes(archive_bytes)
        cover_path = repo / cover_rel
        render_cover(cover_path)
        report = {
            "band": "Coupon Seance",
            "title": "Antiphons for Heavy Shoes",
            "duration_s": offset_s,
            "starts": starts,
            "archive_path": archive_rel,
            "archive_bytes": len(archive_bytes),
            "archive_sha256": hashlib.sha256(archive_bytes).hexdigest(),
            "cover_path": cover_rel,
            "cover_bytes": cover_path.stat().st_size,
            "cover_sha256": hashlib.sha256(cover_path.read_bytes()).hexdigest(),
        }
        print(json.dumps({"antiphons_for_heavy_shoes": report}, indent=2))
        return 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
