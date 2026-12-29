"""Render the one-player studies or an edited session. Audio stays outside Git."""

import argparse
import hashlib
import json
import time
import tomllib
from pathlib import Path

import numpy as np
from forecast import repair, report, table
from play import db, inspect, match, prepare, save
from scipy.io import wavfile
from session import RATE, ROOT, THRESHOLD, prepare_take


def read(name):
    """Reopen an editable TOML source."""
    return tomllib.loads((ROOT / f"{name}.toml").read_text())


def digest(x):
    """Hash unscaled lane values independently of output gain."""
    return hashlib.sha256(np.ascontiguousarray(x)).hexdigest()


def late_tone(note, x):
    """Track the final fundamental within 4 percent in 60 ms windows at 10 ms hops."""
    width = round(0.06 * RATE)
    step = round(0.01 * RATE)
    expected = 440 * 2 ** ((note.midi - 69) / 12)
    k = round(expected * 4096 / RATE)
    radius = max(1, round(k * 0.04))
    start = note.start
    stop = note.end
    levels, fractions = [], []
    for i in range(start, stop - width + 1, step):
        values = x[i : i + width] * np.hanning(width)
        spectrum = abs(np.fft.rfft(values, n=4096))
        band = spectrum[k - radius : k + radius + 1]
        levels.append(4 * band.max() / width)
        fractions.append(float(np.sum(band**2) / max(1e-20, np.sum(spectrum**2))))
    if not levels:
        return None
    # A breath can contain energy at the expected frequency. Require four
    # consecutive windows with concentrated spectral energy, not just a peak.
    mask = (np.array(levels) > max(1e-5, max(levels) * 10 ** (-35 / 20))) & (
        np.array(fractions) > 0.12
    )
    hits = np.flatnonzero(np.convolve(mask.astype(int), np.ones(4), mode="full") == 4)
    return dict(
        last_s=round(float(start + hits[-1] * step + width / 2) / RATE, 4) if hits.size else None,
        gate_s=round(stop / RATE, 4),
        last_200ms_band_peak_dbfs=db(max(levels[-20:])),
    )


def run(out, custom=None):
    """Reforecast from source, verify the reservoir and compare independent PCM renders."""
    out = prepare(out)
    takes = {}
    checks = {}

    def take(label, data, chunks=()):
        before = time.perf_counter()
        t = prepare_take(data, chunks=chunks)
        forecast = report(t)
        ready = time.perf_counter()
        x = np.concatenate(list(t.chunks(chunks))) if chunks else t.audio()
        done = time.perf_counter()
        again = prepare_take(data)
        repeat = again.audio()
        if not np.array_equal(x, repeat):
            raise ValueError(f"PCM recall failed {label}")
        for lane in ("air", "pressure", "strain", "intake", "effort"):
            if not np.array_equal(getattr(t.air, lane), getattr(again.air, lane)):
                raise ValueError(f"reservoir recall failed {label}/{lane}")
        if len(x) != t.line.frames or not np.isfinite(x).all() or abs(x).max() >= 1:
            raise ValueError(f"duration or headroom failed {label}")
        measures = inspect(t.line, x)
        measures["last_note_fundamental"] = late_tone(t.line.notes[-1], x)
        measures["replay_max_error_l"] = float(max(abs(t.air.air - again.air.air)))
        measures["reservoir_sha256"] = digest(t.air.air)
        measures["pressure_sha256"] = digest(t.air.pressure)
        measures["strain_sha256"] = digest(t.air.strain)
        measures["jaw_sha256"] = digest(t.motion.jaw)
        measures["support_sha256"] = digest(t.motion.support)
        takes[label] = dict(
            score=data,
            forecast=forecast,
            measured=measures,
            forecast_s=round(ready - before, 4),
            audio_s=round(done - ready, 4),
            identical=True,
            raw=save(out / "raw", label, x),
        )
        print(label, forecast["ledger"]["final_l"], "L", flush=True)
        return t

    if custom:
        take("study", tomllib.loads(custom.read_text()))
    else:
        eight = read("eight")
        margin = read("margin")
        for horn in THRESHOLD:
            for suffix, smoke in (("0", 0), ("half", 0.5), ("1", 1), ("sweep", [[10, 0], [14, 1]])):
                take(f"{horn}-{suffix}", dict(eight, horn=horn, smoke=smoke))
            failed = dict(margin, horn=horn)
            label = horn + "-failed"
            original = take(label, failed)
            suggestion, edited = repair(failed, original)
            if edited != dict(read("saved"), horn=horn):
                raise RuntimeError("recheck the proposed repair before replacing saved.toml")
            takes[label]["forecast"]["repair"] = suggestion
            take(horn + "-saved", edited)
        split = round(6 * 60 * RATE / 96)
        for style in ["ties", "blocks"]:
            take(style, read(style), [7139, split, split + 1717, round(7.4 * RATE)])
            left, right = takes["trumpet-failed"], takes[style]
            for field in ["reservoir_sha256", "pressure_sha256", "strain_sha256"]:
                if left["measured"][field] != right["measured"][field]:
                    raise RuntimeError(f"{style} changed {field}")
            if left["raw"] != right["raw"]:
                raise RuntimeError(f"{style} changed PCM")
        checks["same_pcm_reserve_pressure_strain"] = ["trumpet-failed", "ties", "blocks"]
        swap = take("swap", read("swap"))
        tick = np.searchsorted(swap.air.frame, swap.line.notes[3].start)
        checks["swap"] = dict(
            at_s=5,
            remaining_l=float(swap.air.air[tick - 1]),
            debt=float(swap.air.strain[tick - 1]),
            fresh_l=swap.air.start_l,
        )
        for path in sorted((ROOT / "starters").glob("*.toml")):
            take("card-" + path.stem, read("starters/" + path.stem))
        # Compare each interruption against the uncoughed score at the same gain.
        clean = wavfile.read(out / "raw/trumpet-1.wav")[1]
        for seed in (3, 17):
            label = f"draw-{seed}"
            take(label, dict(eight, smoke=1, cough=1, cough_seed=seed))
            x = wavfile.read(out / "raw" / f"{label}.wav")[1]
            current = takes[label]
            measured = []
            for e in current["forecast"]["events"]:
                if e["kind"] == "cough draw":
                    i = round(e["seconds"] * RATE)
                    sl = slice(i, i + round(0.4 * RATE))
                    measured.append(
                        dict(
                            draw_s=e["seconds"],
                            driven=e["driven"],
                            difference_rms_dbfs=db(np.std(x[sl] - clean[sl])),
                        )
                    )
            current["measured"]["draw_windows"] = measured
        first, second = takes["draw-3"], takes["draw-17"]
        if (
            first["forecast"]["controls"]["noise_sha256"]
            != second["forecast"]["controls"]["noise_sha256"]
            or any(
                first["measured"][k] != second["measured"][k]
                for k in ["jaw_sha256", "support_sha256"]
            )
            or first["raw"]["pcm_sha256"] == second["raw"]["pcm_sha256"]
        ):
            raise RuntimeError("check reflex stream isolation")
        checks["cough_seed_only"] = ["draw-3", "draw-17"]
    # One gain for the entire package, alongside the individual loudness matches.
    gain = (
        min(
            -3 - max(v["raw"]["dbtp"] for v in takes.values() if v["raw"]["dbtp"] is not None),
            -22 - max(v["raw"]["lufs"] for v in takes.values() if v["raw"]["lufs"] is not None),
        )
        if any(v["raw"]["lufs"] is not None for v in takes.values())
        else 0.0
    )
    for label, v in takes.items():
        x = wavfile.read(out / "raw" / f"{label}.wav")[1]
        v["fixed"] = save(out / "fixed", label, x * 10 ** (gain / 20))
        (out / f"{label}.txt").write_text(table(v["forecast"]) + "\n")
    result = match(out, dict(sample_rate=RATE, checks=checks, fixed_gain_db=gain, takes=takes))
    (out / "checks.json").write_text(json.dumps(checks, indent=2) + "\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--score", type=Path)
    args = parser.parse_args()
    run(args.out, args.score)
