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
from scorelight import playhead, read_events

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


def picture(args, scene, levels, index, w, h):
    """Use the same time base for frame preview, terminal and movie."""
    at = index / FPS
    return scene.paint(at, levels[index], w, h, args.motion, playhead(args.events, args.start + at))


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
                img = picture(args, scene, levels, index, w, h)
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
            if select.select([fd], [], [], delay)[0]:
                key = os.read(fd, 1)
                if key in (b"q", b"\x1b"):
                    break
                if key == b"r":
                    try:
                        fresh = Plates(Card.load(args.card))
                    except (OSError, ValueError):
                        continue
                    scene = fresh
                    last = -1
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
    parser.add_argument("card", type=Path, nargs="?")
    parser.add_argument("--presets", action="store_true", help="list lights and palettes")
    parser.add_argument(
        "--save-symbol", metavar="NAME", help="copy a local symbol with its dependencies"
    )
    parser.add_argument(
        "--symbols", action="store_true", help="list reusable local artwork and credits"
    )
    parser.add_argument(
        "--new", metavar="LIGHT", nargs="+", help="start a card with one or more lights"
    )
    parser.add_argument("--palette", help="palette for --new")
    parser.add_argument("--out", type=Path, help="new TOML card for --save-symbol or --new")
    parser.add_argument("--credit", help="add an attribution line to the new card")
    parser.add_argument("audio", type=Path, nargs="?")
    parser.add_argument("--check", action="store_true", help="validate a drawing without audio")
    parser.add_argument("--start", type=float, default=0)
    parser.add_argument("--seconds", type=float, default=16)
    parser.add_argument("--raw", nargs=2, type=int, metavar=("COLUMNS", "ROWS"))
    parser.add_argument("--motion", choices=("full", "reduced", "still"), default="full")
    parser.add_argument("--mono", action="store_true")
    parser.add_argument("--log", type=Path)
    parser.add_argument("--events", type=Path, help="optional member cues from cues.py")
    parser.add_argument(
        "--frame", type=float, help="write one frame at this local second with --png"
    )
    parser.add_argument("--png", type=Path)
    args = parser.parse_args()
    if args.presets:
        from shelf import inventory

        inventory()
        return
    if args.new:
        from shelf import start_card

        if not args.out or args.card or args.save_symbol or args.credit or args.symbols:
            parser.error("use --new LIGHT ... --out new.toml with optional --palette")
        try:
            start_card(args.new, args.palette or "ion", args.out)
        except (ValueError, OSError) as exc:
            parser.error(str(exc))
        return
    if args.palette:
        parser.error("--palette needs --new")
    if not args.card:
        parser.error("supply a TOML card or --presets")
    if bool(args.save_symbol) != bool(args.out) or (args.credit and not args.out):
        parser.error("use --save-symbol NAME --out new.toml and optional --credit")
    try:
        args.events = read_events(args.events)
        scene = Plates(Card.load(args.card))
        if args.symbols:
            from shelf import list_symbols

            list_symbols(args.card)
            return
        if args.save_symbol:
            from shelf import save_symbol

            save_symbol(args.card, args.save_symbol, args.out, args.credit)
            return
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    if args.check:
        print(f"{args.card} OK")
        return
    if not (0 <= args.start < 86400 and 0.25 <= args.seconds <= 90):
        parser.error("use a nonnegative offset and 0.25 to 90 seconds")
    if args.audio is None:
        if args.frame is None:
            parser.error(
                "give an audio file for playback or use --frame and --png for a silent preview"
            )
        levels = np.zeros((int(args.seconds * FPS), 3))
    else:
        levels = analysis(args.audio, args.start, args.seconds)
    if args.frame is not None or args.png:
        if (
            args.frame is None
            or not args.png
            or args.raw
            or args.mono
            or not 0 <= args.frame < len(levels) / FPS
        ):
            parser.error("give --png and --frame within the excerpt, without --raw or --mono")
        image = picture(args, scene, levels, int(args.frame * FPS), 640, 180)
        with args.png.open("xb") as f:
            image.save(f, format="PNG")
        return
    if args.raw:
        if sys.stdout.isatty() or not all(1 <= n <= 1024 for n in args.raw) or args.mono:
            parser.error("pipe raw RGB at 1 to 1024 cells per axis to a file or encoder")
        for i in range(len(levels)):
            frame = picture(args, scene, levels, i, *args.raw)
            sys.stdout.buffer.write(frame.tobytes())
    else:
        play(args, scene, levels)


if __name__ == "__main__":
    main()
