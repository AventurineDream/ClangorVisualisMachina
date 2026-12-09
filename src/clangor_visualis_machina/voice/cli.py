"""``cvm voice``: make, check, label, audition and export with a voicebank.

Typical session (docs/voice/recording-checklist.md walks through it)::

    cvm voice init ~/voicebanks/aven --id VB-01 --name "Aven" --pitch A3
    # record A3/001.wav ... against guide/A3/001.wav ...
    cvm voice check ~/voicebanks/aven
    cvm voice label ~/voicebanks/aven
    cvm voice info ~/voicebanks/aven
    cvm voice demo ~/voicebanks/aven demo.wav
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

from ..studio.instruments import RATE
from ..studio.score import Note, PerformanceScore
from .audio import parse_pitch, write_wav
from .bank import VOICEBANK_ID, Voicebank
from .diffsinger import export
from .label import label_layer, missing_aliases
from .phonemes import EXAMPLES, INVENTORIES
from .reclist import Timing, load_reclist
from .recording import RECLIST, check_layer, init_voicebank
from .sing import sing


def _init(args: argparse.Namespace) -> int:
    if not VOICEBANK_ID.match(args.id):
        raise ValueError(f"--id {args.id!r} must look like VB-01")
    inventory = INVENTORIES[args.inventory]
    lines = init_voicebank(
        args.folder, args.id, args.name, args.pitch, inventory, Timing(args.bpm, args.count_in)
    )
    print(f"{args.folder}: {len(lines)} lines to record per pitch layer ({', '.join(args.pitch)})")
    print(f"guide tracks are in {args.folder / 'guide'}; the list is {args.folder / RECLIST}")
    return 0


def _reclist(args: argparse.Namespace) -> int:
    for line in load_reclist(args.folder / RECLIST):
        hints = [
            " ".join(f"{p}({EXAMPLES.get(p, '?')})" for p in s.split()) for s in line.syllables
        ]
        print(f"{line.id}  {line.style:7}  " + "  |  ".join(hints))
    return 0


def _check(args: argparse.Namespace) -> int:
    bank = Voicebank.load(args.folder, require_labels=False)
    lines = load_reclist(args.folder / RECLIST)
    errors = warnings = 0
    for layer in bank.layers:
        for finding in check_layer(layer.directory, lines, bank.inventory, bank.timing, layer.midi):
            print(finding)
            errors += finding.level == "error"
            warnings += finding.level == "warning"
    print(f"{len(lines)} lines x {len(bank.layers)} layers: {errors} errors, {warnings} warnings")
    return 1 if errors else 0


def _label(args: argparse.Namespace) -> int:
    bank = Voicebank.load(args.folder, require_labels=False)
    lines = load_reclist(args.folder / RECLIST)
    for layer in bank.layers:
        target, count, missing = label_layer(
            layer.directory, lines, bank.inventory, bank.timing, force=args.force
        )
        note = f"; {len(missing)} takes not recorded yet" if missing else ""
        print(f"{target}: {count} aliases{note}")
        if target.name != "oto.ini":
            print("  oto.ini exists, so the draft went beside it; pass --force to replace it")
    return 0


def _info(args: argparse.Namespace) -> int:
    bank = Voicebank.load(args.folder)
    missing = missing_aliases(bank.aliases(), bank.inventory)
    print(f"{bank.id} {bank.name}: {len(bank.aliases())} aliases in {len(bank.layers)} layers")
    print(f"sha256:{bank.sha256()}")
    if missing:
        shown = ", ".join(missing[:20]) + (" ..." if len(missing) > 20 else "")
        print(f"missing {len(missing)}: {shown}")
    return 0


def _demo_lyrics(bank: Voicebank) -> list[str]:
    """Six singable syllables the voicebank has, chosen deterministically."""
    found = []
    for vowel in ("aa", "iy", "ow", "ey", "uw", "ae", *bank.inventory.vowels):
        for consonant in ("l", "m", "n", "d", *bank.inventory.onsets):
            if bank.has(f"{consonant} {vowel}") or bank.has(f"- {consonant} {vowel}"):
                lyric = f"{consonant} {vowel}"
                if lyric not in found:
                    found.append(lyric)
                break
        if len(found) == 6:
            break
    if not found:
        raise ValueError(f"{bank.id} has no labelled consonant-vowel samples yet")
    return (found * 6)[:6]


def _demo(args: argparse.Namespace) -> int:
    bank = Voicebank.load(args.folder)
    lyrics = [part.strip() for part in args.lyrics.split(",")] if args.lyrics else None
    lyrics = lyrics or _demo_lyrics(bank)
    root = parse_pitch(args.pitch) if args.pitch else bank.layers[0].midi
    steps = (0, 2, 4, 5, 4, 2, 0, -1, 0)
    notes = [
        Note(
            "Demo",
            "vocals",
            0.4 + 0.5 * index,
            0.48 if index < len(lyrics) - 1 else 1.2,
            midi=root + steps[index % len(steps)],
            lyric=lyric,
            voicebank=bank.id,
            formant=args.formant,
            vibrato_depth=0.25,
            vibrato_delay=0.35,
        )
        for index, lyric in enumerate(lyrics)
    ]
    length = notes[-1].onset + notes[-1].duration + 0.6
    audio = np.zeros(round(length * RATE))
    for start, piece, _ in sing(notes, bank):
        stop = min(len(audio), start + len(piece))
        audio[start:stop] += piece[: stop - start]
    peak = float(np.max(np.abs(audio))) or 1.0
    write_wav(args.output, audio * 0.8 / peak)
    print(f"{args.output}: {', '.join(lyrics)}")
    return 0


def _ds(args: argparse.Namespace) -> int:
    from ..studio.rig import BandRig

    rig = BandRig.load(args.rig) if args.rig else None
    score = PerformanceScore.load(args.score, rig)
    notes = [n for n in score.notes if n.instrument == "vocals" and n.member == args.member]
    if not notes:
        raise ValueError(f"{args.score}: {args.member} sings no notes")
    segments = export(notes, INVENTORIES[args.inventory], args.lang)
    args.output.write_text(json.dumps(segments, indent=2, ensure_ascii=False) + "\n")
    print(f"{args.output}: {len(segments)} segments, {len(notes)} notes")
    return 0


def command(argv: list[str]) -> int:
    """Run ``cvm voice``."""
    parser = argparse.ArgumentParser(prog="cvm voice", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="action", required=True)

    init = sub.add_parser("init", help="start a voicebank folder with its reclist and guides")
    init.add_argument("folder", type=Path)
    init.add_argument("--id", required=True, help="voicebank ID, such as VB-01")
    init.add_argument("--name", required=True)
    init.add_argument(
        "--pitch", action="append", required=True, help="layer pitch such as A3; repeat for more"
    )
    init.add_argument("--inventory", choices=sorted(INVENTORIES), default="arpabet-en-1")
    init.add_argument("--bpm", type=float, default=100.0)
    init.add_argument("--count-in", type=int, default=4)
    init.set_defaults(run=_init)

    for name, run, text in (
        ("reclist", _reclist, "print the recording list with example words"),
        ("check", _check, "check every take; exits 1 if any must be re-recorded"),
        ("info", _info, "show aliases, missing coverage and the content hash"),
    ):
        action = sub.add_parser(name, help=text)
        action.add_argument("folder", type=Path)
        action.set_defaults(run=run)

    label = sub.add_parser("label", help="draft oto.ini labels from the takes")
    label.add_argument("folder", type=Path)
    label.add_argument("--force", action="store_true", help="replace an existing oto.ini")
    label.set_defaults(run=_label)

    demo = sub.add_parser("demo", help="sing a short phrase to a WAV file")
    demo.add_argument("folder", type=Path)
    demo.add_argument("output", type=Path)
    demo.add_argument("--lyrics", help='comma-separated syllables, such as "l aa, m iy, n ow"')
    demo.add_argument("--pitch", help="starting pitch, such as C4 (default: the first layer)")
    demo.add_argument("--formant", type=float, default=0.0, help="formant shift in semitones")
    demo.set_defaults(run=_demo)

    ds = sub.add_parser("ds", help="export one member's sung part as a DiffSinger .ds file")
    ds.add_argument("score", type=Path, help="a performance/NN.toml score")
    ds.add_argument("--member", required=True)
    ds.add_argument("--rig", type=Path)
    ds.add_argument("--inventory", choices=sorted(INVENTORIES), default="arpabet-en-1")
    ds.add_argument("--lang", default="", help="phoneme prefix for multilingual models, e.g. en")
    ds.add_argument("-o", "--output", type=Path, required=True)
    ds.set_defaults(run=_ds)

    args = parser.parse_args(argv)
    try:
        return args.run(args)
    except (OSError, ValueError, KeyError) as error:
        print(f"cvm voice: {error}", file=sys.stderr)
        return 2
