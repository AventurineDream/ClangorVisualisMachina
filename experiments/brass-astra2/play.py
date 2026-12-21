"""Replay the #113 listening checkpoint or a single edited trumpet study."""

import argparse
import hashlib
import json
import subprocess
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
from backing import rhythm
from scipy.io import wavfile
from trumpet import RATE, ROOT, load, render, solver

STUDIES = ("lantern", "attacks", "tongue", "slur", "valves", "limits")


def db(x):
    """Absolute amplitude in dBFS, with a finite floor for silence."""
    return round(float(20 * np.log10(max(1e-15, x))), 3)


def meter(x):
    """Read FFmpeg's input measurements only. The filter output goes to null."""
    samples = x.astype("<f4")
    if len(samples) < RATE:
        samples = np.pad(samples, (0, RATE - len(samples)))
    run = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-nostats",
            "-f",
            "f32le",
            "-ar",
            str(RATE),
            "-ac",
            "1",
            "-i",
            "-",
            "-af",
            "loudnorm=print_format=json",
            "-f",
            "null",
            "-",
        ],
        input=samples.tobytes(),
        capture_output=True,
        check=True,
    )
    data = json.loads(run.stderr[run.stderr.rindex(b"{") : run.stderr.rindex(b"}") + 1])
    levels = [float(data[key]) for key in ("input_i", "input_tp")]
    return dict(
        lufs=levels[0] if np.isfinite(levels[0]) else None,
        dbtp=levels[1] if np.isfinite(levels[1]) else None,
        peak_dbfs=db(np.max(abs(x))),
    )


def pitch(x, midi):
    """Check the Hann-windowed fundamental region and reject weak candidates."""
    if len(x) < round(0.12 * RATE) or np.max(abs(x)) < 1e-6:
        return None
    x = x[:RATE]
    expected = 440 * 2 ** ((midi - 69) / 12)
    power = abs(np.fft.rfft(x * np.hanning(len(x)), n=8 * RATE))
    lo, hi = round(8 * expected * 0.90), round(8 * expected * 1.10)
    peak = lo + np.argmax(power[lo:hi])
    if power[peak] < 0.12 * power.max():
        return None
    return round(float(1200 * np.log2(peak / (8 * expected))), 2)


def inspect(score, x):
    """Check attack, joins, pitch and the final tail on the unscaled dry signal."""
    rows = []
    steps = abs(np.diff(x, prepend=0.0))
    for e in score.notes:
        gate = x[e.start : e.end]
        # First 5 ms block at 30% of this note's maximum block RMS.
        width = round(0.005 * RATE)
        blocks = gate[: len(gate) // width * width].reshape(-1, width)
        rms = np.sqrt(np.mean(blocks**2, axis=1))
        hits = np.flatnonzero(rms > max(1e-6, 0.30 * rms.max()))
        start = None if e.join or not hits.size else round(float(hits[0] * width * 1000 / RATE), 2)
        # Look at the exact seam against nearby waveform slopes.
        ratio = max(
            steps[k]
            / max(1e-10, steps[max(k - 441, 0) : k].max(initial=0), steps[k + 1 : k + 442].max())
            for k in (e.start, e.end)
        )
        margin = round(0.12 * RATE)
        rows.append(
            dict(
                midi=e.midi,
                velocity=e.velocity,
                valves=getattr(e, "valves", None),
                partial=getattr(e, "partial", None),
                joined=e.join,
                start_frame=e.start,
                end_frame=e.end,
                attack_ms=start,
                peak_dbfs=db(abs(gate).max()),
                boundary_step_ratio=round(float(ratio), 4),
                cents=pitch(gate[margin:-margin], e.midi),
            )
        )
    tail = abs(x[score.notes[-1].end :])
    audible = np.flatnonzero(tail >= 0.001)
    return dict(
        notes=rows,
        last_100ms_dbfs=db(tail[-RATE // 10 :].max()),
        tail_above_minus60_ms=round(float((audible[-1] + 1) * 1000 / RATE), 2)
        if audible.size
        else 0,
    )


def save(folder, name, x):
    """Keep raw and matched float PCM separate and hash the actual samples."""
    folder.mkdir(exist_ok=True)
    pcm = x.astype("<f4")
    wavfile.write(folder / f"{name}.wav", RATE, pcm)
    return {"pcm_sha256": hashlib.sha256(pcm.tobytes()).hexdigest(), **meter(pcm)}


def prepare(out):
    """Create a fresh private output directory."""
    out = out.resolve()
    if any((p / ".git").is_file() or (p / ".git" / "HEAD").is_file() for p in [out, *out.parents]):
        raise ValueError("choose a listening directory outside Git")
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError("choose an empty listening directory")
    return out


def match(out, report):
    """Apply one constant gain per file and record the input and output levels."""
    takes = report["takes"]
    levels = [take["raw"] for take in takes.values()]
    target = min([-22.0] + [r["lufs"] - r["dbtp"] - 2.1 for r in levels if r["lufs"] is not None])
    report["target_lufs"] = round(target, 2)
    for name, take in takes.items():
        level = take["raw"]["lufs"]
        gain = round(target - level, 2) if level is not None else 0.0
        _, raw = wavfile.read(out / "raw" / f"{name}.wav")
        matched = raw.astype(float) * 10 ** (gain / 20)
        take["gain_db"] = gain
        take["matched"] = save(out / "matched", name, matched)
        print(name, level, "->", take["matched"]["lufs"], "LUFS,", take["matched"]["dbtp"], "dBTP")
    (out / "report.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
    return report


def play(out, custom=None):
    """Synthesize each score twice. Use one gain per take with a common peak-safe target."""
    out = prepare(out)
    solver()
    report = {"sample_rate": RATE, "takes": {}}
    takes = report["takes"]
    paths = [custom] if custom else [ROOT / f"{name}.toml" for name in STUDIES]
    for path in paths:
        name = path.stem
        score = load(path)
        start = time.perf_counter()
        details = {}
        x = render(score, report=details)
        elapsed = time.perf_counter() - start
        if not np.array_equal(x, render(load(path))):
            raise RuntimeError(f"recall failed for {name}")
        takes[name] = dict(
            seed=score.seed,
            seconds=round(len(x) / RATE, 4),
            render_seconds=round(elapsed, 5),
            identical=True,
            **inspect(score, x),
            raw=save(out / "raw", name, x),
        )
        if details:
            takes[name]["player"] = details
            for message in details["warnings"]:
                print(name, message)
        if not custom and name == "lantern":
            bed = rhythm(score)
            if not np.array_equal(bed, rhythm(load(path))):
                raise RuntimeError("backing recall failed")
            takes["backing"] = dict(raw=save(out / "raw", "backing", bed))
            takes["mix"] = dict(raw=save(out / "raw", "mix", x + bed))
        if not custom and name == "attacks":
            # Start each isolated comparison on frame zero with identical RNG state.
            for i, e in enumerate(score.notes):
                solo = replace(score, notes=(replace(e, start=0, end=e.end - e.start),))
                sample = render(solo)
                if not np.array_equal(sample, render(solo)):
                    raise RuntimeError(f"isolated attack recall failed for {i + 1}")
                takes[f"attack-{i + 1}"] = dict(
                    seed=score.seed,
                    identical=True,
                    **inspect(solo, sample),
                    raw=save(out / "raw", f"attack-{i + 1}", sample),
                )
    return match(out, report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="empty directory outside the worktree")
    parser.add_argument("--score", type=Path, help="play just this solo TOML")
    args = parser.parse_args()
    play(args.output, args.score)
