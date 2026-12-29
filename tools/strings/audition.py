"""Write a dry two-gesture studio study at two contact points into a new directory."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
from time import process_time

import numpy as np
from scipy.io import wavfile

from clangor_visualis_machina.studio.instruments import RATE
from clangor_visualis_machina.studio.score import PerformanceScore
from clangor_visualis_machina.studio.strings import Contact, load_setup, render_player

HERE = Path(__file__).parent


def main() -> None:
    """Match whole-take RMS with scalar gain only, retaining at least 3 dB peak headroom."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--score", type=Path, default=HERE / "afterlight.toml")
    parser.add_argument("--setup", type=Path, default=HERE / "setup.toml")
    parser.add_argument("--member", default="Study")
    args = parser.parse_args()
    score = PerformanceScore.load(args.score)
    setup = load_setup(args.setup, args.member)
    args.output.mkdir(parents=True, exist_ok=False)
    takes = {}
    for gesture in ("pluck", "bow"):
        for point, position in (("bridge", 0.085), ("fingerboard", 0.31)):
            contact = Contact(
                gesture,
                position,
                width_mm=1.8 if gesture == "pluck" else 7,
                attack_ms=0.38 if gesture == "pluck" else 62,
            )
            start = process_time()
            audio = render_player(score, args.member, setup, contact)
            elapsed = process_time() - start
            rms = np.sqrt(np.mean(audio**2))
            if not np.isfinite(rms) or rms == 0:
                raise ValueError("expected audible finite output")
            audio /= rms
            takes[f"{gesture}-{point}"] = audio
            print(f"{gesture}-{point}: {elapsed:.3f} CPU s, raw RMS {rms:.6f}")
    gain = min(0.08, 0.7 / max(np.max(np.abs(a)) for a in takes.values()))
    for name, audio in takes.items():
        path = args.output / f"{name}.wav"
        wavfile.write(path, RATE, np.rint(audio * gain * 32767).astype("<i2"))
        print(hashlib.sha256(path.read_bytes()).hexdigest(), path)


if __name__ == "__main__":
    main()
