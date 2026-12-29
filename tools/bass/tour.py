"""Render a loudness-matched preset tour and three right/left hand studies."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
from bass import CARD, phrase, read, render
from play import RATE, measure
from scipy.io import wavfile

ORDER = ("hinge", "velvet", "anchor", "copper", "wire", "forge", "glass")
STUDIES = ("contact", "gestures", "extended")


def mp3(out, name, audio):
    """Produce a phone preview without changing the WAV master."""
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-n",
            "-f",
            "f32le",
            "-ar",
            str(RATE),
            "-ac",
            "1",
            "-i",
            "-",
            "-c:a",
            "libmp3lame",
            "-b:a",
            "192k",
            "-id3v2_version",
            "3",
            "-metadata",
            f"title=CVM Bass · {name.title()}",
            "-metadata",
            "comment=Second Astra / physical strings by Vincent and their Astra",
            str(out / f"{name}.mp3"),
        ],
        input=audio.astype("<f4").tobytes(),
        check=True,
    )


def main():
    """Keep all seven takes at one listening level with separate raw values."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    out = parser.parse_args().output
    if out.resolve().is_relative_to(CARD.parents[2]):
        parser.error("use a directory outside the worktree")
    out.mkdir(parents=True, exist_ok=False)
    raw = {}
    data = read(CARD.with_name("range.toml"))
    levels = {}
    for name in (*ORDER, *STUDIES):
        take = (
            phrase(**data, preset=name)
            if name in ORDER
            else phrase(**read(CARD.with_name(name + ".toml")))
        )
        x = render(take, RATE)
        raw[name] = x
        lufs, peak = measure(x, RATE)
        levels[name] = dict(
            raw_lufs=lufs,
            raw_dbtp=peak,
            sha256_f64le=hashlib.sha256(x.astype("<f8").tobytes()).hexdigest(),
        )
        wavfile.write(out / f"{name}-dry.wav", RATE, x.astype(np.float32))
        print(name, lufs, peak, flush=True)
    target = min(-23, *(levels[n]["raw_lufs"] - levels[n]["raw_dbtp"] - 2 for n in ORDER))
    montage = []
    for name, x in raw.items():
        level = levels[name]
        desired = target if name in ORDER else -23
        gain = min(desired - level["raw_lufs"], -2 - level["raw_dbtp"])
        y = x * 10 ** (gain / 20)
        lufs, peak = measure(y, RATE)
        # Recheck after gain because a quiet decay can cross the BS.1770 gate.
        if name in ORDER and abs(lufs - target) > 0.03:
            gain += min(target - lufs, -2 - peak)
            y = x * 10 ** (gain / 20)
            lufs, peak = measure(y, RATE)
        level.update(gain_db=gain, lufs=lufs, dbtp=peak)
        wavfile.write(out / f"{name}.wav", RATE, y.astype(np.float32))
        mp3(out, name, y)
        if name in ORDER:
            montage.append(np.pad(y, (0, 6 * RATE - len(y))))
    mp3(out, "seven-basses", np.concatenate(montage))
    (out / "levels.json").write_text(json.dumps(levels, indent=2) + "\n")


if __name__ == "__main__":
    main()
