"""Turn MusicXML (for example, saved from MuseScore) into a Studio performance-score draft.

This is the composition half of the MuseScore path: export a track with ``cvm score export``,
edit it in MuseScore, save MusicXML, then ``cvm score import`` writes a Studio TOML draft that
`studio.score.PerformanceScore.load` accepts. The draft is a proposal for the band to review:
it is written where the caller asks, never into ``albums/``, and it is not rendered.

Credits are kept, never invented: every imported part must resolve to a credited part of the
track (by CVM part id, part name, or the member named in the part name). A part that does not
is reported and left out. The notated onset becomes ``time``; the performed offset carried in
MusicXML ``attack`` becomes ``microtiming``, so a file that keeps it plays as the archive did.
"""

from __future__ import annotations

import hashlib
import re
import tempfile
from collections import Counter
from pathlib import Path

from clangor_visualis_machina.scores.model import Part, ScoreMap
from clangor_visualis_machina.scores.musicxml import Imported, ImportedPart
from clangor_visualis_machina.scores.pitch import profile_for
from clangor_visualis_machina.scores.roundtrip import seconds_from
from clangor_visualis_machina.studio.score import Note, PerformanceScore

DEFAULT_VELOCITY = 0.7
MICROTIMING_LIMIT = 0.25
TAIL_S = 2.0
# Map articulations onto Studio's; accents are carried by velocity, so they play as written.
STUDIO_ARTICULATION = {
    "staccato": "staccato",
    "tenuto": "tenuto",
    "ghost": "ghost",
    "choke": "muted",
}


def resolve_part(score: ScoreMap, part: ImportedPart) -> tuple[Part | None, str]:
    """Return the credited map part an imported part belongs to, and how it was matched."""
    if part.cvm_id:
        for candidate in score.parts:
            if candidate.id == part.cvm_id:
                return candidate, "CVM part id"
    for candidate in score.parts:
        if candidate.name == part.name:
            return candidate, "part name"
    if part.member:
        named = [c for c in score.parts if c.member == part.member]
        if len(named) == 1:
            return named[0], "member in part name"
        same = [c for c in named if c.instrument == part.instrument]
        if len(same) == 1:
            return same[0], "member and instrument"
    return None, "no credited part matches"


def _toml_value(value: object) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return repr(round(value, 6))
    text = str(value).replace("\\", "\\\\").replace('"', '\\"')
    return f'"{text}"'


def _seed(score: ScoreMap) -> int:
    return int(hashlib.sha256(score.source_hash.encode()).hexdigest()[:8], 16)


def draft_studio_score(
    imported: Imported, score: ScoreMap, *, source_name: str = "MusicXML"
) -> tuple[str, list[str]]:
    """Return a Studio TOML draft for `imported`, credited from `score`, and a report.

    Raises:
        ValueError: No imported part resolves to a credited part, or the draft fails Studio's
            own validation.
    """
    to_seconds = seconds_from(imported.tempos)
    report: list[str] = [f"Draft for {score.track.id} {score.track.title!r} from {source_name}"]
    if imported.software:
        report.append(f"  written by: {imported.software}")
    if imported.misc.get("cvm-track-id") not in (None, score.track.id):
        report.append(
            f"  note: file says it was exported from {imported.misc['cvm-track-id']}, "
            f"not {score.track.id}"
        )
    rows: list[dict[str, object]] = []
    counts: Counter[str] = Counter()
    for part in imported.parts:
        credited, how = resolve_part(score, part)
        if credited is None or (credited.member is None and credited.kind != "production"):
            report.append(f"  skipped part {part.name!r}: {how}; credits are not invented")
            counts["skipped notes"] += len(part.notes)
            continue
        profile = profile_for(credited.instrument)
        if profile is None or not profile.studio:
            report.append(
                f"  skipped part {part.name!r}: no Studio instrument for {credited.instrument}"
            )
            counts["skipped notes"] += len(part.notes)
            continue
        member = credited.member or credited.instrument.capitalize()
        report.append(
            f"  {part.name!r} -> {credited.id} ({member}, {profile.studio}) by {how}: "
            f"{len(part.notes)} notes"
        )
        for note in part.notes:
            midi = note.gm if note.gm is not None else note.sounding
            if midi is None:
                counts["no pitch"] += 1
                continue
            start = to_seconds(note.onset)
            performed = to_seconds(note.onset + note.attack)
            end = to_seconds(note.onset + note.attack + note.duration)
            offset = performed - start
            if abs(offset) > MICROTIMING_LIMIT:
                start, offset = performed, 0.0
                counts["offset folded into time"] += 1
            if note.dynamics is None:
                velocity = DEFAULT_VELOCITY
                counts["default velocity"] += 1
            else:
                velocity = min(1.0, max(0.001, note.dynamics * 90 / 100 / 127))
            marks = sorted(
                STUDIO_ARTICULATION[a] for a in note.articulations if a in STUDIO_ARTICULATION
            )
            if len(marks) > 1:
                counts["extra marks dropped"] += len(marks) - 1
            if "accent" in note.articulations:
                counts["accents carried by velocity"] += 1
            row: dict[str, object] = {
                "member": member,
                "instrument": profile.studio,
                "time": round(max(0.0, start), 6),
                "duration": round(max(0.005, end - performed), 6),
                "midi": int(midi),
                "velocity": round(velocity, 5),
            }
            if offset:
                row["microtiming"] = round(offset, 6)
            if marks:
                row["articulation"] = marks[0]
            rows.append(row)
    if not rows:
        raise ValueError("no imported part resolves to a credited part of this track")
    rows.sort(key=lambda r: (r["time"], str(r["member"]), r["midi"]))
    end = max(
        float(r["time"]) + float(r.get("microtiming", 0)) + float(r["duration"]) for r in rows
    )
    first_tempo = imported.tempos[0][1] if imported.tempos else 120.0
    header = {
        "title": score.track.title,
        "duration": round(max(end + TAIL_S, score.track.duration_s), 3),
        "tempo": float(first_tempo),
        "beats_per_bar": 4,
        "seed": _seed(score),
        "key": score.track.key,
    }
    lines = [
        "# Studio performance-score DRAFT from a MusicXML exchange (cvm score import).",
        f"# Track {score.track.id}; credits from the track's score map {score.source_hash}.",
        "# Not rendered and not part of the album until the band reviews and commits it.",
        "# Tempo changes are baked into note times; pan, room send and voice use Studio defaults.",
        "",
    ]
    lines += [f"{key} = {_toml_value(value)}" for key, value in header.items()]
    for row in rows:
        lines.append("")
        lines.append("[[notes]]")
        lines += [f"{key} = {_toml_value(value)}" for key, value in row.items()]
    text = "\n".join(lines) + "\n"
    _validate(text)
    report.append(
        f"  {len(rows)} notes, {header['duration']} s; validated by Studio's score loader"
    )
    for name, count in sorted(counts.items()):
        report.append(f"  {name}: {count}")
    return text, report


def _validate(text: str) -> None:
    """Load the draft with Studio's own loader so a bad draft never leaves this function."""
    with tempfile.TemporaryDirectory(prefix="cvm-score-draft-") as folder:
        path = Path(folder) / "draft.toml"
        path.write_text(text, encoding="utf-8")
        PerformanceScore.load(path)


def note_count(text: str) -> int:
    """Count ``[[notes]]`` tables in a draft (for reports and tests)."""
    return len(re.findall(r"^\[\[notes\]\]$", text, flags=re.MULTILINE))


__all__ = ["Note", "draft_studio_score", "note_count", "resolve_part"]
