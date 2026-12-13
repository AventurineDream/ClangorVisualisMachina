"""The play-along strip and key card, read back through a terminal emulator."""

from __future__ import annotations

import pyte
import pytest

from clangor_visualis_machina.palette import builtin_palettes
from clangor_visualis_machina.playalong.hud import (
    COMPACT_ROWS,
    FULL_ROWS,
    LINE_ROWS,
    help_card,
    rows_for,
    strip,
)
from clangor_visualis_machina.playalong.keys import parse_key
from clangor_visualis_machina.playalong.patches import instruments_for
from clangor_visualis_machina.playalong.performer import Performer
from clangor_visualis_machina.tty import Key

PALETTE = builtin_palettes()[0]
ACCENT = "#e0a040"


def _view(band: str = "B-03", *, enhanced: bool = True, keys: str = "", lock: int = 0):
    performer = Performer(instruments_for(band), lambda _event: None)
    performer.set_enhanced(enhanced)
    performer.set_key(parse_key("C major"))
    for _ in range(lock):
        performer.handle("0")
    for key in keys:
        performer.handle(Key(key))
    view = performer.view(now=10**9)  # long after any toast
    return view


def _screen(data: bytes, width: int, height: int) -> pyte.Screen:
    screen = pyte.Screen(width, height)
    pyte.ByteStream(screen).feed(data)
    return screen


def test_strip_size_follows_the_terminal() -> None:
    assert rows_for(100, 30) == FULL_ROWS
    assert rows_for(50, 30) == COMPACT_ROWS
    assert rows_for(100, 16) == COMPACT_ROWS
    assert rows_for(30, 8) == LINE_ROWS
    assert rows_for(100, 4) == 0


def test_full_strip_names_instruments_keys_notes_and_settings() -> None:
    view = _view()
    data = strip(
        view, width=110, top=2, rows=FULL_ROWS, palette=PALETTE, accent=ACCENT, color_mode="256"
    )
    screen = _screen(data, 110, 6)
    head, sharps, naturals, status = (screen.display[row] for row in range(1, 5))
    assert "PLAY-ALONG" in head and "Nurse Log" in head
    for slot, name in enumerate(view.names):
        assert f"{slot + 1} {name}" in head
    for key, name in zip("asdfjkl;", ("C", "D", "E", "F", "G", "A", "B", "C"), strict=True):
        assert f"{key} {name}" in naturals
    for key, name in zip("weiop", ("C♯", "D♯", "F♯", "G♯", "A♯"), strict=True):
        assert f"{key} {name}" in sharps
    settings = sharps + naturals + status
    for words in (", . octave C4", "- = mf", "[ ] tone 0", "/ vibrato natural", "\\ room"):
        assert words in settings
    assert "' sustain off" in settings and "0 lock off · C major" in settings
    assert "tab leave" in status and "? help" in status
    assert screen.display[0].strip() == "" and screen.display[5].strip() == ""


def test_every_strip_row_fits_the_width() -> None:
    view = _view("B-04")
    for width, rows in ((110, FULL_ROWS), (64, FULL_ROWS), (48, COMPACT_ROWS), (20, LINE_ROWS)):
        data = strip(
            view, width=width, top=1, rows=rows, palette=PALETTE, accent=ACCENT, color_mode="256"
        )
        screen = _screen(data, width + 5, rows)
        for line in screen.display:
            assert line[width:].strip() == "", (width, rows, line)


def test_held_keys_light_up_and_no_color_brackets_them() -> None:
    view = _view(keys="aj")
    colored = strip(
        view,
        width=110,
        top=1,
        rows=FULL_ROWS,
        palette=PALETTE,
        accent=ACCENT,
        color_mode="truecolor",
    )
    screen = _screen(colored, 110, 4)
    naturals = screen.buffer[2]
    lit = [col for col in range(110) if naturals[col].bg == ACCENT.lstrip("#")]
    text = "".join(naturals[col].data for col in lit)
    assert "a C" in text and "j G" in text and "s D" not in text
    plain = strip(
        view, width=110, top=1, rows=FULL_ROWS, palette=PALETTE, accent=ACCENT, color_mode="none"
    )
    assert b"\x1b[38" not in plain and b"\x1b[48" not in plain
    assert "[a C ]" in _screen(plain, 110, 4).display[2]


def test_key_lock_marks_out_of_key_notes_and_ascii_spells_sharps() -> None:
    view = _view(lock=1)
    data = strip(
        view,
        width=110,
        top=1,
        rows=FULL_ROWS,
        palette=PALETTE,
        accent=ACCENT,
        color_mode="256",
        ascii_only=True,
    )
    screen = _screen(data, 110, 4)
    assert "w ·" in screen.display[1] and "o ·" in screen.display[1]
    assert "lock on · C major" in "".join(screen.display)
    free = strip(
        _view(),
        width=110,
        top=1,
        rows=FULL_ROWS,
        palette=PALETTE,
        accent=ACCENT,
        color_mode="256",
        ascii_only=True,
    )
    assert "w C#" in _screen(free, 110, 4).display[1]
    assert "♯" not in _screen(free, 110, 4).display[1]


def test_sound_trouble_takes_the_status_row() -> None:
    data = strip(
        _view(),
        width=110,
        top=1,
        rows=FULL_ROWS,
        palette=PALETTE,
        accent=ACCENT,
        color_mode="256",
        status="no audio output",
    )
    assert "no audio output" in _screen(data, 110, 4).display[3]


def test_terminals_without_releases_are_told_how_to_hold_chords() -> None:
    data = strip(
        _view(enhanced=False),
        width=110,
        top=1,
        rows=FULL_ROWS,
        palette=PALETTE,
        accent=ACCENT,
        color_mode="256",
    )
    assert "' sustain holds chords" in _screen(data, 110, 4).display[3]


@pytest.mark.parametrize("enhanced", [True, False])
def test_help_card_lists_every_key_over_the_stage(enhanced: bool) -> None:
    card = help_card(
        left=2,
        top=2,
        cols=90,
        rows=24,
        palette=PALETTE,
        accent=ACCENT,
        color_mode="256",
        enhanced=enhanced,
    )
    text = "\n".join(_screen(card, 100, 30).display)
    for words in ("a s d f  j k l ;", "1 to 5", "key lock", "backspace", "tab or esc"):
        assert words in text
    assert ("use ' to hold chords" in text) is not enhanced
    assert (
        help_card(
            left=0,
            top=1,
            cols=20,
            rows=4,
            palette=PALETTE,
            accent=ACCENT,
            color_mode="256",
            enhanced=True,
        )
        == b""
    )
