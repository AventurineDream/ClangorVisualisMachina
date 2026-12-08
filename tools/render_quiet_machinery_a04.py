#!/usr/bin/env python3
"""Render Quiet Machinery A-04 (Soft Ground Overhead).

Parses the album's authored track docs under ``albums/``, realizes the form, harmony, core
rhythms, ABC heads and the two written sub-bass ostinatos into movement-local score events,
synthesizes stereo procedural audio at 44.1 kHz without samples, masters each track to
-16 LUFS integrated (the fast middle tracks 5-8 one LU under, per the album mastery note;
<= -1.2 dBTP true peak) into 192 kbps MP3, writes the gzip'd offline HTML player archive,
and renders a deterministic 1024x1024 JPEG cover from the album's chosen Cover Direction A.
The visual group is V-01 Coupon Seance House Visuals (June Orbit and Lena Memory) painting
brightly coloured microorganisms; the musical realization is Quiet Machinery's mechanism band.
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
    "harmonic minor": (0, 2, 3, 5, 7, 8, 11),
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
    ostinato: list[list[tuple[int | None, float]]] | None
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
    if "dim" in qual:
        intervals: list[int] = [3, 6, 9]
    elif "m7b5" in qual:
        intervals = [3, 6, 10]
    elif qual.startswith("m(maj"):
        intervals = [3, 7, 11, 2]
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
        meter_clean = meter_s.partition("@")[0].strip()
        open_space = cells[4] if len(cells) > 4 else ""
        if bars_s.endswith("s"):
            rows.append(FormRow(name, None, float(bars_s[:-1]), "free", texture, None, open_space))
        else:
            rows.append(FormRow(name, int(bars_s), None, meter_clean, texture, None, open_space))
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
    unit_m = re.match(r"(\d+)/(\d+)", headers.get("L", "1/8"))
    unit_eighths = (int(unit_m.group(1)) / int(unit_m.group(2)) * 8.0) if unit_m else 1.0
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
                    notes.append((None, mult * unit_eighths))
                else:
                    notes.append(
                        (_abc_midi(letter, marks, acc or "", signature), mult * unit_eighths)
                    )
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
    heads = []
    ostinato = None
    for block in _fenced(text, "abc"):
        parsed = _parse_abc_head(block)
        if re.search(r"^T:\s*Ostinato", block, re.M):
            ostinato = parsed.get("main")
        else:
            heads.append(parsed)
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
        ostinato=ostinato,
        scene=scene,
        label=label,
        palette=tuple(pal[:6]),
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
        num, den = (int(x) for x in row.meter.split("/"))
        eighths = num * 8.0 / den
        chords_list = doc.harmony.get(row.name, [(None,)] * row.bars)
        start = clock
        for local in range(row.bars):
            chords = chords_list[local % len(chords_list)] if chords_list else (None,)
            bars.append(Bar(bar_idx, row.name, local, row.meter, eighths, clock, unit, chords))
            clock += eighths * unit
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


# Quiet Machinery A-04 realization ("mechanism" family).
# Reads the authored track docs: Head A / Head B on the voices each form table names,
# "sub" row (or the written ostinato on tracks 4 and 10) -> centered sub-bass,
# the named percussion rows -> Rook Ground's kit, "cell"/"stabs" -> saturated marimba,
# "vibes" -> vibraphone rings. Solo/Feature/Outro open space is improvised
# deterministically from the section's chords by the named player(s).

# (Head A voice, Head B voice) per track, from each form table.
_QM_HEAD_VOICES = {
    1: ("marimba", "clarinet"),
    2: ("clarinet", "vibraphone"),
    3: ("vibraphone", "clarinet"),
    4: ("marimba", "vibraphone"),
    5: ("flute", "clarinet"),
    6: ("marimba", "flute"),
    7: ("marimba", "flute"),
    8: ("clarinet", "flute"),
    9: ("vibraphone", "clarinet"),
    10: ("flute", "marimba"),
    11: ("flute", "clarinet"),
    12: ("vibraphone", "clarinet"),
}

# Open-space improvisers per track (Solo / Feature / Outro / Coda), from the form tables.
# "drums" trades/solos on the kit; "bass" is Noor Low's sub-bass solo (track 10).
_QM_SOLO_VOICES = {
    1: ("vibraphone",),
    2: ("clarinet", "drums"),
    3: ("flute",),
    4: ("marimba",),
    5: ("flute",),
    6: ("drums",),
    7: ("clarinet",),
    8: ("marimba", "vibraphone"),
    9: ("flute", "clarinet"),
    10: ("bass",),
    11: ("vibraphone",),
    12: ("drums",),
}

_QM_PANS = {"marimba": 0.0, "vibraphone": 0.12, "flute": -0.3, "clarinet": 0.3, "bass": 0.0}
_QM_RANGES = {
    "marimba": (57, 81),
    "vibraphone": (62, 86),
    "flute": (69, 91),
    "clarinet": (48, 74),
    "bass": (33, 50),
}
# Percussion row -> (drum kind, voice, pan). X/x/o scale velocity in the emitter.
_QM_PERC_ROWS = {
    "low drum": ("kick", "low-drum", 0.0),
    "snare": ("snare", "snare", 0.05),
    "rim": ("rim", "rim", 0.08),
    "hand drum": ("tom", "hand-drum", -0.08),
    "toms": ("tom", "tom", -0.05),
    "shaker": ("hat", "shaker", -0.12),
    "cabasa": ("hat", "cabasa", -0.12),
    "brushes": ("hat", "brushes", -0.1),
    "perc": ("kick", "hand-drum", 0.0),
}


def realize_qm(doc: TrackDoc) -> tuple[list[Bar], list[Span], list[Ev]]:
    """Realize a Soft Ground Overhead TrackDoc into movement-local events."""
    bars, spans = build_timeline(doc)
    events: list[Ev] = []
    rng = random.Random(f"qm4:{doc.number}:{doc.title}")
    _tonic, scale, _ = parse_key(doc.key)
    head_a_voice, head_b_voice = _QM_HEAD_VOICES[doc.number]
    solo_voices = _QM_SOLO_VOICES[doc.number]
    # Straight sixteenths only on Static in the Overcast; the rest swing a little,
    # Lighter Than the Ground loosest of all (per the core-rhythm notes).
    swing = 0.0 if doc.number == 7 else (0.18 if doc.number == 9 else 0.11)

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
        vel_scale: float,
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
                    add(
                        part,
                        "note",
                        cursor,
                        dur * 0.88,
                        midi,
                        vel_scale,
                        _QM_PANS.get(part, 0.0),
                        "head",
                    )
                cursor += dur

    def improv_line(
        sec_bars: list[Bar], part: str, vel_scale: float, trade_block: int, offset: int = 0
    ) -> None:
        """Improvise a breath-gapped line for `part` over the section's bars.

        With trade_block > 0 the player only sounds in alternate blocks of that many
        bars (two-bar trades); chord tones anchor each bar, scale steps connect them.
        """
        lo, hi = _QM_RANGES[part]
        degree = rng.randrange(len(scale))
        for bar in sec_bars:
            chord = bar.primary_chord
            if chord is None:
                continue
            if trade_block and ((bar.local // trade_block) + offset) % 2 == 1:
                continue
            if bar.local % 4 == 3 and part != "bass":
                continue
            pcs = chord.pcs()
            steps = max(2, int(bar.eighths // 2))
            for hit in range(steps):
                if rng.random() < 0.3:
                    continue
                degree = (degree + rng.choice((-2, -1, 1, 2))) % len(scale)
                pc = pcs[hit % len(pcs)] if hit % 2 == 0 else scale[degree]
                midi = _near_midi(pc, lo, hi)
                t = bar.start + hit * 2 * bar.unit
                add(
                    part,
                    "note",
                    t,
                    bar.unit * (1.7 if part in ("flute", "clarinet") else 1.3),
                    midi,
                    vel_scale,
                    _QM_PANS.get(part, 0.0),
                    "solo",
                )

    def drum_fill(sec_bars: list[Bar], vel_scale: float, trade_block: int) -> None:
        """Percussion solo/trade: extra kit hits between the written rows."""
        kinds = (("tom", 45), ("rim", 37), ("snare", 38), ("tom", 41), ("hat", 42))
        for bar in sec_bars:
            if trade_block and (bar.local // trade_block) % 2 == 0:
                continue
            slots = max(4, int(bar.eighths * 2))
            for slot in range(slots):
                if rng.random() < 0.45:
                    continue
                kind, midi = kinds[(slot + bar.local) % len(kinds)]
                t = bar.start + slot * bar.unit / 2
                add("drums", kind, t, 0.16, midi, vel_scale, -0.05, "perc-solo")

    by_sec: dict[str, list[Bar]] = {}
    for bar in bars:
        by_sec.setdefault(bar.section, []).append(bar)

    for span in spans:
        s_bars = by_sec.get(span.name, [])
        marks = re.findall(r"\b(pp|mp|mf|ff|p|f)\b", span.texture)
        base_gain = (_DYNAMIC_GAIN[marks[0]] + _DYNAMIC_GAIN[marks[-1]]) / 2 if marks else 0.72
        low_name = span.name.lower()
        tex = span.texture.lower()

        if not s_bars:
            # Free Tail (track 12): vibraphone decay over room air.
            steps = max(4, int((span.end - span.start) / 2.4))
            dt = (span.end - span.start) / steps
            for k in range(steps):
                pc = scale[(k * 2) % len(scale)]
                midi = _near_midi(pc, 65, 84)
                add(
                    "vibraphone",
                    "note",
                    span.start + k * dt + 0.05,
                    dt * 1.5,
                    midi,
                    0.34 * base_gain * (1 - 0.5 * k / steps),
                    0.12,
                    "ring",
                )
                add(
                    "rain",
                    "noise",
                    span.start + k * dt,
                    dt * 0.95,
                    60,
                    0.16,
                    0.0,
                    "room-air",
                )
            continue

        is_head_a = bool(re.fullmatch(r"a\d*", low_name))
        is_head_b = bool(re.fullmatch(r"b\d*", low_name))
        is_intro = low_name == "intro"
        is_coda = low_name in ("coda", "outro")
        is_open = low_name in ("solo", "feature", "drums", "break")
        mallets_out = "mallets out" in tex or ("only" in tex and "percussion" in tex)
        head_part = None
        if is_head_a:
            head_part = head_a_voice
        elif is_head_b:
            head_part = head_b_voice

        # Written heads.
        if head_part is not None and doc.heads:
            head_idx = 1 if is_head_b else 0
            hdict = doc.heads[min(head_idx, len(doc.heads) - 1)]
            if "main" in hdict:
                emit_head_bars(s_bars, hdict["main"], head_part, 0.58 * base_gain)
        # Coda/Outro: the head returns thinned, unless the texture thins to a
        # single named instrument, which the comp/improv layers below carry.
        if is_coda and doc.heads and "alone" not in tex and "thinning to" not in tex:
            emit_head_bars(s_bars, doc.heads[0]["main"], head_a_voice, 0.44 * base_gain)
            head_part = head_a_voice

        # Open space: named improvisers. Break/Drums sections are the kit's alone;
        # coda improvisation follows each form table's open-space text.
        if low_name in ("break", "drums"):
            drum_fill(s_bars, 0.5 * base_gain, 0)
        elif is_open:
            trade = 2 if len(solo_voices) > 1 and doc.number in (2, 8) else 0
            for voice_i, part in enumerate(solo_voices):
                if part == "drums":
                    drum_fill(s_bars, 0.5 * base_gain, trade)
                elif part == "bass":
                    improv_line(s_bars, part, 0.55 * base_gain, 0)
                else:
                    improv_line(s_bars, part, 0.52 * base_gain, trade, offset=voice_i)
        elif is_coda:
            if doc.number == 1:
                for part in ("flute", "clarinet"):
                    improv_line(s_bars, part, 0.4 * base_gain, 0)
            elif doc.number == 2:
                improv_line(s_bars[-4:], "clarinet", 0.44 * base_gain, 0)
            elif doc.number == 11:
                improv_line(s_bars[-8:], "flute", 0.42 * base_gain, 0)
            elif doc.number == 12:
                for part in ("flute", "clarinet"):
                    improv_line(s_bars[:4], part, 0.4 * base_gain, 0)

        # Intro gating from the texture text.
        intro_vibes_only = is_intro and "vibraphone alone" in tex
        intro_vibes_perc = is_intro and "vibraphone" in tex and not intro_vibes_only
        intro_perc_sub = is_intro and "percussion" in tex and "vibraphone" not in tex
        intro_ostinato = is_intro and "ostinato" in tex
        intro_stabs = is_intro and "stabs" in tex

        for bar in s_bars:
            chord = bar.primary_chord
            slot_dur = bar.unit * 8.0 / doc.rhythm_step
            slots_per_bar = max(1, round(bar.eighths * doc.rhythm_step / 8.0))
            slot_base = bar.local * slots_per_bar
            thin_tail = is_coda and "thinning" in tex and bar.local >= len(s_bars) // 2

            def slot_time(slot: int, bar: Bar = bar, slot_dur: float = slot_dur) -> float:
                delay = swing * slot_dur if slot % 2 == 1 else 0.0
                return bar.start + slot * slot_dur + delay

            # Percussion rows (Rook Ground). Toms sound only in the Feature and A2
            # of track 12, per its rhythm note.
            if not intro_vibes_only and not thin_tail:
                for row_name, (kind, voice, pan) in _QM_PERC_ROWS.items():
                    row = doc.rhythm_rows.get(row_name, "")
                    if not row:
                        continue
                    if row_name == "toms" and low_name not in ("feature", "a2"):
                        continue
                    for slot in range(slots_per_bar):
                        c = row[(slot_base + slot) % len(row)]
                        if c not in "Xxo":
                            continue
                        vel = {"X": 0.62, "x": 0.44, "o": 0.26}[c] * base_gain
                        midi = {"kick": 36, "snare": 38, "rim": 37, "hat": 42, "tom": 43}[kind]
                        if kind == "snare" and c == "o":
                            kind_out, midi = "rim", 37
                        else:
                            kind_out = kind
                        add(
                            "drums",
                            kind_out,
                            slot_time(slot),
                            min(0.22, slot_dur * 0.9),
                            midi,
                            vel,
                            pan,
                            voice,
                        )

            if chord is None:
                continue
            pcs = chord.pcs()

            # Centered sub-bass: written ostinato where the doc gives one (outside
            # the B section's new key), otherwise the "sub" rhythm row.
            use_ostinato = (
                doc.ostinato is not None
                and not is_head_b
                and not intro_vibes_perc
                and not (thin_tail and "ostinato" not in tex)
            )
            if use_ostinato and not intro_vibes_only:
                notes = doc.ostinato[bar.local % len(doc.ostinato)]
                cursor = bar.start
                for midi, eighths in notes:
                    dur = eighths * bar.unit
                    if midi is not None:
                        add(
                            "bass",
                            "note",
                            cursor,
                            dur * 0.92,
                            midi,
                            0.6 * base_gain,
                            0.0,
                            "ostinato",
                        )
                    cursor += dur
            elif (
                not intro_vibes_only and not intro_vibes_perc and not intro_stabs and not thin_tail
            ):
                bass_row = doc.rhythm_rows.get("sub", doc.rhythm_rows.get("bass", ""))
                if bass_row and not (is_open and "bass" in solo_voices):
                    for slot in range(slots_per_bar):
                        bc = bass_row[(slot_base + slot) % len(bass_row)]
                        if bc in "Xx":
                            active = (
                                bar.chords[
                                    min(
                                        len(bar.chords) - 1,
                                        int(slot * len(bar.chords) / slots_per_bar),
                                    )
                                ]
                                or chord
                            )
                            b_pc = (
                                active.bass if slot == 0 else active.pcs()[slot % len(active.pcs())]
                            )
                            b_midi = _near_midi(b_pc, 33, 47)
                            add(
                                "bass",
                                "note",
                                slot_time(slot),
                                slot_dur * 1.35,
                                b_midi,
                                (0.64 if bc == "X" else 0.48) * base_gain,
                                0.0,
                                "centered-root",
                            )

            if mallets_out or intro_vibes_only or intro_perc_sub or intro_ostinato:
                # Vibraphone-alone intro still rings chord tones.
                if intro_vibes_only and bar.local % 2 == 0:
                    midi = _near_midi(pcs[bar.local % len(pcs)], 65, 84)
                    add(
                        "vibraphone",
                        "note",
                        bar.start,
                        bar.dur * 1.6,
                        midi,
                        0.4 * base_gain,
                        0.12,
                        "ring",
                    )
                continue

            # Marimba cell / stabs (Calder Mallet), unless he carries the head.
            for row_name in ("cell", "stabs"):
                row = doc.rhythm_rows.get(row_name, "")
                if not row or head_part == "marimba":
                    continue
                if intro_vibes_perc and row_name == "cell":
                    continue
                for slot in range(slots_per_bar):
                    cc = row[(slot_base + slot) % len(row)]
                    if cc in "Xx":
                        pc = pcs[(slot // 2) % len(pcs)]
                        midi = _near_midi(pc, 60, 79)
                        add(
                            "marimba",
                            "note",
                            slot_time(slot),
                            slot_dur * 0.9,
                            midi,
                            (0.5 if cc == "X" else 0.38) * base_gain,
                            0.0,
                            row_name,
                        )

            # Vibraphone rings (Vela Ring): written "vibes" row, else a sparse
            # comp ring every two bars when she does not carry the head/solo.
            vibes_row = doc.rhythm_rows.get("vibes", "")
            if vibes_row and head_part != "vibraphone":
                for slot in range(slots_per_bar):
                    vc = vibes_row[(slot_base + slot) % len(vibes_row)]
                    if vc in "Xx":
                        pc = pcs[(slot + 1) % len(pcs)]
                        midi = _near_midi(pc, 65, 84)
                        add(
                            "vibraphone",
                            "note",
                            slot_time(slot),
                            slot_dur * 2.2,
                            midi,
                            0.34 * base_gain,
                            0.12,
                            "ring",
                        )
            elif (
                head_part != "vibraphone"
                and not (is_open and "vibraphone" in solo_voices)
                and bar.local % 2 == 0
                and not is_intro
            ):
                midi = _near_midi(pcs[(bar.local // 2) % len(pcs)], 65, 84)
                add(
                    "vibraphone",
                    "note",
                    bar.start,
                    bar.dur * 1.4,
                    midi,
                    0.3 * base_gain,
                    0.12,
                    "ring",
                )
            elif intro_vibes_perc and bar.local % 2 == 0:
                midi = _near_midi(pcs[bar.local % len(pcs)], 65, 84)
                add(
                    "vibraphone",
                    "note",
                    bar.start,
                    bar.dur * 1.6,
                    midi,
                    0.38 * base_gain,
                    0.12,
                    "ring",
                )

            # Room air under the whole record, very low.
            if bar.local % 4 == 0:
                add(
                    "rain",
                    "noise",
                    bar.start,
                    bar.dur * 3.5,
                    60,
                    0.1,
                    0.0,
                    "room-air",
                )

    events.sort(key=lambda e: (e.time, e.part, e.midi))
    return bars, spans, events


def _hz(midi: float) -> float:
    return 440.0 * (2.0 ** ((midi - 69.0) / 12.0))


def synthesize_track(events: list[Ev], card_s: int, has_gap: bool, track_num: int) -> np.ndarray:
    """Synthesize movement events into a 44.1 kHz stereo float32 buffer."""
    music_n = round(card_s * SAMPLE_RATE)
    total_n = music_n + (round(GAP_S * SAMPLE_RATE) if has_gap else 0)
    buf = np.zeros((total_n, 2), dtype=np.float32)
    rng = np.random.default_rng(20261205 + track_num * 37)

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

    # Hand drum / tom: pitched membrane with a noise skin attack.
    t_tom = np.arange(int(0.28 * SAMPLE_RATE), dtype=np.float32) / SAMPLE_RATE
    tom_wave = (
        np.sin(2 * np.pi * 165.0 * t_tom) * np.exp(-t_tom / 0.09)
        + 0.4 * np.sin(2 * np.pi * 247.0 * t_tom) * np.exp(-t_tom / 0.05)
        + 0.25 * rng.standard_normal(len(t_tom)).astype(np.float32) * np.exp(-t_tom / 0.02)
    ).astype(np.float32)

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
            elif ev.kind == "tom":
                mono = tom_wave * (ev.velocity * 0.6)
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
            elif ev.part == "marimba":
                sig = (
                    np.sin(w) * np.exp(-t / 0.24)
                    + 0.55 * np.sin(4 * w) * np.exp(-t / 0.09)
                    + 0.20 * np.sin(2 * w) * np.exp(-t / 0.14)
                )
                sig = np.tanh(sig * (1.2 + 0.8 * ev.velocity))
                env = np.clip(t / 0.003, 0, 1) * np.clip((dur - t) / 0.06, 0, 1)
                mono = (sig * env * (ev.velocity * 0.46)).astype(np.float32)
            elif ev.part == "vibraphone":
                trem = 1.0 + 0.28 * np.sin(2 * np.pi * 5.0 * t) * np.clip(t / 0.4, 0, 1)
                sig = (
                    np.sin(w) * np.exp(-t / 1.6) + 0.22 * np.sin(4 * w) * np.exp(-t / 0.5)
                ) * trem
                env = np.clip(t / 0.004, 0, 1) * np.clip((dur - t) / 0.25, 0, 1)
                mono = (sig * env * (ev.velocity * 0.40)).astype(np.float32)
            elif ev.part == "flute":
                vib = 1.0 + 0.003 * np.clip(t / 0.3, 0, 1) * np.sin(2 * np.pi * 4.6 * t)
                phase = 2.0 * np.pi * f0 * np.cumsum(vib) / SAMPLE_RATE
                breath = rng.standard_normal(n).astype(np.float32)
                breath = np.convolve(breath, np.ones(24, dtype=np.float32) / 24.0, mode="same")
                sig = np.sin(phase) + 0.18 * np.sin(2 * phase) + 0.35 * breath * np.exp(-t / 0.5)
                env = np.clip(t / 0.045, 0, 1) * np.clip((dur - t) / 0.10, 0, 1)
                mono = (sig * env * (ev.velocity * 0.34)).astype(np.float32)
            elif ev.part == "clarinet":
                vib = 1.0 + 0.003 * np.clip(t / 0.3, 0, 1) * np.sin(2 * np.pi * 4.9 * t)
                phase = 2.0 * np.pi * f0 * np.cumsum(vib) / SAMPLE_RATE
                sig = (
                    np.sin(phase)
                    + 0.42 * np.sin(3 * phase)
                    + 0.16 * np.sin(5 * phase)
                    + 0.06 * np.sin(2 * phase)
                )
                env = np.clip(t / 0.030, 0, 1) * np.clip((dur - t) / 0.09, 0, 1)
                mono = (sig * env * (ev.velocity * 0.32)).astype(np.float32)
            else:
                # Reed fallback (clarinet-shaped) for any unlisted part.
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


def master_and_encode_mp3(
    buf: np.ndarray, work: Path, prefix: str, target_lufs: float = TARGET_LUFS
) -> bytes:
    """Normalize buffer toward -16 LUFS under -1.2 dBTP true peak and encode to 192 kbps MP3."""
    peak = float(np.max(np.abs(buf)))
    if peak > 1e-6:
        buf = (buf / peak * 0.72).astype(np.float32)
    # Soft-clip any transient spikes so crest factor allows -16 LUFS under -1.2 dBTP
    rms = float(np.sqrt(np.mean(buf**2)) + 1e-9)
    target_rms = 10.0 ** (target_lufs / 20.0)
    scaled = np.tanh(buf * (target_rms / rms * 1.15)) * 0.80
    raw_path = work / f"{prefix}.f32"
    raw_path.write_bytes(scaled.astype("<f4").tobytes())
    lufs, tp = _measure_raw(raw_path)
    gain_db = min(target_lufs - lufs, RAW_TP_TARGET_DBTP - tp)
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
    """Build one track JSON object for window.QM4_ALBUM."""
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


def render_soft_ground_cover(path: Path) -> None:
    """Draw Soft Ground Overhead Cover Direction A as a deterministic 1024x1024 JPEG.

    Direction A: a pale cumulus cloud seen from below, its underside sagging into slow
    ripples like wet sand, with a single marimba bar sinking halfway into it, in violet,
    coral and mint, with no text, logos or people.
    """
    from PIL import Image, ImageDraw

    size, scale = 1024, 2
    px = size * scale
    violet_deep = (24, 8, 48)
    violet = (58, 12, 163)
    pale = (238, 226, 244)
    pale_shadow = (196, 164, 216)
    coral = (255, 107, 107)
    mint = (46, 196, 182)
    bar_wood = (146, 64, 32)
    bar_dark = (96, 38, 20)

    img = Image.new("RGB", (px, px), violet_deep)
    draw = ImageDraw.Draw(img, "RGBA")
    rng = random.Random(20261205)

    # Violet sky deepening downward, with a faint microscope-field ring.
    for y in range(px):
        t = y / px
        draw.line(
            [(0, y), (px, y)],
            fill=(
                int(violet[0] * (1 - t) + violet_deep[0] * t),
                int(violet[1] * (1 - t) + violet_deep[1] * t),
                int(violet[2] * (1 - t) + violet_deep[2] * t),
            ),
        )
    ring_r = int(0.46 * px)
    draw.ellipse(
        [px // 2 - ring_r, px // 2 - ring_r, px // 2 + ring_r, px // 2 + ring_r],
        outline=(46, 196, 182, 90),
        width=5,
    )

    # Cumulus seen from below: overlapping pale lobes across the upper frame.
    lobes = [
        (0.22, 0.34, 0.20),
        (0.38, 0.27, 0.24),
        (0.55, 0.24, 0.26),
        (0.72, 0.28, 0.23),
        (0.86, 0.36, 0.18),
        (0.30, 0.42, 0.19),
        (0.50, 0.40, 0.24),
        (0.68, 0.42, 0.20),
    ]
    for cx_f, cy_f, r_f in lobes:
        cx, cy, r = int(cx_f * px), int(cy_f * px), int(r_f * px)
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=pale_shadow)
    for cx_f, cy_f, r_f in lobes:
        cx, cy, r = int(cx_f * px), int((cy_f - 0.025) * px), int(r_f * px)
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=pale)

    # Soft violet shading inside the cloud so the pale mass keeps its lobes.
    for cx_f, cy_f, r_f in ((0.34, 0.30, 0.17), (0.56, 0.26, 0.19), (0.74, 0.32, 0.15)):
        cx, cy, r = int(cx_f * px), int(cy_f * px), int(r_f * px)
        draw.arc(
            [cx - r, cy - r // 2, cx + r, cy + r // 2],
            start=15,
            end=165,
            fill=(*pale_shadow, 170),
            width=7,
        )

    # Sagging underside: slow ripple arcs like wet sand, coral and mint.
    for i in range(9):
        y_base = int((0.50 + 0.035 * i) * px)
        amp = int(0.012 * px) * (1 + i % 3)
        color = coral if i % 2 == 0 else mint
        pts = []
        for x in range(int(0.10 * px), int(0.91 * px), 8):
            sag = int(0.05 * px * math.sin(math.pi * (x / px - 0.10) / 0.80))
            pts.append((x, y_base + sag + int(amp * math.sin(x / px * 22 + i))))
        draw.line(pts, fill=(*color, 150), width=5)

    # A few bright microbes drifting below the cloud.
    for _ in range(42):
        x = rng.randrange(int(0.08 * px), int(0.92 * px))
        y = rng.randrange(int(0.66 * px), int(0.94 * px))
        r = rng.randrange(4, 13)
        color = (coral, mint, (255, 210, 63), (255, 60, 142))[rng.randrange(4)]
        draw.ellipse([x - r, y - r, x + r, y + r], outline=(*color, 200), width=3)
        draw.ellipse([x - 2, y - 2, x + 2, y + 2], fill=(*color, 220))

    # Single marimba bar sinking halfway into the cloud, tilted, coral cord holes.
    bar = Image.new("RGBA", (int(0.62 * px), int(0.13 * px)), (0, 0, 0, 0))
    bar_draw = ImageDraw.Draw(bar)
    bw, bh = bar.size
    bar_draw.rounded_rectangle([4, 4, bw - 4, bh - 4], radius=bh // 3, fill=bar_wood)
    bar_draw.rounded_rectangle([4, bh // 2, bw - 4, bh - 4], radius=bh // 3, fill=bar_dark)
    for hx_f in (0.16, 0.84):
        hx, hy, hr = int(hx_f * bw), bh // 2, int(0.16 * bh)
        bar_draw.ellipse([hx - hr, hy - hr, hx + hr, hy + hr], fill=coral)
    bar = bar.rotate(-14, resample=Image.Resampling.BICUBIC, expand=True)
    img.paste(bar, (int(0.20 * px), int(0.40 * px)), bar)
    # Cloud lip overlapping the bar's lower edge: it is sinking in, not resting on top.
    draw = ImageDraw.Draw(img, "RGBA")
    for cx_f, cy_f, r_f in ((0.36, 0.555, 0.09), (0.54, 0.575, 0.11), (0.69, 0.555, 0.08)):
        cx, cy, r = int(cx_f * px), int(cy_f * px), int(r_f * px)
        draw.ellipse([cx - r, cy - r // 3, cx + r, cy + r // 3], fill=(*pale, 150))

    img = img.resize((size, size), Image.Resampling.LANCZOS)
    img.info.clear()
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, format="JPEG", quality=92, optimize=True, subsampling=0)


def render_one_album(repo_root: Path) -> dict[str, object]:
    """Render all twelve tracks, the archive, and the cover for Soft Ground Overhead."""
    album_rel = "albums/B-04-quiet-machinery/A-04-soft-ground-overhead"
    archive_rel = "src/clangor_visualis_machina/albums/quiet-machinery-soft-ground-overhead.html.gz"
    cover_rel = "src/clangor_visualis_machina/artwork/quiet-machinery-soft-ground-overhead.jpg"
    album_dir = repo_root / album_rel
    track_paths = sorted((album_dir / "tracks").glob("*.md"))
    docs = [load_track_doc(p) for p in track_paths]
    total_tracks = len(docs)
    work = Path(tempfile.mkdtemp(prefix="qm4-"))
    records: list[dict[str, object]] = []
    starts: list[tuple[int, str]] = []
    offset_s = 0
    try:
        for doc in docs:
            starts.append((offset_s, doc.title))
            has_gap = doc.number < total_tracks
            _, spans, events = realize_qm(doc)
            buf = synthesize_track(events, doc.card_s, has_gap, doc.number)
            # Fast middle tracks mastered 1 LU under the slow ones (album mastery).
            target_lufs = TARGET_LUFS - 1.0 if 5 <= doc.number <= 8 else TARGET_LUFS
            mp3_bytes = master_and_encode_mp3(buf, work, f"t{doc.number:02d}", target_lufs)
            records.append(build_track_record(doc, spans, events, mp3_bytes))
            offset_s += doc.card_s + (int(GAP_S) if has_gap else 0)
        archive_bytes = build_html_archive(
            band="Quiet Machinery",
            title="Soft Ground Overhead",
            album_id="A-04",
            duration_s=offset_s,
            variable="QM4_ALBUM",
            footer_text=(
                "Quiet Machinery: Noor Low (centered sub-bass), Calder Mallet "
                "(saturated marimba), Vela Ring (vibraphone), Rook Ground (acoustic "
                "percussion), Merrit Reed (clarinet), Sela Air (flute). Visuals: "
                "June Orbit and Lena Memory. Mastering: The Night Operator."
            ),
            records=records,
        )
        archive_path = repo_root / archive_rel
        archive_path.parent.mkdir(parents=True, exist_ok=True)
        archive_path.write_bytes(archive_bytes)
        cover_path = repo_root / cover_rel
        render_soft_ground_cover(cover_path)
        return {
            "band": "Quiet Machinery",
            "title": "Soft Ground Overhead",
            "duration_s": offset_s,
            "starts": starts,
            "archive_path": archive_rel,
            "archive_bytes": len(archive_bytes),
            "archive_sha256": hashlib.sha256(archive_bytes).hexdigest(),
            "cover_path": cover_rel,
            "cover_bytes": cover_path.stat().st_size,
            "cover_sha256": hashlib.sha256(cover_path.read_bytes()).hexdigest(),
        }
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main() -> int:
    """Render Quiet Machinery A-04, Soft Ground Overhead."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    report = render_one_album(args.repo_root)
    print(json.dumps({"soft_ground_overhead": report}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
