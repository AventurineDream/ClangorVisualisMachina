"""Render a bass score or compare hands on the same gates and Studio drums."""

import argparse
import hashlib
import json
import subprocess
from dataclasses import replace
from pathlib import Path

import numpy as np
from bass import RIGS, STYLES, phrase, read, render
from clangor_visualis_machina.studio.strings.playing import allocate
from electronics import KNOBS
from hands import ATTACK, FINGERS
from scipy.io import wavfile

from clangor_visualis_machina.studio.instruments import RATE, synthesize
from clangor_visualis_machina.studio.score import Note

GROOVE = Path(__file__).with_name("hinge.toml")


def drums(score):
    """Play a light backbeat and leave air after the turnaround."""
    rng = np.random.default_rng(score.seed)
    track = np.zeros(round(RATE * score.duration))
    end = max(note.onset + note.duration for note in score.notes)
    for bar in range(int(np.ceil(end * score.tempo / 240))):
        kicks = (0, 1.5, 2.75) if bar % 2 == 0 else (0, 0.75, 2.5)
        for key, hits, level in [
            (36, kicks, 0.89),
            (38, (1, 3), 0.58),
            (42, [i / 2 for i in range(8)], 0.34),
        ]:
            for beat in hits:
                at = (bar * 4 + beat) * 60 / score.tempo
                if key == 38:
                    at += 0.012
                if at >= end:
                    continue
                velocity = level * (0.75 if beat % 1 else 1)
                note = Note("Kit", "drums", at, 0.23, key, velocity)
                hit = synthesize(note, rng, score.duration)
                start = round(at * RATE)
                track[start : start + len(hit)] += hit[: len(track) - start]
    return track


def measure(x, rate):
    """Read BS.1770 integrated loudness and true peak, discarding ffmpeg output."""
    args = [
        "ffmpeg",
        "-hide_banner",
        "-nostats",
        "-f",
        "f32le",
        "-ar",
        str(rate),
        "-ac",
        "1",
        "-i",
        "-",
        "-af",
        "loudnorm=print_format=json",
        "-f",
        "null",
        "-",
    ]
    if len(x) < round(rate * 0.4):
        x = np.pad(x, (0, round(rate * 0.4) - len(x)))
    # Keep the absolute gate away from quiet DI signals during analysis.
    peak = np.max(abs(x))
    if not peak:
        raise ValueError("silent input, check pickup volume")
    boost = max(1, 0.25 / peak)
    result = subprocess.run(
        args, input=(x * boost).astype("<f4").tobytes(), capture_output=True, check=True
    )
    stats = json.loads(result.stderr[result.stderr.rindex(b"{") : result.stderr.rindex(b"}") + 1])
    levels = float(stats["input_i"]), float(stats["input_tp"])
    if not np.isfinite(levels).all():
        raise ValueError("too quiet to measure loudness, check pickup and velocity")
    return tuple(float(v - 20 * np.log10(boost)) for v in levels)


def _write(path, x, rate):
    wavfile.write(path, rate, x.astype(np.float32))


def _levels(x):
    lufs, peak = measure(x, RATE)
    return dict(
        lufs=lufs,
        dbtp=peak,
        peak_dbfs=float(20 * np.log10(np.max(abs(x)))),
        sha256_f32le=hashlib.sha256(x.astype("<f4").tobytes()).hexdigest(),
    )


def match(raw, target):
    """Iterate only constant gain, allowing for a changing absolute loudness gate."""
    level, peak = measure(raw, RATE)
    gain = min(target - level, -2 - peak)
    best = None
    for attempt in range(6):
        y = raw * 10 ** (gain / 20)
        stats = _levels(y)
        error = target - stats["lufs"]
        if best is None or abs(error) < best[0]:
            best = abs(error), y, dict(stats, gain_db=gain)
        if abs(error) < 0.025 or (stats["dbtp"] >= -2 and error > 0):
            break
        # A disappearing tail block can move the meter in either direction.
        gain += min(error / (1 if attempt < 2 else 2), -2 - stats["dbtp"])
    return best[1], best[2]


def variants(data, card, styles):
    """Revoice only independent attacks. Carry the written note across every pass."""
    base = phrase(**data, card=card)
    result = {"solo": base}
    for style in styles:
        if style == "impact-off":
            changed = replace(base, gestures=tuple(replace(g, impact=0) for g in base.gestures))
        else:
            changed = phrase(**data, card=card, style=style, lock_gates=True)
        if changed.score != base.score:
            raise ValueError(f"{style} changed the comparison score")
        result[style] = changed
    return result


def compare(out, card, data, styles):
    """Level-match the bass alone, then add one unchanging kit to every matched bass."""
    takes = variants(data, card, styles or ("fingerstyle", "pick", "mute", "slap"))
    solo = takes["solo"]
    reports = {k: inspect_take(t, RATE) for k, t in takes.items()}
    stems = {}
    for k, t in takes.items():
        # The score may already use the requested hand on every eligible note.
        stems[k] = stems["solo"] if k != "solo" and t.gestures == solo.gestures else render(t, RATE)
    repeat = render(phrase(**data, card=card), RATE)
    if not np.array_equal(stems["solo"], repeat):
        raise ValueError("preset recall or repeat differs")
    stats = {k: _levels(x) for k, x in stems.items()}
    # Leave at least 5 dB for the common drum stem before summation.
    target = min(-28, *(s["lufs"] - s["dbtp"] - 5 for s in stats.values()))
    kit = drums(solo.score)
    dry_kit = kit * 10 ** ((-62 - measure(kit, RATE)[0]) / 20)
    matched_kit, kit_stats = match(kit, target - 3)
    _write(out / "drums.wav", matched_kit, RATE)
    _write(out / "drums-dry.wav", dry_kit, RATE)
    report = {
        "target_lufs": target,
        "rate": RATE,
        "drums": kit_stats,
        "drums_dry": _levels(dry_kit),
        "repeat_sha256_f64le": hashlib.sha256(repeat.astype("<f8").tobytes()).hexdigest(),
        "takes": {},
    }
    for name, x in stems.items():
        y, matched = match(x, target)
        mix_name = "mix" if name == "solo" else name + "-mix"
        dry_mix = x + dry_kit
        mixed = y + matched_kit
        levels = dict(
            dry=stats[name], matched=matched, mix=_levels(mixed), mix_dry=_levels(dry_mix)
        )
        report["takes"][name] = levels
        for filename, samples in [
            (name + "-dry", x),
            (name, y),
            (mix_name + "-dry", dry_mix),
            (mix_name, mixed),
        ]:
            _write(out / f"{filename}.wav", samples, RATE)
        print(f"{name}: {matched['lufs']:.2f} LUFS, {matched['dbtp']:.2f} dBTP")
    (out / "levels.json").write_text(json.dumps(report, indent=2) + "\n")
    (out / "events.json").write_text(json.dumps(reports, indent=2) + "\n")


def inspect_take(take, rate):
    """Explain how a score resolves before paying for a render."""
    pairs = list(zip(take.score.notes, take.gestures, strict=True))
    events = allocate(pairs, take.setup, take.contact, rate)
    info = []
    for e in events:
        c = e.contact
        info.append(
            dict(
                start_frame=e.start,
                stop_frame=e.stop,
                play=e.gesture.play,
                impact=e.gesture.impact,
                blade=e.gesture.blade,
                inactive=list(e.gesture.inactive),
                noise=c.noise,
                at_s=e.start / rate,
                gate_s=e.note.gate,
                voice=e.string.name,
                fret=e.note.midi - e.string.tuning_midi,
                midi=e.note.sounding_midi,
                velocity=e.note.velocity,
                technique=e.gesture.technique,
                pick=c.pick,
                position=e.gesture.position or c.position,
                angle_deg=c.angle_deg,
                attack_ms=c.attack_ms,
                width_mm=c.width_mm,
                mute=e.gesture.mute or c.mute,
                pitch=e.gesture.pitch,
                linked=e.linked,
            )
        )
    return dict(duration_s=take.score.duration, notes=info, controls_seconds=take.controls)


def main():
    """Keep demos in a new directory so successive takes remain available."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?")
    parser.add_argument("--list", action="store_true", help="list presets and bounded controls")
    parser.add_argument(
        "--inspect", action="store_true", help="resolve and validate without rendering"
    )
    parser.add_argument("--show", choices=RIGS, help="print an editable TOML card")

    parser.add_argument("--score", type=Path)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--card", type=Path)
    source.add_argument("--preset", choices=RIGS)
    parser.add_argument("--rate", type=int, default=RATE)
    parser.add_argument("--style", choices=[s for s in STYLES if s != "harmonic"])
    parser.add_argument("--compare", action="store_true")
    parser.add_argument(
        "--styles",
        nargs="+",
        choices=["fingerstyle", "pick", "mute", "slap", "pop", "thumb", "impact-off"],
    )
    parser.add_argument("--response", choices=["original", "refined"])
    args = parser.parse_args()
    if args.list:
        print(
            json.dumps(
                dict(
                    presets={
                        name: read(path).get(
                            "description", "Original nickel rounds and single coil"
                        )
                        for name, path in RIGS.items()
                    },
                    play=list(STYLES),
                    finger=list(FINGERS),
                    grid=ATTACK,
                    knob_defaults=KNOBS,
                ),
                indent=2,
            )
        )
        return
    if args.show:
        print(RIGS[args.show].read_text(), end="")
        return
    if args.inspect and args.compare:
        parser.error("inspect a single score without --compare")
    data = read(args.score or GROOVE)
    if args.preset:
        data["preset"] = args.preset
    if args.response:
        data["response"] = args.response
    elif not args.score and (args.style or args.preset or args.card or args.styles):
        data["response"] = "refined"
    if args.styles and not args.compare:
        parser.error("--styles requires --compare")
    if not args.compare:
        take = phrase(**data, card=args.card, style=args.style)
        if args.inspect:
            print(json.dumps(inspect_take(take, args.rate), indent=2))
            return
    if args.output is None:
        parser.error("give a new output path, or try --list or --inspect")
    root = Path(__file__).resolve().parents[2]
    if args.output.resolve().is_relative_to(root):
        parser.error("choose a new output folder outside the repository")
    if args.compare and (args.style or args.rate != RATE):
        parser.error("--compare uses the Studio rate and --styles instead of --style")
    args.output.mkdir(parents=True, exist_ok=False)
    if args.compare:
        compare(args.output, args.card, data, args.styles)
    else:
        x = render(take, args.rate)
        _write(args.output / "dry.wav", x, args.rate)
        level, peak = measure(x, args.rate)
        gain = min(-23 - level, -1.5 - peak)
        _write(args.output / "listen.wav", x * 10 ** (gain / 20), args.rate)
        print(f"Dry {level:.2f} LUFS, listening gain {gain:+.2f} dB")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, FileNotFoundError, FileExistsError) as error:
        raise SystemExit(f"bass: {error}") from error
