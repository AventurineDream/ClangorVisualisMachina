"""Vesper with Vincent · CVM #109. Offline modal piano, 48 kHz stereo."""

import ctypes as ct
import itertools
import math
import subprocess
import tempfile
import tomllib
from functools import cache
from pathlib import Path

import numpy as np
from scipy import signal

ROOT = Path(__file__).resolve().parent
RATE = 48000


def read(path):
    """Read one UTF-8 score or instrument."""
    return tomllib.loads(Path(path).read_text(encoding="utf-8"))


def number(x, name, lo, hi):
    """Validate a finite real number without accepting booleans."""
    if type(x) not in (float, int) or not math.isfinite(x) or not lo <= x <= hi:
        raise ValueError(f"{name}: expected {lo} through {hi}")
    return float(x)


def prepare(params, score):
    """Validate score coordinates and compile independent key and pedal timelines."""
    keys = params.get("keys")
    if (
        not isinstance(keys, list)
        or not 1 <= len(keys) <= 24
        or any(type(k) is not int or not 33 <= k <= 88 for k in keys)
        or len(set(keys)) != len(keys)
    ):
        raise ValueError("keys: need 1 to 24 unique MIDI integers from 33 to 88")
    if type(params.get("seed")) is not int or params["seed"] < 0:
        raise ValueError("seed: non-negative integer required")
    for name, lo, hi in [
        ("spread", 0, 2),
        ("hardness", 0.5, 1.65),
        ("bridge", 0, 1),
        ("gain", 0.01, 2),
    ]:
        number(params.get(name), name, lo, hi)
    notes = score.get("notes")
    if not isinstance(notes, list) or not 1 <= len(notes) <= 256:
        raise ValueError("notes: need 1 to 256 strikes")
    events = []
    for j, note in enumerate(notes):
        where = f"notes[{j}]"
        if not isinstance(note, dict):
            raise ValueError(where + ": expected a table")
        midi = note.get("midi")
        if type(midi) is not int or midi not in keys:
            raise ValueError(where + ".midi: key is not strung")
        at = round(RATE * number(note.get("time"), where + ".time", 0, 60))
        dur = round(RATE * number(note.get("duration"), where + ".duration", 1 / RATE, 60))
        vel = number(note.get("velocity"), where + ".velocity", 0, 1)
        if not vel:
            raise ValueError(where + ".velocity: zero is not a strike")
        events.append((at, keys.index(midi), at + dur, vel))
    events.sort()
    for a, b in itertools.pairwise(events):
        if a[:2] == b[:2]:
            raise ValueError("notes: simultaneous re-strike on the same key")
    points = score.get("pedal", [])
    if not isinstance(points, list):
        raise ValueError("pedal: expected a list")
    curve = []
    for j, point in enumerate(points):
        where = f"pedal[{j}]"
        if not isinstance(point, list) or len(point) != 2:
            raise ValueError(where + ": expected [time, lift]")
        at = round(RATE * number(point[0], where + "[0]", 0, 80))
        lift = number(point[1], where + "[1]", 0, 1)
        if curve and at <= curve[-1][0]:
            raise ValueError(where + "[0]: time must advance by at least a sample")
        curve.append((at, lift))
    release = max(e[2] for e in events)
    tail = number(score.get("tail", 3), "tail", 0.1, 20)
    frames = release + round(tail * RATE)
    if curve and curve[-1][0] >= frames:
        raise ValueError(f"pedal[{len(curve) - 1}]: beyond tail")
    if curve:
        times, lifts = zip(*curve, strict=True)
        pedal = np.interp(np.arange(frames), times, lifts, left=0)
    else:
        pedal = np.zeros(frames)
    return events, pedal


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
        )
        play = ct.CDLL(str(out)).play
        i = ct.c_int
        a = np.ctypeslib.ndpointer(dtype=np.int32, flags="C_CONTIGUOUS")
        d = np.ctypeslib.ndpointer(dtype=np.float64, flags="C_CONTIGUOUS")
        play.argtypes = [i, i, a, d, i, a, d, d, d, d, d, d]
        play.restype = None
        return play


def render(params, score, *, single=0):
    """Return unnormalized stereo pressure and final per-key modal energy proxies."""
    events, pedal = prepare(params, score)
    if single and single not in params["keys"]:
        raise ValueError("single: key is not strung")
    keys = np.array(params["keys"], np.int32)
    character = np.random.default_rng(params["seed"]).uniform(-1.0, 1.0, len(keys))
    timing = np.array([e[:3] for e in events], np.int32)
    velocity = np.array([e[3] for e in events])
    settings = np.array([single, params["spread"], params["hardness"], params["bridge"]], float)
    stereo = np.empty((len(pedal), 2))
    energy = np.zeros(len(keys))
    knocks = np.zeros(len(pedal))
    kernel()(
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
        raise ArithmeticError("Nonfinite modal state")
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
    response = signal.fftconvolve(stereo, body, axes=0)[: len(stereo)]
    action = signal.fftconvolve(knocks[:, None], body, axes=0)[: len(stereo)]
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
    return mic + 0.318 * signal.fftconvolve(mic, ir, axes=0)[: len(mic)]
