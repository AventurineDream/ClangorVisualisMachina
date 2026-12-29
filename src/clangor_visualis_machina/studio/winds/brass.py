"""Studio adapter to the #113 oversampled lip and travelling-wave solver."""

import ctypes
import subprocess
import tempfile
from functools import cache
from pathlib import Path

import numpy as np
from scipy import signal

from ..drums import RATE
from ..performance import pitch_path, values
from ..wavetable import _stage
from .habits import ease

ROOT = Path(__file__).parent
# Open fundamental, lip response scale, mouthpiece bias, radiation bands, trim.
PROFILES = {
    "trumpet": (46, 1.0, 0.0, (1100, 2010, 3240), 1.18),
    "trombone": (34, 0.80, -0.05, (680, 1260, 2150), 1.55),
    "tuba": (22, 0.61, -0.11, (310, 590, 985), 2.12),
}


@cache
def solver():
    """Build the private C99 sample loop once in a temporary directory."""
    with tempfile.TemporaryDirectory(prefix="trumpet113-") as tmp:
        lib = Path(tmp) / "lip.so"
        subprocess.run(
            [
                "cc",
                "-O3",
                "-std=c99",
                "-shared",
                "-fPIC",
                str(ROOT / "lip.c"),
                "-lm",
                "-o",
                str(lib),
            ],
            check=True,
        )
        play = ctypes.CDLL(str(lib)).trumpet
    array = np.ctypeslib.ndpointer(dtype=np.float64, flags="C_CONTIGUOUS")
    play.argtypes = [
        ctypes.c_int,
        ctypes.c_double,
        array,
        array,
        array,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_double,
        ctypes.c_double,
        ctypes.c_double,
    ]
    play.restype = None
    return play


def lips(note, feed):
    """Select the nearest reachable partial, with continuous slide on trombone."""
    root, response, aperture, peaks, gain = PROFILES[note.instrument]
    count = round((note.gate + 0.32) * RATE)
    t = np.arange(count) / RATE
    patch = note.synth or {}
    play = dict(values(note, t))

    def lane(k, default):
        return play.get(k, patch.get(k, default))

    key = (
        pitch_path(note.line, t)
        if note.line and note.line.steps
        else np.full(count, note.sounding_midi, dtype=float)
    )
    if note.glide_from is not None and note.glide_seconds:
        key += (note.glide_from - note.sounding_midi) * ease(1 - t / note.glide_seconds)
    pitch = 440 * np.exp2((key - 69) / 12)
    fundamental = 440 * 2 ** ((root - 69) / 12)
    # Closed tubing can only lengthen the open instrument. Keep one slot
    # through each slide, and insert valve increments on the other two voices.
    partial = np.maximum(2, np.ceil(pitch / fundamental - 1e-8))
    tube = partial / pitch
    if note.instrument != "trombone":
        valve_steps = np.clip(np.rint(12 * np.log2(tube * fundamental)), 0, 6)
        tube = np.exp2(valve_steps / 12) / fundamental
    lag = signal.lfilter([0.006], [1, -0.994], tube, zi=[0.994 * tube[0]])[0]
    lip = lane("embouchure", 0.50)
    lanes = np.zeros((10, count))
    cents = feed.jaw[:count] + 66 * (lip - 0.5) + 400 * (lane("bend", 0.5) - 0.5)
    lanes[0] = pitch * np.exp2(cents / 1200)
    lanes[1] = RATE * lag
    lanes[2] = feed.pressure[:count]
    lanes[3] = np.clip(lip + aperture, 0, 1)
    rng = np.random.default_rng(feed.seed)
    lanes[4] = (
        rng.standard_normal(count)
        * (0.42 + 1.8 * lane("air", 0.32))
        * (1 + 9 * lane("tongue", 0.5) * np.exp(-t / 0.02))
    )
    lanes[5] = (0.16 + 0.42 * lanes[2]) * (response**2)
    lanes[6] = ease((t - note.gate + 0.04) / 0.04)
    lanes[7] = 0.4 * lanes[6]
    out = np.zeros(2 * count)
    solver()(count, RATE, lanes, out, np.empty((0, 7)), 0, 1, 0, response, 0)
    y = signal.resample_poly(out, 1, 2)
    radiated = y.copy()
    for hz, amount in zip(peaks, (0.42, 1.15, 0.85), strict=True):
        radiated += amount * signal.lfilter(*signal.iirpeak(hz, 1.6, fs=RATE), y)
    radiated *= gain * np.clip((365 / lanes[0]) ** 0.68, 0.52, 2.8)
    radiated[0] = radiated[-1] = 0
    return _stage(note, radiated, RATE)
