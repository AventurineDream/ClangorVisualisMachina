"""Record the real player on a virtual clock, one shot at a time, as video frames.

A shot runs the actual `play_native`, `run_library` or `run_commission` against a
pseudo-terminal whose size, keys and clock the trailer controls:

- Time is virtual. `time.monotonic` returns the shot's clock, and a `select` on
  the main thread advances it by the timeout instead of waiting, so every frame
  lands on the player's own 1/30 s grid however slowly this machine renders.
- Audio is a stand-in whose `time-pos` follows that clock from a chosen media
  position. The trailer cuts the same seconds from the same file for the mix, so
  picture and sound are in sync by construction.
- Keys are written to the terminal at scheduled times. The terminal answers the
  kitty keyboard query the way kitty does, so play-along gets explicit key
  releases and held notes last exactly as scripted.
- Play-along notes go to a recorder instead of the synthesizer process; `audio`
  renders them offline with the same synthesizer.

The bytes the player writes are replayed into `vt.Screen` and rasterized frame by
frame. Run as ``python capture.py SPEC.json`` in its own process: the patches are
process-wide. Side effects: creates the output video and a JSON sidecar.
"""

from __future__ import annotations

import contextlib
import fcntl
import json
import os
import pty
import select
import struct
import subprocess
import sys
import termios
import threading
import time
import tty
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

from vt import Rasterizer, Screen

FPS = 30
_START = 1000.0  # virtual seconds at shot start; any positive origin works
_REAL_SELECT = select.select
_REAL_MONOTONIC = time.monotonic

# Named keys in shot scripts. Letters and digits are sent as typed.
_LEGACY = {
    "tab": "\t",
    "esc": "\x1b",
    "enter": "\r",
    "space": " ",
    "backspace": "\x7f",
    "up": "\x1b[A",
    "down": "\x1b[B",
    "right": "\x1b[C",
    "left": "\x1b[D",
}
_KITTY_NAMED = {"tab": 9, "esc": 27, "enter": 13, "space": 32, "backspace": 127}
_KITTY_ARROWS = {"up": "A", "down": "B", "right": "C", "left": "D"}


def key_bytes(name: str, *, kitty: bool, release: bool = False, shift: bool = False) -> bytes:
    """Encode one key as a terminal would send it.

    Args:
        name: A named key (``tab``, ``left``…) or a single character.
        kitty: Use the kitty keyboard protocol (play-along is open).
        release: Send the key's release; only meaningful under kitty.
        shift: Hold Shift (play-along accents a note).

    Returns:
        The bytes to write to the terminal's input.
    """
    if not kitty:
        if release:
            return b""
        return _LEGACY.get(name, name.upper() if shift else name).encode()
    event = ":3" if release else ""
    mods = 2 if shift else 1
    suffix = f";{mods}{event}" if (event or shift) else ""
    if name in _KITTY_ARROWS:
        return f"\x1b[1;{mods}{event}{_KITTY_ARROWS[name]}".encode()
    code = _KITTY_NAMED.get(name, ord(name) if len(name) == 1 else 0)
    return f"\x1b[{code}{suffix}u".encode()


class CaptureDone(BaseException):
    """Raised on the player's thread once the shot's deadline has passed.

    A BaseException, so the player's own error handling does not swallow it while
    its ``finally`` blocks still restore the terminal.
    """


@dataclass
class Clock:
    """The shot's virtual time and its schedule of terminal input.

    Attributes:
        now: Current virtual time in seconds.
        events: Pending ``(time, bytes)`` input, sorted by time.
        master: Pseudo-terminal master descriptor that input is written to.
    """

    now: float = _START
    events: list[tuple[float, bytes]] = field(default_factory=list)
    master: int = -1
    deadline: float = float("inf")

    def schedule(self, at: float, data: bytes) -> None:
        """Queue input for virtual time `at`."""
        if data:
            self.events.append((at, data))
            self.events.sort(key=lambda item: item[0])

    def select(self, rlist, wlist, xlist, timeout=None):
        """`select.select` for the player's main thread on virtual time.

        Due input is written and the call returns once it is readable; otherwise
        the clock jumps by `timeout` and the call only polls. Other threads (the
        play-along key reader) keep real `select`, since they block on input.
        """
        if threading.current_thread() is not threading.main_thread() or timeout is None:
            return _REAL_SELECT(rlist, wlist, xlist, timeout)
        if self.now > self.deadline:
            raise CaptureDone
        if self.events and self.events[0][0] <= self.now + timeout:
            at, data = self.events.pop(0)
            self.now = max(self.now, at)
            os.write(self.master, data)
            # Give the reader thread, if any, real time to take the key.
            return _REAL_SELECT(rlist, wlist, xlist, 0.04)
        self.now += timeout
        return _REAL_SELECT(rlist, wlist, xlist, 0)

    def monotonic(self) -> float:
        """Virtual `time.monotonic`."""
        return self.now


class FakePlayer:
    """Audio stand-in whose position follows the virtual clock.

    Args:
        clock: Shot clock.
        offset: Movement start within the media file, in seconds.
        start: Movement-relative position at the moment the player opens.
    """

    def __init__(self, clock: Clock, offset: float, start: float) -> None:
        self.clock = clock
        self.base = offset + start
        self.anchor = clock.now
        self.speed = 1.0
        self.paused = False
        self.opened_at = clock.now

    def _position(self) -> float:
        if self.paused:
            return self.base
        return self.base + (self.clock.now - self.anchor) * self.speed

    def get(self, name: str) -> Any:
        """Answer mpv-style property reads; only ``time-pos`` is used."""
        return self._position() if name == "time-pos" else None

    def seek(self, seconds: float) -> None:
        """Jump to an absolute media position."""
        self.base, self.anchor = seconds, self.clock.now

    def set_pause(self, paused: bool) -> None:
        """Hold or release the position."""
        if paused != self.paused:
            self.base, self.anchor = self._position(), self.clock.now
            self.paused = paused

    def set_speed(self, rate: float) -> None:
        """Change the forward rate."""
        self.base, self.anchor = self._position(), self.clock.now
        self.speed = rate

    def close(self) -> None:
        """Nothing to release."""


class RecordingEngine:
    """Stand-in for the play-along synthesizer process that logs its events.

    Args:
        clock: Shot clock, stamped on every event.
        log: Shared list receiving ``[time, event]`` pairs.
    """

    status = "ready"
    sink = "trailer"
    ready = True
    failed = False

    def __init__(self, clock: Clock, log: list) -> None:
        self.clock = clock
        self.log = log

    def send(self, event: dict[str, Any]) -> None:
        """Record one protocol event at the current virtual time."""
        self.log.append([self.clock.now, event])

    def close(self) -> None:
        """Nothing to stop."""


class Sink:
    """Terminal output stand-in: timestamps every write and answers queries.

    Args:
        clock: Shot clock.
    """

    def __init__(self, clock: Clock) -> None:
        self.clock = clock
        self.chunks: list[tuple[float, bytes]] = []
        sink = self

        class _Binary:
            def write(self, data: bytes) -> int:
                sink.record(bytes(data))
                return len(data)

            def flush(self) -> None:
                pass

        self.buffer = _Binary()

    def record(self, data: bytes) -> None:
        """Keep one write and reply to a kitty keyboard query as kitty would."""
        self.chunks.append((self.clock.now, data))
        if b"\x1b[?u" in data:
            # Flags pushed by the player: disambiguate, events, alternates, all keys.
            os.write(self.clock.master, b"\x1b[?15u")

    def write(self, text: str) -> int:
        """Text-mode write (library and commission pages)."""
        self.record(text.encode("utf-8"))
        return len(text)

    def flush(self) -> None:
        """Writes are already recorded."""

    def isatty(self) -> bool:
        """Claim a terminal so the player enables its interactive features."""
        return True


def _open_terminal(cols: int, rows: int, width: int, height: int) -> tuple[int, int]:
    master, slave = pty.openpty()
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, width, height))
    tty.setraw(slave)
    return master, slave


def _drain(master: int, stop: threading.Event) -> None:
    """Discard terminal echo so the master never fills."""
    while not stop.is_set():
        ready, _, _ = _REAL_SELECT([master], [], [], 0.05)
        if ready:
            try:
                os.read(master, 65536)
            except OSError:
                return


def _schedule_keys(clock: Clock, keys: list, origin: float) -> None:
    """Queue a shot's scripted keys relative to the capture window's start.

    Each key is ``[time, name]`` or ``[time, name, hold]``. With a hold, the
    press and its release are sent under the kitty protocol (play-along notes);
    otherwise a plain press is sent. ``shift:`` before a name accents it.
    """
    for item in keys:
        at, name = float(item[0]), str(item[1])
        hold = float(item[2]) if len(item) > 2 else None
        shift = name.startswith("shift:")
        name = name.removeprefix("shift:")
        if hold is None:
            clock.schedule(origin + at, key_bytes(name, kitty=False, shift=shift))
        else:
            clock.schedule(origin + at, key_bytes(name, kitty=True, shift=shift))
            clock.schedule(
                origin + at + hold, key_bytes(name, kitty=True, release=True, shift=shift)
            )


def _install(clock: Clock) -> None:
    time.monotonic = clock.monotonic
    select.select = clock.select


def run(spec: dict[str, Any]) -> dict[str, Any]:
    """Capture one shot described by `spec` and write its video and sidecar.

    Args:
        spec: Shot description: ``kind`` (play, library, commission), terminal
            ``cols``/``rows``, ``cell`` pixel size, ``theme``, ``album``/``track``/
            ``media`` for playback, ``preroll`` and ``duration`` seconds, ``keys``
            (full screen is the ``f`` key, sent during the preroll), ``motion``, and
            ``out`` (video path; the sidecar is written beside it as ``.meta.json``).

    Returns:
        Metadata: frames written, the media position at the window start, and
        recorded play-along events relative to the window start.
    """
    os.environ["TERM"] = spec.get("term", "xterm-kitty")
    os.environ.pop("AAV_GLYPHS", None)
    os.environ.pop("AAV_THEME", None)
    from clangor_visualis_machina import native
    from clangor_visualis_machina.catalog import ALBUMS, CatalogEntry
    from clangor_visualis_machina.palette import builtin_palettes
    from clangor_visualis_machina.playalong import session as playalong_session
    from clangor_visualis_machina.releases import load_catalog
    from clangor_visualis_machina.themes import find_theme

    cols, rows = spec["cols"], spec["rows"]
    cell_w, cell_h = spec["cell"]
    width, height = cols * cell_w, rows * cell_h
    clock = Clock()
    master, slave = _open_terminal(cols, rows, width, height)
    clock.master = master
    stop = threading.Event()
    threading.Thread(target=_drain, args=(master, stop), daemon=True).start()
    sink = Sink(clock)
    events: list = []
    theme = find_theme(spec.get("theme", "steampunk"))
    palette = theme.palette if theme else builtin_palettes()[0]
    preroll = float(spec.get("preroll", 0.0))
    duration = float(spec["duration"])
    opened: list[FakePlayer] = []

    albums = {album.asset: album for album in ALBUMS}
    for name, release in load_catalog().items():
        albums.setdefault(name, release.album)

    def playalong_factory(*_args: Any, **_kwargs: Any) -> Any:
        return playalong_session.PlayAlong(
            path=None,
            engine_factory=lambda: RecordingEngine(clock, events),
            clock=clock.monotonic,
        )

    warmed: dict[str, Any] = {}
    real_extract = native.extract_album

    def extract(asset: str, *args: Any, **kwargs: Any) -> Any:
        if asset not in warmed:
            warmed[asset] = real_extract(asset, *args, **kwargs)
        return warmed[asset]

    def warm(asset: str, numbers: list[int]) -> None:
        # Analysis finishes before the clock starts, so no frame waits on it.
        album = extract(asset)
        for number in numbers:
            native.movement_signals(album, number - 1)

    native.extract_album = extract
    native.PlayAlong = playalong_factory
    media = float(spec.get("media", 0.0))

    def player(_path: Path, offset: float) -> FakePlayer:
        # The first movement opens at `media - preroll`; later ones from their start.
        start = media - preroll if not opened else 0.0
        made = FakePlayer(clock, offset, start)
        opened.append(made)
        return made

    native._player_for = player
    if spec.get("album"):
        warm(spec["album"], [int(spec.get("track", 1)), *spec.get("warm", [])])
    for asset, numbers in spec.get("warm_albums", {}).items():
        warm(asset, numbers)
    _install(clock)
    origin = clock.now + preroll
    _schedule_keys(clock, spec.get("keys", []), origin)
    clock.deadline = origin + duration + 1.0

    with open(slave, "rb", buffering=0, closefd=False) as source, contextlib.suppress(CaptureDone):
        if spec["kind"] == "play":
            album = albums[spec["album"]]
            entries = [CatalogEntry(album, track) for track in album.tracks]
            entry = entries[int(spec.get("track", 1)) - 1]
            cycle = [palette]

            def on_theme() -> Any:
                from clangor_visualis_machina.themes import next_theme, theme_cycle

                cycle[0] = next_theme(cycle[0], theme_cycle(palette))
                return cycle[0]

            native.play_native(
                entry,
                entries,
                palette,
                spec.get("color", "truecolor"),
                motion=spec.get("motion", "full"),
                glyphs=spec.get("glyphs", "auto"),
                input_stream=source,
                output_stream=sink,
                player_factory=player,
                on_theme=on_theme,
                playalong=playalong_factory(),
            )
        elif spec["kind"] == "library":
            from clangor_visualis_machina.library import run_library

            run_library(
                palette,
                spec.get("color", "truecolor"),
                input_stream=source,
                output_stream=sink,
                prefer_saved_theme=False,
            )
        elif spec["kind"] == "commission":
            from clangor_visualis_machina.commission import run_commission

            run_commission(
                Path(spec["root"]),
                palette,
                spec.get("color", "truecolor"),
                input_stream=source,
                output_stream=sink,
            )
        else:
            raise ValueError(f"unknown shot kind {spec['kind']!r}")
    stop.set()
    time.monotonic = _REAL_MONOTONIC
    select.select = _REAL_SELECT
    os.close(slave)
    if spec["kind"] == "play" and opened:
        # The window starts `preroll` after the first movement opened.
        origin = opened[0].opened_at + preroll
    frames = _encode(sink.chunks, origin, duration, spec)
    meta = {
        "frames": frames,
        "media": media,
        "playalong": [[at - origin, event] for at, event in events],
        "cols": cols,
        "rows": rows,
    }
    Path(spec["out"]).with_suffix(".meta.json").write_text(json.dumps(meta), encoding="utf-8")
    return meta


def _encode(chunks: list, origin: float, duration: float, spec: dict[str, Any]) -> int:
    """Replay recorded output into the emulator and pipe frames to ffmpeg.

    Frame k shows every write made up to half a frame after ``origin + k/fps``,
    at the spec's ``fps`` (the trailer's frame rate; 30 when absent).
    """
    fps = int(spec.get("fps", FPS))
    cols, rows = spec["cols"], spec["rows"]
    cell_w, cell_h = spec["cell"]
    screen = Screen(cols, rows)
    raster = Rasterizer(cell_w, cell_h, font_scale=spec.get("font_scale", 0.8))
    count = round(duration * fps)
    out = Path(spec["out"])
    out.parent.mkdir(parents=True, exist_ok=True)
    encoder = subprocess.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{cols * cell_w}x{rows * cell_h}",
            "-r",
            str(fps),
            "-i",
            "-",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "10",
            "-pix_fmt",
            "yuv444p",
            str(out),
        ],
        stdin=subprocess.PIPE,
    )
    assert encoder.stdin is not None
    index = 0
    for frame in range(count):
        due = origin + frame / fps + 0.5 / fps
        while index < len(chunks) and chunks[index][0] <= due:
            screen.feed(chunks[index][1])
            index += 1
        encoder.stdin.write(np.ascontiguousarray(raster.render(screen)).tobytes())
    encoder.stdin.close()
    if encoder.wait() != 0:
        raise RuntimeError(f"ffmpeg failed writing {out}")
    if raster.missing:
        print(f"{out.name}: no font glyph for {sorted(raster.missing)}", file=sys.stderr)
    return count


if __name__ == "__main__":
    started = _REAL_MONOTONIC()
    result = run(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")))
    print(
        json.dumps({"frames": result["frames"], "seconds": round(_REAL_MONOTONIC() - started, 1)})
    )
