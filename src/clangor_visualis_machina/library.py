"""Interactive terminal album library, library management, pages, and playback dispatch.

`cli.py` calls `run_library` for bare `cvm` and `cvm play`. The frame
is a fixed character grid painted with the active palette and topped with the
piano-camera app icon badge (teal plate, orange camera body, cream keys).
`NO_COLOR` uses the no-color renderer, and a `>` mark keeps the active
selection visible without color.

Layout and pages:
- Main library (`page == "library"`): bands scroll vertically in the left third,
  and the highlighted band's albums scroll horizontally across the middle and
  right two-thirds.
- `Tab` toggles Album Details / the Album Page (`show_details` / `page == "album"`).
- `B` opens the dedicated Band Page (`page == "band"`), and `V` opens the
  dedicated Album Page (`page == "album"`).
- `A` and `R` add (install) or remove (uninstall) the highlighted album from the
  library; `I` views the list of albums available for installation.
- `C` and `P` create and view playlists, `/` searches bands/albums/tracks,
  `1`-`5` and `*` leave a 1-5 star rating, and `X` shuffles all installed
  movements.
- `Enter` hands the selected movement to `native.play_native`.
- `T` steps through the themes in `themes.py` and back to the launch theme; the
  choice is saved with ratings and playlists and also restyles playback.

Accessibility: every page ends with a context-sensitive action bar whose buttons
can be clicked; the mouse selects rows (a second click plays or opens) and the
wheel scrolls. `compose_library` records click targets in `hits` from the same
layout it paints, so painting and hit-testing cannot drift apart. PageUp,
PageDown, and F1 work as people who rarely use a terminal expect.
"""

from __future__ import annotations

import json
import os
import random
import re
import select
import signal
import sys
import tempfile
import termios
import textwrap
import tty
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from importlib.resources import files
from pathlib import Path

from clangor_visualis_machina import VERSION_LABEL, __version__, releases
from clangor_visualis_machina.catalog import (
    ALBUMS,
    Album,
    CatalogEntry,
    bundled_assets,
    catalog_entries,
    credit_line,
    format_clock,
    movement_duration_s,
    sort_entries_by,
)
from clangor_visualis_machina.menubar import (
    cvm_cells,
)
from clangor_visualis_machina.paint import Cell, _put, _single_column, _text_row, render_ansi
from clangor_visualis_machina.palette import Palette
from clangor_visualis_machina.themes import (
    chrome_for,
    describe,
    find_theme,
    frame_glyphs,
    next_theme,
    theme_cycle,
)
from clangor_visualis_machina.tty import (
    KeyDecoder,
    MouseEvent,
    _on_sigterm,
    _PlayerTerminatedError,
    _size,
    _terminal_frame,
)


class AlbumError(RuntimeError):
    """A bundled album or cache asset cannot be read or safely addressed."""


def read_bundled_album(asset: str) -> bytes:
    """Read one packaged gzip album without writing it.

    Args:
        asset: Basename from the public catalog.

    Returns:
        Compressed bytes.

    Raises:
        AlbumError: `asset` is not in the public catalog, or it cannot be read.
    """
    local = releases.installed_bundle(asset)
    if local is not None:
        return local.read_bytes()
    if asset not in bundled_assets():
        raise AlbumError(f"album asset {asset!r} is not in the public catalog")
    resource = files("clangor_visualis_machina").joinpath("albums", asset)
    try:
        return resource.read_bytes()
    except OSError as error:
        raise AlbumError(f"bundled album {asset} is unreadable: {error}") from error


_STEM_CHARS = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789._-")
_CACHE_GENERATION = "track-start-1"

_BAND_BIOS: dict[str, tuple[str, str]] = {
    "coupon seance": (
        "Cosmic jazz · experimental bass · electroacoustic chamber music",
        (
            "Sid Spindle (crooked keys, theremin), Dale Rebate (electric bass), and "
            "Vera Rosin (violin) bend pulse and harmony from a discount-store orbit to perihelion."
        ),
    ),
    "drowning collective": (
        "Electroacoustic jazz · melodic bass · odd-meter instrumental",
        (
            "Iris Current (two-voice acoustic piano), Mica Low (melodic electronic bass), and "
            "Pax Lilt (displaced kit) write tenderness that survives shifting water and meter."
        ),
    ),
    "nurse log": (
        "Doom jazz · chamber jazz · Pacific Northwest bass music",
        (
            "Briar Root (sub-bass), Hollis Chord (fuzz guitar), Mira Fern (harp), Tavi & Quinn "
            "Reed (tenor/baritone sax), and Oren Floor (drums) grow kinetic groove from heavy soil."
        ),
    ),
    "quiet machinery": (
        "Chamber bass · mallet jazz · nocturnal acoustic architecture",
        (
            "Calder Mallet (marimba), Vela Ring (vibraphone), Noor Low (sub-bass), Sela Air "
            "(flute), Merrit Reed (clarinet), and Rook Ground (percussion) measure dusk in silence."
        ),
    ),
}


def _asset_stem(asset_name: str) -> str:
    """Return a safe cache filename stem derived from a packaged archive name."""
    if asset_name != Path(asset_name).name:
        raise AlbumError(f"refusing unsafe album asset name {asset_name!r}")
    suffix = ".html.gz"
    stem = asset_name[: -len(suffix)] if asset_name.endswith(suffix) else asset_name
    if not stem or stem in {".", ".."} or any(char not in _STEM_CHARS for char in stem):
        raise AlbumError(f"refusing unsafe album asset name {asset_name!r}")
    return stem


def album_cache_dir(
    cache_home: Path | None = None, *, env: Mapping[str, str] | None = None
) -> Path:
    """Return the stable root for extracted album media and score caches.

    Args:
        cache_home: Override for the XDG cache home. When omitted, `$XDG_CACHE_HOME`
            is used, then `~/.cache`.
        env: Environment for the XDG lookup. Defaults to the process environment.

    Returns:
        `<cache home>/clangor-visualis-machina/<package version>/track-start-1`.
    """
    if cache_home is None:
        variables = os.environ if env is None else env
        configured = variables.get("XDG_CACHE_HOME", "").strip()
        cache_home = Path(configured) if configured else Path.home() / ".cache"
    return cache_home / "clangor-visualis-machina" / __version__ / _CACHE_GENERATION


def _atomic_write(path: Path, payload: bytes) -> None:
    """Publish cache bytes atomically, syncing the file and its parent directory."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".partial", dir=path.parent)
    tmp = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
        dir_fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(dir_fd)
        finally:
            os.close(dir_fd)
    finally:
        if tmp.exists():
            tmp.unlink()


def _default_installed_assets() -> set[str]:
    """Return all bundled album assets as the initial installed library set."""
    return set(bundled_assets())


@dataclass
class LibraryState:
    """Selection, pages, and library management state for the interactive library.

    Attributes:
        selected: Index into the currently sorted catalog.
        show_help: Whether the help plate covers the screen.
        help_scroll: First guide line shown when the guide is taller than the screen.
        note: Status line shown above the key hints.
        sort_mode: Current ordering, either ``band`` or ``album``.
        show_details: Whether the Tab album-details view is active.
        page: Active page: ``library``, ``band``, ``album``, ``available``, or ``playlists``.
        installed_assets: Set of installed album asset names. Uninstalled albums
            appear in the available-for-installation list and can be reinstalled
            with ``A``.
        ratings: Mapping of album asset name to a 1-5 integer star rating.
        playlists: Mapping of playlist name to a list of ``(album_asset, track_number)``.
        active_playlist: Name of the currently selected or most recently created playlist.
        search_active: Whether keyboard input is currently typing a search query.
        search_query: Active search filter across bands, albums, and tracks.
        playlist_input_active: Whether keyboard input is naming a new playlist.
        playlist_draft: Buffer for a new playlist name being typed.
        shuffled_queue: Shuffled sequence of ``(album_asset, track_number)`` pairs.
        theme: Saved theme name, or empty for the launch theme.
    """

    selected: int = 0
    show_help: bool = False
    help_scroll: int = 0
    note: str = ""
    sort_mode: str = "band"
    show_details: bool = False
    page: str = "library"
    installed_assets: set[str] = field(default_factory=_default_installed_assets)
    ratings: dict[str, int] = field(default_factory=dict)
    playlists: dict[str, list[tuple[str, int]]] = field(default_factory=dict)
    active_playlist: str = ""
    search_active: bool = False
    search_query: str = ""
    playlist_input_active: bool = False
    playlist_draft: str = ""
    playlist_focus: int = 0
    playlist_view: str = ""
    playlist_pending: CatalogEntry | None = None
    playlist_rename: str = ""
    playlist_return_page: str = "library"
    playlist_return_details: bool = False
    shuffled_queue: tuple[tuple[str, int], ...] = ()
    release_catalog: dict[str, releases.ReleaseAlbum] | None = None
    progress: Callable | None = None
    download_cache: Path | None = None
    theme: str = ""


def _unique_albums(entries: Sequence[CatalogEntry]) -> tuple[Album, ...]:
    """Return distinct albums in their first-appearance order in `entries`."""
    seen: set[str] = set()
    albums: list[Album] = []
    for entry in entries:
        if entry.album.asset not in seen:
            seen.add(entry.album.asset)
            albums.append(entry.album)
    return tuple(albums)


def _unique_bands(entries: Sequence[CatalogEntry]) -> tuple[str, ...]:
    """Return distinct band names in their first-appearance order in `entries`."""
    seen: set[str] = set()
    bands: list[str] = []
    for entry in entries:
        folded = entry.album.band.casefold()
        if folded not in seen:
            seen.add(folded)
            bands.append(entry.album.band)
    return tuple(bands)


def _band_albums(entries: Sequence[CatalogEntry], band_name: str) -> tuple[Album, ...]:
    """Return distinct albums belonging to `band_name` in catalog order."""
    target = band_name.casefold()
    return tuple(album for album in _unique_albums(entries) if album.band.casefold() == target)


def _first_entry_index_for_album(entries: Sequence[CatalogEntry], asset: str) -> int:
    """Return the first index in `entries` for `asset`, or 0."""
    for idx, entry in enumerate(entries):
        if entry.album.asset == asset:
            return idx
    return 0


def is_album_installed(state: LibraryState, asset: str) -> bool:
    """Return whether `asset` is currently installed in `state`."""
    return asset in state.installed_assets


def installed_albums(
    entries: Sequence[CatalogEntry] | None = None,
    state: LibraryState | None = None,
) -> tuple[Album, ...]:
    """Return the albums currently installed in the library."""
    cat = catalog_entries() if entries is None else entries
    albums = _unique_albums(cat)
    if state is None:
        return albums
    return tuple(album for album in albums if album.asset in state.installed_assets)


def available_albums(
    entries: Sequence[CatalogEntry] | None = None,
    state: LibraryState | None = None,
) -> tuple[Album, ...]:
    """Return albums available for installation (not currently installed).

    Args:
        entries: Catalog entries to inspect; defaults to the bundled catalog.
        state: Library state holding ``installed_assets``.

    Returns:
        Tuple of albums currently uninstalled and available to install.
    """
    cat = catalog_entries() if entries is None else entries
    albums = _unique_albums(cat)
    if state is None:
        return ()
    return tuple(album for album in albums if album.asset not in state.installed_assets)


def install_album(
    state: LibraryState,
    asset: str | None = None,
    *,
    entries: Sequence[CatalogEntry] | None = None,
) -> bool:
    """Install (add) an album into the user's library.

    Args:
        state: Library state mutated in place.
        asset: Optional album asset basename; defaults to the highlighted album.
        entries: Optional catalog sequence; defaults to ``catalog_entries()``.

    Returns:
        True if the album was newly installed, False if already installed or empty.
    """
    cat = catalog_entries() if entries is None else entries
    target_asset = asset
    title = asset or ""
    if target_asset is None:
        if not cat:
            return False
        focused = cat[state.selected % len(cat)].album
        target_asset = focused.asset
        title = focused.title
    else:
        for entry in cat:
            if entry.album.asset == target_asset:
                title = entry.album.title
                break
    already = target_asset in state.installed_assets
    if not already and state.release_catalog is not None:
        try:
            release = state.release_catalog[target_asset]
            releases.install(release, progress=state.progress or (lambda *_: None))
        except (OSError, KeyError, releases.ReleaseError) as error:
            state.note = f"Could not install {title}: {error}"
            return False
    state.installed_assets.add(target_asset)
    state.note = f"{title} is already in library" if already else f"Added {title} to library"
    return not already


def uninstall_album(
    state: LibraryState,
    asset: str | None = None,
    *,
    entries: Sequence[CatalogEntry] | None = None,
) -> bool:
    """Uninstall (remove) an album from the user's library.

    Uninstalled albums remain in the catalog's available-for-installation list
    and can be reinstalled anytime with ``A`` or ``install_album``.

    Args:
        state: Library state mutated in place.
        asset: Optional album asset basename; defaults to the highlighted album.
        entries: Optional catalog sequence; defaults to ``catalog_entries()``.

    Returns:
        True if the album was removed, False if it was already uninstalled or empty.
    """
    cat = catalog_entries() if entries is None else entries
    target_asset = asset
    title = asset or ""
    if target_asset is None:
        if not cat:
            return False
        focused = cat[state.selected % len(cat)].album
        target_asset = focused.asset
        title = focused.title
    else:
        for entry in cat:
            if entry.album.asset == target_asset:
                title = entry.album.title
                break
    if target_asset not in state.installed_assets:
        state.note = f"{title} is not installed (press A to install)"
        return False
    if state.release_catalog is not None:
        try:
            releases.uninstall(target_asset)
            stem = _asset_stem(target_asset)
            cache = album_cache_dir(state.download_cache)
            for path in cache.glob(f"{stem}-*"):
                if re.fullmatch(
                    r"[0-9a-f]{16}(?:-t[0-9]+)?-r[0-9]+(?:\.(?:mp3|json)|-a[0-9]+\.npz)",
                    path.name[len(stem) + 1 :],
                ):
                    path.unlink(missing_ok=True)
        except OSError as error:
            state.note = f"Could not remove {title}: {error}"
            # An atomic rename may already have unpublished the install.
            if releases.installed_bundle(target_asset) is None:
                state.installed_assets.discard(target_asset)
            return False
    state.installed_assets.remove(target_asset)
    state.note = f"Removed {title} from library (available to install with A)"
    return True


def rate_album(
    state: LibraryState,
    stars: int,
    asset: str | None = None,
    *,
    entries: Sequence[CatalogEntry] | None = None,
) -> int:
    """Set or clear a 1-5 star rating on an album.

    Args:
        state: Library state mutated in place.
        stars: Star count from 0 to 5 (0 clears the rating).
        asset: Optional album asset basename; defaults to the highlighted album.
        entries: Optional catalog sequence; defaults to ``catalog_entries()``.

    Returns:
        Clamped star rating stored for the album (`0..5`).
    """
    cat = catalog_entries() if entries is None else entries
    clamped = max(0, min(5, int(stars)))
    target_asset = asset
    title = asset or ""
    if target_asset is None:
        if not cat:
            return 0
        focused = cat[state.selected % len(cat)].album
        target_asset = focused.asset
        title = focused.title
    else:
        for entry in cat:
            if entry.album.asset == target_asset:
                title = entry.album.title
                break
    if clamped == 0:
        state.ratings.pop(target_asset, None)
        state.note = f"Cleared rating for {title}"
    else:
        state.ratings[target_asset] = clamped
        state.note = f"Rated {title} {format_stars(clamped)}"
    return clamped


def format_stars(stars: int, *, color_mode: str = "truecolor") -> str:
    """Format a 0-5 star rating for terminal display."""
    clamped = max(0, min(5, int(stars)))
    if color_mode == "none":
        return "*" * clamped + "." * (5 - clamped)
    return "★" * clamped + "☆" * (5 - clamped)


def create_playlist(
    state: LibraryState,
    name: str,
    tracks: Sequence[tuple[str, int]] = (),
) -> str:
    """Create or select a playlist in `state.playlists` and mark it active.

    Args:
        state: Library state mutated in place.
        name: Playlist title; whitespace is stripped and defaults to ``Playlist N``.
        tracks: Optional initial ``(album_asset, track_number)`` items.

    Returns:
        The normalized playlist name.
    """
    cleaned = _single_column(name).strip()
    if not cleaned:
        cleaned = f"Playlist {len(state.playlists) + 1}"
    existing = state.playlists.setdefault(cleaned, [])
    for item in tracks:
        if item not in existing:
            existing.append(item)
    state.active_playlist = cleaned
    state.note = f"Created playlist '{cleaned}' ({len(existing)} tracks)"
    return cleaned


def add_to_playlist(
    state: LibraryState,
    entry: CatalogEntry | None = None,
    *,
    name: str | None = None,
    entries: Sequence[CatalogEntry] | None = None,
) -> str:
    """Add a movement to the named or active playlist, creating one if needed.

    Args:
        state: Library state mutated in place.
        entry: Movement to add; defaults to the currently highlighted movement.
        name: Playlist name; defaults to ``state.active_playlist`` or ``Favorites``.
        entries: Optional catalog fallback when `entry` is omitted.

    Returns:
        The playlist name that received the track.
    """
    cat = catalog_entries() if entries is None else entries
    chosen = entry
    if chosen is None and cat:
        chosen = cat[state.selected % len(cat)]
    playlist_name = (name or state.active_playlist or "Favorites").strip()
    if playlist_name not in state.playlists:
        playlist_name = create_playlist(state, playlist_name)
    state.active_playlist = playlist_name
    if chosen is not None:
        key = (chosen.album.asset, chosen.track.number)
        bucket = state.playlists[playlist_name]
        if key not in bucket:
            bucket.append(key)
        state.note = f"Added '{chosen.track.title}' to playlist '{playlist_name}'"
    return playlist_name


def search_entries(
    entries: Sequence[CatalogEntry],
    query: str,
) -> tuple[CatalogEntry, ...]:
    """Filter catalog movements matching `query` across band, album, blurb, or track.

    Args:
        entries: Source catalog entries.
        query: Case-insensitive search substring. Empty query returns `entries`.

    Returns:
        Matching catalog entries in their existing order.
    """
    needle = query.strip().casefold()
    if not needle:
        return tuple(entries)
    matched: list[CatalogEntry] = []
    for entry in entries:
        haystack = " ".join(
            (
                entry.album.artist,
                entry.album.band,
                entry.album.title,
                entry.album.description,
                entry.track.title,
            )
        ).casefold()
        if needle in haystack:
            matched.append(entry)
    return tuple(matched)


def shuffle_all(
    state: LibraryState,
    entries: Sequence[CatalogEntry] | None = None,
    *,
    seed: int | None = None,
) -> tuple[CatalogEntry, ...]:
    """Shuffle all installed movements and queue them on `state`.

    Args:
        state: Library state mutated in place.
        entries: Catalog entries to shuffle; defaults to ``catalog_entries()``.
        seed: Optional deterministic RNG seed for tests.

    Returns:
        The shuffled tuple of installed ``CatalogEntry`` rows.
    """
    cat = tuple(catalog_entries() if entries is None else entries)
    pool = [entry for entry in cat if entry.album.asset in state.installed_assets]
    rng = random.Random(seed)
    if len(pool) > 1:
        original_first = pool[0]
        rng.shuffle(pool)
        if pool[0] == original_first:
            pool.append(pool.pop(0))
    state.shuffled_queue = tuple((e.album.asset, e.track.number) for e in pool)
    if pool and cat:
        first = pool[0]
        for idx, entry in enumerate(cat):
            if entry.album.asset == first.album.asset and entry.track.number == first.track.number:
                state.selected = idx
                break
    state.note = f"Shuffled {len(pool)} installed tracks"
    return tuple(pool)


_KEY_ACTIONS = {
    "j": "next",
    "J": "next",
    "down": "next",
    "k": "prev",
    "K": "prev",
    "up": "prev",
    "h": "album_prev",
    "H": "album_prev",
    "left": "album_prev",
    "l": "album_next",
    "L": "album_next",
    "right": "album_next",
    "[": "track_prev",
    "]": "track_next",
    "tab": "details",
    "\t": "details",
    "o": "score",
    "O": "score",
    "a": "install",
    "A": "install",
    "r": "uninstall",
    "R": "uninstall",
    "b": "band_page",
    "B": "band_page",
    "v": "album_page",
    "V": "album_page",
    "i": "available_page",
    "I": "available_page",
    "p": "playlist_add_or_page",
    "P": "playlist_page",
    "c": "playlist_create",
    "C": "playlist_create",
    "/": "search",
    "*": "rate_cycle",
    "1": "rate_1",
    "2": "rate_2",
    "3": "rate_3",
    "4": "rate_4",
    "5": "rate_5",
    "x": "shuffle",
    "X": "shuffle",
    "pgdn": "page_down",
    "pgup": "page_up",
    "f1": "help",
    "t": "theme",
    "T": "theme",
    "home": "first",
    "g": "first",
    "end": "last",
    "G": "last",
    "N": "commission",
    "enter": "open",
    "s": "sort",
    "S": "sort",
    "?": "help",
    "esc": "esc",
    "q": "quit",
    "Q": "quit",
    "quit": "quit",
}


# PageUp and PageDown repeat the vertical key this many times.
_PAGE_STEP = 5


def _step_band(state: LibraryState, entries: Sequence[CatalogEntry], delta: int) -> None:
    """Move selection vertically to the next or previous band in `entries`."""
    if not entries:
        return
    bands = _unique_bands(entries)
    if not bands:
        return
    current_band = entries[state.selected % len(entries)].album.band.casefold()
    band_idx = next((i for i, b in enumerate(bands) if b.casefold() == current_band), 0)
    next_band = bands[(band_idx + delta) % len(bands)]
    target_albums = _band_albums(entries, next_band)
    if target_albums:
        state.selected = _first_entry_index_for_album(entries, target_albums[0].asset)


def _step_album_in_band(state: LibraryState, entries: Sequence[CatalogEntry], delta: int) -> None:
    """Move selection horizontally to the next or previous album of the highlighted band."""
    if not entries:
        return
    current = entries[state.selected % len(entries)].album
    albums = _band_albums(entries, current.band)
    if not albums:
        return
    album_idx = next((i for i, a in enumerate(albums) if a.asset == current.asset), 0)
    next_album = albums[(album_idx + delta) % len(albums)]
    state.selected = _first_entry_index_for_album(entries, next_album.asset)


def _step_track_in_album(state: LibraryState, entries: Sequence[CatalogEntry], delta: int) -> None:
    """Move selection to the next or previous movement within the highlighted album."""
    if not entries:
        return
    current = entries[state.selected % len(entries)]
    album_indices = [i for i, e in enumerate(entries) if e.album.asset == current.album.asset]
    if not album_indices:
        return
    pos = (
        album_indices.index(state.selected % len(entries))
        if (state.selected % len(entries)) in album_indices
        else 0
    )
    state.selected = album_indices[(pos + delta) % len(album_indices)]


def _leave_playlists(state: LibraryState) -> None:
    state.page = state.playlist_return_page
    state.show_details = state.playlist_return_details
    state.playlist_pending = None
    state.playlist_view = ""
    state.playlist_focus = 0


def _playlist_key(state: LibraryState, key: str) -> str:
    """Keep playlist navigation and name editing separate from the album cursor."""
    if state.playlist_input_active:
        if key == "esc":
            state.playlist_input_active = False
            state.playlist_draft = state.playlist_rename = state.note = ""
        elif key == "enter":
            name = _single_column(state.playlist_draft).strip()
            old = state.playlist_rename
            if not name or (name != old and name in state.playlists):
                state.note = "Enter a unique playlist name"
                return "stay"
            if old:
                state.playlists = {
                    name if label == old else label: items
                    for label, items in state.playlists.items()
                }
                if state.active_playlist == old:
                    state.active_playlist = name
                state.note = f"Renamed playlist to '{name}'"
            else:
                name = create_playlist(state, name)
            state.playlist_focus = list(state.playlists).index(name)
            state.playlist_input_active = False
            state.playlist_draft = state.playlist_rename = ""
            if state.playlist_pending is not None:
                add_to_playlist(state, state.playlist_pending, name=name, entries=())
                _leave_playlists(state)
        elif key == "backspace":
            state.playlist_draft = state.playlist_draft[:-1]
        elif len(key) == 1 and key.isprintable() and len(state.playlist_draft) < 80:
            state.playlist_draft += key
        return "stay"
    if key in ("q", "Q"):
        return "quit"
    if key in ("t", "T"):
        return "theme"
    if key in ("esc", "P"):
        if state.playlist_view:
            state.playlist_focus = list(state.playlists).index(state.playlist_view)
            state.playlist_view = ""
        else:
            _leave_playlists(state)
        state.note = ""
        return "stay"
    names = list(state.playlists)
    count = (
        len(state.playlists[state.playlist_view])
        if state.playlist_view
        else len(names) + int(state.playlist_pending is not None)
    )
    if key in ("j", "down", "k", "up") and count:
        state.playlist_focus = (state.playlist_focus + (1 if key in ("j", "down") else -1)) % count
    elif not state.playlist_view:
        index = state.playlist_focus
        if key in ("c", "C") or (key == "enter" and state.playlist_pending and index == len(names)):
            state.playlist_input_active = True
            state.note = ""
        elif index < len(names):
            name = names[index]
            if key in ("r", "R") and state.playlist_pending is None:
                state.playlist_input_active = True
                state.playlist_rename = state.playlist_draft = name
                state.note = ""
            elif key == "enter":
                if state.playlist_pending is not None:
                    add_to_playlist(state, state.playlist_pending, name=name, entries=())
                    _leave_playlists(state)
                else:
                    state.playlist_view = name
                    state.playlist_focus = 0
    return "stay"


def apply_library_key(
    state: LibraryState,
    key: str,
    *,
    count: int,
    entries: Sequence[CatalogEntry] | None = None,
) -> str:
    """Apply one library key.

    When `entries` is supplied on the main library page, vertical keys (`j`/`k`
    and `↑`/`↓`) scroll bands on the left, while horizontal keys (`h`/`l` and
    `←`/`→`) scroll the highlighted band's albums in the middle and right third.
    `Tab` toggles album details, `A` and `R` add/remove the highlighted album
    from the library, `B` and `V` open the Band and Album pages, `I` views
    albums available for installation, `C`/`P` create and view playlists, `/`
    searches, `1`-`5` and `*` rate the album, `X` shuffles all, PageUp/PageDown
    move five rows, `T` asks the caller for the next theme, and `Enter` plays
    natively.

    Args:
        state: Selection, page, and library management state, mutated in place.
        key: Action name from the key decoder.
        count: Number of movements. Zero disables opening and movement.
        entries: Optional catalog entries for band/album structured navigation.

    Returns:
        ``quit``, ``open``, ``sort``, ``theme``, ``commission``, or ``stay``.
    """
    if key == "quit":
        return "quit"

    # Handle interactive search query typing mode.
    if state.search_active:
        if key == "esc":
            state.search_active = False
            state.search_query = ""
            state.note = "Cleared search"
            return "stay"
        if key == "enter":
            state.search_active = False
            state.note = (
                f"Search filter: '{state.search_query}'" if state.search_query else "Search cleared"
            )
            return "stay"
        if key == "backspace":
            state.search_query = state.search_query[:-1]
            state.selected = 0
            return "stay"
        if len(key) == 1 and key.isprintable():
            state.search_query += key
            state.selected = 0
            return "stay"
        return "stay"

    # The guide works on every page, playlists included, but not while a name is typed.
    if not state.playlist_input_active and (state.show_help or _KEY_ACTIONS.get(key) == "help"):
        return _help_key(state, _KEY_ACTIONS.get(key))

    if state.playlist_input_active or state.page == "playlists":
        return _playlist_key(state, key)

    action = _KEY_ACTIONS.get(key)
    if action is None:
        return "stay"
    if action == "quit":
        return "quit"
    if action == "theme":
        return "theme"
    if action in {"page_down", "page_up"}:
        step = "down" if action == "page_down" else "up"
        for _ in range(_PAGE_STEP):
            apply_library_key(state, step, count=count, entries=entries)
        return "stay"
    if action == "esc":
        if state.show_details or state.page != "library":
            state.show_details = False
            state.page = "library"
        elif state.search_query:
            state.search_query = ""
            state.note = "Cleared search filter"
        return "stay"
    if action == "commission":
        return action
    if action == "score":
        # View score lives in album details and on the album page.
        return "score" if state.show_details or state.page == "album" else "stay"
    if action == "sort":
        state.sort_mode = "album" if state.sort_mode == "band" else "band"
        return "sort"
    if action == "details":
        state.show_details = not state.show_details
        if state.show_details:
            state.page = "album"
        elif state.page == "album":
            state.page = "library"
        return "stay"
    if action == "band_page":
        state.page = "library" if state.page == "band" else "band"
        state.show_details = False
        return "stay"
    if action == "album_page":
        if state.page == "album":
            state.page = "library"
            state.show_details = False
        else:
            state.page = "album"
            state.show_details = True
        return "stay"
    if action == "available_page":
        state.page = "library" if state.page == "available" else "available"
        state.show_details = False
        return "stay"
    if action in {"playlist_page", "playlist_add_or_page", "playlist_create"}:
        catalog = catalog_entries() if entries is None else entries
        state.playlist_return_page = state.page
        state.playlist_return_details = state.show_details
        state.page = "playlists"
        state.show_details = False
        state.playlist_focus = 0
        state.note = ""
        if action == "playlist_add_or_page":
            if not catalog:
                _leave_playlists(state)
                return "stay"
            state.playlist_pending = catalog[state.selected % len(catalog)]
        if action == "playlist_create":
            state.playlist_input_active = True
        return "stay"
    if action == "search":
        state.search_active = True
        state.note = "Search: type query, Enter to apply, Esc to clear"
        return "stay"
    if action == "install":
        install_album(state, entries=entries)
        return "stay"
    if action == "uninstall":
        uninstall_album(state, entries=entries)
        return "stay"
    if action == "rate_cycle":
        cat = catalog_entries() if entries is None else entries
        if cat and count > 0:
            asset = cat[state.selected % len(cat)].album.asset
            current_stars = state.ratings.get(asset, 0)
            rate_album(state, (current_stars + 1) % 6, asset=asset, entries=cat)
        return "stay"
    if action.startswith("rate_"):
        stars = int(action.split("_")[1])
        rate_album(state, stars, entries=entries)
        return "stay"
    if action == "shuffle":
        shuffle_all(state, entries=entries)
        return "stay"
    if count <= 0:
        state.selected = 0
        return "stay"
    if action == "open":
        state.selected %= count
        return action
    if action == "album_next":
        if entries is not None:
            _step_album_in_band(state, entries, 1)
        else:
            state.selected = (state.selected + 1) % count
        return "stay"
    if action == "album_prev":
        if entries is not None:
            _step_album_in_band(state, entries, -1)
        else:
            state.selected = (state.selected - 1) % count
        return "stay"
    if action == "track_next":
        if entries is not None:
            _step_track_in_album(state, entries, 1)
        else:
            state.selected = (state.selected + 1) % count
        return "stay"
    if action == "track_prev":
        if entries is not None:
            _step_track_in_album(state, entries, -1)
        else:
            state.selected = (state.selected - 1) % count
        return "stay"
    if action == "next":
        if (
            entries is not None
            and state.page == "library"
            and not state.show_details
            and state.sort_mode == "band"
        ):
            _step_band(state, entries, 1)
        elif entries is not None and (state.page == "album" or state.show_details):
            _step_track_in_album(state, entries, 1)
        else:
            state.selected = (state.selected + 1) % count
    elif action == "prev":
        if (
            entries is not None
            and state.page == "library"
            and not state.show_details
            and state.sort_mode == "band"
        ):
            _step_band(state, entries, -1)
        elif entries is not None and (state.page == "album" or state.show_details):
            _step_track_in_album(state, entries, -1)
        else:
            state.selected = (state.selected - 1) % count
    elif action == "first":
        state.selected = 0
    elif action == "last":
        state.selected = count - 1
    return "stay"


def _resort_preserving_selection(
    entries: Sequence[CatalogEntry], selected: int, mode: str
) -> tuple[tuple[CatalogEntry, ...], int]:
    """Reorder library rows without changing the highlighted movement."""
    if not entries:
        return (), 0
    focused = entries[selected % len(entries)]
    ordered = sort_entries_by(entries, mode)
    index = next(
        i
        for i, entry in enumerate(ordered)
        if entry.album.asset == focused.album.asset and entry.track.number == focused.track.number
    )
    return ordered, index


def _blank(width: int, palette: Palette) -> list[Cell]:
    return _text_row("", width, palette.foreground, palette.background)


def _chrome(height: int, *, has_note: bool) -> tuple[int, int, int]:
    """Reserve header, note, and hint rows without consuming the selection."""
    if height <= 1:
        return 0, 0, 0
    spare = height - 1
    hint = 1 if spare >= 1 else 0
    spare -= hint
    header = 3 if spare >= 10 else (1 if spare >= 1 else 0)
    spare -= header
    note = 1 if has_note and spare >= 1 else 0
    return header, note, hint


def _window_start(focus: int, size: int, total: int) -> int:
    """Choose a window that contains `focus`."""
    if size <= 0 or total <= 0:
        return 0
    if total <= size:
        return 0
    start = max(0, min(focus - size // 3, total - size))
    if focus < start:
        start = focus
    if focus >= start + size:
        start = focus - size + 1
    return start


_HELP_SECTIONS: tuple[tuple[str, tuple[tuple[str, str], ...]], ...] = (
    (
        "GETTING AROUND",
        (
            ("j / down, k / up", "next / previous band or track"),
            ("h / l, ← / →", "previous / next album"),
            ("[ / ]", "previous / next track"),
            ("Tab", "show the album's tracks"),
            ("o", "view score (album details, album page)"),
            ("PgUp / PgDn", "move five rows"),
            ("Home / End", "first or last item"),
            ("Esc", "go back or clear a search"),
        ),
    ),
    (
        "PLAYING",
        (
            ("Enter", "play the selected movement"),
            ("x", "shuffle everything installed"),
            ("mouse click", "select; click again to play"),
            ("mouse wheel", "scroll up and down"),
        ),
    ),
    (
        "WHILE A MOVEMENT PLAYS",
        (
            ("Space or k", "pause or resume"),
            ("l", "faster: 1x, 2x, 4x"),
            ("j", "rewind: 1x, 2x, 4x"),
            (", / .", "skip back / ahead 10 seconds"),
            ("← / →", "previous / next movement"),
            ("f / m / g", "full screen / motion / detail"),
            ("click timeline", "jump to that point"),
            ("Tab", "play along with the band"),
            ("o", "score view over the picture"),
            ("q or Esc", "back to the library"),
        ),
    ),
    (
        "PLAYING ALONG (TAB)",
        (
            ("a s d f j k l ;", "naturals: C D E F G A B C"),
            ("w e  i o p", "the sharps above them"),
            ("1-5", "choose an instrument"),
            (", . - = [ ]", "octave, volume, tone"),
            ("/ \\ ' 0", "vibrato, space, sustain, key lock"),
            ("?", "every play-along key"),
            ("Tab or Esc", "stop playing along"),
        ),
    ),
    (
        "PAGES AND YOUR LIBRARY",
        (
            ("b / v / i", "band / album / install pages"),
            ("a / r", "install / remove the album"),
            ("p / P / C", "add to / browse / new playlist"),
            ("/", "search bands, albums, tracks"),
            ("1-5 or *", "rate the album"),
            ("s", "sort by band or album"),
            ("N", "write a commission prompt"),
        ),
    ),
    (
        "LOOK AND FEEL",
        (
            ("T", "next theme (also while playing)"),
            ("? or F1", "this guide"),
            ("q", "leave the library"),
        ),
    ),
)
# Key-name column width in the guide; every key name above fits.
_HELP_KEYS = 16


def _help_lines() -> tuple[str, ...]:
    """Return the guide as plain lines: intro, then each section's keys."""
    lines = [
        f"WATCH MUSIC · HOW TO USE THE LIBRARY · {VERSION_LABEL}",
        "",
        "Enter plays the selected movement in the terminal.",
        "Use the arrow keys or the mouse to move around; nothing here needs typing.",
    ]
    for title, items in _HELP_SECTIONS:
        lines.append(title)
        lines.extend(f"  {keys:<{_HELP_KEYS}}  {text}" for keys, text in items)
        lines.append("")
    lines.append("Press Esc or ? to close this guide.")
    return tuple(lines)


def _ornamented(heading: str, palette: Palette, color_mode: str) -> str:
    """Flank a heading with the theme's ornament; color-off output stays plain."""
    ornament = chrome_for(palette).ornament
    if not ornament or color_mode == "none":
        return heading
    return f"{ornament} {heading} {ornament}"


def _help_frame(
    width: int, height: int, palette: Palette, color_mode: str, scroll: int = 0
) -> tuple[list[list[Cell]], int]:
    """Paint the guide in one column, or two when the terminal is wide enough.

    The intro spans the width; sections then flow down the left column and continue
    in the right one. Section titles use the accent, key names the foreground, and
    descriptions the muted role. The last row always says how to close the guide.
    A guide taller than the screen shows a window from `scroll`, and its last row
    also says how to scroll and which lines are showing.

    Returns:
        The rows and the scroll position actually used, clamped to the guide.
    """
    bg = palette.background
    lines = _help_lines()
    intro, closing = lines[:4], lines[-1]
    rows: list[list[Cell]] = []
    for index, text in enumerate(intro):
        if index == 0:
            text = _ornamented(text, palette, color_mode)
        color = palette.accent if index == 0 else palette.foreground
        for line in textwrap.wrap(text, width=max(8, width - 2)) or [""]:
            rows.append(_text_row(f" {line}", width, color, bg))
    rows.append(_blank(width, palette))
    blocks: list[list[tuple[str, str, str]]] = []
    for title, items in _HELP_SECTIONS:
        block = [(title, "", "title")]
        block += [(keys, text, "item") for keys, text in items]
        block.append(("", "", "gap"))
        blocks.append(block)
    widest = max(len(text) for _, items in _HELP_SECTIONS for _, text in items)
    columns = 2 if width // 2 >= 3 + _HELP_KEYS + 2 + widest else 1
    col_width = width // columns
    flat = [line for block in blocks for line in block]
    if columns == 2:
        half = (len(flat) + 1) // 2
        # Break between sections, not inside one.
        split = 0
        for block in blocks:
            if split and split + len(block) > half + 2:
                break
            split += len(block)
        sides = [flat[:split], flat[split:]]
    else:
        sides = [flat]
    body_rows = max(len(side) for side in sides)
    for line_index in range(body_rows):
        row = _text_row("", width, palette.foreground, bg)
        for side_index, side in enumerate(sides):
            if line_index >= len(side):
                continue
            keys, text, kind = side[line_index]
            left = side_index * col_width + 1
            if kind == "title":
                _put(row, left, keys[: col_width - 2], palette.accent, bg)
            elif kind == "item":
                _put(row, left + 2, keys[: col_width - 4], palette.foreground, bg)
                text_at = left + 2 + _HELP_KEYS + 2
                _put(
                    row, text_at, text[: max(0, left + col_width - text_at - 1)], palette.muted, bg
                )
        rows.append(row)
    window = max(0, height - 1)
    scroll = max(0, min(scroll, len(rows) - window))
    body = rows[scroll : scroll + window]
    while len(body) < window:
        body.append(_blank(width, palette))
    if len(rows) > window:
        last = min(len(rows), scroll + window)
        closing = f"↑↓ scroll · lines {scroll + 1}-{last} of {len(rows)} · {closing}"
    if height >= 1:
        body.append(_text_row(f" {closing}", width, palette.warning, bg))
    return body[:height], scroll


@dataclass(frozen=True, slots=True)
class _Button:
    """One action-bar button: the key it sends, its key cap, label, and priority.

    Essential buttons are always shown. `rank` orders the rest when space runs
    short (lower first); buttons are still drawn in their listed order.
    """

    key: str
    cap: str
    label: str
    essential: bool = False
    rank: int = 5


_HELP_SCROLL = {"next": 1, "prev": -1, "page_down": _PAGE_STEP, "page_up": -_PAGE_STEP}


def _help_key(state: LibraryState, action: str | None) -> str:
    """Open, scroll, or close the guide; other keys wait until it closes.

    `help_scroll` may run past the end here; `compose_library` clamps it to the
    guide's height for the current screen.
    """
    if action in {"quit", "theme"}:
        return action
    if not state.show_help:
        state.show_help, state.help_scroll = True, 0
    elif action in {"esc", "help"}:
        state.show_help, state.help_scroll = False, 0
    elif action in _HELP_SCROLL:
        state.help_scroll = max(0, state.help_scroll + _HELP_SCROLL[action])
    elif action == "first":
        state.help_scroll = 0
    elif action == "last":
        state.help_scroll = 1 << 16
    return "stay"


def _buttons(state: LibraryState) -> tuple[_Button, ...]:
    """Choose the action bar's buttons for the current page and input mode."""
    if state.show_help:
        return (
            _Button("esc", "Esc", "Close guide", True),
            _Button("down", "↑↓", "Scroll"),
            _Button("t", "t", "Theme"),
            _Button("q", "q", "Quit", True),
        )
    if state.search_active:
        return (
            _Button("enter", "Enter", "Apply search", True),
            _Button("esc", "Esc", "Clear", True),
            _Button("backspace", "⌫", "Delete"),
        )
    if state.playlist_input_active:
        return (_Button("enter", "Enter", "Save name", True), _Button("esc", "Esc", "Cancel", True))
    if state.page == "playlists":
        if state.playlist_pending is not None:
            return (
                _Button("enter", "Enter", "Add here", True),
                _Button("down", "↑↓", "Choose"),
                _Button("c", "c", "New playlist"),
                _Button("esc", "Esc", "Cancel", True),
            )
        return (
            _Button("enter", "Enter", "Open", True),
            _Button("down", "↑↓", "Choose"),
            _Button("c", "c", "New"),
            _Button("r", "r", "Rename"),
            _Button("esc", "Esc", "Back", True),
            _Button("?", "?", "Help", True),
        )
    tail = (
        _Button("t", "t", "Theme", rank=0),
        _Button("?", "?", "Help", True),
        _Button("q", "q", "Quit", True),
    )
    if state.page == "available":
        return (
            _Button("a", "a", "Install", True),
            _Button("r", "r", "Remove"),
            _Button("down", "↑↓", "Choose"),
            _Button("esc", "Esc", "Back", True),
            *tail,
        )
    if state.page == "band":
        return (
            _Button("enter", "Enter", "Play", True),
            _Button("right", "←→", "Album"),
            _Button("v", "v", "Album page"),
            _Button("N", "N", "Commission", rank=6),
            _Button("esc", "Esc", "Back", True),
            *tail,
        )
    if state.page == "album" or state.show_details:
        return (
            _Button("enter", "Enter", "Play", True),
            _Button("down", "↑↓", "Track"),
            _Button("right", "←→", "Album"),
            _Button("o", "o", "Score", rank=1),
            _Button("p", "p", "Add to playlist"),
            _Button("esc", "Esc", "Back", True),
            *tail,
        )
    return (
        _Button("enter", "Enter", "Play", True),
        _Button("down", "↑↓", "Band"),
        _Button("right", "←→", "Album"),
        _Button("tab", "Tab", "Tracks"),
        _Button("/", "/", "Search"),
        _Button("x", "x", "Shuffle"),
        _Button("N", "N", "Commission", rank=6),
        *tail,
    )


def action_bar(state: LibraryState, width: int, color_mode: str) -> list[tuple[int, int, _Button]]:
    """Lay out the action bar: ``(first column, end column, button)`` per button.

    Essential buttons (the main action, a way back, help, and quit) are always
    kept; the rest are added in order while they fit. The layout is shared by the
    painter and by mouse hit-testing.

    Args:
        state: Library state that decides the page's buttons.
        width: Row width in character cells.
        color_mode: ``none`` brackets key caps; color modes draw them as chips.

    Returns:
        Zero-based, end-exclusive column spans in display order.
    """
    buttons = _buttons(state)

    def size(button: _Button) -> int:
        cap = f"[{button.cap}]" if color_mode == "none" else f" {button.cap} "
        return len(cap) + 1 + len(button.label) + 2

    chosen = {button for button in buttons if button.essential}
    used = 1 + sum(size(button) for button in chosen)
    for button in sorted(buttons, key=lambda item: item.rank):
        if button not in chosen and used + size(button) <= width:
            chosen.add(button)
            used += size(button)
    spans = []
    col = 1
    for button in buttons:
        if button in chosen:
            end = col + size(button) - 2
            if end > width:
                break
            spans.append((col, end, button))
            col += size(button)
    return spans


def _action_row(state: LibraryState, width: int, palette: Palette, color_mode: str) -> list[Cell]:
    """Paint the action bar: key-cap chips followed by plain-language labels."""
    bg = palette.background
    row = _text_row("", width, palette.muted, bg)
    for col, _end, button in action_bar(state, width, color_mode):
        if color_mode == "none":
            cap = f"[{button.cap}]"
            _put(row, col, cap, palette.foreground, bg)
        else:
            cap = f" {button.cap} "
            _put(row, col, cap, palette.background, palette.accent)
        _put(row, col + len(cap) + 1, button.label, palette.foreground, bg)
    return row


def _stamp_cvm_badge(
    rows: list[list[Cell]],
    palette: Palette,
    color_mode: str,
) -> None:
    """Stamp the CVM letter badge into the top-left of `rows`."""
    if not rows:
        return
    width = len(rows[0])
    if len(rows) >= 3 and width >= 16:
        badge = cvm_cells(palette, color_mode=color_mode)
        for r_idx, badge_row in enumerate(badge[: len(rows)]):
            for c_idx, cell in enumerate(badge_row[:width]):
                rows[r_idx][c_idx] = cell
    elif width >= 12:
        _put(rows[0], 0, "CVM", palette.accent, palette.background)


def _header_rows(
    width: int,
    header_height: int,
    palette: Palette,
    *,
    selected: int,
    count: int,
    sort_mode: str,
    theme_label: str,
    state: LibraryState,
    entries: Sequence[CatalogEntry],
    color_mode: str,
) -> list[list[Cell]]:
    """Paint the header with the CVM letter badge, status, and sort mode."""
    if header_height <= 0:
        return []
    rows = [_blank(width, palette) for _ in range(header_height)]
    if width < 8:
        _put(rows[0], 0, "AAV"[:width], palette.accent, palette.background)
        return rows

    _stamp_cvm_badge(rows, palette, color_mode)
    offset = 8 if (header_height >= 3 and width >= 24) else (4 if width >= 20 else 0)

    page_titles = {
        "library": "WATCH MUSIC · AAV LIBRARY",
        "band": "WATCH MUSIC · BAND PAGE",
        "album": "WATCH MUSIC · ALBUM PAGE",
        "available": "WATCH MUSIC · AVAILABLE ALBUMS",
        "playlists": "WATCH MUSIC · PLAYLISTS",
    }
    heading = page_titles.get(state.page, "WATCH MUSIC · AAV LIBRARY")
    if state.show_details and state.page == "library":
        heading = "WATCH MUSIC · ALBUM DETAILS"
    heading = _ornamented(heading, palette, color_mode)
    _put(rows[0], offset, heading[: max(0, width - offset)], palette.accent, palette.background)

    theme = theme_label.split(" · ", 1)[0].upper()
    theme_at = max(0, width - len(theme) - 1)
    if theme and theme_at >= offset + 12:
        _put(rows[0], theme_at, theme, palette.muted, palette.background)
    counter = f"{selected + 1}/{count}" if count else "0/0"
    sort_label = f"{sort_mode.upper()} SORT"
    room_end = theme_at if theme and theme_at >= offset + 12 else width
    sort_at = max(offset + 12, room_end - len(sort_label) - 1)
    if sort_at + len(sort_label) <= room_end:
        _put(rows[0], sort_at, sort_label, palette.muted, palette.background)
        room_end = sort_at - 1
    if offset + len(heading) + 2 + len(counter) <= room_end:
        _put(
            rows[0],
            room_end - len(counter) - 1,
            counter,
            palette.muted,
            palette.background,
        )

    if header_height >= 3:
        all_albums = _unique_albums(entries)
        inst_count = sum(1 for a in all_albums if a.asset in state.installed_assets)
        avail_count = len(all_albums) - inst_count
        sub_bits = [
            "cmd: cvm",
            f"installed: {inst_count}/{len(all_albums)}",
            f"available: {avail_count}",
        ]
        if state.active_playlist:
            p_len = len(state.playlists.get(state.active_playlist, ()))
            sub_bits.append(f"playlist: {state.active_playlist} ({p_len})")
        if state.search_query or state.search_active:
            cursor = "_" if state.search_active else ""
            sub_bits.append(f"search: /{state.search_query}{cursor}")
        if state.shuffled_queue:
            sub_bits.append("shuffle: ON")
        sub_line = "  ·  ".join(sub_bits)
        _put(rows[1], offset, sub_line[: max(0, width - offset)], palette.muted, palette.background)

        base_nav = "[Tab] Tracks  [B] Band  [V] Album  [I] Install  [P] Playlists"
        nav_line = (
            f"{base_nav}  [N] Commission  [T] Theme  [?] Help"
            if width - offset >= 98
            else f"{base_nav}  [T] Theme  [?] Help"
        )
        _put(
            rows[2],
            offset,
            nav_line[: max(0, width - offset)],
            palette.foreground,
            palette.background,
        )
    return rows


def _paint_album_card(
    album: Album,
    card_width: int,
    card_height: int,
    palette: Palette,
    *,
    active: bool,
    index_label: str,
    state: LibraryState,
    color_mode: str,
) -> list[list[Cell]]:
    """Render one horizontal album card for the middle or right third."""
    if card_width <= 0 or card_height <= 0:
        return []
    border_fg = palette.accent if active else palette.border
    bg = palette.background
    rows = [_blank(card_width, palette) for _ in range(card_height)]
    installed = album.asset in state.installed_assets
    status_badge = "INSTALLED" if installed else "AVAILABLE"
    status_color = palette.success if installed else palette.warning
    stars = state.ratings.get(album.asset, 0)
    star_text = format_stars(stars, color_mode=color_mode)

    title_prefix = "▶ " if active else "  "
    header_text = f"{title_prefix}{index_label} {album.title}"
    _put(rows[0], 0, header_text[:card_width], border_fg if active else palette.foreground, bg)

    if card_height >= 2:
        clock = format_clock(album.duration_s)
        meta = f"  {status_badge} · {star_text} · {clock} · {len(album.tracks)} trk"
        _put(rows[1], 0, meta[:card_width], status_color if active else palette.muted, bg)

    if card_height >= 3:
        desc = album.description or "No album description."
        wrapped = textwrap.wrap(desc, width=max(8, card_width - 3))
        row_cursor = 2
        for line in wrapped[: max(1, min(3, card_height - 3))]:
            if row_cursor < card_height:
                _put(rows[row_cursor], 2, line[: max(0, card_width - 2)], palette.muted, bg)
                row_cursor += 1
        for track in album.tracks[: max(0, card_height - row_cursor)]:
            if row_cursor >= card_height:
                break
            t_line = f"  {track.number:02d} {track.title}"
            _put(
                rows[row_cursor],
                0,
                t_line[:card_width],
                palette.foreground if active else palette.muted,
                bg,
            )
            row_cursor += 1
    return rows


# A click target: content row, first column, end column (exclusive), and target.
# Targets are ("key", key), ("pick", catalog index), ("album", asset),
# ("band", band name), or ("playlist", focus index).
_Hit = tuple[int, int, int, tuple[str, object]]


def _record(hits: list[_Hit] | None, row: int, start: int, end: int, target) -> None:
    """Append a click target when the caller asked for them."""
    if hits is not None and end > start:
        hits.append((row, start, end, target))


def _compose_three_column_body(
    entries: Sequence[CatalogEntry],
    selected_index: int,
    width: int,
    body_height: int,
    palette: Palette,
    *,
    state: LibraryState,
    color_mode: str,
    hits: list[_Hit] | None = None,
) -> list[list[Cell]]:
    """Compose vertical bands on the left 1/3 and horizontal albums on the middle/right 2/3."""
    if body_height <= 0:
        return []
    focused_entry = entries[selected_index]
    focused_album = focused_entry.album
    focused_band = focused_album.band

    # Narrow or ultra-short fallback preserves the single `>` selection line.
    if width < 48 or body_height < 3:
        rows: list[list[Cell]] = []
        track = focused_entry.track
        number = f"{track.number:02d}"
        if width >= 56:
            text = f"> {focused_band} · {number}  {track.title}"
        elif width >= 24:
            text = f"> {number}  {track.title}"
        elif width >= 2:
            text = f">{track.title}"
        else:
            text = ">"
        rows.append(_text_row(text, width, palette.foreground, palette.selection))
        _record(hits, 0, 0, width, ("key", "enter"))
        while len(rows) < body_height:
            rows.append(_blank(width, palette))
        return rows[:body_height]

    left_w = max(18, min(26, width // 3))
    right_area_w = max(1, width - left_w - 1)
    mid_w = right_area_w // 2
    right_w = right_area_w - mid_w

    bands = _unique_bands(entries)
    band_focus = next(
        (i for i, b in enumerate(bands) if b.casefold() == focused_band.casefold()),
        0,
    )
    band_albums = _band_albums(entries, focused_band)
    album_focus = next(
        (i for i, a in enumerate(band_albums) if a.asset == focused_album.asset),
        0,
    )

    rows = [_blank(width, palette) for _ in range(body_height)]

    # Top column headers row inside body
    _put(rows[0], 1, "BANDS (↑/↓)"[: max(0, left_w - 1)], palette.accent, palette.background)
    rows[0][left_w] = Cell("│", palette.border, palette.background)
    carousel_hdr = (
        f"ALBUMS · {focused_band.upper()} (←/→)  "
        f"[{album_focus + 1}/{max(1, len(band_albums))}]  "
        "[Tab] Details  [A/R] Install/Uninstall"
    )
    _put(
        rows[0],
        left_w + 2,
        carousel_hdr[: max(0, right_area_w - 2)],
        palette.accent,
        palette.background,
    )

    list_rows = body_height - 1
    band_start = _window_start(band_focus, list_rows, len(bands))
    visible_bands = bands[band_start : band_start + list_rows]
    selected_band_row_offset = max(0, min(list_rows - 1, band_focus - band_start))

    # Paint horizontal album cards in the middle third and right third
    card_h = max(1, list_rows)
    primary_card = _paint_album_card(
        focused_album,
        max(1, mid_w - 1),
        card_h,
        palette,
        active=True,
        index_label=f"[{album_focus + 1}/{len(band_albums)}]",
        state=state,
        color_mode=color_mode,
    )
    secondary_album = (
        band_albums[(album_focus + 1) % len(band_albums)] if len(band_albums) > 1 else None
    )
    secondary_card = (
        _paint_album_card(
            secondary_album,
            max(1, right_w - 1),
            card_h,
            palette,
            active=False,
            index_label=f"[{(album_focus + 1) % len(band_albums) + 1}/{len(band_albums)}]",
            state=state,
            color_mode=color_mode,
        )
        if secondary_album is not None and right_w >= 12
        else []
    )

    for r_off in range(list_rows):
        row = rows[1 + r_off]
        row[left_w] = Cell("│", palette.border, palette.background)

        # Left 1/3: vertical band list
        if r_off < len(visible_bands):
            b_name = visible_bands[r_off]
            b_albums = _band_albums(entries, b_name)
            inst_n = sum(1 for a in b_albums if a.asset in state.installed_assets)
            is_sel_band = (band_start + r_off) == band_focus
            mark = ">" if is_sel_band else " "
            b_bg = palette.selection if is_sel_band else palette.background
            b_fg = palette.foreground if is_sel_band else palette.muted
            label = f"{mark} {b_name}"
            badge = f"{inst_n}/{len(b_albums)}"
            _record(hits, 1 + r_off, 0, left_w, ("band", b_name))
            for c in range(left_w):
                row[c] = Cell(" ", b_fg, b_bg)
            _put(row, 0, label[: max(0, left_w - len(badge) - 1)], b_fg, b_bg)
            if left_w >= len(badge) + 6:
                _put(
                    row,
                    left_w - len(badge) - 1,
                    badge,
                    palette.accent if is_sel_band else palette.muted,
                    b_bg,
                )

        # Middle 1/3 and Right 1/3: horizontal album cards
        if r_off < len(primary_card):
            for c_off, cell in enumerate(primary_card[r_off]):
                col = left_w + 1 + c_off
                if col < left_w + 1 + mid_w and col < width:
                    row[col] = cell
        if secondary_card and r_off < len(secondary_card):
            sep_col = left_w + 1 + mid_w
            if sep_col < width:
                row[sep_col] = Cell("⋮", palette.border, palette.background)
            for c_off, cell in enumerate(secondary_card[r_off]):
                col = left_w + 2 + mid_w + c_off
                if col < width:
                    row[col] = cell

        if r_off != selected_band_row_offset:
            _record(hits, 1 + r_off, left_w + 1, left_w + 1 + mid_w, ("key", "tab"))
            if secondary_card and secondary_album is not None:
                _record(
                    hits, 1 + r_off, left_w + 2 + mid_w, width, ("album", secondary_album.asset)
                )
        # On the active `>` row, span the selected movement title across the right area
        # so the highlighted band on the left and highlighted movement on the right align.
        if r_off == selected_band_row_offset:
            _record(hits, 1 + r_off, left_w + 1, width, ("key", "enter"))
            track = focused_entry.track
            dur = format_clock(max(0.0, movement_duration_s(focused_album, track)))
            t_text = f" ▶ {track.number:02d}  {track.title}  ({dur})"
            for c in range(left_w + 1, width):
                row[c] = Cell(" ", palette.foreground, palette.selection)
            _put(
                row,
                left_w + 1,
                t_text[: max(0, width - left_w - 1)],
                palette.foreground,
                palette.selection,
            )

    return rows


def _compose_album_details_body(
    entries: Sequence[CatalogEntry],
    selected_index: int,
    width: int,
    body_height: int,
    palette: Palette,
    *,
    state: LibraryState,
    color_mode: str,
    hits: list[_Hit] | None = None,
) -> list[list[Cell]]:
    """Compose the Tab Album Details / Album Page view."""
    if body_height <= 0:
        return []
    focused = entries[selected_index]
    album = focused.album
    installed = album.asset in state.installed_assets
    status = "INSTALLED" if installed else "AVAILABLE FOR INSTALLATION"
    stars = format_stars(state.ratings.get(album.asset, 0), color_mode=color_mode)

    rows: list[list[Cell]] = []
    clock = format_clock(album.duration_s)
    title_line = f" ALBUM PAGE · {credit_line(album)}   [{status}]   {stars}   {clock}"
    rows.append(_text_row(title_line, width, palette.accent, palette.background))

    if body_height >= 3 and album.description:
        for wrapped in textwrap.wrap(album.description, width=max(20, width - 4))[:2]:
            if len(rows) < body_height - 1:
                rows.append(_text_row(f"   {wrapped}", width, palette.muted, palette.background))

    album_entries = [
        (idx, entry) for idx, entry in enumerate(entries) if entry.album.asset == album.asset
    ]
    focus_in_album = next(
        (i for i, (cat_idx, _) in enumerate(album_entries) if cat_idx == selected_index),
        0,
    )
    avail_rows = max(1, body_height - len(rows))
    start = _window_start(focus_in_album, avail_rows, len(album_entries))
    for cat_idx, entry in album_entries[start : start + avail_rows]:
        is_sel = cat_idx == selected_index
        _record(hits, len(rows), 0, width, ("pick", cat_idx))
        rows.append(_track_row(width, palette, entry, selected=is_sel))

    while len(rows) < body_height:
        rows.append(_blank(width, palette))
    return rows[:body_height]


def _compose_band_page_body(
    entries: Sequence[CatalogEntry],
    selected_index: int,
    width: int,
    body_height: int,
    palette: Palette,
    *,
    state: LibraryState,
    color_mode: str,
    hits: list[_Hit] | None = None,
) -> list[list[Cell]]:
    """Compose the dedicated Band Page view."""
    if body_height <= 0:
        return []
    focused = entries[selected_index]
    band_name = focused.album.band
    band_albums = _band_albums(entries, band_name)
    genres, bio = _BAND_BIOS.get(
        band_name.casefold(),
        (
            "Experimental instrumental ensemble",
            focused.album.description or "Catalog recording artist.",
        ),
    )
    inst_count = sum(1 for a in band_albums if a.asset in state.installed_assets)
    total_dur = sum(a.duration_s for a in band_albums)

    rows: list[list[Cell]] = []
    hdr = (
        f" BAND PAGE · {band_name.upper()}   "
        f"({inst_count}/{len(band_albums)} albums installed · {format_clock(total_dur)} total)"
    )
    rows.append(_text_row(hdr, width, palette.accent, palette.background))
    if len(rows) < body_height - 1:
        rows.append(_text_row(f"   Genres: {genres}", width, palette.muted, palette.background))
    for wrapped in textwrap.wrap(bio, width=max(20, width - 4))[:2]:
        if len(rows) < body_height - 1:
            rows.append(_text_row(f"   {wrapped}", width, palette.foreground, palette.background))

    for album in band_albums:
        if len(rows) >= body_height:
            break
        is_sel = album.asset == focused.album.asset
        mark = ">" if is_sel else " "
        bg = palette.selection if is_sel else palette.background
        status = "INSTALLED" if album.asset in state.installed_assets else "AVAILABLE"
        stars = format_stars(state.ratings.get(album.asset, 0), color_mode=color_mode)
        track_part = f" · {focused.track.title}" if is_sel else ""
        _record(hits, len(rows), 0, width, ("album", album.asset))
        line = (
            f"{mark} {album.title}  [{status}]  {stars}  "
            f"{format_clock(album.duration_s)} ({len(album.tracks)} tracks){track_part}"
        )
        rows.append(_text_row(line, width, palette.foreground, bg))

    while len(rows) < body_height:
        rows.append(_blank(width, palette))
    return rows[:body_height]


def _compose_available_page_body(
    entries: Sequence[CatalogEntry],
    selected_index: int,
    width: int,
    body_height: int,
    palette: Palette,
    *,
    state: LibraryState,
    color_mode: str,
    hits: list[_Hit] | None = None,
) -> list[list[Cell]]:
    """Compose the Available for Installation view."""
    if body_height <= 0:
        return []
    focused = entries[selected_index]
    all_albums = _unique_albums(entries)
    avail = available_albums(entries, state)
    rows: list[list[Cell]] = []
    hdr = (
        f" ALBUMS AVAILABLE FOR INSTALLATION ({len(avail)} available, "
        f"{len(all_albums) - len(avail)} installed) — [A] Install  [R] Uninstall"
    )
    rows.append(_text_row(hdr, width, palette.accent, palette.background))
    focus = next(i for i, album in enumerate(all_albums) if album.asset == focused.album.asset)
    page_rows = body_height - 1
    start = _window_start(focus, page_rows, len(all_albums))
    for album in all_albums[start : start + page_rows]:
        is_sel = album.asset == focused.album.asset
        mark = ">" if is_sel else " "
        bg = palette.selection if is_sel else palette.background
        status = "INSTALLED" if album.asset in state.installed_assets else "AVAILABLE TO INSTALL"
        stars = format_stars(state.ratings.get(album.asset, 0), color_mode=color_mode)
        track_part = f" · {focused.track.title}" if is_sel else ""
        clock = format_clock(album.duration_s)
        _record(hits, len(rows), 0, width, ("album", album.asset))
        line = f"{mark} [{status}]  {album.band} - {album.title}  {stars}  ({clock}){track_part}"
        rows.append(_text_row(line, width, palette.foreground, bg))
    while len(rows) < body_height:
        rows.append(_blank(width, palette))
    return rows[:body_height]


def _compose_playlists_page_body(
    entries: Sequence[CatalogEntry],
    width: int,
    height: int,
    palette: Palette,
    *,
    state: LibraryState,
    hits: list[_Hit] | None = None,
) -> list[list[Cell]]:
    """Show playlist names, their ordered tracks, or an explicit add destination."""
    if not height:
        return []
    if state.playlist_view:
        tracks = {(entry.album.asset, entry.track.number): entry for entry in entries}
        options = [
            f"{tracks[key].track.title} · {tracks[key].album.title}"
            if key in tracks
            else f"Unavailable movement {key[1]} · {key[0]}"
            for key in state.playlists[state.playlist_view]
        ]
        heading = f"{state.playlist_view} · Esc back"
    else:
        options = [f"{name} ({len(items)})" for name, items in state.playlists.items()]
        if state.playlist_pending is not None:
            heading = f"↑↓ choose · Enter add · Esc cancel · {state.playlist_pending.track.title}"
            options.append("+ New playlist")
        else:
            heading = "Playlists · Enter view · R rename · C new · Esc back"
    rows = [_text_row(heading, width, palette.accent, palette.background)]
    if not options and height > 1:
        empty = "No tracks in this playlist" if state.playlist_view else "No playlists yet · C new"
        rows.append(_text_row(empty, width, palette.muted, palette.background))
    start = _window_start(state.playlist_focus, height - 1, len(options))
    for index in range(start, min(len(options), start + height - 1)):
        selected = index == state.playlist_focus
        _record(hits, len(rows), 0, width, ("playlist", index))
        rows.append(
            _text_row(
                ("> " if selected else "  ") + options[index],
                width,
                palette.foreground,
                palette.selection if selected else palette.background,
            )
        )
    return rows


def _track_row(
    width: int,
    palette: Palette,
    entry: CatalogEntry,
    *,
    selected: bool,
) -> list[Cell]:
    """Paint one movement. The `>` mark is the no-color selection cue."""
    fg = palette.foreground
    bg = palette.selection if selected else palette.background
    mark = ">" if selected else " "
    number = f"{entry.track.number:02d}"
    start = format_clock(entry.track.start_s)
    title = entry.track.title
    if width >= 56:
        left = f"{mark} {number}  {start:>6}  {title}"
    elif width >= 24:
        left = f"{mark} {number}  {title}"
    elif width >= 2:
        left = f"{mark}{title}"
    else:
        left = mark
    row = _text_row(left, width, fg, bg)
    duration = format_clock(max(0.0, movement_duration_s(entry.album, entry.track)))
    used = len(_single_column(left))
    duration_fg = palette.foreground if selected else palette.muted
    if width - used >= len(duration) + 2:
        _put(row, width - len(duration) - 1, duration, duration_fg, bg)
    return row


def _framed_rows(
    rows: list[list[Cell]], width: int, height: int, palette: Palette, color_mode: str
) -> list[list[Cell]]:
    """Wrap a panel without changing its requested outside dimensions."""
    tl, tr, bl, br, horiz, vert = frame_glyphs(palette, color_mode)
    fg, bg = palette.border, palette.background
    edge = Cell(vert, fg, bg)
    body = [
        [edge, *row[: width - 2], *([Cell(" ", fg, bg)] * max(0, width - 2 - len(row))), edge]
        for row in (rows + [[] for _ in range(height - 2)])[: height - 2]
    ]
    return [
        _text_row(tl + horiz * (width - 2) + tr, width, fg, bg),
        *body,
        _text_row(bl + horiz * (width - 2) + br, width, fg, bg),
    ]


def compose_library(
    entries: Sequence[CatalogEntry],
    selected: int,
    width: int,
    height: int,
    palette: Palette,
    *,
    show_help: bool = False,
    note: str = "",
    theme_label: str = "",
    sort_mode: str = "band",
    panel_start: int | None = None,
    state: LibraryState | None = None,
    color_mode: str = "truecolor",
    hits: list[tuple[int, int, int, tuple[str, object]]] | None = None,
) -> list[list[Cell]]:
    """Return an exact `height` by `width` library frame.

    The library header displays the piano-camera icon badge. On the main
    library view, bands scroll vertically on the left third and the highlighted
    band's albums scroll horizontally across the middle and right third. `Tab`
    shows album details, and Bands and Albums have dedicated pages.

    Args:
        entries: Movements in the active band or album order.
        selected: Selected row, wrapped when the list is non-empty.
        width: Columns.
        height: Rows.
        palette: Active role set. The `>` mark remains in no-color mode.
        show_help: Replace the screen with the help plate.
        note: Status line above the hint, dropped when the row does not fit.
        theme_label: Theme name shown on the header.
        sort_mode: ``band`` or ``album``, displayed in the header.
        panel_start: First zero-based column of the optional right-hand panel.
        state: Optional full ``LibraryState`` for pages, ratings, and install status.
        color_mode: ``truecolor``, ``256``, or ``none``.
        hits: Optional list that receives mouse targets as ``(terminal row from 1,
            first column, end column, target)``; columns are zero-based and the
            end is exclusive. The action bar's targets are ``("key", key)``.

    Returns:
        A frame whose dimensions match the raised width and height.
    """
    width, height = max(1, width), max(1, height)
    active_state = (
        state
        if state is not None
        else LibraryState(
            selected=selected,
            show_help=show_help,
            note=note,
            sort_mode=sort_mode,
        )
    )
    if show_help or active_state.show_help:
        if height < 2:
            guide, active_state.help_scroll = _help_frame(
                width, height, palette, color_mode, active_state.help_scroll
            )
            return guide
        if hits is not None:
            hits.extend(
                (height, start, end, ("key", button.key))
                for start, end, button in action_bar(active_state, width, color_mode)
            )
        guide, active_state.help_scroll = _help_frame(
            width, height - 1, palette, color_mode, active_state.help_scroll
        )
        return [*guide, _action_row(active_state, width, palette, color_mode)]
    list_width = max(1, min(width, panel_start if panel_start is not None else width))

    visible_entries = (
        search_entries(entries, active_state.search_query)
        if active_state.search_query
        else tuple(entries)
    )
    count = len(visible_entries)
    index = 0 if count == 0 else selected % count
    effective_note = note or active_state.note
    if active_state.search_active:
        effective_note = f"Search: /{active_state.search_query}_ (Enter apply, Esc clear)"
    if active_state.playlist_input_active:
        prompt = "Rename playlist" if active_state.playlist_rename else "Name new playlist"
        effective_note = f"{prompt}: {active_state.playlist_draft}_ · Enter save · Esc cancel"
        if active_state.note:
            effective_note = f"{active_state.note} · {effective_note}"
    header_h, note_rows, hint = _chrome(height, has_note=bool(effective_note))
    rows: list[list[Cell]] = []
    if header_h:
        rows.extend(
            _header_rows(
                list_width,
                header_h,
                palette,
                selected=index,
                count=count,
                sort_mode=sort_mode,
                theme_label=theme_label or palette.name,
                state=active_state,
                entries=entries,
                color_mode=color_mode,
            )
        )
    body = max(0, height - header_h - note_rows - hint)
    page = active_state.page
    shelf = page == "library" and not active_state.show_details
    framed = (count or page == "playlists") and body >= 5 and list_width >= (51 if shelf else 22)
    content_w = list_width - (3 if shelf else 2) if framed else list_width
    content_h = body - 2 if framed else body
    body_rows: list[list[Cell]] = []
    body_hits: list[_Hit] = []
    if page == "playlists":
        body_rows.extend(
            _compose_playlists_page_body(
                entries, content_w, content_h, palette, state=active_state, hits=body_hits
            )
        )
    elif not count:
        empty_msg = (
            f" No matches for '{active_state.search_query}'"
            if active_state.search_query
            else " No public albums"
        )
        if body > 0:
            body_rows.append(_text_row(empty_msg, list_width, palette.muted, palette.background))
    elif active_state.page == "band":
        body_rows.extend(
            _compose_band_page_body(
                visible_entries,
                index,
                content_w,
                content_h,
                palette,
                state=active_state,
                color_mode=color_mode,
                hits=body_hits,
            )
        )
    elif active_state.page == "album" or active_state.show_details:
        body_rows.extend(
            _compose_album_details_body(
                visible_entries,
                index,
                content_w,
                content_h,
                palette,
                state=active_state,
                color_mode=color_mode,
                hits=body_hits,
            )
        )
    elif active_state.page == "available":
        body_rows.extend(
            _compose_available_page_body(
                visible_entries,
                index,
                content_w,
                content_h,
                palette,
                state=active_state,
                color_mode=color_mode,
                hits=body_hits,
            )
        )
    else:
        body_rows.extend(
            _compose_three_column_body(
                visible_entries,
                index,
                content_w,
                content_h,
                palette,
                state=active_state,
                color_mode=color_mode,
                hits=body_hits,
            )
        )
    body_top = len(rows) + (1 if framed else 0)
    left = max(18, min(26, content_w // 3))
    if hits is not None:
        for row, start, end, target in body_hits:
            if row >= content_h:
                continue
            if framed and shelf:
                start += 1 if start < left else 2
                end += 1 if end <= left else 2
            elif framed:
                start, end = start + 1, end + 1
            end = min(end, list_width - (1 if framed else 0))
            if end > start:
                hits.append((body_top + row + 1, start, end, target))
    if framed and shelf:
        bands = _framed_rows([row[:left] for row in body_rows], left + 2, body, palette, color_mode)
        albums = _framed_rows(
            [row[left + 1 :] for row in body_rows], list_width - left - 2, body, palette, color_mode
        )
        rows.extend(left_row + right_row for left_row, right_row in zip(bands, albums, strict=True))
    elif framed:
        rows.extend(_framed_rows(body_rows, list_width, body, palette, color_mode))
    else:
        rows.extend(body_rows)
    while len(rows) < height - note_rows - hint:
        rows.append(_blank(list_width, palette))
    if note_rows:
        rows.append(
            _text_row(f" {effective_note}", list_width, palette.warning, palette.background)
        )
    if hint:
        rows.append(_action_row(active_state, list_width, palette, color_mode))
        if hits is not None:
            hits.extend(
                (height, start, end, ("key", button.key))
                for start, end, button in action_bar(active_state, list_width, color_mode)
            )
    pad = _blank(list_width, palette)
    rows = rows[:height]
    rows.extend(pad for _ in range(height - len(rows)))
    return [
        row[:list_width]
        + [Cell(" ", palette.foreground, palette.background)] * (width - list_width)
        for row in rows
    ]


def _library_panel_bytes(
    entry: CatalogEntry,
    pixels: object | None,
    *,
    panel_start: int,
    width: int,
    height: int,
    palette: Palette,
    color_mode: str,
    has_note: bool = False,
) -> bytes:
    """Render highlighted-album art and its blurb in the reserved right panel."""
    from clangor_visualis_machina.viz.cover import render_cover

    panel_width = width - panel_start
    if panel_width < 14 or height < 12:
        return b""
    title = entry.album.title
    inner = panel_width - 2
    header, note, hint = _chrome(height, has_note=has_note)
    bottom = height - note - hint
    border = _framed_rows([], panel_width, bottom - header, palette, color_mode)
    frame = b"".join(
        f"\x1b[{header + index + 1};{panel_start + 1}H".encode()
        + render_ansi([row], color_mode).encode()
        for index, row in enumerate(border)
    )
    title_row = _text_row(
        textwrap.shorten(title, width=inner, placeholder="…"),
        inner,
        palette.accent,
        palette.background,
    )
    out = [
        frame,
        f"{chr(27)}[{header + 2};{panel_start + 2}H".encode()
        + render_ansi([title_row], color_mode).encode(),
    ]
    top = header + 3
    description_top = top
    if pixels is not None:
        pixel_height, pixel_width = pixels.shape[:2]
        ratio = pixel_width / pixel_height
        rows = min(24, bottom - top - 3, int(inner / (2 * ratio)))
        cols = min(inner, round(rows * 2 * ratio))
        if rows >= 6 and cols >= 12:
            left = panel_start + (panel_width - cols) // 2
            out.append(
                render_cover(
                    pixels,
                    cols=cols,
                    rows=rows,
                    tier="half",
                    color_mode=color_mode,
                    top=top,
                    left=left,
                )
            )
            description_top = top + rows + 1
    if pixels is None:
        description_top += 1
        out.append(
            f"{chr(27)}[{top};{panel_start + 2}H".encode()
            + render_ansi(
                [_text_row("Art unavailable", inner, palette.muted, palette.background)],
                color_mode,
            ).encode()
        )
    description = entry.album.description or "No album description available."
    lines = textwrap.wrap(
        description, width=max(1, inner - 1), break_long_words=True, break_on_hyphens=False
    )
    for offset, line in enumerate(lines[: max(0, bottom - description_top)]):
        row = _text_row(f" {line}", inner, palette.foreground, palette.background)
        out.append(
            f"{chr(27)}[{description_top + offset};{panel_start + 2}H".encode()
            + render_ansi([row], color_mode).encode()
        )
    return b"".join(out)


# Button presses and releases plus the wheel, reported in SGR form. No motion
# tracking: the library only reacts to clicks, so idle mouse movement costs nothing.
MOUSE_ON = "\x1b[?1000h\x1b[?1006h"
MOUSE_OFF = "\x1b[?1000l\x1b[?1006l"
_WHEEL_UP, _WHEEL_DOWN = 64, 65


class _TTY:
    """Raw-mode alternate screen, with optional mouse reporting, for the library."""

    def __init__(self, source: object, target: object, *, mouse: bool = False) -> None:
        self._fd = source.fileno()
        self._target = target
        self._original = None
        self._raw = False
        self._alt = False
        self.mouse = mouse

    def enter(self) -> None:
        """Enable raw mode and the alternate screen."""
        if self._original is None:
            self._original = termios.tcgetattr(self._fd)
        if not self._raw:
            tty.setraw(self._fd)
            self._raw = True
        if not self._alt:
            self._target.write("\x1b[?1049h\x1b[?25l" + (MOUSE_ON if self.mouse else ""))
            self._target.flush()
            self._alt = True

    def restore_mouse(self) -> None:
        """Re-enable library mouse reporting after playback changed the modes."""
        if self.mouse and self._alt:
            self._target.write(MOUSE_ON)
            self._target.flush()

    def leave(self) -> None:
        """Restore canonical mode and the primary screen."""
        if self._raw and self._original is not None:
            termios.tcsetattr(self._fd, termios.TCSADRAIN, self._original)
            self._raw = False
        if self._alt:
            self._target.write((MOUSE_OFF if self.mouse else "") + "\x1b[0m\x1b[?25h\x1b[?1049l")
            self._target.flush()
            self._alt = False


def _library_preferences(state: LibraryState) -> bytes:
    """Serialize ratings, playlists, and the chosen theme for `library.json`."""
    data: dict[str, object] = {"ratings": state.ratings, "playlists": state.playlists}
    if state.theme:
        data["theme"] = state.theme
    return json.dumps(data).encode()


def _load_library_preferences(state: LibraryState, path: Path) -> None:
    """Load saved preferences into `state`, ignoring a missing or damaged file."""
    try:
        data = json.loads(path.read_bytes())
        ratings = {
            name: value
            for name, value in data["ratings"].items()
            if type(value) is int and 1 <= value <= 5
        }
        playlists = {
            name: [
                (asset, number)
                for asset, number in items
                if isinstance(asset, str) and type(number) is int and number > 0
            ]
            for name, items in data["playlists"].items()
            if name.strip()
        }
    except (OSError, AttributeError, KeyError, TypeError, ValueError):
        return
    state.ratings, state.playlists = ratings, playlists
    theme = data.get("theme")
    if isinstance(theme, str) and find_theme(theme) is not None:
        state.theme = theme


def _mouse_key(
    event: str | MouseEvent,
    hits: Sequence[tuple[int, int, int, tuple[str, object]]],
    state: LibraryState,
    entries: Sequence[CatalogEntry],
) -> str | None:
    """Turn a mouse event into a library key, or apply a selection directly.

    The wheel scrolls like the vertical arrows. A click on an action-bar button
    sends its key. A click on a row selects it; a second click on the selected
    track plays it, and a second click on a selected album row opens its page.

    Args:
        event: A key name, passed through unchanged, or a mouse event.
        hits: Click targets from the latest `compose_library` call.
        state: Library state; selections are applied in place.
        entries: Rows currently shown, after any search filter.

    Returns:
        A key for `apply_library_key`, or None when the event was consumed.
    """
    if not isinstance(event, MouseEvent):
        return event
    if event.pressed and event.button in (_WHEEL_UP, _WHEEL_DOWN):
        return "up" if event.button == _WHEEL_UP else "down"
    if not event.primary_click:
        return None
    col = event.col - 1
    target = next(
        (target for row, start, end, target in hits if row == event.row and start <= col < end),
        None,
    )
    if target is None:
        return None
    kind, value = target
    if kind == "key":
        return str(value)
    if kind == "playlist":
        if state.playlist_focus == value:
            return "enter"
        state.playlist_focus = int(value)
        return None
    if not entries:
        return None
    current = entries[state.selected % len(entries)]
    if kind == "pick":
        if state.selected % len(entries) == value:
            return "enter"
        state.selected = int(value)
    elif kind == "album":
        if current.album.asset == value:
            return "v" if state.page == "band" else None
        state.selected = _first_entry_index_for_album(entries, str(value))
    elif kind == "band":
        albums = _band_albums(entries, str(value))
        if albums and current.album.band.casefold() != str(value).casefold():
            state.selected = _first_entry_index_for_album(entries, albums[0].asset)
    return None


def run_library(
    palette: Palette,
    color_mode: str,
    *,
    theme_label: str = "",
    motion: str = "full",
    glyphs: str = "auto",
    input_stream: object | None = None,
    output_stream: object | None = None,
    cache_home: Path | None = None,
    entries: Sequence[CatalogEntry] | None = None,
    prefer_saved_theme: bool = True,
) -> int:
    """Run the album library until q or Ctrl-C.

    Args:
        palette: Active palette.
        color_mode: ``truecolor``, ``256``, or ``none``.
        theme_label: Header label. Defaults to the palette name.
        motion: ``full``, ``reduced``, or ``still`` for native playback.
        glyphs: Native mosaic tier; ``auto`` honors AAV_GLYPHS and terminal hints.
        input_stream: Optional TTY for tests.
        output_stream: Optional TTY for tests.
        cache_home: XDG cache home override.
        entries: Catalog override. Defaults to the bundled public catalog.
        prefer_saved_theme: Start in the theme saved by `T` instead of `palette`.
            The CLI passes False when `--theme` or `AAV_THEME` named one.

    Returns:
        Zero after the terminal is restored, including after SIGTERM.
    """
    from clangor_visualis_machina.native import NativeError, play_native
    from clangor_visualis_machina.viz.cover import ArtworkError, load_cover
    from clangor_visualis_machina.viz.encode import SYNC_BEGIN, SYNC_END

    source = input_stream or sys.stdin
    target = output_stream or sys.stdout
    if not source.isatty() or not target.isatty():
        raise RuntimeError("interactive library needs a TTY; use `aav tracks` for the catalog")
    release_catalog = releases.load_catalog() if entries is None else None

    def release_entries(installed_releases, sort_mode):
        visible = release_catalog | installed_releases
        return sort_entries_by(
            [
                CatalogEntry(item.album, track)
                for item in visible.values()
                for track in item.album.tracks
            ],
            sort_mode,
        )

    if release_catalog:
        installed_releases = releases.installed_catalog(releases.data_root())
        catalog = release_entries(installed_releases, "band")
        installed = set(installed_releases)
    else:
        catalog = sort_entries_by(tuple(catalog_entries() if entries is None else entries), "band")
        installed = {entry.album.asset for entry in catalog} | set(bundled_assets())
    state = LibraryState(
        installed_assets=installed,
        release_catalog=release_catalog or None,
        download_cache=cache_home,
    )
    preferences_path = releases.data_root().parent / "library.json"
    first_run = not preferences_path.exists()
    _load_library_preferences(state, preferences_path)
    themes = theme_cycle(palette)
    saved = find_theme(state.theme) if state.theme else None
    if prefer_saved_theme and saved is not None:
        palette = saved.palette
    if first_run:
        state.note = (
            "Welcome! Arrow keys or the mouse move, Enter plays, "
            "T changes the theme, ? shows every control."
        )

    def change_theme() -> Palette:
        """Step to the next theme, remember it, and return its palette."""
        nonlocal palette
        palette = next_theme(palette, themes)
        state.theme = palette.name if find_theme(palette.name) is not None else ""
        state.note = describe(palette)
        panel_cache.clear()
        return palette

    def show_progress(filename, read, total):
        width, height = _size(source.fileno())
        progress = f" Downloading {filename} · {read * 100 // total}%"
        row = render_ansi(
            [_text_row(progress, width, palette.accent, palette.background)], color_mode
        )
        target.write(f"\x1b[?2026h\x1b[{height};1H{row}\x1b[?2026l")
        target.flush()

    state.progress = show_progress
    cover_cache: dict[str, object | None] = {}
    panel_cache: dict[tuple[str, str, int, int, int, str, bool], bytes] = {}
    saved_preferences = _library_preferences(state)
    mouse = os.environ.get("TERM") != "dumb"
    term = _TTY(source, target, mouse=mouse)
    previous = signal.getsignal(signal.SIGTERM)
    decoder = KeyDecoder(mouse=mouse)
    hits: list[tuple[int, int, int, tuple[str, object]]] = []
    try:
        signal.signal(signal.SIGTERM, _on_sigterm)
        term.enter()
        active = True
        dirty = True
        last_size = (-1, -1)
        while active:
            width, height = _size(source.fileno())
            active_catalog = (
                search_entries(catalog, state.search_query) if state.search_query else catalog
            )
            if dirty or (width, height) != last_size:
                use_panel = (
                    (state.show_details or state.page == "album") and width >= 72 and height >= 16
                ) or (state.page == "library" and width >= 120 and height >= 28)
                panel_start = width * 9 // 20 if use_panel else None
                pixels = None
                selected_entry = (
                    active_catalog[state.selected % len(active_catalog)] if active_catalog else None
                )
                if panel_start is not None and selected_entry is not None and not state.show_help:
                    key = selected_entry.album.asset
                    if key not in cover_cache:
                        if selected_entry.album.cover is None:
                            cover_cache[key] = None
                        else:
                            try:
                                cover_cache[key] = load_cover(
                                    selected_entry.album.cover.asset,
                                    selected_entry.album.cover.sha256,
                                )
                            except ArtworkError:
                                cover_cache[key] = None
                    pixels = cover_cache[key]
                hits.clear()
                frame = render_ansi(
                    compose_library(
                        catalog,
                        state.selected,
                        width,
                        height,
                        palette,
                        show_help=state.show_help,
                        note=state.note,
                        theme_label=palette.name if state.theme else theme_label or palette.name,
                        sort_mode=state.sort_mode,
                        panel_start=panel_start if not state.show_help else None,
                        state=state,
                        color_mode=color_mode,
                        hits=hits,
                    ),
                    color_mode,
                )
                panel = b""
                if panel_start is not None and selected_entry is not None and not state.show_help:
                    has_note = bool(
                        state.note or state.search_active or state.playlist_input_active
                    )
                    panel_key = (
                        selected_entry.album.asset,
                        palette.name,
                        panel_start,
                        width,
                        height,
                        color_mode,
                        has_note,
                    )
                    if panel_key not in panel_cache:
                        panel_cache[panel_key] = _library_panel_bytes(
                            selected_entry,
                            pixels,
                            panel_start=panel_start,
                            width=width,
                            height=height,
                            palette=palette,
                            color_mode=color_mode,
                            has_note=has_note,
                        )
                    panel = panel_cache[panel_key]
                target.write(
                    SYNC_BEGIN.decode()
                    + "\x1b[H"
                    + _terminal_frame(frame)
                    + "\x1b[J"
                    + panel.decode("utf-8")
                    + SYNC_END.decode()
                )
                target.flush()
                dirty = False
                last_size = (width, height)
            remaining = decoder.hold_remaining()
            timeout = 0.25 if remaining is None else min(0.25, remaining)
            readable, _, _ = select.select([source.fileno()], [], [], timeout)
            keys = decoder.feed(os.read(source.fileno(), 64)) if readable else decoder.flush()
            for event in keys:
                key = _mouse_key(event, hits, state, active_catalog)
                if key is None:
                    dirty = True
                    continue
                installed_before = (
                    state.installed_assets.copy() if key in ("a", "A", "r", "R") else None
                )
                if key in ("x", "X") and not (
                    state.show_help or state.search_active or state.page == "playlists"
                ):
                    state.search_query = ""
                    active_catalog = catalog
                previous_query = state.search_query
                action = apply_library_key(
                    state,
                    key,
                    count=len(active_catalog),
                    entries=active_catalog,
                )
                if installed_before is not None:
                    changed_assets = installed_before ^ state.installed_assets
                    if changed_assets:
                        for asset in changed_assets:
                            cover_cache.pop(asset, None)
                        panel_cache.clear()
                        if release_catalog:
                            focused = (
                                active_catalog[state.selected % len(active_catalog)]
                                if active_catalog
                                else None
                            )
                            installed_releases = releases.installed_catalog(releases.data_root())
                            catalog = release_entries(installed_releases, state.sort_mode)
                            active_catalog = (
                                search_entries(catalog, state.search_query)
                                if state.search_query
                                else catalog
                            )
                            if focused is not None:
                                state.selected = next(
                                    (
                                        index
                                        for index, row in enumerate(active_catalog)
                                        if row.album.asset == focused.album.asset
                                        and row.track.number == focused.track.number
                                    ),
                                    min(state.selected, max(0, len(active_catalog) - 1)),
                                )
                updated = _library_preferences(state)
                if updated != saved_preferences:
                    try:
                        _atomic_write(preferences_path, updated)
                    except OSError as error:
                        state.note = f"Could not save library preferences: {error}"
                    else:
                        saved_preferences = updated
                if action == "theme":
                    change_theme()
                if action == "commission":
                    from clangor_visualis_machina.commission import _root, run_commission

                    try:
                        run_commission(
                            _root(),
                            palette,
                            color_mode,
                            input_stream=source,
                            output_stream=target,
                            on_theme=change_theme,
                            pause_on_finish=True,
                            manage_tty=False,
                        )
                    except (OSError, KeyError, ValueError) as error:
                        state.note = f"Commission unavailable: {error}"
                    else:
                        updated = _library_preferences(state)
                        if updated != saved_preferences:
                            try:
                                _atomic_write(preferences_path, updated)
                            except OSError as error:
                                state.note = f"Could not save library preferences: {error}"
                            else:
                                saved_preferences = updated
                    term.restore_mouse()
                    dirty = True
                    last_size = (-1, -1)
                if action == "score" and active_catalog:
                    from clangor_visualis_machina.scores import catalog as score_catalog
                    from clangor_visualis_machina.scores.tui import run_embedded

                    chosen = active_catalog[state.selected % len(active_catalog)]
                    track_id = score_catalog.track_id_for(chosen.album.asset, chosen.track.number)
                    try:
                        if track_id is None:
                            raise KeyError(score_catalog.NO_SCORE)
                        run_embedded(
                            track_id, source, target, palette, color_mode, on_theme=change_theme
                        )
                    except KeyError as error:
                        state.note = str(error.args[0]) if error.args else score_catalog.NO_SCORE
                    except (OSError, ValueError) as error:
                        state.note = f"Score view unavailable: {error}"
                    term.restore_mouse()
                    dirty = True
                    last_size = (-1, -1)
                if state.search_query != previous_query:
                    active_catalog = (
                        search_entries(catalog, state.search_query)
                        if state.search_query
                        else catalog
                    )
                if action == "sort":
                    if state.search_query:
                        _, state.selected = _resort_preserving_selection(
                            active_catalog, state.selected, state.sort_mode
                        )
                        catalog = sort_entries_by(catalog, state.sort_mode)
                        active_catalog = search_entries(catalog, state.search_query)
                    else:
                        catalog, state.selected = _resort_preserving_selection(
                            catalog, state.selected, state.sort_mode
                        )
                        active_catalog = catalog
                dirty = True
                if action == "quit":
                    active = False
                    break
                if action == "open" and active_catalog:
                    entry = active_catalog[state.selected % len(active_catalog)]
                    if entry.album.asset not in state.installed_assets:
                        state.note = (
                            f"{entry.album.title} is uninstalled — "
                            "press A to install before playing"
                        )
                        continue
                    indexed = {
                        (row.album.asset, row.track.number): row
                        for row in catalog
                        if row.album.asset in state.installed_assets
                    }
                    queue = [indexed[key] for key in state.shuffled_queue if key in indexed]
                    try:
                        play_native(
                            entry,
                            catalog,
                            palette,
                            color_mode,
                            motion=motion,
                            glyphs=glyphs,
                            input_stream=source,
                            output_stream=target,
                            cache_home=cache_home,
                            queue=queue if entry in queue else None,
                            on_theme=change_theme,
                        )
                    except (AlbumError, NativeError, OSError) as error:
                        state.note = str(error)
                    else:
                        state.note = ""
                    term.restore_mouse()
                    last_size = (-1, -1)
    except _PlayerTerminatedError:
        pass
    finally:
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        try:
            term.leave()
        finally:
            signal.signal(signal.SIGTERM, previous)
    return 0


__all__ = [
    "ALBUMS",
    "AlbumError",
    "LibraryState",
    "_library_panel_bytes",
    "_resort_preserving_selection",
    "add_to_playlist",
    "album_cache_dir",
    "apply_library_key",
    "available_albums",
    "compose_library",
    "create_playlist",
    "format_stars",
    "install_album",
    "installed_albums",
    "is_album_installed",
    "rate_album",
    "read_bundled_album",
    "run_library",
    "search_entries",
    "shuffle_all",
    "uninstall_album",
]
