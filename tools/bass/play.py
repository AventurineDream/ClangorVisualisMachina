"""Render one bass part, or make the four-bar #94 listening set with Studio drums."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
from bass import CARD, STYLES, phrase, read, render
from scipy.io import wavfile

from clangor_visualis_machina.studio.instruments import RATE, synthesize
from clangor_visualis_machina.studio.score import Note

GROOVE = Path(__file__).with_name("hinge.toml")


def drums(score):
    """Play a light backbeat and leave air after the turnaround."""
    rng = np.random.default_rng(score.seed)
    track = np.zeros(round(RATE * score.duration))
    for bar in range(4):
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
                velocity = level * (0.75 if beat % 1 else 1)
                note = Note("Kit", "drums", at, 0.23, key, velocity)
                hit = synthesize(note, rng, score.duration)
                start = round(at * RATE)
                track[start : start + len(hit)] += hit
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


def compare(out, card):
    """Reuse one performance for solo and mix, then vary touch alone."""
    data = read(GROOVE)
    take = phrase(**data, card=card)
    solo = render(take, RATE)
    repeat = render(phrase(**read(GROOVE), card=card), RATE)
    if not np.array_equal(solo, repeat):
        raise ValueError("preset recall or repeat differs")
    kit = drums(take.score)
    kit_gain = 10 ** ((measure(solo, RATE)[0] - measure(kit, RATE)[0] - 3) / 20)
    kit *= kit_gain
    _write(out / "drums-dry.wav", kit, RATE)
    stems = {"solo": solo, "mix": solo + kit}
    for style in ("fingerstyle", "pick", "mute", "slap"):
        stems[style] = render(phrase(**data, card=card, style=style), RATE)
    stats = {k: measure(x, RATE) for k, x in stems.items()}
    target = min(-23, *(i - peak - 1.5 for i, peak in stats.values()))
    report = {
        "target_lufs": target,
        "drum_gain": kit_gain,
        "repeat_sha256_f64le": hashlib.sha256(solo.astype("<f8").tobytes()).hexdigest(),
    }
    for name, x in stems.items():
        raw, peak = stats[name]
        gain = target - raw
        y = x * 10 ** (gain / 20)
        level, tp = measure(y, RATE)
        _write(out / f"{name}-dry.wav", x, RATE)
        _write(out / f"{name}.wav", y, RATE)
        report[name] = dict(raw_lufs=raw, raw_dbtp=peak, gain_db=gain, lufs=level, dbtp=tp)
    print(json.dumps(report, indent=2))
    (out / "levels.json").write_text(json.dumps(report, indent=2) + "\n")


def main():
    """Keep demos in a new directory so successive takes remain available."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--score", type=Path)
    parser.add_argument("--card", type=Path, default=CARD)
    parser.add_argument("--rate", type=int, default=RATE)
    parser.add_argument("--style", choices=STYLES)
    parser.add_argument("--compare", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    if args.output.resolve().is_relative_to(root):
        parser.error("choose a new output folder outside the repository")
    if args.compare and (args.style or args.score or args.rate != RATE):
        parser.error("--compare uses hinge.toml at the Studio rate without a style override")
    args.output.mkdir(parents=True, exist_ok=False)
    if args.compare:
        compare(args.output, args.card)
    else:
        take = phrase(**read(args.score or GROOVE), card=args.card, style=args.style)
        x = render(take, args.rate)
        _write(args.output / "dry.wav", x, args.rate)
        level, peak = measure(x, args.rate)
        gain = min(-23 - level, -1.5 - peak)
        _write(args.output / "listen.wav", x * 10 ** (gain / 20), args.rate)
        print(f"Dry {level:.2f} LUFS, listening gain {gain:+.2f} dB")


if __name__ == "__main__":
    main()
