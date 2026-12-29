"""Score view inside the shell: the native player overlay over a PTY and the library key.

The fake player stands in for mpv (time-pos fixed at 70 s, bar 22 of the prototype track);
raw-mode entry, key delivery, the seek the overlay asks for, the clock feed, the single player
and terminal restoration are real. MuseScore is turned off so the internal path is exercised.
"""

from __future__ import annotations

import os
import pty
import termios
import threading
import time
from pathlib import Path

import numpy as np
import pytest

from clangor_visualis_machina.catalog import Album, CatalogEntry, Track
from clangor_visualis_machina.library import _TTY, LibraryState, _buttons, apply_library_key
from clangor_visualis_machina.native import NativeAlbum, TrackData, play_native
from clangor_visualis_machina.palette import builtin_palettes
from clangor_visualis_machina.scores import catalog, clock, musescore
from clangor_visualis_machina.scores.views import ScoreIndex
from clangor_visualis_machina.viz.audio import analyze
from test_scores_pty import FRAME_END, TRACK, _Script, _size


@pytest.mark.parametrize(("rows", "cols"), [(16, 40), (24, 80)])
def test_overlay_over_pty_seeks_and_returns_to_the_visualizer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, rows: int, cols: int
) -> None:
    """O opens the score, ] then Enter seeks to bar 23, o returns, q restores the terminal."""
    monkeypatch.setenv("TERM", "xterm-256color")
    monkeypatch.setenv(musescore.ENV, "off")
    monkeypatch.setenv("XDG_RUNTIME_DIR", str(tmp_path))
    for name in ("TMUX", "DISPLAY", "WAYLAND_DISPLAY"):
        monkeypatch.delenv(name, raising=False)
    master, slave = pty.openpty()
    _size(slave, rows, cols)
    original = termios.tcgetattr(slave)
    tracks = (
        Track(number=1, title="Triage Hum", start_s=0),
        Track(number=2, title="Code Blue at Half Speed", start_s=300),
    )
    album = Album(
        artist="Nurse Log",
        band="Nurse Log",
        title="Low Water Ward",
        duration_s=800,
        asset="nurse-log-low-water-ward.html.gz",
        tracks=tracks,
    )
    entries = [CatalogEntry(album, track) for track in tracks]
    extracted = NativeAlbum(
        tuple(TrackData(tmp_path / "fake.mp3", scene="root") for _ in tracks), "forest"
    )
    features = analyze(np.zeros((2205, 2), dtype=np.float32))
    monkeypatch.setattr("clangor_visualis_machina.native.extract_album", lambda *_a: extracted)
    monkeypatch.setattr("clangor_visualis_machina.native.load_features", lambda *_a: features)
    seeks: list[float] = []
    closed = threading.Event()
    made = []

    class Player:
        def get(self, _name):
            return 70.0

        def seek(self, seconds):
            seeks.append(seconds)

        def close(self):
            closed.set()

    def factory(*_args):
        made.append(1)
        return Player()

    script = _Script(
        master,
        [
            (b"PLAYING", b"o", 1),
            (b"[22]", b"]", 1),
            (b"[23]", b"\r", 1),
            (FRAME_END, b"W", 1),
            (b"No graphical terminal", b"4", 1),
            (b"frets inferred", b"o", 1),
            (FRAME_END, b"q", 3),
        ],
    )
    reader = threading.Thread(target=script.run, daemon=True)
    reader.start()
    rescue = threading.Timer(20, lambda: os.write(master, b"\x1b\x1bq"))
    rescue.start()
    feed_seen: list[Path] = []
    try:
        with (
            open(slave, "rb", buffering=0, closefd=False) as source,
            open(slave, "w", encoding="utf-8", closefd=False) as target,
        ):
            terminal = _TTY(source, target)
            terminal.enter()
            try:
                watcher = threading.Thread(
                    target=lambda: _watch_feed(tmp_path, script.done, feed_seen), daemon=True
                )
                watcher.start()
                result = play_native(
                    entries[1],
                    entries,
                    builtin_palettes()[0],
                    "none",
                    glyphs="half",
                    input_stream=source,
                    output_stream=target,
                    player_factory=factory,
                )
            finally:
                terminal.leave()
            assert termios.tcgetattr(slave) == original
    finally:
        rescue.cancel()
        os.close(slave)
        reader.join(timeout=2)
        os.close(master)
    text = bytes(script.output).decode("utf-8", "replace")
    assert result == "quit" and script.done.is_set(), text[-2000:]
    assert made == [1] and closed.is_set()  # one player, closed once
    score = catalog.load_score(TRACK)
    index = ScoreIndex(score)
    bar_23 = score.tempo.seconds_at(index.measures[index.measure_index(23)].start / 480)
    assert seeks == [pytest.approx(bar_23)]
    assert "Arrangement" in text or "Arr" in text
    assert "frets inferred" in text
    after = bytes(script.output[script.marks[-2] :])
    assert b"[22]" not in after.split(FRAME_END)[-2]  # back on the visualizer
    assert feed_seen and not feed_seen[0].exists()  # feed published while open, removed at exit
    assert b"\x1b[?25h" in script.output


def _watch_feed(folder: Path, done: threading.Event, seen: list[Path]) -> None:
    """Record the clock feed file while the player publishes it."""
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline and not seen:
        found = clock.newest(folder / "clangor-visualis-machina")
        if found is not None:
            seen.append(found)
            return
        time.sleep(0.02)


def test_library_view_score_lives_in_album_details() -> None:
    """O opens the score from album details; the library shelf ignores it."""
    state = LibraryState()
    assert apply_library_key(state, "o", count=1, entries=[]) == "stay"
    state.show_details = True
    state.page = "album"
    assert apply_library_key(state, "o", count=1, entries=[]) == "score"
    assert any(button.label == "Score" for button in _buttons(state))
