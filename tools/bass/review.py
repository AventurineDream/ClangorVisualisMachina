"""Rebuild the three #94 comparisons and audit the exported float WAVs."""

import argparse
import json
from pathlib import Path

import numpy as np
from bass import CARD, phrase, read, render
from play import RATE, compare, match
from scipy import signal
from scipy.io import wavfile


def samples(folder, name):
    """Load an exported mono master at the review rate."""
    rate, x = wavfile.read(folder / f"{name}.wav")
    if rate != RATE or x.ndim != 1:
        raise ValueError(f"unexpected format in {name}")
    return x.astype(float)


def band(x, lo, hi, start, end):
    """Measure dry RMS in dBFS with a third-order Butterworth bandpass."""
    sos = signal.butter(3, [lo, hi], fs=RATE, btype="bandpass", output="sos")
    y = signal.sosfilt(sos, x)[round(start * RATE) : round(end * RATE)]
    return round(float(20 * np.log10(np.std(y))), 3)


def audit(folder):
    """Verify exported gates and the common drum stem to float32 rounding."""
    reports = json.loads((folder / "events.json").read_text())

    def gates(name):
        return [
            (n["voice"], n["midi"], n["start_frame"], n["stop_frame"])
            for n in reports[name]["notes"]
        ]

    residual = 0
    for name in reports:
        if gates(name) != gates("solo"):
            raise ValueError(f"{name} gate mismatch")
        mix = "mix" if name == "solo" else name + "-mix"
        for suffix in ("", "-dry"):
            difference = samples(folder, mix + suffix) - samples(folder, name + suffix)
            residual = max(
                residual, float(np.max(abs(difference - samples(folder, "drums" + suffix))))
            )
    if residual > 1e-7:
        raise ValueError(f"drum residual {residual}")
    return reports["solo"]["notes"], residual


def hands(folder, events):
    """Make alternating, individually matched A/Bs in addition to whole-score matches."""
    clips = []
    results = []
    for name in ("fingerstyle", "pick"):
        old = phrase(**read(CARD.with_name(folder.name + ".toml")), style=name, response="original")
        baseline = render(old, RATE)
        x = samples(folder, name + "-dry")
        for i, n in enumerate(events):
            start = n["start_frame"]
            span = slice(start, start + round(0.90 * RATE))
            raw = x[span]
            y, level = match(raw, -28)
            low = band(raw, 30, 145, 0.10, 0.40)
            results.append(
                dict(
                    play=name,
                    string=n["voice"],
                    fret=n["fret"],
                    velocity=n["velocity"],
                    matched=level,
                    low_dbfs=low,
                    low_change_db=round(low - band(baseline[span], 30, 145, 0.10, 0.40), 3),
                    attack_dbfs=band(raw, 500, 3000, 0, 0.04),
                )
            )
            clips.append((i, name, y))
    wavfile.write(
        folder / "pairs.wav", RATE, np.concatenate([y for _, _, y in sorted(clips)]).astype("<f4")
    )
    return results


def impacts(folder, events):
    """Isolate the new component, check decay nulls and retain the pitch estimate."""
    x = samples(folder, "solo-dry")
    delta = x - samples(folder, "impact-off-dry")
    result = []
    for n in events:
        start = n["start_frame"]
        end = start + round(0.045 * RATE)
        diff = delta[start:end].copy()
        delta[start:end] = 0
        if n["play"] == "ghost":
            if diff.any():
                raise ValueError("ghost changed")
            continue
        y = x[start + round(0.08 * RATE) : start + round(0.48 * RATE)]
        f, power = signal.periodogram(y, RATE, window="hann", nfft=RATE * 8)
        hz = 440 * 2 ** ((n["midi"] - 69) / 12)
        region = (f > hz * 0.8) & (f < hz * 1.2)
        peak = f[region][power[region].argmax()]
        result.append(
            dict(
                play=n["play"],
                velocity=n["velocity"],
                hz=float(peak),
                impact_rms_dbfs=round(float(20 * np.log10(np.std(diff))), 3),
            )
        )
    if delta.any():
        raise ValueError("impact escaped its window")
    return result


def main():
    """Replay editable scores from this directory into a fresh external directory."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    out = parser.parse_args().output
    if out.resolve().is_relative_to(CARD.parents[2]):
        parser.error("choose a path outside this worktree")
    out.mkdir(parents=True, exist_ok=False)
    for name in ("hands-fixed", "hands-default", "impacts"):
        folder = out / name
        folder.mkdir()
        styles = ["impact-off"] if name == "impacts" else ["fingerstyle", "pick"]
        compare(folder, None, read(CARD.with_name(name + ".toml")), styles)
        events, residual = audit(folder)
        results = (impacts if name == "impacts" else hands)(folder, events)
        info = dict(max_drum_residual=residual, notes=results)
        (folder / "audit.json").write_text(json.dumps(info, indent=2) + "\n")


if __name__ == "__main__":
    main()
