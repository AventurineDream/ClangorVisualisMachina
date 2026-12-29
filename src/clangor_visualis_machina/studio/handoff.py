"""Hear the two bars on each side of a change of player."""

import argparse
import json
import math
import sys
import tempfile
from dataclasses import replace
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from .audition import EmptyPassageError, _excerpt, passage
from .instruments import RATE
from .mix import TARGET_LUFS, _measure, mix
from .rig import BandRig
from .score import PerformanceScore
from .takes import VoiceCache


def cues(score, clock, bar, outgoing, incoming):
    """Index attacks and gates in half-open bars on the performed sample grid."""
    names = (outgoing, incoming)
    available = {n.member for n in score.notes}
    if outgoing == incoming or not set(names) <= available:
        raise ValueError("choose two distinct players from " + ", ".join(sorted(available)))
    if bar < 1 or bar > 1 + score.duration * 400 / 60:
        raise ValueError("--bar must be a one-based bar in the score")

    def boundary(index):
        return round(clock.at(index * score.beats_per_bar) * RATE)

    end = round(score.duration * RATE)
    change = boundary(bar - 1)
    if change >= end:
        raise ValueError("--bar starts beyond the score")
    events = {name: [] for name in names}
    for n in sorted(score.notes, key=lambda note: note.onset):
        if n.member in events:
            events[n.member].append(
                (round(n.onset * RATE), round((n.onset + n.gate) * RATE), n.midi)
            )
    bars = []
    for index in range(max(0, bar - 3), bar + 1):
        start, stop = boundary(index), min(end, boundary(index + 1))
        if start >= end:
            break
        parts = {}
        for name, notes in events.items():
            held = [key for a, b, key in notes if a < start < b]
            attacks = [
                dict(at_s=a / RATE, gate_end_s=b / RATE, midi=key)
                for a, b, key in notes
                if start <= a < stop
            ]
            parts[name] = dict(held_midi=held, attacks=attacks, rest=not held and not attacks)
        bars.append(
            dict(bar=index + 1, index=index, start_s=start / RATE, end_s=stop / RATE, parts=parts)
        )
    start, stop = bars[0]["start_s"], bars[-1]["end_s"]
    releases = [b / RATE for a, b, _ in events[outgoing] if a < change and b / RATE > start]
    attacks = [a / RATE for a, _, _ in events[incoming] if change <= a and a / RATE < stop]
    return dict(
        title=score.title,
        outgoing=outgoing,
        incoming=incoming,
        bar=bar,
        change_s=change / RATE,
        start_s=start,
        end_s=stop,
        last_gate_end_s=max(releases, default=None),
        first_attack_s=min(attacks, default=None),
        bars=bars,
    )


def describe(report):
    """Give a compact cue sheet even when audio playback is unavailable."""
    names = report["outgoing"], report["incoming"]
    print(
        f"{report['title']} · {names[0]} → {names[1]} · "
        f"bar {report['bar']} at {report['change_s']:.4f}s"
    )
    for row in report["bars"]:
        labels = []
        for name in names:
            part = row["parts"][name]
            count = len(part["attacks"])
            state = "rest" if part["rest"] else ("1 attack" if count == 1 else f"{count} attacks")
            if part["held_midi"]:
                state += " + held"
            labels.append(f"{name} {state}")
        print(
            f"bar {row['bar']} [{row['index']}]  {row['start_s']:.4f}-{row['end_s']:.4f}s  "
            + "  |  ".join(labels)
        )
    for label, key in (
        ("Outgoing gate end", "last_gate_end_s"),
        ("Incoming first attack", "first_attack_s"),
    ):
        t = report[key]
        print(label, "—" if t is None else f"{t:.4f}s")


def _audio(score, report, pair):
    """Keep the lead-in and align the two views, including a silent reply."""
    start = report["start_s"]
    seconds = report["end_s"] - start
    if not 0.5 <= seconds <= 30:
        raise ValueError("audio needs 0.5-30 seconds, use --cues-only for this window")
    try:
        clip, first, last = passage(score, start, seconds)
    except EmptyPassageError:
        silence = np.zeros((round(seconds * RATE), 2))
        return {"mix": silence, "pair": silence} if pair else {"mix": silence}
    cache = VoiceCache()
    views = {"mix": _excerpt(mix(clip, cache=cache)[0], first, last)}
    if pair:
        names = {report["outgoing"], report["incoming"]}
        notes = tuple(n for n in clip.notes if n.member in names)
        players = {k: v for k, v in clip.players.items() if k in names}
        pedals = {k: v for k, v in clip.pedals.items() if k in names}
        views["pair"] = (
            _excerpt(
                mix(replace(clip, notes=notes, players=players, pedals=pedals), cache=cache)[0],
                first,
                last,
            )
            if notes
            else np.zeros_like(views["mix"])
        )
    return views


def write(score, report, output, pair=False, cues_only=False):
    """Publish the whole audition locally only after all requested views succeed."""
    if output.exists():
        raise ValueError(f"choose a new output directory, {output} already exists")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / "handoff"
        stage.mkdir()
        views = {} if cues_only else _audio(score, report, pair)
        raw = ["-f", "f32le", "-ar", str(RATE), "-ac", "2"]
        meters = {
            k: _measure(v.astype("<f4").tobytes(), raw) for k, v in views.items() if np.any(v)
        }
        usable = {
            k: m for k, m in meters.items() if math.isfinite(m.lufs) and math.isfinite(m.true_peak)
        }
        target = min([TARGET_LUFS] + [m.lufs - m.true_peak - 2 for m in usable.values()])
        report["files"] = {}
        for k, v in views.items():
            gain = target - usable[k].lufs if k in usable else 0
            pcm = np.rint(32767 * v * 10 ** (gain / 20))
            if not np.isfinite(pcm).all() or np.abs(pcm).max() > 32767:
                raise ValueError("sample peak exceeded available headroom")
            wavfile.write(stage / f"{k}.wav", RATE, pcm.astype("<i2"))
            report["files"][f"{k}.wav"] = dict(
                gain_db=gain, target_lufs=target if k in usable else None
            )
        (stage / "handoff.json").write_text(
            json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
        )
        stage.rename(output)


def command(argv):
    """Audition the handoff at the start of a one-based bar."""
    parser = argparse.ArgumentParser(prog="cvm handoff", description=command.__doc__)
    parser.add_argument("score", type=Path)
    parser.add_argument("--rig", type=Path)
    parser.add_argument(
        "--bar", required=True, type=int, help="first incoming bar, counting from 1"
    )
    parser.add_argument("--from", dest="outgoing", required=True, help="outgoing member name")
    parser.add_argument("--to", dest="incoming", required=True, help="incoming member name")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--pair", action="store_true", help="also hear just these players")
    mode.add_argument("--cues-only", action="store_true", help="skip audio and FFmpeg")
    parser.add_argument("--output", type=Path, default=Path("handoff"))
    args = parser.parse_args(argv)
    try:
        rig = BandRig.load(args.rig) if args.rig else None
        score, clock = PerformanceScore.load_with_clock(args.score, rig)
        report = cues(score, clock, args.bar, args.outgoing, args.incoming)
        write(score, report, args.output, args.pair, args.cues_only)
        describe(report)
        print(args.output / "handoff.json", *(args.output / name for name in report["files"]))
    except (OSError, ValueError) as exc:
        print(f"cvm handoff: {exc}", file=sys.stderr)
        return 2
    return 0
