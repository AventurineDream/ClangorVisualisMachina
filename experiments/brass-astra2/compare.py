"""Reproduce the private breath comparison against fbfb7948 for draft #114."""

import argparse
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
from backing import rhythm
from play import inspect, match, pitch, prepare, save
from trumpet import RATE, ROOT, ease, load, render, solver


def baseline(score):
    """Disable only the new radiation term, preserving every event and RNG draw."""
    return replace(score, notes=tuple(replace(n, breath_edge=0) for n in score.notes))


def trace(x, note):
    """Measure settled pitch and the ratio of partials 3-9 to 1-2 over a hold."""
    hz = 440 * 2 ** ((note.midi - 69) / 12)
    result = []
    half = round(RATE * 0.08)
    for fraction in (0.15, 0.32, 0.49, 0.66, 0.87):
        center = note.start + round(fraction * (note.end - note.start))
        if center - half < note.start or center + half > note.end:
            continue
        chunk = x[center - half : center + half]
        power = abs(np.fft.rfft(chunk * np.hanning(len(chunk)), n=RATE)) ** 2
        bins = [round(hz * i) for i in range(1, 10)]
        partials = [power[k - 45 : k + 46].sum() for k in bins]
        ratio = 10 * np.log10(max(sum(partials[2:]), 1e-20) / max(sum(partials[:2]), 1e-20))
        result.append(
            dict(fraction=fraction, cents=pitch(chunk, note.midi), upper_db=round(float(ratio), 2))
        )
    return result


def compare(out):
    """Restart both holds and use the same backing samples on both sides of each pair."""
    out = prepare(out)
    solver()
    hold = load(ROOT / "hold.toml")
    phrase = load(ROOT / "lantern.toml")
    if len(hold.notes) != 1 or hold.frames > phrase.frames:
        raise ValueError("use a single hold no longer than Lantern")
    strong = replace(hold, notes=(replace(hold.notes[0], velocity=0.90),))
    bed = rhythm(phrase)
    if not np.array_equal(bed, rhythm(load(ROOT / "lantern.toml"))):
        raise RuntimeError("backing recall failed")
    short = bed[: hold.frames].copy()
    # Fade out the cut backing, leaving the trumpet's release clear.
    short *= ease((hold.notes[0].end - np.arange(hold.frames)) / (0.18 * RATE))
    takes = {}
    for label, track in (("backing", bed), ("hold-backing", short)):
        takes[label] = dict(raw=save(out / "raw", label, track))
    for label, score, track in (
        ("soft", hold, short),
        ("strong", strong, short),
        ("lantern", phrase, bed),
    ):
        for side, take in (("A", baseline(score)), ("B", score)):
            name = f"{label}-{side}"
            start = time.perf_counter()
            x = render(take)
            cost = time.perf_counter() - start
            if not np.array_equal(x, render(take)):
                raise RuntimeError(f"{name} recall failed")
            top = max(take.notes, key=lambda e: e.midi)
            takes[name] = dict(
                seed=take.seed,
                seconds=round(len(x) / RATE, 4),
                render_seconds=round(cost, 5),
                identical=True,
                **inspect(take, x),
                highest_note_trace=trace(x, top),
                raw=save(out / "raw", name, x),
            )
            takes[name + "-mix"] = dict(raw=save(out / "raw", name + "-mix", x + track))
    return match(
        out,
        dict(sample_rate=RATE, baseline="fbfb794819a04153756b405dafc8186818765d22", takes=takes),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    compare(parser.parse_args().output)
