"""Render Serein with three independent players and a small shared room."""

import argparse
from pathlib import Path

import numpy as np
from listening import match
from scipy import signal
from scipy.io import wavfile

from clangor_visualis_machina.studio.strings.performance import load_take

HERE = Path(__file__).parent
RATE = 44100


def ensemble():
    """Pan the three matched stems and use a seeded, decaying stereo response."""
    players = ("Wood", "Arco", "Steel")
    dry = [
        load_take(HERE / "serein.toml", member, rig=HERE / "players.toml").render(RATE)
        for member in players
    ]
    stereo = sum(
        part[:, None] * gains
        for part, gains in zip(
            match(dry, RATE),
            (np.array([0.97, 0.56]), np.array([0.6, 0.66]), np.array([0.28, 0.58])),
            strict=True,
        )
    )
    t = np.arange(RATE * 2) / RATE
    room = np.random.default_rng(73).normal(size=(len(t), 2)) * np.exp(-4.6 * t[:, None])
    room[:920] = 0
    room = signal.sosfilt(
        signal.butter(2, [180, 6000], fs=RATE, btype="bandpass", output="sos"), room, axis=0
    )
    room /= np.linalg.norm(room, axis=0)
    wet = signal.fftconvolve(stereo, room, axes=0)[: len(stereo)]
    return match([stereo + 0.24 * wet], RATE, target=-19, ceiling=-2)[0]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with args.output.open("xb") as stream:
        wavfile.write(stream, RATE, np.rint(ensemble() * 32767).astype("<i2"))
