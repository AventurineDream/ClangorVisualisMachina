"""Engrave a score map into measures of notes, rests and ties for MusicXML.

The map's notation clock (quantized beats and notated durations) becomes MusicXML's: 480
divisions per quarter, one lane per staff voice, chords grouped by onset, notes split and tied
at barlines and beat boundaries. Free-time sections have no beats, so the exchange spaces them
at one quarter per second in measures with a hidden time signature and a "free time" direction;
`musicxml.read` recognizes that direction and keeps those notes beatless on the way back.
Every place this layer must choose (a truncated overlap, the free-time spacing) is counted in
`Engraving.choices` so the round-trip report can list it.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field

from clangor_visualis_machina.scores import drums
from clangor_visualis_machina.scores.model import Note, Part, ScoreMap
from clangor_visualis_machina.scores.pitch import Spelled, spell

DIVISIONS = 480
# Seconds of free time per exchanged quarter note.
FREE_SPACING_S = 1.0
FREE_WORDS = "Free time"
# Note values: (divisions, MusicXML type, dots), longest first.
VALUES = (
    (1920, "whole", 0),
    (1440, "half", 1),
    (960, "half", 0),
    (720, "quarter", 1),
    (480, "quarter", 0),
    (360, "eighth", 1),
    (240, "eighth", 0),
    (180, "16th", 1),
    (120, "16th", 0),
    (90, "32nd", 1),
    (60, "32nd", 0),
    (30, "64th", 0),
)


@dataclass(frozen=True, slots=True)
class Measure:
    """One exchanged measure.

    Attributes:
        number: 1-based measure number in the exchange (equals the score bar when metered).
        start: Start in divisions on the exchange axis.
        length: Length in divisions.
        meter: ``(beats, beat type)``.
        free: Whether the measure spaces a free-time section.
        section: Form section label.
        rehearsal: Section label when the section starts here.
        qpm: Tempo set at this measure, or None when unchanged.
        show_meter: Whether a time signature is printed here.
        words: Directions printed at the measure start.
    """

    number: int
    start: int
    length: int
    meter: tuple[int, int]
    free: bool
    section: str
    rehearsal: str | None
    qpm: float | None
    show_meter: bool
    words: tuple[str, ...] = ()


@dataclass(slots=True)
class Piece:
    """One note head inside an event: the map note, its pitch on this staff and its marks."""

    note: Note
    spelled: Spelled | None
    unpitched: drums.Piece | None
    articulations: tuple[str, ...]
    string: int | None
    fret: int | None


@dataclass(slots=True)
class Event:
    """A note, chord or rest within one measure lane."""

    offset: int
    duration: int
    kind: str
    dots: int
    heads: list[Piece] = field(default_factory=list)
    tie_start: bool = False
    tie_stop: bool = False
    first: bool = True

    @property
    def rest(self) -> bool:
        """Whether this event is a rest."""
        return not self.heads


@dataclass(slots=True)
class Lane:
    """One staff voice of one part: its events, measure by measure."""

    staff: int
    voice: int
    measures: list[list[Event]]


@dataclass(slots=True)
class Engraving:
    """Measures plus each exported part's lanes, and the choices made to get there."""

    measures: list[Measure]
    lanes: dict[str, list[Lane]]
    choices: dict[str, int]
    onsets: dict[str, int]


def free_beats(score: ScoreMap, note: Note) -> float | None:
    """Return a free-time note's exchange beat (quarters after the metered form)."""
    segment = score.tempo.segment_at(note.start_s + 0.0005)
    if not segment.free:
        return None
    before = score.tempo.total_beats
    offset = sum(
        s.end_s - s.start_s for s in score.tempo.segments if s.free and s.start_s < segment.start_s
    )
    return before + (offset + note.start_s - segment.start_s) / FREE_SPACING_S


def exchange_beat(score: ScoreMap, note: Note) -> float | None:
    """Return a note's onset on the exchange axis: its quantized beat, or free-time spacing."""
    if note.beat_q is not None:
        return note.beat_q
    beat = free_beats(score, note)
    return None if beat is None else round(beat * 4) / 4


def measures(score: ScoreMap) -> list[Measure]:
    """Lay out the exchange's measures: metered bars, then free-time spacing measures."""
    result: list[Measure] = []
    previous_qpm = None
    previous_meter = None
    for bar in score.tempo.bars:
        segment = score.tempo.segment_for_beat(bar.start_beat)
        assert segment is not None
        first = bar.number == segment.first_bar
        result.append(
            Measure(
                number=bar.number,
                start=round(bar.start_beat * DIVISIONS),
                length=round(bar.beats * DIVISIONS),
                meter=bar.meter,
                free=False,
                section=bar.section,
                rehearsal=bar.section if first else None,
                qpm=bar.qpm if bar.qpm != previous_qpm else None,
                show_meter=bar.meter != previous_meter,
            )
        )
        previous_qpm, previous_meter = bar.qpm, bar.meter
    start = round(score.tempo.total_beats * DIVISIONS)
    number = len(result) + 1
    for segment in score.tempo.segments:
        if not segment.free:
            continue
        quarters = (segment.end_s - segment.start_s) / FREE_SPACING_S
        count = max(1, -(-round(quarters * 4) // 16))
        for index in range(count):
            result.append(
                Measure(
                    number=number,
                    start=start,
                    length=4 * DIVISIONS,
                    meter=(4, 4),
                    free=True,
                    section=segment.section,
                    rehearsal=segment.section if index == 0 else None,
                    qpm=60.0 / FREE_SPACING_S if index == 0 else None,
                    show_meter=False,
                    words=(
                        (f"{FREE_WORDS} · {segment.end_s - segment.start_s:g} s",)
                        if index == 0
                        else ()
                    ),
                )
            )
            start += 4 * DIVISIONS
            number += 1
    return result


def _beat_length(meter: tuple[int, int]) -> int:
    num, den = meter
    unit = DIVISIONS * 4 // den
    return unit * 3 if num % 3 == 0 and num > 3 and den >= 8 else unit


def split(offset: int, duration: int, meter: tuple[int, int]) -> list[tuple[int, int, str, int]]:
    """Split a duration within a measure into printable values, keeping beats visible.

    An off-beat value never crosses the next beat; an on-beat value never crosses the middle
    of a four-beat bar unless it starts the bar.

    Returns:
        ``(offset, divisions, type, dots)`` pieces, tied in order.
    """
    beat = _beat_length(meter)
    bar = meter[0] * DIVISIONS * 4 // meter[1]
    pieces = []
    while duration > 0:
        if offset % beat:
            limit = beat - offset % beat
        elif offset == 0:
            limit = bar
        else:
            half = bar // 2 if (bar // beat) % 2 == 0 else bar
            limit = (half - offset % half) if offset % half else half
        limit = min(limit, duration)
        for value, kind, dots in VALUES:  # noqa: B007 - the loop picks the value to keep
            if value <= limit:
                break
        else:
            value, kind, dots = limit, "64th", 0
        pieces.append((offset, value, kind, dots))
        offset += value
        duration -= value
    return pieces


def _lane_key(part: Part, note: Note) -> tuple[int, int]:
    """Return ``(staff, voice)`` for a note in its part."""
    if part.kind == "percussion" and note.piece in drums.BY_KEY:
        return 1, drums.BY_KEY[note.piece].voice
    return 1, 1


def _heads(score: ScoreMap, part: Part, note: Note, staff: int, pitch: str) -> Piece:
    spelled = None
    unpitched = None
    if part.kind == "fretted" and staff == 2:
        # TAB staves are spelled at sounding pitch, as MuseScore writes and reads them.
        spelled = spell(note.sounding, score.fifths)
    elif part.kind in {"pitched", "fretted"}:
        if pitch == "written" and note.spelling is not None:
            written = Spelled(*note.spelling)
            # An octave clef (guitar's treble 8vb) carries the octave; the pitch stays sounding.
            spelled = Spelled(written.step, written.alter, written.octave + part.clef[2])
        else:
            spelled = spell(note.sounding, score.fifths)
    elif part.kind == "percussion":
        unpitched = drums.BY_KEY.get(note.piece or "")
    names = tuple(item.name for item in note.articulations)
    return Piece(note, spelled, unpitched, names, note.string, note.fret)


def placements(
    score: ScoreMap, part: Part, end: int | None = None
) -> tuple[dict[tuple[int, int], list[tuple[int, int, list[Note]]]], dict[str, int]]:
    """Place one part's notes on the exchange axis, lane by lane.

    Notes that start together in a lane share one span (a chord); a span that would overlap
    the next onset in its lane is cut there, because one MusicXML voice cannot hold both.

    Returns:
        ``{(staff, voice): [(onset, length, notes), ...]}`` in divisions, and the choices made.
    """
    choices: dict[str, int] = defaultdict(int)
    grouped: dict[tuple[int, int], dict[int, list[Note]]] = defaultdict(lambda: defaultdict(list))
    durations: dict[tuple[tuple[int, int], int], int] = {}
    for note in score.notes_for(part.id):
        beat = exchange_beat(score, note)
        if beat is None:
            choices["unplaced"] += 1
            continue
        key = _lane_key(part, note)
        onset = round(beat * DIVISIONS)
        if note.dur_q is not None:
            length = round(note.dur_q * DIVISIONS)
        else:
            length = max(120, round((note.end_s - note.start_s) / FREE_SPACING_S * 4) * 120)
            choices["free-time spacing"] += 1
        if part.kind == "percussion":
            # A drum hit does not sustain: end its value at the next beat so it is never tied.
            to_beat = DIVISIONS - onset % DIVISIONS
            if length > to_beat:
                length = to_beat
                choices["drum value ended at the beat"] += 1
        grouped[key][onset].append(note)
        durations[(key, onset)] = min(durations.get((key, onset), length), length)
    lanes: dict[tuple[int, int], list[tuple[int, int, list[Note]]]] = {}
    for key in sorted(grouped):
        starts = sorted(grouped[key])
        spans = []
        for index, onset in enumerate(starts):
            length = durations[(key, onset)]
            if index + 1 < len(starts) and onset + length > starts[index + 1]:
                length = starts[index + 1] - onset
                choices["overlap truncated"] += 1
            if end is not None:
                length = min(length, end - onset)
            spans.append((onset, length, grouped[key][onset]))
        lanes[key] = spans
    return lanes, dict(choices)


def engrave(
    score: ScoreMap, parts: tuple[str, ...] | None = None, *, pitch: str = "written"
) -> Engraving:
    """Engrave the chosen parts (all by default) at written or sounding pitch.

    Raises:
        KeyError: A requested part does not exist.
    """
    layout = measures(score)
    chosen = [score.part(p) for p in parts] if parts else list(score.parts)
    choices: dict[str, int] = defaultdict(int)
    onsets: dict[str, int] = defaultdict(int)
    lanes: dict[str, list[Lane]] = {}
    end = layout[-1].start + layout[-1].length
    for part in chosen:
        placed, made = placements(score, part, end)
        for name, count in made.items():
            choices[name] += count
        part_lanes: list[Lane] = []
        for (staff, voice), spans in placed.items():
            onsets[part.id] += len(spans)
            staves = [(staff, voice)]
            if part.kind == "fretted":
                staves.append((2, 5))
            for lane_staff, lane_voice in staves:
                part_lanes.append(
                    Lane(
                        lane_staff, lane_voice, _fill(score, part, layout, spans, lane_staff, pitch)
                    )
                )
        if not part_lanes:
            part_lanes.append(Lane(1, 1, _fill(score, part, layout, [], 1, pitch)))
            if part.kind == "fretted":
                part_lanes.append(Lane(2, 5, _fill(score, part, layout, [], 2, pitch)))
        lanes[part.id] = part_lanes
    return Engraving(layout, lanes, dict(choices), dict(onsets))


def _fill(
    score: ScoreMap,
    part: Part,
    layout: list[Measure],
    spans: list[tuple[int, int, list[Note]]],
    staff: int,
    pitch: str,
) -> list[list[Event]]:
    """Lay one lane's spans into measures with rests, splitting and tying at boundaries."""
    result: list[list[Event]] = []
    cursor = 0
    for measure in layout:
        events: list[Event] = []
        position = measure.start
        stop = measure.start + measure.length
        while position < stop:
            while cursor < len(spans) and spans[cursor][0] + spans[cursor][1] <= position:
                cursor += 1
            span = spans[cursor] if cursor < len(spans) else None
            if span is None or span[0] >= stop:
                _rest(events, position - measure.start, stop - position, measure.meter)
                position = stop
                continue
            onset, length, notes = span
            if onset > position:
                _rest(events, position - measure.start, onset - position, measure.meter)
                position = onset
                continue
            piece_end = min(onset + length, stop)
            heads = [_heads(score, part, n, staff, pitch) for n in notes]
            pieces = split(position - measure.start, piece_end - position, measure.meter)
            for index, (offset, value, kind, dots) in enumerate(pieces):
                events.append(
                    Event(
                        offset,
                        value,
                        kind,
                        dots,
                        heads,
                        tie_start=index < len(pieces) - 1 or piece_end < onset + length,
                        tie_stop=index > 0 or position > onset,
                        first=index == 0 and position == onset,
                    )
                )
            position = piece_end
        result.append(events)
    return result


def _rest(events: list[Event], offset: int, duration: int, meter: tuple[int, int]) -> None:
    for start, value, kind, dots in split(offset, duration, meter):
        events.append(Event(start, value, kind, dots))
