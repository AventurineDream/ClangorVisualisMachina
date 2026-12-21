"""CLI replay runner for ``experiments/flute-carbon`` (#99).

Synthesizes all acceptance studies twice to verify bit-identical recall, generates
matched flute variations both solo and against the three-voice woodwind bed, writes
uncompressed float32 ``raw/`` and constant-gain ``matched/`` WAVs outside Git, and
saves ``report.json`` with full acoustic and loudness diagnostics.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
from scipy.io import wavfile

from .adapter import FluteScore, load_score
from .model import synthesize_score
from .qa import evaluate_render, measure_loudness
from .winds import render_winds_backing

EXP_ROOT = Path(__file__).resolve().parents[1]
SCORES_DIR = EXP_ROOT / "scores"

SUITE_SCORES: tuple[str, ...] = (
    "01_low_breathy_entry",
    "02_octave_changes",
    "03_tongued_repeats",
    "04_decrescendo_to_silence",
    "05_low_context_minimal",
    "06_register_compass",
    "07_pastoral_solo",
)


def _prepare_output_dir(out_dir: Path) -> Path:
    """Create a fresh empty directory and refuse paths inside a Git worktree."""
    resolved = out_dir.resolve()
    for parent in (resolved, *resolved.parents):
        git_marker = parent / ".git"
        if git_marker.is_file() or (git_marker / "HEAD").is_file():
            raise ValueError(
                f"refusing to write audio inside Git worktree ({resolved}); "
                "choose an empty folder outside the repository such as /tmp/flute99"
            )
    resolved.mkdir(parents=True, exist_ok=True)
    if any(resolved.iterdir()):
        raise ValueError(f"output directory {resolved} is not empty; choose a fresh folder")
    return resolved


def _write_float_wav(folder: Path, stem: str, audio: np.ndarray, sample_rate: int) -> dict:
    """Write 32-bit float PCM WAV and return loudness & hash metadata."""
    folder.mkdir(parents=True, exist_ok=True)
    pcm = np.asarray(audio, dtype="<f4")
    if not np.isfinite(pcm).all():
        raise RuntimeError(f"non-finite samples detected in {stem}")
    wavfile.write(folder / f"{stem}.wav", sample_rate, pcm)
    metrics = measure_loudness(pcm, sample_rate)
    return {
        "pcm_sha256": metrics.pcm_sha256,
        "lufs": metrics.lufs,
        "dbtp": metrics.dbtp,
        "peak_dbfs": metrics.peak_dbfs,
    }


def _render_verified_solo(score: FluteScore, reload_fn) -> tuple[np.ndarray, float]:
    """Synthesize ``score`` twice from fresh input and enforce bit-identical output."""
    t0 = time.perf_counter()
    first = synthesize_score(score)
    elapsed = time.perf_counter() - t0
    second = synthesize_score(reload_fn())
    if not np.array_equal(first, second):
        raise RuntimeError(f"deterministic double-render check failed for {score.title!r}")
    return first, round(elapsed, 5)


def run_replay(out_dir: Path, custom_score: Path | None = None, quiet: bool = False) -> dict:
    """Execute the full #99 acceptance replay or a single custom TOML score."""
    dest = _prepare_output_dir(out_dir)
    raw_dir = dest / "raw"
    matched_dir = dest / "matched"

    takes: dict[str, dict] = {}
    buffers: dict[str, tuple[np.ndarray, int]] = {}

    if custom_score is not None:
        score = load_score(custom_score)
        audio, elapsed = _render_verified_solo(score, lambda: load_score(custom_score))
        qa_rep = evaluate_render(score, audio)
        stem = custom_score.stem
        takes[stem] = {
            "seed": score.seed,
            "render_seconds": elapsed,
            "identical_double_render": True,
            "qa": qa_rep.to_dict(),
            "raw": _write_float_wav(raw_dir, stem, audio, score.sample_rate),
        }
        buffers[stem] = (audio, score.sample_rate)
    else:
        for name in SUITE_SCORES:
            path = SCORES_DIR / f"{name}.toml"
            score = load_score(path)
            audio, elapsed = _render_verified_solo(score, lambda p=path: load_score(p))
            qa_rep = evaluate_render(score, audio)
            takes[name] = {
                "seed": score.seed,
                "render_seconds": elapsed,
                "identical_double_render": True,
                "qa": qa_rep.to_dict(),
                "raw": _write_float_wav(raw_dir, name, audio, score.sample_rate),
            }
            buffers[name] = (audio, score.sample_rate)

        # Matched variations of the pastoral phrase in isolation and against the winds.
        pastoral_path = SCORES_DIR / "07_pastoral_solo.toml"
        base_score = load_score(pastoral_path)
        winds_path = SCORES_DIR / "winds_backing.toml"
        winds_bed = render_winds_backing(base_score, winds_path)
        if not np.array_equal(
            winds_bed, render_winds_backing(load_score(pastoral_path), winds_path)
        ):
            raise RuntimeError("deterministic double-render check failed for winds_backing")

        takes["winds_backing"] = {
            "seed": base_score.seed,
            "identical_double_render": True,
            "raw": _write_float_wav(raw_dir, "winds_backing", winds_bed, base_score.sample_rate),
        }
        buffers["winds_backing"] = (winds_bed, base_score.sample_rate)

        variations = {
            "pastoral_neutral": base_score,
            "pastoral_airy_loose": base_score.with_overrides(embouchure=0.25, air=0.62),
            "pastoral_focused_bright": base_score.with_overrides(embouchure=0.78, air=0.18),
        }
        for var_name, var_score in variations.items():
            solo_buf, elapsed = _render_verified_solo(var_score, lambda s=var_score: s)
            qa_rep = evaluate_render(var_score, solo_buf)
            takes[var_name] = {
                "seed": var_score.seed,
                "render_seconds": elapsed,
                "identical_double_render": True,
                "qa": qa_rep.to_dict(),
                "raw": _write_float_wav(raw_dir, var_name, solo_buf, var_score.sample_rate),
            }
            buffers[var_name] = (solo_buf, var_score.sample_rate)

            mix_name = f"{var_name}_with_winds"
            mix_buf = solo_buf + winds_bed
            takes[mix_name] = {
                "seed": var_score.seed,
                "identical_double_render": True,
                "raw": _write_float_wav(raw_dir, mix_name, mix_buf, var_score.sample_rate),
            }
            buffers[mix_name] = (mix_buf, var_score.sample_rate)

    # Constant-gain loudness matching to a single peak-safe common target (<= -22 LUFS,
    # >= 2.1 dBTP headroom) with zero dynamic compression or limiting.
    headroom_caps = [
        take["raw"]["lufs"] - take["raw"]["dbtp"] - 2.1
        for take in takes.values()
        if take["raw"]["lufs"] is not None
    ]
    target_lufs = round(min([-22.0, *headroom_caps]), 2)

    for stem, take in takes.items():
        audio, sr = buffers[stem]
        in_lufs = take["raw"]["lufs"]
        gain_db = round(target_lufs - in_lufs, 2) if in_lufs is not None else 0.0
        scaled = audio * (10.0 ** (gain_db / 20.0))
        take["gain_db"] = gain_db
        take["matched"] = _write_float_wav(matched_dir, stem, scaled, sr)
        if not quiet:
            out_lufs = take["matched"]["lufs"]
            out_tp = take["matched"]["dbtp"]
            print(f"{stem:34s} {in_lufs!s:>6s} -> {out_lufs!s:>6s} LUFS | {out_tp:6.2f} dBTP")

    report = {
        "study": "CVM V2 #99 · Boehm concert flute physical jet-bore study (flute-carbon)",
        "target_lufs": target_lufs,
        "takes": takes,
    }
    (dest / "report.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    return report


def main(argv: list[str] | None = None) -> int:
    """Parse CLI arguments and run the flute listening and verification suite."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "output",
        type=Path,
        help="fresh empty directory outside the Git worktree (e.g. /tmp/flute99)",
    )
    parser.add_argument(
        "--score",
        type=Path,
        default=None,
        help="optional path to a single TOML flute score to render and audit",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="suppress per-file loudness table on stdout",
    )
    args = parser.parse_args(argv)
    run_replay(args.output, custom_score=args.score, quiet=args.quiet)
    return 0
