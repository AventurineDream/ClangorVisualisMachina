"""Assemble the trailer's frames from the captures and encode the master.

Captures are decoded once, in order. A synced shot shows the capture frame for
its record's read-head, so a tape-stop slows the picture with the sound and a
scratch shakes it back and forth; a small back-buffer serves those steps
backwards. UI shots sit in a window over a blurred, darkened fill of
themselves, and the end card's scene is dimmed under its text. The frames
are piped to ffmpeg, which burns in the ASS text and muxes the mix.
"""

from __future__ import annotations

import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter
from plan import Plan, Shot, read_head, shot_span

_KEEP = 32  # frames kept behind the read position for scratches
_FILL_DIM, _CARD_DIM = 0.42, 0.5


class Reader:
    """Decode one capture front to back, keeping recent frames.

    Args:
        path: The capture video.
        width: Its frame width.
        height: Its frame height.
    """

    def __init__(self, path: Path, width: int, height: int):
        self.width, self.height = width, height
        self.size = width * height * 3
        self.process = subprocess.Popen(
            ["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,  # closing a finished shot early breaks its pipe
        )
        self.frames: dict[int, np.ndarray] = {}
        self.decoded = 0
        self.done = False

    def get(self, index: int) -> np.ndarray:
        """Return frame `index`, clamped to the frames the capture holds."""
        index = max(0, index)
        while not self.done and self.decoded <= index:
            assert self.process.stdout is not None
            data = self.process.stdout.read(self.size)
            if len(data) < self.size:
                self.done = True
                break
            self.frames[self.decoded] = np.frombuffer(data, np.uint8).reshape(
                self.height, self.width, 3
            )
            self.frames.pop(self.decoded - _KEEP, None)
            self.decoded += 1
        if index in self.frames:
            return self.frames[index]
        return self.frames[min(self.frames, key=lambda held: abs(held - index))]

    def close(self) -> None:
        """Stop the decoder."""
        if self.process.stdout is not None:
            self.process.stdout.close()
        self.process.wait()


@dataclass(frozen=True)
class Placed:
    """A shot's capture and where it shows on the timeline.

    Attributes:
        shot: The shot.
        path: Its capture video.
        size: Capture ``(width, height)``.
        start: First trailer second on screen.
        end: Trailer second it leaves.
        media0: Media position of the capture's first frame (synced shots).
        fade_s: Seconds the shot fades in over the one before it.
    """

    shot: Shot
    path: Path
    size: tuple[int, int]
    start: float
    end: float
    media0: float
    fade_s: float


def placements(
    plan: Plan, captures: dict[int, tuple[Path, float]], sizes: dict[str, tuple[int, int]]
) -> list[Placed]:
    """Place each captured shot on the timeline.

    Args:
        plan: The edit.
        captures: Shot index to ``(capture path, media at its first frame)``.
        sizes: Capture size for ``scene`` and ``ui`` shots.

    Returns:
        Placements in shot order.
    """
    placed = []
    for index, shot in enumerate(plan.shots):
        segment = plan.segment(shot.segment)
        start, end = shot_span(plan, shot)
        fade = segment.enter_s if segment.enter == "crossfade" and start < shot.start else 0.0
        geometry = "scene" if shot.kind in ("scene", "endcard") else "ui"
        path, media0 = captures[index]
        placed.append(Placed(shot, path, sizes[geometry], start, end, media0, fade))
    return placed


def _cover(image: np.ndarray, width: int, height: int) -> np.ndarray:
    """Blur and scale a frame to cover the canvas, as a soft backdrop."""
    small = Image.fromarray(image).resize(
        (max(1, image.shape[1] // 24), max(1, image.shape[0] // 24)), Image.BOX
    )
    scale = max(width / small.width, height / small.height)
    grown = small.resize(
        (round(small.width * scale) + 1, round(small.height * scale) + 1), Image.BILINEAR
    )
    left, top = (grown.width - width) // 2, (grown.height - height) // 2
    return np.asarray(grown.crop((left, top, left + width, top + height)))


def _frame(
    place: Placed, image: np.ndarray, canvas: tuple[int, int], ui_at: tuple[int, int]
) -> np.ndarray:
    """Fit one capture frame to the canvas for its shot kind."""
    width, height = canvas
    if place.shot.kind == "scene":
        return image
    if place.shot.kind == "endcard":
        soft = Image.fromarray(image).filter(ImageFilter.GaussianBlur(4))
        return (np.asarray(soft).astype(np.float32) * _CARD_DIM).astype(np.uint8)
    if image.shape[1] == width and image.shape[0] == height:
        return image
    out = (_cover(image, width, height).astype(np.float32) * _FILL_DIM).astype(np.uint8)
    x, y = ui_at
    h, w = image.shape[:2]
    shadow = 14
    out[y + shadow : y + h + shadow, x + shadow : x + w + shadow] //= 3
    out[y : y + h, x : x + w] = image
    return out


def compose(
    plan: Plan,
    placed: list[Placed],
    canvas: tuple[int, int],
    ui_at: tuple[int, int],
    write: Callable[[bytes], None],
) -> int:
    """Build every frame of the master and hand each to `write`.

    Args:
        plan: The edit.
        placed: Shots on the timeline.
        canvas: ``(width, height)``.
        ui_at: Top-left of the UI window.
        write: Receives raw RGB frames in order.

    Returns:
        Frames written.
    """
    fps = int(plan.config["trailer"]["fps"])
    total = round(float(plan.config["trailer"]["duration"]) * fps)
    readers: dict[int, Reader] = {}
    last = None
    for frame in range(total):
        t = frame / fps
        active = [index for index, place in enumerate(placed) if place.start <= t < place.end]
        if not active:
            if last is None:
                raise RuntimeError(f"no picture at {t:.2f} s")
            write(last)
            continue
        layers = []
        for index in active:
            place = placed[index]
            if index not in readers:
                readers[index] = Reader(place.path, *place.size)
            segment = plan.segment(place.shot.segment)
            if place.shot.synced:
                media = float(read_head(segment, np.array([t]))[0])
                at = round((media - place.media0) * fps)
            else:
                at = round((t - place.start) * fps)
            layers.append((place, _frame(place, readers[index].get(at), canvas, ui_at)))
        image = layers[0][1]
        for place, layer in layers[1:]:
            alpha = 1.0 if place.fade_s <= 0 else min(1.0, (t - place.start) / place.fade_s)
            image = (
                image.astype(np.float32) * (1 - alpha) + layer.astype(np.float32) * alpha
            ).astype(np.uint8)
        last = np.ascontiguousarray(image).tobytes()
        write(last)
        for index in [index for index in readers if placed[index].end <= t]:
            readers.pop(index).close()
    for reader in readers.values():
        reader.close()
    return total


def encode(
    plan: Plan,
    placed: list[Placed],
    canvas: tuple[int, int],
    ui_at: tuple[int, int],
    ass: Path,
    mix: Path,
    out: Path,
) -> None:
    """Encode one master: H.264 picture with burned-in text, AAC sound.

    Args:
        plan: The edit.
        placed: Shots on the timeline.
        canvas: ``(width, height)``.
        ui_at: Top-left of the UI window.
        ass: Text to burn in.
        mix: Mastered mix (WAV).
        out: Output MP4.
    """
    fps = int(plan.config["trailer"]["fps"])
    duration = float(plan.config["trailer"]["duration"])
    width, height = canvas
    command = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24"]
    command += ["-s", f"{width}x{height}", "-r", str(fps), "-i", "-", "-i", str(mix)]
    command += ["-vf", f"ass={ass}", "-map", "0:v", "-map", "1:a"]
    command += ["-c:v", "libx264", "-preset", "slow", "-crf", "17", "-profile:v", "high"]
    command += ["-pix_fmt", "yuv420p", "-color_primaries", "bt709", "-color_trc", "bt709"]
    command += ["-colorspace", "bt709", "-c:a", "aac", "-b:a", "256k", "-ar", "48000"]
    command += ["-t", f"{duration:.3f}", "-movflags", "+faststart", str(out)]
    encoder = subprocess.Popen(command, stdin=subprocess.PIPE)
    assert encoder.stdin is not None
    compose(plan, placed, canvas, ui_at, encoder.stdin.write)
    encoder.stdin.close()
    if encoder.wait() != 0:
        raise RuntimeError(f"ffmpeg failed writing {out}")
