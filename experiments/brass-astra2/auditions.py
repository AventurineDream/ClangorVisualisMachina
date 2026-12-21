"""Two independent trumpet comparisons for the third #113 listening checkpoint."""

import argparse
import time
import tomllib
from dataclasses import replace
from pathlib import Path

import numpy as np
from backing import rhythm
from compare import trace
from play import db, inspect, match, prepare, save
from trumpet import RATE, ROOT, check, ease, load, render, solver

BASE = "4d59a640c7d25d01ef9556502227c25f1a198782"


def adjust(score, **changes):
    """Override one aspect across a score, keeping all event boundaries and RNG state."""
    return replace(score, notes=tuple(replace(n, **changes) for n in score.notes))


def cases(bell_round, attack_focus, flat_breath, strong_velocity):
    """Share one Lantern reference and never combine the two treatments."""
    for name, value in (
        ("bell_round", bell_round),
        ("attack_focus", attack_focus),
        ("flat_breath", flat_breath),
    ):
        check(name, value, 0, 1)
    check("strong_velocity", strong_velocity, 0.05, 1)
    hold = load(ROOT / "hold.toml")
    if len(hold.notes) != 1:
        raise ValueError("use a single note in hold.toml")
    for level, score in (("quiet", hold), ("strong", adjust(hold, velocity=strong_velocity))):
        for shape, s in (("flat", adjust(score, breath=((0, flat_breath),))), ("moving", score)):
            yield f"{level}-{shape}", s, {"round": adjust(s, bell_round=bell_round)}
    attacks = load(ROOT / "attacks.toml")
    yield "attacks", attacks, {"focus": adjust(attacks, attack_focus=attack_focus)}
    phrase = load(ROOT / "lantern.toml")
    yield (
        "lantern",
        phrase,
        {
            "round": adjust(phrase, bell_round=bell_round),
            "focus": adjust(phrase, attack_focus=attack_focus),
        },
    )


def measures(score, x):
    """Compare the first 60 ms with the body, and upper-band energy with total energy."""
    result = inspect(score, x)
    for note, row in zip(score.notes, result["notes"], strict=True):
        y = x[note.start : note.end]
        if not note.join and len(y) >= round(0.53 * RATE):
            front = y[: round(0.06 * RATE)]
            body = y[round(0.17 * RATE) : round(0.53 * RATE)]
            row["body_dbfs"] = db(np.sqrt(np.mean(body**2)))
            row["front_minus_body_db"] = round(db(np.sqrt(np.mean(front**2))) - row["body_dbfs"], 3)
        if note.midi >= 74 and len(y) >= round(0.36 * RATE):
            # Work on the settled part only. The full take is still used for LUFS.
            margin = round(0.12 * RATE)
            body = y[margin:-margin]
            power = abs(np.fft.rfft(body * np.hanning(len(body)))) ** 2
            hz = np.fft.rfftfreq(len(body), 1 / RATE)
            band = power[(hz >= 2500) & (hz < 6000)].sum()
            row["band_fraction_db"] = db(np.sqrt(band / max(power.sum(), 1e-20)))
            row["trace"] = trace(x, note)
    return result


def auditions(out):
    """Write raw and constant-gain WAVs, including the actual backing for each test."""
    out = prepare(out)
    with (ROOT / "auditions.toml").open("rb") as f:
        settings = tomllib.load(f)
    fixtures = list(cases(**settings))
    bed = rhythm(fixtures[-1][1])
    if not np.array_equal(bed, rhythm(load(ROOT / "lantern.toml"))):
        raise RuntimeError("backing recall failed")
    solver()
    takes = {}
    for name, original, alternatives in fixtures:
        if original.frames > len(bed):
            raise ValueError(f"shorten {name} to fit the Lantern backing")
        track = bed[: original.frames].copy()
        stem = "backing"
        if name != "lantern":
            stem = "attacks-backing" if name == "attacks" else "hold-backing"
            track *= ease((original.notes[-1].end - np.arange(original.frames)) / (0.18 * RATE))
        if stem not in takes:
            takes[stem] = dict(raw=save(out / "raw", stem, track))
        for side, score in {"base": original, **alternatives}.items():
            label = f"{name}-{side}"
            start = time.perf_counter()
            x = render(score)
            elapsed = time.perf_counter() - start
            if not np.array_equal(x, render(score)):
                raise RuntimeError(f"{label} recall failed")
            takes[label] = dict(
                seed=score.seed,
                seconds=round(len(x) / RATE, 4),
                render_seconds=round(elapsed, 5),
                identical=True,
                **measures(score, x),
                raw=save(out / "raw", label, x),
            )
            takes[label + "-mix"] = dict(
                stem=stem, raw=save(out / "raw", label + "-mix", x + track)
            )
    return match(out, dict(sample_rate=RATE, baseline=BASE, settings=settings, takes=takes))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    auditions(parser.parse_args().output)
