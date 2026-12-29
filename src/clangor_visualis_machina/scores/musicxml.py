"""Write a score map as MusicXML and read MusicXML back: the MuseScore interchange path.

MusicXML (partwise, 4.0) is the format MuseScore imports and exports without plugins, so it is
the supported path between CVM's score map and MuseScore composition. Export writes written
pitch with ``<transpose>``, drum pieces as unpitched instruments with ``midi-unpitched`` GM + 1,
guitar as a notation staff plus a six-line TAB staff carrying string and fret, chord symbols as
``<harmony>``, tempo as ``<metronome>`` plus ``<sound tempo>``, sections as rehearsal marks,
per-note velocity as ``dynamics`` and the performance's offset from the grid as ``attack``.

Import reads what MuseScore writes (renamed part ids, its own divisions, backups, ties, chords,
grace and cue notes, nested repeats and endings, transposition and octave-clef changes) into
`Imported`, expanding repeats into playback order. Grace and cue pitches are skipped and
counted; cue notes keep their time. It refuses documents that declare entities.
`roundtrip.py` compares the two sides.
"""

from __future__ import annotations

import io
import re
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict
from dataclasses import dataclass, field, replace
from pathlib import Path

from clangor_visualis_machina.scores import drums
from clangor_visualis_machina.scores.engrave import (
    DIVISIONS,
    FREE_WORDS,
    Engraving,
    Event,
    engrave,
    exchange_beat,
    free_beats,
)
from clangor_visualis_machina.scores.model import Note, Part, ScoreMap
from clangor_visualis_machina.scores.pitch import Spelled, parse_key, spell

SOFTWARE = "Clangor Visualis Machina score exchange 1"
_DOCTYPE = (
    '<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 4.0 Partwise//EN" '
    '"http://www.musicxml.org/dtds/partwise.dtd">'
)
_KINDS = {
    "": "major",
    "maj": "major",
    "m": "minor",
    "min": "minor",
    "7": "dominant",
    "maj7": "major-seventh",
    "m7": "minor-seventh",
    "min7": "minor-seventh",
    "dim": "diminished",
    "dim7": "diminished-seventh",
    "m7b5": "half-diminished",
    "aug": "augmented",
    "sus4": "suspended-fourth",
    "sus2": "suspended-second",
    "6": "major-sixth",
    "m6": "minor-sixth",
    "9": "dominant-ninth",
    "maj9": "major-ninth",
    "m9": "minor-ninth",
}
_CHORD = re.compile(r"^([A-G])([b#]?)(.*)$")
_ARTICULATIONS = {"staccato", "accent", "tenuto", "staccatissimo", "strong-accent"}


class MusicXMLError(ValueError):
    """A MusicXML document cannot be read as a partwise score."""


# ------------------------------------------------------------------------------------------
# Export


def lead_sheet(score: ScoreMap) -> ScoreMap:
    """Return a one-part score holding the melody line at concert pitch.

    The melody is every note whose archive role is a melody role (``head``, ``feature-head``),
    whichever member plays it, re-spelled at concert pitch.
    """
    melody = Part(
        id="lead.melody",
        name="Melody (concert pitch)",
        member=None,
        instrument="melody",
        model=None,
        source_part="",
        kind="pitched",
        short="Mel",
        written_offset=0,
        fifths_shift=0,
        transposition="concert pitch",
        transposition_status="exact",
        clef=("G", 2, 0),
        staves=(("lead.melody/notation", "pitched"),),
        tuning=None,
        tuning_status=None,
        pieces=(),
    )
    notes = []
    for note in score.notes:
        if note.role not in score.melody_roles:
            continue
        part = score.part(note.part)
        spelling = note.spelling
        if spelling is not None and part.written_offset:
            from clangor_visualis_machina.scores.build import _written_steps, transpose_spelled

            back = transpose_spelled(
                Spelled(*spelling), -_written_steps(part.written_offset), -part.written_offset
            )
            spelling = (back.step, back.alter, back.octave)
        notes.append(
            replace(
                note,
                part=melody.id,
                staff="lead.melody/notation",
                written=note.sounding,
                spelling=spelling,
                string=None,
                fret=None,
            )
        )
    return replace(score, parts=(melody,), notes=tuple(notes))


def _sub(parent: ET.Element, tag: str, value: object | None = None, **attrs: str) -> ET.Element:
    """Append a child element with optional text; ``print_object`` becomes ``print-object``."""
    element = ET.SubElement(parent, tag, {k.replace("_", "-"): v for k, v in attrs.items()})
    if value is not None:
        element.text = str(value)
    return element


def _chord_parts(symbol: str) -> tuple[str, int, str, str] | None:
    match = _CHORD.match(symbol)
    if match is None:
        return None
    step, accidental, suffix = match.groups()
    return step, {"b": -1, "#": 1}.get(accidental, 0), _KINDS.get(suffix, "other"), suffix


def _part_name(part: Part) -> str:
    return part.name


def _production_parameter(score: ScoreMap, part: Part) -> int:
    """Return a production layer's most common pitch parameter (its one exported value)."""
    values = [n.sounding for n in score.notes_for(part.id)]
    return max(sorted(set(values)), key=values.count) if values else 60


def _instrument_ids(index: int, part: Part) -> dict[str, str]:
    return {piece: f"P{index}-I{drums.BY_KEY[piece].gm + 1}" for piece in part.pieces}


def _attack(score: ScoreMap, note: Note) -> int:
    """Return the performance's offset from the written onset, in divisions (late positive)."""
    if note.beat_q is not None:
        if not note.dev_s:
            return 0
        segment = score.tempo.segment_for_beat(note.beat_q)
        if segment is None or not segment.qpm:
            return 0
        return round(note.dev_s * segment.qpm / 60 * DIVISIONS)
    spaced = free_beats(score, note)
    placed = exchange_beat(score, note)
    if spaced is None or placed is None:
        return 0
    return round((spaced - placed) * DIVISIONS)


def _write_note(
    parent: ET.Element,
    event: Event,
    head_index: int,
    *,
    part: Part,
    voice: int,
    staff: int,
    staves: int,
    instruments: dict[str, str],
    score: ScoreMap,
) -> None:
    head = event.heads[head_index] if event.heads else None
    attrs: dict[str, str] = {}
    if head is not None and event.first:
        note = head.note
        attack = _attack(score, note)
        if attack:
            attrs["attack"] = str(attack)
        attrs["dynamics"] = f"{note.velocity * 127 / 90 * 100:.2f}"
    element = _sub(parent, "note", **attrs)
    if head_index > 0:
        _sub(element, "chord")
    if head is None:
        _sub(element, "rest")
    elif head.unpitched is not None:
        unpitched = _sub(element, "unpitched")
        _sub(unpitched, "display-step", head.unpitched.step)
        _sub(unpitched, "display-octave", head.unpitched.octave)
    elif head.spelled is not None:
        pitch = _sub(element, "pitch")
        _sub(pitch, "step", head.spelled.step)
        if head.spelled.alter:
            _sub(pitch, "alter", head.spelled.alter)
        _sub(pitch, "octave", head.spelled.octave)
    else:
        unpitched = _sub(element, "unpitched")
        _sub(unpitched, "display-step", "E")
        _sub(unpitched, "display-octave", 4)
    _sub(element, "duration", event.duration)
    if head is not None:
        if event.tie_stop:
            _sub(element, "tie", type="stop")
        if event.tie_start:
            _sub(element, "tie", type="start")
        if head.unpitched is not None and head.unpitched.key in instruments:
            _sub(element, "instrument", id=instruments[head.unpitched.key])
        elif head.unpitched is None and head.spelled is None and "*" in instruments:
            _sub(element, "instrument", id=instruments["*"])
    _sub(element, "voice", voice)
    _sub(element, "type", event.kind)
    for _ in range(event.dots):
        _sub(element, "dot")
    if head is not None and head.unpitched is not None:
        _sub(element, "stem", "down" if head.unpitched.voice == 2 else "up")
        notehead = head.unpitched.notehead
        ghost = "ghost" in head.articulations
        if notehead != "normal" or ghost:
            _sub(element, "notehead", notehead, **({"parentheses": "yes"} if ghost else {}))
    elif head is not None and "ghost" in head.articulations:
        _sub(element, "notehead", "normal", parentheses="yes")
    if staves > 1:
        _sub(element, "staff", staff)
    if head is None:
        return
    notations = ET.Element("notations")
    if event.tie_stop:
        _sub(notations, "tied", type="stop")
    if event.tie_start:
        _sub(notations, "tied", type="start")
    if event.first:
        marks = [a for a in head.articulations if a in _ARTICULATIONS]
        if marks:
            articulations = _sub(notations, "articulations")
            for mark in marks:
                _sub(articulations, mark)
        technical_items = []
        if head.string is not None and head.fret is not None:
            technical_items += [("string", head.string), ("fret", head.fret)]
        if "choke" in head.articulations:
            technical_items.append(("stopped", None))
        if technical_items:
            technical = _sub(notations, "technical")
            for tag, value in technical_items:
                _sub(technical, tag, value)
    if len(notations):
        element.append(notations)


def _attributes(measure_el: ET.Element, part: Part, score: ScoreMap, measure, first: bool) -> None:
    staves = 2 if part.kind == "fretted" else 1
    if not (first or measure.show_meter or (measure.free and measure.rehearsal)):
        return
    attributes = _sub(measure_el, "attributes")
    if first:
        _sub(attributes, "divisions", DIVISIONS)
        if part.kind in {"pitched", "fretted"}:
            key = _sub(attributes, "key")
            _sub(key, "fifths", score.fifths + part.fifths_shift)
            mode = parse_key(score.track.key).mode
            if mode in {
                "major",
                "minor",
                "dorian",
                "phrygian",
                "lydian",
                "mixolydian",
                "aeolian",
                "ionian",
                "locrian",
            }:
                _sub(key, "mode", mode)
    time = _sub(attributes, "time", **({"print-object": "no"} if measure.free else {}))
    _sub(time, "beats", measure.meter[0])
    _sub(time, "beat-type", measure.meter[1])
    if not first:
        return
    if staves > 1:
        _sub(attributes, "staves", staves)
    sign, line, octave = part.clef
    if part.kind in {"percussion", "production"}:
        clef = _sub(attributes, "clef")
        _sub(clef, "sign", "percussion")
    else:
        clef = _sub(attributes, "clef", **({"number": "1"} if staves > 1 else {}))
        _sub(clef, "sign", sign)
        _sub(clef, "line", line)
        if octave:
            _sub(clef, "clef-octave-change", octave)
    if staves > 1:
        tab = _sub(attributes, "clef", number="2")
        _sub(tab, "sign", "TAB")
        _sub(tab, "line", 5)
    if part.kind == "production":
        details = _sub(attributes, "staff-details")
        _sub(details, "staff-lines", 1)
    if staves > 1 and part.tuning is not None:
        details = _sub(attributes, "staff-details", number="2")
        _sub(details, "staff-lines", len(part.tuning))
        for line_number, open_pitch in enumerate(reversed(part.tuning), start=1):
            spelled = spell(open_pitch, 0)
            tuning = _sub(details, "staff-tuning", line=str(line_number))
            _sub(tuning, "tuning-step", spelled.step)
            if spelled.alter:
                _sub(tuning, "tuning-alter", spelled.alter)
            _sub(tuning, "tuning-octave", spelled.octave)
    if part.written_offset + 12 * part.clef[2]:
        # An octave clef already carries its octave; only the rest needs <transpose>.
        from clangor_visualis_machina.scores.pitch import profile_for

        profile = profile_for(part.instrument)
        if profile is not None:
            transpose = _sub(attributes, "transpose")
            _sub(transpose, "diatonic", profile.diatonic)
            _sub(transpose, "chromatic", profile.chromatic)
            if profile.octave_change:
                _sub(transpose, "octave-change", profile.octave_change)


def _directions(measure_el: ET.Element, measure, chords: list, score: ScoreMap) -> None:
    if measure.rehearsal:
        direction = _sub(measure_el, "direction", placement="above")
        kind = _sub(direction, "direction-type")
        _sub(kind, "rehearsal", measure.rehearsal)
    if measure.qpm is not None:
        direction = _sub(measure_el, "direction", placement="above")
        kind = _sub(direction, "direction-type")
        metronome = _sub(kind, "metronome")
        _sub(metronome, "beat-unit", "quarter")
        _sub(metronome, "per-minute", f"{measure.qpm:g}")
        _sub(direction, "sound", tempo=f"{measure.qpm:g}")
    for words in measure.words:
        direction = _sub(measure_el, "direction", placement="above")
        kind = _sub(direction, "direction-type")
        _sub(kind, "words", words)
    del score
    del chords


def _harmony(measure_el: ET.Element, symbol: str, offset: int) -> None:
    parsed = _chord_parts(symbol)
    if parsed is None:
        return
    step, alter, kind, suffix = parsed
    harmony = _sub(measure_el, "harmony")
    root = _sub(harmony, "root")
    _sub(root, "root-step", step)
    if alter:
        _sub(root, "root-alter", alter)
    _sub(harmony, "kind", kind, text=suffix)
    if offset:
        _sub(harmony, "offset", offset)


def export_tree(
    score: ScoreMap, *, layout: str = "arrangement", parts: tuple[str, ...] | None = None
) -> tuple[ET.Element, Engraving]:
    """Build the MusicXML tree and the engraving it was written from.

    Args:
        score: The score map.
        layout: ``arrangement`` (all parts, chords on the top staff), ``lead-sheet`` (melody
            and chords at concert pitch) or ``part`` (the parts named in `parts`).
        parts: Part ids for ``part`` layout; all parts otherwise.

    Raises:
        KeyError: A named part does not exist.
        ValueError: The layout is unknown.
    """
    if layout == "lead-sheet":
        score = lead_sheet(score)
        parts = None
    elif layout == "arrangement":
        parts = None
    elif layout != "part":
        raise ValueError(f"unknown layout {layout!r}")
    engraving = engrave(score, parts)
    chosen = [score.part(p) for p in engraving.lanes]
    root = ET.Element("score-partwise", version="4.0")
    work = _sub(root, "work")
    _sub(work, "work-title", score.track.title)
    _sub(root, "movement-title", score.track.title)
    identification = _sub(root, "identification")
    for composer in score.track.composers:
        _sub(identification, "creator", composer, type="composer")
    encoding = _sub(identification, "encoding")
    _sub(encoding, "software", SOFTWARE)
    misc = _sub(identification, "miscellaneous")
    for name, value in (
        ("cvm-track-id", score.track.id),
        ("cvm-source-hash", score.source_hash),
        ("cvm-schema", "cvm.score-map/1"),
        ("cvm-layout", layout),
        ("cvm-band", score.track.band),
        ("cvm-album", score.track.album),
    ):
        _sub(misc, "miscellaneous-field", value, name=name)
    part_list = _sub(root, "part-list")
    instrument_maps: dict[str, dict[str, str]] = {}
    for index, part in enumerate(chosen, start=1):
        score_part = _sub(part_list, "score-part", id=f"P{index}")
        ident = _sub(score_part, "identification")
        ident_misc = _sub(ident, "miscellaneous")
        _sub(ident_misc, "miscellaneous-field", part.id, name="cvm-part-id")
        _sub(score_part, "part-name", _part_name(part))
        _sub(score_part, "part-abbreviation", f"{part.short}.")
        if part.kind == "percussion":
            instrument_maps[part.id] = _instrument_ids(index, part)
            for piece_key, instrument_id in instrument_maps[part.id].items():
                instrument = _sub(score_part, "score-instrument", id=instrument_id)
                _sub(instrument, "instrument-name", drums.BY_KEY[piece_key].name)
            for piece_key, instrument_id in instrument_maps[part.id].items():
                midi = _sub(score_part, "midi-instrument", id=instrument_id)
                _sub(midi, "midi-channel", 10)
                _sub(midi, "midi-unpitched", drums.BY_KEY[piece_key].gm + 1)
        elif part.kind == "production":
            parameter = _production_parameter(score, part)
            instrument_id = f"P{index}-I{parameter + 1}"
            instrument_maps[part.id] = {"*": instrument_id}
            instrument = _sub(score_part, "score-instrument", id=instrument_id)
            _sub(instrument, "instrument-name", part.instrument.title())
            from clangor_visualis_machina.scores.pitch import profile_for

            profile = profile_for(part.instrument)
            midi = _sub(score_part, "midi-instrument", id=instrument_id)
            _sub(midi, "midi-channel", index if index < 10 else index + 1)
            _sub(midi, "midi-program", (profile.program if profile else 0) + 1)
            _sub(midi, "midi-unpitched", parameter + 1)
        else:
            instrument = _sub(score_part, "score-instrument", id=f"P{index}-I1")
            _sub(instrument, "instrument-name", part.instrument.title())
            from clangor_visualis_machina.scores.pitch import profile_for

            profile = profile_for(part.instrument)
            midi = _sub(score_part, "midi-instrument", id=f"P{index}-I1")
            _sub(midi, "midi-channel", index if index < 10 else index + 1)
            _sub(midi, "midi-program", (profile.program if profile else 0) + 1)
    chords_by_bar: dict[int, list] = defaultdict(list)
    for chord in score.chords:
        chords_by_bar[chord.bar].append(chord)
    for index, part in enumerate(chosen, start=1):
        part_el = _sub(root, "part", id=f"P{index}")
        lanes = engraving.lanes[part.id]
        staves = 2 if part.kind == "fretted" else 1
        for m_index, measure in enumerate(engraving.measures):
            measure_el = _sub(part_el, "measure", number=str(measure.number))
            _attributes(measure_el, part, score, measure, m_index == 0)
            if index == 1:
                _directions(measure_el, measure, [], score)
                if not measure.free and layout != "part":
                    for chord in chords_by_bar.get(measure.number, []):
                        if chord.symbol != "N.C.":
                            _harmony(measure_el, chord.symbol, round(chord.beat * DIVISIONS))
            for l_index, lane in enumerate(lanes):
                if l_index:
                    backup = _sub(measure_el, "backup")
                    _sub(backup, "duration", measure.length)
                for event in lane.measures[m_index]:
                    count = max(1, len(event.heads))
                    for head_index in range(count):
                        _write_note(
                            measure_el,
                            event,
                            head_index,
                            part=part,
                            voice=lane.voice,
                            staff=lane.staff,
                            staves=staves,
                            instruments=instrument_maps.get(part.id, {}),
                            score=score,
                        )
    return root, engraving


def export_bytes(
    score: ScoreMap, *, layout: str = "arrangement", parts: tuple[str, ...] | None = None
) -> bytes:
    """Serialize `export_tree` as an uncompressed ``.musicxml`` document (UTF-8)."""
    root, _ = export_tree(score, layout=layout, parts=parts)
    ET.indent(root, space=" ")
    body = ET.tostring(root, encoding="unicode")
    return f'<?xml version="1.0" encoding="UTF-8"?>\n{_DOCTYPE}\n{body}\n'.encode()


# ------------------------------------------------------------------------------------------
# Import


@dataclass(slots=True)
class ImportedNote:
    """One note after ties are merged and repeats unrolled; onsets in quarter notes."""

    onset: float
    duration: float
    sounding: int | None
    written: Spelled | None
    gm: int | None
    articulations: frozenset[str]
    string: int | None
    fret: int | None
    voice: str
    staff: int
    attack: float
    dynamics: float | None
    free: bool
    measure: int


@dataclass(slots=True)
class ImportedPart:
    """One imported part: names, transposition, tuning and notes."""

    xml_id: str
    cvm_id: str | None
    name: str
    abbreviation: str
    member: str | None
    instrument: str
    unpitched: bool
    chromatic: int
    tuning: tuple[int, ...] | None
    fifths: int | None = None
    mode: str | None = None
    clef: str | None = None
    clef_octave: int = 0
    notes: list[ImportedNote] = field(default_factory=list)


@dataclass(slots=True)
class Imported:
    """A MusicXML score in playback order."""

    title: str
    misc: dict[str, str]
    software: str
    parts: list[ImportedPart]
    tempos: list[tuple[float, float]]
    measures: list[tuple[int, float, float, tuple[int, int], bool]]
    chords: list[tuple[float, str]]
    rehearsals: list[tuple[float, str]]
    repeats: int
    endings: int
    order: list[int]
    grace_skipped: int
    unsupported: list[str]


def read_path(path: Path) -> Imported:
    """Read a ``.musicxml``/``.xml`` or compressed ``.mxl`` file.

    Raises:
        MusicXMLError: The file is not a readable partwise MusicXML score.
        OSError: The file cannot be read.
    """
    return read_bytes(path.read_bytes())


def _unzip(data: bytes) -> bytes:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        names = archive.namelist()
        target = None
        if "META-INF/container.xml" in names:
            container = ET.fromstring(archive.read("META-INF/container.xml"))
            for element in container.iter():
                if element.tag.endswith("rootfile") and element.get("full-path"):
                    target = element.get("full-path")
                    break
        if target is None:
            candidates = [n for n in names if n.endswith((".xml", ".musicxml")) and "/" not in n]
            if not candidates:
                raise MusicXMLError("compressed MusicXML has no root score")
            target = candidates[0]
        return archive.read(target)


def read_bytes(data: bytes) -> Imported:
    """Read MusicXML bytes (plain or ``.mxl`` zip) into playback order.

    Raises:
        MusicXMLError: Entities are declared, the root is not ``score-partwise``, or a
            required element is malformed.
    """
    if data[:2] == b"PK":
        data = _unzip(data)
    head = data[:4096].decode("utf-8", "replace")
    if "<!ENTITY" in head or "<!ENTITY" in data.decode("utf-8", "replace")[:200000]:
        raise MusicXMLError("documents that declare entities are refused")
    try:
        root = ET.fromstring(data)
    except ET.ParseError as error:
        raise MusicXMLError(f"not well-formed XML: {error}") from error
    if root.tag == "score-timewise":
        raise MusicXMLError("timewise MusicXML is not supported; export partwise from MuseScore")
    if root.tag != "score-partwise":
        raise MusicXMLError(f"root element is {root.tag!r}, not score-partwise")
    title = (root.findtext("work/work-title") or root.findtext("movement-title") or "").strip()
    misc = {
        f.get("name", ""): (f.text or "").strip()
        for f in root.findall("identification/miscellaneous/miscellaneous-field")
    }
    software = " ".join(
        (s.text or "").strip() for s in root.findall("identification/encoding/software")
    )
    part_info: dict[str, dict] = {}
    for score_part in root.findall("part-list/score-part"):
        xml_id = score_part.get("id", "")
        instruments = {}
        for midi in score_part.findall("midi-instrument"):
            unpitched = midi.findtext("midi-unpitched")
            if unpitched:
                instruments[midi.get("id", "")] = int(unpitched) - 1
        cvm_id = None
        for f in score_part.findall("identification/miscellaneous/miscellaneous-field"):
            if f.get("name") == "cvm-part-id":
                cvm_id = (f.text or "").strip()
        part_info[xml_id] = {
            "name": (score_part.findtext("part-name") or "").strip(),
            "abbreviation": (score_part.findtext("part-abbreviation") or "").strip(),
            "instruments": instruments,
            "cvm_id": cvm_id,
        }
    parts_el = root.findall("part")
    if not parts_el:
        raise MusicXMLError("score has no parts")
    structure = _structure(parts_el[0])
    order = _playback_order(structure)
    starts: dict[int, float] = {}
    measures: list[tuple[int, float, float, tuple[int, int], bool]] = []
    cursor = 0.0
    playback_starts: list[float] = []
    for index in order:
        info = structure[index]
        playback_starts.append(cursor)
        measures.append((info["number"], cursor, info["length"], info["meter"], info["free"]))
        cursor += info["length"]
    del starts
    tempos: list[tuple[float, float]] = []
    chords: list[tuple[float, str]] = []
    rehearsals: list[tuple[float, str]] = []
    for position, index in enumerate(order):
        base = playback_starts[position]
        info = structure[index]
        for offset, qpm in info["tempos"]:
            tempos.append((base + offset, qpm))
        for offset, symbol in info["chords"]:
            chords.append((base + offset, symbol))
        for offset, text in info["rehearsals"]:
            rehearsals.append((base + offset, text))
    parts: list[ImportedPart] = []
    grace = 0
    unsupported: list[str] = []
    for part_el in parts_el:
        info = part_info.get(
            part_el.get("id", ""),
            {"name": "", "abbreviation": "", "instruments": {}, "cvm_id": None},
        )
        imported, skipped = _read_part(part_el, info, structure, order, playback_starts)
        grace += skipped
        parts.append(imported)
    for tag in ("segno", "coda", "dacapo", "dalsegno", "fine"):
        if root.find(f".//sound[@{tag}]") is not None or root.find(f".//{tag}") is not None:
            unsupported.append(f"{tag} jumps are not expanded")
    return Imported(
        title=title,
        misc=misc,
        software=software,
        parts=parts,
        tempos=sorted(set(tempos)),
        measures=measures,
        chords=chords,
        rehearsals=rehearsals,
        repeats=sum(1 for s in structure if s["backward"]),
        endings=sum(1 for s in structure if s["endings"]),
        order=[structure[i]["number"] for i in order],
        grace_skipped=grace,
        unsupported=sorted(set(unsupported)),
    )


def _structure(part_el: ET.Element) -> list[dict]:
    """Read measure lengths, meters, repeats, endings, tempos, chords and marks (first part)."""
    divisions = 1
    meter = (4, 4)
    free = False
    open_endings: set[int] = set()
    result = []
    for measure in part_el.findall("measure"):
        for attributes in measure.findall("attributes"):
            if attributes.findtext("divisions"):
                divisions = int(float(attributes.findtext("divisions") or 1))
            time = attributes.find("time")
            if time is not None and time.findtext("beats"):
                beats = time.findtext("beats") or "4"
                meter = (
                    sum(int(b) for b in beats.split("+")),
                    int(time.findtext("beat-type") or 4),
                )
        info = {
            "number": _measure_number(measure.get("number", "0")),
            "meter": meter,
            "forward": False,
            "backward": False,
            "times": 2,
            "endings": set(),
            "tempos": [],
            "chords": [],
            "rehearsals": [],
            "free": False,
            "length": 0.0,
        }
        position = 0
        longest = 0
        for child in measure:
            tag = child.tag
            if tag == "note":
                # Chord heads sound with the note before them and grace notes take no time;
                # every other note (cue notes included) moves the cursor by its duration.
                if child.find("chord") is None and child.find("grace") is None:
                    position += int(float(child.findtext("duration") or 0))
                longest = max(longest, position)
            elif tag == "backup":
                position -= int(float(child.findtext("duration") or 0))
            elif tag == "forward":
                position += int(float(child.findtext("duration") or 0))
                longest = max(longest, position)
            elif tag == "direction":
                offset = position + int(float(child.findtext("offset") or 0))
                sound = child.find("sound")
                if sound is not None and sound.get("tempo"):
                    info["tempos"].append((offset / divisions, float(sound.get("tempo"))))
                for words in child.findall("direction-type/words"):
                    if (words.text or "").strip().startswith(FREE_WORDS):
                        free = True
                for mark in child.findall("direction-type/rehearsal"):
                    text = (mark.text or "").strip()
                    info["rehearsals"].append((offset / divisions, text))
                    if (
                        not any(
                            (w.text or "").strip().startswith(FREE_WORDS)
                            for w in child.findall("direction-type/words")
                        )
                        and info["rehearsals"]
                        and free
                        and not _free_words_here(measure)
                    ):
                        free = False
            elif tag == "sound" and child.get("tempo"):
                info["tempos"].append((position / divisions, float(child.get("tempo"))))
            elif tag == "harmony":
                symbol = _harmony_symbol(child)
                offset = position + int(float(child.findtext("offset") or 0))
                if symbol:
                    info["chords"].append((offset / divisions, symbol))
            elif tag == "barline":
                repeat = child.find("repeat")
                if repeat is not None:
                    if repeat.get("direction") == "forward":
                        info["forward"] = True
                    elif repeat.get("direction") == "backward":
                        info["backward"] = True
                        info["times"] = int(repeat.get("times", "2"))
                for ending in child.findall("ending"):
                    numbers = {int(n) for n in re.findall(r"\d+", ending.get("number", ""))}
                    kind = ending.get("type", "")
                    if kind == "start":
                        open_endings = numbers
                        info["endings"] = set(numbers)
                    elif kind in {"stop", "discontinue"}:
                        info["endings"] = set(numbers or open_endings)
                        open_endings = set()
        if open_endings and not info["endings"]:
            info["endings"] = set(open_endings)
        info["free"] = free
        nominal = meter[0] * 4 / meter[1]
        info["length"] = max(longest / divisions, 0.0) or nominal
        result.append(info)
    return result


def _free_words_here(measure: ET.Element) -> bool:
    return any(
        (w.text or "").strip().startswith(FREE_WORDS)
        for w in measure.findall("direction/direction-type/words")
    )


def _measure_number(text: str) -> int:
    match = re.match(r"-?\d+", text)
    return int(match.group(0)) if match else 0


def _harmony_symbol(harmony: ET.Element) -> str:
    step = harmony.findtext("root/root-step")
    if not step:
        return ""
    alter = int(float(harmony.findtext("root/root-alter") or 0))
    kind = harmony.find("kind")
    suffix = ""
    if kind is not None:
        suffix = kind.get("text")
        if suffix is None:
            inverse = {v: k for k, v in _KINDS.items() if k not in {"min", "min7", "maj"}}
            suffix = inverse.get((kind.text or "").strip(), "")
    return f"{step}{ {-1: 'b', 1: '#'}.get(alter, '') }{suffix}".replace(" ", "")


def _playback_order(structure: list[dict]) -> list[int]:
    """Unroll repeats and numbered endings into the order measures are played.

    Each forward repeat opens a repeat level (a frame of start measure and pass number), so
    repeats nest; a backward repeat with no forward repeat open repeats from the beginning or
    from just after the previous finished repeat. A measure inside an ending plays only on the
    passes its numbers name; a backward repeat jumps back until its level has played ``times``
    passes. A level whose backward repeat sits in a first ending that its last pass skips
    finishes where the endings end.
    """
    order: list[int] = []
    frames: list[list[int]] = []  # [start index, pass] per open forward repeat, innermost last
    implicit = [0, 1]  # the level with no forward repeat
    closing: list[int] | None = None

    def finish(frame: list[int], after: int) -> None:
        if frame is implicit:
            implicit[:] = [after, 1]
            return
        frames.remove(frame)
        if not frames:
            implicit[:] = [after, 1]

    index = 0
    guard = 0
    while index < len(structure) and guard < 100000:
        guard += 1
        info = structure[index]
        if closing is not None and not info["endings"]:
            finish(closing, index)
            closing = None
        if info["forward"] and not (frames and frames[-1][0] == index):
            frames.append([index, 1])
        frame = frames[-1] if frames else implicit
        if info["endings"] and frame[1] not in info["endings"]:
            if info["backward"]:
                closing = frame
            index += 1
            continue
        order.append(index)
        if info["backward"]:
            if frame[1] < info["times"]:
                frame[1] += 1
                index = frame[0]
                continue
            finish(frame, index + 1)
        index += 1
    return order


def _read_part(
    part_el: ET.Element,
    info: dict,
    structure: list[dict],
    order: list[int],
    playback_starts: list[float],
) -> tuple[ImportedPart, int]:
    """Read one part's notes per document measure, then lay them out in playback order."""
    name = info["name"]
    member_match = re.search(r"\(([^)]+)\)\s*$", name)
    instrument = re.sub(r"\s*\([^)]*\)\s*$", "", name).strip().lower()
    divisions = 1
    chromatic = 0
    fifths: int | None = None
    mode: str | None = None
    clef_name: str | None = None
    # Octave clefs per staff and the transposition in force, as the document reaches each
    # note; every note keeps its own, so a mid-score change never rewrites earlier notes.
    clef_octaves: dict[int, int] = {}
    opening: tuple[int, int] | None = None
    tuning: list[tuple[int, int]] = []
    tab_staves: set[int] = set()
    unpitched_seen = False
    per_measure: list[list[dict]] = []
    grace = 0
    for measure in part_el.findall("measure"):
        notes: list[dict] = []
        position = 0
        last_onset = 0
        for child in measure:
            if child.tag == "attributes":
                if child.findtext("divisions"):
                    divisions = int(float(child.findtext("divisions") or 1))
                key = child.find("key")
                if key is not None and fifths is None and key.findtext("fifths") is not None:
                    fifths = int(key.findtext("fifths") or 0)
                    mode = key.findtext("mode")
                for clef in child.findall("clef"):
                    if (clef.findtext("sign") or "") != "TAB":
                        clef_octaves[int(clef.get("number", "1"))] = int(
                            clef.findtext("clef-octave-change") or 0
                        )
                    if clef_name is None and clef.get("number", "1") == "1":
                        clef_name = "{}{}{}".format(
                            clef.findtext("sign") or "",
                            clef.findtext("line") or "",
                            {"-1": "8vb", "1": "8va"}.get(
                                clef.findtext("clef-octave-change") or "", ""
                            ),
                        )
                transpose = child.find("transpose")
                if transpose is not None:
                    chromatic = int(float(transpose.findtext("chromatic") or 0)) + 12 * int(
                        float(transpose.findtext("octave-change") or 0)
                    )
                for clef in child.findall("clef"):
                    if (clef.findtext("sign") or "") == "TAB":
                        tab_staves.add(int(clef.get("number", "1")))
                for details in child.findall("staff-details"):
                    lines = []
                    for tuning_el in details.findall("staff-tuning"):
                        step = tuning_el.findtext("tuning-step") or "E"
                        alter = int(float(tuning_el.findtext("tuning-alter") or 0))
                        octave = int(tuning_el.findtext("tuning-octave") or 4)
                        lines.append(
                            (int(tuning_el.get("line", "1")), Spelled(step, alter, octave).midi)
                        )
                    if lines:
                        tuning = lines
                        tab_staves.add(int(details.get("number", "1")))
            elif child.tag == "backup":
                position -= int(float(child.findtext("duration") or 0))
            elif child.tag == "forward":
                position += int(float(child.findtext("duration") or 0))
            elif child.tag == "note":
                if child.find("grace") is not None:
                    grace += 1
                    continue
                duration = int(float(child.findtext("duration") or 0))
                if child.find("chord") is not None:
                    onset = last_onset
                else:
                    onset = position
                    position += duration
                last_onset = onset
                if child.find("cue") is not None:
                    # A cue shows another part's line: its pitches are skipped, its time kept.
                    grace += 1
                    continue
                if child.find("rest") is not None:
                    continue
                staff = int(child.findtext("staff") or 1)
                if opening is None:
                    opening = (chromatic, clef_octaves.get(1, 0))
                record = {
                    "chromatic": chromatic,
                    "clef_octave": clef_octaves.get(staff, 0),
                    "onset": onset / divisions,
                    "duration": duration / divisions,
                    "voice": child.findtext("voice") or "1",
                    "staff": staff,
                    "tie_start": any(t.get("type") == "start" for t in child.findall("tie")),
                    "tie_stop": any(t.get("type") == "stop" for t in child.findall("tie")),
                    "written": None,
                    "gm": None,
                    "articulations": set(),
                    "string": None,
                    "fret": None,
                    "attack": float(child.get("attack", "0")) / divisions,
                    "dynamics": float(child.get("dynamics")) if child.get("dynamics") else None,
                }
                pitch = child.find("pitch")
                unpitched = child.find("unpitched")
                if pitch is not None:
                    record["written"] = Spelled(
                        pitch.findtext("step") or "C",
                        int(float(pitch.findtext("alter") or 0)),
                        int(pitch.findtext("octave") or 4),
                    )
                elif unpitched is not None:
                    unpitched_seen = True
                    instrument_el = child.find("instrument")
                    gm = (
                        info["instruments"].get(instrument_el.get("id", ""))
                        if instrument_el is not None
                        else None
                    )
                    if gm is None:
                        piece = drums.piece_for_display(
                            unpitched.findtext("display-step") or "E",
                            int(unpitched.findtext("display-octave") or 4),
                            (child.findtext("notehead") or "").strip(),
                        )
                        gm = piece.gm if piece else None
                    record["gm"] = gm
                notehead = child.find("notehead")
                if notehead is not None and notehead.get("parentheses") == "yes":
                    record["articulations"].add("ghost")
                for mark in child.findall("notations/articulations/*"):
                    record["articulations"].add(mark.tag)
                if child.find("notations/technical/stopped") is not None:
                    record["articulations"].add("choke")
                string = child.findtext("notations/technical/string")
                fret = child.findtext("notations/technical/fret")
                if string and fret:
                    record["string"], record["fret"] = int(string), int(fret)
                notes.append(record)
        per_measure.append(notes)
    if opening is None:
        opening = (chromatic, clef_octaves.get(1, 0))
    ordered_tuning = None
    if tuning:
        by_line = dict(tuning)
        ordered_tuning = tuple(by_line[line] for line in sorted(by_line, reverse=True))
    part = ImportedPart(
        xml_id=part_el.get("id", ""),
        cvm_id=info.get("cvm_id"),
        name=name,
        abbreviation=info.get("abbreviation", ""),
        member=member_match.group(1) if member_match else None,
        instrument=instrument,
        unpitched=unpitched_seen,
        chromatic=opening[0],
        tuning=ordered_tuning,
        fifths=fifths,
        mode=mode,
        clef=clef_name,
        clef_octave=opening[1],
    )
    flat: list[dict] = []
    for position, index in enumerate(order):
        base = playback_starts[position]
        for record in per_measure[index] if index < len(per_measure) else []:
            item = dict(record)
            item["onset"] = base + record["onset"]
            item["measure"] = structure[index]["number"]
            item["free"] = structure[index]["free"]
            flat.append(item)
    merged = _merge_ties(flat)
    if tab_staves:
        merged = _pair_tab(merged, tab_staves, ordered_tuning)
    for record in merged:
        pitch = record["written"]
        sounding = None if pitch is None else pitch.midi + record["chromatic"]
        # Written means "as read against a plain clef", the map's convention: an octave clef's
        # octave moves the written pitch, not the sounding one.
        octave_shift = record["clef_octave"]
        written = None if pitch is None else replace(pitch, octave=pitch.octave - octave_shift)
        part.notes.append(
            ImportedNote(
                onset=round(record["onset"], 6),
                duration=round(record["duration"], 6),
                sounding=sounding if record["gm"] is None else record["gm"],
                written=written,
                gm=record["gm"],
                articulations=frozenset(record["articulations"]),
                string=record["string"],
                fret=record["fret"],
                voice=record["voice"],
                staff=record["staff"],
                attack=record["attack"],
                dynamics=record["dynamics"],
                free=record["free"],
                measure=record["measure"],
            )
        )
    part.notes.sort(key=lambda n: (n.onset, n.sounding or 0))
    return part, grace


def _pitch_key(record: dict) -> tuple:
    written = record["written"]
    return (
        record["staff"],
        record["voice"],
        None if written is None else written.midi,
        record["gm"],
    )


def _merge_ties(records: list[dict]) -> list[dict]:
    """Join tied notes into one note per attack."""
    records.sort(key=lambda r: (r["onset"], r["staff"]))
    open_ties: dict[tuple, dict] = {}
    result: list[dict] = []
    for record in records:
        key = _pitch_key(record)
        held = open_ties.get(key)
        if (
            record["tie_stop"]
            and held is not None
            and abs(held["onset"] + held["duration"] - record["onset"]) < 1e-6
        ):
            held["duration"] += record["duration"]
            if not record["tie_start"]:
                del open_ties[key]
            continue
        result.append(record)
        if record["tie_start"]:
            open_ties[key] = record
    return result


def _pair_tab(
    records: list[dict], tab_staves: set[int], tuning: tuple[int, ...] | None
) -> list[dict]:
    """Move string and fret from TAB-staff notes onto the matching notation-staff notes.

    A TAB note pairs with the notation note at the same onset that sounds the same pitch
    (open string plus fret, against written pitch plus that note's transposition). Writers
    disagree about which pitch a TAB staff spells (CVM writes written pitch, MuseScore 3
    sounding pitch), so the fret, not the spelled pitch, decides.
    """
    tab = [r for r in records if r["staff"] in tab_staves]
    notation = [r for r in records if r["staff"] not in tab_staves]
    if not notation:
        return tab
    waiting: dict[float, list[dict]] = defaultdict(list)
    for record in tab:
        if record["string"] is not None:
            waiting[round(record["onset"], 6)].append(record)

    def sounds(record: dict) -> int | None:
        if tuning is None or record["string"] is None or not 1 <= record["string"] <= len(tuning):
            return None
        return tuning[record["string"] - 1] + record["fret"]

    for record in notation:
        if record["string"] is not None or record["written"] is None:
            continue
        candidates = waiting.get(round(record["onset"], 6), [])
        target = record["written"].midi + record["chromatic"]
        match = next((c for c in candidates if sounds(c) == target), None)
        if match is None:
            match = next(
                (
                    c
                    for c in candidates
                    if c["written"] is not None
                    and (c["written"].midi - record["written"].midi) % 12 == 0
                ),
                None,
            )
        if match is not None:
            candidates.remove(match)
            record["string"], record["fret"] = match["string"], match["fret"]
    return notation


def note_key(note: Note) -> tuple[float, int]:
    """Comparison key for a map note on the exchange axis (used by `roundtrip`)."""
    return (note.beat_q or 0.0, note.sounding)
