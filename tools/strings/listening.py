"""Measure local string studies, make blind A/B packs and decode returned ratings."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
import secrets
from collections.abc import Sequence
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from scipy.io import wavfile
from scipy.signal import correlate, resample_poly, sosfilt, welch

_ABSOLUTE_GATE = 10 ** ((-70 + 0.691) / 10)
_CONTEXT = ("gesture", "register", "chain")
_CREDITS = ("path", "provenance", "rights")
_SCORES = ("realism_A", "realism_B", "expression_A", "expression_B")
_COLUMNS = (
    "pack",
    "trial",
    "listener",
    "date",
    "playback",
    "room",
    "level",
    *_SCORES,
    "preference",
    "judgment",
    "counterexample",
    "unknowns",
)


def _samples(audio: np.ndarray, rate: int) -> np.ndarray:
    if rate < 8000 or rate > 384000:
        raise ValueError("use sample rates from 8000 to 384000 Hz")
    if not (audio.ndim == 1 or (audio.ndim == 2 and audio.shape[1] in (1, 2))):
        raise ValueError("expected mono or frame-major stereo audio")
    if not len(audio) or not np.isfinite(audio).all():
        raise ValueError("expected nonempty, finite audio")
    return audio.astype(np.float64, copy=False)


def _blocks(audio: np.ndarray, rate: int) -> np.ndarray:
    # De Man's rate-dependent K-weighting biquads reproduce BS.1770's 48 kHz
    # shelf and RLB coefficients without resampling the studies themselves.
    k = math.tan(math.pi * 1681.974450955533 / rate)
    slope = k / 0.7071752369554196
    high = 10 ** (3.999843853973347 / 20)
    mid = high**0.4996667741545416
    shelf = np.array(
        [
            high + mid * slope + k * k,
            2 * (k * k - high),
            high - mid * slope + k * k,
            1 + slope + k * k,
            2 * (k * k - 1),
            1 - slope + k * k,
        ]
    )
    shelf /= shelf[3]
    k = math.tan(math.pi * 38.13547087602444 / rate)
    slope = k / 0.5003270373238773
    scale = 1 + slope + k * k
    rlb = [1, -2, 1, 1, 2 * (k * k - 1) / scale, (1 - slope + k * k) / scale]
    weighted = sosfilt([shelf, rlb], audio, axis=0)
    power = np.einsum("ij,ij->i", weighted, weighted) if audio.ndim == 2 else weighted**2
    # Only complete 400 ms windows count; 75% overlap, no tail padding.
    block = round(rate * 0.4)
    starts = np.rint(np.arange(0, len(audio) - block + 1, rate / 10)).astype(int)
    cumulative = np.empty(len(power) + 1)
    cumulative[0] = 0
    np.cumsum(power, out=cumulative[1:])
    return (cumulative[starts + block] - cumulative[starts]) / block


def _lufs(power: np.ndarray) -> float:
    audible = power[power > _ABSOLUTE_GATE]
    if not audible.size:
        return -math.inf
    included = audible[audible > 0.1 * audible.mean()]
    return -0.691 + 10 * math.log10(included.mean())


def integrated_lufs(audio: np.ndarray, rate: int) -> float:
    """Measure gated mono or stereo float audio; return -inf without audible blocks."""
    return _lufs(_blocks(_samples(audio, rate), rate))


def _peak(audio: np.ndarray) -> float:
    return float(max(-audio.min(), audio.max()))


def _guard_peak(audio: np.ndarray) -> float:
    # Include original samples as well as an intersample estimate, not a limiter.
    return max(_peak(audio), _peak(resample_poly(audio, 4, 1, axis=0)))


def _gains(audio: Sequence[np.ndarray], rate: int, target: float, ceiling: float) -> list[dict]:
    if not (-70 < target <= 0 and -70 < ceiling <= 0):
        raise ValueError("target LUFS and ceiling dB must be above -70 and at most 0")
    if not audio:
        raise ValueError("no audio to match")
    blocks = [_blocks(_samples(take, rate), rate) for take in audio]
    levels = [_lufs(power) for power in blocks]
    if not all(map(math.isfinite, levels)):
        raise ValueError("each take needs at least 400 ms and audio above the -70 LUFS gate")
    peaks = [20 * math.log10(_guard_peak(take)) for take in audio]
    # Reserve a rounding margin for float WAV export. Lower the *whole* set
    # if any attack would exceed the ceiling. Re-gate after gain: quiet blocks
    # can cross the absolute threshold and move the relative gate as well.
    limits = [ceiling - 0.001 - peak for peak in peaks]
    gains = [0.0] * len(audio)
    measured = levels
    for _ in range(8):
        offsets = [level - gain for level, gain in zip(measured, gains, strict=True)]
        target = min(target, *(x + y for x, y in zip(offsets, limits, strict=True)))
        gains = [target - offset for offset in offsets]
        measured = [_lufs(p * 10 ** (g / 10)) for p, g in zip(blocks, gains, strict=True)]
        if not all(map(math.isfinite, measured)):
            break
        if all(abs(level - target) < 0.025 for level in measured):
            return [
                {
                    "raw_lufs": raw,
                    "raw_guard_dbfs": peak,
                    "gain_db": gain,
                    "matched_lufs": level,
                    "matched_guard_dbfs": peak + gain,
                }
                for raw, peak, gain, level in zip(levels, peaks, gains, measured, strict=True)
            ]
    raise ValueError("unstable loudness gate; choose another excerpt or a higher ceiling")


def match(
    audio: Sequence[np.ndarray], rate: int, target: float = -23, ceiling: float = -1
) -> list[np.ndarray]:
    """Apply only a constant gain per float take, preserving raw inputs and dynamics."""
    gains = _gains(audio, rate, target, ceiling)
    return [take * 10 ** (g["gain_db"] / 20) for take, g in zip(audio, gains, strict=True)]


def _db(amplitude: float) -> float | None:
    return 20 * math.log10(amplitude) if amplitude > 0 else None


def _rms(audio: np.ndarray) -> float:
    return math.sqrt(np.mean(np.square(audio)))


def _pitch(mono: np.ndarray, rate: int) -> float | None:
    # A cue for isolated sustained notes only. The first strong autocorrelation
    # peak avoids calling a longer integer multiple the fundamental.
    if not (peak := _peak(mono)):
        return None
    onset = int(np.argmax(np.abs(mono) > 0.03 * peak))
    window = mono[onset : onset + rate // 4]
    if len(window) < rate // 10:
        return None
    window = window - window.mean()
    n = len(window) - 1
    ac = correlate(window, window, method="fft")[n : n + rate // 30 + 2]
    maxima = np.flatnonzero((ac[1:-1] > ac[:-2]) & (ac[1:-1] >= ac[2:])) + 1
    maxima = maxima[(maxima >= rate / 2000) & (ac[maxima] > 0.55 * ac[0])]
    if not len(maxima):
        return None
    lag = maxima[ac[maxima] > 0.9 * ac[maxima].max()][0]
    left, center, right = ac[lag - 1 : lag + 2]
    return float(rate / (lag + 0.5 * (left - right) / (left - 2 * center + right)))


def measure(audio: np.ndarray, rate: int) -> dict:
    """Screen normalized float WAV samples; undefined or silent dB values are null."""
    audio = _samples(audio, rate)
    channels = audio.reshape(len(audio), -1)
    mono = channels.mean(axis=1) if channels.shape[1] == 2 else channels[:, 0]
    peak, rms = _peak(audio), _rms(audio)
    guard = _guard_peak(audio)
    level = _lufs(_blocks(audio, rate))
    correlation = None
    if channels.shape[1] == 2 and np.all(channels.std(axis=0) > 0):
        correlation = float(np.corrcoef(channels.T)[0, 1])
    freq, psd = welch(channels, rate, nperseg=min(len(audio), 4096), axis=0)
    total = psd.sum()
    tail = _rms(audio[-(rate // 4) :])
    return {
        "rate_hz": rate,
        "channels": channels.shape[1],
        "duration_s": len(audio) / rate,
        "finite": True,
        "integrated_lufs": level if math.isfinite(level) else None,
        "sample_peak_dbfs": _db(peak),
        "guard_peak_dbfs": _db(guard),
        "headroom_db": -20 * math.log10(guard) if guard else None,
        "rms_dbfs": _db(rms),
        "crest_db": _db(peak / rms) if rms else None,
        "first_50ms_peak_dbfs": _db(_peak(audio[: rate // 20])),
        "peak_time_s": int(np.abs(channels).argmax()) // channels.shape[1] / rate,
        "max_step": _peak(np.diff(audio, axis=0)) if len(audio) > 1 else None,
        "last_250ms_rms_dbfs": _db(tail),
        "first_pitch_hint_hz": _pitch(mono, rate),
        "mono_rms_dbfs": _db(_rms(mono)),
        "lr_correlation": correlation,
        "top_decile_power_fraction": float(psd[freq >= 0.45 * rate].sum() / total)
        if total
        else None,
    }


def _read(path: Path) -> tuple[int, np.ndarray]:
    rate, audio = wavfile.read(path)
    if audio.dtype.kind == "u":
        return rate, (audio.astype(np.float64) - 128) / 128
    if audio.dtype.kind == "i":
        # scipy left-justifies 24-bit PCM in an int32 container.
        return rate, audio / float(1 << (audio.itemsize * 8 - 1))
    return rate, audio.astype(np.float64, copy=False)


def _digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _wavs(directory: Path) -> list[Path]:
    return sorted(p for p in directory.iterdir() if p.is_file() and p.suffix.lower() == ".wav")


def _fields(item: dict, names: tuple[str, ...]) -> dict:
    if not isinstance(item, dict) or any(
        not isinstance(item.get(name), str) or not item[name].strip() for name in names
    ):
        raise ValueError(f"provide nonempty strings for {', '.join(names)}")
    return {name: item[name] for name in names}


def _pairs(args: argparse.Namespace) -> list[dict]:
    root = args.source
    if root.is_dir():
        pairs = []
        folders = sorted(p for p in root.iterdir() if p.is_dir())
        for folder in folders or [root]:
            paths = _wavs(folder)
            if len(paths) != 2:
                raise ValueError(f"{folder}: expected exactly two WAVs per pair")
            sources = [
                {"path": str(p.resolve()), "provenance": args.provenance, "rights": args.rights}
                for p in paths
            ]
            pairs.append({**_fields(vars(args), _CONTEXT), "sources": sources})
        return pairs
    manifest = json.loads(root.read_text(encoding="utf-8"))
    pairs = manifest.get("pairs") if isinstance(manifest, dict) else None
    if not isinstance(pairs, list) or not pairs:
        raise ValueError("expected a manifest with a nonempty pairs array")
    result = []
    for pair in pairs:
        info = _fields(pair, _CONTEXT)
        sources = pair.get("sources")
        if not isinstance(sources, list) or len(sources) != 2:
            raise ValueError("expected exactly two sources per pair")
        credits = [_fields(item, _CREDITS) for item in sources]
        for item in credits:
            item["path"] = str((root.parent / item["path"]).resolve())
        result.append({**info, "sources": credits})
    return result


def _trial(pair: dict, folder: Path, number: int, args: argparse.Namespace) -> dict:
    paths = [Path(entry["path"]) for entry in pair["sources"]]
    (rate, first), (other_rate, second) = map(_read, paths)
    if other_rate != rate or first.shape != second.shape:
        raise ValueError(f"match sample rate, frame count and channels first: {paths}")
    takes = [first, second]
    gains = _gains(takes, rate, args.target, args.ceiling)
    items = {}
    for label, take, gain, credit, path in zip(
        "AB", takes, gains, pair["sources"], paths, strict=True
    ):
        out = folder / f"{number:03}-{label}.wav"
        take *= 10 ** (gain["gain_db"] / 20)
        wavfile.write(out, rate, take.astype("<f4"))
        items[label] = {
            **credit,
            **gain,
            "sha256": _digest(path),
            "blind_file": out.name,
            "blind_sha256": _digest(out),
        }
    return {**_fields(pair, _CONTEXT), "rate_hz": rate, "frames": len(first), **items}


def _pack(args: argparse.Namespace) -> None:
    pairs = _pairs(args)
    seed = args.seed if args.seed is not None else secrets.randbits(64)
    rng = random.Random(seed)
    rng.shuffle(pairs)
    output = args.output
    if output.exists() or output.is_symlink():
        raise ValueError(f"choose a new output directory: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    # Don't leave a plausible but incomplete session after a bad trial.
    with TemporaryDirectory(dir=output.parent) as temp:
        pack = Path(temp) / "pack"
        blind, private = pack / "blind", pack / "private"
        blind.mkdir(parents=True)
        private.mkdir(mode=0o700)
        trials = {}
        identity = hashlib.sha256()
        for index, pair in enumerate(pairs, 1):
            rng.shuffle(pair["sources"])
            trial = _trial(pair, blind, index, args)
            trials[f"T{index:03}"] = trial
            for label in "AB":
                identity.update(trial[label]["blind_sha256"].encode())
        tag = f"set-{identity.hexdigest()[:16]}"
        key = {
            "pack": tag,
            "seed": seed,
            "target_lufs": args.target,
            "ceiling_dbfs": args.ceiling,
            "trials": trials,
        }
        (private / "key.json").write_text(json.dumps(key, indent=2) + "\n", encoding="utf-8")
        with (blind / "ratings.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, _COLUMNS)
            writer.writeheader()
            writer.writerows({"pack": tag, "trial": trial} for trial in trials)
        pack.rename(output)


def _report(pack: Path, sheets: list[Path]) -> dict:
    key = json.loads((pack / "private/key.json").read_text(encoding="utf-8"))
    trials = key["trials"]
    judgments = []
    for path in sheets or [pack / "blind/ratings.csv"]:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            if reader.fieldnames != list(_COLUMNS):
                raise ValueError(f"{path}: keep the original ratings header")
            seen = set()
            for row in reader:
                trial = row["trial"]
                if (
                    row["pack"] != key["pack"]
                    or trial not in trials
                    or trial in seen
                    or None in row
                    or None in row.values()
                ):
                    raise ValueError(f"{path}: malformed, duplicate or unrelated row {trial}")
                seen.add(trial)
                for field in _COLUMNS[2:]:
                    row[field] = row[field].strip() or "unknown"
                if any(row[name] not in ("1", "2", "3", "4", "5", "unknown") for name in _SCORES):
                    raise ValueError(f"{path}: rate 1-5 or leave unknown")
                if row["preference"] not in ("A", "B", "tie", "unknown"):
                    raise ValueError(f"{path}: choose A, B, tie or unknown")
                judgments.append(row)
            if seen != trials.keys():
                raise ValueError(f"{path}: keep one row per trial; leave skips blank")
    return {
        "scope": "Descriptive only. A preference is not evidence of general superiority.",
        "trials": trials,
        "ratings": judgments,
        "unknown_preferences": sum(row["preference"] == "unknown" for row in judgments),
    }


def main(argv: Sequence[str] | None = None) -> None:
    """Run a local pack, private report or WAV measurement without playback."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    pack = commands.add_parser("pack", help="prepare blind trials in a new directory")
    pack.add_argument("source", type=Path, help="pairs JSON or folder of two-WAV folders")
    pack.add_argument("output", type=Path)
    pack.add_argument("--seed", type=int, help="private permutation seed; random if omitted")
    pack.add_argument("--target", type=float, default=-23, help="requested LUFS")
    pack.add_argument("--ceiling", type=float, default=-1, help="4x peak guard in dBFS")
    for name in _CONTEXT:
        pack.add_argument(f"--{name}", default="unknown", help="directory mode only")
    pack.add_argument("--provenance", default="internal study", help="directory mode only")
    pack.add_argument("--rights", default="unknown; keep local", help="directory mode only")
    report = commands.add_parser("report", help="print private key and judgments as JSON")
    report.add_argument("pack", type=Path)
    report.add_argument("sheets", type=Path, nargs="*")
    qa = commands.add_parser("qa", help="print WAV measurements as JSON")
    qa.add_argument("source", type=Path, help="one WAV or a directory searched recursively")
    args = parser.parse_args(argv)
    try:
        if args.command == "pack":
            _pack(args)
            return
        if args.command == "report":
            result = _report(args.pack, args.sheets)
        else:
            root = args.source
            paths = sorted(root.rglob("*.[wW][aA][vV]")) if root.is_dir() else [root]
            if not paths:
                raise ValueError(f"no WAVs under {root}")
            result = {}
            for path in paths:
                rate, audio = _read(path)
                if not np.isfinite(audio).all():
                    raise ValueError(f"{path}: non-finite samples")
                result[str(path)] = {"sha256": _digest(path), **measure(audio, rate)}
        print(json.dumps(result, indent=2, allow_nan=False))
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
