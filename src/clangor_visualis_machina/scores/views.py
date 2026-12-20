"""Text renderings of a score map: arrangement, lead sheet, parts, guitar tab, drum tab, print.

Every renderer returns `Line`s: runs of ``(text, style)``. Styles name roles (``focus``,
``playhead``, ``muted`` ...) that the TUI maps onto the theme; the text alone still shows focus
and the playhead (brackets, ``▸`` and ``▼``), so the no-color renderer loses nothing.
Renderers work on the exchange axis from `engrave` (metered bars, then free time spaced one
beat per second), so what the screen shows is what MusicXML export writes.

A renderer is given the bar to keep in view and the rows it may use; with ``rows=None`` it
renders the whole track (the print path).
"""

from __future__ import annotations

import bisect
import textwrap
from collections import defaultdict
from dataclasses import dataclass, field
from functools import cached_property

from clangor_visualis_machina.scores import drums
from clangor_visualis_machina.scores.engrave import (
    DIVISIONS,
    FREE_SPACING_S,
    Measure,
    engrave,
    measures,
    placements,
)
from clangor_visualis_machina.scores.model import Note, Part, ScoreMap
from clangor_visualis_machina.scores.pitch import Spelled, spell

Seg = tuple[str, str]
Line = list[Seg]
SIXTEENTH = DIVISIONS // 4
TABS = (
    ("arrangement", "Arrangement"),
    ("lead-sheet", "Lead sheet"),
    ("parts", "Parts"),
    ("guitar", "Guitar tab"),
    ("drums", "Drum tab"),
    ("print", "Print"),
)
STRING_NAMES = {64: "e", 59: "B", 55: "G", 50: "D", 45: "A", 40: "E"}
_DURATION = {
    "whole": "w",
    "half": "h",
    "quarter": "q",
    "eighth": "e",
    "16th": "s",
    "32nd": "t",
    "64th": "x",
}


@dataclass(slots=True)
class Glyphs:
    """Characters for one output: Unicode by default, ASCII for limited terminals."""

    flat: str = "♭"
    sharp: str = "♯"
    rule: str = "─"
    bar: str = "│"
    beat: str = "·"
    play: str = "▼"
    focus: str = "▸"
    quarter: str = "♩"
    rain: str = "≈"

    @classmethod
    def ascii(cls) -> Glyphs:
        """Return the ASCII set."""
        return cls("b", "#", "-", "|", ".", "v", ">", "q", "~")


@dataclass(slots=True)
class Placed:
    """Notes that start together in one part lane, on the exchange axis (divisions)."""

    onset: int
    length: int
    notes: list[Note]
    lane: tuple[int, int]


@dataclass(slots=True)
class ViewState:
    """What the viewer is looking at; the TUI owns and mutates it."""

    tab: str = "arrangement"
    bar: int = 0
    playhead_q: float | None = None
    part: int = 0
    pitch: str = "written"
    zoom: int = 1
    page: int = 0
    note: str = ""
    extra: dict[str, str] = field(default_factory=dict)


class ScoreIndex:
    """Precomputed layout of one score map: measures, placed notes, chords, timing."""

    def __init__(self, score: ScoreMap) -> None:
        """Place every part once; renders only slice this."""
        self.score = score
        self.measures: list[Measure] = measures(score)
        self.end = self.measures[-1].start + self.measures[-1].length
        self.placed: dict[str, list[Placed]] = {}
        for part in score.parts:
            lanes, _ = placements(score, part, self.end)
            rows = [
                Placed(o, n, list(notes), lane)
                for lane, spans in lanes.items()
                for o, n, notes in spans
            ]
            rows.sort(key=lambda p: (p.onset, p.lane))
            self.placed[part.id] = rows
        self.chords: dict[int, list] = defaultdict(list)
        for chord in score.chords:
            self.chords[chord.bar].append(chord)
        self._starts = [m.start for m in self.measures]
        self._onsets = {pid: [p.onset for p in rows] for pid, rows in self.placed.items()}
        self._longest = {
            pid: max((p.length for p in rows), default=0) for pid, rows in self.placed.items()
        }
        self._free_start = next((s.start_s for s in score.tempo.segments if s.free), None)
        self._engraved: dict[tuple[str, str], object] = {}

    @cached_property
    def melody(self) -> list[Placed]:
        """Melody-role notes from every part, one entry per onset (highest note wins)."""
        by_onset: dict[int, Placed] = {}
        for part in self.score.parts:
            for placed in self.placed[part.id]:
                melodic = [n for n in placed.notes if n.role in self.score.melody_roles]
                if not melodic:
                    continue
                current = by_onset.get(placed.onset)
                top = max(melodic, key=lambda n: n.sounding)
                if current is None or top.sounding > current.notes[0].sounding:
                    by_onset[placed.onset] = Placed(placed.onset, placed.length, [top], placed.lane)
        return [by_onset[k] for k in sorted(by_onset)]

    def measure_index(self, number: int) -> int:
        """Index of the measure with exchange number `number` (clamped)."""
        for index, measure in enumerate(self.measures):
            if measure.number == number:
                return index
        return 0 if number < self.measures[0].number else len(self.measures) - 1

    def index_at_q(self, quarters: float) -> int:
        """Index of the measure containing exchange quarter `quarters`."""
        divisions = round(quarters * DIVISIONS)
        index = 0
        for i, start in enumerate(self._starts):
            if start <= divisions:
                index = i
        return index

    def q_at(self, seconds: float) -> float:
        """Exchange quarters at performance `seconds` (free time spaced one beat per second)."""
        beat = self.score.tempo.beat_at(seconds)
        if beat is not None:
            return beat
        start = self._free_start if self._free_start is not None else self.score.tempo.duration_s
        return self.score.tempo.total_beats + max(0.0, seconds - start) / FREE_SPACING_S

    def seconds_at(self, index: int) -> float:
        """Performance seconds where measure `index` starts."""
        measure = self.measures[index]
        if not measure.free:
            return self.score.tempo.seconds_at(measure.start / DIVISIONS)
        start = self._free_start or 0.0
        return start + (measure.start / DIVISIONS - self.score.tempo.total_beats) * FREE_SPACING_S

    def in_measure(self, part_id: str, index: int) -> list[Placed]:
        """Placed notes of a part starting inside measure `index`."""
        measure = self.measures[index]
        onsets = self._onsets[part_id]
        low = bisect.bisect_left(onsets, measure.start)
        high = bisect.bisect_left(onsets, measure.start + measure.length)
        return self.placed[part_id][low:high]

    def sounding_in(self, part_id: str, index: int) -> list[Placed]:
        """Placed notes of a part that start in or carry into measure `index`."""
        measure = self.measures[index]
        onsets = self._onsets[part_id]
        low = bisect.bisect_left(onsets, measure.start - self._longest[part_id])
        high = bisect.bisect_left(onsets, measure.start + measure.length)
        return [p for p in self.placed[part_id][low:high] if p.onset + p.length > measure.start]

    def engraved(self, part_id: str, pitch: str):
        """Engraving of one part at written or sounding pitch (cached)."""
        key = (part_id, pitch)
        if key not in self._engraved:
            self._engraved[key] = engrave(self.score, (part_id,), pitch=pitch)
        return self._engraved[key]

    def parts_of(self, *kinds: str) -> list[Part]:
        """Parts of the given kinds, in score order."""
        return [p for p in self.score.parts if p.kind in kinds]


# ------------------------------------------------------------------------------------------
# Shared helpers


def pitch_name(spelled: Spelled, glyphs: Glyphs, *, octave: bool = True) -> str:
    """Return ``E♭4`` (or ``Eb4`` in ASCII)."""
    accidental = {-2: glyphs.flat * 2, -1: glyphs.flat, 1: glyphs.sharp, 2: glyphs.sharp * 2}.get(
        spelled.alter, ""
    )
    return f"{spelled.step}{accidental}{spelled.octave if octave else ''}"


def _spelled(index: ScoreIndex, part: Part, note: Note, pitch: str) -> Spelled:
    if pitch == "written" and note.spelling is not None:
        return Spelled(*note.spelling)
    return spell(note.sounding, index.score.fifths)


def chord_text(symbol: str, glyphs: Glyphs) -> str:
    """Show a chord symbol with the output's flat sign (``Fbmaj7`` -> ``F♭maj7``)."""
    if len(symbol) > 1 and symbol[1] in "b#":
        return symbol[0] + (glyphs.flat if symbol[1] == "b" else glyphs.sharp) + symbol[2:]
    return symbol


def _cells(measure: Measure) -> int:
    return max(1, measure.length // SIXTEENTH)


def _systems(widths: list[int], available: int) -> list[list[int]]:
    """Group item indexes into systems that fit `available` columns (one separator each)."""
    systems: list[list[int]] = []
    current: list[int] = []
    used = 0
    for index, width in enumerate(widths):
        need = width + 1
        if current and used + need > available:
            systems.append(current)
            current, used = [], 0
        current.append(index)
        used += need
    if current:
        systems.append(current)
    return systems


def _window(
    systems: list[list[int]], focus: int, rows_each: int, rows: int | None
) -> list[list[int]]:
    """Keep the system holding `focus` in view; return as many systems as `rows` allows."""
    if rows is None:
        return systems
    fit = max(1, rows // max(1, rows_each))
    where = next((i for i, s in enumerate(systems) if focus in s), 0)
    start = max(0, min(where, len(systems) - fit))
    return systems[start : start + fit]


def _bar_label(index: ScoreIndex, item: int, state: ViewState, glyphs: Glyphs, width: int) -> Line:
    """Bar number header for one bar: brackets when selected, ▼ at the playhead column."""
    measure = index.measures[item]
    number = str(measure.number)
    selected = item == state.bar
    text = f"[{number}]" if selected else number
    if measure.free and not selected:
        text = f"{number}~"
    row = [" "] * width
    for i, ch in enumerate(text[:width]):
        row[i] = ch
    if state.playhead_q is not None:
        position = round(state.playhead_q * DIVISIONS)
        if measure.start <= position < measure.start + measure.length:
            column = (position - measure.start) * width // measure.length
            # The bar number stays readable: a playhead over it sits just after it.
            row[min(width - 1, max(column, len(text)))] = glyphs.play
            label = "".join(row)
            return [(glyphs.bar, "rule"), (label, "focus" if selected else "playhead")]
    return [
        (glyphs.bar, "focus" if selected else "rule"),
        ("".join(row), "focus" if selected else "muted"),
    ]


def _heading(index: ScoreIndex, item: int, glyphs: Glyphs) -> str:
    measure = index.measures[item]
    bits = [measure.section]
    if measure.free:
        segment = next(s for s in index.score.tempo.segments if s.section == measure.section)
        bits.append(f"free time {segment.end_s - segment.start_s:g} s · spaced 1 beat/s")
    else:
        bar = index.score.tempo.bar(measure.number)
        bits.append(f"{bar.meter[0]}/{bar.meter[1]}")
        bits.append(f"{glyphs.quarter}={bar.qpm:g}")
    return " · ".join(bits)


def _section_line(index: ScoreIndex, items: list[int], glyphs: Glyphs, label_width: int) -> Line:
    first = index.measures[items[0]]
    starts = [i for i in items if index.measures[i].rehearsal]
    if starts:
        text = " | ".join(_heading(index, i, glyphs) for i in starts[:2])
        if starts[0] != items[0]:
            text = f"{first.section} -> " + text
    else:
        text = f"{first.section} (cont.)"
    return [(" " * label_width, "text"), (text, "heading")]


def _chord_row(
    index: ScoreIndex, items: list[int], widths: list[int], glyphs: Glyphs, label_width: int
) -> Line:
    out: Line = [(" " * label_width, "text")]
    for item, width in zip(items, widths, strict=True):
        measure = index.measures[item]
        row = [" "] * width
        if not measure.free:
            for chord in index.chords.get(measure.number, []):
                column = round(chord.beat * DIVISIONS) * width // measure.length
                text = chord_text(chord.symbol, glyphs)
                for i, ch in enumerate(text):
                    if column + i < width:
                        row[column + i] = ch
        out += [(" ", "text"), ("".join(row), "accent")]
    return out


def _part_heading(part: Part) -> str:
    """Name the part and its player once (names like "Fuzz guitar (Hollis Chord)" already do)."""
    if not part.member or part.member in part.name:
        return part.name
    return f"{part.name} · {part.member}"


# ------------------------------------------------------------------------------------------
# Arrangement


def _arrangement_cell(
    index: ScoreIndex,
    part: Part,
    placed: Placed,
    offset: int,
    state: ViewState,
    glyphs: Glyphs,
    cw: int,
) -> str:
    """Return one sixteenth's text; `offset` counts sixteenths since the note began."""
    if part.kind == "percussion":
        pieces = [drums.BY_KEY.get(n.piece or "") for n in placed.notes]
        cymbal = any(p is not None and p.hit == "x" for p in pieces)
        drum = any(p is not None and p.hit == "o" for p in pieces)
        mark = "*" if cymbal and drum else ("x" if cymbal else "o")
        return mark.ljust(cw)
    if part.kind == "production":
        return glyphs.rain * cw
    top = max(placed.notes, key=lambda n: n.sounding)
    name = pitch_name(_spelled(index, part, top, state.pitch), glyphs, octave=False)
    if len(placed.notes) > 1:
        name += "+"
    # A held note spills its name across its own cells, so E-flat keeps its flat at one
    # cell per sixteenth; a one-sixteenth note shows the letter and the status line the rest.
    text = name[offset * cw : (offset + 1) * cw]
    rule_from = len(text)
    return (text + glyphs.rule * (cw - rule_from)) if offset else text.ljust(cw)[:cw]


def arrangement(
    index: ScoreIndex, state: ViewState, width: int, rows: int | None, glyphs: Glyphs
) -> list[Line]:
    """Tracker-style grid: one row per part, one column (or two when zoomed) per sixteenth."""
    label = 4 if width < 40 else 6
    cw = 1 if width < 60 else state.zoom
    parts = list(index.score.parts)
    widths = [_cells(m) * cw for m in index.measures]
    systems = _systems(widths, max(8, width - label))
    rows_each = len(parts) + 3
    lines: list[Line] = []
    for items in _window(systems, state.bar, rows_each, rows):
        item_widths = [widths[i] for i in items]
        lines.append(_section_line(index, items, glyphs, label))
        lines.append(_chord_row(index, items, item_widths, glyphs, label))
        header: Line = [(" " * label, "text")]
        for item, w in zip(items, item_widths, strict=True):
            header += _bar_label(index, item, state, glyphs, w)
        lines.append(header)
        for part in parts:
            line: Line = [(part.short[: label - 1].ljust(label), "muted")]
            for item in items:
                measure = index.measures[item]
                cells = [" " * cw] * _cells(measure)
                for beat in range(0, _cells(measure), 4):
                    cells[beat] = glyphs.beat.ljust(cw)
                blank = {" " * cw, glyphs.beat.ljust(cw)}
                spill: dict[int, str] = {}
                for placed in index.sounding_in(part.id, item):
                    start = max(placed.onset, measure.start)
                    stop = min(placed.onset + placed.length, measure.start + measure.length)
                    first = (start - measure.start) // SIXTEENTH
                    last = max((stop - measure.start + SIXTEENTH - 1) // SIXTEENTH, 1)
                    for cell in range(first, last):
                        if 0 <= cell < len(cells):
                            offset = measure.start + cell * SIXTEENTH - placed.onset
                            cells[cell] = _arrangement_cell(
                                index, part, placed, max(0, offset) // SIXTEENTH, state, glyphs, cw
                            )
                    if last - first == 1 and placed.onset >= measure.start:
                        rest = _arrangement_cell(index, part, placed, 1, state, glyphs, cw)
                        if rest.strip(glyphs.rule + " "):
                            spill[first + 1] = rest
                # A one-sixteenth note finishes its name (the flat of E-flat) in an empty
                # neighbour; next to another note it keeps the letter only.
                for cell, rest in spill.items():
                    if cell < len(cells) and cells[cell] in blank:
                        cells[cell] = rest.replace(glyphs.rule, " ")
                style = "focus" if item == state.bar else "rule"
                line += [(glyphs.bar, style), ("".join(cells), "text")]
            lines.append(line)
        lines.append([])
    return lines


# ------------------------------------------------------------------------------------------
# Lead sheet


def lead_sheet(
    index: ScoreIndex, state: ViewState, width: int, rows: int | None, glyphs: Glyphs
) -> list[Line]:
    """Chord symbols over the melody at concert pitch, eighth-note columns."""
    cw = 1 if width < 50 else 2
    widths = [max(1, m.length // (DIVISIONS // 2)) * cw for m in index.measures]
    systems = _systems(widths, max(8, width - 1))
    melody_by_measure: dict[int, list[Placed]] = defaultdict(list)
    for placed in index.melody:
        melody_by_measure[index.index_at_q(placed.onset / DIVISIONS)].append(placed)
    players = sorted(
        {index.score.part(n.part).member or "" for p in index.melody for n in p.notes} - {""}
    )
    lines: list[Line] = []
    if rows is None or state.page == 0:
        lines.append(
            [
                (
                    f"Melody at concert pitch ({', '.join(players)}) · chords from the track doc",
                    "muted",
                )
            ]
        )
    for items in _window(systems, state.bar, 5, None if rows is None else rows - 1):
        item_widths = [widths[i] for i in items]
        lines.append(_section_line(index, items, glyphs, 0))
        lines.append(_chord_row(index, items, item_widths, glyphs, 0)[1:])
        header: Line = []
        for item, w in zip(items, item_widths, strict=True):
            header += _bar_label(index, item, state, glyphs, w)
        lines.append(header)
        melody: Line = []
        for item, w in zip(items, item_widths, strict=True):
            measure = index.measures[item]
            slots = [" " * cw] * (w // cw)
            eighth = DIVISIONS // 2
            for placed in melody_by_measure.get(item, []):
                slot = (placed.onset - measure.start) // eighth
                note = placed.notes[0]
                name = pitch_name(spell(note.sounding, index.score.fifths), glyphs, octave=False)
                if 0 <= slot < len(slots):
                    slots[slot] = (name if cw > 1 else name[:1]).ljust(cw)[:cw]
                    for extra in range(
                        slot + 1, min(len(slots), slot + max(1, placed.length // eighth))
                    ):
                        slots[extra] = glyphs.rule * cw
            melody += [
                (glyphs.bar, "focus" if item == state.bar else "rule"),
                ("".join(slots), "text"),
            ]
        lines.append(melody)
        lines.append([])
    return lines


# ------------------------------------------------------------------------------------------
# Parts


def _token(event, glyphs: Glyphs, part: Part, index: ScoreIndex, pitch: str) -> str:
    value = _DURATION.get(event.kind, "?") + "." * event.dots
    if not event.heads:
        return f"r{value}"
    names = []
    for head in event.heads:
        if head.unpitched is not None:
            names.append(head.unpitched.tab)
        elif head.spelled is not None:
            spelled = head.spelled
            if part.clef[2] and pitch == "written":
                spelled = Spelled(spelled.step, spelled.alter, spelled.octave - part.clef[2])
            names.append(pitch_name(spelled, glyphs))
        else:
            names.append(glyphs.rain)
    marks = {a for h in event.heads for a in h.articulations} if event.first else set()
    mark = ("!" if "accent" in marks else "") + ("()" if "ghost" in marks else "")
    tie = "~" if event.tie_start else ""
    return f"{'+'.join(dict.fromkeys(names))}{mark} {value}{tie}"


def parts(
    index: ScoreIndex, state: ViewState, width: int, rows: int | None, glyphs: Glyphs
) -> list[Line]:
    """One part, bar by bar, as note tokens (pitch + w/h/q/e/s value, ``~`` tie, ``!`` accent)."""
    part = index.score.parts[state.part % len(index.score.parts)]
    pitch = state.pitch if part.kind in {"pitched", "fretted"} else "sounding"
    engraving = index.engraved(part.id, pitch)
    lanes = [lane for lane in engraving.lanes[part.id] if lane.staff == 1]
    credit = "" if part.member else " · production layer (uncredited)"
    model = f" · model {part.model}" if part.model else ""
    shown = "written" if pitch == "written" else "sounding"
    head: list[Line] = [
        [(_part_heading(part), "heading"), (f"{credit}{model}", "muted")],
    ]
    # The transposition note wraps (two lines at most) rather than running off the edge.
    tag = f"[{shown} pitch] "
    wrapped = textwrap.wrap(part.transposition, max(8, width - len(tag))) or [""]
    head.append([(tag, "focus"), (wrapped[0], "muted")])
    if len(wrapped) > 1:
        rest = " ".join(wrapped[1:])
        more = rest if len(rest) <= width - len(tag) else rest[: width - len(tag) - 1] + "…"
        head.append([(" " * len(tag), "text"), (more, "muted")])
    if part.kind == "fretted":
        head.append(
            [
                (
                    _fit(
                        width,
                        "Frets and tuning are inferred (standard tuning); see the Guitar tab.",
                        "Frets and tuning inferred; see the Guitar tab.",
                        "frets, tuning inferred",
                    ),
                    "badge",
                )
            ]
        )
    number_width = len(str(index.measures[-1].number)) + 3
    body: list[Line] = []
    for item, measure in enumerate(index.measures):
        texts = []
        for lane in lanes:
            tokens = [_token(e, glyphs, part, index, pitch) for e in lane.measures[item]]
            prefix = f"v{lane.voice}: " if len(lanes) > 1 else ""
            texts.append(prefix + "  ".join(tokens))
        text = "   ".join(texts)
        selected = item == state.bar
        label = f"[{measure.number}]" if selected else f" {measure.number} "
        if state.playhead_q is not None and index.index_at_q(state.playhead_q) == item:
            # The playhead goes before the number; the selection brackets stay whole.
            label = glyphs.play + (label if selected else label[1:])
        available = max(4, width - number_width - 2)
        if len(text) > available:
            text = text[: available - 1] + "…"
        section = f"{measure.section}: " if measure.rehearsal else ""
        body.append(
            [
                (label.rjust(number_width), "focus" if selected else "muted"),
                (glyphs.bar + " ", "focus" if selected else "rule"),
                (section, "heading"),
                (text[: max(0, available - len(section))], "text"),
            ]
        )
    if rows is None:
        return head + body
    room = max(1, rows - len(head))
    start = max(0, min(state.bar - room // 3, len(body) - room))
    return head + body[start : start + room]


# ------------------------------------------------------------------------------------------
# Guitar and drum tab


def _blocks(index: ScoreIndex, part_id: str, *, collapse: bool) -> list[tuple[int, int]]:
    """Return ``(first, last)`` measure index runs: a bar, or a run of empty bars."""
    blocks: list[tuple[int, int]] = []
    item = 0
    while item < len(index.measures):
        if collapse and not index.sounding_in(part_id, item):
            end = item
            while end + 1 < len(index.measures) and not index.sounding_in(part_id, end + 1):
                end += 1
            if end > item:
                blocks.append((item, end))
                item = end + 1
                continue
        blocks.append((item, item))
        item += 1
    return blocks


def _block_header(
    index: ScoreIndex, block: tuple[int, int], state: ViewState, glyphs: Glyphs, width: int
) -> Line:
    first, last = block
    if first == last:
        return _bar_label(index, first, state, glyphs, width)
    a, b = index.measures[first].number, index.measures[last].number
    selected = first <= state.bar <= last
    text = f"[{a}-{b}]" if selected else f"{a}-{b}"
    playing = state.playhead_q is not None and first <= index.index_at_q(state.playhead_q) <= last
    if playing:
        text = (glyphs.play + text)[:width]
    return [
        (glyphs.bar, "focus" if selected else "rule"),
        (text.ljust(width)[:width], "focus" if selected else ("playhead" if playing else "muted")),
    ]


def _fit(width: int, *choices: str) -> str:
    """Return the first (longest) wording that fits `width`; the last one otherwise."""
    return next((text for text in choices if len(text) <= width), choices[-1])


def _guitar_badges(names: str) -> tuple[str, ...]:
    """Wordings of the inferred-frets badge, longest first; each keeps "inferred"."""
    return (
        f"frets inferred · standard tuning {names} · not from the artist",
        f"frets inferred (not the artist's) · {names.replace(' ', '')}",
        "frets inferred, not the artist's",
        "frets inferred",
    )


def guitar_cell_width(width: int) -> int:
    """Cells per sixteenth in the guitar tab: two when two 4/4 bars still fit side by side."""
    return 2 if width >= 2 + 2 * (16 * 2 + 1) else 1


def guitar_tab(
    index: ScoreIndex, state: ViewState, width: int, rows: int | None, glyphs: Glyphs
) -> list[Line]:
    """Six-line tab of each fretted part; empty bars collapse into one rest block."""
    fretted = index.parts_of("fretted")
    if not fretted:
        return [[("This track has no fretted part.", "muted")]]
    part = fretted[state.part % len(fretted)]
    tuning = part.tuning or ()
    cw = guitar_cell_width(width)
    names = " ".join(STRING_NAMES.get(t, "?") for t in reversed(tuning))
    lines: list[Line] = [
        [(_part_heading(part), "heading")],
        [(_fit(width, *_guitar_badges(names)), "badge")],
    ]
    blocks = _blocks(index, part.id, collapse=True)
    widths = [(_cells(index.measures[a]) * cw if a == b else 9) for a, b in blocks]
    systems = _systems(widths, max(8, width - 2))
    focus_block = next((i for i, (a, b) in enumerate(blocks) if a <= state.bar <= b), 0)
    for group in _window(systems, focus_block, len(tuning) + 2, None if rows is None else rows - 2):
        header: Line = [("  ", "text")]
        for block_index in group:
            header += _block_header(index, blocks[block_index], state, glyphs, widths[block_index])
        lines.append(header)
        for string, open_pitch in enumerate(tuning, start=1):
            line: Line = [(f"{STRING_NAMES.get(open_pitch, '?')} ", "muted")]
            for block_index in group:
                first, last = blocks[block_index]
                w = widths[block_index]
                selected = first <= state.bar <= last
                if first != last:
                    fill = (f" {last - first + 1} bars " if string == 3 else "").center(
                        w, glyphs.rule
                    )
                    line += [(glyphs.bar, "focus" if selected else "rule"), (fill[:w], "muted")]
                    continue
                measure = index.measures[first]
                cells = [glyphs.rule * cw] * _cells(measure)
                for placed in index.in_measure(part.id, first):
                    for note in placed.notes:
                        if note.string == string and note.fret is not None:
                            cell = (placed.onset - measure.start) // SIXTEENTH
                            text = str(note.fret)
                            if cw == 1 and len(text) > 1:
                                text = "+" if note.fret > 9 else text
                            cells[cell] = (
                                text.ljust(cw, glyphs.rule)[:cw]
                                if cw > 1 or len(text) == 1
                                else text
                            )
                line += [
                    (glyphs.bar, "focus" if selected else "rule"),
                    ("".join(cells)[:w], "text"),
                ]
            lines.append(line)
        lines.append([])
    return lines


def _drum_char(note: Note, piece: drums.Piece) -> str:
    names = {a.name for a in note.articulations}
    if "choke" in names:
        return "#"
    if "ghost" in names:
        return "g"
    if "accent" in names:
        return piece.hit.upper()
    return piece.hit


def drum_tab(
    index: ScoreIndex, state: ViewState, width: int, rows: int | None, glyphs: Glyphs
) -> list[Line]:
    """Drum tab: one row per piece played, one column per sixteenth (x o, X O accent, g ghost)."""
    kits = index.parts_of("percussion")
    if not kits:
        return [[("This track has no drum part.", "muted")]]
    part = kits[state.part % len(kits)]
    used = {n.piece for p in index.placed[part.id] for n in p.notes}
    pieces = [drums.BY_KEY[k] for k in drums.TAB_ORDER if k in used]
    lines: list[Line] = [
        [(_part_heading(part), "heading")],
        [
            (
                _fit(
                    width,
                    "x o hit · X O accent (inferred) · g ghost (inferred) · # choke",
                    "x o hit · X O accent · g ghost (both inferred) · # choke",
                    "X O accent, g ghost: inferred · # choke",
                    "X O g: inferred · # choke",
                ),
                "muted",
            )
        ],
    ]
    widths = [_cells(m) for m in index.measures]
    systems = _systems(widths, max(8, width - 3))
    for items in _window(systems, state.bar, len(pieces) + 2, None if rows is None else rows - 2):
        header: Line = [("   ", "text")]
        for item in items:
            header += _bar_label(index, item, state, glyphs, widths[item])
        lines.append(header)
        for piece in pieces:
            line: Line = [(piece.tab.ljust(3), "muted")]
            for item in items:
                measure = index.measures[item]
                cells = ["-"] * _cells(measure)
                for cell in range(0, len(cells), 4):
                    cells[cell] = "-"
                for placed in index.in_measure(part.id, item):
                    for note in placed.notes:
                        if note.piece == piece.key:
                            cells[(placed.onset - measure.start) // SIXTEENTH] = _drum_char(
                                note, piece
                            )
                line += [
                    (glyphs.bar, "focus" if item == state.bar else "rule"),
                    ("".join(cells), "text"),
                ]
            lines.append(line)
        lines.append([])
    return lines


# ------------------------------------------------------------------------------------------
# Print


def credits_lines(score: ScoreMap) -> list[str]:
    """Credit lines exactly as the track doc gives them (member, part, model)."""
    rows = []
    for credit in score.credits:
        model = f" ({credit['model']})" if credit.get("model") else ""
        rows.append(f"  {credit['member']} — {credit['part']}{model}")
    return rows


def print_text(
    score: ScoreMap, *, width: int = 80, page_rows: int = 60, ascii_only: bool = False
) -> str:
    """Paginated plain text: credits, lead sheet, guitar tab, drum tab (form feed per page)."""
    index = ScoreIndex(score)
    glyphs = Glyphs.ascii() if ascii_only else Glyphs()
    state = ViewState(bar=-1)
    track = score.track
    title = [
        f"{track.title}",
        f"{track.band} · {track.album} · track {track.number} · {track.id}",
        f"Key {track.key} · {track.meter} · {track.tempo}",
        "Credits (from the track doc):",
        *credits_lines(score),
        f"Score map {score.source_hash[:23]}… · statuses: source, exact, convention, inferred,",
        "missing, conflict. Frets, drum accents/ghosts, durations and spellings marked inferred",
        "are CVM's reading of the archive, not the artist's notation.",
        "",
    ]
    sections = [
        ("Lead sheet", lead_sheet(index, state, width, None, glyphs)),
        ("Guitar tab", guitar_tab(index, state, width, None, glyphs)),
        ("Drum tab", drum_tab(index, state, width, None, glyphs)),
    ]
    body: list[str] = list(title)
    for name, lines in sections:
        body += [name, "=" * len(name)]
        body += ["".join(text for text, _ in line).rstrip() for line in lines]
    pages: list[str] = []
    usable = page_rows - 2
    for start in range(0, len(body), usable):
        number = start // usable + 1
        chunk = body[start : start + usable]
        footer = f"{track.title} — page {number}"
        pages.append("\n".join([*chunk, "", footer.rjust(width)]))
    return "\f\n".join(pages) + "\n"


RENDERERS = {
    "arrangement": arrangement,
    "lead-sheet": lead_sheet,
    "parts": parts,
    "guitar": guitar_tab,
    "drums": drum_tab,
}
