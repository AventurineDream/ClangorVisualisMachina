"""Paint the play-along strip: instruments, a keyboard that lights up, and the settings.

The strip sits on the rows just above the transport (at the bottom in full screen)
and is repainted every frame from a `View`, like the transport. Each setting is
printed next to the key that changes it, so the strip doubles as its own legend.
It has three sizes: four rows (instruments, two keyboard rows with the settings
beside them, and a status row), two rows (a one-line keyboard and status), and a
single status row for small terminals. `help_card` draws the full key reference
over the stage while ``?`` holds it open.

Every function is pure: sizes, colors and state in, cursor-addressed bytes out.
No-color mode marks held keys with brackets instead of color. Rows are one-based
terminal rows; columns are zero-based.
"""

from __future__ import annotations

from collections.abc import Sequence

from clangor_visualis_machina.colorutil import mix
from clangor_visualis_machina.paint import Cell, _single_column, _text_row, render_ansi
from clangor_visualis_machina.palette import Palette

from .keyboard import ASCII_NAMES, NAMES, NOTE_KEYS, note_name
from .performer import TONE_STEPS, View

FULL_ROWS, COMPACT_ROWS, LINE_ROWS = 4, 2, 1
_CAP = 6  # Columns per keycap: " a C  " or " w C♯ ".
_STRIDE = 7  # Natural keys sit one column apart.
_KEYBOARD_COLS = 2 + 8 * _STRIDE
_NATURALS = ("a", "s", "d", "f", "j", "k", "l", ";")
# Each sharp sits over the gap between the naturals it lies between.
_SHARPS = {"w": 0, "e": 1, "i": 3, "o": 4, "p": 5}
_SEMITONE = dict(NOTE_KEYS)
_ORDER = [key for key, _ in NOTE_KEYS]
_LEAVE = "tab leave"


def rows_for(width: int, height: int) -> int:
    """Choose how many rows the strip takes at this terminal size.

    Args:
        width: Terminal columns.
        height: Terminal rows.

    Returns:
        `FULL_ROWS`, `COMPACT_ROWS`, `LINE_ROWS`, or 0 when the terminal is too
        small to give the stage anything if the strip took a row.
    """
    if height >= 24 and width >= _KEYBOARD_COLS + 2:
        return FULL_ROWS
    if height >= 14 and width >= 40:
        return COMPACT_ROWS
    return LINE_ROWS if height >= 5 else 0


def _tone(step: int) -> str:
    return "0" if step == 0 else f"{step:+d}/{TONE_STEPS}"


def _lock(view: View) -> str:
    mode = {"free": "off", "in key": "on", "snap": "snap"}[view.key_mode]
    return f"lock {mode} · {view.key_label or 'key unknown'}"


def _settings(view: View, ascii_only: bool) -> list[tuple[str, str]]:
    """Each setting as ``(keys, text)``: the keys that change it, then its value."""
    return [
        (", .", f"octave {note_name(view.base, ascii_only=ascii_only)}"),
        ("- =", view.dynamic),
        ("[ ]", f"tone {_tone(view.tone)}"),
        ("/", f"vibrato {view.vibrato}"),
        ("\\", view.space),
        ("'", f"sustain {'on' if view.sustain else 'off'}"),
        ("0", _lock(view)),
    ]


class _Row:
    """A row of cells built left to right, with colors by role."""

    def __init__(self, width: int, palette: Palette) -> None:
        self.width = width
        self.palette = palette
        self.cells: list[Cell] = []

    def text(self, text: str, fg: str, bg: str | None = None) -> None:
        room = self.width - len(self.cells)
        if room <= 0:
            return
        clean = _single_column(text)[:room]
        self.cells += [Cell(char, fg, bg or self.palette.background) for char in clean]

    def pad_to(self, column: int) -> None:
        while len(self.cells) < min(column, self.width):
            self.cells.append(Cell(" ", self.palette.foreground, self.palette.background))

    @property
    def used(self) -> int:
        return len(self.cells)

    def finish(self) -> list[Cell]:
        self.pad_to(self.width)
        return self.cells[: self.width]


def _paint_rows(top: int, rows: Sequence[list[Cell]], color_mode: str) -> bytes:
    out = []
    for offset, row in enumerate(rows):
        out.append(f"\x1b[{top + offset};1H".encode())
        out.append(render_ansi([row], color_mode).encode())
    return b"".join(out)


def _cap(
    view: View, key: str, *, ascii_only: bool, color_mode: str, palette: Palette, accent: str
) -> tuple[str, str, str]:
    """Return a keycap's text and colors from what the key does now."""
    index = _ORDER.index(key)
    midi = view.base + _SEMITONE[key]
    sharp = key in _SHARPS
    name = (ASCII_NAMES if ascii_only else NAMES)[midi % 12]
    fg = palette.foreground
    bg = mix(palette.background, palette.foreground, 0.08 if sharp else 0.2)
    held = key in view.held
    if not view.playable[index]:
        name, fg = "", mix(palette.background, palette.muted, 0.45)
    elif not view.in_key[index]:
        fg = mix(bg, palette.muted, 0.7)
        name = "·" if view.key_mode == "in key" else name
    if key in view.sustained:
        bg = mix(palette.background, accent, 0.45)
    if held:
        fg, bg = palette.background, accent
    text = f" {key} {name:<2} "
    if color_mode == "none":
        if held:
            text = f"[{key} {name:<2}]"
        elif key in view.sustained:
            text = f"({key} {name:<2})"
    return text[:_CAP], fg, bg


def _keyboard_rows(
    view: View, width: int, *, ascii_only: bool, color_mode: str, palette: Palette, accent: str
) -> tuple[_Row, _Row]:
    upper, lower = _Row(width, palette), _Row(width, palette)
    for key, position in _SHARPS.items():
        upper.pad_to(2 + position * _STRIDE + 4)
        text, fg, bg = _cap(
            view, key, ascii_only=ascii_only, color_mode=color_mode, palette=palette, accent=accent
        )
        upper.text(text, fg, bg)
    for position, key in enumerate(_NATURALS):
        lower.pad_to(2 + position * _STRIDE)
        text, fg, bg = _cap(
            view, key, ascii_only=ascii_only, color_mode=color_mode, palette=palette, accent=accent
        )
        lower.text(text, fg, bg)
    upper.pad_to(_KEYBOARD_COLS)
    lower.pad_to(_KEYBOARD_COLS)
    return upper, lower


def _instruments(row: _Row, view: View, palette: Palette, accent: str, color_mode: str) -> None:
    """Number and name every instrument, the chosen one lit; or just the chosen one."""
    entries = [f" {slot + 1} {name} " for slot, name in enumerate(view.names)]
    if row.used + sum(len(entry) + 1 for entry in entries) > row.width:
        chosen = f" {view.slot + 1}/{len(view.names)} {view.instrument} "
        row.text(chosen, palette.background, accent)
        if color_mode == "none":
            row.text("  1-5 choose", palette.muted)
        return
    for slot, entry in enumerate(entries):
        if slot == view.slot:
            label = f"[{entry.strip()}]" if color_mode == "none" else entry
            row.text(label, palette.background, accent)
        else:
            row.text(entry, palette.foreground)
        row.text(" ", palette.muted)


def _status(
    row: _Row, view: View, status: str, palette: Palette, accent: str, *, settings: str = ""
) -> None:
    """Fill the status row: engine trouble, else the last change, else the way around."""
    if status:
        row.text(f" {status}", palette.warning)
        return
    if view.toast:
        row.text(f" {view.toast}", accent)
        return
    hints = "  ? help   space pause   ←/→ movement   " + _LEAVE
    if not view.enhanced:
        hints = "  ? help   ' sustain holds chords here   " + _LEAVE
    if settings:
        row.text(f" {settings}", palette.foreground)
    row.text(hints, palette.muted)


def strip(
    view: View,
    *,
    width: int,
    top: int,
    rows: int,
    palette: Palette,
    accent: str,
    color_mode: str,
    ascii_only: bool = False,
    status: str = "",
) -> bytes:
    """Paint the play-along strip on `rows` rows starting at terminal row `top`.

    Args:
        view: Play-along state from `Performer.view`.
        width: Terminal columns.
        top: One-based row of the strip's first row.
        rows: `FULL_ROWS`, `COMPACT_ROWS` or `LINE_ROWS`; 0 paints nothing.
        palette: Active UI theme.
        accent: Legible album accent; held keys and the chosen instrument use it.
        color_mode: ``truecolor``, ``256`` or ``none``.
        ascii_only: Spell sharps ``#`` for consoles without ``♯``.
        status: Engine message (starting, or why there is no sound); it takes
            the status row's place while set.

    Returns:
        Cursor-addressed bytes for the strip's rows.
    """
    if rows <= 0 or width <= 0:
        return b""
    settings = _settings(view, ascii_only)
    if rows >= FULL_ROWS:
        head = _Row(width, palette)
        head.text(" ♪ PLAY-ALONG " if not ascii_only else " PLAY-ALONG ", accent)
        head.text(f"{view.band}   ", palette.muted)
        _instruments(head, view, palette, accent, color_mode)
        upper, lower = _keyboard_rows(
            view,
            width,
            ascii_only=ascii_only,
            color_mode=color_mode,
            palette=palette,
            accent=accent,
        )
        left = []
        for keyboard_row in (upper, lower):
            keyboard_row.pad_to(_KEYBOARD_COLS + 2)
            left.append(keyboard_row)
        spill: list[str] = []
        target = 0
        for keys, text in settings:
            piece_len = len(keys) + 1 + len(text) + 3
            while target < 2 and left[target].used + piece_len > width:
                target += 1
            if target >= 2:
                spill.append(f"{keys} {text}")
                continue
            left[target].text(keys + " ", palette.muted)
            left[target].text(text, palette.foreground)
            left[target].text("   ", palette.muted)
        tail = _Row(width, palette)
        _status(tail, view, status, palette, accent, settings="   ".join(spill))
        painted = [head.finish(), upper.finish(), lower.finish(), tail.finish()]
        return _paint_rows(top, painted, color_mode)
    if rows >= COMPACT_ROWS:
        keys = _Row(width, palette)
        keys.text(" ", palette.foreground)
        wide = width >= 13 * 5 + 2
        for key in _ORDER:
            text, fg, bg = _cap(
                view,
                key,
                ascii_only=ascii_only,
                color_mode=color_mode,
                palette=palette,
                accent=accent,
            )
            keys.text(
                text[:5] if wide else (text[:2] if color_mode != "none" else text[:3]), fg, bg
            )
        keys.text(f"  {view.slot + 1} {view.instrument}", accent)
        tail = _Row(width, palette)
        brief = f"{note_name(view.base, ascii_only=ascii_only)} {view.dynamic} · {_lock(view)}"
        _status(tail, view, status, palette, accent, settings=brief)
        return _paint_rows(top, [keys.finish(), tail.finish()], color_mode)
    line = _Row(width, palette)
    mark = " " if ascii_only else " ♪ "
    line.text(f"{mark}{view.slot + 1} {view.instrument}", accent)
    line.text(
        f" · {note_name(view.base, ascii_only=ascii_only)} {view.dynamic}", palette.foreground
    )
    _status(line, view, status, palette, accent)
    return _paint_rows(top, [line.finish()], color_mode)


HELP_LINES: tuple[tuple[str, str], ...] = (
    ("PLAY-ALONG KEYS", ""),
    ("a s d f  j k l ;", "C D E F G A B C"),
    ("w e  i o p", "C♯ D♯  F♯ G♯ A♯"),
    ("Shift + note", "accent"),
    ("1 to 5", "choose the instrument"),
    (", .", "octave down / up"),
    ("- =", "softer / louder"),
    ("[ ]", "darker / brighter tone"),
    ("/", "vibrato: off, natural, deep"),
    ("\\", "space: dry, room, hall, echo"),
    ("'", "sustain: notes ring after you let go"),
    ("0", "key lock: off, on (out-of-key notes silent), snap"),
    ("↑ ↓", "bend the pitch while held"),
    ("backspace", "silence everything"),
    ("space  ← →", "pause, change movement"),
    ("tab or esc", "leave play-along      ? closes this card"),
)


def help_card(
    *,
    left: int,
    top: int,
    cols: int,
    rows: int,
    palette: Palette,
    accent: str,
    color_mode: str,
    enhanced: bool,
    ascii_only: bool = False,
) -> bytes:
    """Draw the key reference centered over the stage.

    Args:
        left: Zero-based column of the stage's first cell.
        top: One-based row of the stage's first row.
        cols: Stage columns.
        rows: Stage rows.
        palette: Active UI theme; the card uses its panel and text roles.
        accent: Legible album accent for the keys.
        color_mode: ``truecolor``, ``256`` or ``none``.
        enhanced: The terminal reports key releases, so chords hold.
        ascii_only: Spell sharps and arrows in ASCII.

    Returns:
        Cursor-addressed bytes; the caller repaints the stage when the card closes.
    """
    lines = list(HELP_LINES)
    if not enhanced:
        lines.insert(-1, ("this terminal", "repeats one key at a time: use ' to hold chords"))
    if ascii_only:
        lines = [
            (keys.replace("↑ ↓", "up down").replace("← →", "left right"), text.replace("♯", "#"))
            for keys, text in lines
        ]
    key_cols = max(len(keys) for keys, _ in lines) + 3
    width = min(cols - 2, key_cols + max(len(text) for _, text in lines) + 4)
    height = min(rows - 1, len(lines) + 2)
    if width < 24 or height < 5:
        return b""
    x = left + (cols - width) // 2
    y = top + (rows - height) // 2
    panel = mix(palette.background, palette.panel, 0.5) if palette.panel else palette.background
    painted: list[list[Cell]] = []
    blank = _text_row("", width, palette.foreground, panel)
    painted.append(blank)
    for keys, text in lines[: height - 2]:
        row = _Row(width, palette)
        if not text:
            row.text(f"  {keys}", accent, panel)
        else:
            row.text(f"  {keys}".ljust(key_cols), accent, panel)
            row.text(text, palette.foreground, panel)
        row.cells += [Cell(" ", palette.foreground, panel)] * max(0, width - row.used)
        painted.append(row.cells[:width])
    painted.append(blank)
    out = []
    for offset, row in enumerate(painted):
        out.append(f"\x1b[{y + offset};{x + 1}H".encode())
        out.append(render_ansi([row], color_mode).encode())
    return b"".join(out)
