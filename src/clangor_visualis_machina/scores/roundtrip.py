"""Test the MusicXML exchange: export a score map, read it back, and list every loss.

`run` exports the arrangement, reads it back with CVM's own reader, and (when MuseScore is
installed) converts it through MuseScore and reads MuseScore's output. Each route gets a
`Report` of checks (pitches, spellings, durations, articulations, frets, drum pieces, part
assignments, tempo, performance timing, velocity, chords, rehearsal marks, keys, transposition,
tuning, metadata) and the losses found. A synthetic case covers what the track does not use:
repeats with first and second endings, a three-times repeat, staccato and tenuto.

Losses that belong to the exchange itself, whichever route reads it back (provenance status,
archive roles, pan, the rain layer's pitch parameter), are listed by `exchange_losses`.
"""

from __future__ import annotations

import json
import tempfile
from collections import defaultdict
from dataclasses import asdict, dataclass, field
from pathlib import Path

from clangor_visualis_machina.scores import drums
from clangor_visualis_machina.scores.engrave import DIVISIONS, measures, placements
from clangor_visualis_machina.scores.model import Note, Part, ScoreMap
from clangor_visualis_machina.scores.musicxml import (
    Imported,
    ImportedNote,
    ImportedPart,
    export_bytes,
    read_bytes,
)
from clangor_visualis_machina.scores.pitch import Spelled, spell

# Exported articulations and their MusicXML spelling; the rest of the map's marks are lost.
EXPORTED_MARKS = {"staccato", "accent", "tenuto", "ghost", "choke"}
TICK = 1 / DIVISIONS
# Performance timing reconstructed from tempo plus `attack` must land within this.
TIMING_TOLERANCE_S = 0.002


@dataclass(frozen=True, slots=True)
class Check:
    """One comparison: its name, whether it held, and what was counted."""

    name: str
    ok: bool
    detail: str


@dataclass(frozen=True, slots=True)
class Loss:
    """Something the route did not carry back, with how many items it touched."""

    area: str
    detail: str
    count: int | None = None


@dataclass(slots=True)
class Report:
    """The result of one route."""

    route: str
    file: str | None
    checks: list[Check] = field(default_factory=list)
    losses: list[Loss] = field(default_factory=list)
    stats: dict[str, object] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        """Whether every check held."""
        return all(check.ok for check in self.checks)

    def render(self) -> str:
        """Return the report as plain text (no color, fits 80 columns)."""
        lines = [f"Route: {self.route}"]
        if self.file:
            lines.append(f"  file: {self.file}")
        for check in self.checks:
            mark = "PASS" if check.ok else "LOSS"
            lines.append(f"  [{mark}] {check.name}: {check.detail}")
        if self.losses:
            lines.append("  Losses:")
            for loss in self.losses:
                count = "" if loss.count is None else f" ({loss.count})"
                lines.append(f"    - {loss.area}{count}: {loss.detail}")
        else:
            lines.append("  Losses: none found on this route")
        return "\n".join(lines)

    def as_dict(self) -> dict[str, object]:
        """Return the report as JSON-ready data."""
        return {
            "route": self.route,
            "file": self.file,
            "ok": self.ok,
            "checks": [asdict(c) for c in self.checks],
            "losses": [asdict(loss) for loss in self.losses],
            "stats": self.stats,
        }


@dataclass(slots=True)
class _Expected:
    note: Note
    onset: int
    length: int
    key: int | None
    written: Spelled | None
    marks: frozenset[str]
    string: int | None
    fret: int | None


def _pitch_key(part: Part, note: Note) -> int | None:
    if part.kind == "percussion":
        piece = drums.BY_KEY.get(note.piece or "")
        return piece.gm if piece else None
    return note.sounding


def _imported_key(part: ImportedPart, note: ImportedNote) -> int | None:
    if note.gm is not None:
        return note.gm
    return note.sounding


def expected(score: ScoreMap) -> dict[str, list[_Expected]]:
    """Return what the arrangement export should carry, per part id, in onset order."""
    layout = measures(score)
    end = layout[-1].start + layout[-1].length
    result: dict[str, list[_Expected]] = {}
    for part in score.parts:
        placed, _ = placements(score, part, end)
        rows = []
        for spans in placed.values():
            for onset, length, notes in spans:
                for note in notes:
                    written = None
                    if part.kind in {"pitched", "fretted"}:
                        written = (
                            Spelled(*note.spelling)
                            if note.spelling is not None
                            else spell(note.sounding, score.fifths)
                        )
                    rows.append(
                        _Expected(
                            note,
                            onset,
                            length,
                            _pitch_key(part, note),
                            written,
                            frozenset(a.name for a in note.articulations) & EXPORTED_MARKS,
                            note.string,
                            note.fret,
                        )
                    )
        rows.sort(key=lambda r: (r.onset, r.key or 0))
        result[part.id] = rows
    return result


def seconds_from(tempos: list[tuple[float, float]]):
    """Return a function from exchange quarters to seconds for an imported tempo list."""
    marks = sorted(tempos) or [(0.0, 120.0)]
    if marks[0][0] > 0:
        marks.insert(0, (0.0, marks[0][1]))
    starts = []
    elapsed = 0.0
    for index, (beat, qpm) in enumerate(marks):
        starts.append(elapsed)
        if index + 1 < len(marks):
            elapsed += (marks[index + 1][0] - beat) * 60 / qpm

    def convert(quarters: float) -> float:
        index = 0
        for i, (beat, _) in enumerate(marks):
            if beat <= quarters + 1e-9:
                index = i
        beat, qpm = marks[index]
        return starts[index] + (quarters - beat) * 60 / qpm

    return convert


def _pair_parts(score: ScoreMap, imported: Imported) -> list[tuple[Part, ImportedPart | None, str]]:
    """Match map parts to imported parts by preserved id, else by name, else by order."""
    by_cvm = {p.cvm_id: p for p in imported.parts if p.cvm_id}
    by_name = {p.name: p for p in imported.parts}
    result = []
    for index, part in enumerate(score.parts):
        if part.id in by_cvm:
            result.append((part, by_cvm[part.id], "part id"))
        elif part.name in by_name:
            result.append((part, by_name[part.name], "part name"))
        elif index < len(imported.parts):
            result.append((part, imported.parts[index], "order"))
        else:
            result.append((part, None, "missing"))
    return result


def compare(score: ScoreMap, imported: Imported, route: str, file: str | None = None) -> Report:
    """Compare an imported arrangement with the map it was exported from."""
    report = Report(route, file)
    wanted = expected(score)
    to_seconds = seconds_from(imported.tempos)
    totals: dict[str, int] = defaultdict(int)
    worst = {"grid": 0.0, "attack": 0.0, "free": 0.0, "velocity": 0.0}
    paired = _pair_parts(score, imported)
    how = sorted({h for _, _, h in paired})
    ids_kept = sum(1 for _, p, _ in paired if p is not None and p.cvm_id)
    for part, got, _ in paired:
        rows = wanted[part.id]
        totals["expected"] += len(rows)
        if got is None:
            totals["missing"] += len(rows)
            continue
        if part.member and part.member in got.name:
            totals["credit kept"] += 1
        totals["parts"] += 1
        by_onset: dict[int, list[ImportedNote]] = defaultdict(list)
        for note in got.notes:
            by_onset[round(note.onset * DIVISIONS)].append(note)
        exp_onset: dict[int, list[_Expected]] = defaultdict(list)
        for row in rows:
            exp_onset[row.onset].append(row)
        for onset in sorted(set(by_onset) | set(exp_onset)):
            have = list(by_onset.get(onset, []))
            for row in exp_onset.get(onset, []):
                match = next((n for n in have if _imported_key(got, n) == row.key), None)
                if match is None:
                    if have:
                        totals["pitch changed"] += 1
                        totals[f"{part.kind} changed"] += 1
                        have.pop(0)
                    else:
                        totals["missing"] += 1
                        totals[f"{part.kind} missing"] += 1
                    continue
                have.remove(match)
                totals["matched"] += 1
                if abs(round(match.duration * DIVISIONS) - row.length) > 1:
                    totals["duration changed"] += 1
                if row.written is not None:
                    totals["spellings"] += 1
                    if match.written != row.written:
                        totals["spelling changed"] += 1
                if row.marks:
                    totals["marked"] += 1
                if frozenset(match.articulations) & EXPORTED_MARKS != row.marks:
                    totals["marks changed"] += 1
                if row.string is not None:
                    totals["fretted"] += 1
                    if (match.string, match.fret) != (row.string, row.fret):
                        totals["fret changed"] += 1
                if part.kind == "percussion":
                    totals["drum hits"] += 1
                start = row.note.start_s
                grid = to_seconds(onset / DIVISIONS)
                timed = to_seconds(onset / DIVISIONS + match.attack)
                if row.note.beat_q is None:
                    worst["free"] = max(worst["free"], abs(timed - start))
                    totals["free"] += 1
                else:
                    worst["grid"] = max(worst["grid"], abs(grid - start))
                    worst["attack"] = max(worst["attack"], abs(timed - start))
                if match.attack:
                    totals["attack kept"] += 1
                if row.note.dev_s or row.note.beat_q is None:
                    totals["attack wanted"] += 1
                if match.dynamics is not None:
                    totals["velocity kept"] += 1
                    velocity = match.dynamics * 90 / 100 / 127
                    worst["velocity"] = max(worst["velocity"], abs(velocity - row.note.velocity))
            totals["extra"] += len(have)
    report.stats = {
        **dict(totals),
        **{f"max_{k}_error": round(v, 6) for k, v in worst.items()},
        "parts_paired_by": how,
    }
    n = totals["matched"]
    expected_total = totals["expected"]
    report.checks += [
        Check(
            "part assignments",
            totals["parts"] == len(score.parts)
            and totals["missing"] == 0
            and totals["extra"] == 0
            and totals["credit kept"] == sum(1 for p in score.parts if p.member),
            f"{totals['parts']}/{len(score.parts)} parts paired by {', '.join(how)}; "
            f"{totals['credit kept']} member credits in part names; {n}/{expected_total} notes "
            f"found in their own part; {totals['extra']} extra",
        ),
        Check(
            "pitches (sounding / drum piece)",
            totals["pitch changed"] == 0 and n == expected_total,
            f"{n} matched, {totals['pitch changed']} changed, {totals['missing']} missing",
        ),
        Check(
            "written spelling",
            totals["spelling changed"] == 0,
            f"{totals['spellings'] - totals['spelling changed']}/{totals['spellings']} identical",
        ),
        Check(
            "durations (notated)",
            totals["duration changed"] == 0,
            f"{n - totals['duration changed']}/{n} identical to 1/{DIVISIONS} quarter",
        ),
        Check(
            "articulations",
            totals["marks changed"] == 0,
            f"{totals['marked']} marked notes; {totals['marks changed']} differ",
        ),
        Check(
            "guitar string/fret",
            totals["fret changed"] == 0,
            f"{totals['fretted'] - totals['fret changed']}/{totals['fretted']} identical",
        ),
        Check(
            "drum pieces",
            totals["percussion changed"] == 0 and totals["percussion missing"] == 0,
            f"{totals['drum hits']} hits matched by General MIDI piece, "
            f"{totals['percussion changed']} changed, {totals['percussion missing']} missing",
        ),
        Check(
            "production layer",
            totals["production changed"] == 0 and totals["production missing"] == 0,
            f"{totals['production changed']} events changed parameter, "
            f"{totals['production missing']} missing",
        ),
    ]
    report.checks += _tempo_checks(score, imported)
    report.checks += [
        Check(
            "performance timing (tempo + attack)",
            worst["attack"] <= TIMING_TOLERANCE_S and worst["free"] <= TIMING_TOLERANCE_S,
            f"max error {worst['attack'] * 1000:.1f} ms metered, {worst['free'] * 1000:.1f} ms "
            f"free time; grid alone {worst['grid'] * 1000:.1f} ms; attack kept on "
            f"{totals['attack kept']}/{totals['attack wanted']} offset notes",
        ),
        Check(
            "velocity",
            totals["velocity kept"] == n and worst["velocity"] <= 0.005,
            f"{totals['velocity kept']}/{n} notes kept dynamics; max error {worst['velocity']:.4f}",
        ),
    ]
    report.checks += _structure_checks(score, imported, ids_kept)
    report.losses = [Loss(check.name, check.detail) for check in report.checks if not check.ok] + [
        Loss("unsupported", text) for text in imported.unsupported
    ]
    if imported.grace_skipped:
        report.losses.append(
            Loss("grace and cue notes", "skipped on import", imported.grace_skipped)
        )
    return report


def _tempo_checks(score: ScoreMap, imported: Imported) -> list[Check]:
    layout = measures(score)
    want = [(m.start / DIVISIONS, m.qpm) for m in layout if m.qpm is not None]
    have = []
    for beat, qpm in imported.tempos:
        if not have or have[-1][1] != qpm:
            have.append((beat, qpm))
    same = [(round(b, 3), round(q, 2)) for b, q in want] == [
        (round(b, 3), round(q, 2)) for b, q in have
    ]
    bars = [m for m in layout]
    got_bars = imported.measures
    meters = len(bars) == len(got_bars) and all(
        a.meter == b[3] and abs(a.length / DIVISIONS - b[2]) < 1e-6
        for a, b in zip(bars, got_bars, strict=True)
    )
    free = sum(1 for m in got_bars if m[4])
    return [
        Check(
            "tempo map",
            same,
            f"{len(have)} tempo marks read, {len(want)} written"
            + ("" if same else f"; read {have[:6]}"),
        ),
        Check(
            "measures and meters",
            meters,
            f"{len(got_bars)}/{len(bars)} measures, {free} free-time measures recognized",
        ),
    ]


def _chord_key(symbol: str) -> str:
    return symbol.replace("min", "m").replace("Maj", "maj")


def _structure_checks(score: ScoreMap, imported: Imported, ids_kept: int) -> list[Check]:
    layout = measures(score)
    starts = {m.number: m.start / DIVISIONS for m in layout if not m.free}
    want_chords = [
        (round(starts[c.bar] + c.beat, 3), _chord_key(c.symbol))
        for c in score.chords
        if c.symbol != "N.C." and c.bar in starts
    ]
    have_chords = [(round(b, 3), _chord_key(s)) for b, s in imported.chords]
    want_marks = [(m.start / DIVISIONS, m.rehearsal) for m in layout if m.rehearsal]
    have_marks = [(round(b, 3), t) for b, t in imported.rehearsals]
    key_parts = [
        (p, ip)
        for p, ip, _ in _pair_parts(score, imported)
        if ip is not None and p.kind in {"pitched", "fretted"}
    ]
    keys_ok = all(ip.fifths == score.fifths + p.fifths_shift for p, ip in key_parts)
    modes = {ip.mode for _, ip in key_parts}
    transposition = [
        (p.id, p.written_offset, -ip.chromatic - 12 * ip.clef_octave)
        for p, ip, _ in _pair_parts(score, imported)
        if ip is not None and p.kind in {"pitched", "fretted"}
    ]
    tuning = [
        (p.tuning, ip.tuning)
        for p, ip, _ in _pair_parts(score, imported)
        if ip is not None and p.kind == "fretted"
    ]
    misc = imported.misc
    meta_ok = (
        misc.get("cvm-track-id") == score.track.id
        and misc.get("cvm-source-hash") == score.source_hash
    )
    return [
        Check(
            "chord symbols",
            want_chords == have_chords,
            f"{len(have_chords)}/{len(want_chords)} read"
            + (
                ""
                if want_chords == have_chords
                else f"; first differences {_diff(want_chords, have_chords)}"
            ),
        ),
        Check(
            "rehearsal marks",
            want_marks == have_marks,
            f"{len(have_marks)}/{len(want_marks)} section marks at their bars",
        ),
        Check(
            "key signatures",
            keys_ok and modes == {"phrygian"},
            f"fifths {'kept' if keys_ok else 'changed'}; mode read as {sorted(map(str, modes))}",
        ),
        Check(
            "transposition",
            all(a == b for _, a, b in transposition),
            ", ".join(f"{pid.split('.')[0]} {b:+d}" for pid, _, b in transposition),
        ),
        Check(
            "guitar tuning",
            all(a == b for a, b in tuning),
            f"read {[b for _, b in tuning]}",
        ),
        Check(
            "CVM identity (track id, source hash, part ids)",
            meta_ok and ids_kept == len(score.parts),
            f"track id {'kept' if misc.get('cvm-track-id') else 'dropped'}, source hash "
            f"{'kept' if misc.get('cvm-source-hash') else 'dropped'}, {ids_kept}/"
            f"{len(score.parts)} part ids kept",
        ),
    ]


def _diff(want: list, have: list) -> str:
    missing = [w for w in want if w not in have][:3]
    extra = [h for h in have if h not in want][:3]
    return f"expected {missing}, read {extra}"


def exchange_losses(score: ScoreMap) -> list[Loss]:
    """Return what the MusicXML exchange cannot carry from this map, whatever reads it back."""
    statuses = sum(
        1
        for note in score.notes
        for value in note.status.values()
        if value in {"inferred", "convention", "conflict", "missing"}
    )
    rain = [n for n in score.notes if score.part(n.part).kind == "production"]
    layout_choices = defaultdict(int)
    for part in score.parts:
        _, made = placements(score, part)
        for key, value in made.items():
            layout_choices[key] += value
    losses = [
        Loss(
            "provenance status",
            "MusicXML has no field for source/exact/convention/inferred/conflict; a re-imported "
            "file is a new source and its notes are marked as edited, not as archive facts",
            statuses,
        ),
        Loss(
            "archive roles",
            "role names (head, pocket-root, ...) are not exported",
            len(score.notes),
        ),
        Loss("pan and voice", "stereo pan and Studio voice names have no MusicXML field"),
        Loss(
            "production layer pitch",
            "the rain layer's pitch parameter is drawn on a one-line staff; import restores the "
            "part's single parameter value",
            len(rain),
        ),
        Loss(
            "section notes",
            "form-table texture and open-space text stay in the track doc, not the exchange",
            len(score.tempo.segments),
        ),
    ]
    if layout_choices.get("free-time spacing"):
        losses.append(
            Loss(
                "free time",
                "free-time notes are spaced one quarter per second in hidden 4/4 measures; "
                "`attack` restores their seconds",
                layout_choices["free-time spacing"],
            )
        )
    if layout_choices.get("drum value ended at the beat"):
        losses.append(
            Loss(
                "drum note values",
                "inferred drum durations are ended at the next beat so hits are never tied",
                layout_choices["drum value ended at the beat"],
            )
        )
    if layout_choices.get("overlap truncated"):
        losses.append(
            Loss(
                "overlaps",
                "notes cut where one voice overlapped itself",
                layout_choices["overlap truncated"],
            )
        )
    return losses


# ------------------------------------------------------------------------------------------
# Synthetic repeat and articulation case


REPEAT_ORDER = [1, 2, 1, 3, 4, 5, 4, 5, 4, 5, 6]


def repeat_case() -> bytes:
    """Return a six-measure MusicXML score with repeats, endings and marks the track lacks.

    Measures: 1 (forward repeat) | 2 (ending 1, backward repeat) | 3 (ending 2) |
    4 (forward repeat) | 5 (backward repeat, three times) | 6. Played order is
    `REPEAT_ORDER`. Measure 1 carries staccato, tenuto, accent and a ghost note.
    """
    notes = {1: "C", 2: "D", 3: "E", 4: "F", 5: "G", 6: "A"}
    marks = {0: "staccato", 1: "tenuto", 2: "accent"}
    out = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<score-partwise version="4.0"><work><work-title>Repeat case</work-title></work>',
        '<part-list><score-part id="P1"><part-name>Melody</part-name></score-part></part-list>',
        '<part id="P1">',
    ]
    for number in range(1, 7):
        out.append(f'<measure number="{number}">')
        if number == 1:
            out.append(
                "<attributes><divisions>2</divisions><key><fifths>0</fifths></key>"
                "<time><beats>4</beats><beat-type>4</beat-type></time>"
                "<clef><sign>G</sign><line>2</line></clef></attributes>"
                '<direction placement="above"><direction-type><metronome><beat-unit>quarter'
                "</beat-unit><per-minute>90</per-minute></metronome></direction-type>"
                '<sound tempo="90"/></direction>'
            )
        if number in {1, 4}:
            out.append(
                '<barline location="left"><bar-style>heavy-light</bar-style>'
                '<repeat direction="forward"/></barline>'
            )
        if number == 2:
            out.append('<barline location="left"><ending number="1" type="start"/></barline>')
        if number == 3:
            out.append('<barline location="left"><ending number="2" type="start"/></barline>')
        step = notes[number]
        if number <= 3:
            for beat in range(4):
                mark = marks.get(beat) if number == 1 else None
                head = (
                    '<notehead parentheses="yes">normal</notehead>'
                    if number == 1 and beat == 3
                    else ""
                )
                notation = (
                    f"<notations><articulations><{mark}/></articulations></notations>"
                    if mark
                    else ""
                )
                out.append(
                    f"<note><pitch><step>{step}</step><octave>4</octave></pitch><duration>2</duration>"
                    f"<voice>1</voice><type>quarter</type>{head}{notation}</note>"
                )
        else:
            out.append(
                f"<note><pitch><step>{step}</step><octave>4</octave></pitch><duration>8</duration>"
                "<voice>1</voice><type>whole</type></note>"
            )
        if number == 2:
            out.append(
                '<barline location="right"><bar-style>light-heavy</bar-style>'
                '<ending number="1" type="stop"/><repeat direction="backward"/></barline>'
            )
        if number == 3:
            out.append(
                '<barline location="right"><ending number="2" type="discontinue"/></barline>'
            )
        if number == 5:
            out.append(
                '<barline location="right"><bar-style>light-heavy</bar-style>'
                '<repeat direction="backward" times="3"/></barline>'
            )
        if number == 6:
            out.append('<barline location="right"><bar-style>light-heavy</bar-style></barline>')
        out.append("</measure>")
    out.append("</part></score-partwise>")
    return "\n".join(out).encode()


def compare_repeats(imported: Imported, route: str, file: str | None = None) -> Report:
    """Check playback order and marks of the synthetic case after a route."""
    report = Report(route, file)
    order_ok = imported.order == REPEAT_ORDER
    part = imported.parts[0]
    first = [n for n in part.notes if n.measure == 1][:4]
    marks = [sorted(n.articulations) for n in first]
    want_marks = [["staccato"], ["tenuto"], ["accent"], ["ghost"]]
    onsets_ok = [round(n.onset, 3) for n in part.notes[:9]] == [0, 1, 2, 3, 4, 5, 6, 7, 8]
    report.checks = [
        Check(
            "repeats and endings",
            order_ok and onsets_ok,
            f"played order {imported.order}; {imported.repeats} repeat barlines, "
            f"{imported.endings} ending measures",
        ),
        Check("articulations (synthetic)", marks == want_marks, f"read {marks}"),
        Check(
            "total length (synthetic)",
            abs(sum(m[2] for m in imported.measures) - 4 * len(REPEAT_ORDER)) < 1e-6,
            f"{sum(m[2] for m in imported.measures):g} quarters played "
            f"(expected {4 * len(REPEAT_ORDER)})",
        ),
    ]
    report.losses = [Loss(c.name, c.detail) for c in report.checks if not c.ok]
    return report


def run(
    score: ScoreMap,
    *,
    musescore=None,
    workdir: Path | None = None,
) -> list[Report]:
    """Run the internal route and, when `musescore` is given, the MuseScore route.

    Args:
        score: The score map to exchange.
        musescore: A `musescore.MuseScore` to convert through, or None to skip that route.
        workdir: Where to keep the exchanged files; a temporary folder when None.

    Returns:
        Reports in order: exchange losses, internal track, internal repeats, then the same
        two for MuseScore when it ran (or one report saying why it did not).
    """
    from clangor_visualis_machina.scores import musescore as ms

    temporary = None
    if workdir is None:
        temporary = tempfile.TemporaryDirectory(prefix="cvm-score-roundtrip-")
        workdir = Path(temporary.name)
    workdir.mkdir(parents=True, exist_ok=True)
    try:
        exported = export_bytes(score)
        source = workdir / "cvm-export.musicxml"
        source.write_bytes(exported)
        case = workdir / "repeat-case.musicxml"
        case.write_bytes(repeat_case())
        design = Report("exchange design (any reader)", None, losses=exchange_losses(score))
        reports = [
            design,
            compare(score, read_bytes(exported), "internal reader", str(source)),
            compare_repeats(
                read_bytes(case.read_bytes()), "internal reader, repeat case", str(case)
            ),
        ]
        if musescore is None:
            reports.append(
                Report(
                    "MuseScore",
                    None,
                    checks=[
                        Check(
                            "MuseScore available",
                            False,
                            "not installed or disabled; internal route only",
                        )
                    ],
                )
            )
            return reports
        label = f"MuseScore {musescore.version}"
        for name, src, compare_fn in (
            ("track", source, lambda imp, f: compare(score, imp, f"{label} re-export", f)),
            ("repeat case", case, lambda imp, f: compare_repeats(imp, f"{label}, repeat case", f)),
        ):
            target = workdir / f"musescore-{src.stem}.musicxml"
            try:
                ms.convert(musescore, src, target)
                reports.append(compare_fn(read_bytes(target.read_bytes()), str(target)))
            except ms.MuseScoreError as error:
                reports.append(
                    Report(label, None, checks=[Check(f"convert {name}", False, str(error))])
                )
        return reports
    finally:
        if temporary is not None:
            temporary.cleanup()


def dumps(reports: list[Report]) -> str:
    """Serialize reports as indented JSON."""
    return json.dumps([r.as_dict() for r in reports], indent=2, sort_keys=True)
