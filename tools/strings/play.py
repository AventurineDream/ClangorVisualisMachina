"""Audition a compact string score with optional per-player recall."""

import argparse
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from clangor_visualis_machina.studio.strings.performance import load_take


def main():
    """Write peak-safe listening PCM, leaving the raw render untouched."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rig", type=Path)
    parser.add_argument("--member")
    parser.add_argument("--rate", type=int, default=44100)
    args = parser.parse_args()
    audio = load_take(args.score, args.member, rig=args.rig).render(args.rate)
    peak = np.max(abs(audio))
    if not np.isfinite(peak) or peak == 0:
        parser.error("no finite, audible output; check contacts, phases and gains")
    with args.output.open("xb") as out:
        wavfile.write(out, args.rate, np.rint(audio * (25000 / peak)).astype("<i2"))
    print(f"Raw peak {peak:.6g}. Listening copy scaled to -2.35 dBFS sample peak.")


if __name__ == "__main__":
    main()
