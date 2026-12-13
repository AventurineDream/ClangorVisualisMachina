"""Play along inside native playback over a real PTY: Tab in, play, Escape out, q back."""

from __future__ import annotations

import fcntl
import json
import os
import pty
import struct
import termios
import threading
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import pyte
import pytest

from clangor_visualis_machina.catalog import Album, CatalogEntry, Track
from clangor_visualis_machina.library import _TTY
from clangor_visualis_machina.native import NativeAlbum, TrackData, play_native
from clangor_visualis_machina.palette import builtin_palettes
from clangor_visualis_machina.playalong.session import PlayAlong
from clangor_visualis_machina.tty import FOCUS_OFF, FOCUS_ON, KITTY_POP, KITTY_PUSH
from clangor_visualis_machina.viz.audio import analyze


class Engine:
    """Synthesizer double that records what play-along sends it."""

    status = "ready"
    failed = False

    def __init__(self) -> None:
        self.events: list[dict[str, Any]] = []
        self.closed = False

    def send(self, event: dict[str, Any]) -> None:
        """Record one engine command."""
        self.events.append(event)

    def close(self) -> None:
        """Note that the session shut the engine down."""
        self.closed = True


class Player:
    """mpv double with a fixed clock that records pauses."""

    def __init__(self) -> None:
        self.paused: list[bool] = []
        self.closed = False

    def get(self, _name: str) -> float:
        """Report a fixed playback position."""
        return 0.1

    def seek(self, _seconds: float) -> None:
        """Ignore seeks; the clock is fixed."""

    def set_pause(self, paused: bool) -> None:
        """Record a pause or resume."""
        self.paused.append(paused)

    def close(self) -> None:
        """Note that playback closed the player."""
        self.closed = True


def _session(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    script: list[tuple[float, bytes | Callable[[bytes], bytes]]],
    *,
    size: tuple[int, int] = (30, 100),
    tracks: int = 1,
) -> tuple[str, bytes, list[Engine], list[Player], Path]:
    """Play a fake Nurse Log movement, typing `script` as (delay, bytes) steps.

    A step may instead give a function of the output so far, for input that
    depends on the screen, such as a click on a hint.
    """
    monkeypatch.setenv("TERM", "xterm-256color")
    master, slave = pty.openpty()
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", *size, 0, 0))
    original = termios.tcgetattr(slave)
    listed = tuple(
        Track(number=n, title=f"Movement {n}", start_s=(n - 1) * 30) for n in range(1, tracks + 1)
    )
    album = Album(
        artist="Nurse Log",
        band="Nurse Log",
        title="PTY album",
        duration_s=60,
        asset="nurse-log-ground-moves-anyway.html.gz",
        tracks=listed,
    )
    entries = [CatalogEntry(album, track) for track in listed]
    score = {"events": {}, "duration": 60.0, "key": {"name": "D dorian"}}
    extracted = NativeAlbum(
        tuple(TrackData(tmp_path / "fake.mp3", scene="root", score=score) for _ in range(tracks)),
        "forest",
    )
    features = analyze(np.zeros((2205, 2), dtype=np.float32))
    monkeypatch.setattr("clangor_visualis_machina.native.extract_album", lambda *_a: extracted)
    monkeypatch.setattr("clangor_visualis_machina.native.load_features", lambda *_a: features)
    engines: list[Engine] = []
    players: list[Player] = []

    def engine() -> Engine:
        engines.append(Engine())
        return engines[-1]

    def player(*_args: Any) -> Player:
        players.append(Player())
        return players[-1]

    settings = tmp_path / "playalong.json"
    along = PlayAlong(path=settings, engine_factory=engine)
    output = bytearray()

    def drain() -> None:
        while True:
            try:
                output.extend(os.read(master, 65536))
            except OSError:
                return

    def type_script() -> None:
        deadline = time.monotonic() + 10
        while b"PLAYING" not in output and time.monotonic() < deadline:
            time.sleep(0.02)
        for delay, step in script:
            time.sleep(delay)
            os.write(master, step(bytes(output)) if callable(step) else step)

    rescue = threading.Timer(20, lambda: os.write(master, b"\x1b[99;5u\x03"))
    threading.Thread(target=drain, daemon=True).start()
    threading.Thread(target=type_script, daemon=True).start()
    rescue.start()
    try:
        with (
            open(slave, "rb", buffering=0, closefd=False) as source,
            open(slave, "w", encoding="utf-8", closefd=False) as target,
        ):
            terminal = _TTY(source, target)
            terminal.enter()
            try:
                result = play_native(
                    entries[0],
                    entries,
                    builtin_palettes()[0],
                    "truecolor",
                    glyphs="half",
                    input_stream=source,
                    output_stream=target,
                    player_factory=player,
                    playalong=along,
                )
            finally:
                terminal.leave()
            assert termios.tcgetattr(slave) == original
    finally:
        rescue.cancel()
        time.sleep(0.1)
        os.close(slave)
        os.close(master)
    return result, bytes(output), engines, players, settings


def _screen(data: bytes, rows: int, cols: int) -> list[str]:
    screen = pyte.Screen(cols, rows)
    pyte.ByteStream(screen).feed(data)
    return screen.display


def _notes(engine: Engine) -> list[int]:
    return [event["midi"] for event in engine.events if event["op"] == "on"]


def test_tab_plays_along_and_escape_returns_to_the_transport(tmp_path, monkeypatch) -> None:
    script = [
        (0.3, b"\t"),
        (0.4, b"a"),
        (0.15, b"j"),
        (0.15, b"q"),  # inert while playing along: a note-free key, not "back"
        (0.3, b"0"),
        (0.3, b"\x1b[119u"),  # a kitty press of w (C♯): silent under key lock
        (0.3, b"\x1b[27u"),  # Escape leaves play-along
        (0.5, b"q"),
    ]
    result, output, engines, players, settings = _session(tmp_path, monkeypatch, script)
    assert result == "quit"
    (engine,) = engines
    assert _notes(engine) == [60, 67]  # a and j; the C♯ stayed silent under D dorian
    assert engine.closed and players[0].closed
    opened = output.index(KITTY_PUSH)
    assert output.index(FOCUS_ON) > opened
    assert output.index(KITTY_POP) > opened and output.index(FOCUS_OFF) > opened
    assert output.count(KITTY_PUSH) == output.count(KITTY_POP) == 1
    during = output[opened : output.index(KITTY_POP)]
    screen = _screen(output[: output.index(KITTY_POP)], 30, 100)
    assert any("PLAY-ALONG" in line and "Fern Harp" in line for line in screen)
    assert b"D dorian" in during and b"tab leave" in during
    after = _screen(output, 30, 100)
    assert not any("PLAY-ALONG" in line for line in after)
    assert any("tab play along" in line or "q back" in line for line in after)
    saved = json.loads(settings.read_text())
    assert saved["bands"]["B-03"]["key_mode"] == 1


def test_space_pauses_and_arrows_change_movement_while_playing_along(tmp_path, monkeypatch) -> None:
    script = [
        (0.3, b"\t"),
        (0.3, b"\x1b[107u"),  # k held down (kitty press)...
        (0.2, b" "),  # ...Space still pauses the music
        (0.3, b"\x1b[C"),  # right: next movement lets the held note ring out
        (0.6, b"\x1b[107;1:3u"),
        (0.3, b"\t"),
        (0.4, b"q"),
    ]
    result, _, engines, players, _ = _session(tmp_path, monkeypatch, script, tracks=2)
    assert result == "quit"
    assert players[0].paused == [True]
    assert len(players) == 2  # the movement changed
    ops = [event["op"] for event in engines[0].events]
    assert ops.count("on") == 1 and "release" in ops
    assert ops.index("release") > ops.index("on")


def test_a_small_terminal_plays_along_on_a_single_line(tmp_path, monkeypatch) -> None:
    script = [(0.3, b"\t"), (0.4, b"s"), (0.3, b"\t"), (0.4, b"q")]
    result, output, engines, _, _ = _session(tmp_path, monkeypatch, script, size=(9, 50))
    assert result == "quit" and _notes(engines[0]) == [62]
    screen = _screen(output[: output.index(KITTY_POP)], 9, 50)
    assert any("Fern Harp" in line for line in screen)


def _click(text: str, rows: int = 30, cols: int = 100) -> Callable[[bytes], bytes]:
    """Return a script step that left-clicks `text` where it shows on the bottom row."""

    def click(output: bytes) -> bytes:
        bottom = _screen(output, rows, cols)[-1]
        col = bottom.index(text) + 2
        return f"\x1b[<0;{col};{rows}M\x1b[<0;{col};{rows}m".encode()

    return click


def test_tab_closes_the_controls_guide_and_a_click_on_its_hint_leaves(
    tmp_path, monkeypatch
) -> None:
    script = [
        (0.3, b"?"),  # the playback controls guide
        (0.4, b"\t"),  # Tab plays along and puts the guide away
        (0.4, b"a"),
        (0.4, _click("tab leave")),  # the status row's hint leaves play-along
        (0.5, b"q"),
    ]
    result, output, engines, _, _ = _session(tmp_path, monkeypatch, script)
    assert result == "quit"
    assert _notes(engines[0]) == [60]
    opened = output.index(KITTY_PUSH)
    assert b"PLAYBACK CONTROLS" in output[:opened]
    playing = _screen(output[: output.index(KITTY_POP)], 30, 100)
    assert not any("PLAYBACK CONTROLS" in line for line in playing)
    assert any("PLAY-ALONG" in line for line in playing)
    after = _screen(output, 30, 100)
    assert not any("PLAY-ALONG" in line for line in after)
    assert "tab play along" in after[-1]
