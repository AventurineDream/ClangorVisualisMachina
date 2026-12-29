"""Read and validate a ``cvm.score-map/1`` document: the shared per-track score contract.

A score map ties one catalog track to its notes on two clocks. Performance fields (seconds,
sounding MIDI, velocity, the archive's piece and role names) come from the rendered archive and
are authoritative for playback and play-along. Notation fields (beats, notated durations,
written pitch, spelling, string and fret) serve the score views and MusicXML exchange; each
says how it was obtained. `docs/scores/score-map-v1.md` is the human contract; this module is
its executable form, and `load` refuses a document that breaks it.

Status vocabulary, per field:

- ``source``: read verbatim from an authoritative source.
- ``exact``: computed from sources by a rule with no choices (a beat whose seconds sit on the
  nominal grid within 1 ms, a bar number).
- ``convention``: a named notation convention the artist did not state (tenor sax written a
  major ninth up).
- ``inferred``: a choice among valid readings (a quantized beat, a notated duration, a spelling
  without an ABC source, a fret, an articulation read from a gate length).
- ``missing``: applicable but unknown; the value is null and coverage says why.
- ``conflict``: sources disagree; the map keeps the performance value and coverage says how.

A field that does not apply to a part (a fret on a drum) is null and has no status.
"""

from __future__ import annotations

import gzip
import json
import math
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from clangor_visualis_machina.scores.tempo import Segment, TempoMap

SCHEMA = "cvm.score-map/1"
STATUSES = frozenset({"source", "exact", "convention", "inferred", "missing", "conflict"})
PART_KINDS = frozenset({"pitched", "fretted", "percussion", "production"})
TRACK_ID = re.compile(r"^B-\d{2,3}/A-\d{2,3}/\d{2}$")
PART_ID = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*\.[a-z0-9]+(?:-[a-z0-9]+)*$")
_HEX = re.compile(r"^[0-9a-f]{64}$")
# Seconds a beat may sit from its stated position before the map is inconsistent.
_BEAT_TOLERANCE_S = 0.001


class ScoreMapError(ValueError):
    """A score map breaks the contract; `problems` lists every reason, path first."""

    def __init__(self, problems: list[str]) -> None:
        """Keep every problem and show the first few in the message."""
        self.problems = problems
        shown = "; ".join(problems[:5])
        more = f" (+{len(problems) - 5} more)" if len(problems) > 5 else ""
        super().__init__(f"score map is invalid: {shown}{more}")


@dataclass(frozen=True, slots=True)
class Articulation:
    """One articulation and how it is known."""

    name: str
    status: str


@dataclass(frozen=True, slots=True)
class Note:
    """One note or hit on both clocks; see the module docstring for statuses."""

    id: str
    part: str
    staff: str
    role: str
    section: str
    start_s: float
    end_s: float
    beat: float | None
    beat_q: float | None
    dur_q: float | None
    bar: int | None
    bar_beat: float | None
    dev_s: float | None
    sounding: int
    written: int | None
    spelling: tuple[str, int, int] | None
    velocity: float
    string: int | None
    fret: int | None
    piece: str | None
    articulations: tuple[Articulation, ...]
    status: Mapping[str, str]

    def status_of(self, field: str) -> str:
        """Return a field's status; unlisted fields are ``source``."""
        return self.status.get(field, "source")


@dataclass(frozen=True, slots=True)
class Part:
    """One credited recording slot or uncredited production layer."""

    id: str
    name: str
    member: str | None
    instrument: str
    model: str | None
    source_part: str
    kind: str
    short: str
    written_offset: int
    fifths_shift: int
    transposition: str
    transposition_status: str
    clef: tuple[str, int, int]
    staves: tuple[tuple[str, str], ...]
    tuning: tuple[int, ...] | None
    tuning_status: str | None
    pieces: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Chord:
    """One chord symbol on the lead sheet: bar, beat within it, symbol and token as written."""

    bar: int
    beat: float
    symbol: str
    written: str
    status: str


@dataclass(frozen=True, slots=True)
class Track:
    """The catalog identity and card facts of the mapped track."""

    id: str
    band_id: str
    album_id: str
    number: int
    band: str
    album: str
    title: str
    slug: str
    key: str
    meter: str
    tempo: str
    duration_s: float
    album_offset_s: float
    composers: tuple[str, ...]


@dataclass(frozen=True)
class ScoreMap:
    """A validated score map. `raw` keeps the document for re-serialization."""

    track: Track
    source_hash: str
    sources: tuple[Mapping[str, Any], ...]
    credits: tuple[Mapping[str, str], ...]
    tempo: TempoMap
    parts: tuple[Part, ...]
    notes: tuple[Note, ...]
    chords: tuple[Chord, ...]
    melody_roles: tuple[str, ...]
    heads: tuple[Mapping[str, Any], ...]
    coverage: Mapping[str, Any]
    excerpt: Mapping[str, Any] | None
    raw: Mapping[str, Any]

    def part(self, part_id: str) -> Part:
        """Return the part with `part_id`.

        Raises:
            KeyError: No such part.
        """
        for part in self.parts:
            if part.id == part_id:
                return part
        raise KeyError(part_id)

    def notes_for(self, part_id: str) -> tuple[Note, ...]:
        """Return a part's notes in time order."""
        return tuple(note for note in self.notes if note.part == part_id)

    def chords_in(self, bar: int) -> tuple[Chord, ...]:
        """Return the chord symbols of one bar in beat order."""
        return tuple(chord for chord in self.chords if chord.bar == bar)

    @property
    def fifths(self) -> int:
        """Concert key signature (flats negative) from the track key."""
        from clangor_visualis_machina.scores.pitch import parse_key

        return parse_key(self.track.key).fifths


def _segment(raw: Mapping[str, Any]) -> Segment:
    meter = raw.get("meter")
    parsed = None
    if meter:
        num, _, den = str(meter).partition("/")
        parsed = (int(num), int(den))
    return Segment(
        section=str(raw["section"]),
        start_s=float(raw["start_s"]),
        end_s=float(raw["end_s"]),
        start_beat=None if raw.get("start_beat") is None else float(raw["start_beat"]),
        qpm=None if raw.get("qpm") is None else float(raw["qpm"]),
        tempo=raw.get("tempo"),
        meter=parsed,
        first_bar=raw.get("first_bar"),
        bars=raw.get("bars"),
        texture=str(raw.get("texture", "")),
        open_space=str(raw.get("open_space", "")),
    )


def _opt_float(value: Any) -> float | None:
    return None if value is None else float(value)


def _note(raw: Mapping[str, Any]) -> Note:
    spelling = raw.get("spelling")
    return Note(
        id=str(raw["id"]),
        part=str(raw["part"]),
        staff=str(raw["staff"]),
        role=str(raw.get("role", "")),
        section=str(raw.get("section", "")),
        start_s=float(raw["start_s"]),
        end_s=float(raw["end_s"]),
        beat=_opt_float(raw.get("beat")),
        beat_q=_opt_float(raw.get("beat_q")),
        dur_q=_opt_float(raw.get("dur_q")),
        bar=raw.get("bar"),
        bar_beat=_opt_float(raw.get("bar_beat")),
        dev_s=_opt_float(raw.get("dev_s")),
        sounding=int(raw["sounding"]),
        written=raw.get("written"),
        spelling=None
        if spelling is None
        else (str(spelling["step"]), int(spelling["alter"]), int(spelling["octave"])),
        velocity=float(raw.get("velocity", 0.7)),
        string=raw.get("string"),
        fret=raw.get("fret"),
        piece=raw.get("piece"),
        articulations=tuple(
            Articulation(str(item["name"]), str(item["status"]))
            for item in raw.get("articulations", ())
        ),
        status=dict(raw.get("status", {})),
    )


def _part(raw: Mapping[str, Any]) -> Part:
    transposition = raw.get("transposition", {})
    clef = raw.get("clef", {})
    tuning = raw.get("tuning")
    return Part(
        id=str(raw["id"]),
        name=str(raw["name"]),
        member=raw.get("member"),
        instrument=str(raw["instrument"]),
        model=raw.get("model"),
        source_part=str(raw.get("source_part", "")),
        kind=str(raw["kind"]),
        short=str(raw.get("short", raw["id"][:4])),
        written_offset=int(transposition.get("written_offset", 0)),
        fifths_shift=int(transposition.get("fifths_shift", 0)),
        transposition=str(transposition.get("text", "")),
        transposition_status=str(transposition.get("status", "exact")),
        clef=(
            str(clef.get("sign", "G")),
            int(clef.get("line", 2)),
            int(clef.get("octave_change", 0)),
        ),
        staves=tuple((str(s["id"]), str(s["kind"])) for s in raw.get("staves", ())),
        tuning=None if tuning is None else tuple(int(p) for p in tuning["strings"]),
        tuning_status=None if tuning is None else str(tuning.get("status", "inferred")),
        pieces=tuple(raw.get("pieces", ())),
    )


def _statuses(where: str, statuses: Mapping[str, Any], problems: list[str]) -> None:
    for field, status in statuses.items():
        if status not in STATUSES:
            problems.append(f"{where}.status.{field}: unknown status {status!r}")


def _check_note(
    note: Note, parts: Mapping[str, Part], tempo: TempoMap, where: str, problems: list[str]
) -> None:
    """Check one note against its part and the time map."""
    part = parts.get(note.part)
    if part is None:
        problems.append(f"{where}: unknown part {note.part!r}")
        return
    if note.staff not in {staff_id for staff_id, _ in part.staves}:
        problems.append(f"{where}: staff {note.staff!r} is not one of {part.id}'s staves")
    if not (math.isfinite(note.start_s) and math.isfinite(note.end_s)):
        problems.append(f"{where}: seconds must be finite")
        return
    if note.start_s < 0 or note.end_s < note.start_s:
        problems.append(f"{where}: needs 0 <= start_s <= end_s")
    if not 0 <= note.sounding <= 127:
        problems.append(f"{where}: sounding pitch {note.sounding} is outside MIDI 0..127")
    if not 0 <= note.velocity <= 1:
        problems.append(f"{where}: velocity must be in 0..1")
    beat_status = note.status_of("beat")
    if beat_status == "missing":
        if note.beat is not None or note.beat_q is not None:
            problems.append(f"{where}: a missing beat must be null")
        if not tempo.segment_at(note.start_s).free:
            problems.append(f"{where}: beat is missing outside a free-time section")
    elif note.beat is None or note.beat_q is None or note.dev_s is None:
        problems.append(f"{where}: beat, beat_q and dev_s are required (status {beat_status})")
    else:
        nominal = tempo.seconds_at(note.beat_q)
        if abs(nominal + note.dev_s - note.start_s) > _BEAT_TOLERANCE_S:
            problems.append(f"{where}: beat_q {note.beat_q} + dev_s does not reach start_s")
        if beat_status == "exact" and abs(note.dev_s) > _BEAT_TOLERANCE_S:
            problems.append(f"{where}: an exact beat cannot deviate {note.dev_s:.4f} s")
        if beat_status not in {"exact", "inferred"}:
            problems.append(f"{where}: beat status must be exact, inferred or missing")
    if part.kind == "fretted":
        if (note.string is None) != (note.fret is None):
            problems.append(f"{where}: string and fret come together")
        if note.fret is not None and not 0 <= int(note.fret) <= 24:
            problems.append(f"{where}: fret {note.fret} is outside 0..24")
        if note.fret is None and note.status_of("fret") != "missing":
            problems.append(f"{where}: a fretted note without a fret must mark it missing")
    elif note.string is not None or note.fret is not None:
        problems.append(f"{where}: only fretted parts carry string and fret")
    if part.kind == "percussion":
        if note.piece is None and note.status_of("piece") != "missing":
            problems.append(f"{where}: a drum hit without a piece must mark it missing")
        elif note.piece is not None and note.piece not in part.pieces:
            problems.append(f"{where}: piece {note.piece!r} is not in {part.id}'s pieces")
    for item in note.articulations:
        if item.status not in STATUSES:
            problems.append(f"{where}: articulation {item.name} has unknown status")
    _statuses(where, note.status, problems)


def parse(document: Mapping[str, Any]) -> ScoreMap:
    """Validate a decoded score-map document and return the typed map.

    Raises:
        ScoreMapError: Any contract rule fails; every failure is listed.
    """
    problems: list[str] = []
    if document.get("schema") != SCHEMA:
        raise ScoreMapError([f"schema: expected {SCHEMA!r}, found {document.get('schema')!r}"])
    try:
        raw_track = document["track"]
        track = Track(
            id=str(raw_track["id"]),
            band_id=str(raw_track["band_id"]),
            album_id=str(raw_track["album_id"]),
            number=int(raw_track["number"]),
            band=str(raw_track["band"]),
            album=str(raw_track["album"]),
            title=str(raw_track["title"]),
            slug=str(raw_track["slug"]),
            key=str(raw_track["key"]),
            meter=str(raw_track["meter"]),
            tempo=str(raw_track["tempo"]),
            duration_s=float(raw_track["duration_s"]),
            album_offset_s=float(raw_track.get("album_offset_s", 0.0)),
            composers=tuple(raw_track.get("composers", ())),
        )
        segments = tuple(_segment(item) for item in document["time"]["segments"])
        parts = tuple(_part(item) for item in document["parts"])
        notes = tuple(_note(item) for item in document["notes"])
        provenance = document["provenance"]
    except (KeyError, TypeError, ValueError) as error:
        raise ScoreMapError([f"structure: {error!r}"]) from error
    if not TRACK_ID.match(track.id):
        problems.append(f"track.id: {track.id!r} is not B-NN/A-NN/NN")
    elif track.id != f"{track.band_id}/{track.album_id}/{track.number:02d}":
        problems.append("track.id: must equal band_id/album_id/number")
    source_hash = str(provenance.get("source_hash", ""))
    if not (source_hash.startswith("sha256:") and _HEX.match(source_hash[7:])):
        problems.append("provenance.source_hash: expected sha256:<64 hex>")
    sources = tuple(provenance.get("sources", ()))
    if not sources:
        problems.append("provenance.sources: at least one source is required")
    for index, source in enumerate(sources):
        if not _HEX.match(str(source.get("sha256", ""))):
            problems.append(f"provenance.sources[{index}].sha256: expected 64 hex digits")
    try:
        tempo = TempoMap(segments)
    except ValueError as error:
        raise ScoreMapError([*problems, f"time.segments: {error}"]) from error
    by_id: dict[str, Part] = {}
    for index, part in enumerate(parts):
        where = f"parts[{index}]"
        if not PART_ID.match(part.id):
            problems.append(f"{where}.id: {part.id!r} is not member-slug.part-slug")
        if part.id in by_id:
            problems.append(f"{where}.id: duplicate {part.id!r}")
        if part.kind not in PART_KINDS:
            problems.append(f"{where}.kind: unknown kind {part.kind!r}")
        if not part.staves or any(not s.startswith(part.id + "/") for s, _ in part.staves):
            problems.append(f"{where}.staves: staff ids must start with '{part.id}/'")
        if part.kind == "production" and part.member is not None:
            problems.append(f"{where}: a production layer has no member credit")
        if part.kind != "production" and not part.member:
            problems.append(f"{where}: a credited part names its member")
        by_id[part.id] = part
    seen: set[str] = set()
    previous = -1.0
    for index, note in enumerate(notes):
        where = f"notes[{index}]"
        if note.id in seen:
            problems.append(f"{where}.id: duplicate {note.id!r}")
        seen.add(note.id)
        if note.start_s < previous - 1e-9:
            problems.append(f"{where}: notes must be in start_s order")
        previous = note.start_s
        _check_note(note, by_id, tempo, where, problems)
    lead = document.get("lead_sheet", {})
    chords = tuple(
        Chord(
            int(c["bar"]), float(c["beat"]), str(c["symbol"]), str(c["written"]), str(c["status"])
        )
        for c in lead.get("chords", ())
    )
    for chord in chords:
        if chord.status not in STATUSES:
            problems.append(f"lead_sheet.chords bar {chord.bar}: unknown status")
        if not 1 <= chord.bar <= len(tempo.bars):
            problems.append(f"lead_sheet.chords: bar {chord.bar} is outside the form")
    if problems:
        raise ScoreMapError(problems)
    return ScoreMap(
        track=track,
        source_hash=source_hash,
        sources=sources,
        credits=tuple(document.get("credits", ())),
        tempo=tempo,
        parts=parts,
        notes=notes,
        chords=chords,
        melody_roles=tuple(lead.get("melody_roles", ())),
        heads=tuple(lead.get("heads", ())),
        coverage=document.get("coverage", {}),
        excerpt=document.get("excerpt"),
        raw=document,
    )


def load(path: Path) -> ScoreMap:
    """Read a score map from ``.json`` or ``.json.gz``.

    Raises:
        ScoreMapError: The document breaks the contract.
        OSError: The file cannot be read.
        ValueError: The file is not JSON.
    """
    payload = path.read_bytes()
    if path.suffix == ".gz":
        payload = gzip.decompress(payload)
    return parse(json.loads(payload.decode("utf-8")))


def status_counts(notes: Iterable[Note], fields: Iterable[str]) -> dict[str, dict[str, int]]:
    """Count statuses per field, for coverage reports and the Print tab's legend."""
    counts: dict[str, dict[str, int]] = {}
    for field in fields:
        tally: dict[str, int] = {}
        for note in notes:
            tally[note.status_of(field)] = tally.get(note.status_of(field), 0) + 1
        counts[field] = tally
    return counts
