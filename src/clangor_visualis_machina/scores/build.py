"""Build a ``cvm.score-map/1`` document from a track doc and its hash-pinned archive.

Run from the repository: the track, album and band docs under ``albums/`` and ``bands/`` are
not installed with the package, so the built map ships as package data (``scores/maps/``) and
the player only reads it. Nothing here writes a doc or an archive.

Sources and what each is trusted for:

- The bundled archive (``window.<NAME>.tracks[i].events``), verified against the catalog
  index's SHA-256 pin: performance seconds, sounding MIDI, velocity, piece and role names,
  section boundaries. These are what the listener hears.
- The track doc: form (bars, meters, ``@`` tempo changes, free time), chord chart, ABC heads,
  key and credits. These lay out the beat clock and the lead sheet.
- The band doc: nothing numeric; it is hashed so a roster change marks the map stale.

Every value that is not read verbatim carries a status (see `model.py`), and the coverage
block lists what is missing, inferred or in conflict, with reasons.

Usage::

    uv run python -m clangor_visualis_machina.scores build B-03/A-04/02
"""

from __future__ import annotations

import gzip
import hashlib
import itertools
import json
import re
import statistics
import tomllib
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from clangor_visualis_machina import notation
from clangor_visualis_machina.registry import slugify
from clangor_visualis_machina.scores import abc, drums, fretboard
from clangor_visualis_machina.scores.model import SCHEMA, parse
from clangor_visualis_machina.scores.pitch import (
    Spelled,
    parse_key,
    profile_for,
    spell,
)
from clangor_visualis_machina.scores.tempo import TempoMap, layout

BUILDER = "cvm-score-build/1"
# Beats are quantized to sixteenth notes for notation.
GRID = 0.25
# A beat this close to its grid line (seconds) is exact rather than quantized.
EXACT_S = 0.001
MAPS_DIR = Path(__file__).with_name("maps")
# Roles in the archive whose notes carry the tune (the lead sheet's melody line).
MELODY_ROLES = ("head", "feature-head")
# Score order: reeds, fretted, harp, bass, kit, production layers.
FAMILY_ORDER = (
    "tenor saxophone",
    "baritone saxophone",
    "fuzz guitar",
    "harp",
    "centered sub-bass",
    "acoustic drum kit",
    "rain",
)


class BuildError(RuntimeError):
    """A source is missing, unpinned, or inconsistent with another source."""


@dataclass(frozen=True, slots=True)
class TrackSpec:
    """Where one prototype track's sources live and how archive parts map to credits.

    Attributes:
        track_id: Catalog identity ``B-NN/A-NN/NN``.
        track_doc: Track doc, relative to the repository root.
        album_doc: Album doc, relative to the repository root.
        band_doc: Band doc, relative to the repository root.
        archive: Bundled archive, relative to the repository root.
        variable: ``window.<NAME>`` holding the archive's album JSON.
        parts: Archive part key to ``(member, credited part)``; None marks an uncredited
            production layer. Every named credit must exist in the track card.
    """

    track_id: str
    track_doc: str
    album_doc: str
    band_doc: str
    archive: str
    variable: str
    parts: Mapping[str, tuple[str, str] | None]


# The one prototype track (#102). Bulk backfill (#103) extends this registry.
PROTOTYPES: dict[str, TrackSpec] = {
    "B-03/A-04/02": TrackSpec(
        track_id="B-03/A-04/02",
        track_doc="albums/B-03-nurse-log/A-04-low-water-ward/tracks/02-code-blue-at-half-speed.md",
        album_doc="albums/B-03-nurse-log/A-04-low-water-ward/album.md",
        band_doc="bands/B-03-nurse-log.md",
        archive="src/clangor_visualis_machina/albums/nurse-log-low-water-ward.html.gz",
        variable="NL4_ALBUM",
        parts={
            "tenor": ("Tavi Reed", "tenor saxophone"),
            "baritone": ("Quinn Reed", "baritone saxophone"),
            "guitar": ("Hollis Chord", "fuzz guitar"),
            "harp": ("Mira Fern", "harp"),
            "bass": ("Briar Root", "centered sub-bass"),
            "drums": ("Oren Floor", "acoustic drum kit"),
            "rain": None,
        },
    )
}


def map_filename(track_id: str) -> str:
    """Return the package-data filename for a track's map (``B-03-A-04-02.score.json.gz``)."""
    return track_id.replace("/", "-") + ".score.json.gz"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _card(text: str) -> dict[str, Any]:
    match = re.search(r"```toml\n(.*?)\n```", text, re.DOTALL)
    if match is None:
        raise BuildError("doc has no toml card")
    return tomllib.loads(match.group(1))


def _section(text: str, heading: str) -> str:
    """Return the body under a ``###`` heading up to the next heading of that level or higher."""
    match = re.search(rf"^### {re.escape(heading)}\s*\n(.*?)(?=^#{{1,3}} )", text, re.M | re.S)
    if match is None:
        raise BuildError(f"track doc has no '### {heading}' section")
    return match.group(1)


def _blocks(text: str, tag: str) -> list[str]:
    return re.findall(rf"```{tag}\n(.*?)\n```", text, re.DOTALL)


def form_rows(text: str) -> list[tuple[str, str, str, str, str]]:
    """Read the ``### Form`` table as ``(section, bars, meter, texture, open space)`` rows."""
    rows = []
    for line in _section(text, "Form").splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 5 or cells[0] in {"Section", ""} or set(cells[0]) <= {"-"}:
            continue
        rows.append((cells[0], cells[1], cells[2], cells[3], cells[4]))
    if not rows:
        raise BuildError("form table is empty")
    return rows


def chord_chart(text: str) -> dict[str, list[str]]:
    """Expand the ``chords`` block to one token string per bar for each section.

    ``A2 = A1`` copies a section; continuation lines extend the section above.
    """
    blocks = _blocks(text, "chords")
    if not blocks:
        return {}
    bars: dict[str, list[str]] = {}
    current = ""
    for line in blocks[0].splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        alias = re.match(r"^([^|=\s]+)\s*=\s*(\S+)$", stripped)
        if alias:
            bars[alias.group(1)] = list(bars.get(alias.group(2), []))
            continue
        if not stripped.startswith("|"):
            current, _, stripped = stripped.partition("|")
            current = current.strip()
            stripped = "|" + stripped
            bars.setdefault(current, [])
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        bars[current].extend(cells)
    return bars


def _archive_track(
    archive: Path, variable: str, number: int
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Return ``(album json, track json)`` from a bundled archive without writing it."""
    html = gzip.decompress(archive.read_bytes()).decode("utf-8")
    match = re.search(rf"window\.{re.escape(variable)}\s*=\s*(\{{.*?\}})\s*;", html, re.DOTALL)
    if match is None:
        raise BuildError(f"{archive.name} has no window.{variable}")
    album = json.loads(match.group(1))
    tracks = [t for t in album.get("tracks", []) if t.get("number") == number]
    if len(tracks) != 1:
        raise BuildError(f"{archive.name} has no unique track {number}")
    return album, tracks[0]


def _catalog_album(root: Path, band_id: str, album_id: str) -> dict[str, Any]:
    index = json.loads((root / "src/clangor_visualis_machina/catalog-index.json").read_text())
    for album in index["albums"]:
        if album["band_id"] == band_id and album["album_id"] == album_id:
            return album
    raise BuildError(f"catalog index has no {band_id}/{album_id}")


def _r(value: float, places: int = 6) -> float:
    """Round for stable JSON (microseconds and micro-beats)."""
    return round(value + 0.0, places)


def transpose_spelled(spelled: Spelled, steps: int, semitones: int) -> Spelled:
    """Move a spelling by a diatonic interval: `steps` letters and `semitones` half steps."""
    letters = "CDEFGAB"
    index = letters.index(spelled.step) + steps
    octave = spelled.octave + index // 7
    step = letters[index % 7]
    natural = Spelled(step, 0, octave).midi
    return Spelled(step, spelled.midi + semitones - natural, octave)


def _written_steps(written_offset: int) -> int:
    """Diatonic letter steps of a written transposition (octave 7, major ninth 8, M13 12)."""
    return {0: 0, 12: 7, 14: 8, 21: 12}.get(written_offset, round(written_offset * 7 / 12))


def _match_head(pitches: Sequence[int], head: abc.Head) -> tuple[int, int]:
    """Count notes matching a head cyclically; returns ``(matches, octave shift)``."""
    if not head.notes or not pitches:
        return 0, 0
    tune = [note.spelled.midi for note in head.notes]
    best = (0, 0)
    for shift in (-24, -12, 0, 12, 24):
        hits = sum(1 for i, p in enumerate(pitches) if p == tune[i % len(tune)] + shift)
        best = max(best, (hits, shift))
    return best


def build(root: Path, track_id: str) -> dict[str, Any]:
    """Build the score-map document for one prototype track.

    Args:
        root: Repository root holding ``albums/``, ``bands/`` and the bundled archive.
        track_id: Catalog identity, a key of `PROTOTYPES`.

    Returns:
        The validated document (a JSON-safe dict).

    Raises:
        BuildError: A source is missing, its hash does not match the catalog pin, or a
            credit named in the part mapping is absent from the track card.
        KeyError: `track_id` is not a prototype.
    """
    spec = PROTOTYPES[track_id]
    band_id, album_id, number_text = track_id.split("/")
    number = int(number_text)
    track_path = root / spec.track_doc
    archive_path = root / spec.archive
    text = track_path.read_text(encoding="utf-8")
    card = _card(text)["track"]
    credits = _card(text).get("credits", [])
    catalog = _catalog_album(root, band_id, album_id)
    archive_sha = _sha256(archive_path)
    if archive_sha != catalog["bundle"]["sha256"]:
        raise BuildError(f"{spec.archive} does not match its catalog pin")
    album_json, raw = _archive_track(archive_path, spec.variable, number)
    key = parse_key(card["key"])
    segments = layout(form_rows(text), notation.parse_tempo(card["tempo"]))
    tempo = TempoMap(segments)
    conflicts: list[dict[str, str]] = []
    missing: list[dict[str, str]] = []
    inferred: list[dict[str, str]] = []
    for archived, laid in zip(raw.get("sections", []), segments, strict=False):
        if archived["name"] != laid.section or abs(archived["start"] - laid.start_s) > EXACT_S:
            conflicts.append(
                {
                    "field": "section",
                    "scope": laid.section,
                    "detail": (
                        f"archive starts {archived['name']} at {archived['start']} s; "
                        f"the form lays {laid.section} at {laid.start_s:.4f} s"
                    ),
                }
            )
    if abs(float(raw["duration"]) - tempo.duration_s) > 1.0:
        conflicts.append(
            {
                "field": "duration",
                "scope": "track",
                "detail": f"archive {raw['duration']} s; form {tempo.duration_s:.3f} s",
            }
        )
    # Parts: one per archive part key, credited from the track card or marked uncredited.
    credit_index = {(c["member"], c["part"]): c for c in credits}
    parts: list[dict[str, Any]] = []
    part_of: dict[str, dict[str, Any]] = {}
    present = {event["part"] for event in raw["events"]}
    for source_part in sorted(present, key=lambda p: _order(spec, p)):
        mapped = spec.parts.get(source_part)
        if source_part not in spec.parts:
            raise BuildError(f"archive part {source_part!r} has no mapping in the prototype spec")
        if mapped is None:
            instrument = source_part
            profile = profile_for(instrument)
            part_id = f"production.{slugify(source_part)}"
            member = model = None
            name = f"{source_part.capitalize()} (production layer)"
            missing.append(
                {
                    "field": "member",
                    "scope": part_id,
                    "reason": f"{source_part} is a production layer with no credit "
                    "in the track card",
                }
            )
        else:
            member, instrument = mapped
            credit = credit_index.get((member, instrument))
            if credit is None:
                raise BuildError(f"track card has no credit for {member} — {instrument}")
            profile = profile_for(instrument)
            part_id = f"{slugify(member)}.{slugify(instrument)}"
            model = credit.get("model")
            name = f"{instrument.capitalize()} ({member})"
        if profile is None:
            raise BuildError(f"no notation profile for {instrument!r}")
        staves = [{"id": f"{part_id}/notation", "kind": profile.kind}]
        if profile.kind == "fretted":
            staves.append({"id": f"{part_id}/tab", "kind": "tab"})
        part = {
            "id": part_id,
            "name": name,
            "member": member,
            "instrument": instrument,
            "model": model,
            "source_part": source_part,
            "kind": profile.kind,
            "short": profile.short,
            "transposition": {
                "written_offset": profile.written_offset,
                "fifths_shift": profile.fifths_shift,
                "text": profile.transposition,
                "status": "convention" if profile.written_offset else "exact",
            },
            "clef": {
                "sign": profile.clef[0],
                "line": profile.clef[1],
                "octave_change": profile.clef[2],
            },
            "staves": staves,
            "tuning": None,
            "pieces": [],
        }
        if profile.kind == "fretted":
            part["tuning"] = {
                "strings": list(fretboard.STANDARD),
                "name": "standard EADGBE",
                "status": "inferred",
                "reason": "tuning is not stated in the band or track doc",
            }
            inferred.append(
                {
                    "field": "tuning",
                    "scope": part_id,
                    "method": "standard EADGBE assumed; no doc states a tuning",
                }
            )
        parts.append(part)
        part_of[source_part] = part
    events = sorted(
        raw["events"],
        key=lambda e: (round(e["time"], 6), _order(spec, e["part"]), e["midi"], e.get("kind", "")),
    )
    notes: list[dict[str, Any]] = []
    ids: set[str] = set()
    for event in events:
        part = part_of[event["part"]]
        start = float(event["time"])
        end = start + float(event["duration"])
        # Archive seconds are rounded to 0.1 ms; a note that rounds just under a section
        # boundary belongs to the section it starts.
        segment = tempo.segment_at(start + EXACT_S / 2)
        status: dict[str, str] = {}
        note: dict[str, Any] = {
            "id": "",
            "part": part["id"],
            "staff": part["staves"][0]["id"],
            "role": str(event.get("voice", "")),
            "section": segment.section,
            "start_s": _r(start),
            "end_s": _r(end),
            "beat": None,
            "beat_q": None,
            "dur_q": None,
            "bar": None,
            "bar_beat": None,
            "dev_s": None,
            "sounding": int(event["midi"]),
            "written": None,
            "spelling": None,
            "velocity": _r(float(event.get("velocity", 0.7)), 4),
            "string": None,
            "fret": None,
            "piece": None,
            "articulations": [],
            "status": status,
        }
        if segment.free:
            status["beat"] = "missing"
            status["dur_q"] = "missing"
        else:
            assert segment.start_beat is not None and segment.qpm is not None
            beat = segment.start_beat + (start - segment.start_s) * segment.qpm / 60
            quantized = round(beat / GRID) * GRID
            dev = start - tempo.seconds_at(quantized)
            bar = tempo.bar_at_beat(quantized)
            note.update(
                beat=_r(beat),
                beat_q=_r(quantized),
                dev_s=_r(dev),
                bar=None if bar is None else bar.number,
                bar_beat=None if bar is None else _r(quantized - bar.start_beat),
            )
            status["beat"] = "exact" if abs(dev) <= EXACT_S else "inferred"
            status["dur_q"] = "inferred"
        profile = profile_for(part["instrument"])
        assert profile is not None
        if part["kind"] in {"pitched", "fretted"}:
            written = note["sounding"] + profile.written_offset
            note["written"] = written
            if profile.written_offset:
                status["written"] = "convention"
            spelled = spell(written, key.fifths + profile.fifths_shift)
            note["spelling"] = {
                "step": spelled.step,
                "alter": spelled.alter,
                "octave": spelled.octave,
            }
            status["spelling"] = "inferred"
        if part["kind"] == "percussion":
            piece, piece_status = drums.piece_for(str(event.get("kind", "")), note["sounding"])
            note["piece"] = None if piece is None else piece.key
            if piece_status != "source":
                status["piece"] = piece_status
            if piece is not None and piece.key not in part["pieces"]:
                part["pieces"].append(piece.key)
        if "choke" in note["role"]:
            note["articulations"].append({"name": "choke", "status": "source"})
        base = f"{part['id']}@{round(start * 1000):07d}:{note['sounding']}"
        note_id, suffix = base, 2
        while note_id in ids:
            note_id, suffix = f"{base}#{suffix}", suffix + 1
        ids.add(note_id)
        note["id"] = note_id
        notes.append(note)
    _durations(notes, parts, tempo)
    _frets(notes, parts)
    _dynamics(notes, parts)
    heads = _apply_heads(text, notes, parts, inferred)
    _sort_pieces(parts)
    chords = _chords(text, segments)
    for segment in segments:
        if segment.free:
            count = sum(1 for n in notes if n["section"] == segment.section)
            missing.append(
                {
                    "field": "beat",
                    "scope": f"{segment.section} ({count} notes)",
                    "reason": (
                        f"free-time section: the form gives {segment.end_s - segment.start_s:g} s "
                        "and no meter, so there is no beat to place them on"
                    ),
                }
            )
    by_section: dict[str, list[float]] = defaultdict(list)
    for note in notes:
        if note["status"].get("beat") == "inferred":
            by_section[note["section"]].append(abs(note["dev_s"]))
    for section, devs in by_section.items():
        inferred.append(
            {
                "field": "beat",
                "scope": f"{section} ({len(devs)} notes)",
                "method": (
                    f"performance sits off the written grid by up to {max(devs) * 1000:.0f} ms; "
                    "beats are quantized to sixteenths and dev_s keeps the difference"
                ),
            }
        )
    _prose_conflicts(text, notes, conflicts)
    inferred.extend(
        [
            {
                "field": "dur_q",
                "scope": "all metered notes",
                "method": "sounding length rounded to sixteenths; drum hits run to the next hit",
            },
            {
                "field": "spelling",
                "scope": "notes outside matched heads",
                "method": "line-of-fifths spelling nearest the written key",
            },
            {
                "field": "fret",
                "scope": "fretted parts",
                "method": "dynamic programming over hand position in standard tuning",
            },
            {
                "field": "articulations",
                "scope": "ghost and accent",
                "method": "velocity against the piece's median in its section (<0.6x, >1.3x)",
            },
        ]
    )
    sources = [
        {
            "role": "performance",
            "kind": "bundled-archive",
            "path": spec.archive,
            "sha256": archive_sha,
            "pinned_by": f"catalog-index.json {band_id}/{album_id} bundle.sha256",
            "field": f"window.{spec.variable}.tracks[number={number}]",
            "rendering": str(album_json.get("rendering", "")),
        },
        {
            "role": "composition",
            "kind": "track-doc",
            "path": spec.track_doc,
            "sha256": _sha256(track_path),
        },
        {
            "role": "album",
            "kind": "album-doc",
            "path": spec.album_doc,
            "sha256": _sha256(root / spec.album_doc),
        },
        {
            "role": "band",
            "kind": "band-doc",
            "path": spec.band_doc,
            "sha256": _sha256(root / spec.band_doc),
        },
    ]
    digest = hashlib.sha256(
        "\n".join([BUILDER, *sorted(f"{s['role']}:{s['sha256']}" for s in sources)]).encode()
    ).hexdigest()
    start_s = next(t["start_s"] for t in catalog["tracks"] if t["number"] == number)
    document: dict[str, Any] = {
        "schema": SCHEMA,
        "track": {
            "id": track_id,
            "band_id": band_id,
            "album_id": album_id,
            "number": number,
            "band": catalog["band"],
            "album": catalog["title"],
            "title": card["title"],
            "slug": card["slug"],
            "key": card["key"],
            "meter": card["meter"],
            "tempo": card["tempo"],
            "duration_s": float(raw["duration"]),
            "album_offset_s": float(start_s),
            "composers": list(card.get("composers", [])),
        },
        "provenance": {
            "builder": BUILDER,
            "source_hash": f"sha256:{digest}",
            "sources": sources,
            "authority": {
                "timing": "performance (archive seconds); beats are the notation clock",
                "pitch": "performance (archive sounding MIDI)",
                "form": "composition (track doc form table)",
                "spelling": "composition where an ABC head matches, otherwise inferred",
                "credits": "track doc card, verbatim",
            },
        },
        "credits": [dict(c) for c in credits],
        "time": {
            "beat_unit": "quarter",
            "grid": GRID,
            "segments": [
                {
                    "section": s.section,
                    "start_s": _r(s.start_s),
                    "end_s": _r(s.end_s),
                    "start_beat": None if s.start_beat is None else _r(s.start_beat),
                    "qpm": s.qpm,
                    "tempo": s.tempo,
                    "meter": None if s.meter is None else f"{s.meter[0]}/{s.meter[1]}",
                    "first_bar": s.first_bar,
                    "bars": s.bars,
                    "texture": s.texture,
                    "open_space": s.open_space,
                }
                for s in segments
            ],
        },
        "parts": parts,
        "notes": notes,
        "lead_sheet": {"melody_roles": list(MELODY_ROLES), "chords": chords, "heads": heads},
        "coverage": {
            "counts": _counts(notes),
            "missing": missing,
            "inferred": inferred,
            "conflicts": conflicts,
        },
    }
    parse(document)
    return document


def _order(spec: TrackSpec, source_part: str) -> int:
    mapped = spec.parts.get(source_part)
    instrument = source_part if mapped is None else mapped[1]
    return FAMILY_ORDER.index(instrument) if instrument in FAMILY_ORDER else len(FAMILY_ORDER)


def _sort_pieces(parts: list[dict[str, Any]]) -> None:
    for part in parts:
        part["pieces"].sort(key=drums.TAB_ORDER.index)


def _durations(notes: list[dict[str, Any]], parts: list[dict[str, Any]], tempo: TempoMap) -> None:
    """Choose notated durations: pitched to the sounding length, drums to the next hit."""
    by_lane: dict[tuple[str, int], list[dict[str, Any]]] = defaultdict(list)
    kinds = {part["id"]: part["kind"] for part in parts}
    for note in notes:
        if note["beat_q"] is None:
            continue
        lane = 0
        if kinds[note["part"]] == "percussion" and note["piece"] in drums.BY_KEY:
            lane = drums.BY_KEY[note["piece"]].voice
        by_lane[(note["part"], lane)].append(note)
    for (part_id, _lane), lane_notes in by_lane.items():
        onsets = sorted({n["beat_q"] for n in lane_notes})
        following = {a: b for a, b in itertools.pairwise(onsets)}
        for note in lane_notes:
            q = note["beat_q"]
            nxt = following.get(q)
            bar = tempo.bar_at_beat(q)
            bar_end = (bar.start_beat + bar.beats) if bar is not None else q + 1.0
            if kinds[part_id] == "percussion":
                gap = (nxt if nxt is not None else bar_end) - q
                duration = min(gap, 1.0, bar_end - q)
            else:
                end_beat = tempo.beat_at(min(note["end_s"], tempo.duration_s - 1e-6))
                if end_beat is None or end_beat < q:
                    segment = tempo.segment_for_beat(q)
                    end_beat = segment.end_beat if segment and segment.end_beat else q + GRID
                duration = round((end_beat - note["beat"]) / GRID) * GRID
                if nxt is not None:
                    duration = min(duration, nxt - q)
            note["dur_q"] = _r(max(GRID, duration))


def _frets(notes: list[dict[str, Any]], parts: list[dict[str, Any]]) -> None:
    """Infer string and fret for every fretted part, one onset group at a time."""
    for part in parts:
        if part["kind"] != "fretted":
            continue
        tuning = part["tuning"]["strings"]
        own = [n for n in notes if n["part"] == part["id"]]
        groups: dict[float, list[dict[str, Any]]] = defaultdict(list)
        for note in own:
            groups[note["start_s"]].append(note)
        ordered = [groups[t] for t in sorted(groups)]
        choices = fretboard.infer([[n["sounding"] for n in g] for g in ordered], tuning)
        for group, shape in zip(ordered, choices, strict=True):
            for note, fingering in zip(group, shape, strict=True):
                if fingering.string:
                    note["string"], note["fret"] = fingering.string, fingering.fret
                    note["status"]["fret"] = "inferred"
                else:
                    note["status"]["fret"] = "missing"


def _dynamics(notes: list[dict[str, Any]], parts: list[dict[str, Any]]) -> None:
    """Mark drum ghosts and accents from velocity against the piece's median per section."""
    kit = {part["id"] for part in parts if part["kind"] == "percussion"}
    groups: dict[tuple[str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for note in notes:
        if note["part"] in kit and note["piece"]:
            groups[(note["part"], note["section"], note["piece"])].append(note)
    for group in groups.values():
        if len(group) < 4:
            continue
        median = statistics.median(n["velocity"] for n in group)
        for note in group:
            if note["velocity"] < 0.6 * median:
                note["articulations"].append({"name": "ghost", "status": "inferred"})
            elif note["velocity"] > 1.3 * median:
                note["articulations"].append({"name": "accent", "status": "inferred"})


def _apply_heads(
    text: str,
    notes: list[dict[str, Any]],
    parts: list[dict[str, Any]],
    inferred: list[dict[str, str]],
) -> list[dict[str, Any]]:
    """Adopt the composer's ABC spellings for melody notes that play a head as written."""
    heads = [abc.read_head(block) for block in _blocks(text, "abc")]
    records = [
        {"title": head.title, "key": head.key, "abc": block, "status": "source", "applied_to": []}
        for head, block in zip(heads, _blocks(text, "abc"), strict=True)
    ]
    profiles = {part["id"]: profile_for(part["instrument"]) for part in parts}
    lines: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for note in notes:
        if note["role"] in MELODY_ROLES and note["spelling"] is not None:
            lines[(note["section"], note["part"])].append(note)
    for (section, part_id), line in sorted(lines.items()):
        pitches = [n["sounding"] for n in line]
        scored = [(_match_head(pitches, head), index) for index, head in enumerate(heads)]
        if not scored:
            continue
        (hits, shift), index = max(scored)
        if len(line) < 4:
            continue
        if hits < 0.9 * len(line):
            inferred.append(
                {
                    "field": "spelling",
                    "scope": f"{section} {part_id}",
                    "method": f"melody differs from every head ({hits}/{len(line)} notes match)",
                }
            )
            continue
        head = heads[index]
        profile = profiles[part_id]
        assert profile is not None
        steps = _written_steps(profile.written_offset)
        for position, note in enumerate(line):
            source = head.notes[position % len(head.notes)].spelled
            if source.midi + shift != note["sounding"]:
                continue
            octave_steps = 7 * (shift // 12)
            written = transpose_spelled(
                source, steps + octave_steps, profile.written_offset + shift
            )
            note["spelling"] = {
                "step": written.step,
                "alter": written.alter,
                "octave": written.octave,
            }
            note["status"]["spelling"] = "source"
        records[index]["applied_to"].append(section)
    for record in records:
        record["applied_to"] = sorted(set(record["applied_to"]), key=record["applied_to"].index)
    return records


def _chords(text: str, segments: Sequence[Any]) -> list[dict[str, Any]]:
    """Place the chord chart on bars; ``%`` repeats the previous symbol."""
    chart = chord_chart(text)
    chords: list[dict[str, Any]] = []
    previous = "N.C."
    for segment in segments:
        if segment.free:
            continue
        tokens = chart.get(segment.section, [])
        for offset, cell in enumerate(tokens[: segment.bars]):
            symbols = cell.split() or ["%"]
            for index, symbol in enumerate(symbols):
                resolved = previous if symbol == "%" else symbol
                chords.append(
                    {
                        "bar": segment.first_bar + offset,
                        "beat": _r(index * segment.bar_beats / len(symbols)),
                        "symbol": resolved,
                        "written": symbol,
                        "status": "source",
                    }
                )
                previous = resolved
    return chords


def _prose_conflicts(
    text: str, notes: list[dict[str, Any]], conflicts: list[dict[str, str]]
) -> None:
    """Record where the band decision's prose names a piece the archive does not play."""
    if "ride bell" in text.lower():
        bells = [n for n in notes if n["piece"] == "ride-bell"]
        rides = [n for n in notes if n["piece"] == "ride"]
        if rides and not bells:
            sections = sorted({n["section"] for n in rides})
            conflicts.append(
                {
                    "field": "piece",
                    "scope": f"ride hits in {', '.join(sections)} ({len(rides)})",
                    "detail": (
                        "the Recording prose says 'ride bell'; the archive plays GM 51 "
                        "Ride Cymbal 1 named 'ride'. The map keeps what the listener hears."
                    ),
                }
            )


def _counts(notes: list[dict[str, Any]]) -> dict[str, dict[str, int]]:
    counts: dict[str, dict[str, int]] = {}
    for field in ("beat", "dur_q", "written", "spelling", "fret", "piece"):
        tally: dict[str, int] = defaultdict(int)
        for note in notes:
            applicable = {
                "written": note["written"] is not None,
                "spelling": note["spelling"] is not None or note["status"].get("spelling"),
                "fret": note["fret"] is not None or note["status"].get("fret"),
                "piece": note["piece"] is not None or note["status"].get("piece"),
            }.get(field, True)
            if applicable:
                tally[note["status"].get(field, "source")] += 1
        counts[field] = dict(sorted(tally.items()))
    return counts


def excerpt(
    document: Mapping[str, Any], bars: Sequence[tuple[int, int]], free: Sequence[str]
) -> dict[str, Any]:
    """Cut a small fixture from a full map, keeping its note ids and statuses.

    Args:
        document: A full score-map document.
        bars: Inclusive bar windows to keep.
        free: Free-time section labels to keep whole.

    Returns:
        A valid score map whose ``excerpt`` block names the windows and the full map's hash.
    """
    keep = []
    for note in document["notes"]:
        if (note["bar"] is not None and any(lo <= note["bar"] <= hi for lo, hi in bars)) or (
            note["bar"] is None and note["section"] in free
        ):
            keep.append(note)
    cut = dict(document)
    cut["notes"] = keep
    cut["lead_sheet"] = dict(document["lead_sheet"])
    cut["lead_sheet"]["chords"] = [
        c for c in document["lead_sheet"]["chords"] if any(lo <= c["bar"] <= hi for lo, hi in bars)
    ]
    cut["excerpt"] = {
        "of": document["track"]["id"],
        "source_hash": document["provenance"]["source_hash"],
        "bars": [list(window) for window in bars],
        "free_sections": list(free),
        "notes_in_full_map": len(document["notes"]),
    }
    parse(cut)
    return cut


def write_map(document: Mapping[str, Any], path: Path) -> None:
    """Write a map as deterministic gzip'd JSON (no timestamp in the gzip header)."""
    payload = json.dumps(document, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    path.parent.mkdir(parents=True, exist_ok=True)
    # Python 3.11 and 3.12 otherwise use a platform-specific OS byte at mtime zero.
    with (
        path.open("wb") as out,
        gzip.GzipFile(filename="", mode="wb", fileobj=out, compresslevel=9, mtime=0) as stream,
    ):
        stream.write(payload)
