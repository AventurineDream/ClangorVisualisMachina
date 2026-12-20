"""Compose the native player's now-playing presentation around the album stage.

`native.py` owns playback, clocks, input, and the single synchronized write per
frame. This module returns the bytes for everything around the scene: the cover
panel and its caption, the loading splash, the movement title card, and the two
transport rows. Every function is pure. Each one takes sizes, colors, and state,
and returns cursor-addressed bytes without touching the terminal. All text passes
through paint's one-column normalizer, so a title can never wrap a row or inject
escapes.

Color roles: the UI theme (`Palette`) owns text and chrome backgrounds, and its
`themes.Chrome` owns border glyphs and the rail's look. One accent colors the progress
rail, the state label, the caption title, and the title card kicker: the album cover's
or movement's color under the original look, or the theme's progress color when the
theme's chrome asks for it. The accent is lifted until it reaches
`_MIN_ACCENT_CONTRAST` against the theme background. Under a theme whose chrome
`fill`s, erased rows and chrome text take the theme background, so a light theme is
not ringed by the terminal's own color; other palettes leave the terminal's
background. No-color mode emits no SGR.

Sizes are character cells. Rows are one-based terminal rows and columns are
zero-based offsets, matching `Stage` and `render_cover`.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from clangor_visualis_machina.colorutil import (
    contrast_ratio,
    mix,
    normalize_hex,
    relative_luminance,
    to_hex,
)
from clangor_visualis_machina.paint import Cell, _ansi_color, _single_column, _text_row, render_ansi
from clangor_visualis_machina.palette import Palette
from clangor_visualis_machina.themes import chrome_for, frame_glyphs, rail_colors
from clangor_visualis_machina.tty import _terminal_frame
from clangor_visualis_machina.viz.cover import render_cover
from clangor_visualis_machina.viz.glyphs import Cells

# Cover panel: two margin columns before it and two gap columns after it, at most
# 40% of the width. It shrinks to fit that share and the caption, but is omitted
# rather than drawn shorter than _MIN_COVER_ROWS or squeezing the stage below
# _MIN_STAGE_COLS.
_COVER_SHARE = 0.4
_COVER_MARGIN = 2
_COVER_GAP = 2
_MIN_STAGE_COLS = 30
_MIN_COVER_ROWS = 6
# A spacer row plus the album title and the artist under the cover.
_CAPTION_ROWS = 3
# WCAG's 3:1 for large text and graphics: the rail and the kicker are both.
_MIN_ACCENT_CONTRAST = 3.0
# The loading splash cover uses at most this share of the terminal height.
_SPLASH_SHARE = 0.55
# Movement title card: wall seconds on screen, fade length, and the smallest stage
# that shows it. It is information, not motion, so reduced and still show it unfaded.
TITLE_CARD_S = 4.0
_TITLE_FADE_S = 0.6
_TITLE_MIN_ROWS = 8
_TITLE_MIN_COLS = 24
# How much the card darkens the picture beneath its text at full opacity.
_SCRIM = 0.7
# The rail's filled part brightens toward the playhead in this many color steps;
# few steps keep runs long, so render_ansi emits few SGR changes per frame.
_RAIL_STEPS = 8
# Below this terminal height the rail is dropped and status takes the only spare row.
RAIL_MIN_ROWS = 10
# Widest first; the first that fits is shown. Full screen keeps its way out.
_KEY_HINTS = (
    "←/→ track  j/l speed  space pause  f full  t theme  tab play along  ? keys  q back",
    "←/→ track  j/l speed  space pause  tab play along  ? keys  q back",
    "tab play along  ? keys  q back",
    "f full  ? keys  q back",
)
_FULL_SCREEN_HINTS = (*_KEY_HINTS, "f full  q back")
_WAY_OUT = "q back"
# While play-along is open the letters play notes; only these keys move the music.
_PLAYALONG_HINTS = ("space pause  ←/→ track  tab leave play-along", "tab leave")
_PLAYALONG_WAY_OUT = "tab leave"
# Columns the movement title keeps before a wider key hint is offered.
_TITLE_ROOM = 28
# The fewest note columns worth showing; below this only the way out is kept.
_MIN_NOTE = 12


@dataclass(frozen=True, slots=True)
class Panel:
    """Terminal placement with a one-based top row and zero-based left column.

    Attributes:
        top: One-based terminal row of the panel's top edge.
        left: Zero-based column offset of the panel's left edge.
        cols: Panel width in character cells.
        rows: Panel height in character cells.
    """

    top: int
    left: int
    cols: int
    rows: int


@dataclass(frozen=True, slots=True)
class Layout:
    """Column split of the canvas rows between the stage and an optional cover.

    Attributes:
        stage_left: Zero-based column offset of the stage's first cell.
        stage_cols: Stage width in character cells.
        cover: Panel for the album cover, or None when there is nothing to show.
        caption: Two rows under the cover for its title and artist, or None when
            the canvas is too short to give them room.
    """

    stage_left: int
    stage_cols: int
    cover: Panel | None
    caption: Panel | None = None
    stage_top: int = 1
    frame_rows: int = 0
    margin_row: int = 0


def layout(width: int, canvas_rows: int, aspect: float, ratio: float | None) -> Layout:
    """Place the framed cover left of the stage, or give the stage the whole canvas.

    The panel keeps the image's own proportions. A panel `cols` wide and `rows`
    tall spans `cols` by `rows * aspect` cell-widths of physical area, so its width
    over height equals `cols / (rows * aspect)`. The caption is dropped before the
    cover shrinks below `_MIN_COVER_ROWS`. The cover and caption are centered
    together in the canvas rows. If the cover would fall below `_MIN_COVER_ROWS`,
    or the stage below `_MIN_STAGE_COLS`, no panel is drawn.

    Args:
        width: Terminal width in character cells, positive.
        canvas_rows: Rows shared by the stage and the panel, positive.
        aspect: Cell height divided by cell width, positive.
        ratio: Cover width divided by height, positive; None when there is no cover.

    Returns:
        The split for this terminal size.
    """
    whole = Layout(stage_left=0, stage_cols=width, cover=None)
    if ratio is None or canvas_rows < _MIN_COVER_ROWS:
        return whole
    max_cols = min(int(width * _COVER_SHARE), width - _COVER_MARGIN - _COVER_GAP - _MIN_STAGE_COLS)
    captioned = canvas_rows - _CAPTION_ROWS >= _MIN_COVER_ROWS
    room = canvas_rows - _CAPTION_ROWS if captioned else canvas_rows
    rows = min(room, int(max_cols / (aspect * ratio)))
    if rows < _MIN_COVER_ROWS:
        return whole
    cols = min(max_cols, int(rows * aspect * ratio))
    if cols < 1:
        # A very tall, narrow cover can round to no columns at all.
        return whole
    block = rows + (_CAPTION_ROWS if captioned else 0)
    top = 1 + (canvas_rows - block) // 2
    stage_left = _COVER_MARGIN + cols + _COVER_GAP
    return Layout(
        stage_left=stage_left,
        stage_cols=width - stage_left,
        cover=Panel(top=top, left=_COVER_MARGIN, cols=cols, rows=rows),
        caption=(
            Panel(top=top + rows + 1, left=_COVER_MARGIN, cols=cols, rows=_CAPTION_ROWS - 1)
            if captioned
            else None
        ),
    )


def transport_rows(height: int) -> int:
    """Rows the transport takes at the bottom: rail and status, or status alone."""
    return 2 if height >= RAIL_MIN_ROWS else 1


def strip_top(height: int, reserve: int, *, fullscreen: bool) -> int:
    """One-based row where a `reserve`-row strip begins, just above the transport.

    Full screen has no transport rows, so the strip sits on the bottom rows.
    """
    return height - reserve + 1 - (0 if fullscreen else transport_rows(height))


def playback_layout(
    width: int,
    height: int,
    aspect: float,
    ratio: float | None,
    *,
    fullscreen: bool,
    reserve: int = 0,
) -> tuple[Layout, int]:
    """Reserve insets for panel borders and a blank row above the transport.

    Args:
        width: Terminal columns.
        height: Terminal rows.
        aspect: Cell height divided by cell width.
        ratio: Cover width over height, or None without a cover.
        fullscreen: Give the stage every row but `reserve`.
        reserve: Rows kept free above the transport for the play-along strip.
    """
    if fullscreen:
        return Layout(0, width, None), max(1, height - reserve)
    outer = max(1, height - transport_rows(height) - reserve)
    if width < 12 or outer < 7:
        return layout(width, outer, aspect, ratio), outer
    inner = outer - 3
    plan = layout(width - 2, inner, aspect, ratio)

    def lowered(panel: Panel | None) -> Panel | None:
        if panel is None:
            return None
        return Panel(panel.top + 1, panel.left, panel.cols, panel.rows)

    return (
        Layout(
            plan.stage_left + 1,
            plan.stage_cols,
            lowered(plan.cover),
            lowered(plan.caption),
            2,
            inner + 2,
            outer,
        ),
        inner,
    )


def _frame_panel(left: int, cols: int, rows: int, palette: Palette, color_mode: str) -> bytes:
    """Paint the theme's border at the supplied outer coordinates."""
    tl, tr, bl, br, horiz, vert = frame_glyphs(palette, color_mode)

    def row(top, column, text):
        return _text_at(top, column, text, palette.border, color_mode, _backdrop(palette))

    return b"".join(
        [
            row(1, left, tl + horiz * (cols - 2) + tr),
            *(row(i, left, vert) + row(i, left + cols - 1, vert) for i in range(2, rows)),
            row(rows, left, bl + horiz * (cols - 2) + br),
        ]
    )


def cover_tier(tier: str) -> str:
    """Return the mosaic tier that draws a cover.

    ASCII stays ASCII for consoles. Every other tier draws covers with half blocks:
    they are the most widely rendered glyphs, and each cell's two exact colors suit
    photographs better than finer two-color mosaics.

    Args:
        tier: The stage's budgeted tier key.

    Returns:
        ``"ascii"`` or ``"half"``.
    """
    return "ascii" if tier == "ascii" else "half"


def legible(color: str, background: str, foreground: str) -> str:
    """Lift `color` toward `foreground` until it reads against `background`.

    Args:
        color: Candidate ``#rrggbb``.
        background: Theme background ``#rrggbb`` the color sits on.
        foreground: Theme text ``#rrggbb``, the direction of the lift.

    Returns:
        The least-mixed color, in tenths, that reaches `_MIN_ACCENT_CONTRAST`,
        or `foreground` itself if no mix does.
    """
    for step in range(11):
        candidate = mix(color, foreground, step / 10)
        if contrast_ratio(candidate, background) >= _MIN_ACCENT_CONTRAST:
            return candidate
    return foreground


def album_accent(
    cover_rgb: tuple[int, int, int] | None, movement_palette: Sequence[str], palette: Palette
) -> str:
    """Choose the chrome accent for the playing movement.

    Args:
        cover_rgb: `cover_accent` of the album cover, or None without a cover.
        movement_palette: The movement's scene colors; the last is its highlight.
        palette: Active UI theme.

    Returns:
        A legible ``#rrggbb``: the theme's progress color when its chrome asks
        for it, else the cover's color if there is one, else the movement's
        highlight, else the theme accent.
    """
    if chrome_for(palette).theme_accent:
        raw = palette.progress
    elif cover_rgb is not None:
        raw = to_hex(cover_rgb)
    else:
        raw = (normalize_hex(movement_palette[-1]) if movement_palette else None) or palette.accent
    return legible(raw, palette.background, palette.foreground)


def _clip(text: str, width: int) -> str:
    """Normalize text to one column per character and end it with … if it is cut."""
    clean = _single_column(text)
    if width <= 0:
        return ""
    return clean if len(clean) <= width else clean[: width - 1] + "…"


def _text_at(row: int, col: int, text: str, fg: str, color_mode: str, bg: str = "") -> bytes:
    """Place already-clipped text at a one-based row and zero-based column.

    Without `bg` the text sits on whatever the terminal shows there.
    """
    if not text:
        return b""
    place = f"\x1b[{row};{col + 1}H"
    if color_mode == "none":
        return (place + text).encode()
    back = _ansi_color(bg, color_mode, foreground=False) if bg else ""
    return (place + _ansi_color(fg, color_mode, foreground=True) + back + text + "\x1b[0m").encode()


def _centered(
    row: int, left: int, cols: int, text: str, fg: str, color_mode: str, bg: str = ""
) -> bytes:
    """Clip text to `cols` and center it within the span that starts at `left`."""
    clipped = _clip(text, cols)
    return _text_at(row, left + (cols - len(clipped)) // 2, clipped, fg, color_mode, bg)


def _backdrop(palette: Palette) -> str:
    """Return the background chrome text sits on: the theme's when it fills, else none."""
    return palette.background if chrome_for(palette).fill else ""


def _erase_sgr(palette: Palette, color_mode: str) -> bytes:
    """Reset SGR, then select a filling theme's background so erased cells take it."""
    if color_mode == "none":
        return b""
    backdrop = _backdrop(palette)
    fill = _ansi_color(backdrop, color_mode, foreground=False) if backdrop else ""
    return ("\x1b[0m" + fill).encode()


def _spaced(text: str, room: int) -> str:
    """Letter-space an uppercase title when it fits in `room`; else return it plain."""
    spaced = " ".join(_single_column(text).upper())
    return spaced if len(spaced) <= room else text


def canvas_prefix(
    plan: Layout,
    cover: np.ndarray | None,
    canvas_rows: int,
    tier: str,
    color_mode: str,
    *,
    title: str,
    artist: str,
    palette: Palette,
    accent: str,
) -> bytes:
    """Return the bytes that repaint the cover panel and caption after a change.

    The canvas rows are erased first, because a previous layout may have left stage
    pixels in the margin, panel, and gap columns. Color modes reset SGR before
    erasing, so an erased cell takes the default background and not the last stage
    cell's color. The stage rewrites its own columns in the same frame, since the
    caller invalidated its row state.

    Args:
        plan: Current column split.
        cover: Prepared or decoded cover, or None.
        canvas_rows: Rows shared by the stage and the panel, positive.
        tier: The stage's budgeted tier; the cover uses `cover_tier` of it.
        color_mode: ``truecolor``, ``256``, or ``none``.
        title: Album title for the caption.
        artist: Album artist for the caption.
        palette: Active UI theme; the artist line uses its muted role.
        accent: Legible album accent for the caption title.

    Returns:
        Cursor-addressed bytes for the caller's synchronized frame. Empty when the
        layout has no cover.
    """
    panel = plan.cover
    if panel is None and not plan.frame_rows:
        return b""
    erase = _erase_sgr(palette, color_mode) + b"".join(
        b"\x1b[%d;1H\x1b[2K" % row for row in range(1, (plan.margin_row or canvas_rows) + 1)
    )
    if plan.frame_rows:
        erase += _frame_panel(
            plan.stage_left - 1, plan.stage_cols + 2, plan.frame_rows, palette, color_mode
        )
        if panel is not None:
            erase += _frame_panel(0, plan.stage_left - 1, plan.frame_rows, palette, color_mode)
    if panel is None or cover is None:
        return erase
    art = render_cover(
        cover,
        cols=panel.cols,
        rows=panel.rows,
        tier=cover_tier(tier),
        color_mode=color_mode,
        top=panel.top,
        left=panel.left,
    )
    caption = plan.caption
    if caption is not None:
        bg = _backdrop(palette)
        art += _centered(caption.top, caption.left, caption.cols, title, accent, color_mode, bg)
        art += _centered(
            caption.top + 1, caption.left, caption.cols, artist, palette.muted, color_mode, bg
        )
    return erase + art


def status_row(height: int, width: int, text: str, palette: Palette, color_mode: str) -> bytes:
    """Paint one theme-colored text row on the terminal's last row.

    Args:
        height: Terminal height in rows, positive.
        width: Terminal width in character cells, positive.
        text: Message; clipped to the width.
        palette: Active UI theme.
        color_mode: ``truecolor``, ``256``, or ``none``.

    Returns:
        Cursor-addressed bytes.
    """
    row = _text_row(_clip(text, width), width, palette.foreground, palette.background)
    return f"\x1b[{height};1H".encode() + render_ansi([row], color_mode).encode()


def splash(
    *,
    title: str,
    artist: str,
    cover: np.ndarray | None,
    ratio: float | None,
    width: int,
    height: int,
    aspect: float,
    tier: str,
    palette: Palette,
    accent: str,
    color_mode: str,
    status: str,
) -> bytes:
    """Clear the terminal and compose the loading screen: cover, title, and status.

    The cover is centered and takes at most `_SPLASH_SHARE` of the height. The album
    title, letter-spaced when it fits, and the artist sit under it. The cover is
    omitted when it cannot reach `_MIN_COVER_ROWS`, and the text is clipped before it
    can overflow. The last row carries `status` in the transport's colors.

    Args:
        title: Album title.
        artist: Album artist.
        cover: Prepared or decoded cover, or None.
        ratio: Cover width divided by height; None without a cover.
        width: Terminal width in character cells, positive.
        height: Terminal height in rows, positive.
        aspect: Cell height divided by cell width.
        tier: Requested mosaic tier; the cover uses `cover_tier` of it.
        palette: Active UI theme.
        accent: Legible album accent for the title.
        color_mode: ``truecolor``, ``256``, or ``none``.
        status: Loading message for the last row.

    Returns:
        A full-screen frame, starting with a home and clear-to-end.
    """
    out = [_erase_sgr(palette, color_mode) + b"\x1b[H\x1b[J"]
    canvas = height - 1
    cover_rows = cover_cols = 0
    if cover is not None and ratio:
        rows = min(int(height * _SPLASH_SHARE), canvas - 3, int((width - 4) / (aspect * ratio)))
        if rows >= _MIN_COVER_ROWS:
            cover_rows, cover_cols = rows, max(1, int(rows * aspect * ratio))
    text_rows = min(2, max(0, canvas))
    block = cover_rows + (1 if cover_rows else 0) + text_rows
    row = 1 + max(0, canvas - block) // 2
    if cover_rows:
        out.append(
            render_cover(
                cover,
                cols=cover_cols,
                rows=cover_rows,
                tier=cover_tier(tier),
                color_mode=color_mode,
                top=row,
                left=(width - cover_cols) // 2,
            )
        )
        row += cover_rows + 1
    lines = ((_spaced(title, width - 4), accent), (artist, palette.muted))
    for text, color in lines[:text_rows]:
        out.append(_centered(row, 0, width, text, color, color_mode, _backdrop(palette)))
        row += 1
    out.append(status_row(height, width, status, palette, color_mode))
    return b"".join(out)


def title_card(
    cells: Cells | None,
    plan: Layout,
    canvas_rows: int,
    *,
    number: int,
    count: int,
    title: str,
    age_s: float,
    fade: bool,
    palette: Palette,
    accent: str,
    color_mode: str,
) -> bytes:
    """Overlay the movement's number and title on the stage's lower left.

    The card sits on a scrim that darkens the picture beneath it, so it reads over
    any scene without hiding it. It is drawn after the stage in the same frame and
    redrawn every frame while it lasts. The caller repaints the stage once it
    expires. With `fade`, text and scrim ease in and out over `_TITLE_FADE_S`;
    otherwise the card simply appears and leaves.

    Args:
        cells: The stage's latest fitted cells, which supply the colors under the
            card; None before the first picture.
        plan: Current layout, which gives the stage's columns.
        canvas_rows: Stage height in rows.
        number: One-based movement number.
        count: Movements in the album.
        title: Movement title.
        age_s: Wall seconds since the movement opened.
        fade: Ease the card in and out (truecolor, full motion).
        palette: Active UI theme; the title uses its lighter text or paper color.
        accent: Legible album accent for the kicker.
        color_mode: ``truecolor``, ``256``, or ``none``.

    Returns:
        Cursor-addressed bytes, or empty bytes when the card has expired, the stage
        is too small, or there is no picture yet.
    """
    if (
        cells is None
        or not 0 <= age_s < TITLE_CARD_S
        or canvas_rows < _TITLE_MIN_ROWS
        or plan.stage_cols < _TITLE_MIN_COLS
    ):
        return b""
    room = plan.stage_cols - 6
    lines = ((_clip(f"MOVEMENT {number} OF {count}", room), accent), (_clip(title, room), ""))
    plate = max(len(text) for text, _ in lines) + 4
    alpha = 1.0
    if fade:
        edge = min(age_s, TITLE_CARD_S - age_s) / _TITLE_FADE_S
        edge = min(1.0, max(0.0, edge))
        alpha = edge * edge * (3 - 2 * edge)
    out: list[str] = []
    for offset, (text, color) in enumerate(lines):
        line_row = canvas_rows - 2 + offset
        cell_row = line_row - 1
        if not 0 <= cell_row < cells.fg.shape[0]:
            continue
        padded = f"  {text}".ljust(plate)[: max(0, cells.fg.shape[1] - 2)]
        out.append(f"\x1b[{line_row + plan.stage_top - 1};{plan.stage_left + 3}H")
        if color_mode == "none":
            out.append(padded)
            continue
        # One vectorized pass per line; only the SGR formatting stays per run.
        span = slice(2, 2 + len(padded))
        under = (cells.fg[cell_row, span].astype(np.float32) + cells.bg[cell_row, span]) / 2
        scrim = under * (1 - _SCRIM * alpha)
        target = np.array(_rgb(color or _card_ink(palette)), dtype=np.float32)
        ink = scrim + (target - scrim) * alpha
        pairs = np.concatenate([ink, scrim], axis=1).round().astype(np.uint8).tolist()
        last = None
        for char, pair in zip(padded, pairs, strict=True):
            if pair != last:
                out.append(
                    _ansi_color(to_hex(tuple(pair[:3])), color_mode, foreground=True)
                    + _ansi_color(to_hex(tuple(pair[3:])), color_mode, foreground=False)
                )
                last = pair
            out.append(char)
        out.append("\x1b[0m")
    return "".join(out).encode()


def _card_ink(palette: Palette) -> str:
    """Return the lighter of the theme's text and paper colors for the card title.

    The card's scrim darkens the picture, so a light theme's dark ink would vanish
    on it; its paper color reads instead.
    """
    if relative_luminance(palette.background) > relative_luminance(palette.foreground):
        return palette.background
    return palette.foreground


def _rgb(value: str) -> tuple[int, int, int]:
    """Parse a normalized ``#rrggbb`` palette role."""
    return int(value[1:3], 16), int(value[3:5], 16), int(value[5:7], 16)


def speed_label(playing: bool, speed: float) -> str:
    """Name the transport state, including a shuttle speed other than 1x.

    Args:
        playing: Playing or paused.
        speed: Shuttle rate: 1, 2, or 4, negative for reverse.

    Returns:
        For example ``▸ PLAYING``, ``❚❚ PAUSED``, ``▸▸ 2x FAST``, or
        ``◂◂◂ 4x REWIND``. A paused shuttle reads ``❚❚ PAUSED 2x``.
    """
    if not playing:
        return "❚❚ PAUSED" if speed == 1 else f"❚❚ PAUSED {abs(speed):g}x"
    if speed == 1:
        return "▸ PLAYING"
    arrows = {1: 1, 2: 2, 4: 3}.get(int(abs(speed)), 1)
    if speed > 0:
        return f"{'▸' * arrows} {speed:g}x FAST"
    return f"{'◂' * arrows} {-speed:g}x REWIND"


def status_parts(
    width: int,
    *,
    playing: bool,
    clock: str,
    position: str,
    title: str,
    scene: str,
    motion: str,
    note: str,
    speed: float = 1.0,
    full_screen: bool = False,
    playalong: bool = False,
) -> list[tuple[str, str]]:
    """Fit the status row as styled runs that keep the state, clock, and way out.

    Bundled titles make the full row over 110 columns, so at 80 the middle
    (position, title, and scene) is cut first and ends with …. A note replaces the
    key hint and is shortened with … when long. It gives way to the plain way out
    before it can push the clock off-screen, and at the narrowest the way out wins
    over the clock.

    Args:
        width: Terminal width in character cells, positive.
        playing: Playing or paused; both 1x state labels take nine columns.
        clock: Elapsed and total time, already formatted.
        position: Movement position such as ``2/6``, or empty.
        title: Movement title.
        scene: Section or scene label, plus any tier detail.
        motion: ``full``, ``reduced``, or ``still``; anything but full is shown.
        note: Transport note, or empty.
        speed: Shuttle rate; anything but 1 is named in the state label.
        full_screen: Keep ``f full`` in the narrow hints, the way back out.
        playalong: Play-along is open: hints name its keys and Tab is the way out.

    Returns:
        ``(text, role)`` runs whose texts join to at most `width` columns. Roles
        are ``state``, ``clock``, ``title``, ``dim``, ``hint``, and ``note``.
    """
    state = speed_label(playing, speed)
    left = [(" ", "dim"), (state, "state"), ("  ", "dim"), (clock, "clock")]
    middle = [("  ", "dim")]
    if position:
        middle.append((f"{position}  ", "dim"))
    middle += [(_single_column(title), "title"), (f" · {_single_column(scene)}", "dim")]
    if motion != "full":
        middle.append((f" · motion {motion}", "dim"))
    way_out = _PLAYALONG_WAY_OUT if playalong else _WAY_OUT
    used = sum(len(text) for text, _ in left)
    if note:
        # A long note is shortened with … rather than dropped, while a readable
        # part of it fits beside the state, the clock, and the way out.
        room_for_note = width - used - len(f"  {way_out}") - 4
        clipped = _clip(note, room_for_note) if room_for_note >= _MIN_NOTE else ""
        rights = [[(way_out, "hint")]]
        if clipped:
            rights.insert(0, [(clipped, "note"), (f"  {way_out}", "hint")])
    else:
        hints = (
            _PLAYALONG_HINTS if playalong else (_FULL_SCREEN_HINTS if full_screen else _KEY_HINTS)
        )
        rights = [[(hint, "hint")] for hint in hints]
    right = rights[-1]
    # A wider key hint only wins while the title keeps `_TITLE_ROOM` columns (or all
    # it needs); a note keeps its old priority, and the last choice is taken regardless.
    reserve = 0 if note else min(sum(len(text) for text, _ in middle), _TITLE_ROOM)
    for candidate in rights:
        if used + sum(len(text) for text, _ in candidate) + 4 + reserve <= width:
            right = candidate
            break
    right_len = sum(len(text) for text, _ in right)
    room = width - used - right_len - 2
    if room <= 0:
        # Too narrow for the middle: keep state and clock, then plain way out, as
        # long as they fit; at the narrowest the way out wins over the clock.
        for parts in (
            [*left, ("  ", "dim"), *right],
            [*left, (" ", "dim"), (way_out, "hint")],
            [(" ", "dim"), (way_out, "hint")],
        ):
            if sum(len(text) for text, _ in parts) <= width:
                return parts
        return [(way_out[:width], "hint")]
    fitted: list[tuple[str, str]] = []
    left_room = room
    if sum(len(text) for text, _ in middle) > room:
        left_room = room - 1
    for text, role in middle:
        if left_room <= 0:
            break
        fitted.append((text[:left_room], role))
        left_room -= len(text)
    if sum(len(text) for text, _ in middle) > room:
        fitted.append(("…", "dim"))
    gap = width - used - sum(len(text) for text, _ in fitted) - right_len - 1
    return [*left, *fitted, (" " * gap, "dim"), *right, (" ", "dim")]


def _rail(
    width: int, progress: float, ticks: set[int], accent: str, palette: Palette
) -> list[Cell]:
    """Build the progress rail in the theme's glyphs and colors.

    The original look is a brightening heavy line with a half-cell head; section
    ticks rise from the line (┴, ┻) instead of spanning the whole cell, so they read
    as ruler marks rather than full-height bars. Themes may add end caps, a glyph
    playhead that is always drawn, and rainbow, striped, or solid fills.

    `ticks` are columns of the full width; end caps shrink the rail, so ticks are
    rescaled onto the inner columns.
    """
    rail = chrome_for(palette).rail
    caps = rail.caps if len(rail.caps) == 2 and width >= 4 else ""
    inner = width - (2 if caps else 0)
    if caps:
        ticks = {min(inner - 1, tick * inner // max(1, width)) for tick in ticks}
    exact = min(1.0, max(0.0, progress)) * inner
    filled = int(exact)
    if rail.head:
        head_col = min(filled, inner - 1)
        filled = head_col
    else:
        head_col = filled if filled < inner and exact - filled >= 0.5 else -1
    colors = rail_colors(rail, filled, accent, palette, _RAIL_STEPS)
    track = mix(palette.background, palette.muted, 0.6)
    cells = []
    for col in range(inner):
        if col == head_col:
            color, char = accent, rail.head or "╸"
        elif col < filled:
            color = colors[col]
            char = rail.tick_filled if col in ticks else rail.filled
        elif col in ticks:
            color, char = palette.muted, rail.tick_empty
        else:
            color, char = track, rail.empty
        cells.append(Cell(char, color, palette.background))
    if caps:
        cells = [
            Cell(caps[0], palette.border, palette.background),
            *cells,
            Cell(caps[1], palette.border, palette.background),
        ]
    return cells


def rail_fraction(col: int, width: int, palette: Palette) -> float:
    """Map a zero-based rail column to a movement fraction from 0 to 1.

    Args:
        col: Zero-based terminal column of a click on the rail row.
        width: Terminal width in character cells.
        palette: Active theme, whose rail may have end caps.

    Returns:
        The position the column stands for; caps clamp to the ends.
    """
    caps = len(chrome_for(palette).rail.caps) == 2 and width >= 4
    if caps:
        col, width = col - 1, width - 2
    return min(1.0, max(0.0, col / max(1, width - 1)))


def transport(
    width: int,
    height: int,
    *,
    progress: float,
    ticks: set[int],
    parts: list[tuple[str, str]],
    palette: Palette,
    accent: str,
    color_mode: str,
) -> bytes:
    """Paint the transport: the rail above the status row when height allows.

    Args:
        width: Terminal width in character cells, positive.
        height: Terminal height in rows, positive; the rail needs `RAIL_MIN_ROWS`.
        progress: Movement progress from 0 to 1.
        ticks: Rail columns that mark section starts.
        parts: Styled runs from `status_parts`.
        palette: Active UI theme.
        accent: Legible album accent for the rail and the state label.
        color_mode: ``truecolor``, ``256``, or ``none``.

    Returns:
        Cursor-addressed bytes for the last one or two rows.
    """
    roles = {
        "state": accent,
        "clock": palette.foreground,
        "title": palette.foreground,
        "dim": palette.muted,
        "hint": palette.muted,
        "note": palette.warning,
    }
    status: list[Cell] = []
    for text, role in parts:
        status += [Cell(char, roles[role], palette.background) for char in text]
    status = status[:width] + _text_row("", width - len(status), palette.muted, palette.background)
    rows = [status]
    if height >= RAIL_MIN_ROWS:
        rows.insert(0, _rail(width, progress, ticks, accent, palette))
    top = height - len(rows) + 1
    return f"\x1b[{top};1H".encode() + _terminal_frame(render_ansi(rows, color_mode)).encode()


# Playback controls shown by `?`. Kept here, beside the status-row hints, so the
# two cannot disagree about a key.
PLAYBACK_KEYS: tuple[tuple[str, str], ...] = (
    ("Space or k", "pause or resume"),
    ("l", "faster: 1x, 2x, 4x (from rewind: back to 1x)"),
    ("j", "rewind: 1x, 2x, 4x backwards"),
    (", or .", "skip back or ahead 10 seconds"),
    ("← or →", "previous or next movement"),
    ("f", "full screen on or off"),
    ("m / g", "motion on or off / picture detail"),
    ("t", "next theme"),
    ("Tab", "play along: the letters play notes"),
    ("o", "score view, when the track has a score"),
    ("mouse", "click the timeline to jump, or a key below"),
    ("q or Esc", "back to the library"),
)
# First word of a hint segment -> the key a click on that segment sends.
_HINT_KEYS = {
    "←/→": "right",
    "j/l": "l",
    "space": " ",
    "f": "f",
    "t": "t",
    "tab": "tab",
    "?": "?",
    "q": "q",
}


def keys_overlay(width: int, height: int, palette: Palette, color_mode: str) -> bytes:
    """Draw the playback controls in a framed, centered box over the stage.

    The box takes the theme's frame and solid background so it reads over any
    picture; the caller repaints the stage when it closes.

    Args:
        width: Terminal width in character cells.
        height: Terminal height in rows.
        palette: Active theme.
        color_mode: ``truecolor``, ``256``, or ``none``.

    Returns:
        Cursor-addressed bytes, or empty bytes when the terminal is too small.
    """
    title = "PLAYBACK CONTROLS"
    footer = "press any key to close"
    lines = [(f"{keys:<11} {text}", keys) for keys, text in PLAYBACK_KEYS]
    inner = max(len(title), len(footer), *(len(text) for text, _ in lines)) + 4
    box_w = min(width - 2, inner + 2)
    box_h = len(lines) + 6
    if box_w < 24 or height < box_h + 1:
        return b""
    left = (width - box_w) // 2
    top = max(1, (height - 1 - box_h) // 2 + 1)
    tl, tr, bl, br, horiz, vert = frame_glyphs(palette, color_mode)
    bg = palette.background
    rows: list[list[Cell]] = [_text_row(tl + horiz * (box_w - 2) + tr, box_w, palette.border, bg)]

    def framed(text: str, fg: str) -> list[Cell]:
        body = _text_row(f"  {_clip(text, box_w - 6)}", box_w - 2, fg, bg)
        return [Cell(vert, palette.border, bg), *body, Cell(vert, palette.border, bg)]

    rows.append(framed(title, palette.accent))
    rows.append(framed("", palette.foreground))
    for text, keys in lines:
        row = framed(text, palette.muted)
        for offset in range(len(keys)):
            if 3 + offset < box_w - 1:
                row[3 + offset] = Cell(row[3 + offset].char, palette.foreground, bg)
        rows.append(row)
    rows.append(framed("", palette.foreground))
    rows.append(framed(footer, palette.warning))
    rows.append(_text_row(bl + horiz * (box_w - 2) + br, box_w, palette.border, bg))
    return b"".join(
        f"\x1b[{top + index};{left + 1}H".encode() + render_ansi([row], color_mode).encode()
        for index, row in enumerate(rows)
    )


def status_click(parts: list[tuple[str, str]], col: int) -> str | None:
    """Return the key a click on the status row stands for, if any.

    The state label toggles pause, and each hint segment (``t theme``, ``q back``)
    sends its key, so every control on the row can be clicked.

    Args:
        parts: Runs from `status_parts`, as drawn.
        col: Zero-based column of the click.

    Returns:
        A key name for the playback loop, or None for a click on plain text.
    """
    at = 0
    for text, role in parts:
        if at <= col < at + len(text):
            if role == "state":
                return " "
            if role != "hint":
                return None
            offset = col - at
            start = 0
            for segment in text.split("  "):
                if start <= offset < start + len(segment) and segment.strip():
                    return _HINT_KEYS.get(segment.split()[0])
                start += len(segment) + 2
            return None
        at += len(text)
    return None
