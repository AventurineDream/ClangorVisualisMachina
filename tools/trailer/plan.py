"""Lay out the trailer from `trailer.toml` and the live catalog.

Everything here is arithmetic over the config and the catalog, so the render,
the read sheet, the captions and the tests share one source of times. Segment
lengths come from each track's tempo and meter, so cuts land on downbeats; the
read-head functions describe where each record's needle is at every instant,
and the audio and the picture both follow them, so a tape-stop or a scratch
moves the sound and the frames together.
"""

from __future__ import annotations

import itertools
import math
import re
import tomllib
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
CONFIG = Path(__file__).with_name("trailer.toml")
TRANSITIONS_IN = ("cold", "cut", "crossfade", "scratch", "sweep")
SCRATCH_DEPTH_S = 0.15  # how far each scratch stroke drags the record over the downbeat
EDGE_S = 0.005  # click-free ramp at a hard cut
_ONES = [
    "zero",
    "one",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
    "ten",
    "eleven",
    "twelve",
    "thirteen",
    "fourteen",
    "fifteen",
    "sixteen",
    "seventeen",
    "eighteen",
    "nineteen",
]
_TENS = ["_", "_", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
_CARD = re.compile(r"```toml\n(.*?)```", re.DOTALL)
_SENTENCE = re.compile(r"(?:^|[.!?]\s+)[a-z]")


class PlanError(ValueError):
    """Raised when the config cannot make a trailer within its limits."""


@dataclass(frozen=True)
class Counts:
    """Catalog counts read on the day of the render.

    Attributes:
        bands: Distinct bands across bundled and published albums.
        albums: Albums the library lists.
        tracks: Tracks across those albums.
        visual_groups: Visual group docs in ``visual-groups/``.
        themes: Library themes the ``t`` key cycles.
    """

    bands: int
    albums: int
    tracks: int
    visual_groups: int
    themes: int

    def fields(self) -> dict[str, int]:
        """Return the placeholder values, including ``tracks_hundreds``."""
        return {
            "bands": self.bands,
            "albums": self.albums,
            "tracks": self.tracks,
            "visual_groups": self.visual_groups,
            "themes": self.themes,
            "tracks_hundreds": self.tracks // 100 * 100,
        }


@dataclass(frozen=True)
class Catalog:
    """What the trailer needs from the live catalog.

    Attributes:
        counts: The live counts.
        bands: Band names in library order.
        visual_groups: Visual group names in ID order.
        tracks: ``(asset, track number)`` to ``(band, track title, album title)``.
        credits: Album title to the name of the visual group its doc credits.
    """

    counts: Counts
    bands: tuple[str, ...]
    visual_groups: tuple[str, ...]
    tracks: dict[tuple[str, int], tuple[str, str, str]]
    credits: dict[str, str]


@dataclass(frozen=True)
class Segment:
    """One stretch of one record on the trailer timeline.

    Attributes:
        id: Config name.
        album: Album asset filename.
        track: Track number, from 1.
        bpm: Quarter-note tempo.
        beats: Quarter-note beats per bar.
        media: Media position at the segment's first downbeat.
        start: Trailer time of that downbeat.
        end: Trailer time the next segment's downbeat takes over.
        enter: How the segment comes in: cold, cut, crossfade, scratch or sweep.
        enter_s: Length of the entrance before ``start``, or of the sweep.
        leave: ``tapestop`` or empty.
        leave_s: Length of the tape-stop.
        stamp: Show the catalog title stamp.
    """

    id: str
    album: str
    track: int
    bpm: float
    beats: float
    media: float
    start: float
    end: float
    enter: str
    enter_s: float
    leave: str
    leave_s: float
    stamp: bool

    @property
    def beat(self) -> float:
        """Seconds per quarter-note beat."""
        return 60.0 / self.bpm

    @property
    def bar(self) -> float:
        """Seconds per bar."""
        return self.beats * self.beat


@dataclass(frozen=True)
class Shot:
    """One continuous terminal capture placed on the timeline.

    Attributes:
        kind: ``scene`` (full screen), ``player`` (windowed player), ``library``,
            ``commission`` or ``endcard`` (a full-screen scene under the card).
        segment: The segment whose music plays under it.
        start: First trailer second on screen.
        end: Trailer second it leaves the screen.
        theme: Library theme to start in.
        keys: ``[seconds from start, key]`` or ``[seconds, key, seconds held]``.
    """

    kind: str
    segment: str
    start: float
    end: float
    theme: str
    keys: tuple[tuple[Any, ...], ...]

    @property
    def synced(self) -> bool:
        """Whether the capture plays the segment's own track in step with the audio."""
        return self.kind in ("scene", "player", "endcard")


@dataclass(frozen=True)
class Line:
    """One line of the read.

    Attributes:
        id: Config name, also the take's filename stem.
        spoken: The line as read, counts in words.
        caption: The line as captioned, counts as numerals.
        say: Respelling for the placeholder voice.
        start: Trailer second the line starts.
        target: Seconds the line should fit.
        segment: Segment it sits in.
        flag: How it differs from the brief, or empty.
    """

    id: str
    spoken: str
    caption: str
    say: str
    start: float
    target: float
    segment: str
    flag: str

    @property
    def end(self) -> float:
        """Trailer second the line's slot ends."""
        return self.start + self.target


@dataclass(frozen=True)
class Text:
    """A timed piece of on-screen text other than captions.

    Attributes:
        kind: ``stamp``, ``roll``, ``label`` or ``endcard``.
        start: First second on screen.
        end: Last second on screen.
        lines: The words, one entry per line (a roll lists one name per entry).
    """

    kind: str
    start: float
    end: float
    lines: tuple[str, ...]


@dataclass(frozen=True)
class Plan:
    """The whole edit.

    Attributes:
        config: The parsed config.
        counts: Live counts.
        segments: Records in order.
        shots: Captures in order.
        lines: The read in order.
        texts: Stamps, rolls, labels and the end card.
        length: Trailer seconds the edit fills (the masters pad to the cap).
    """

    config: dict[str, Any]
    counts: Counts
    segments: tuple[Segment, ...]
    shots: tuple[Shot, ...]
    lines: tuple[Line, ...]
    texts: tuple[Text, ...]
    length: float

    def segment(self, name: str) -> Segment:
        """Return the segment called `name`."""
        for segment in self.segments:
            if segment.id == name:
                return segment
        raise PlanError(f"no segment named {name!r}")

    def neighbours(self, name: str) -> tuple[Segment | None, Segment | None]:
        """Return the segments before and after `name`."""
        index = [segment.id for segment in self.segments].index(name)
        before = self.segments[index - 1] if index else None
        after = self.segments[index + 1] if index + 1 < len(self.segments) else None
        return before, after


def words(number: int) -> str:
    """Spell a non-negative integer the way an announcer reads it.

    Args:
        number: 0 to 999,999.

    Returns:
        US English words, e.g. ``one hundred twenty``.
    """
    if number < 20:
        return _ONES[number]
    if number < 100:
        tens, ones = divmod(number, 10)
        return _TENS[tens] + (f"-{_ONES[ones]}" if ones else "")
    if number < 1000:
        hundreds, rest = divmod(number, 100)
        return f"{_ONES[hundreds]} hundred" + (f" {words(rest)}" if rest else "")
    thousands, rest = divmod(number, 1000)
    return f"{words(thousands)} thousand" + (f" {words(rest)}" if rest else "")


def fill(text: str, counts: Counts, *, spoken: bool) -> str:
    """Put live counts into `text`.

    Args:
        text: Config text with ``{bands}``-style placeholders.
        counts: Live counts.
        spoken: Spell counts as words and capitalize the first letter (the read);
            otherwise print numerals (captions and on-screen text).

    Returns:
        The filled text.
    """
    values = counts.fields()
    filled = text.format_map(
        {key: words(value) if spoken else str(value) for key, value in values.items()}
    )
    if not spoken:
        return filled
    # A count spelled at the start of a sentence takes the capital.
    return _SENTENCE.sub(lambda match: match.group(0).upper(), filled)


def _card(path: Path) -> dict[str, Any]:
    """Return the TOML card at the top of a band, group or album doc."""
    match = _CARD.search(path.read_text(encoding="utf-8"))
    return tomllib.loads(match.group(1)) if match else {}


def doc_credits(root: Path = ROOT) -> tuple[tuple[str, ...], dict[str, str]]:
    """Read visual group names and each album doc's visual group credit.

    Args:
        root: Repository root.

    Returns:
        Visual group names in ID order, and album title to credited group name.
        Albums without a doc (the A-01 and A-02 sources) have no credit.
    """
    groups = {}
    for path in sorted((root / "visual-groups").glob("V-*.md")):
        card = _card(path).get("visual_group", {})
        if card.get("id") and card.get("name"):
            groups[card["id"]] = card["name"]
    credits = {}
    for path in sorted((root / "albums").glob("B-*/A-*/album.md")):
        card = _card(path).get("album", {})
        if card.get("title") and card.get("visual_group") in groups:
            credits[card["title"]] = groups[card["visual_group"]]
    return tuple(groups.values()), credits


def live_catalog(root: Path = ROOT) -> Catalog:
    """Count the catalog the player shows today.

    The library lists the bundled albums plus every album in the published
    release index, so counts come from the same two sources.

    Args:
        root: Repository root, for the visual group and album docs.

    Returns:
        Counts, names and per-track titles.
    """
    from clangor_visualis_machina.catalog import ALBUMS
    from clangor_visualis_machina.releases import load_catalog
    from clangor_visualis_machina.themes import THEMES

    albums = {album.asset: album for album in ALBUMS}
    for name, release in load_catalog().items():
        albums.setdefault(name, release.album)
    bands = tuple(dict.fromkeys(sorted(album.band for album in albums.values())))
    tracks = {
        (asset, number): (album.band, track.title, album.title)
        for asset, album in albums.items()
        for number, track in enumerate(album.tracks, start=1)
    }
    groups, credits = doc_credits(root)
    counts = Counts(
        bands=len(bands),
        albums=len(albums),
        tracks=len(tracks),
        visual_groups=len(groups),
        themes=len(THEMES),
    )
    return Catalog(counts, bands, groups, tracks, credits)


def load_config(path: Path = CONFIG) -> dict[str, Any]:
    """Read the trailer config."""
    return tomllib.loads(path.read_text(encoding="utf-8"))


def _segments(config: dict[str, Any]) -> list[Segment]:
    """Place each segment after the last, at its own tempo."""
    rows = config["segment"]
    made: list[Segment] = []
    at = 0.0
    for row in rows:
        bpm, beats = float(row["bpm"]), float(row["beats"])
        bar = beats * 60.0 / bpm
        if "until" in row:
            length = float(row["until"]) - float(row["media"])
        else:
            length = float(row["bars"]) * bar
        enter = row.get("in", "cut")
        if enter not in TRANSITIONS_IN:
            raise PlanError(f"segment {row['id']}: unknown entrance {enter!r}")
        if enter in ("crossfade", "sweep"):
            enter_s = float(row.get("in_beats", 2)) * 60.0 / bpm
        elif enter == "scratch":
            enter_s = float(row.get("in_s", 0.4))
        else:
            enter_s = 0.0
        made.append(
            Segment(
                id=row["id"],
                album=row["album"],
                track=int(row["track"]),
                bpm=bpm,
                beats=beats,
                media=float(row["media"]),
                start=at,
                end=at + length,
                enter=enter,
                enter_s=enter_s,
                leave=row.get("out", ""),
                leave_s=float(row.get("out_s", 0.0)),
                stamp=bool(row.get("stamp", True)),
            )
        )
        at += length
    return made


def _keys(rows: list[list[Any]], beat: float) -> tuple[tuple[Any, ...], ...]:
    """Turn ``[beat, key(, beats held)]`` rows into seconds."""
    keys = []
    for row in rows:
        if len(row) > 2:
            keys.append((row[0] * beat, row[1], row[2] * beat))
        else:
            keys.append((row[0] * beat, row[1]))
    return tuple(keys)


def _shots(config: dict[str, Any], segments: list[Segment]) -> list[Shot]:
    """Give every segment its shots: configured ones, else one full-screen scene."""
    by_id = {segment.id: segment for segment in segments}
    configured: dict[str, list[dict[str, Any]]] = {}
    for row in config.get("shot", []):
        configured.setdefault(row["segment"], []).append(row)
    shots = []
    for segment in segments:
        for row in configured.get(segment.id, [{"kind": "scene"}]):
            first, last = row.get("bars", [0, math.inf])
            start = segment.start + first * segment.bar
            end = min(segment.end, segment.start + last * segment.bar)
            shots.append(
                Shot(
                    kind=row["kind"],
                    segment=segment.id,
                    start=start,
                    end=end,
                    theme=row.get("theme", "steampunk"),
                    keys=_keys(row.get("keys", []), by_id[segment.id].beat),
                )
            )
    return shots


def _texts(
    config: dict[str, Any], segments: list[Segment], catalog: Catalog, length: float
) -> list[Text]:
    """Collect title stamps, name rolls, feature labels and the end card."""
    by_id = {segment.id: segment for segment in segments}
    counts = catalog.counts
    texts = []
    for segment in segments:
        if not segment.stamp:
            continue
        band, title, album = catalog.tracks[(segment.album, segment.track)]
        credit = catalog.credits.get(album)
        detail = f"from {album}" + (f" · visuals by {credit}" if credit else "")
        _, end = span_of(segments, segment)
        texts.append(Text("stamp", segment.start + 0.08, end - 0.05, (band, title, detail)))
    for row in config.get("roll", []):
        segment = by_id[row["segment"]]
        names = catalog.bands if row["items"] == "bands" else catalog.visual_groups
        _, end = span_of(segments, segment)
        texts.append(Text("roll", segment.start + row["offset"], end - 0.05, names))
    for row in config.get("label", []):
        segment = by_id[row["segment"]]
        end = segment.start + row["until"] if "until" in row else segment.end
        texts.append(
            Text(
                "label",
                segment.start + row["offset"],
                end - 0.03,
                (fill(row["text"], counts, spoken=False),),
            )
        )
    card = config["endcard"]
    shot = next(row for row in config.get("shot", []) if row["kind"] == "endcard")
    segment = by_id[shot["segment"]]
    start = segment.start + shot["bars"][0] * segment.bar
    lines = [card["title"], card["pitch"], fill(card["badge"], counts, spoken=False)]
    lines += [card["get"], card["community"], card["fine"]]
    texts.append(Text("endcard", start, float(config["trailer"]["duration"]), tuple(lines)))
    return sorted(texts, key=lambda text: text.start)


def _lines(config: dict[str, Any], segments: list[Segment], counts: Counts) -> list[Line]:
    """Resolve each line's text and start time."""
    by_id = {segment.id: segment for segment in segments}
    lines = []
    for row in config["line"]:
        spoken = fill(row["text"], counts, spoken=True)
        lines.append(
            Line(
                id=row["id"],
                spoken=spoken,
                caption=fill(row["text"], counts, spoken=False),
                say=fill(row.get("say", row["text"]), counts, spoken=True),
                start=by_id[row["segment"]].start + float(row["offset"]),
                target=float(row["target"]),
                segment=row["segment"],
                flag=row.get("flag", ""),
            )
        )
    return sorted(lines, key=lambda line: line.start)


def check(plan: Plan) -> list[str]:
    """Return every way the plan breaks its limits; empty when it fits.

    Args:
        plan: The edit.

    Returns:
        Human-readable problems: overruns past the cap, overlapping lines,
        shots that leave a gap, segments too short for their transitions.
    """
    cap = float(plan.config["trailer"]["duration"])
    problems = []
    if plan.length > cap + 1e-6:
        problems.append(f"the edit runs {plan.length:.2f} s, past the {cap:.0f} s cap")
    for before, after in zip(plan.lines, plan.lines[1:], strict=False):
        if before.end > after.start - 0.05:
            problems.append(f"line {before.id} runs into {after.id}")
    if plan.lines and plan.lines[-1].end > cap:
        problems.append(f"line {plan.lines[-1].id} runs past the cap")
    covered = sorted((shot.start, shot.end) for shot in plan.shots)
    for (_, end), (start, _) in itertools.pairwise(covered):
        if start > end + 1e-6:
            problems.append(f"no picture between {end:.2f} and {start:.2f}")
    for segment in plan.segments:
        if segment.end - segment.start < segment.enter_s + segment.leave_s:
            problems.append(f"segment {segment.id} is shorter than its transitions")
    return problems


def build(config: dict[str, Any], catalog: Catalog) -> Plan:
    """Lay out the edit.

    Args:
        config: Parsed ``trailer.toml``.
        catalog: Live catalog.

    Returns:
        The plan.

    Raises:
        PlanError: The edit breaks a limit `check` reports.
    """
    segments = _segments(config)
    length = segments[-1].end
    plan = Plan(
        config=config,
        counts=catalog.counts,
        segments=tuple(segments),
        shots=tuple(_shots(config, segments)),
        lines=tuple(_lines(config, segments, catalog.counts)),
        texts=tuple(_texts(config, segments, catalog, length)),
        length=length,
    )
    problems = check(plan)
    if problems:
        raise PlanError("; ".join(problems))
    return plan


def span(plan: Plan, segment: Segment) -> tuple[float, float]:
    """Return the trailer seconds a segment's record is audible and on screen."""
    return span_of(plan.segments, segment)


def span_of(segments: Sequence[Segment], segment: Segment) -> tuple[float, float]:
    """Return the trailer seconds `segment` is audible and on screen among `segments`.

    A crossfade or scratch starts before the downbeat; a scratched entrance
    cuts the record before it off early, as an interruption does.
    """
    index = list(segments).index(segment)
    after = segments[index + 1] if index + 1 < len(segments) else None
    start = segment.start - (segment.enter_s if segment.enter in ("crossfade", "scratch") else 0)
    end = segment.end - (after.enter_s if after is not None and after.enter == "scratch" else 0)
    return start, end


def shot_span(plan: Plan, shot: Shot) -> tuple[float, float]:
    """Return the trailer seconds a shot is on screen.

    A shot that opens or closes its segment shares the segment's span, so a
    crossfaded or scratched entrance shows the incoming picture from its
    first sound.
    """
    segment = plan.segment(shot.segment)
    first, last = span(plan, segment)
    start = first if abs(shot.start - segment.start) < 1e-9 else shot.start
    end = last if abs(shot.end - segment.end) < 1e-9 else shot.end
    return start, end


def read_head(segment: Segment, times: np.ndarray) -> np.ndarray:
    """Return the media position of a segment's record at each trailer time.

    The record plays at speed one through its downbeat. A scratched entrance
    drags it forward and back over the downbeat twice before letting it run; a
    tape-stop slows it to a halt over its last ``leave_s`` seconds.

    Args:
        segment: The segment.
        times: Trailer seconds.

    Returns:
        Media seconds, the same shape as `times`.
    """
    position = segment.media + (times - segment.start)
    if segment.enter == "scratch" and segment.enter_s > 0:
        window = (times >= segment.start - segment.enter_s) & (times < segment.start)
        x = (times[window] - (segment.start - segment.enter_s)) / segment.enter_s
        position[window] = segment.media + SCRATCH_DEPTH_S * 0.5 * (1 - np.cos(4 * np.pi * x))
    if segment.leave == "tapestop" and segment.leave_s > 0:
        begin = segment.end - segment.leave_s
        window = times > begin
        u = np.clip((times[window] - begin) / segment.leave_s, 0.0, 1.0)
        # Speed falls as (1 - u)^2; the position is its integral.
        position[window] = (
            segment.media + (begin - segment.start) + segment.leave_s * (1 - (1 - u) ** 3) / 3
        )
    return position


def gain(plan: Plan, segment: Segment, times: np.ndarray) -> np.ndarray:
    """Return a segment's level at each trailer time, before loudness matching.

    Crossfades are equal-power; hard edges get a five-millisecond ramp so no
    cut clicks; a tape-stop also fades over the last third of its slowdown.

    Args:
        plan: The edit.
        segment: The segment.
        times: Trailer seconds.

    Returns:
        Linear gains, zero outside the segment's span.
    """
    _, after = plan.neighbours(segment.id)
    start, end = span(plan, segment)
    level = np.where((times >= start) & (times < end), 1.0, 0.0)
    if segment.enter == "crossfade":
        x = np.clip((times - start) / segment.enter_s, 0.0, 1.0)
        level *= np.sin(0.5 * np.pi * x)
    else:
        level *= np.clip((times - start) / EDGE_S, 0.0, 1.0)
    if after is not None and after.enter == "crossfade":
        x = np.clip((times - (end - after.enter_s)) / after.enter_s, 0.0, 1.0)
        level *= np.cos(0.5 * np.pi * x)
    else:
        level *= np.clip((end - times) / EDGE_S, 0.0, 1.0)
    if segment.leave == "tapestop":
        level *= np.clip((end - times) / (segment.leave_s / 3), 0.0, 1.0)
    return level
