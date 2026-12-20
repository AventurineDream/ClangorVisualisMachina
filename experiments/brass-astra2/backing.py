"""A small, independent electric piano, plucked bass and brushed drum bed for Lantern."""

import tomllib

import numpy as np
from scipy import signal
from trumpet import RATE, ROOT, ease


def rhythm(score):
    """Lay out the four bars once, keeping trumpet events and RNG separate."""
    with (ROOT / "backing.toml").open("rb") as src:
        parts = tomllib.load(src)
    rng = np.random.default_rng([score.seed, 98])
    track = np.zeros(score.frames)
    beat = 60 / score.tempo

    def put(at, samples):
        i = round(at * beat * RATE)
        if i < len(track):
            track[i : i + len(samples)] += samples[: len(track) - i]

    def note(at, midi, seconds, level, keys):
        t = np.arange(round((seconds + 0.22) * RATE)) / RATE
        freq = 440 * 2 ** ((midi - 69) / 12)
        phase = 2 * np.pi * freq * t
        gate = ease(t / 0.006) * ease((seconds + 0.22 - t) / 0.22)
        if keys:
            tine = 0.42 * np.sin(3.005 * phase) * np.exp(-10 * t)
            tone = (
                np.sin(phase + tine)
                + 0.18 * np.sin(2.003 * phase)
                + 0.07 * np.sin(5.02 * phase) * np.exp(-7 * t)
            )
            tone *= np.exp(-2.1 * t)
        else:
            tone = (
                np.sin(phase + 0.33 * (1 - np.exp(-32 * t)))
                + 0.46 * np.sin(2 * phase) * np.exp(-2 * t)
                + 0.24 * np.sin(3 * phase) * np.exp(-7 * t)
            ) * np.exp(-3.7 * t)
        put(at, level * tone * gate)

    for bar, (chord, bass) in enumerate(zip(parts["chords"], parts["bass"], strict=True)):
        start = 4 * bar
        for at, level, length in [(0, 0.027, 0.76), (1.66, 0.018, 0.32), (2.9, 0.023, 0.45)]:
            if bar == 3 and at > 1:
                continue
            for i, midi in enumerate(chord):
                note(start + at + 0.008 * i, midi, length, level, True)
        for i, midi in enumerate(bass):
            if bar == 3 and i == 3:
                continue
            note(start + i, midi, 0.30 if i % 2 else 0.46, 0.106 if i % 2 == 0 else 0.077, False)
        t = np.arange(round(0.45 * RATE)) / RATE
        for i in range(4):
            if bar == 3 and i >= 2:
                break
            for offset in [0, 0.57]:
                air = signal.sosfilt(
                    signal.butter(2, [5200, 13100], fs=RATE, btype="bandpass", output="sos"),
                    rng.normal(size=len(t)),
                )
                put(
                    start + i + offset,
                    air * (0.031 if offset else 0.043) * np.exp(-24 * t) * ease(t / 0.003),
                )
            if i % 2:
                brush = signal.sosfilt(
                    signal.butter(2, [800, 7500], fs=RATE, btype="bandpass", output="sos"),
                    rng.normal(size=len(t)),
                )
                put(
                    start + i + 0.025,
                    (0.057 * brush + 0.024 * np.sin(2 * np.pi * 187 * t))
                    * np.exp(-13 * t)
                    * ease(t / 0.012),
                )
            else:
                put(
                    start + i,
                    0.092
                    * np.sin(2 * np.pi * (52 * t + 1.8 * (1 - np.exp(-36 * t))))
                    * np.exp(-14 * t)
                    * ease(t / 0.003),
                )
    return track
