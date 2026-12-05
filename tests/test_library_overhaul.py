"""Tests for the cvm CLI command, 3-column library overhaul, pages, and management."""

from __future__ import annotations

from clangor_visualis_machina.catalog import catalog_entries
from clangor_visualis_machina.cli import DEFAULT_COMMAND, main
from clangor_visualis_machina.library import (
    LibraryState,
    add_to_playlist,
    apply_library_key,
    available_albums,
    compose_library,
    create_playlist,
    format_stars,
    install_album,
    installed_albums,
    is_album_installed,
    rate_album,
    search_entries,
    shuffle_all,
    uninstall_album,
)
from clangor_visualis_machina.menubar import (
    TRUMPET_MUSHROOM_PRIMARY,
    TRUMPET_MUSHROOM_SECONDARY,
)
from clangor_visualis_machina.paint import render_plain
from clangor_visualis_machina.palette import builtin_palettes
from clangor_visualis_machina.tty import KeyDecoder


def test_cvm_is_default_cli_launch_command(monkeypatch) -> None:
    """`cvm` launches the interactive CLI album library by default."""
    assert DEFAULT_COMMAND == "cvm"
    calls: list[tuple[str, str]] = []

    def fake_library(palette, color_mode, **kwargs) -> int:
        calls.append((palette.name, kwargs["motion"]))
        return 0

    monkeypatch.setattr("clangor_visualis_machina.library.run_library", fake_library)
    assert main(["--theme", "void"]) == 0
    assert main(["--theme", "phosphor", "--motion", "reduced"]) == 0
    assert main(["watch", "music", "--theme", "tungsten"]) == 0
    assert calls == [
        ("void", "full"),
        ("phosphor", "reduced"),
        ("tungsten", "full"),
    ]


def test_library_incorporates_two_color_trumpet_mushroom_icon() -> None:
    """The overhauled library header renders the 2-color Trumpet Mushroom icon."""
    entries = catalog_entries()
    palette = builtin_palettes()[0]
    state = LibraryState()
    rows = compose_library(
        entries,
        0,
        100,
        24,
        palette,
        state=state,
        color_mode="truecolor",
    )
    top_left_colors = {cell.fg for row in rows[:3] for cell in row[:7] if cell.fg} | {
        cell.bg for row in rows[:3] for cell in row[:7] if cell.bg
    }
    assert TRUMPET_MUSHROOM_PRIMARY in top_left_colors
    assert TRUMPET_MUSHROOM_SECONDARY in top_left_colors
    plain = render_plain(rows)
    assert "WATCH MUSIC" in plain
    assert "BANDS (↑/↓)" in plain
    assert "ALBUMS ·" in plain

    mono_rows = compose_library(
        entries,
        0,
        100,
        24,
        palette,
        state=state,
        color_mode="none",
    )
    mono_plain = render_plain(mono_rows)
    assert "/\\___/\\" in mono_plain


def test_vertical_band_and_horizontal_album_navigation_and_tab_details() -> None:
    """Bands scroll vertically on the left; highlighted band's albums scroll horizontally."""
    entries = catalog_entries()
    palette = builtin_palettes()[0]
    state = LibraryState()

    first_band = entries[state.selected].album.band
    first_album = entries[state.selected].album.title
    assert first_band == "Coupon Seance"

    # Scroll horizontally through Coupon Seance's albums with right / l / left / h
    assert apply_library_key(state, "right", count=len(entries), entries=entries) == "stay"
    second_album = entries[state.selected].album.title
    assert entries[state.selected].album.band == "Coupon Seance"
    assert second_album != first_album

    assert apply_library_key(state, "left", count=len(entries), entries=entries) == "stay"
    assert entries[state.selected].album.title == first_album

    # Scroll vertically to the next band on the left with down / j
    assert apply_library_key(state, "down", count=len(entries), entries=entries) == "stay"
    assert entries[state.selected].album.band == "Drowning Collective"

    assert apply_library_key(state, "up", count=len(entries), entries=entries) == "stay"
    assert entries[state.selected].album.band == "Coupon Seance"

    # KeyDecoder decodes '\t' as 'tab' and toggles album details
    decoder = KeyDecoder()
    assert decoder.feed(b"\t") == ["tab"]
    assert apply_library_key(state, "tab", count=len(entries), entries=entries) == "stay"
    assert state.show_details is True
    assert state.page == "album"

    details_plain = render_plain(
        compose_library(entries, state.selected, 100, 24, palette, state=state)
    )
    assert "ALBUM PAGE ·" in details_plain
    assert first_album in details_plain

    # In album details, j/k scrolls tracks on that album
    first_track = entries[state.selected].track.number
    assert apply_library_key(state, "j", count=len(entries), entries=entries) == "stay"
    assert entries[state.selected].album.title == first_album
    assert entries[state.selected].track.number == first_track + 1

    # Tab again returns to the 3-column library view
    assert apply_library_key(state, "tab", count=len(entries), entries=entries) == "stay"
    assert state.show_details is False
    assert state.page == "library"

    # Enter plays the selected movement
    assert apply_library_key(state, "enter", count=len(entries), entries=entries) == "open"


def test_add_remove_install_uninstall_and_available_albums_list() -> None:
    """A and R install/uninstall albums, and I opens the available albums list."""
    entries = catalog_entries()
    palette = builtin_palettes()[0]
    state = LibraryState()
    target_album = entries[0].album

    assert is_album_installed(state, target_album.asset) is True
    assert available_albums(entries, state) == ()

    # Press R to remove/uninstall from library
    assert apply_library_key(state, "r", count=len(entries), entries=entries) == "stay"
    assert is_album_installed(state, target_album.asset) is False
    avail = available_albums(entries, state)
    assert target_album in avail
    assert target_album not in installed_albums(entries, state)

    # Press I to view albums available for installation
    assert apply_library_key(state, "i", count=len(entries), entries=entries) == "stay"
    assert state.page == "available"
    avail_plain = render_plain(
        compose_library(entries, state.selected, 110, 24, palette, state=state)
    )
    assert "ALBUMS AVAILABLE FOR INSTALLATION" in avail_plain
    assert "AVAILABLE TO INSTALL" in avail_plain
    assert target_album.title in avail_plain

    # Press A to add/install back into the library
    assert apply_library_key(state, "a", count=len(entries), entries=entries) == "stay"
    assert is_album_installed(state, target_album.asset) is True
    assert available_albums(entries, state) == ()

    # Direct helper calls
    assert uninstall_album(state, target_album.asset, entries=entries) is True
    assert install_album(state, target_album.asset, entries=entries) is True


def test_bands_and_albums_have_dedicated_pages() -> None:
    """B opens the Band Page and V opens the Album Page."""
    entries = catalog_entries()
    palette = builtin_palettes()[0]
    state = LibraryState()

    # Open Band Page with B
    assert apply_library_key(state, "b", count=len(entries), entries=entries) == "stay"
    assert state.page == "band"
    band_plain = render_plain(
        compose_library(entries, state.selected, 100, 24, palette, state=state)
    )
    assert "BAND PAGE · COUPON SEANCE" in band_plain
    assert "Genres:" in band_plain
    assert "Saturn Has a Dollar Store" in band_plain

    # Open Album Page with V
    assert apply_library_key(state, "v", count=len(entries), entries=entries) == "stay"
    assert state.page == "album"
    album_plain = render_plain(
        compose_library(entries, state.selected, 100, 24, palette, state=state)
    )
    assert "ALBUM PAGE ·" in album_plain

    # Escape returns to the main library page
    assert apply_library_key(state, "esc", count=len(entries), entries=entries) == "stay"
    assert state.page == "library"


def test_create_playlist_search_star_rating_and_shuffle_all() -> None:
    """Playlists, live search, 1-5 star ratings, and shuffle all work end-to-end."""
    entries = catalog_entries()
    palette = builtin_palettes()[0]
    state = LibraryState()
    album = entries[0].album

    # Star ratings via 1-5 keys and * cycle
    assert apply_library_key(state, "4", count=len(entries), entries=entries) == "stay"
    assert state.ratings[album.asset] == 4
    assert format_stars(4) == "★★★★☆"
    assert format_stars(4, color_mode="none") == "****."
    assert apply_library_key(state, "*", count=len(entries), entries=entries) == "stay"
    assert state.ratings[album.asset] == 5
    rate_album(state, 3, album.asset, entries=entries)
    assert state.ratings[album.asset] == 3

    # Create a named playlist, choose it for a track, then browse and rename it.
    def press(key):
        return apply_library_key(state, key, count=len(entries), entries=entries)

    def view():
        return render_plain(compose_library(entries, state.selected, 100, 24, palette, state=state))

    press("c")
    assert "Name new playlist" in view()
    for key in "Late Night":
        press(key)
    press("enter")
    assert state.playlists == {"Late Night": []}
    custom = create_playlist(state, "Other")
    add_to_playlist(state, entries[1], name=custom, entries=entries)
    press("esc")
    state.selected = 0
    press("p")
    assert "Enter add" in view()
    assert state.playlists["Late Night"] == []
    press("enter")
    assert state.playlists["Late Night"] == [(entries[0].album.asset, entries[0].track.number)]
    assert len(state.playlists["Other"]) == 1
    press("P")
    assert "R rename" in view()
    press("enter")
    assert entries[0].track.title in view()
    press("esc")
    press("R")
    assert "Rename playlist" in view()
    press("!")
    press("enter")
    assert list(state.playlists) == ["Late Night!", "Other"]
    assert len(state.playlists["Late Night!"]) == 1
    press("esc")

    # Search via / key and search_entries
    assert apply_library_key(state, "/", count=len(entries), entries=entries) == "stay"
    assert state.search_active is True
    for ch in "Saturn":
        apply_library_key(state, ch, count=len(entries), entries=entries)
    assert state.search_query == "Saturn"
    assert apply_library_key(state, "enter", count=len(entries), entries=entries) == "stay"
    assert state.search_active is False
    filtered = search_entries(entries, state.search_query)
    assert filtered
    assert all(
        "saturn" in e.album.title.casefold() or "saturn" in e.track.title.casefold()
        for e in filtered
    )
    assert apply_library_key(state, "esc", count=len(entries), entries=entries) == "stay"
    assert state.search_query == ""

    # Shuffle all installed tracks with X
    shuffled = shuffle_all(state, entries=entries, seed=42)
    assert len(shuffled) == len(entries)
    assert len(state.shuffled_queue) == len(entries)
    assert apply_library_key(state, "x", count=len(entries), entries=entries) == "stay"
    assert "Shuffled" in state.note


def test_library_frames_bands_and_shelf_at_full_grid_width():
    entries = catalog_entries()
    palette = builtin_palettes()[0]
    for color, corner in (("none", "+"), ("256", "╭"), ("truecolor", "╭")):
        rows = compose_library(entries, 0, 120, 36, palette, color_mode=color)
        assert len(rows) == 36 and all(len(row) == 120 for row in rows)
        assert any(sum(cell.char == corner for cell in row) >= 2 for row in rows)


def test_playlist_picker_can_create_a_name_with_wide_characters():
    entries = catalog_entries()
    state = LibraryState()
    for key in ("p", "enter", "夜", "enter"):
        apply_library_key(state, key, count=len(entries), entries=entries)
    assert state.page == "library"
    assert list(state.playlists) == [state.active_playlist]
    assert state.playlists[state.active_playlist] == [
        (entries[0].album.asset, entries[0].track.number)
    ]
