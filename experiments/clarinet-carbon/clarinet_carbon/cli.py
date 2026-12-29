"""Command-line renderer and QA runner for the clarinet-carbon experiment.

Writes dry 16-bit PCM mono WAV files to an external directory outside Git by
default (``../clarinet-carbon-renders`` relative to the repository root) and
emits deterministic JSON/Markdown acoustic measurements.
"""

from __future__ import annotations

import argparse
import json
import sys
import wave
from pathlib import Path

import numpy as np

from .adapter import ClarinetScore, load_score
from .model import ClarinetParams, synthesize_score
from .qa import RenderReport, analyze_render

EXPERIMENT_DIR = Path(__file__).resolve().parents[1]
SCORES_DIR = EXPERIMENT_DIR / "scores"
DEFAULT_OUT_DIR = EXPERIMENT_DIR.parents[2] / "clarinet-carbon-renders"


def write_wav_pcm16(path: Path, samples: np.ndarray, sample_rate: int) -> None:
    """Write finite mono waveform to a standard 16-bit PCM WAV file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    clamped = np.clip(np.nan_to_num(samples, nan=0.0, posinf=1.0, neginf=-1.0), -1.0, 0.999969)
    pcm = np.round(clamped * 32767.0).astype("<i2")
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm.tobytes())


def render_one(
    score_path: Path,
    wav_path: Path,
    params: ClarinetParams | None = None,
) -> tuple[ClarinetScore, RenderReport]:
    """Load one TOML score, synthesize dry audio, write WAV, and return QA metrics."""
    score = load_score(score_path)
    samples = synthesize_score(score, params=params)
    report = analyze_render(score, samples)
    write_wav_pcm16(wav_path, samples, score.sample_rate)
    return score, report


def _format_summary_row(stem: str, report: RenderReport) -> str:
    """Format one compact Markdown table row from a ``RenderReport``."""
    errs = [n.cents_error for n in report.notes if np.isfinite(n.cents_error)]
    drifts = [abs(n.drift_cents) for n in report.notes if np.isfinite(n.drift_cents)]
    max_abs_err = max((abs(e) for e in errs), default=0.0)
    mean_err = float(np.mean(errs)) if errs else 0.0
    max_drift = max(drifts, default=0.0)
    return (
        f"| `{stem}.wav` | {report.duration_seconds:5.2f}s | "
        f"{report.active_rms_dbfs:6.2f} | {report.peak_dbfs:6.2f} | "
        f"{mean_err:+5.2f}c (max {max_abs_err:4.2f}c) | {max_drift:4.2f}c | "
        f"{report.tail_rms_dbfs:7.2f} | {report.non_finite_count}/{report.clipped_count} |"
    )


def main(argv: list[str] | None = None) -> int:
    """Parse CLI arguments and render either a single score or the full study suite."""
    parser = argparse.ArgumentParser(
        description="Render dry WAV studies and acoustic QA for experiments/clarinet-carbon."
    )
    parser.add_argument(
        "score",
        nargs="?",
        type=Path,
        help="Path to a single .toml clarinet score (omit when using --suite).",
    )
    parser.add_argument(
        "--suite",
        action="store_true",
        help="Render all reproducible study scores in experiments/clarinet-carbon/scores/.",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_OUT_DIR,
        help=(
            "Output directory outside Git for WAVs and qa_report.json "
            f"(default: {DEFAULT_OUT_DIR})."
        ),
    )
    args = parser.parse_args(argv)

    out_dir: Path = args.out_dir.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.suite:
        score_files = sorted(SCORES_DIR.glob("*.toml"))
        if not score_files:
            print(f"No .toml scores found in {SCORES_DIR}", file=sys.stderr)
            return 1
    elif args.score is not None:
        score_files = [args.score.resolve()]
    else:
        parser.error("specify a score .toml path or pass --suite")

    all_reports: dict[str, object] = {}
    print(f"Output directory: {out_dir}")
    print("| File | Dur | RMS dB | Peak dB | Pitch Error | Max Drift | Tail dB | NaN/Clip |")
    print("|---|---:|---:|---:|---:|---:|---:|---:|")
    for score_file in score_files:
        stem = score_file.stem
        wav_path = out_dir / f"{stem}.wav"
        _, report = render_one(score_file, wav_path)
        all_reports[stem] = report.to_dict()
        print(_format_summary_row(stem, report))

    report_path = out_dir / "qa_report.json"
    report_path.write_text(json.dumps(all_reports, indent=2) + "\n", encoding="utf-8")
    print(f"\nWrote {len(score_files)} WAV file(s) and {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
