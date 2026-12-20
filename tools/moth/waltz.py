"""Compare Lantern's opening call, then play both parts of Porchlight Waltz."""

import argparse
import tomllib
from pathlib import Path

import numpy as np
from lantern import RATE, performance
from scipy.io import wavfile

from clangor_visualis_machina.studio.mix import _measure


def match(*takes, target=-19):
    """Match whole takes while leaving at least 2 dB of true peak headroom."""
    meters = [
        _measure(x.astype("<f4").tobytes(), ["-f", "f32le", "-ar", str(RATE), "-ac", "2"])
        for x in takes
    ]
    goal = min(target, *(m.lufs - 2 - m.true_peak for m in meters))
    return [x * 10 ** ((goal - m.lufs) / 20) for x, m in zip(takes, meters, strict=True)]


def write(path, x):
    """Prevent wrapping on export to 16-bit stereo."""
    if not np.isfinite(x).all() or abs(x).max() >= 1:
        raise ValueError("check gain before writing PCM")
    wavfile.write(path, RATE, np.rint(32767 * x).astype("<i2"))


def main():
    """Use the same notes and path for both sides of the comparison."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    dest = parser.parse_args().folder
    dest.mkdir(parents=True, exist_ok=False)
    gold, blue = [
        tomllib.loads(Path(__file__).with_name(name + ".toml").read_text())
        for name in ("lantern-waltz", "answer")
    ]
    lead = performance(gold, "song")[0]
    answer = performance(blue, "song")[0]
    plain = performance({k: v for k, v in gold.items() if k not in ("play", "joins")}, "song")[0]
    stop = round(6 * 60 / gold["tempo"] * RATE)
    calls = [x[:stop].copy() for x in (plain, lead)]
    for x in calls:
        x[-441:] *= np.linspace(1, 0, 441)[:, None]
    a, b = match(*calls)
    write(dest / "Lantern-Call-AB.wav", np.vstack((a, np.zeros((RATE // 2, 2)), b)))
    first, second = match(lead, answer, target=-22)
    write(dest / "Porchlight-Waltz.wav", match(first + second * 0.91, target=-17)[0])


if __name__ == "__main__":
    main()
