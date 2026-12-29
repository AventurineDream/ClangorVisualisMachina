"""Pass an editable sketch between players and compare an optional alternate mix."""

import argparse
import json
import math
import sys
import tempfile
import tomllib
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from .audition import _excerpt, passage
from .instruments import RATE
from .mix import TARGET_LUFS, _measure, mix
from .rig import BandRig
from .score import PerformanceScore


def overlay(score: Path, replies: list[Path]) -> str:
    """Keep the original clock and text. A reply can only add performance tables."""
    parts = [score.read_text(encoding="utf-8")]
    expected = tomllib.loads(parts[0])
    for path in replies:
        text = path.read_text(encoding="utf-8")
        data = tomllib.loads(text)
        if (
            not data
            or data.keys() - {"notes", "phrases", "drums"}
            or not all(
                isinstance(rows, list) and rows and all(isinstance(row, dict) for row in rows)
                for rows in data.values()
            )
        ):
            raise ValueError(f"{path}: use only [[notes]], [[phrases]] or [[drums]] for a reply")
        parts.append(text)
        for key, rows in data.items():
            original = expected.setdefault(key, [])
            if not isinstance(original, list):
                raise ValueError(f"expected [[{key}]] tables in the call")
            original.extend(rows)
    joined = "\n\n".join(parts)
    # Inline assignments can silently attach to the preceding TOML table.
    if tomllib.loads(joined) != expected:
        raise ValueError("use explicit [[notes]], [[phrases]] or [[drums]] tables in replies")
    return joined


def render(args, stage: Path) -> None:
    """Render independent source clocks at matching local seconds and a shared target."""
    rig = BandRig.load(args.rig) if args.rig else None
    sources = {"jam": overlay(args.score, args.reply)}
    if args.challenge:
        sources["challenge"] = args.challenge.read_text(encoding="utf-8")
    scores = {}
    for label, text in sources.items():
        path = stage / f"{label}.toml"
        path.write_text(text, encoding="utf-8")
        scores[label] = PerformanceScore.load(path, rig)
    if not math.isfinite(args.seconds) or not 0.5 <= args.seconds <= 30:
        raise ValueError("choose --seconds between 0.5 and 30")
    seconds = min(args.seconds, min(s.duration for s in scores.values()) - args.start)
    takes = []
    for label, score in scores.items():
        clip, first, _ = passage(score, args.start, seconds)
        # Different instruments may need different prerolls. Keep an identical
        # sample count when rounding two fractional clock origins.
        audio = _excerpt(mix(clip)[0], first, first + round(seconds * RATE))
        measured = _measure(
            audio.astype("<f4").tobytes(), ["-f", "f32le", "-ar", str(RATE), "-ac", "2"]
        )
        if not math.isfinite(measured.lufs):
            raise ValueError(f"silent {label} excerpt. Try another window")
        takes.append((label, audio, measured))
    target = min(TARGET_LUFS, *(m.lufs - m.true_peak - 2 for _, _, m in takes))
    report = dict(start=args.start, seconds=len(takes[0][1]) / RATE, target_lufs=target, takes={})
    for label, audio, measured in takes:
        gain = target - measured.lufs
        pcm = np.rint(audio * (32767 * 10 ** (gain / 20)))
        if not np.isfinite(pcm).all() or np.max(np.abs(pcm)) > 32767:
            raise ValueError("invalid sample or peak exceeds headroom")
        wavfile.write(stage / f"{label}.wav", RATE, pcm.astype("<i2"))
        report["takes"][label] = dict(
            gain_db=gain, members=sorted({n.member for n in scores[label].notes})
        )
    (stage / "jam.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


def command(argv: list[str]) -> int:
    """Rehearse a score with optional replies and a complete alternative score."""
    parser = argparse.ArgumentParser(prog="cvm jam", description=command.__doc__)
    parser.add_argument("score", type=Path)
    parser.add_argument("--rig", type=Path)
    parser.add_argument(
        "--reply",
        type=Path,
        action="append",
        default=[],
        help="append an event fragment on the same clock (repeatable)",
    )
    parser.add_argument(
        "--challenge", type=Path, help="compare a separate full score with the same rig"
    )
    parser.add_argument("--start", type=float, default=0, help="seconds from the beginning")
    parser.add_argument(
        "--seconds", type=float, default=20, help="excerpt length, 0.5 to 30 seconds"
    )
    parser.add_argument("--output", type=Path, required=True, help="new private directory")
    args = parser.parse_args(argv)
    try:
        if args.output.exists() or args.output.is_symlink():
            raise ValueError("choose a new output directory")
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.output.parent) as work:
            stage = Path(work) / "take"
            stage.mkdir()
            render(args, stage)
            stage.rename(args.output)
    except (ValueError, OSError, RuntimeError) as exc:
        print(f"cvm jam: {exc}", file=sys.stderr)
        return 2
    print(args.output / "jam.toml", args.output / "jam.wav")
    if args.challenge:
        print(args.output / "challenge.toml", args.output / "challenge.wav")
    return 0
