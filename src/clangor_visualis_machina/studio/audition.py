"""Audition a short passage solo or in context without modifying the score or rig."""

from __future__ import annotations

import argparse
import json
import math
import sys
import tempfile
from dataclasses import replace
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from . import additive, clarinet, grand, sax, subtractive, vector, winds
from .drums import length
from .instruments import RATE
from .mix import TARGET_LUFS, _measure, mix
from .modulation import active_targets
from .parts import BY_KEY, edit_parts, parse_parts
from .performance import overrides
from .rig import BandRig
from .score import KITS, Note, PerformanceScore
from .spectral import orbit_tail
from .takes import VoiceCache
from .texture import space_tail
from .wavetable import edit_synth, synth_edits, synth_options


def demo() -> PerformanceScore:
    """Play four bars with ghost strokes, pedal closures and a descending fill."""
    notes = []
    for bar in range(4):
        for step in range(16):
            t = 2 * bar + step / 8 + (0.015 if step % 2 else 0)
            if step % 2 == 0:
                opened = step == 14 and bar != 3
                notes.append(
                    Note(
                        "Kit",
                        "drums",
                        t,
                        0.45 if opened else 0.08,
                        46 if opened else 42,
                        0.55 if step % 4 else 0.39,
                        pan=-0.24,
                    )
                )
            if step in ((0, 3, 7, 10) if bar % 2 == 0 else (0, 6, 9)):
                notes.append(Note("Kit", "drums", t, 0.31, 36, 0.9 if step == 0 else 0.71))
            if bar == 3 and step >= 12:
                notes.append(
                    Note(
                        "Kit",
                        "drums",
                        t,
                        0.1,
                        (50, 47, 43, 41)[step - 12],
                        0.65 + 0.07 * (step - 12),
                        pan=(step - 13.5) * 0.2,
                    )
                )
            elif step in (4, 12, 6, 15):
                ghost = step in (6, 15)
                notes.append(
                    Note(
                        "Kit",
                        "drums",
                        t + 0.006,
                        0.09,
                        38,
                        0.52 if ghost else 0.79,
                        bite=0.28,
                        articulation="ghost" if ghost else "normal",
                    )
                )
        root = (33, 36, 31, 28)[bar]
        for offset, interval, duration in [
            (0, 0, 0.29),
            (0.39, 12, 0.11),
            (0.875, 7, 0.17),
            (1.25, 0, 0.36),
            (1.77, 10, 0.14),
        ]:
            notes.append(
                Note("Bass", "electric-bass", 2 * bar + offset, duration, root + interval, 0.81)
            )
        for offset in (0.25, 1.14, 1.75):
            for interval in (22, 27, 31):
                notes.append(
                    Note(
                        "Keys", "tine-keys", 2 * bar + offset, 0.14, root + interval, 0.33, pan=0.19
                    )
                )
    return PerformanceScore("Four bars", 8, tuple(notes), seed=17, room_seed=42, room_seconds=0.4)


def _release(n: Note, tempo: float) -> float:
    """Include long synth releases in the bounded audition lead-in."""
    p = n.synth or {}
    if n.instrument == "grand-piano":
        return math.inf  # Key-up alone cannot bound a pedaled tail.
    if n.instrument == "blackthorn":
        return p.get("release", clarinet.RELEASE)
    if n.instrument == "sax":
        return p.get("release", sax.RELEASE)
    if n.instrument == "additive":
        return additive.settings(p)["release"]
    if n.instrument == "vector":
        return vector.settings(p)["release"]
    if n.instrument == "subtractive":
        return subtractive.settings(p)["release"]
    delay = 3 * p.get("echo_beats", 0.5) * 60 / tempo if p.get("echo") else 0
    targets = active_targets(n)
    return max(
        0.45,
        p.get("release", 0.25)
        + max(delay, space_tail(p, "space" in targets), orbit_tail(p, tempo, "orbit" in targets)),
    )


def _synth_lead(score):
    return max(
        (
            max(4, _release(n, score.tempo))
            for n in score.notes
            if n.instrument
            in ("wavetable", "subtractive", "vector", "additive", "sax", "blackthorn", *winds.NEW)
        ),
        default=0,
    )


class EmptyPassageError(ValueError):
    """No events or tails can reach the audition window."""


def passage(
    score: PerformanceScore,
    start: float,
    seconds: float,
    *,
    natural: bool = False,
    lead: float = 0,
    preserve: frozenset[tuple[str, float]] = frozenset(),
) -> tuple[PerformanceScore, int, int]:
    """Keep a bounded lead-in for decays and return sample boundaries for the excerpt."""
    if not 0 <= start < score.duration or not 0.5 <= seconds <= 30:
        raise ValueError("start must be in the score and seconds between 0.5 and 30")
    end = min(start + seconds, score.duration)
    if round((end - start) * RATE) < RATE // 2:
        raise ValueError("select at least half a second before the end")

    # A clipped score must retain both the prior reservoir and lookahead for
    # inhalations. Slice the performed signal, never restart a player's body.
    if score.players or any(n.instrument in winds.NEW for n in score.notes):
        return score, round(start * RATE), round(end * RATE)
    if any(n.instrument == "grand-piano" for n in score.notes):
        return grand.prefix(score, end), round(start * RATE), round(end * RATE)
    natural = natural or any(n.part or n.uses_technique for n in score.notes)
    # Align comparisons even when only one of the takes has natural decay.
    origin = max(
        0.0,
        start
        - max(
            2.4 if natural else 1,
            score.room_seconds,
            lead,
            _synth_lead(score),
        ),
    )
    # Preserve the oscillator clock and full gesture when cutting through a phrase.
    performed = [
        n
        for n in score.notes
        if (n.line or n.play or (n.member, n.onset) in preserve)
        and n.onset < end
        and n.onset + n.gate + max(lead, _release(n, score.tempo)) > origin
    ]
    if performed:
        origin = min(origin, min(n.onset for n in performed))
    # Carry notes across the cut. A long held note reattacks in the lead-in only.
    notes = []
    for note in score.notes:
        first_hit = note.contacts[0][0] if note.articulation in {"flam", "drag"} else note.onset
        if first_hit >= end or note.onset + note.gate + _release(note, score.tempo) <= origin:
            continue
        offset = max(0.0, note.onset - origin)
        if note.articulation == "roll" and note.onset < origin:
            # Enter a held roll on its original subdivision and accent pattern.
            cycle = 4 / (note.stroke_rate or 16)
            offset = (note.onset - origin) % cycle
            if offset >= note.onset + note.gate - origin:
                continue
        duration = max(0.005, min(note.onset + note.duration - origin, end - origin + 0.1) - offset)
        if note.line or note.play or (note.member, note.onset) in preserve:
            duration = note.duration
        notes.append(replace(note, time=offset, microtiming=0, duration=duration))
    if not notes:
        raise EmptyPassageError("no notes in the selected passage")
    clip = replace(
        score,
        notes=tuple(notes),
        duration=max(end - origin + 0.2, max(n.onset + n.duration for n in notes)),
    )
    return clip, round((start - origin) * RATE), round((end - origin) * RATE)


def _ring(note: Note) -> float:
    """Account for contacts near the end of a roll and open hats on closed keys."""
    if note.uses_technique and round(note.midi) in {42, 44, 46}:
        return 1.1
    return length(round(note.midi)) + (note.gate if note.articulation in {"roll", "rebound"} else 0)


def _excerpt(audio: np.ndarray, first: int, last: int) -> np.ndarray:
    """Keep the stem fades sample-aligned with the reference."""
    clip = audio[first:last].copy()
    clip[:220] *= np.linspace(0, 1, 220)[:, None]
    clip[-882:] *= np.linspace(1, 0, 882)[:, None]
    return clip


def member_levels(buses, first, last):
    """Meter dry member buses in the audition window before comparison gain."""
    result = {}
    for member, full in buses.items():
        part = full[first:last]
        rms = float(np.sqrt(np.mean(np.square(part, dtype=np.float64))))
        loudness = (
            _measure(
                part.astype("<f4").tobytes(), ["-f", "f32le", "-ar", str(RATE), "-ac", "2"]
            ).lufs
            if rms
            else None
        )
        result[member] = {
            "rms": rms,
            "lufs": loudness if loudness is not None and math.isfinite(loudness) else None,
        }
    return result


def swap_patch(score, member, model):
    """Keep the performance and musician's gesture bindings across a model swap."""
    rows = {}
    updated = []
    for index, n in enumerate(score.notes):
        if n.member != member:
            updated.append(n)
            continue
        if n.instrument != "subtractive":
            raise ValueError("--swap needs a subtractive member")
        before = n.synth or {}
        after = {"model": model}
        if "macros" in before:
            after["macros"] = before["macros"]
        key = json.dumps(before, sort_keys=True)
        if key not in rows:
            a, b = subtractive.settings(before), subtractive.settings(after)
            rows[key] = dict(
                before=before,
                after=after,
                changed=sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k)),
                note_indices=[],
            )
        rows[key]["note_indices"].append(index)
        updated.append(replace(n, synth=after))
    if not rows:
        raise ValueError("--swap needs a subtractive member")
    return replace(score, notes=tuple(updated)), list(rows.values())


def audition(
    score: PerformanceScore,
    member: str,
    kits: list[str],
    start: float,
    seconds: float,
    output: Path,
    mode: str = "both",
    *,
    preset_scores: dict[str, PerformanceScore] | None = None,
    swaps: list[dict] | None = None,
    stems: bool = False,
    levels: dict[str, float] | None = None,
) -> list[dict]:
    """Compare takes at a shared integrated loudness with two dB of peak headroom."""
    if stems and mode == "mix":
        raise ValueError("--stems requires --mode solo or both")
    if output.exists():
        raise ValueError(f"choose a new output directory, {output} already exists")
    natural = any(
        n.part or n.uses_technique
        for take in (score, *(preset_scores or {}).values())
        for n in take.notes
    )
    # A named synth patch can have a longer release than the score default.
    reference = next(iter((preset_scores or {}).values()), score)
    lead = max(_synth_lead(take) for take in (preset_scores or {"score": score}).values())
    # A temporary macro can turn a clipped plain note into a full-length gesture.
    # Give both takes the same clock, even when only one has a long effect tail.
    compared = tuple((preset_scores or {"score": score}).values())
    preserve = frozenset((n.member, n.onset) for take in compared for n in take.notes if n.play)
    clip, first, last = passage(
        reference, start, seconds, natural=natural, lead=lead, preserve=preserve
    )
    active = [
        n
        for n in clip.notes
        if n.onset
        + max(
            n.gate + _release(n, score.tempo),
            _ring(n) if natural and n.instrument == "drums" else 0,
        )
        > first / RATE
    ]
    if not any(n.member == member for n in active):
        raise ValueError(f"no part for {member!r} in this passage")
    if kits and not any(n.member == member and n.instrument == "drums" for n in active):
        raise ValueError("kit comparisons need a drums part")
    if len(set(kits)) != len(kits):
        raise ValueError("select each kit once")
    # Preset names are public text, never path components.
    variants = {}
    for number, (name, take) in enumerate((preset_scores or {}).items(), start=1):
        variants[f"preset-{number:02}"] = (
            name,
            passage(take, start, seconds, natural=natural, lead=lead, preserve=preserve)[0],
        )
    if not variants:
        for kit in kits or [None]:
            notes = tuple(
                replace(n, kit=kit, parts=None)
                if kit and n.member == member and n.instrument == "drums"
                else n
                for n in clip.notes
            )
            variants[kit or "score"] = (None, replace(clip, notes=notes))
    if (levels or stems) and not any(
        n.member == member and n.instrument == "drums" for n in active
    ):
        raise ValueError("microphones need a drums part")
    if levels:
        for label, (name, take) in variants.items():
            notes = tuple(
                replace(n, **levels) if n.member == member and n.instrument == "drums" else n
                for n in take.notes
            )
            variants[label] = name, replace(take, notes=notes)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as work:
        stage = Path(work) / "audio"
        stage.mkdir()
        report = []
        cache = VoiceCache()
        for view in ("solo", "mix") if mode == "both" else (mode,):
            takes = []
            meters = {}
            for label, (_, take) in variants.items():
                channels = {} if stems and view == "solo" else None
                buses = {}
                audio, _ = mix(
                    take,
                    solo=member if view == "solo" else None,
                    stems=channels,
                    cache=cache,
                    buses=buses,
                )
                meters[label] = member_levels(buses, first, last)
                del buses
                audio = _excerpt(audio, first, last)
                # Stage raw channels one take at a time to bound comparison memory.
                for mic, samples in (channels or {}).items():
                    np.save(stage / f"{label}-{mic}.npy", _excerpt(samples, first, last))
                raw = ["-f", "f32le", "-ar", str(RATE), "-ac", "2"]
                measured = _measure(audio.astype("<f4").tobytes(), raw)
                if not math.isfinite(measured.lufs):
                    raise ValueError(f"silent {view} passage, choose a different start or length")
                takes.append((label, audio, measured))
            # One shared ceiling per perspective protects transients without a limiter.
            target = min(TARGET_LUFS, *(m.lufs - m.true_peak - 2 for _, _, m in takes))
            for name, audio, measured in takes:
                gain = target - measured.lufs
                pcm = np.rint(audio * (32767 * 10 ** (gain / 20)))
                if np.max(np.abs(pcm)) > 32767:
                    raise ValueError("sample peak exceeded available headroom")
                filename = f"{view}-{name}.wav"
                wavfile.write(stage / filename, RATE, pcm.astype("<i2"))
                files = {}
                if stems and view == "solo":
                    for mic in ("close", "overhead", "room"):
                        path = stage / f"{name}-{mic}.npy"
                        samples = np.load(path, allow_pickle=False) * 10 ** (gain / 20)
                        files[mic] = f"{name}-{mic}.wav"
                        wavfile.write(stage / files[mic], RATE, samples.astype("<f4"))
                        path.unlink()
                report.append(
                    dict(
                        file=filename,
                        **({"stems": files} if files else {}),
                        **({"levels": levels} if levels else {}),
                        **({"preset": variants[name][0]} if variants[name][0] else {}),
                        member=member,
                        start=start,
                        seconds=len(pcm) / RATE,
                        member_levels=meters[name],
                        target_lufs=round(target, 2),
                        gain_db=round(gain, 2),
                    )
                )
        if swaps:
            (stage / "patches.json").write_text(
                json.dumps(swaps, indent=2) + "\n", encoding="utf-8"
            )
        (stage / "audition.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        stage.rename(output)
    return report


def command(argv: list[str]) -> int:
    """Render the built-in groove or audition a member of a Studio score."""
    parser = argparse.ArgumentParser(prog="cvm audition", description=command.__doc__)
    parser.add_argument(
        "score", nargs="?", type=Path, help="one performance TOML, default: built-in groove"
    )
    parser.add_argument("--rig", type=Path)
    parser.add_argument("--member", help="performer to isolate, defaults to the only drummer")
    alternatives = parser.add_mutually_exclusive_group()
    alternatives.add_argument(
        "--swap",
        choices=tuple(subtractive.MODELS),
        help="compare a fresh subtractive model while retaining gestures",
    )
    alternatives.add_argument("--preset", action="append", help="repeat to compare member sounds")
    alternatives.add_argument("--kit", choices=KITS, action="append", help="repeat to compare kits")
    parser.add_argument(
        "--part",
        action="append",
        metavar="PIECE.CONTROL=VALUE",
        help="compare one Felt or Chrome kit or preset with temporary edits, e.g. snare.wires=0",
    )
    parser.add_argument(
        "--stems",
        action="store_true",
        help="export separate close, overhead and room WAVs with the drum solo",
    )
    parser.add_argument("--overhead", type=float, help="temporary overhead level, 0 to 1")
    parser.add_argument("--close-mic", type=float, help="temporary direct level, 0 to 1")
    parser.add_argument("--room-send", type=float, help="temporary default drum room send, 0 to 1")
    parser.add_argument("--start", type=float, default=0)
    parser.add_argument("--seconds", type=float, default=8)
    parser.add_argument("--mode", choices=("solo", "mix", "both"), default="both")
    parser.add_argument("--output", type=Path, default=Path("audition"))
    parser.add_argument(
        "--play",
        action="append",
        metavar="NAME=VALUE",
        help="audition a member macro at a number or JSON list of values in [0,1]",
    )
    synth_options(parser)
    args = parser.parse_args(argv)
    try:
        if args.rig and not args.score:
            raise ValueError("--rig requires a score")
        rig = BandRig.load(args.rig) if args.rig else None
        score = PerformanceScore.load(args.score, rig) if args.score else demo()
        drummers = {n.member for n in score.notes if n.instrument == "drums"}
        if not args.member and len(drummers) != 1:
            raise ValueError(
                "select --member from " + ", ".join(sorted({n.member for n in score.notes}))
            )
        member = args.member or next(iter(drummers))
        kits = args.kit or (list(KITS) if not args.score and member == "Kit" else [])
        preset_scores = {}
        if args.preset:
            if not rig:
                raise ValueError("--preset requires a score and --rig")
            for name in args.preset:
                if name in preset_scores:
                    raise ValueError("select each preset once")
                rig.sound(member, name)
                preset_scores[name] = PerformanceScore.load(
                    args.score, rig, audition_preset=(member, name)
                )
        edits = synth_edits(args, rig, member)
        played_macros = overrides(args.play)
        swaps = None
        if args.swap:
            if edits or played_macros or args.part or kits:
                raise ValueError("audition --swap independently of other edits")
            swapped, swaps = swap_patch(score, member, args.swap)
            preset_scores = {"score": score, args.swap: swapped}
        if edits or played_macros:
            if args.part or kits or len(preset_scores) > 1:
                raise ValueError("compare one synth sound at a time")
            label, base = next(iter(preset_scores.items()), ("score", score))
            if not any(
                n.member == member
                and n.instrument
                in (
                    "wavetable",
                    "subtractive",
                    "vector",
                    "additive",
                    "sax",
                    "blackthorn",
                    "grand-piano",
                    *winds.NEW,
                )
                for n in base.notes
            ):
                raise ValueError("select a Studio synth, physical wind or grand-piano member")
            preset_scores[label] = base
            updated = tuple(
                replace(
                    n,
                    synth=edit_synth(n.synth, edits, n.instrument) if edits else n.synth,
                    play=((n.play or {}) | played_macros) or None,
                )
                if n.member == member
                and n.instrument
                in (
                    "wavetable",
                    "subtractive",
                    "vector",
                    "additive",
                    "sax",
                    "blackthorn",
                    "grand-piano",
                    *winds.NEW,
                )
                else n
                for n in base.notes
            )
            preset_scores[f"{label} (edited)"] = replace(base, notes=updated)
        if args.part:
            if member not in drummers or len(kits) + len(preset_scores) != 1 or kits == ["studio"]:
                raise ValueError("--part needs a drummer and one Felt or Chrome kit or preset")
            if preset_scores:
                label, base = next(iter(preset_scores.items()))
            else:
                label = kits[0]
                notes = tuple(
                    replace(n, kit=label, parts=None)
                    if n.member == member and n.instrument == "drums"
                    else n
                    for n in score.notes
                )
                base = replace(score, notes=notes)
                preset_scores[label] = base
            custom = parse_parts(args.part)
            played = {
                BY_KEY.get(round(n.midi))
                for n in score.notes
                if n.member == member
                and n.instrument == "drums"
                and args.start <= n.onset < args.start + args.seconds
            }
            if missing := sorted(custom.keys() - played):
                print(
                    f"cvm audition: no strikes in this passage for {', '.join(missing)}",
                    file=sys.stderr,
                )
            edited = tuple(
                replace(n, parts=edit_parts(n.parts, custom))
                if n.member == member and n.instrument == "drums"
                else n
                for n in base.notes
            )
            preset_scores["custom" if label != "custom" else "custom (edited)"] = replace(
                base, notes=edited
            )
        report = audition(
            score,
            member,
            kits,
            args.start,
            args.seconds,
            args.output,
            args.mode,
            preset_scores=preset_scores,
            swaps=swaps,
            stems=args.stems,
            levels={
                k: vars(args)[k]
                for k in ("overhead", "close_mic", "room_send")
                if vars(args)[k] is not None
            },
        )
    except (ValueError, OSError) as error:
        print(f"cvm audition: {error}", file=sys.stderr)
        return 2
    if args.swap and report and report[0]["seconds"] < 3:
        print(
            "Short passage. Loudness matching can be unreliable for sparse notes.", file=sys.stderr
        )
    for row in report:
        label = f"  {row['preset']}" if "preset" in row else ""
        print(f"{args.output / row['file']}  {row['target_lufs']:.2f} LUFS target{label}")
    return 0
