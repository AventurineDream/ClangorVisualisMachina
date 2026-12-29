"""Render and recheck a repeatable local listening set outside the repository."""

from __future__ import annotations

import argparse
import hashlib
import json
import resource
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
from time import process_time

import numpy as np
from listening import main as listening_main
from listening import match, measure
from scipy.io import wavfile

from clangor_visualis_machina.studio.score import Note, PerformanceScore
from clangor_visualis_machina.studio.strings import (
    Contact,
    acoustic,
    bowed,
    electric,
    load_setup,
    pickups,
)
from clangor_visualis_machina.studio.strings.performance import Gesture, Take, load_take, preset

HERE = Path(__file__).parent


def _using(take, instrument, selection=None):
    if selection is None:
        selection = (pickups.PRESETS[instrument.pickup],) if instrument.pickup else ()
    return replace(
        take,
        setup=instrument.setup,
        body=instrument.body,
        contact=instrument.contact,
        pickups=selection,
    )


def _range(take):
    notes = []
    gestures = []
    time = 0.08
    for i, (technique, duration, velocity) in enumerate(
        (
            ("pizzicato", 0.48, 0.74),
            ("normal", 0.75, 0.25),
            ("spiccato", 0.21, 0.83),
            ("tremolo", 0.74, 0.88),
            ("harmonic", 0.72, 0.81),
            ("slap", 0.55, 0.97),
        )
    ):
        string = take.setup.strings[(0, 1, 2, 3, 1, 0)[i]]
        pluck = technique in ("pizzicato", "slap", "harmonic")
        notes.append(
            Note(
                take.member,
                "violin",
                time,
                duration,
                midi=string.tuning_midi,
                voice=string.name,
                velocity=velocity,
                articulation="harmonic" if technique == "harmonic" else "normal",
            )
        )
        gestures.append(Gesture(Contact(pick="finger") if pluck else None, technique))
        time += duration
    return replace(
        take,
        score=PerformanceScore("Across", time + 2, tuple(notes), seed=830),
        gestures=tuple(gestures),
    )


def studies():
    """Keep exactly the same gesture within each comparison family."""
    score = PerformanceScore.load(HERE / "afterlight.toml")
    setup = load_setup(HERE / "setup.toml", "Study")
    for kind in ("pluck", "bow"):
        for label, point in (("bridge", 0.085), ("fingerboard", 0.31)):
            c = Contact(kind, point, 7 if kind == "bow" else 1.8, 62 if kind == "bow" else 0.38)
            yield (
                "afterlight",
                kind + "-" + label,
                Take(
                    score,
                    "Study",
                    setup,
                    preset("cello").body,
                    c,
                    (),
                    (Gesture(),) * len(score.notes),
                ),
            )
    phrase = load_take(HERE / "undertone.toml")
    for name in bowed.PRESETS:
        take = _using(phrase, preset(name))
        if name == "violin":
            # The original shared phrase starts below the G string.
            upper = tuple(
                replace(
                    n,
                    midi=n.midi + 12,
                    glide_from=None if n.glide_from is None else n.glide_from + 12,
                )
                for n in take.score.notes
            )
            take = replace(take, score=replace(take.score, notes=upper))
        yield "arco", name, take
        yield "range", name, _range(take)
    hinge = load_take(HERE / "hinge.toml")
    tide = load_take(HERE / "tide.toml")
    for name in acoustic.PRESETS:
        yield "acoustic", name, _using(hinge, preset(name))
    om = acoustic.PRESETS["om"]
    yield "edits", "deep", _using(hinge, replace(om, depth_mm=122).instrument())
    yield "edits", "cedar", _using(hinge, replace(om, top=acoustic.WOODS["cedar"]).instrument())
    yield "edits", "near", replace(hinge, contact=replace(hinge.contact, position=0.085))
    common = (pickups.PRESETS["mini"],)
    for name in electric.PRESETS:
        part = tide if name == "frying-pan" else hinge
        instrument = preset(name)
        yield "electric", name, _using(part, instrument)
        yield "di", name, _using(part, instrument, common)
    tele = electric.PRESETS["telecaster"]
    yield "edits", "chamber", _using(hinge, replace(tele, cavity_l=1.1).instrument(), common)
    for name, p in pickups.PRESETS.items():
        yield "pickup", name, _using(hinge, tele.instrument(), (p,))


def _render(job):
    group, name, take, rate = job
    start = process_time()
    audio = take.render(rate)
    cpu = process_time() - start
    if not np.array_equal(audio, take.render(rate)):
        raise ValueError(f"nonrepeatable render {group}/{name}")
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    stats = {
        "raw_sha256": hashlib.sha256(audio.astype("<f8").tobytes()).hexdigest(),
        "cpu_s": cpu,
        "worker_peak_mib": peak / (1024**2 if sys.platform == "darwin" else 1024),
        "raw": measure(audio, rate),
    }
    return group + "/" + name, audio, stats


def _mix(audio, backing):
    # Two quiet, panned parts leave space around the featured course.
    layers = [audio, *backing]
    return sum(
        a[: len(audio), None] * pan
        for a, pan in zip(
            layers,
            (np.array([0.78, 0.78]), np.array([0.24, 0.08]), np.array([0.08, 0.24])),
            strict=True,
        )
    )


def _comparisons(root):
    pairs = []
    for a, b, gesture, register in (
        ("afterlight/bow-bridge", "afterlight/bow-fingerboard", "bow position", "D3-C4"),
        ("afterlight/pluck-bridge", "afterlight/pluck-fingerboard", "pluck position", "D3-C4"),
        ("arco/cello", "arco/double-bass", "Undertone", "D3-G3"),
        ("acoustic/om", "edits/deep", "depth", "E2-F#4"),
        ("acoustic/om", "edits/cedar", "top wood", "E2-F#4"),
        ("acoustic/om", "edits/near", "pick point", "E2-F#4"),
        ("di/telecaster", "edits/chamber", "cavity, same mini", "E2-F#4"),
        ("di/les-paul", "di/es-175", "stock guitars, same mini", "E2-F#4"),
        ("pickup/vintage", "pickup/strat", "same Tele, different pickup", "E2-F#4"),
        ("pickup/strip", "pickup/contact", "same Tele, different piezo", "E2-F#4"),
    ):
        sources = [
            {
                "path": f"dry/{name}.wav",
                "provenance": f"Internal model study {name}",
                "rights": "original synthesis, private review",
            }
            for name in (a, b)
        ]
        pairs.append(
            {"sources": sources, "register": register, "gesture": gesture, "chain": "dry mono"}
        )
    manifest = root / "pairs.json"
    manifest.write_text(json.dumps({"pairs": pairs}, indent=2) + "\n")
    listening_main(["pack", str(manifest), str(root / "session")])


def main():
    """Keep original levels in the measurements and export level-matched listening WAVs."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rate", type=int, default=44100)
    parser.add_argument("--jobs", type=int, choices=range(1, 9), default=2)
    args = parser.parse_args()
    root = args.output
    root.mkdir(parents=True, exist_ok=False)
    rate = args.rate
    takes = {}
    report = {}
    with ProcessPoolExecutor(args.jobs) as pool:
        jobs = ((group, name, take, rate) for group, name, take in studies())
        for key, audio, stats in pool.map(_render, jobs):
            print(key, flush=True)
            takes[key] = audio
            report[key] = stats
    for key, audio in takes.items():
        path = root / "raw" / (key + ".wav")
        path.parent.mkdir(parents=True, exist_ok=True)
        wavfile.write(path, rate, audio.astype("<f4"))
    matched = dict(zip(takes, match(list(takes.values()), rate), strict=True))
    mixes = {}
    for key, audio in matched.items():
        if key.startswith("afterlight/"):
            continue
        backing = (
            ("acoustic/om", "electric/frying-pan")
            if key.startswith(("arco/", "range/"))
            else (
                "arco/cello",
                "range/double-bass",
            )
        )
        layers = [np.pad(matched[k], (0, max(0, len(audio) - len(matched[k])))) for k in backing]
        mixes[key] = _mix(audio, layers)
    mixes = dict(zip(mixes, match(list(mixes.values()), rate), strict=True))
    for name, collection in (("dry", matched), ("mix", mixes)):
        for key, audio in collection.items():
            path = root / name / (key + ".wav")
            path.parent.mkdir(exist_ok=True, parents=True)
            samples = np.rint(audio * 32767).astype("<i2")
            wavfile.write(path, rate, samples)
            report[key][name] = measure(samples / 32768, rate)
    _comparisons(root)
    (root / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
