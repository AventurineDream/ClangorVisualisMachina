"""Local single-reed tenor for a two-chair body test. No Studio dependencies."""

import ctypes
import subprocess
import tempfile
from functools import cache
from pathlib import Path

import numpy as np
from player import Load, Step, bounded, inhalation, perform
from scipy import signal


@cache
def reed():
    """Compile the isolated bore and spring loop on first use."""
    with tempfile.TemporaryDirectory(prefix="reed113-") as tmp:
        lib = Path(tmp) / "reed.so"
        subprocess.run(
            [
                "cc",
                "-std=c99",
                "-O3",
                "-fPIC",
                "-shared",
                str(Path(__file__).with_name("reed.c")),
                "-lm",
                "-o",
                str(lib),
            ],
            check=True,
        )
        play = ctypes.CDLL(str(lib)).tenor
    array = np.ctypeslib.ndpointer(dtype=np.float64, flags="C_CONTIGUOUS")
    play.argtypes = [
        ctypes.c_int,
        ctypes.c_double,
        array,
        array,
        ctypes.c_int,
        *([ctypes.c_double] * 5),
        array,
    ]
    play.restype = None
    return play


def ease(t):
    """Smooth pressure changes at the reed."""
    u = np.clip(t, 0, 1)
    return u * u * (3 - 2 * u)


def controls(line):
    """Prepare the cone target and air request without running the reed."""
    rate = line.rate
    if rate != 44100:
        raise ValueError("tenor study uses 44100 Hz")
    hz = np.zeros(line.frames)
    demand = np.zeros(line.frames)
    noise = np.random.default_rng(line.seed).normal(size=line.frames)
    steps = []
    for i, e in enumerate(line.notes):
        if not 44 <= e.midi <= 72:
            raise ValueError("tenor study uses sounding MIDI 44-72")
        steps.append(Step(e.start, e.end, e.gesture))
        gate = slice(e.start, e.end)
        t = np.arange(e.end - e.start) / rate
        pitch = 440 * 2 ** ((e.midi - 69) / 12)
        support = np.full(len(t), (0.22 + 0.78 * e.velocity) * e.breath)
        if e.join:
            w = ease(t / 0.024)
            hz[gate] = hz[e.start - 1] * (pitch / hz[e.start - 1]) ** w
            support = demand[e.start - 1] * (1 - w) + support * w
        else:
            hz[gate] = pitch * 2 ** (-0.019 * np.exp(-t / 0.03))
            support *= ease(t / (0.012 + 0.036 * (1 - e.tongue)))
            noise[gate] *= 1 + (3 + 6 * e.tongue) * np.exp(-t / 0.018)
        if i + 1 == len(line.notes) or not line.notes[i + 1].join:
            release = min(0.38 * len(t) / rate, e.release_ms / 1000)
            support *= ease((len(t) / rate - t) / release)
        demand[gate] = support
    # Idle tube holds its last pitch through rests and the ring-out.
    idx = np.maximum.accumulate(np.where(hz > 0, np.arange(line.frames), 0))
    hz[0] = hz[line.notes[0].start]
    hz = hz[idx]
    return hz, demand, noise, steps


def render(
    line, body, *, pressure_kpa, area_mm2, reed_hz, closure_kpa, report, motion=None, delivered=None
):
    """Resolve a single-reed phrase on the supplied player's respiratory clock."""
    bounded("reed_hz", reed_hz, 1200, 3600)
    bounded("closure_kpa", closure_kpa, 4, 15)
    load = Load(pressure_kpa, area_mm2)
    rate = line.rate
    hz, demand, noise, steps = controls(line)
    air = (
        delivered
        if delivered is not None
        else perform(body, load, rate, demand, steps, fill=line.fill, motion=motion)
    )
    interrupt = source = np.zeros(line.frames)
    if motion is not None:
        # Lower lip bends the guided cone mode and changes the reed operating point.
        jaw, interrupt, source = motion.couple(air)
        hz *= 2 ** ((1.18 * jaw - 55 * interrupt) / 1200)
    report.update(air.summary(body, rate, coughing=bool(motion and motion.events)))
    p = np.clip(air.sample(air.pressure, line.frames) / pressure_kpa, 0, 1) * ease(demand / 0.04)
    face = np.ascontiguousarray(np.vstack((air.areas, air.voice)).T)
    sound = np.empty(2 * line.frames)
    reed()(
        line.frames,
        rate,
        np.vstack((hz, p, noise, interrupt, source)),
        face,
        int(air.frame[1]),
        body.tract_mm,
        body.voice_hz,
        body.lip_mm,
        reed_hz,
        closure_kpa / pressure_kpa,
        sound,
    )
    x = signal.resample_poly(sound, 1, 2)
    x += 0.42 * signal.lfilter(*signal.iirpeak(870, 1.4, fs=rate), x)
    if line.inhale_sound:
        x += inhalation(air, rate, line.frames, line.seed, line.inhale_sound)
    if not np.all(np.isfinite(x)):
        raise ValueError("non-finite reed response")
    return x
