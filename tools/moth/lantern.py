"""Lantern moth, a speculative flapping-wing study with three listening scales."""

import argparse
import json
import tomllib
from itertools import pairwise
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.interpolate import PchipInterpolator
from scipy.io import wavfile

from clangor_visualis_machina.studio.arrangement import bounded

RATE = 44100
SPAN = 0.086
MASS = 0.0016


def check(data):
    """Validate all knots before allocating the two-times synthesis buffer."""
    if not isinstance(data, dict) or set(data) - {
        "tempo",
        "duration",
        "seed",
        "flight",
        "notes",
        "play",
        "joins",
    }:
        raise ValueError("choose tempo, duration, seed, flight and optional notes, play and joins")
    if not bounded(data.get("tempo"), 40, 220) or not bounded(data.get("duration"), 1, 24):
        raise ValueError("tempo needs 40 to 220 BPM and duration needs 1 to 24 seconds")
    if type(data.get("seed")) is not int or not 0 <= data["seed"] < 2**32:
        raise ValueError("choose a seed from 0 to 4294967295")
    flight = data.get("flight")
    if not isinstance(flight, list) or not 2 <= len(flight) <= 48:
        raise ValueError("flight needs 2 to 48 waypoints")
    prev = -1
    for i, row in enumerate(flight):
        if (
            not isinstance(row, list)
            or len(row) != 6
            or not all(
                bounded(v, lo, hi)
                for v, (lo, hi) in zip(
                    row, [(0, 1), (-6, 6), (0, 4), (0.25, 6), (12, 52), (0, 1)], strict=True
                )
            )
            or row[0] <= prev
        ):
            raise ValueError(
                f"flight[{i}] needs rising fraction, x, height, depth, wing Hz and effort"
            )
        prev = row[0]
    if flight[0][0] != 0 or flight[-1][0] != 1:
        raise ValueError("flight must span fractions 0 to 1")
    # Reject teleportation and extremely fast interpolation before Doppler.
    path = np.array(flight, dtype=float)
    speeds = (
        np.linalg.norm(np.diff(path[:, 1:4], axis=0), axis=1)
        / np.diff(path[:, 0])
        / data["duration"]
    )
    if np.max(speeds) > 10:
        raise ValueError("allow time for flight between positions (10 m/s maximum average)")
    rows = data.get("notes", [])
    if not isinstance(rows, list) or len(rows) > 64:
        raise ValueError("notes needs at most 64 [beat, beats, midi, velocity] rows")
    last = 0
    for i, row in enumerate(rows):
        if (
            not isinstance(row, list)
            or len(row) != 4
            or not all(
                bounded(v, lo, hi)
                for v, (lo, hi) in zip(
                    row, [(max(0, last - 1e-9), 100), (0.08, 32), (32, 84), (0.01, 1)], strict=True
                )
            )
            or (row[0] + row[1]) * 60 / data["tempo"] > data["duration"]
        ):
            raise ValueError(
                f"notes[{i}] needs a non-overlapping beat, beats, MIDI 32-84 and velocity"
            )
        last = row[0] + row[1]

    play = data.get("play", {})
    if not isinstance(play, dict) or set(play) - {"bend", "glow", "pulse"}:
        raise ValueError("play accepts bend, glow and pulse")
    end = data["duration"] * data["tempo"] / 60
    for key, knots in play.items():
        if not isinstance(knots, list) or not 2 <= len(knots) <= 128:
            raise ValueError(f"play.{key} needs 2 to 128 [beat, value] pairs")
        last = -1
        for i, pair in enumerate(knots):
            if (
                not isinstance(pair, list)
                or len(pair) != 2
                or not bounded(pair[0], 0, end)
                or pair[0] - last < 0.001 - 1e-9
                or not bounded(pair[1], 0, 1)
            ):
                raise ValueError(
                    f"play.{key}[{i}] needs rising beats at least 0.001 apart and value 0-1"
                )
            last = pair[0]
    joins = data.get("joins", [])
    if not isinstance(joins, list) or len(joins) > 63:
        raise ValueError("joins needs at most 63 [arrival beat, glide seconds] pairs")
    if (play or joins) and not rows:
        raise ValueError("play and joins need notes")
    touching = {
        r[0]: r[1] * 60 / data["tempo"]
        for left, r in pairwise(rows)
        if abs(left[0] + left[1] - r[0]) <= 1e-9
    }
    for i, pair in enumerate(joins):
        if (
            not isinstance(pair, list)
            or len(pair) != 2
            or not bounded(pair[0], 0, end)
            or pair[0] not in touching
            or not bounded(pair[1], 0.01, min(0.35, touching[pair[0]]))
        ):
            raise ValueError(
                f"joins[{i}] needs a unique touching arrival beat and 0.01-0.35 s inside it"
            )
        del touching[pair[0]]


def gesture(data, key, t):
    """Hold the endpoints outside the written curve. The center is always neutral."""
    knots = np.array(data["play"][key])
    beats = np.clip(t * (data["tempo"] / 60), knots[0, 0], knots[-1, 0])
    return 2 * PchipInterpolator(*knots.T)(beats) - 1


def sing(data, t, rate, wing_phase, source, gate):
    """Join selected notes on a continuous carrier, leaving other attacks and rests intact."""
    joins = dict(data.get("joins", []))
    rows = data["notes"]
    gate[:] = 0
    for i, (beat, beats, midi, vel) in enumerate(rows):
        start = beat * 60 / data["tempo"]
        length = beats * 60 / data["tempo"]
        s = slice(round(start * rate), round((start + length) * rate))
        a = t[s] - start
        if beat in joins:
            u = np.clip(a / joins[beat], 0, 1)
            ease = u * u * (3 - 2 * u)
            prev = rows[i - 1]
            midi = prev[2] + (midi - prev[2]) * ease
            attack = prev[3] + (vel - prev[3]) * ease
        else:
            attack = vel * np.clip(a / 0.014, 0, 1)
        linked = i + 1 < len(rows) and rows[i + 1][0] in joins
        gate[s] = attack if linked else attack * np.clip((length - a) / 0.055, 0, 1)
        if "bend" in data.get("play", {}):
            midi = midi + 2 * gesture(data, "bend", t[s])
        source[s] = 440 * 2 ** ((midi - 69) / 12) * (1 + 0.003 * np.sin(wing_phase[s]))


def glow(p, color):
    """Trade the round fundamental for brighter harmonics at constant summed partial power."""
    second = 1 + 0.76 * color
    third = 0.465 * (1 + 0.95 * color)
    fourth = 0.61 * np.maximum(0, color) ** 2
    norm = np.sqrt((1.7**2 + 1 + 0.465**2) / (1.7**2 + second**2 + third**2 + fourth**2))
    return norm * (
        1.7 * np.sin(p) + second * np.sin(2 * p) + third * np.sin(3 * p) + fourth * np.sin(4 * p)
    )


def performance(data, scale="flight"):
    """Map a single flight into a moving stereo image with a logged readout."""
    check(data)
    if scale not in ("body", "flight", "song"):
        raise ValueError("choose body, flight or song")
    if scale == "song" and not data.get("notes"):
        raise ValueError("song needs notes")
    rate = RATE * 2
    duration = data["duration"]
    t = np.arange(2 * round(duration * RATE)) / rate
    rng = np.random.default_rng(data["seed"])
    knots = np.asarray(data["flight"])
    x, y, z, hz, effort = PchipInterpolator(knots[:, 0] * duration, knots[:, 1:], axis=0)(t).T
    effort = np.clip(effort, 0, 1)
    # The sensor is 80 cm above the floor. The flight path is in meters.
    distance = np.sqrt(x * x + (y - 0.8) ** 2 + z * z)
    wing_phase = np.cumsum(hz) * (2 * np.pi / rate)
    theta = np.sqrt(effort) * (0.36 + 0.74 * effort) * np.sin(wing_phase)
    tip_speed = np.gradient(theta) * (SPAN * 0.5 * rate)
    # Each wingbeat has two peaks in speed squared. Give the
    # downstroke more area than the recovery stroke.
    v2 = tip_speed**2
    force = 0.5 * 1.2 * 0.00145 * v2 * (1 + 0.62 * np.cos(wing_phase))
    source = hz.copy()
    gate = np.ones_like(t)
    if scale == "flight":
        source *= 8
    if scale == "song":
        sing(data, t, rate, wing_phase, source, gate)
    play = data.get("play", {}) if scale == "song" else {}
    p = np.cumsum(source) * (2 * np.pi / rate)
    # Differentiate the periodic force at the chosen readout speed.
    # cos²(p)(1+0.62cos(p)) contains harmonics 1, 2 and 3. Emphasize
    # the first for the tuned version. Keep the real wing-rate turbulence.
    first = 1.7 if scale == "song" else 0.465
    loading = (
        glow(p, gesture(data, "glow", t))
        if "glow" in play
        else first * np.sin(p) + np.sin(2 * p) + 0.465 * np.sin(3 * p)
    )
    level = effort * (hz / 32) ** 3 * ((0.36 + 0.74 * effort) / 1.1) ** 2
    turbulence = (0.012 * effort + v2 / 93) * (0.12 + 0.88 * np.maximum(0, np.cos(wing_phase)) ** 4)
    noise = signal.sosfilt(
        signal.butter(5, [850, 7500], fs=rate, btype="bandpass", output="sos"),
        rng.standard_normal(len(t)),
    )
    air = noise * turbulence * (0.36 if scale != "song" else 0.18)
    # A lightly damped panel rings under wing loading. Detune paired modes.
    thorax = np.zeros_like(t)
    for mode in (629, 641, 1372, 2210):
        b, a = signal.iirpeak(mode, 13, fs=rate)
        thorax += signal.lfilter(b, a, noise * turbulence)
    taps = np.zeros_like(t)
    for i, row in enumerate(knots):
        if row[2] > 0.015 or i == 0 or knots[i - 1, 2] <= 0.015:
            continue
        for offset in (0, 0.029, 0.082):
            n = round((row[0] * duration + offset) * rate)
            u = np.arange(max(0, min(len(t) - n, round(0.13 * rate)))) / rate
            taps[n : n + len(u)] += (
                np.exp(-u * 64) * np.sin(2 * np.pi * (760 + rng.uniform(-90, 90)) * u) * 0.14
            )
    # Deepen or soften the periodic pulse independently of the wing noise.
    depth = 0.045
    if "pulse" in play:
        amount = gesture(data, "pulse", t)
        depth = depth + np.where(amount > 0, 0.15, 0.045) * amount
    pressure = (
        loading * level * (0.25 + depth * np.cos(wing_phase)) * gate
        + (air + thorax * 0.56) * (0.17 + 0.83 * gate)
        + taps
    )
    pressure *= np.clip(t / 0.035, 0, 1) * np.clip((duration - t) / 0.08, 0, 1)
    stereo = []
    for side in [-1, 1]:
        # Delay each ear separately. A common timeline prevents pitch
        # discontinuities at waypoints and supplies the Doppler shift.
        d = np.sqrt((x - side * 0.085) ** 2 + (y - 0.8) ** 2 + z * z)
        heard = np.interp(t, t + d / 343, pressure / np.maximum(0.4, d), left=0)
        heard *= np.sqrt(1 + 0.76 * side * x / distance)
        stereo.append(signal.resample_poly(heard, 1, 2, window=("kaiser", 9)))
    sound = np.column_stack(stereo)
    sound *= np.minimum(np.arange(len(sound))[::-1] / 440, 1)[:, None]
    if not np.isfinite(sound).all():
        raise ValueError("non-finite render")
    peak = float(np.max(abs(sound)))
    gain = min(1, 0.75 / max(peak, 1e-9))
    trace = np.column_stack((t, hz, source, tip_speed, force, distance, effort))[:: rate // 300]
    log = dict(
        scale=scale,
        span_m=SPAN,
        mass_kg=MASS,
        weight_n=MASS * 9.81,
        mean_load_n=float(force.mean()),
        peak_tip_m_s=float(np.max(abs(tip_speed))),
        peak_before_gain=peak,
        gain=gain,
        columns=["seconds", "wing_hz", "readout_hz", "tip_m_s", "force_n", "range_m", "effort"],
        trace=trace.round(6).tolist(),
    )
    return sound * gain, log


def main():
    """Write dry stereo and the source trace to a fresh listening directory."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--scale", choices=["flight", "song", "body"], default="flight")
    args = parser.parse_args()
    with args.score.open("rb") as f:
        data = tomllib.load(f)
    sound, log = performance(data, args.scale)
    args.folder.mkdir(parents=True, exist_ok=False)
    wavfile.write(args.folder / "dry.wav", RATE, sound.astype("<f4"))
    (args.folder / "trace.json").write_text(json.dumps(log) + "\n")


if __name__ == "__main__":
    main()
