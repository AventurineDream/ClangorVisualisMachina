"""Export one performance without an album folder or catalog changes."""

import argparse
import json
import math
import sys
import tempfile
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from . import grand, winds
from .instruments import RATE
from .mix import master, mix
from .rig import BandRig
from .score import PerformanceScore


def command(argv: list[str]) -> int:
    """Write a full score or a prefix as WAV, mastered MP3 and measurement JSON."""
    parser = argparse.ArgumentParser(prog="cvm mix", description=command.__doc__)
    parser.add_argument("score", type=Path)
    parser.add_argument("--rig", type=Path)
    parser.add_argument("--seconds", type=float, help="length from beat zero, default full score")
    parser.add_argument("--output", type=Path, default=Path("mix"))
    args = parser.parse_args(argv)
    try:
        if args.output.exists():
            raise ValueError("choose a new output folder")
        score = PerformanceScore.load(args.score, BandRig.load(args.rig) if args.rig else None)
        if args.seconds is not None:
            if not 0.5 <= args.seconds <= score.duration:
                raise ValueError("--seconds must be between 0.5 and the score duration")
            # Render crossing notes intact so glides and releases keep their clocks.
            notes = tuple(n for n in score.notes if n.onset < args.seconds)
            if not notes:
                raise ValueError("no events in the selected time")
            # Keep pedal ramps whose next point lies beyond the cut.
            if score.pedals:
                if not score.players and not any(n.instrument in winds.NEW for n in score.notes):
                    score = grand.prefix(score, args.seconds)
            else:
                score = replace(
                    score,
                    notes=notes,
                    duration=max(args.seconds, max(n.onset + n.duration for n in notes)),
                )
        audio, levels = mix(score)
        if args.seconds is not None and round(args.seconds * RATE) < len(audio):
            audio = audio[: round(args.seconds * RATE)].copy()
            audio[-882:] *= np.linspace(1, 0, 882)[:, None]
        if len(audio) < RATE // 2 or not np.isfinite(audio).all():
            raise ValueError("use at least half a second of finite audio")
        payload, measured, _ = master(audio)
        gain = min(1, 0.95 / float(np.max(abs(audio))))
        report = dict(
            title=score.title,
            seconds=len(audio) / RATE,
            mp3=asdict(measured),
            wav_gain_db=20 * math.log10(gain),
            member_rms=levels,
        )
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=args.output.parent) as work:
            path = Path(work) / "mix"
            path.mkdir()
            wavfile.write(path / "mix.wav", RATE, np.rint(audio * gain * 32767).astype("<i2"))
            (path / "mix.mp3").write_bytes(payload)
            (path / "mix.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
            path.rename(args.output)
        print(args.output / "mix.mp3")
    except (ValueError, OSError, RuntimeError) as exc:
        print(f"cvm mix: {exc}", file=sys.stderr)
        return 2
    return 0
