"""Library themes, the clickable action bar, mouse targets, and the keys around them.

Themes are checked for what a listener sees: readable contrast, each theme's own
frame and timeline glyphs on every page, ASCII when color is off, and the choice
surviving a restart. Mouse tests click the targets `compose_library` reports, the
same way `run_library` does.
"""

from __future__ import annotations

import fcntl
import json
import os
import pty
import re
import struct
import termios
import threading
from pathlib import Path

import pytest

from clangor_visualis_machina.catalog import catalog_entries
from clangor_visualis_machina.cli import main
from clangor_visualis_machina.colorutil import contrast_ratio
from clangor_visualis_machina.library import (
    LibraryState,
    _load_library_preferences,
    _mouse_key,
    action_bar,
    apply_library_key,
    compose_library,
    run_library,
)
from clangor_visualis_machina.nowplaying import _rail, rail_fraction
from clangor_visualis_machina.paint import _single_column, render_ansi, render_plain
from clangor_visualis_machina.palette import PaletteError, builtin_palettes
from clangor_visualis_machina.themes import (
    BARBIE_PINK,
    THEMES,
    chrome_for,
    find_theme,
    next_theme,
    theme_cycle,
    theme_palette,
)
from clangor_visualis_machina.tty import KeyDecoder, MouseEvent

NAMES = ("steampunk", "psychedelic", "botanical", "plain", "gaudy", "dollhouse")


def test_the_requested_themes_exist_in_order() -> None:
    assert tuple(theme.key for theme in THEMES) == NAMES
    assert find_theme("Plain-Terminal") is find_theme("plain terminal") is THEMES[3]
    with pytest.raises(PaletteError, match="steampunk"):
        theme_palette("vaporwave")


@pytest.mark.parametrize("theme", THEMES, ids=NAMES)
def test_theme_text_and_chrome_stay_readable(theme) -> None:
    """Body text 7:1, every other text role 4.5:1, borders and the rail 3:1."""
    p = theme.palette
    assert contrast_ratio(p.foreground, p.background) >= 7
    for role in (p.muted, p.accent, p.success, p.warning, p.error):
        assert contrast_ratio(role, p.background) >= 4.5
    assert contrast_ratio(p.foreground, p.selection) >= 4.5
    assert contrast_ratio(p.border, p.background) >= 3
    assert contrast_ratio(p.progress, p.background) >= 3


@pytest.mark.parametrize("theme", THEMES, ids=NAMES)
def test_theme_glyphs_take_one_column_each(theme) -> None:
    chrome = theme.chrome
    rail = chrome.rail
    glyphs = [*chrome.frame, chrome.ornament, rail.filled, rail.empty, rail.head]
    glyphs += [rail.tick_filled, rail.tick_empty, *rail.caps]
    assert len(chrome.frame) == 6
    for glyph in filter(None, glyphs):
        assert len(glyph) == 1 and _single_column(glyph) == glyph


def test_dollhouse_is_barbie_pink() -> None:
    dollhouse = theme_palette("dollhouse")
    assert BARBIE_PINK == "#e0218a"
    assert dollhouse.border == dollhouse.progress == dollhouse.accent2 == BARBIE_PINK
    assert not dollhouse.dark


def test_t_cycles_from_the_launch_theme_through_every_theme_and_back() -> None:
    launch = builtin_palettes()[0]
    cycle = theme_cycle(launch)
    seen = [launch]
    for _ in range(len(THEMES) + 1):
        seen.append(next_theme(seen[-1], cycle))
    assert [p.name for p in seen[1:-1]] == [t.palette.name for t in THEMES]
    assert seen[-1] == launch
    # A saved theme as the launch palette is not listed twice.
    assert len(theme_cycle(theme_palette("gaudy"))) == len(THEMES)


def test_t_is_a_theme_request_on_every_page() -> None:
    entries = catalog_entries()
    for page in ("library", "band", "album", "available", "playlists"):
        state = LibraryState(page=page)
        assert apply_library_key(state, "t", count=len(entries), entries=entries) == "theme"
        assert apply_library_key(state, "T", count=len(entries), entries=entries) == "theme"
    typing = LibraryState(search_active=True)
    assert apply_library_key(typing, "t", count=len(entries), entries=entries) == "stay"
    assert typing.search_query == "t"


def _timeline(name: str, progress: float, width: int = 20) -> str:
    palette = theme_palette(name)
    return "".join(cell.char for cell in _rail(width, progress, {15}, palette.progress, palette))


def test_each_theme_draws_its_own_timeline() -> None:
    assert _timeline("plain", 0.5) == "[=========>---|----]"
    assert _timeline("steampunk", 0.5) == "╞═════════⚙───┼────╡"
    assert "◉" in _timeline("psychedelic", 0.5)
    assert "❀" in _timeline("botanical", 0.5)
    assert "♥" in _timeline("dollhouse", 0.5)
    assert _timeline("gaudy", 0.0).startswith("★▱")
    assert _timeline("gaudy", 1.0).endswith("★")


def test_gaudy_stripes_alternate_gold_and_pink() -> None:
    palette = theme_palette("gaudy")
    cells = _rail(20, 0.9, set(), palette.progress, palette)
    assert {cells[0].fg, cells[2].fg} == {palette.progress, palette.accent2}


def test_capped_rail_clicks_map_to_the_ends() -> None:
    plain = theme_palette("plain")
    assert rail_fraction(0, 40, plain) == 0.0
    assert rail_fraction(1, 40, plain) == 0.0
    assert rail_fraction(38, 40, plain) == 1.0
    assert rail_fraction(39, 40, builtin_palettes()[0]) == 1.0


@pytest.mark.parametrize("theme", THEMES, ids=NAMES)
def test_every_page_wears_the_theme(theme) -> None:
    """Library, band, album, install, playlist, and help pages all use theme glyphs."""
    entries = catalog_entries()
    frame = theme.chrome.frame
    for page in ("library", "band", "album", "available", "playlists"):
        state = LibraryState(page=page, show_details=page == "album")
        rows = compose_library(entries, 0, 100, 24, theme.palette, state=state)
        text = render_plain(rows)
        assert frame[0] in text and frame[3] in text, page
        if theme.chrome.ornament:
            assert theme.chrome.ornament in text.splitlines()[0], page
        ansi = render_ansi(rows, "truecolor")
        red, green, blue = (int(theme.palette.background[i : i + 2], 16) for i in (1, 3, 5))
        assert f"48;2;{red};{green};{blue}m" in ansi, page
    help_rows = compose_library(entries, 0, 120, 40, theme.palette, show_help=True)
    assert "HOW TO USE THE LIBRARY" in render_plain(help_rows)


def test_no_color_keeps_ascii_frames_and_no_escapes_under_any_theme() -> None:
    entries = catalog_entries()
    for theme in THEMES:
        rows = compose_library(entries, 0, 100, 24, theme.palette, color_mode="none")
        text = render_plain(rows)
        assert "+---" in text and "╔" not in text and "┏" not in text
        assert not re.search(r"\x1b\[", render_ansi(rows, "none"))


def test_action_bar_keeps_play_help_and_quit_and_offers_theme() -> None:
    state = LibraryState()
    wide = [button.label for _, _, button in action_bar(state, 100, "truecolor")]
    assert wide[0] == "Play" and "Theme" in wide and wide[-2:] == ["Help", "Quit"]
    narrow = [button.label for _, _, button in action_bar(state, 40, "truecolor")]
    assert {"Play", "Help", "Quit"} <= set(narrow)
    assert len(narrow) < len(wide)
    album = [b.label for _, _, b in action_bar(LibraryState(page="album"), 120, "none")]
    assert "Back" in album and "Add to playlist" in album


def _click(hits, row: int, col: int, state: LibraryState, entries) -> str | None:
    return _mouse_key(MouseEvent(0, col + 1, row, True), hits, state, entries)


def test_clicking_a_track_selects_it_and_a_second_click_plays_it() -> None:
    entries = catalog_entries()
    state = LibraryState(page="album", show_details=True)
    hits: list = []
    compose_library(entries, 0, 100, 24, builtin_palettes()[0], state=state, hits=hits)
    picks = [hit for hit in hits if hit[3][0] == "pick"]
    row, start, _end, (_, index) = picks[1]
    assert _click(hits, row, start + 3, state, entries) is None
    assert state.selected == index
    assert _click(hits, row, start + 3, state, entries) == "enter"


def test_clicking_a_band_and_an_action_bar_button() -> None:
    entries = catalog_entries()
    state = LibraryState()
    hits: list = []
    compose_library(entries, 0, 100, 24, builtin_palettes()[0], state=state, hits=hits)
    band_row, start, _end, (_, band) = next(h for h in hits if h[3][0] == "band" and h[0] > 6)
    _click(hits, band_row, start + 2, state, entries)
    assert entries[state.selected].album.band == band
    bar = [hit for hit in hits if hit[0] == 24]
    theme_button = next(hit for hit in bar if hit[3] == ("key", "t"))
    assert _click(hits, 24, theme_button[1], state, entries) == "t"
    assert _click(hits, 3, 99, state, entries) is None


def test_wheel_scrolls_and_releases_are_ignored() -> None:
    state = LibraryState()
    entries = catalog_entries()
    assert _mouse_key(MouseEvent(64, 5, 5, True), [], state, entries) == "up"
    assert _mouse_key(MouseEvent(65, 5, 5, True), [], state, entries) == "down"
    assert _mouse_key(MouseEvent(0, 5, 5, False), [], state, entries) is None
    assert _mouse_key("j", [], state, entries) == "j"


def test_page_down_moves_five_rows() -> None:
    entries = catalog_entries()
    paged = LibraryState(page="album", show_details=True)
    stepped = LibraryState(page="album", show_details=True)
    apply_library_key(paged, "pgdn", count=len(entries), entries=entries)
    for _ in range(5):
        apply_library_key(stepped, "down", count=len(entries), entries=entries)
    assert paged.selected == stepped.selected != 0
    apply_library_key(paged, "pgup", count=len(entries), entries=entries)
    assert paged.selected == 0


def test_the_guide_scrolls_to_every_control_on_an_80_by_24_screen() -> None:
    """A guide taller than the screen scrolls, so no control is out of reach."""
    entries = catalog_entries()
    palette = builtin_palettes()[0]
    state = LibraryState()
    apply_library_key(state, "?", count=len(entries), entries=entries)
    first = render_plain(compose_library(entries, 0, 80, 24, palette, state=state))
    assert "GETTING AROUND" in first
    assert "write a commission" not in first
    assert "↑↓ scroll" in first
    seen = first
    for _ in range(60):
        apply_library_key(state, "down", count=len(entries), entries=entries)
        seen += render_plain(compose_library(entries, 0, 80, 24, palette, state=state))
    for heading in ("WHILE A MOVEMENT PLAYS", "PAGES AND YOUR LIBRARY", "write a commission"):
        assert heading in seen
    bottom = state.help_scroll
    apply_library_key(state, "down", count=len(entries), entries=entries)
    compose_library(entries, 0, 80, 24, palette, state=state)
    assert state.help_scroll == bottom
    apply_library_key(state, "home", count=len(entries), entries=entries)
    assert "GETTING AROUND" in render_plain(
        compose_library(entries, 0, 80, 24, palette, state=state)
    )
    apply_library_key(state, "esc", count=len(entries), entries=entries)
    assert not state.show_help
    assert state.selected == 0


def test_help_opens_and_closes_on_the_playlists_page() -> None:
    """The playlists page's Help button and ? key open the guide; Esc closes it there."""
    entries = catalog_entries()
    state = LibraryState(page="playlists")
    assert ("?", "Help") in [(b.key, b.label) for _, _, b in action_bar(state, 120, "truecolor")]
    apply_library_key(state, "?", count=len(entries), entries=entries)
    assert state.show_help
    apply_library_key(state, "esc", count=len(entries), entries=entries)
    assert not state.show_help
    assert state.page == "playlists"
    apply_library_key(state, "f1", count=len(entries), entries=entries)
    assert state.show_help
    naming = LibraryState(page="playlists", playlist_input_active=True)
    apply_library_key(naming, "?", count=len(entries), entries=entries)
    assert not naming.show_help
    assert naming.playlist_draft == "?"


def test_page_keys_f1_and_delete_decode() -> None:
    decoder = KeyDecoder()
    keys = decoder.feed(b"\x1b[5~\x1b[6~\x1bOP\x1b[3~\x1b[1~\x1b[4~\x1bOA")
    assert keys == ["pgup", "pgdn", "f1", "delete", "home", "end", "up"]
    assert apply_library_key(LibraryState(), "f1", count=1) == "stay"


def test_saved_theme_round_trips_and_unknown_themes_are_ignored(tmp_path: Path) -> None:
    path = tmp_path / "library.json"
    path.write_text(json.dumps({"ratings": {}, "playlists": {}, "theme": "dollhouse"}))
    state = LibraryState()
    _load_library_preferences(state, path)
    assert state.theme == "dollhouse"
    path.write_text(json.dumps({"ratings": {}, "playlists": {}, "theme": "vaporwave"}))
    fresh = LibraryState()
    _load_library_preferences(fresh, path)
    assert fresh.theme == ""


def test_cli_theme_flag_names_a_library_theme_and_beats_the_saved_one(monkeypatch) -> None:
    seen: list[tuple[str, object]] = []

    def library(palette, _mode, **kwargs) -> int:
        seen.append((palette.name, kwargs.get("prefer_saved_theme", True)))
        return 0

    monkeypatch.setattr("clangor_visualis_machina.library.run_library", library)
    monkeypatch.delenv("AAV_THEME", raising=False)
    assert main(["play", "--theme", "gaudy", "--no-color"]) == 0
    assert main(["play", "--theme", "plain-terminal", "--no-color"]) == 0
    monkeypatch.setenv("AAV_THEME", "botanical")
    assert main(["play", "--no-color"]) == 0
    monkeypatch.delenv("AAV_THEME")
    monkeypatch.setattr(
        "clangor_visualis_machina.cli.load_omarchy",
        lambda: (_ for _ in ()).throw(PaletteError("no omarchy")),
    )
    assert main(["play", "--no-color"]) == 0
    assert seen == [
        ("gaudy", False),
        ("plain terminal", False),
        ("botanical", False),
        ("tungsten", True),
    ]


def test_t_in_the_library_switches_theme_and_remembers_it(monkeypatch, tmp_path: Path) -> None:
    """Over a real PTY: T repaints in the next theme and library.json keeps it."""
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    monkeypatch.setenv("TERM", "xterm-256color")
    master, slave = pty.openpty()
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 100, 0, 0))
    output = bytearray()
    cues = [b"Welcome!", b"Theme: steampunk", b"Theme: psychedelic"]
    keys = [b"T", b"t", b"q"]

    def drain() -> None:
        while True:
            try:
                output.extend(os.read(master, 65536))
            except OSError:
                return
            if cues and cues[0] in output:
                cues.pop(0)
                del output[:]
                os.write(master, keys.pop(0))

    reader = threading.Thread(target=drain, daemon=True)
    reader.start()
    watchdog = threading.Timer(5.0, lambda: os.write(master, b"q"))
    watchdog.start()
    try:
        with (
            open(slave, "rb", buffering=0, closefd=False) as tty_in,
            open(slave, "w", encoding="utf-8", closefd=False) as tty_out,
        ):
            assert (
                run_library(
                    builtin_palettes()[0],
                    "truecolor",
                    input_stream=tty_in,
                    output_stream=tty_out,
                    cache_home=tmp_path,
                    entries=catalog_entries(),
                )
                == 0
            )
    finally:
        watchdog.cancel()
        os.close(slave)
        reader.join(timeout=2)
        os.close(master)
    assert not cues
    saved = json.loads(
        (tmp_path / "data" / "clangor-visualis-machina" / "library.json").read_text()
    )
    assert saved["theme"] == "psychedelic"
    assert chrome_for(theme_palette(saved["theme"])).rail.colors == "rainbow"
