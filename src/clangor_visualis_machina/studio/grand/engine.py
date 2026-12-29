"""Vesper and Vincent's shared #109 modal grand and stereo cabinet."""

import ctypes as ct
import subprocess
import tempfile
from functools import cache
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parent
RATE = 48000


@cache
def kernel():
    """Build once per process outside the checkout. No persistent compiler cache."""
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "grand.so"
        subprocess.run(
            [
                "c++",
                "-std=c++17",
                "-O3",
                "-ffp-contract=off",
                "-shared",
                "-fPIC",
                str(ROOT / "grand.cpp"),
                "-o",
                str(out),
            ],
            check=True,
            capture_output=True,
        )
        play = ct.CDLL(str(out)).play
        i = ct.c_int
        a = np.ctypeslib.ndpointer(dtype=np.int32, flags="C_CONTIGUOUS")
        d = np.ctypeslib.ndpointer(dtype=np.float64, flags="C_CONTIGUOUS")
        play.argtypes = [i, i, a, d, i, a, d, d, d, d, d, d]
        play.restype = None
        return play


def perform(params, events, pedal, *, single=0):
    """Run a validated strike list through one resonating board at 48 kHz."""
    keys = np.array(params["keys"], np.int32)
    character = np.random.default_rng(params["seed"]).uniform(-1.0, 1.0, len(keys))
    timing = np.array([e[:3] for e in events], np.int32)
    velocity = np.array([e[3] for e in events], dtype=np.float64)
    settings = np.array([single, params["spread"], params["hardness"], params["bridge"]], float)
    stereo = np.empty((len(pedal), 2))
    energy = np.zeros(len(keys))
    knocks = np.zeros(len(pedal))
    if (
        timing.ndim != 2
        or timing.shape[1] != 3
        or np.any(timing[:, 1] < 0)
        or np.any(timing[:, 1] >= len(keys))
    ):
        raise ValueError("invalid grand-piano key index")
    try:
        play = kernel()
    except (OSError, subprocess.CalledProcessError) as exc:
        raise ValueError(
            "grand-piano requires a working C++17 compiler (c++) and a loadable temporary library"
        ) from exc
    play(
        len(stereo),
        len(keys),
        keys,
        character,
        len(events),
        timing,
        velocity,
        pedal,
        settings,
        stereo,
        energy,
        knocks,
    )
    stereo = cabinet(stereo, knocks, params["seed"])
    # Fixed microphone response is identical for every pedal and hammer comparison.
    filt = signal.butter(2, [36, 9500], btype="bandpass", fs=RATE, output="sos")
    stereo = signal.sosfilt(filt, stereo, axis=0) * params["gain"]
    if not np.isfinite(stereo).all() or not np.isfinite(energy).all():
        raise ValueError("Nonfinite grand-piano modal state")
    return stereo, energy


def cabinet(stereo, knocks, seed):
    """Radiate the moving bridge and the actual force pulse through a shared case."""
    # Closely spaced body modes die quickly. The second channel shares their
    # frequencies but sees a different pattern through the open lid.
    rng = np.random.default_rng(seed)
    t = np.arange(round(RATE * 0.32)) / RATE
    body = np.zeros((len(t), 2))
    for hz in np.geomspace(78, 6100, 112) * rng.uniform(0.954, 1.046, 112):
        fade = np.exp(-(24 + 0.018 * hz) * t)
        weight = (hz / 400) ** 0.44 / (1 + (hz / 2500) ** 1.6)
        mode = np.sin((2 * np.pi * hz) * t) * fade * weight
        pan = rng.uniform(-0.66, 0.66)
        body += np.outer(mode, [1 + pan, 1 - pan]) * rng.choice([-1, 1])
    body /= np.sqrt(np.sum(body**2, axis=0))
    # Bound scratch FFT sizes for full song takes.
    convolve = signal.oaconvolve if len(stereo) > 60 * RATE else signal.fftconvolve
    response = convolve(stereo, body, axes=0)[: len(stereo)]
    action = convolve(knocks[:, None], body, axes=0)[: len(stereo)]
    # Coherent, low-frequency bridge radiation comes through both mics.
    # A broad, short response emphasizes the lower strings as they settle.
    source = stereo.mean(axis=1)
    chest = np.zeros(len(source))
    for hz, q, level in [(89, 1.45, 0.36), (156, 1.1, 0.29), (294, 0.85, 0.11)]:
        b, a = signal.iirpeak(hz, q, fs=RATE)
        chest += level * signal.lfilter(b, a, source)
    mic = 0.59 * stereo + 0.048 * response + 74 * action + 0.53 * chest[:, None]
    # Short stereo paths across the open lid, then diffuse room return.
    direct = mic.copy()
    for sec, level in [(0.0037, 0.105), (0.0063, 0.088), (0.0148, -0.063), (0.0225, 0.069)]:
        delay = round(RATE * sec)
        mic[delay:] += direct[:-delay, ::-1] * level
    time = np.arange(round(1.6 * RATE))[:, None] / RATE
    ir = rng.normal(size=(len(time), 2)) * np.exp(-6.15 * time)
    ir = signal.lfilter([0.52], [1.0, -0.48], ir, axis=0)
    ir[: int(RATE * 0.009)] = 0
    ir /= np.sqrt(np.sum(ir**2, axis=0))
    return mic + 0.318 * convolve(mic, ir, axes=0)[: len(mic)]
