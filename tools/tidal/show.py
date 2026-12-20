"""Play an experimental plate in a terminal or export the same half-cell grid."""

import argparse
import json
import os
import select
import subprocess
import sys
import termios
import time
import tty
from pathlib import Path

import numpy as np
from plates import Card, Plates
from scipy.ndimage import gaussian_filter1d

from clangor_visualis_machina.native import Ffplay
from clangor_visualis_machina.viz.encode import SYNC_BEGIN, SYNC_END, FrameEncoder
from clangor_visualis_machina.viz.glyphs import Cells

FPS = 24


def analysis(audio, start, seconds):
    """Compute three smoothed, robust band envelopes for the requested excerpt."""
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-ss",
            str(start),
            "-i",
            str(audio),
            "-t",
            str(seconds),
            "-ac",
            "1",
            "-ar",
            "12000",
            "-f",
            "f32le",
            "-",
        ]
    )
    data = np.frombuffer(raw, "<f4")
    frames = int(seconds * FPS)
    if len(data) < (frames - 1) * 500:
        raise ValueError("excerpt ends after the audio")
    x = np.pad(data, (500, 1000))
    windows = np.lib.stride_tricks.sliding_window_view(x, 1000)[::500][:frames]
    power = np.abs(np.fft.rfft(windows * np.hanning(1000))) ** 2
    bands = np.stack(
        [np.sqrt(power[:, lo:hi].sum(axis=1)) for lo, hi in [(2, 16), (16, 140), (140, 490)]],
        axis=1,
    )
    bands = gaussian_filter1d(bands, 1.7, axis=0)
    lo, hi = np.percentile(bands, [8, 97], axis=0)
    return np.clip((bands - lo) / np.maximum(1e-5, hi - lo), 0, 1)


def cells(img, mono=False):
    """Use the existing CVM encoder. A row holds two vertical samples."""
    rgb = np.asarray(img)
    fg, bg = rgb[::2], rgb[1::2]
    if mono:
        shade = ((fg.astype(float) + bg) @ np.array([0.21, 0.72, 0.07])) / 510
        ramp = np.array([ord(c) - 32 for c in " .:-+=x*#%@"])
        indices = ramp[np.rint(np.sqrt(shade) * 10).astype(int)]
        return Cells("ascii", True, indices.astype(np.uint16), fg, bg)
    return Cells("half", False, np.ones(fg.shape[:2], dtype=np.uint16), fg, bg)


def play(args, scene, levels):
    """Track ffplay elapsed time, skipping late pictures without queuing them."""
    fd = sys.stdin.fileno()
    out = sys.stdout.fileno()
    if not os.isatty(fd) or not os.isatty(out):
        raise ValueError("use a terminal or --raw")
    original = termios.tcgetattr(fd)
    encoder = FrameEncoder("none" if args.mono else "truecolor")
    player = Ffplay(args.audio, args.start)
    marks = []
    old = None
    last = -1
    try:
        tty.setcbreak(fd)
        sys.stdout.write("\x1b[?1049h\x1b[?25l\x1b[?7l")
        sys.stdout.flush()
        while player.proc.poll() is None:
            elapsed = player.position()
            index = int(elapsed * FPS)
            if index >= len(levels):
                break
            w, h = os.get_terminal_size(out)
            if index != last or (w, h) != old:
                before = time.perf_counter()
                w, h = max(1, w), max(1, h)
                img = scene.paint(index / FPS, levels[index], w, h, args.motion)
                frame = encoder.encode(cells(img, args.mono))
                sys.stdout.buffer.write(SYNC_BEGIN + frame + SYNC_END)
                sys.stdout.flush()
                marks.append(
                    (
                        w,
                        h,
                        index,
                        round((time.perf_counter() - before) * 1000, 2),
                        player.proc.pid,
                        round(elapsed, 4),
                    )
                )
                last = index
                old = (w, h)
            delay = max(0, (index + 1) / FPS - player.position())
            if select.select([fd], [], [], delay)[0] and os.read(fd, 1) in (b"q", b"\x1b"):
                break
    finally:
        player.close()
        termios.tcsetattr(fd, termios.TCSADRAIN, original)
        sys.stdout.write("\x1b[0m\x1b[?7h\x1b[?25h\x1b[?1049l")
        sys.stdout.flush()
    if args.log:
        args.log.write_text(json.dumps(marks))


def main():
    """Use a local audio file, a tiny card and optional raw RGB output."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("card", type=Path)
    parser.add_argument("audio", type=Path)
    parser.add_argument("--start", type=float, default=0)
    parser.add_argument("--seconds", type=float, default=16)
    parser.add_argument("--raw", nargs=2, type=int, metavar=("COLUMNS", "ROWS"))
    parser.add_argument("--motion", choices=("full", "reduced", "still"), default="full")
    parser.add_argument("--mono", action="store_true")
    parser.add_argument("--log", type=Path)
    args = parser.parse_args()
    if not (0 <= args.start < 86400 and 0.25 <= args.seconds <= 90):
        parser.error("use a nonnegative offset and 0.25 to 90 seconds")
    scene = Plates(Card.load(args.card))
    levels = analysis(args.audio, args.start, args.seconds)
    if args.raw:
        if sys.stdout.isatty() or not all(1 <= n <= 1024 for n in args.raw) or args.mono:
            parser.error("pipe raw RGB at 1 to 1024 cells per axis to a file or encoder")
        for i, sample in enumerate(levels):
            frame = scene.paint(i / FPS, sample, *args.raw, args.motion)
            sys.stdout.buffer.write(frame.tobytes())
    else:
        play(args, scene, levels)


if __name__ == "__main__":
    main()
