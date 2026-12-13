#!/usr/bin/env python3
"""Render Nurse Log A-04 (Low Water Ward).

Parses the album's authored track docs under ``albums/``, realizes the form, harmony, core
rhythms, and ABC heads into movement-local score events, synthesizes stereo procedural audio
at 44.1 kHz without samples, masters each track to -16 LUFS integrated (<= -1.2 dBTP true
peak) into 192 kbps MP3, writes the gzip'd offline HTML player archive, and renders a
deterministic 1024x1024 JPEG cover from the album's chosen Cover Direction A.

The arrangement follows each section's texture and open-space text; surge sections run at
their written tempos with the rhythm section sagging behind them, and cymbals (ride, china,
crash) are first-class kit voices. The visual family is dusk (V-04 house visuals); the
musical realization is Nurse Log's pocket band.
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
    rhythm_rows: dict[str, str]
    rhythm_step: int
    heads: list[dict[str, list[list[tuple[int | None, float]]]]]
    scene: str
    label: str
    palette: tuple[str, str, str]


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
    if "dim" in qual:
        intervals: list[int] = [3, 6, 9]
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
        elif any(k in qual for k in ("7", "9", "11", "13", "alt")):
            intervals.append(10)
        elif "6" in qual:
            intervals.append(9)
        if "#11" in qual:
            intervals.append(6)
        elif "9" in qual or "13" in qual:
            intervals.append(2)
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


def _parse_rhythm(text: str) -> tuple[int, dict[str, str]]:
    blocks = _fenced(text, "rhythm")
    if not blocks:
        return 8, {}
    block = blocks[0]
    step = 8
    meta = re.search(r"step:\s*1/(\d+)", block)
    if meta:
        step = int(meta.group(1))
    rows: dict[str, str] = {}
    for line in block.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("meter:"):
            continue
        m = re.match(r"^([^|]+?)\s*\|(.*)\|\s*$", stripped)
        if m:
            name = m.group(1).strip().lower()
            cells = "".join(c for c in m.group(2) if c in "xXo-.")
            rows[name] = cells
    return step, rows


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
    step, rhythm_rows = _parse_rhythm(text)
    heads = [_parse_abc_head(b) for b in _fenced(text, "abc")]
    scene_body = _section_body(text, "Scene")
    scene = re.search(r"\*\*Scene:\*\*\s*(\S+)", scene_body).group(1).strip("`")
    label = re.search(r"\*\*Label:\*\*\s*(.+)", scene_body).group(1).strip()
    pal_line = re.search(r"\*\*Palette:\*\*(.+)", scene_body).group(1)
    pal = re.findall(r"#[0-9a-fA-F]{6}", pal_line)
    return TrackDoc(
        number=number,
        title=title,
        key=key,
        meter=meter,
        quarter_bpm=quarter_bpm,
        card_s=card_s,
        form=_parse_form(text),
        harmony=_parse_harmony(text),
        rhythm_rows=rhythm_rows,
        rhythm_step=step,
        heads=heads,
        scene=scene,
        label=label,
        palette=(pal[0], pal[1], pal[2]),
    )


def _section_mode(name: str) -> str:
    low = name.lower()
    if low.startswith("intro"):
        return "intro"
    if low.startswith("a"):
        return "head"
    if low.startswith(("b", "hook", "bridge", "cycle", "ladder")):
        return "bridge"
    if low.startswith(("out", "coda")):
        return "release"
    if low in ("breath", "air", "space", "drift", "hole", "stops", "drop", "pocket", "kit"):
        return "hush"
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


_MEMBER_PARTS = {
    "Briar Root": "bass",
    "Hollis Chord": "guitar",
    "Mira Fern": "harp",
    "Tavi Reed": "tenor",
    "Quinn Reed": "baritone",
    "Oren Floor": "drums",
}
_LEAD_BY_TRACK = {1: "harp", 2: "tenor", 3: "tenor"}
_FEATURE_BY_TRACK = {1: "baritone", 2: "guitar", 3: "tenor"}
_PART_PAN = {"harp": 0.05, "guitar": 0.22, "tenor": -0.32, "baritone": 0.32, "bass": 0.0}
_PART_REGISTER = {
    "harp": (64, 83),
    "guitar": (50, 66),
    "tenor": (60, 76),
    "baritone": (45, 59),
    "bass": (33, 47),
}
_FULL_BAND = {"bass", "drums", "harp", "guitar", "tenor", "baritone", "rain"}


def _arrangement(doc_number: int, span: Span):
    """Derive the active parts, soloist and feature for one section from its doc text.

    Restricted textures (intros, breakdown, bridge, coda, solos) name their
    instruments; everything else is the full band. The open-space column names
    the soloist or the featured improviser and the bars they improvise in.
    """
    low = span.name.lower()
    tex = span.texture.lower()
    restricted = (
        "alone" in tex or low in ("intro", "breakdown", "bridge", "coda") or low.startswith("solo")
    )
    if restricted:
        parts: set[str] = set()
        if "harp" in tex:
            parts.add("harp")
        if "rain" in tex:
            parts.add("rain")
        if "kit" in tex or "cymbal" in tex:
            parts.add("drums")
        if "sub" in tex:
            parts.add("bass")
        if "baritone" in tex:
            parts.add("baritone")
        if "tenor" in tex:
            parts.add("tenor")
        if "fuzz" in tex or "guitar" in tex:
            parts.add("guitar")
        if "reeds" in tex:
            parts.update(("tenor", "baritone"))
    else:
        parts = set(_FULL_BAND)
    cymbals_only = "cymbal" in tex and "kit" not in tex and restricted
    soloist = feature = None
    for member, part in _MEMBER_PARTS.items():
        if member in span.open_space:
            if "solos" in span.open_space:
                soloist = part
            elif "improvises" in span.open_space:
                feature = part
    improv = None
    m = re.search(r"bars (\d+)[\u2013-](\d+)", span.open_space)
    if m:
        improv = (int(m.group(1)) - 1, int(m.group(2)))
    if "feature" in tex and feature is None:
        feature = _FEATURE_BY_TRACK.get(doc_number)
    if soloist:
        parts.add(soloist)
    if feature:
        parts.add(feature)
    return parts, cymbals_only, soloist, feature, improv


def realize_track(doc: TrackDoc, family: str) -> tuple[list[Bar], list[Span], list[Ev]]:
    """Realize a Low Water Ward TrackDoc into movement-local events.

    The arrangement follows each section's texture and open-space text: restricted
    sections keep only their named instruments, surge sections run at their written
    tempos with the rhythm section sagging behind them, and the final surge
    collapses into its N.C. bar. Cymbals (ride, china, crash) are first-class kit
    voices alongside kick, snare and hat.
    """
    bars, spans = build_timeline(doc)
    events: list[Ev] = []
    rng = random.Random(f"a04:{doc.number}:{doc.title}")
    _tonic, scale, _ = parse_key(doc.key)
    lead_part = _LEAD_BY_TRACK.get(doc.number, "tenor")

    def add(
        part: str,
        kind: str,
        t: float,
        dur: float,
        midi: float,
        vel: float,
        pan: float = 0.0,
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
                midi,
                min(0.95, max(0.08, vel)),
                pan,
                voice,
            )
        )

    def emit_head_bars(
        sec_bars: list[Bar],
        head_notes: list[list[tuple[int | None, float]]],
        part: str,
        kind: str,
        voice: str,
        pan: float,
        vel_scale: float,
        transpose: int = 0,
    ) -> None:
        if not head_notes:
            return
        hlen = len(head_notes)
        for idx, bar in enumerate(sec_bars):
            if bar.primary_chord is None:
                continue
            notes = head_notes[idx % hlen]
            cursor = bar.start
            for midi, eighths in notes:
                dur = eighths * bar.unit
                if midi is not None:
                    add(part, kind, cursor, dur * 0.88, midi + transpose, vel_scale, pan, voice)
                cursor += dur

    def solo_line(sec_bars: list[Bar], part: str, vel_scale: float, voice: str) -> None:
        """Improvise a breath-gapped line for `part` over the section's bars."""
        lo, hi = _PART_REGISTER[part]
        degree = rng.randrange(len(scale))
        for bar in sec_bars:
            if bar.primary_chord is None or bar.local % 4 == 3:
                continue
            for hit in range(2 + (bar.local % 2)):
                degree = (degree + rng.choice((-2, -1, 1, 2, 3))) % len(scale)
                midi = _near_midi(scale[degree], lo, hi)
                t = bar.start + (hit * 2 + (bar.local % 2)) * bar.unit
                add(part, "note", t, bar.unit * 1.5, midi, vel_scale, _PART_PAN[part], voice)

    by_sec: dict[str, list[Bar]] = {}
    for bar in bars:
        by_sec.setdefault(bar.section, []).append(bar)

    for span in spans:
        s_bars = by_sec.get(span.name, [])
        marks = re.findall(r"\b(pp|mp|mf|ff|p|f)\b", span.texture)
        base_gain = _DYNAMIC_GAIN.get(marks[0], 0.72) if marks else 0.72
        low_name = span.name.lower()
        parts, cymbals_only, soloist, feature, improv = _arrangement(doc.number, span)
        is_surge = low_name.startswith("surge")
        is_collapse = low_name == "surge3"

        # Free-time sections (the two free codas)
        if not s_bars:
            if "cymbals and rain" in span.texture.lower():
                steps = max(4, int((span.end - span.start) / 3.2))
                dt = (span.end - span.start) / steps
                for k in range(steps):
                    add(
                        "rain",
                        "noise",
                        span.start + k * dt,
                        dt * 0.95,
                        60,
                        0.22,
                        0.0,
                        "original-rain",
                    )
                    kind, midi = ("china", 52) if k % 2 == 0 else ("ride", 51)
                    add(
                        "drums",
                        kind,
                        span.start + k * dt + 0.1,
                        dt * 0.8,
                        midi,
                        0.5 * base_gain * (1 - 0.6 * k / steps),
                        -0.05,
                        kind,
                    )
            else:
                steps = max(4, int((span.end - span.start) / 1.8))
                dt = (span.end - span.start) / steps
                for k in range(steps):
                    pc = scale[(k * 2) % len(scale)]
                    midi = _near_midi(pc, 67, 84)
                    add(
                        "harp",
                        "note",
                        span.start + k * dt + 0.05,
                        dt * 1.35,
                        midi,
                        0.38 * base_gain,
                        0.05,
                        "offbeat-route",
                    )
                    add(
                        "rain",
                        "noise",
                        span.start + k * dt,
                        dt * 0.95,
                        60,
                        0.22,
                        0.0,
                        "original-rain",
                    )
            continue

        is_head = low_name.startswith("a") or is_surge
        # Written heads: A sections and surges carry Head A on the track lead;
        # feature sections carry Head B on the featured part until its improv bars.
        if doc.heads:
            if is_head and "main" in doc.heads[0]:
                emit_head_bars(
                    s_bars,
                    doc.heads[0]["main"],
                    lead_part,
                    "note",
                    "head",
                    _PART_PAN[lead_part],
                    0.56 * base_gain,
                )
                if doc.number == 1 and low_name == "a3":
                    emit_head_bars(
                        s_bars,
                        doc.heads[0]["main"],
                        "harp",
                        "note",
                        "head-octave",
                        0.08,
                        0.34 * base_gain,
                        transpose=12,
                    )
            if feature and len(doc.heads) > 1 and "main" in doc.heads[1]:
                head_bars = s_bars[: improv[0]] if improv else s_bars
                emit_head_bars(
                    head_bars,
                    doc.heads[1]["main"],
                    feature,
                    "note",
                    "feature-head",
                    _PART_PAN[feature],
                    0.56 * base_gain,
                )
                if improv:
                    solo_line(
                        s_bars[improv[0] : improv[1]], feature, 0.52 * base_gain, "feature-improv"
                    )
        if soloist:
            solo_line(s_bars, soloist, 0.55 * base_gain, "solo")

        n_bars = max(1, len(s_bars))
        for bar in s_bars:
            chord = bar.primary_chord
            slot_dur = bar.unit * 8.0 / doc.rhythm_step
            slots_per_bar = max(1, round(bar.eighths * doc.rhythm_step / 8.0))
            sag = 0.03 * (bar.local / max(1, n_bars - 1)) if is_surge else 0.0
            collapse_scale = 1.0 - 0.75 * (bar.local / max(1, n_bars - 1)) if is_collapse else 1.0
            last_bar = is_collapse and bar.local == n_bars - 1

            # Drum kit from rhythm rows, cymbals included
            if "drums" in parts:
                kick_row = doc.rhythm_rows.get("kick", "X...x...")
                snare_row = doc.rhythm_rows.get("snare", "..X...o.")
                hat_row = doc.rhythm_rows.get("hat", doc.rhythm_rows.get("bell", ""))
                ride_row = doc.rhythm_rows.get("ride", "")
                china_row = doc.rhythm_rows.get("china", "")
                if is_surge and bar.local == 0:
                    add("drums", "crash", bar.start, 1.6, 49, 0.9 * base_gain, -0.05, "crash")
                if doc.number == 1 and low_name == "a3" and bar.local == 0:
                    add("drums", "china", bar.start, 1.4, 52, 0.8 * base_gain, -0.05, "china-swell")
                if last_bar:
                    add(
                        "drums", "china", bar.start, 0.25, 52, 0.6 * base_gain, -0.05, "china-choke"
                    )
                else:
                    for slot in range(slots_per_bar):
                        t = bar.start + slot * slot_dur + sag
                        kc = kick_row[slot % len(kick_row)] if kick_row else "."
                        sc = snare_row[slot % len(snare_row)] if snare_row else "."
                        hc = hat_row[slot % len(hat_row)] if hat_row else "."
                        rc = ride_row[slot % len(ride_row)] if ride_row else "."
                        cc = china_row[slot % len(china_row)] if china_row else "."
                        if not cymbals_only:
                            if kc in "Xx":
                                v = (0.68 if kc == "X" else 0.52) * base_gain * collapse_scale
                                add(
                                    "drums",
                                    "kick",
                                    t,
                                    min(0.22, slot_dur * 0.9),
                                    36,
                                    v,
                                    0.0,
                                    "kick",
                                )
                            if sc in "Xxo":
                                is_rim = sc == "o"
                                v = (0.60 if sc == "X" else 0.34) * base_gain * collapse_scale
                                add(
                                    "drums",
                                    "rim" if is_rim else "snare",
                                    t,
                                    min(0.18, slot_dur * 0.8),
                                    37 if is_rim else 38,
                                    v,
                                    0.05,
                                    "snare",
                                )
                            if hc in "Xx":
                                v = (0.34 if hc == "X" else 0.22) * base_gain * collapse_scale
                                add(
                                    "drums", "hat", t, min(0.12, slot_dur * 0.7), 42, v, -0.1, "hat"
                                )
                        if rc in "Xx":
                            v = (0.42 if rc == "X" else 0.26) * base_gain * collapse_scale
                            add(
                                "drums",
                                "ride",
                                t,
                                min(0.9, slot_dur * 2.0),
                                51,
                                v,
                                -0.08,
                                "ride-bell" if rc == "X" else "ride",
                            )
                        if cc in "Xx":
                            v = (0.55 if cc == "X" else 0.38) * base_gain * collapse_scale
                            add(
                                "drums", "china", t, min(1.2, slot_dur * 2.0), 52, v, -0.05, "china"
                            )

            if chord is None:
                continue

            # Sub-bass line from the sub row
            if "bass" in parts:
                bass_row = doc.rhythm_rows.get("sub", doc.rhythm_rows.get("bass", "X..x.x.."))
                for slot in range(slots_per_bar):
                    bc = bass_row[slot % len(bass_row)] if bass_row else "."
                    if bc in "Xx":
                        t = bar.start + slot * slot_dur + sag
                        active_chord = (
                            bar.chords[
                                min(
                                    len(bar.chords) - 1, int(slot * len(bar.chords) / slots_per_bar)
                                )
                            ]
                            or chord
                        )
                        b_pc = (
                            active_chord.bass
                            if slot == 0
                            else active_chord.pcs()[slot % len(active_chord.pcs())]
                        )
                        b_midi = _near_midi(b_pc, 33, 47)
                        v = (0.64 if bc == "X" else 0.48) * base_gain * collapse_scale
                        add("bass", "note", t, slot_dur * 1.35, b_midi, v, 0.0, "pocket-root")

            pcs = chord.pcs()
            if "rain" in parts and bar.local % 2 == 0:
                add("rain", "noise", bar.start, bar.dur * 1.9, 60, 0.16, 0.0, "original-rain")
            # Harp offbeats, unless the harp is soloing
            if "harp" in parts and soloist != "harp":
                for h_i in (1, 3, 5):
                    if h_i < bar.eighths:
                        hmidi = _near_midi(pcs[h_i % len(pcs)], 60, 81)
                        add(
                            "harp",
                            "note",
                            bar.start + h_i * bar.unit,
                            bar.unit * 1.6,
                            hmidi,
                            0.46 * base_gain,
                            0.08,
                            "offbeat-route",
                        )
            # Clipped fuzz guitar stabs, unless the guitar is featured or soloing
            if (
                "guitar" in parts
                and feature != "guitar"
                and soloist != "guitar"
                and bar.local % 2 == 0
            ):
                gmidi = _near_midi(chord.root, 48, 62)
                add(
                    "guitar",
                    "note",
                    bar.start + bar.unit * 2,
                    bar.unit * 2.2,
                    gmidi,
                    0.44 * base_gain,
                    0.22,
                    "clipped-fuzz-answer",
                )
            # Reed counterlines where no head, feature or soloist is carrying the line
            if not is_head and not feature and not soloist:
                if "tenor" in parts and bar.local % 2 == 0:
                    tmidi = _near_midi(scale[(bar.index * 2) % len(scale)], 60, 76)
                    add(
                        "tenor",
                        "note",
                        bar.start + bar.unit,
                        bar.dur * 0.45,
                        tmidi,
                        0.48 * base_gain,
                        -0.32,
                        "assigned-feature",
                    )
                elif "baritone" in parts:
                    bmidi = _near_midi(pcs[bar.local % len(pcs)], 45, 59)
                    add(
                        "baritone",
                        "note",
                        bar.start + bar.unit * 2,
                        bar.dur * 0.45,
                        bmidi,
                        0.48 * base_gain,
                        0.32,
                        "independent-low-reed",
                    )
            elif is_head:
                if "baritone" in parts and lead_part != "baritone" and bar.local % 2 == 1:
                    bmidi = _near_midi(pcs[-1], 45, 58)
                    add(
                        "baritone",
                        "note",
                        bar.start + bar.dur * 0.5,
                        bar.dur * 0.38,
                        bmidi,
                        0.44 * base_gain,
                        0.32,
                        "independent-low-reed",
                    )
                if lead_part == "harp" and "tenor" in parts and bar.local % 2 == 1:
                    tmidi = _near_midi(pcs[0], 62, 76)
                    add(
                        "tenor",
                        "note",
                        bar.start + bar.dur * 0.5,
                        bar.dur * 0.38,
                        tmidi,
                        0.44 * base_gain,
                        -0.32,
                        "pocket-answer",
                    )
            # Breath-gapped reed answers behind a harp solo
            if soloist == "harp" and bar.local % 4 == 3:
                part = "tenor" if (bar.local // 4) % 2 == 0 else "baritone"
                if part in parts:
                    lo, hi = _PART_REGISTER[part]
                    rmidi = _near_midi(scale[(bar.index * 3) % len(scale)], lo, hi)
                    add(
                        part,
                        "note",
                        bar.start + bar.unit,
                        bar.dur * 0.5,
                        rmidi,
                        0.42 * base_gain,
                        _PART_PAN[part],
                        "breath-gap-answer",
                    )

    events.sort(key=lambda e: (e.time, e.part, e.midi))
    return bars, spans, events


def _hz(midi: float) -> float:
    return 440.0 * (2.0 ** ((midi - 69.0) / 12.0))


def synthesize_track(
    events: list[Ev], card_s: int, has_gap: bool, family: str, track_num: int
) -> np.ndarray:
    """Synthesize movement events into a 44.1 kHz stereo float32 buffer."""
    music_n = round(card_s * SAMPLE_RATE)
    total_n = music_n + (round(GAP_S * SAMPLE_RATE) if has_gap else 0)
    buf = np.zeros((total_n, 2), dtype=np.float32)
    rng = np.random.default_rng(20261205 + track_num * 37 + (100 if family == "pocket" else 0))

    # Precompute short percussion one-shots
    t_kick = np.arange(int(0.24 * SAMPLE_RATE), dtype=np.float32) / SAMPLE_RATE
    f_kick = 48.0 + 95.0 * np.exp(-t_kick / 0.028)
    kick_wave = (
        np.sin(2 * np.pi * np.cumsum(f_kick) / SAMPLE_RATE) * np.exp(-t_kick / 0.095)
    ).astype(np.float32)

    t_snare = np.arange(int(0.18 * SAMPLE_RATE), dtype=np.float32) / SAMPLE_RATE
    snare_noise = rng.standard_normal(len(t_snare)).astype(np.float32)
    snare_wave = (
        0.45 * np.sin(2 * np.pi * 185.0 * t_snare) * np.exp(-t_snare / 0.035)
        + 0.55 * snare_noise * np.exp(-t_snare / 0.055)
    ).astype(np.float32)

    t_rim = np.arange(int(0.08 * SAMPLE_RATE), dtype=np.float32) / SAMPLE_RATE
    rim_wave = (
        np.sin(2 * np.pi * 820.0 * t_rim) * np.exp(-t_rim / 0.012)
        + 0.4 * np.sin(2 * np.pi * 1480.0 * t_rim) * np.exp(-t_rim / 0.008)
    ).astype(np.float32)

    t_hat = np.arange(int(0.09 * SAMPLE_RATE), dtype=np.float32) / SAMPLE_RATE
    hat_raw = rng.standard_normal(len(t_hat)).astype(np.float32)
    hat_hp = np.diff(hat_raw, prepend=np.float32(0.0))
    hat_wave = (hat_hp * np.exp(-t_hat / 0.022) * 0.45).astype(np.float32)

    # Cymbal one-shots: inharmonic partials over highpassed noise washes. The ride
    # keeps a metallic ping over a short wash, the china is darker and trashier,
    # and the crash is the longest, brightest wash of the three.
    def _cymbal_wave(seconds, partials, wash_tau, wash_gain, ping_tau):
        t = np.arange(int(seconds * SAMPLE_RATE), dtype=np.float32) / SAMPLE_RATE
        noise = rng.standard_normal(len(t)).astype(np.float32)
        wash = np.diff(noise, prepend=np.float32(0.0)) * np.exp(-t / wash_tau) * wash_gain
        ping = np.zeros(len(t), dtype=np.float32)
        for freq, amp in partials:
            ping += amp * np.sin(2 * np.pi * freq * t) * np.exp(-t / ping_tau)
        return (wash + ping).astype(np.float32)

    ride_wave = _cymbal_wave(1.1, ((4150, 0.20), (5830, 0.14), (8210, 0.09)), 0.30, 0.30, 0.10)
    bell_wave = _cymbal_wave(1.4, ((4150, 0.34), (5830, 0.22), (8210, 0.12)), 0.22, 0.18, 0.28)
    china_wave = _cymbal_wave(
        1.8, ((2680, 0.16), (3910, 0.15), (5270, 0.12), (7040, 0.09)), 0.55, 0.42, 0.20
    )
    crash_wave = _cymbal_wave(2.4, ((4980, 0.15), (6640, 0.12), (8910, 0.09)), 0.80, 0.48, 0.16)

    for ev in events:
        start = round(ev.time * SAMPLE_RATE)
        if start >= music_n:
            continue
        if ev.part == "drums":
            if ev.kind == "kick":
                mono = kick_wave * (ev.velocity * 0.85)
            elif ev.kind == "rim":
                mono = rim_wave * (ev.velocity * 0.55)
            elif ev.kind == "hat":
                mono = hat_wave * (ev.velocity * 0.45)
            elif ev.kind == "ride":
                wave = bell_wave if ev.voice == "ride-bell" else ride_wave
                mono = wave * (ev.velocity * 0.55)
            elif ev.kind == "china":
                mono = china_wave * (ev.velocity * 0.60)
            elif ev.kind == "crash":
                mono = crash_wave * (ev.velocity * 0.65)
            else:
                mono = snare_wave * (ev.velocity * 0.65)
        elif ev.part == "rain":
            n = min(int(ev.duration * SAMPLE_RATE), music_n - start)
            if n <= 0:
                continue
            noise = rng.standard_normal(n).astype(np.float32) * 0.025 * ev.velocity
            mono = np.convolve(noise, np.ones(12, dtype=np.float32) / 12.0, mode="same")
        else:
            dur = min(ev.duration + 0.18, 4.0)
            n = min(int(dur * SAMPLE_RATE), music_n - start)
            if n <= 0:
                continue
            t = np.arange(n, dtype=np.float32) / SAMPLE_RATE
            f0 = _hz(ev.midi)
            w = 2.0 * np.pi * f0 * t
            if ev.part == "bass":
                sig = (
                    np.sin(w) * np.exp(-t / 0.75)
                    + 0.45 * np.sin(2 * w) * np.exp(-t / 0.42)
                    + 0.18 * np.sin(3 * w) * np.exp(-t / 0.25)
                )
                env = np.clip(t / 0.006, 0, 1) * np.clip((dur - t) / 0.08, 0, 1)
                mono = (sig * env * (ev.velocity * 0.68)).astype(np.float32)
            elif ev.part == "harp":
                sig = (
                    np.sin(w) * np.exp(-t / 0.85)
                    + 0.35 * np.sin(2 * w) * np.exp(-t / 0.40)
                    + 0.15 * np.sin(3 * w) * np.exp(-t / 0.22)
                )
                env = np.clip(t / 0.003, 0, 1) * np.clip((dur - t) / 0.15, 0, 1)
                mono = (sig * env * (ev.velocity * 0.42)).astype(np.float32)
            elif ev.part == "guitar":
                raw = np.sin(w) + 0.5 * np.sin(2 * w) + 0.25 * np.sin(1.5 * w)
                sig = np.tanh(raw * (1.8 + 1.4 * ev.velocity))
                env = np.clip(t / 0.018, 0, 1) * np.clip((dur - t) / 0.09, 0, 1)
                mono = (sig * env * (ev.velocity * 0.30)).astype(np.float32)
            else:
                # tenor / baritone saxophone reed model
                vib = 1.0 + 0.004 * np.clip(t / 0.25, 0, 1) * np.sin(2 * np.pi * 5.1 * t)
                phase = 2.0 * np.pi * f0 * np.cumsum(vib) / SAMPLE_RATE
                sig = (
                    np.sin(phase)
                    + 0.52 * np.sin(2 * phase)
                    + 0.28 * np.sin(3 * phase)
                    + 0.14 * np.sin(4 * phase)
                )
                env = np.clip(t / 0.035, 0, 1) * np.clip((dur - t) / 0.09, 0, 1)
                mono = (sig * env * (ev.velocity * 0.32)).astype(np.float32)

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
    # Soft-clip any transient spikes so crest factor allows -16 LUFS under -1.2 dBTP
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
    """Build one track JSON object for window.DC3_ALBUM or window.NL3_ALBUM."""
    return {
        "number": doc.number,
        "title": doc.title,
        "scene": doc.scene,
        "scene_label": doc.label,
        "key": doc.key,
        "bpm": round(doc.quarter_bpm, 2),
        "meter": doc.meter,
        "color": list(doc.palette),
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


def build_html_archive(
    band: str,
    title: str,
    album_id: str,
    duration_s: int,
    variable: str,
    footer_text: str,
    records: list[dict[str, object]],
) -> bytes:
    """Wrap the album payload and offline HTML player into deterministic gzip bytes."""
    album_obj = {
        "band": band,
        "title": title,
        "album": album_id,
        "album_duration": duration_s,
        "instrumental": True,
        "rendering": "procedural synthesis of the score; no samples or human recordings",
        "tracks": records,
    }
    payload = json.dumps(album_obj, ensure_ascii=True, separators=(",", ":")).replace("</", "<\\/")
    style = (
        ":root{color-scheme:dark}body{margin:0;background:#07131b;color:#eeeae0;font:15px "
        "system-ui,sans-serif}main{max-width:880px;margin:0 auto;padding:32px 20px}"
        "h1{font-weight:500;margin:4px 0 12px}.eyebrow{color:#e3b660;letter-spacing:.08em;"
        "text-transform:uppercase;font-size:12px;margin:0}.note{color:#b3b1a9}"
        "audio{width:100%;margin:14px 0}button{font:inherit;color:inherit;background:#ffffff0d;"
        "border:1px solid #ffffff26;border-radius:100px;padding:8px 14px;margin:3px;cursor:pointer}"
        "button[aria-current=true]{border-color:#e3b660}ol{padding-left:0;list-style:none}"
        "li{margin:0}#sections{margin-top:18px;color:#b3b1a9;font-size:13px}"
        "footer{margin-top:28px;color:#8f8d86;font-size:12px}"
    )
    script = (
        f"(() => {{ const album = window.{variable};"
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
    page = (
        '<!doctype html><html lang="en"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        f"<title>{html.escape(title)} — {html.escape(band)}</title>"
        f"<style>{style}</style></head><body><main>"
        f'<p class="eyebrow">{html.escape(band)} · {album_id}</p>'
        f"<h1>{html.escape(title)}</h1>"
        '<p class="note">Procedurally synthesized tracks rendered from the score.</p>'
        '<audio id="player" controls preload="metadata"></audio><div id="now"></div>'
        '<ol id="tracks"></ol><div id="sections"></div>'
        f"<footer>{html.escape(footer_text)}</footer></main>"
        f"<script>window.{variable}={payload};</script>"
        f"<script>{script}</script></body></html>"
    )
    return gzip.compress(page.encode("utf-8"), compresslevel=9, mtime=0)


def render_low_water_ward_cover(path: Path) -> None:
    """Draw Low Water Ward Cover Direction A as a deterministic 1024x1024 JPEG.

    Direction A: A fractal reed ward at low water, one lit aperture, search traces
    in lilac and teal over deep swamp navy, with no text, logos or people.
    """
    from PIL import Image, ImageDraw

    size, scale = 1024, 2
    px = size * scale
    navy = (5, 18, 22)
    deep_water = (8, 34, 30)
    lilac = (199, 125, 255)
    lilac_dim = (122, 78, 168)
    teal = (46, 230, 200)
    amber = (255, 179, 92)

    img = Image.new("RGB", (px, px), navy)
    draw = ImageDraw.Draw(img)
    rng = random.Random(20261205)

    # Low water across the bottom with a still surface line.
    water_y = int(0.78 * px)
    draw.rectangle([0, water_y, px, px], fill=deep_water)
    draw.line([(0, water_y), (px, water_y)], fill=teal, width=4)
    for _ in range(46):
        x = rng.randrange(px)
        y = water_y + rng.randrange(int(0.02 * px), int(0.20 * px))
        w = rng.randrange(int(0.01 * px), int(0.05 * px))
        draw.line([(x, y), (x + w, y)], fill=lilac_dim, width=3)

    # Fractal reed ward: recursive branches rising from the waterline.
    def branch(x, y, angle, length, depth, width):
        x1 = x + length * math.cos(angle)
        y1 = y + length * math.sin(angle)
        color = lilac if depth % 2 == 0 else lilac_dim
        draw.line([(x, y), (x1, y1)], fill=color, width=max(2, width))
        if depth >= 7:
            r = max(3, width)
            draw.ellipse([x1 - r, y1 - r, x1 + r, y1 + r], fill=teal)
            return
        spread = rng.uniform(0.28, 0.5)
        branch(x1, y1, angle - spread, length * 0.74, depth + 1, width - 2)
        branch(x1, y1, angle + spread * rng.uniform(0.7, 1.0), length * 0.74, depth + 1, width - 2)

    for trunk_x, trunk_len in ((0.30, 0.30), (0.50, 0.38), (0.70, 0.30)):
        branch(trunk_x * px, water_y, -math.pi / 2, trunk_len * px, 0, 16)

    # Search traces: teal dashes sweeping the ward horizontally.
    for i in range(7):
        y = int((0.30 + 0.07 * i) * px)
        x0 = int(rng.uniform(0.05, 0.4) * px)
        x1 = x0 + int(rng.uniform(0.15, 0.4) * px)
        draw.line([(x0, y), (x1, y)], fill=teal, width=4)

    # One lit aperture above the ward.
    cx, cy = int(0.5 * px), int(0.16 * px)
    for r_i, color in ((0.075, lilac_dim), (0.055, lilac), (0.035, amber)):
        r = int(r_i * px)
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color, width=6)
    r = int(0.018 * px)
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=amber)

    img = img.resize((size, size), Image.Resampling.LANCZOS)
    img.info.clear()
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, format="JPEG", quality=92, optimize=True, subsampling=0)


def render_one_album(
    repo_root: Path,
    album_rel: str,
    archive_rel: str,
    cover_rel: str,
    band: str,
    title: str,
    variable: str,
    family: str,
    footer: str,
    cover_fn: object,
) -> dict[str, object]:
    """Render all tracks, archive, and cover for the A-04 album."""
    album_dir = repo_root / album_rel
    track_paths = sorted((album_dir / "tracks").glob("*.md"))
    docs = [load_track_doc(p) for p in track_paths]
    total_tracks = len(docs)
    work = Path(tempfile.mkdtemp(prefix=f"a04-{family}-"))
    records: list[dict[str, object]] = []
    starts: list[tuple[int, str]] = []
    offset_s = 0
    try:
        for doc in docs:
            starts.append((offset_s, doc.title))
            has_gap = doc.number < total_tracks
            _, spans, events = realize_track(doc, family)
            buf = synthesize_track(events, doc.card_s, has_gap, family, doc.number)
            mp3_bytes = master_and_encode_mp3(buf, work, f"t{doc.number:02d}")
            records.append(build_track_record(doc, spans, events, mp3_bytes))
            offset_s += doc.card_s + (int(GAP_S) if has_gap else 0)
        archive_bytes = build_html_archive(
            band=band,
            title=title,
            album_id="A-04",
            duration_s=offset_s,
            variable=variable,
            footer_text=footer,
            records=records,
        )
        archive_path = repo_root / archive_rel
        archive_path.parent.mkdir(parents=True, exist_ok=True)
        archive_path.write_bytes(archive_bytes)
        cover_path = repo_root / cover_rel
        cover_fn(cover_path)
        return {
            "band": band,
            "title": title,
            "duration_s": offset_s,
            "starts": starts,
            "archive_path": archive_rel,
            "archive_sha256": hashlib.sha256(archive_bytes).hexdigest(),
            "cover_path": cover_rel,
            "cover_sha256": hashlib.sha256(cover_path.read_bytes()).hexdigest(),
        }
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main() -> int:
    """Render Nurse Log A-04, Low Water Ward."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()

    report = render_one_album(
        repo_root=args.repo_root,
        album_rel="albums/B-03-nurse-log/A-04-low-water-ward",
        archive_rel="src/clangor_visualis_machina/albums/nurse-log-low-water-ward.html.gz",
        cover_rel="src/clangor_visualis_machina/artwork/nurse-log-low-water-ward.jpg",
        band="Nurse Log",
        title="Low Water Ward",
        variable="NL4_ALBUM",
        family="pocket",
        footer=(
            "Nurse Log: Briar Root (centered sub-bass), Hollis Chord (fuzz guitar), "
            "Mira Fern (harp), Tavi Reed (tenor saxophone), Quinn Reed (baritone saxophone), "
            "Oren Floor (acoustic drum kit). Visuals: Surveyor Null and Copper Measure. "
            "Mastering: The Night Operator."
        ),
        cover_fn=render_low_water_ward_cover,
    )
    print(json.dumps({"low_water_ward": report}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
