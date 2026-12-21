"""The time map: bars, sections and tempo segments between seconds and quarter-note beats.

A score map keeps two clocks. Performance seconds come from the rendered audio and are
authoritative for playback. Beats are the notation clock: quarter notes from the start of the
track, laid out by the track doc's form table (bars, meters and ``@`` tempo changes). This
module converts between them along that nominal layout. Free-time sections (``25s`` with meter
``free``) have seconds but no beats; `TempoMap.beat_at` returns None inside them, which the map
reports as missing rather than inventing a pulse.
"""

from __future__ import annotations

import bisect
import itertools
from dataclasses import dataclass
from fractions import Fraction

from clangor_visualis_machina import notation

# A quarter note is the beat unit of every score map, whatever the written tempo unit.
_QUARTER = Fraction(1, 4)


@dataclass(frozen=True, slots=True)
class Segment:
    """One form section laid out on both clocks.

    Attributes:
        section: Form label, unique in the track (``Surge1``).
        start_s: Section start in track seconds.
        end_s: Section end in track seconds.
        start_beat: First quarter-note beat, or None for a free-time section.
        qpm: Quarter notes per minute, or None for a free-time section.
        tempo: Tempo as written (``1/4=138``), or None when free.
        meter: Meter as ``(numerator, denominator)``, or None when free.
        first_bar: First bar number (1-based), or None when free.
        bars: Number of bars, or None when free.
        texture: The form table's texture cell, as written.
        open_space: The form table's open-space cell, as written.
    """

    section: str
    start_s: float
    end_s: float
    start_beat: float | None
    qpm: float | None
    tempo: str | None
    meter: tuple[int, int] | None
    first_bar: int | None
    bars: int | None
    texture: str = ""
    open_space: str = ""

    @property
    def free(self) -> bool:
        """Whether the section is free time (seconds only)."""
        return self.qpm is None

    @property
    def bar_beats(self) -> float:
        """Quarter-note beats in one bar of this section (0 for free time)."""
        if self.meter is None:
            return 0.0
        return self.meter[0] * 4 / self.meter[1]

    @property
    def end_beat(self) -> float | None:
        """Beat just after the last bar, or None for a free-time section."""
        if self.start_beat is None or self.bars is None:
            return None
        return self.start_beat + self.bars * self.bar_beats


def qpm_of(tempo: notation.Tempo) -> float:
    """Return quarter notes per minute for an ABC-style tempo (``3/8=88`` is 132)."""
    return float(tempo.bpm * tempo.unit / _QUARTER)


def tempo_text(tempo: notation.Tempo) -> str:
    """Write a tempo back in the track doc's ``unit=bpm`` form."""
    bpm = int(tempo.bpm) if tempo.bpm.denominator == 1 else float(tempo.bpm)
    return f"{tempo.unit.numerator}/{tempo.unit.denominator}={bpm}"


def layout(
    rows: list[tuple[str, str, str, str, str]], base_tempo: notation.Tempo
) -> tuple[Segment, ...]:
    """Lay a form table out on both clocks.

    Args:
        rows: ``(section, bars, meter, texture, open space)`` cells in playing order.
        base_tempo: The track card's tempo, used where a row names none.

    Returns:
        One segment per row; seconds and beats accumulate in order, with free-time rows
        adding seconds only.

    Raises:
        notation.NotationError: A cell cannot be read.
    """
    segments: list[Segment] = []
    seconds = Fraction(0)
    beats = Fraction(0)
    bar = 1
    for label, bars_cell, meter_cell, texture, open_space in rows:
        section = notation.parse_form_section(label, bars_cell, meter_cell, open_space)
        if section.seconds is not None:
            end = seconds + section.seconds
            segments.append(
                Segment(
                    label,
                    float(seconds),
                    float(end),
                    None,
                    None,
                    None,
                    None,
                    None,
                    None,
                    texture,
                    open_space,
                )
            )
            seconds = end
            continue
        assert section.meter is not None and section.bars is not None
        tempo = section.tempo or base_tempo
        length = notation.bar_seconds(section.meter, tempo) * section.bars
        bar_beats = section.meter.length / _QUARTER
        segments.append(
            Segment(
                label,
                float(seconds),
                float(seconds + length),
                float(beats),
                qpm_of(tempo),
                tempo_text(tempo),
                (section.meter.num, section.meter.den),
                bar,
                section.bars,
                texture,
                open_space,
            )
        )
        seconds += length
        beats += bar_beats * section.bars
        bar += section.bars
    return tuple(segments)


@dataclass(frozen=True, slots=True)
class BarInfo:
    """One metered bar: number, start on both clocks, length and section."""

    number: int
    start_beat: float
    start_s: float
    beats: float
    meter: tuple[int, int]
    qpm: float
    section: str


class TempoMap:
    """Convert between track seconds and quarter-note beats along a laid-out form.

    The map is monotonic: seconds and beats only increase together inside metered sections.
    Seconds past the last section stay in the last section (a written tail).
    """

    def __init__(self, segments: tuple[Segment, ...]) -> None:
        """Index `segments` for lookups; they must be contiguous and in order.

        Raises:
            ValueError: Segments are empty, overlap, or leave a gap.
        """
        if not segments:
            raise ValueError("a tempo map needs at least one section")
        for before, after in itertools.pairwise(segments):
            if abs(before.end_s - after.start_s) > 1e-6:
                raise ValueError(
                    f"sections {before.section} and {after.section} are not contiguous"
                )
        self.segments = segments
        self._starts = [segment.start_s for segment in segments]
        bars: list[BarInfo] = []
        for segment in segments:
            if segment.free or segment.first_bar is None or segment.bars is None:
                continue
            assert segment.start_beat is not None and segment.qpm is not None
            assert segment.meter is not None
            bar_s = segment.bar_beats * 60 / segment.qpm
            for offset in range(segment.bars):
                bars.append(
                    BarInfo(
                        segment.first_bar + offset,
                        segment.start_beat + offset * segment.bar_beats,
                        segment.start_s + offset * bar_s,
                        segment.bar_beats,
                        segment.meter,
                        segment.qpm,
                        segment.section,
                    )
                )
        self.bars = tuple(bars)
        self._bar_beats = [bar.start_beat for bar in self.bars]

    @property
    def duration_s(self) -> float:
        """End of the last section in seconds."""
        return self.segments[-1].end_s

    @property
    def total_beats(self) -> float:
        """Beats in all metered sections."""
        return max((s.end_beat or 0.0) for s in self.segments)

    def segment_at(self, seconds: float) -> Segment:
        """Return the section playing at `seconds` (clamped to the track)."""
        index = bisect.bisect_right(self._starts, seconds) - 1
        return self.segments[min(max(index, 0), len(self.segments) - 1)]

    def segment_for_beat(self, beat: float) -> Segment | None:
        """Return the metered section holding `beat`, or None past the metered form."""
        for segment in self.segments:
            end = segment.end_beat
            if (
                segment.start_beat is not None
                and end is not None
                and segment.start_beat - 1e-9 <= beat < end - 1e-9
            ):
                return segment
        return None

    def beat_at(self, seconds: float) -> float | None:
        """Return the nominal quarter-note beat at `seconds`, or None in free time."""
        segment = self.segment_at(seconds)
        if segment.free:
            return None
        assert segment.start_beat is not None and segment.qpm is not None
        return segment.start_beat + (seconds - segment.start_s) * segment.qpm / 60

    def seconds_at(self, beat: float) -> float:
        """Return the nominal track second of `beat`.

        Beats past the metered form land at the end of the last metered section.
        """
        segment = self.segment_for_beat(beat)
        if segment is None:
            metered = [s for s in self.segments if not s.free]
            segment = metered[-1]
            assert segment.end_beat is not None
            beat = segment.end_beat
        assert segment.start_beat is not None and segment.qpm is not None
        return segment.start_s + (beat - segment.start_beat) * 60 / segment.qpm

    def bar_at_beat(self, beat: float) -> BarInfo | None:
        """Return the bar holding `beat`, or None outside the metered form."""
        if not self.bars:
            return None
        index = bisect.bisect_right(self._bar_beats, beat + 1e-9) - 1
        if index < 0:
            return None
        bar = self.bars[index]
        if beat >= bar.start_beat + bar.beats - 1e-9 and index == len(self.bars) - 1:
            return None
        return bar

    def bar_at(self, seconds: float) -> BarInfo | None:
        """Return the bar playing at `seconds`, or None in free time."""
        beat = self.beat_at(seconds)
        return None if beat is None else self.bar_at_beat(beat)

    def bar(self, number: int) -> BarInfo:
        """Return bar `number` (1-based).

        Raises:
            IndexError: The track has no such bar.
        """
        if not 1 <= number <= len(self.bars):
            raise IndexError(f"bar {number} is outside 1..{len(self.bars)}")
        return self.bars[number - 1]
