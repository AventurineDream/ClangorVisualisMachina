"""Render At the Weir, five violin comparisons and a chamber answer."""

import argparse
from pathlib import Path

import numpy as np
from listening import match
from scipy import signal
from scipy.io import wavfile

from clangor_visualis_machina.studio.strings.performance import load_take

HERE = Path(__file__).parent
RATE = 32000
DESKS = ("SoloPizz", "SixPizz", "SoloBow", "SixBow", "Split")
# Relative levels and stereo positions of the six chamber parts.
PARTS = {
    "First": (1, -0.39),
    "Second": (0.63, -0.16),
    "Viola": (0.71, 0.24),
    "Cello": (0.95, 0.37),
    "Bass": (0.47, 0.08),
    "BassBow": (0.64, 0.03),
    "Harp": (0.9, -0.24),
}


def stem(name):
    """Play either the shared six-note line or one part of the chamber score."""
    if name in DESKS:
        score = "motif" if name in ("SoloPizz", "SixPizz") else "cantabile"
        rig = "desks"
    else:
        score, rig = "weir", "chamber"
    return load_take(HERE / f"{score}.toml", name, rig=HERE / f"{rig}.toml").render(RATE)


def hall(stereo, send):
    """Soften the bridge and give every seat the same early reflections and decay."""
    low = signal.sosfilt(signal.butter(2, 1700, fs=RATE, output="sos"), stereo, axis=0)
    dry = 0.53 * stereo + 0.47 * low
    time = np.arange(3 * RATE)[:, None] / RATE
    room = np.random.default_rng(19).normal(size=(len(time), 2)) * np.exp(-3.15 * time)
    room *= np.clip((time - 0.019) / 0.026, 0, 1)
    room = signal.sosfilt(
        signal.butter(2, [135, 5650], fs=RATE, btype="bandpass", output="sos"), room, axis=0
    )
    room /= np.linalg.norm(room, axis=0)
    room[round(0.023 * RATE), 0] += 0.29
    room[round(0.034 * RATE), 1] += 0.26
    wet = signal.fftconvolve(dry * 0.72 + dry[:, ::-1] * 0.28, room, axes=0)[: len(dry)]
    return dry + send * wet


def mix(render=stem):
    """Compare at matched levels, then let the orchestra open out."""
    comparisons = match([hall(render(name), 0.24) for name in DESKS], RATE, target=-20, ceiling=-2)
    parts = match([render(name) for name in PARTS], RATE)
    end = sum(
        (audio[:, None] if audio.ndim == 1 else audio) * level * np.sqrt([1 - pan, 1 + pan])
        for audio, (level, pan) in zip(parts, PARTS.values(), strict=True)
    )
    last = match([hall(end, 0.36)], RATE, target=-17, ceiling=-2)[0]
    for clip in [*comparisons, last]:
        clip[-RATE // 10 :] *= np.linspace(1, 0, RATE // 10)[:, None]
    return np.concatenate([*comparisons, last])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.output.open("xb") as stream:
        wavfile.write(stream, RATE, np.rint(mix() * 32767).astype("<i2"))
