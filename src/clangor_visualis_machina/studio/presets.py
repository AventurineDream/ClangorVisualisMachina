"""Read and append member-owned Studio sounds in the band card's TOML fence."""

from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
import tomllib
from pathlib import Path

from . import additive, clarinet, sax, subtractive, vector, winds
from .parts import edit_parts, parse_parts
from .score import KITS, Note
from .wavetable import edit_synth, synth_edits, synth_options

_FIELDS = ("kit", "brightness", "pressure", "bite", "room_send", "close_mic", "overhead")
_CARD = re.compile(r"^```toml[ \t]*\r?\n(.*?)^```[ \t]*\r?$", re.M | re.S)


def band_path(rig: Path) -> Path:
    """Resolve only a sibling band card, never a path supplied by the document."""
    return rig.parent.parent / (rig.stem + ".md")


def read_card(text: str) -> tuple[dict, int]:
    """Return the card and insertion point without reformatting any Markdown."""
    match = _CARD.search(text)
    if not match:
        raise ValueError("missing band TOML card")
    return tomllib.loads(match[1]), match.end(1)


def validate(rows: list[dict], instruments: dict[str, str]) -> dict[tuple[str, str], dict]:
    """Bind sounds to musicians and check the same bounds as the synthesis engine."""
    sounds = {}
    if not isinstance(rows, list):
        raise ValueError("expected [[presets]] tables")
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("invalid [[presets]] table")
        fields = row.copy()
        owner = fields.pop("member", None)
        name = fields.pop("name", None)
        if not isinstance(owner, str) or owner not in instruments:
            raise ValueError(f"unknown preset member {owner!r}")
        if (
            not isinstance(name, str)
            or not name.strip()
            or name != name.strip()
            or not name.isprintable()
        ):
            raise ValueError("preset name must be a nonempty single line without outer spaces")
        if (owner, name) in sounds:
            raise ValueError(f"{owner} already has a preset named {name!r}")
        if not fields or fields.keys() - {*_FIELDS, "parts", "synth"}:
            raise ValueError(f"{name}: expected one or more of {', '.join(_FIELDS)}")
        if {"kit", "parts", "close_mic", "overhead"} & fields.keys() and instruments[
            owner
        ] != "drums":
            raise ValueError(f"{owner}: only a drummer can save a kit")
        Note(owner, instruments[owner], 0, 1, **fields)
        sounds[owner, name] = fields
    return sounds


def load_sounds(path: Path, band: str, instruments: dict[str, str]) -> dict[tuple[str, str], dict]:
    """Read the matching band document when using the project's rig layout."""
    doc = band_path(path)
    if path.parent.name != "rigs" or not doc.is_file():
        return {}
    card, _ = read_card(doc.read_text(encoding="utf-8"))
    if card["band"]["id"] != band or card["band"].get("rig") != f"rigs/{path.name}":
        raise ValueError(f"{doc}: band and rig must match")
    return validate(card.get("presets", []), instruments)


def save(doc: Path, member: str, name: str, settings: dict) -> None:
    """Append a validated sound and preserve existing notes, formatting and file mode."""
    from .rig import BandRig

    if doc.suffix != ".md" or doc.is_symlink():
        raise ValueError("select the band's Markdown file directly")
    before = doc.read_bytes()
    text = before.decode("utf-8")
    card, at = read_card(text)
    rig_path = doc.parent / "rigs" / (doc.stem + ".toml")
    rig = BandRig.load(rig_path)
    if not any(
        m.get("name") == member and "musician" in m.get("roles", []) for m in card["members"]
    ):
        raise ValueError(f"unknown musician {member!r}")
    if settings.keys() & {"member", "name"}:
        raise ValueError("settings cannot rename a preset or change its owner")
    row = {"member": member, "name": name, **settings}
    instruments = {key: m.instrument for key, m in rig.members.items()}
    validate([*card.get("presets", []), row], instruments)
    newline = "\r\n" if "\r\n" in text else "\n"
    # Dotted keys keep the card readable and avoid changing the active TOML table.
    flat = {key: value for key, value in row.items() if key not in {"parts", "synth"}}
    for key, value in row.get("synth", {}).items():
        if key == "macros":
            for knob, items in value.items():
                flat[f"synth.macros.{json.dumps(knob, ensure_ascii=False)}"] = items
        else:
            flat[f"synth.{key}"] = value
    for piece, values in row.get("parts", {}).items():
        for control, value in values.items():
            flat[f"parts.{piece}.{control}"] = value
    block = [
        "",
        "[[presets]]",
        *(f"{key} = {json.dumps(value, ensure_ascii=False)}" for key, value in flat.items()),
        "",
    ]
    updated = text[:at] + newline.join(block) + text[at:]
    parsed, _ = read_card(updated)
    if parsed.get("presets", [])[-1] != row:
        raise ValueError("could not verify new sound")
    with tempfile.TemporaryDirectory(dir=doc.parent) as tmp:
        draft = Path(tmp) / doc.name
        draft.write_bytes(updated.encode("utf-8"))
        draft.chmod(doc.stat().st_mode & 0o777)
        if doc.read_bytes() != before:
            raise ValueError("band card changed during save, reload it first")
        draft.replace(doc)


def _listing(member, name, settings, brief):
    """Summarize embedded tables without changing the playable settings."""
    row = dict(member=member, name=name, **settings)
    if brief and "harmonics" in settings.get("synth", {}):
        synth = settings["synth"].copy()
        frames = synth.pop("harmonics")
        synth.pop("cosines", None)
        row["synth"] = synth
        row["table"] = dict(frames=len(frames), max_partials=max(map(len, frames)))
    return row


def command(argv: list[str]) -> int:
    """List or append public presets in a band document, leaving the rig unchanged."""
    from .rig import BandRig

    parser = argparse.ArgumentParser(prog="cvm preset", description=command.__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    find = actions.add_parser(
        "find", help="find up to five subtractive sounds by name or design tags"
    )
    find.add_argument("terms", nargs="*")
    card = actions.add_parser("card", help="get a small playable subtractive reference")
    card.add_argument("model", choices=tuple(subtractive.MODELS))
    design = actions.add_parser("design", help="inspect subtractive controls or expand one sound")
    design.add_argument("--phrase", action="store_true", help="emit a playable TOML score")
    design.add_argument("model", nargs="?", choices=tuple(subtractive.MODELS))
    show = actions.add_parser("list", help="list names and settings as JSON")
    show.add_argument(
        "--brief",
        action="store_true",
        help="summarize table sizes instead of printing coefficients",
    )
    show.add_argument(
        "--playable", action="store_true", help="only names and player-facing macro controls"
    )
    store = actions.add_parser(
        "save", help="append a named sound without replacing an existing one"
    )
    for action in (show, store):
        action.add_argument("band", type=Path, help="band Markdown file")
        action.add_argument("--member", required=action is store)
    store.add_argument("--name", required=True)
    store.add_argument("--kit", choices=KITS)
    store.add_argument("--from-preset", help="copy this member's settings before applying edits")
    for field in _FIELDS[1:]:
        store.add_argument("--" + field.replace("_", "-"), type=float)
    store.add_argument(
        "--part",
        action="append",
        metavar="PIECE.CONTROL=VALUE",
        help="repeat to customize a felt or chrome kit, e.g. snare.wires=16",
    )
    synth_options(store)
    args = parser.parse_args(argv)
    if args.action in ("find", "card"):
        print(
            json.dumps(
                subtractive.card(args.model)
                if args.action == "card"
                else subtractive.find(args.terms)
            )
        )
        return 0
    if args.action == "design":
        if args.phrase:
            print(subtractive.starter(args.model or "brass"))
        else:
            print(json.dumps(subtractive.describe(args.model)))
        return 0
    try:
        if args.action == "save":
            settings = {key: vars(args)[key] for key in _FIELDS if vars(args)[key] is not None}
            rig = None
            if (
                args.from_preset is not None
                or args.resample is not None
                or args.synth
                or args.route
            ):
                path = args.band.parent / "rigs" / (args.band.stem + ".toml")
                rig = BandRig.load(path)
            if args.from_preset is not None:
                settings = rig.sound(args.member, args.from_preset) | settings
            if args.part:
                settings["parts"] = edit_parts(settings.get("parts"), parse_parts(args.part))
            if edits := synth_edits(args, rig, args.member):
                settings["synth"] = edit_synth(
                    settings.get("synth"),
                    edits,
                    rig.members[args.member].instrument if rig else "wavetable",
                )
            save(args.band, args.member, args.name, settings)
            print(f"Saved {args.name!r} for {args.member} in {args.band}")
        else:
            path = args.band.parent / "rigs" / (args.band.stem + ".toml")
            if not args.band.is_file() or args.band != band_path(path):
                raise ValueError("select a band Markdown file")
            rig = BandRig.load(path)
            if args.member and args.member not in rig.members:
                raise ValueError(f"unknown musician {args.member!r}")
            print(
                json.dumps(
                    [
                        dict(
                            member=m,
                            name=n,
                            macros=list(
                                subtractive.knobs(params.get("synth", {}))
                                if rig.members[m].instrument == "subtractive"
                                else clarinet.KNOBS
                                if rig.members[m].instrument == "blackthorn"
                                else winds.KNOBS
                                if rig.members[m].instrument in winds.NEW
                                else sax.KNOBS
                                if rig.members[m].instrument == "sax"
                                else additive.KNOBS
                                if rig.members[m].instrument == "additive"
                                else vector.KNOBS
                                if rig.members[m].instrument == "vector"
                                else params.get("synth", {}).get("macros", {})
                            ),
                        )
                        if args.playable
                        else _listing(m, n, params, args.brief)
                        for (m, n), params in rig.presets.items()
                        if not args.member or m == args.member
                    ],
                    ensure_ascii=False,
                    indent=2,
                )
            )
    except (KeyError, TypeError, OSError, ValueError) as error:
        print(f"cvm preset: {error}", file=sys.stderr)
        return 2
    return 0
