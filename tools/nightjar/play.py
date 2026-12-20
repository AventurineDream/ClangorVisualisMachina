"""Print the listening round, register tests and Lantern duet outside Git."""

import argparse
import sys
import tomllib
from dataclasses import replace
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from clangor_visualis_machina.studio import sax
from clangor_visualis_machina.studio.mix import _measure, mix
from clangor_visualis_machina.studio.score import PerformanceScore

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "moth"))
from lantern import performance  # noqa: E402

RATE = 44100


def level(x, lufs):
    """Use one gain over the complete passage, including rests."""
    m = _measure(x.astype("<f4").tobytes(), ["-f", "f32le", "-ar", str(RATE), "-ac", "2"])
    return x * 10 ** (min(lufs - m.lufs, -2 - m.true_peak) / 20)


def save(path, audio):
    """Keep the review masters uncompressed and protect PCM headroom."""
    if not np.isfinite(audio).all() or abs(audio).max() >= 1:
        raise ValueError(f"check {path} for overload")
    wavfile.write(path, RATE, np.rint(audio * 32767).astype("<i2"))


def porch(dest):
    """Add a stereo flight to the full score with room on the instruments."""
    score = PerformanceScore.load(HERE / "porch.toml")
    scene, members = mix(score)
    print(members, flush=True)
    wing, _ = performance(tomllib.loads((HERE / "flight.toml").read_text()), "song")
    if wing.shape != scene.shape:
        raise ValueError("match flight and score duration")
    save(dest / "Leave-a-Light-On.wav", level(level(scene, -20) + level(wing, -24), -17))


def compare(dest):
    """Use the identical backing for all three, then print separate range studies."""
    score = PerformanceScore.load(HERE.parents[1] / "docs/examples/nightjar.toml")
    band = level(mix(PerformanceScore.load(HERE / "club.toml"))[0], -23)
    takes = []
    for name in ("bass", "alto", "tenor"):
        notes = tuple(replace(n, synth=n.synth | {"model": name}) for n in score.notes)
        takes.append(level(mix(replace(score, notes=notes))[0], -22))
    joined = takes + [level(band + a, -19) for a in takes]
    save(dest / "Three-at-the-Screen.wav", np.concatenate(joined))
    ranges = []
    for name, horn in sax.HORNS.items():
        low = horn.low
        slot = horn.vent
        template = PerformanceScore.load(HERE / "register.toml")
        delta = low - 42
        shifted = []
        for n in template.notes:
            steps = tuple((at, key + delta) for at, key in n.line.steps)
            shifted.append(
                replace(
                    n,
                    synth=(n.synth or {}) | {"model": name},
                    midi=n.midi + delta,
                    line=replace(n.line, steps=steps),
                )
            )
        print(name, low, slot, horn.high)
        ranges.append(level(mix(replace(template, notes=tuple(shifted)))[0], -21))
    save(dest / "Across-the-Break.wav", np.concatenate(ranges))


def main():
    """Choose a fresh destination and an optional smaller replay."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--only", choices=("duet", "tests"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    if args.only != "tests":
        porch(args.out)
    if args.only != "duet":
        compare(args.out)


if __name__ == "__main__":
    main()
