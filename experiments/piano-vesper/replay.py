"""Render #109's comparisons or play a different score into private WAVs."""

import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from study import RATE, ROOT, read, render


def takes():
    """Change only hammer speed, the struck course or the damper timeline per pair."""
    book = read(ROOT / "comparisons.toml")
    yield "clerestory", read(ROOT / "clerestory.toml"), 0
    group = book["registers"]
    for midi in group["keys"]:
        for touch in ("soft", "hard"):
            note = dict(
                time=group["time"], duration=group["duration"], velocity=group[touch], midi=midi
            )
            yield f"{midi}-{touch}", dict(notes=[note], tail=group["tail"]), 0
    held = book["held"]
    yield "held-single", held, held["notes"][0]["midi"]
    yield "held-coupled", held, 0
    phrase = read(ROOT / "sill.toml")
    yield "sill-moving", phrase, 0
    for name, curve in book["phrase"].items():
        yield f"sill-{name}", dict(phrase, pedal=curve), 0


def rms(samples):
    """Pooled, unweighted stereo RMS."""
    return float(np.mean(np.square(samples, dtype=float)) ** 0.5)


def db(value):
    """Report amplitude in dB, flooring silence at -180."""
    return round(20 * np.log10(max(1e-9, value)), 3).item()


def probe(audio, note):
    """Read the fundamental near the intended note and brightness of its onset."""
    hz = 440 * 2 ** ((note["midi"] - 69) / 12)
    first = round(note["time"] * RATE)
    y = audio[first : first + RATE].mean(axis=1)
    bins = RATE * 8
    spec = np.abs(np.fft.rfft(np.hanning(len(y)) * y, n=bins))
    lo, hi = round(hz * 0.965 * 8), round(hz * 1.035 * 8)
    k = lo + int(np.argmax(spec[lo:hi]))
    a, b, c = spec[k - 1 : k + 2]
    peak = (k + (0.5 * (a - c) / (a - 2 * b + c) if b > max(a, c) else 0)) / 8
    start = y[: RATE // 4]
    weights = np.abs(np.fft.rfft(start * np.hanning(len(start))))
    centroid = np.average(np.fft.rfftfreq(len(start), 1 / RATE), weights=weights)
    return {
        "f0_hz": round(peak, 3),
        "cents": round(1200 * np.log2(peak / hz), 3),
        "attack_centroid_hz": round(float(centroid), 1),
        "held_change_db": db(rms(y[-RATE // 5 :]) / rms(y[: RATE // 5])),
    }


def write_take(out, name, score, audio):
    """Keep raw float samples and make a second file with one shared stereo gain."""
    raw = audio.astype("float32")
    if not np.isfinite(raw).all() or not np.any(raw):
        raise ValueError(f"{name} has no usable audio")
    end = max(round(n["time"] * RATE) + round(n["duration"] * RATE) for n in score["notes"])
    level = rms(raw[:end])
    if level == 0:
        raise ValueError(f"{name} has no signal before key-up")
    gain = 10 ** (-26 / 20) / level
    peak = float(np.max(np.abs(raw)))
    if gain * peak > 0.95:
        gain = 0.95 / peak
    matched = (raw.astype(float) * gain).astype("float32")
    report = {
        "seconds": len(raw) / RATE,
        "raw_peak_dbfs": db(peak),
        "raw_rms_dbfs": db(level),
        "matched_rms_dbfs": db(rms(matched[:end])),
        "matched_peak_dbfs": db(float(np.max(abs(matched)))),
        "gain": gain,
        "last_100ms_dbfs": db(rms(raw[-RATE // 10 :])),
    }
    if len(score["notes"]) == 1 and score["notes"][0]["duration"] >= 1:
        report.update(probe(raw, score["notes"][0]))
    for folder, data in [("raw", raw), ("matched", matched)]:
        path = out / folder / f"{name}.wav"
        path.parent.mkdir(parents=True, exist_ok=True)
        wavfile.write(path, RATE, data)
        report[folder + "_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    return report


def main():
    """Write an audio directory and a deterministic JSON manifest."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument(
        "--score", type=Path, help="Render a single editable TOML instead of the suite"
    )
    parser.add_argument("--instrument", type=Path, default=ROOT / "felt.toml")
    args = parser.parse_args()
    if args.out.resolve().is_relative_to(ROOT.parents[1]) and (ROOT.parents[1] / ".git").exists():
        parser.error("Use a private output directory outside the checkout")
    try:
        params = read(args.instrument)
        playlist = [("custom", read(args.score), 0)] if args.score else takes()
        results = {}
        t = time.perf_counter()
        for name, score, single in playlist:
            audio, _ = render(params, score, single=single)
            results[name] = write_take(args.out, name, score, audio)
            print(name, results[name]["raw_peak_dbfs"], "dBFS", flush=True)
        manifest = {"instrument": params, "sample_rate": RATE, "takes": results}
        (args.out / "measures.json").write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
        )
        total = sum(take["seconds"] for take in results.values())
        elapsed = time.perf_counter() - t
        print(f"{total:.3f}s of sound in {elapsed:.2f}s ({elapsed / total:.3f}x time/audio)")
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
