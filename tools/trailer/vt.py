"""Emulate the player's terminal output and rasterize the screen to RGB frames.

The trailer records what the real player writes, byte for byte, then plays those
bytes into this emulator, so every frame shows exactly what a terminal would.
`Screen` understands the control set the player emits (cursor addressing, SGR
colors in truecolor, 256 and 16-color forms, line and screen erase, private modes);
anything else is skipped rather than guessed. `Rasterizer` draws block, mosaic,
braille and box glyphs as geometry, the way kitty draws them, and every other
character from a monospace font with fallbacks. Pure computation: no terminal I/O.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from clangor_visualis_machina.viz.glyphs import TIERS

# xterm's default sixteen colors: only reached when a page asks for ANSI 0-15.
_ANSI16 = np.array(
    [
        (0, 0, 0),
        (205, 0, 0),
        (0, 205, 0),
        (205, 205, 0),
        (0, 0, 238),
        (205, 0, 205),
        (0, 205, 205),
        (229, 229, 229),
        (127, 127, 127),
        (255, 0, 0),
        (0, 255, 0),
        (255, 255, 0),
        (92, 92, 255),
        (255, 0, 255),
        (0, 255, 255),
        (255, 255, 255),
    ],
    dtype=np.uint8,
)
_CUBE = (0, 95, 135, 175, 215, 255)
_XTERM256 = np.concatenate(
    (
        _ANSI16,
        np.array([(r, g, b) for r in _CUBE for g in _CUBE for b in _CUBE], dtype=np.uint8),
        np.array([(8 + 10 * i,) * 3 for i in range(24)], dtype=np.uint8),
    )
)

BOLD, DIM, ITALIC, UNDERLINE, REVERSE = 1, 2, 4, 8, 16
# Right half of a wide character: the cell keeps the character behind this marker.
WIDE_RIGHT = "\x00"

_TOKEN = re.compile(
    r"\x1b\[([0-9;:?<>=]*)([ -/]*)([@-~])"  # CSI
    r"|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)"  # OSC, skipped
    r"|\x1b[PX^_][^\x1b]*\x1b\\"  # DCS/SOS/PM/APC, skipped
    r"|\x1b[()*+#%][0-9A-Za-z]"  # charset selection, skipped
    r"|\x1b([0-9A-Za-z=<>\\])"  # two-byte escapes
    r"|([\x00-\x1a\x1c-\x1f\x7f])"  # C0 controls
    r"|([^\x00-\x1f\x7f]+)"  # printable text
)


@lru_cache(maxsize=4096)
def _width(char: str) -> int:
    """Terminal column width of one code point: 0 for combining, 2 for wide."""
    if unicodedata.combining(char) or unicodedata.category(char) in ("Mn", "Me", "Cf"):
        return 0
    return 2 if unicodedata.east_asian_width(char) in ("W", "F") else 1


class Screen:
    """A fixed-size character grid with per-cell colors and attributes.

    Args:
        cols: Columns, positive.
        rows: Rows, positive.
        fg: Default foreground RGB.
        bg: Default background RGB.
    """

    def __init__(
        self,
        cols: int,
        rows: int,
        *,
        fg: tuple[int, int, int] = (221, 221, 221),
        bg: tuple[int, int, int] = (0, 0, 0),
    ) -> None:
        self.cols, self.rows = cols, rows
        self.default_fg = np.array(fg, dtype=np.uint8)
        self.default_bg = np.array(bg, dtype=np.uint8)
        self.chars = [[" "] * cols for _ in range(rows)]
        self.fg = np.empty((rows, cols, 3), dtype=np.uint8)
        self.bg = np.empty((rows, cols, 3), dtype=np.uint8)
        self.flags = np.zeros((rows, cols), dtype=np.uint8)
        self.fg[:] = self.default_fg
        self.bg[:] = self.default_bg
        self.y = self.x = 0
        self._wrap_pending = False
        self._saved = (0, 0)
        self._pen_fg: np.ndarray | None = None
        self._pen_bg: np.ndarray | None = None
        self._pen_flags = 0
        self.cursor_visible = True

    def feed(self, data: bytes | str) -> None:
        """Apply terminal output in order."""
        text = data.decode("utf-8", "replace") if isinstance(data, bytes) else data
        for match in _TOKEN.finditer(text):
            params, inter, final, esc, control, printable = match.groups()
            if printable is not None:
                self._print(printable)
            elif final is not None:
                self._csi(params, inter, final)
            elif control is not None:
                self._control(control)
            elif esc is not None:
                self._escape(esc)

    # Text and controls -------------------------------------------------------------

    def _print(self, text: str) -> None:
        fg = self.default_fg if self._pen_fg is None else self._pen_fg
        bg = self.default_bg if self._pen_bg is None else self._pen_bg
        flags = self._pen_flags
        for char in text:
            width = _width(char)
            if width == 0:
                # A combining mark joins the previous cell.
                px = self.x - 1 if not self._wrap_pending else self.x
                if 0 <= px < self.cols:
                    self.chars[self.y][px] += char
                continue
            if self._wrap_pending or self.x + width > self.cols:
                self.x = 0
                self._line_feed()
                self._wrap_pending = False
            row = self.chars[self.y]
            row[self.x] = char
            self.fg[self.y, self.x] = fg
            self.bg[self.y, self.x] = bg
            self.flags[self.y, self.x] = flags
            if width == 2:
                row[self.x + 1] = WIDE_RIGHT + char
                self.fg[self.y, self.x + 1] = fg
                self.bg[self.y, self.x + 1] = bg
                self.flags[self.y, self.x + 1] = flags
            if self.x + width >= self.cols:
                self.x = self.cols - 1
                self._wrap_pending = True
            else:
                self.x += width

    def _line_feed(self) -> None:
        if self.y < self.rows - 1:
            self.y += 1
            return
        # Scroll the whole screen up one row.
        self.chars = [*self.chars[1:], [" "] * self.cols]
        for array, blank in ((self.fg, self.default_fg), (self.bg, self._erase_bg())):
            array[:-1] = array[1:]
            array[-1] = blank
        self.flags[:-1] = self.flags[1:]
        self.flags[-1] = 0

    def _control(self, char: str) -> None:
        if char == "\r":
            self.x = 0
            self._wrap_pending = False
        elif char in "\n\x0b\x0c":
            self._line_feed()
            self._wrap_pending = False
        elif char == "\b":
            self.x = max(0, self.x - 1)
            self._wrap_pending = False
        elif char == "\t":
            self.x = min(self.cols - 1, (self.x // 8 + 1) * 8)

    def _escape(self, char: str) -> None:
        if char == "7":
            self._saved = (self.y, self.x)
        elif char == "8":
            self.y, self.x = self._saved
        elif char == "c":
            self._erase(0, 0, self.rows, self.cols)
            self.y = self.x = 0
            self._sgr("0")
        elif char == "M":
            self.y = max(0, self.y - 1)
        elif char == "D":
            self._line_feed()
        elif char == "E":
            self.x = 0
            self._line_feed()

    # CSI ---------------------------------------------------------------------------

    def _csi(self, params: str, inter: str, final: str) -> None:
        if inter:
            return
        if params[:1] in ("?", "<", ">", "="):
            if params.startswith("?") and final in "hl":
                for mode in params[1:].split(";"):
                    if mode == "25":
                        self.cursor_visible = final == "h"
                    elif mode in ("1049", "47", "1047") and final == "h":
                        self._erase(0, 0, self.rows, self.cols)
            return
        if final == "m":
            self._sgr(params)
            return
        numbers = [int(p) if p.isdigit() else 0 for p in params.split(";")] if params else []

        def arg(index: int, default: int) -> int:
            value = numbers[index] if index < len(numbers) else 0
            return value or default

        self._wrap_pending = False
        if final in "Hf":
            self.y = min(self.rows, arg(0, 1)) - 1
            self.x = min(self.cols, arg(1, 1)) - 1
        elif final == "A":
            self.y = max(0, self.y - arg(0, 1))
        elif final in "Be":
            self.y = min(self.rows - 1, self.y + arg(0, 1))
        elif final in "Ca":
            self.x = min(self.cols - 1, self.x + arg(0, 1))
        elif final == "D":
            self.x = max(0, self.x - arg(0, 1))
        elif final in "G`":
            self.x = min(self.cols, arg(0, 1)) - 1
        elif final == "d":
            self.y = min(self.rows, arg(0, 1)) - 1
        elif final == "K":
            mode = arg(0, 0)
            start, end = {0: (self.x, self.cols), 1: (0, self.x + 1)}.get(mode, (0, self.cols))
            self._erase(self.y, start, self.y + 1, end)
        elif final == "J":
            mode = arg(0, 0)
            if mode == 0:
                self._erase(self.y, self.x, self.y + 1, self.cols)
                self._erase(self.y + 1, 0, self.rows, self.cols)
            elif mode == 1:
                self._erase(0, 0, self.y, self.cols)
                self._erase(self.y, 0, self.y + 1, self.x + 1)
            else:
                self._erase(0, 0, self.rows, self.cols)
        elif final == "X":
            self._erase(self.y, self.x, self.y + 1, min(self.cols, self.x + arg(0, 1)))
        elif final == "s":
            self._saved = (self.y, self.x)
        elif final == "u":
            self.y, self.x = self._saved

    def _erase_bg(self) -> np.ndarray:
        # Background color erase: cleared cells take the pen's background.
        return self.default_bg if self._pen_bg is None else self._pen_bg

    def _erase(self, top: int, left: int, bottom: int, right: int) -> None:
        if bottom <= top or right <= left:
            return
        for y in range(top, bottom):
            self.chars[y][left:right] = [" "] * (right - left)
        self.fg[top:bottom, left:right] = self.default_fg
        self.bg[top:bottom, left:right] = self._erase_bg()
        self.flags[top:bottom, left:right] = 0

    def _sgr(self, params: str) -> None:
        parts = [int(p) if p.isdigit() else 0 for p in re.split("[;:]", params)] if params else [0]
        i = 0
        while i < len(parts):
            code = parts[i]
            if code == 0:
                self._pen_fg = self._pen_bg = None
                self._pen_flags = 0
            elif code == 1:
                self._pen_flags |= BOLD
            elif code == 2:
                self._pen_flags |= DIM
            elif code == 3:
                self._pen_flags |= ITALIC
            elif code == 4:
                self._pen_flags |= UNDERLINE
            elif code == 7:
                self._pen_flags |= REVERSE
            elif code == 22:
                self._pen_flags &= ~(BOLD | DIM)
            elif code == 23:
                self._pen_flags &= ~ITALIC
            elif code == 24:
                self._pen_flags &= ~UNDERLINE
            elif code == 27:
                self._pen_flags &= ~REVERSE
            elif 30 <= code <= 37:
                self._pen_fg = _ANSI16[code - 30]
            elif 90 <= code <= 97:
                self._pen_fg = _ANSI16[code - 82]
            elif 40 <= code <= 47:
                self._pen_bg = _ANSI16[code - 40]
            elif 100 <= code <= 107:
                self._pen_bg = _ANSI16[code - 92]
            elif code == 39:
                self._pen_fg = None
            elif code == 49:
                self._pen_bg = None
            elif code in (38, 48) and i + 1 < len(parts):
                if parts[i + 1] == 5 and i + 2 < len(parts):
                    color = _XTERM256[parts[i + 2] % 256]
                    i += 2
                elif parts[i + 1] == 2 and i + 4 < len(parts):
                    color = np.array(parts[i + 2 : i + 5], dtype=np.uint8)
                    i += 4
                else:
                    break
                if code == 38:
                    self._pen_fg = color
                else:
                    self._pen_bg = color
            i += 1

    def text(self) -> list[str]:
        """Return each row as plain text, wide characters counted once."""
        return ["".join(c for c in row if not c.startswith(WIDE_RIGHT)) for row in self.chars]


# Rasterizer ------------------------------------------------------------------------

_FONT_DIRS = (Path("/usr/share/fonts"), Path.home() / ".local/share/fonts", Path("/Library/Fonts"))
_FONT_FILES = {
    "regular": ("JetBrainsMono-Regular.ttf", "DejaVuSansMono.ttf"),
    "bold": ("JetBrainsMono-Bold.ttf", "JetBrainsMono-ExtraBold.ttf", "DejaVuSansMono-Bold.ttf"),
    "fallback": (
        "DejaVuSansMono.ttf",
        "DejaVuSans.ttf",
        "FreeSerif.ttf",
        "FreeMono.ttf",
        "unifont.otf",
        "unifont.ttf",
        "unifont_upper.otf",
        "unifont_upper.ttf",
    ),
}


@lru_cache(maxsize=64)
def find_font(name: str) -> Path | None:
    """Locate a font file by basename under the usual font directories."""
    for root in _FONT_DIRS:
        if root.is_dir():
            for path in root.rglob(name):
                return path
    return None


def _mosaic_patterns() -> dict[str, tuple[int, int, int]]:
    """Map every mosaic glyph to (sub_w, sub_h, row-major pattern bits)."""
    table: dict[str, tuple[int, int, int]] = {}
    for name in ("half", "quadrant", "sextant", "octant"):
        spec = TIERS[name]
        for pattern, glyph in enumerate(spec.glyphs):
            if len(glyph) == 1 and glyph != " ":
                table.setdefault(glyph, (spec.sub_w, spec.sub_h, pattern))
    return table


_MOSAIC = _mosaic_patterns()
_BRAILLE_BITS = (0, 3, 1, 4, 2, 5, 6, 7)  # Unicode dot order for row-major bits


def _block_mask(char: str, w: int, h: int) -> np.ndarray | None:
    """Exact masks for block elements, shades, mosaics and braille, or None."""
    y, x = np.mgrid[:h, :w]
    cy, cx = (y + 0.5) / h, (x + 0.5) / w
    code = ord(char[0]) if char else 0
    if char in _MOSAIC:
        sw, sh, pattern = _MOSAIC[char]
        bit = (cy * sh).astype(int) * sw + (cx * sw).astype(int)
        return ((pattern >> bit) & 1).astype(np.float32)
    if 0x2581 <= code <= 0x2588:  # lower eighths and full block
        return (cy >= 1 - (code - 0x2580) / 8).astype(np.float32)
    if 0x2589 <= code <= 0x258F:  # left eighths
        return (cx < (0x2590 - code) / 8).astype(np.float32)
    if code == 0x2594:
        return (cy < 1 / 8).astype(np.float32)
    if code == 0x2595:
        return (cx >= 7 / 8).astype(np.float32)
    if code in (0x2591, 0x2592, 0x2593):
        return np.full((h, w), (code - 0x2590) / 4, dtype=np.float32)
    if 0x2800 < code <= 0x28FF:
        dots = code - 0x2800
        mask = np.zeros((h, w), dtype=np.float32)
        for bit, dot in enumerate(_BRAILLE_BITS):
            if (dots >> dot) & 1:
                row, col = divmod(bit, 2)
                inside = ((x + 0.5 - (col + 0.5) * w / 2) / (w / 5.5)) ** 2 + (
                    (y + 0.5 - (row + 0.5) * h / 4) / (h / 11)
                ) ** 2 <= 1
                mask[inside] = 1
        return mask
    return None


# Box drawing: (up, right, down, left) weights; 1 light, 2 heavy, 3 double.
_BOX: dict[str, tuple[int, int, int, int]] = {}


def _box_table() -> None:
    light = "─│┌┐└┘├┤┬┴┼"
    shapes = [
        (0, 1, 0, 1),
        (1, 0, 1, 0),
        (0, 1, 1, 0),
        (0, 0, 1, 1),
        (1, 1, 0, 0),
        (1, 0, 0, 1),
        (1, 1, 1, 0),
        (1, 0, 1, 1),
        (0, 1, 1, 1),
        (1, 1, 0, 1),
        (1, 1, 1, 1),
    ]
    for weight, chars in ((1, light), (2, "━┃┏┓┗┛┣┫┳┻╋"), (3, "═║╔╗╚╝╠╣╦╩╬")):
        for char, shape in zip(chars, shapes, strict=True):
            _BOX[char] = tuple(weight * s for s in shape)
    # Mixed double/single tees used by theme frames and rails.
    _BOX.update(
        {
            "╞": (1, 3, 1, 0),
            "╡": (1, 0, 1, 3),
            "╟": (3, 1, 3, 0),
            "╢": (3, 0, 3, 1),
            "╤": (0, 3, 1, 3),
            "╧": (1, 3, 0, 3),
            "╪": (1, 3, 1, 3),
            "╫": (3, 1, 3, 1),
            "╒": (0, 3, 1, 0),
            "╕": (0, 0, 1, 3),
            "╘": (1, 3, 0, 0),
            "╛": (1, 0, 0, 3),
            "╓": (0, 1, 3, 0),
            "╖": (0, 0, 3, 1),
            "╙": (3, 1, 0, 0),
            "╜": (3, 0, 0, 1),
            "╴": (0, 0, 0, 1),
            "╵": (1, 0, 0, 0),
            "╶": (0, 1, 0, 0),
            "╷": (0, 0, 1, 0),
            "╸": (0, 0, 0, 2),
            "╹": (2, 0, 0, 0),
            "╺": (0, 2, 0, 0),
            "╻": (0, 0, 2, 0),
        }
    )


_box_table()


def _box_mask(char: str, w: int, h: int) -> np.ndarray | None:
    """Draw light, heavy and double box lines edge to edge so frames join."""
    shape = _BOX.get(char)
    dashed = {"┄": (1, 3), "┅": (2, 3), "┈": (1, 4), "┉": (2, 4), "╌": (1, 2), "╍": (2, 2)}
    vdashed = {"┆": (1, 3), "┇": (2, 3), "┊": (1, 4), "┋": (2, 4), "╎": (1, 2), "╏": (2, 2)}
    mask = np.zeros((h, w), dtype=np.float32)
    thin = max(1, round(h / 16))
    thick = max(2, round(h / 8))
    cy, cx = h // 2, w // 2
    if char in dashed or char in vdashed:
        weight, count = dashed.get(char) or vdashed[char]
        size = thin if weight == 1 else thick
        span = w if char in dashed else h
        for k in range(count):
            a = int(k * span / count)
            b = int(a + span / count * 0.6)
            if char in dashed:
                mask[cy - size // 2 : cy - size // 2 + size, a:b] = 1
            else:
                mask[a:b, cx - size // 2 : cx - size // 2 + size] = 1
        return mask
    if shape is None:
        return None

    def bar(vertical: bool, lo: int, hi: int, weight: int) -> None:
        if weight == 3:
            gap = max(1, thin)
            for offset in (-gap - thin, gap):
                if vertical:
                    mask[lo:hi, cx + offset : cx + offset + thin] = 1
                else:
                    mask[cy + offset : cy + offset + thin, lo:hi] = 1
            return
        size = thin if weight == 1 else thick
        if vertical:
            mask[lo:hi, cx - size // 2 : cx - size // 2 + size] = 1
        else:
            mask[cy - size // 2 : cy - size // 2 + size, lo:hi] = 1

    up, right, down, left = shape
    reach = thin + max(1, thin) + 1  # let double lines meet at corners
    if up:
        bar(True, 0, cy + (reach if (left or right) else 0) + 1, up)
    if down:
        bar(True, cy - (reach if (left or right) else 0), h, down)
    if left:
        bar(False, 0, cx + (reach if (up or down) else 0) + 1, left)
    if right:
        bar(False, cx - (reach if (up or down) else 0), w, right)
    return mask


@dataclass
class _Fonts:
    regular: list[ImageFont.FreeTypeFont]
    bold: list[ImageFont.FreeTypeFont]


class Rasterizer:
    """Turn a `Screen` into an RGB frame at a fixed cell size in pixels.

    Args:
        cell_w: Cell width in pixels.
        cell_h: Cell height in pixels.
        font_scale: Font size as a share of the cell height.
    """

    def __init__(self, cell_w: int, cell_h: int, *, font_scale: float = 0.8) -> None:
        self.cell_w, self.cell_h = cell_w, cell_h
        size = max(6, round(cell_h * font_scale))

        def load(names: tuple[str, ...]) -> list[ImageFont.FreeTypeFont]:
            fonts = []
            for name in names:
                path = find_font(name)
                if path is not None:
                    fonts.append(ImageFont.truetype(str(path), size))
            return fonts

        fallback = load(_FONT_FILES["fallback"])
        self._fonts = _Fonts(
            load(_FONT_FILES["regular"]) + fallback, load(_FONT_FILES["bold"]) + fallback
        )
        if not self._fonts.regular:
            raise RuntimeError("no monospace font found; install JetBrains Mono or DejaVu")
        self._baseline = round(cell_h * 0.78)
        self._index: dict[tuple[str, int], int] = {}
        self._masks: list[np.ndarray] = [np.zeros((cell_h, cell_w), dtype=np.float32)]
        self._index[(" ", 0)] = 0
        self._stack: np.ndarray | None = None
        self.missing: set[str] = set()

    def _missing_mask(self, font: ImageFont.FreeTypeFont) -> bytes:
        return bytes(font.getmask("\U0010fffd"))

    def _font_mask(self, char: str, bold: bool) -> np.ndarray:
        """Render a character from the first font that has it, centered in its cells."""
        base = char.lstrip(WIDE_RIGHT)
        wide = _width(base[0]) == 2 if base else False
        span = self.cell_w * (2 if wide else 1)
        fonts = self._fonts.bold if bold else self._fonts.regular
        chosen = fonts[-1]
        for font in fonts:
            if bytes(font.getmask(base[0])) != self._missing_mask(font):
                chosen = font
                break
        else:
            self.missing.add(base)
        canvas = Image.new("L", (span * 2, self.cell_h * 2), 0)
        draw = ImageDraw.Draw(canvas)
        left, _top, right, _bottom = draw.textbbox((0, 0), base, font=chosen, anchor="ls")
        ink = right - left
        # Center by advance, shrinking glyphs wider than their cells.
        if ink > span:
            scaled = chosen.font_variant(size=max(6, int(chosen.size * span / ink)))
            chosen = scaled
            left, _top, right, _bottom = draw.textbbox((0, 0), base, font=chosen, anchor="ls")
            ink = right - left
        x = (span - ink) / 2 - left + span / 2
        draw.text((x, self._baseline + self.cell_h // 2), base, font=chosen, fill=255, anchor="ls")
        crop = np.asarray(canvas, dtype=np.float32)[
            self.cell_h // 2 : self.cell_h // 2 + self.cell_h, span // 2 : span // 2 + span
        ]
        mask = crop / 255.0
        if wide:
            mask = mask[:, self.cell_w :] if char.startswith(WIDE_RIGHT) else mask[:, : self.cell_w]
        return mask

    def glyph(self, char: str, flags: int) -> int:
        """Return the cached mask index for a character and its attributes."""
        key = (char, flags & (BOLD | UNDERLINE))
        found = self._index.get(key)
        if found is not None:
            return found
        w, h = self.cell_w, self.cell_h
        base = char.lstrip(WIDE_RIGHT) or " "
        mask = None
        if not char.startswith(WIDE_RIGHT) and len(base) == 1:
            mask = _block_mask(base, w, h)
            if mask is None:
                mask = _box_mask(base, w, h)
        if mask is None:
            mask = (
                np.zeros((h, w), dtype=np.float32)
                if base.isspace()
                else self._font_mask(char, bool(flags & BOLD))
            )
        if flags & UNDERLINE:
            mask = mask.copy()
            line = min(h - 1, self._baseline + max(1, h // 12))
            mask[line : line + max(1, h // 16)] = 1
        self._index[key] = len(self._masks)
        self._masks.append(mask.astype(np.float32))
        self._stack = None
        return self._index[key]

    def render(self, screen: Screen) -> np.ndarray:
        """Rasterize the whole screen to an RGB uint8 image."""
        rows, cols = screen.rows, screen.cols
        flags = screen.flags
        index = np.empty((rows, cols), dtype=np.int32)
        glyph = self.glyph
        for y, row in enumerate(screen.chars):
            frow = flags[y]
            index[y] = [glyph(char, int(frow[x])) for x, char in enumerate(row)]
        if self._stack is None:
            self._stack = np.stack(self._masks)
        fg = screen.fg.astype(np.float32)
        bg = screen.bg.astype(np.float32)
        reverse = (flags & REVERSE) != 0
        if reverse.any():
            fg[reverse], bg[reverse] = bg[reverse].copy(), fg[reverse].copy()
        dim = (flags & DIM) != 0
        if dim.any():
            fg[dim] = fg[dim] * 0.6 + bg[dim] * 0.4
        coverage = self._stack[index]  # rows, cols, h, w
        image = bg[:, :, None, None, :] + coverage[..., None] * (
            fg[:, :, None, None, :] - bg[:, :, None, None, :]
        )
        return (
            np.clip(image + 0.5, 0, 255)
            .astype(np.uint8)
            .transpose(0, 2, 1, 3, 4)
            .reshape(rows * self.cell_h, cols * self.cell_w, 3)
        )
