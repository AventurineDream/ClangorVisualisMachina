"""Render Blackthorn in two sizes, with a common register check and a small band."""

import argparse
from dataclasses import replace
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from clangor_visualis_machina.studio.mix import _measure, mix
from clangor_visualis_machina.studio.score import PerformanceScore

HERE = Path(__file__).resolve().parent
RATE = 44100


def voices(score, model, shift):
    """Move a whole part, including the first key and every connected step."""
    rows = []
    for n in score.notes:
        line = n.line
        if line and line.steps:
            line = replace(line, steps=tuple((at, k + shift) for at, k in line.steps))
        rows.append(
            replace(n, midi=n.midi + shift, synth=(n.synth or {}) | dict(model=model), line=line)
        )
    return replace(score, notes=tuple(rows))


def print_take(path, *parts):
    """Choose one common loudness target with headroom, one gain per performance."""
    meters = [
        _measure(x.astype("<f4").tobytes(), ["-f", "f32le", "-ar", str(RATE), "-ac", "2"])
        for x in parts
    ]
    goal = min(-18, *(m.lufs - 2 - m.true_peak for m in meters))
    pieces = []
    for x, m in zip(parts, meters, strict=True):
        print(path.name, m, flush=True)
        pieces.append(x * 10 ** ((goal - m.lufs) / 20))
    out = np.vstack(pieces)
    if not np.isfinite(out).all() or np.max(abs(out)) >= 1:
        raise ValueError(f"check {path} for overload")
    wavfile.write(path, RATE, np.rint(out * 32767).astype("<i2"))


def main():
    """Leave the editable source dry and put all review audio outside the worktree."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    dest = parser.parse_args().folder
    dest.mkdir(parents=True, exist_ok=False)
    call = PerformanceScore.load(HERE.parents[1] / "docs/examples/blackthorn.toml")
    print_take(dest / "Blackthorn.wav", mix(call)[0], mix(voices(call, "bass", -12))[0])
    same = PerformanceScore.load(HERE / "common.toml")
    print_take(dest / "Same-Keys.wav", mix(same)[0], mix(voices(same, "bass", 0))[0])
    band = PerformanceScore.load(HERE / "crossing.toml")
    print_take(dest / "Last-Tram.wav", mix(band)[0])


if __name__ == "__main__":
    main()
