"""Command line for the score lane: build, check, export, import, round-trip and view.

``python -m clangor_visualis_machina.scores`` runs it directly; ``cvm score`` delegates here.
Each command prints plain text a person can read, and exits non-zero with a one-line reason
when it cannot finish. Nothing here touches the audio player.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from pathlib import Path

from clangor_visualis_machina.scores import catalog as score_catalog

_FIXTURE_WINDOWS = ((19, 22), (55, 58), (136, 136))
_FIXTURE_FREE = ("Coda",)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cvm score",
        description="Score maps, MusicXML exchange with MuseScore, and the score view.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    listing = sub.add_parser("list", help="show which tracks have a score map")
    listing.add_argument("--json", action="store_true", help="print JSON")
    build = sub.add_parser("build", help="rebuild a prototype map from the repository docs")
    build.add_argument("track", help="track id, e.g. B-03/A-04/02")
    build.add_argument("--root", type=Path, default=Path("."), help="repository root")
    build.add_argument("--fixture", type=Path, help="also write the shared excerpt fixture here")
    check = sub.add_parser("check", help="validate a score map file against the contract")
    check.add_argument("path", type=Path)
    export = sub.add_parser("export", help="write MusicXML, print text or the map")
    export.add_argument("track")
    export.add_argument(
        "--layout",
        choices=("arrangement", "lead-sheet", "part", "print", "map"),
        default="arrangement",
    )
    export.add_argument("--part", help="part id for --layout part")
    export.add_argument("-o", "--output", type=Path, required=True)
    importing = sub.add_parser("import", help="read MusicXML into a Studio score draft")
    importing.add_argument("path", type=Path, help=".musicxml, .xml or .mxl file")
    importing.add_argument("--track", required=True, help="track whose band and parts to use")
    importing.add_argument("-o", "--output", type=Path, help="write the Studio TOML draft here")
    trip = sub.add_parser("roundtrip", help="export, re-import and list what was lost")
    trip.add_argument("track")
    trip.add_argument(
        "--musescore",
        default="auto",
        help="'auto' (use MuseScore when found), 'off', or a MuseScore executable path",
    )
    trip.add_argument("--json", type=Path, help="also write the report as JSON")
    trip.add_argument("--keep", type=Path, help="keep exchanged files in this directory")
    view = sub.add_parser("view", help="open the score view in this terminal")
    view.add_argument("track", nargs="?", help="track id (omit with --follow)")
    view.add_argument(
        "--follow",
        nargs="?",
        const="newest",
        help="follow a running player's clock feed (path, or newest when omitted)",
    )
    view.add_argument(
        "--close-with-player",
        action="store_true",
        help="with --follow, close when the player closes (score windows the player opens)",
    )
    view.add_argument("--tab", default="arrangement", help="opening tab")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run one score command.

    Returns:
        Process status: 0 on success, 1 when the command could not finish, 2 on usage errors.
    """
    args = _parser().parse_args(argv)
    try:
        if args.command == "list":
            return _list(args)
        if args.command == "build":
            return _build(args)
        if args.command == "check":
            from clangor_visualis_machina.scores.model import load

            score = load(args.path)
            print(f"{args.path}: valid {score.track.id} · {len(score.notes)} notes")
            return 0
        if args.command == "export":
            return _export(args)
        if args.command == "import":
            return _import(args)
        if args.command == "roundtrip":
            return _roundtrip(args)
        if args.command == "view":
            from clangor_visualis_machina.scores.tui import run_viewer

            return run_viewer(
                args.track,
                follow=args.follow,
                tab=args.tab,
                close_with_player=args.close_with_player,
            )
    except (OSError, ValueError, KeyError, RuntimeError) as error:
        print(f"cvm score {args.command}: {error}", file=sys.stderr)
        return 1
    return 2


def _list(args: argparse.Namespace) -> int:
    rows = score_catalog.coverage_rows()
    if args.json:
        print(json.dumps(rows, indent=1))
        return 0
    for row in rows:
        mark = "score" if row["available"] else "—"
        print(f"{row['track_id']}  {mark:<5}  {row['band']} · {row['album']} · {row['title']}")
    return 0


def _build(args: argparse.Namespace) -> int:
    from clangor_visualis_machina.scores import build

    document = build.build(args.root, args.track)
    target = build.MAPS_DIR / build.map_filename(args.track)
    build.write_map(document, target)
    print(
        f"wrote {target} ({len(document['notes'])} notes, {document['provenance']['source_hash']})"
    )
    if args.fixture:
        cut = build.excerpt(document, _FIXTURE_WINDOWS, _FIXTURE_FREE)
        args.fixture.parent.mkdir(parents=True, exist_ok=True)
        args.fixture.write_text(fixture_json(cut), encoding="utf-8")
        print(f"wrote {args.fixture} ({len(cut['notes'])} notes)")
    return 0


def fixture_json(document: dict) -> str:
    """Write a map readably: one note or chord per line, everything else indented."""
    rows = {"notes": document["notes"], "chords": document["lead_sheet"]["chords"]}
    shell = dict(document, notes="@notes@")
    shell["lead_sheet"] = dict(document["lead_sheet"], chords="@chords@")
    text = json.dumps(shell, ensure_ascii=False, indent=1)
    for name, items in rows.items():
        lines = ",\n  ".join(
            json.dumps(item, ensure_ascii=False, separators=(",", ":")) for item in items
        )
        text = text.replace(f'"@{name}@"', f"[\n  {lines}\n ]" if items else "[]")
    return text + "\n"


def _export(args: argparse.Namespace) -> int:
    score = score_catalog.load_score(args.track)
    if args.layout == "map":
        args.output.write_text(
            json.dumps(score.raw, ensure_ascii=False, indent=1), encoding="utf-8"
        )
    elif args.layout == "print":
        from clangor_visualis_machina.scores.views import print_text

        args.output.write_text(print_text(score), encoding="utf-8")
    else:
        from clangor_visualis_machina.scores.musicxml import export_bytes

        parts = (args.part,) if args.part else None
        args.output.write_bytes(export_bytes(score, layout=args.layout, parts=parts))
    print(f"wrote {args.output}")
    return 0


def _import(args: argparse.Namespace) -> int:
    from clangor_visualis_machina.scores.compose import draft_studio_score
    from clangor_visualis_machina.scores.musicxml import read_path

    score = score_catalog.load_score(args.track)
    imported = read_path(args.path)
    text, report = draft_studio_score(imported, score, source_name=args.path.name)
    if args.output:
        args.output.write_text(text, encoding="utf-8")
        print(f"wrote {args.output}")
    for line in report:
        print(line)
    return 0


def _roundtrip(args: argparse.Namespace) -> int:
    from clangor_visualis_machina.scores import musescore, roundtrip

    score = score_catalog.load_score(args.track)
    binary = musescore.find(args.musescore)
    if binary is not None:
        print(f"MuseScore: {binary.version} at {binary.path}")
    else:
        print("MuseScore: not found or turned off; the internal round trip runs alone.")
    print()
    reports = roundtrip.run(score, musescore=binary, workdir=args.keep)
    for report in reports:
        print(report.render())
        print()
    if args.json:
        args.json.write_text(roundtrip.dumps(reports) + "\n", encoding="utf-8")
        print(f"wrote {args.json}")
    return 0
