"""Exercise the standalone score window over a real PTY: follow, refuse to seek, close.

Raw-mode entry, key delivery, the clock feed and terminal restoration are real. The player
overlay's PTY test lives in `test_scores_integration.py` with the other shell tests.
"""

from __future__ import annotations

import fcntl
import os
import pty
import struct
import termios
import threading
import time
from pathlib import Path

import pytest

from clangor_visualis_machina.scores import clock, musescore, tui

TRACK = "B-03/A-04/02"
FRAME_END = b"\x1b[?2026l"


def _size(fd: int, rows: int, cols: int) -> None:
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))


class _Script:
    """Drain the PTY and send each key once its expected text has appeared."""

    def __init__(self, master: int, steps: list[tuple[bytes, bytes, int]]) -> None:
        self.master = master
        self.steps = list(steps)
        self.output = bytearray()
        self.marks: list[int] = []
        self.done = threading.Event()

    def run(self) -> None:
        while True:
            try:
                self.output.extend(os.read(self.master, 65536))
            except OSError:
                return
            start = self.marks[-1] if self.marks else 0
            if self.steps and self.output[start:].count(self.steps[0][0]) >= self.steps[0][2]:
                _, key, _ = self.steps.pop(0)
                self.marks.append(len(self.output))
                os.write(self.master, key)
                if not self.steps:
                    self.done.set()


def test_standalone_window_follows_the_clock_over_pty(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A score window follows a published clock, cannot seek, and restores the terminal."""
    monkeypatch.setenv("TERM", "xterm-256color")
    monkeypatch.setenv(musescore.ENV, "off")
    writer = clock.ClockWriter(tmp_path)
    writer.publish(TRACK, 70.0, paused=True, speed=1.0, force=True)
    master, slave = pty.openpty()
    _size(slave, 20, 60)
    original = termios.tcgetattr(slave)
    script = _Script(
        master,
        [
            (b"[22]", b"\r", 1),
            (b"seek from the player", b"q", 1),
        ],
    )
    reader = threading.Thread(target=script.run, daemon=True)
    reader.start()
    rescue = threading.Timer(15, lambda: os.write(master, b"q"))
    rescue.start()
    try:
        with (
            open(slave, "rb", buffering=0, closefd=False) as source,
            open(slave, "w", encoding="utf-8", closefd=False) as target,
        ):
            tui.run_viewer(
                TRACK,
                follow=str(writer.path),
                input_stream=source,
                output_stream=target,
                color_mode="none",
            )
        assert termios.tcgetattr(slave) == original
    finally:
        rescue.cancel()
        writer.close()
        os.close(slave)
        reader.join(timeout=2)
        os.close(master)
    assert script.done.is_set(), bytes(script.output)[-1500:]
    assert b"\x1b[?1049l" in script.output and b"\x1b[?25h" in script.output


def test_window_opened_by_the_player_closes_with_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A score window started with close_with_player exits once the player's feed is gone."""
    monkeypatch.setenv("TERM", "xterm-256color")
    writer = clock.ClockWriter(tmp_path)
    writer.publish(TRACK, 70.0, paused=False, speed=1.0, force=True)
    master, slave = pty.openpty()
    _size(slave, 16, 40)
    output = bytearray()
    closed_player = threading.Event()

    def drain() -> None:
        while True:
            try:
                output.extend(os.read(master, 65536))
            except OSError:
                return
            if b"[22]" in output and not closed_player.is_set():
                closed_player.set()
                writer.close()  # the player quits

    reader = threading.Thread(target=drain, daemon=True)
    reader.start()
    rescue = threading.Timer(10, lambda: os.write(master, b"q"))
    rescue.start()
    try:
        with (
            open(slave, "rb", buffering=0, closefd=False) as source,
            open(slave, "w", encoding="utf-8", closefd=False) as target,
        ):
            started = time.monotonic()
            code = tui.run_viewer(
                None,
                follow=str(writer.path),
                input_stream=source,
                output_stream=target,
                color_mode="none",
                close_with_player=True,
            )
            took = time.monotonic() - started
    finally:
        rescue.cancel()
        os.close(slave)
        reader.join(timeout=2)
        os.close(master)
    assert code == 0 and closed_player.is_set() and took < 5
    assert b"\x1b[?1049l" in output
