"""Named looks for the album library and native player: palette plus chrome.

A theme is a `Palette` (the immutable role set every view already consumes) and a
`Chrome`: border glyphs, heading ornaments, and the timeline rail's glyphs and
coloring. Chrome is looked up by palette name, so every page that receives a
palette is themed without another argument. Palettes without registered chrome,
including Omarchy and the visual-player built-ins, keep `DEFAULT_CHROME`, which is
the original rounded frame and accent-gradient rail.

Theme colors were chosen for legibility, not only mood: foreground text reaches at
least 7:1 against the background, every other text role (muted, accent, status
colors) at least 4.5:1, and borders and the rail at least 3:1. `tests/test_themes.py`
keeps those floors. No-color output ignores colors but keeps each theme's glyphs,
and falls back to ASCII frames.
"""

from __future__ import annotations

import colorsys
from dataclasses import dataclass

from clangor_visualis_machina.colorutil import mix
from clangor_visualis_machina.palette import Palette, PaletteError


@dataclass(frozen=True, slots=True)
class Rail:
    """Glyphs and coloring for the playback timeline.

    Attributes:
        filled: Glyph for the played part.
        empty: Glyph for the unplayed part.
        head: Playhead glyph drawn at the current position; empty for the
            original half-cell head, which appears only past mid-cell.
        tick_filled: Section mark inside the played part.
        tick_empty: Section mark inside the unplayed part.
        caps: Two end-cap glyphs that frame the rail, or empty for none.
        colors: ``gradient`` (dim to bright), ``rainbow`` (hue sweep),
            ``stripes`` (two-color bands), or ``solid``.
    """

    filled: str = "━"
    empty: str = "─"
    head: str = ""
    tick_filled: str = "┻"
    tick_empty: str = "┴"
    caps: str = ""
    colors: str = "gradient"


@dataclass(frozen=True, slots=True)
class Chrome:
    """Glyph treatment shared by library pages and the player.

    Attributes:
        frame: Six border glyphs: top-left, top-right, bottom-left, bottom-right,
            horizontal, vertical.
        rail: Timeline treatment.
        ornament: Glyph that flanks page headings, or empty.
        theme_accent: Color the rail, kicker, and caption with the theme's own
            progress color instead of the album cover's accent.
        fill: Paint the theme background behind the player's splash, margins,
            and frames instead of leaving the terminal's own background.
    """

    frame: str = "╭╮╰╯─│"
    rail: Rail = Rail()
    ornament: str = ""
    theme_accent: bool = False
    fill: bool = False


ASCII_FRAME = "++++-|"
DEFAULT_CHROME = Chrome()


@dataclass(frozen=True, slots=True)
class Theme:
    """A selectable library look.

    Attributes:
        key: Stable lowercase identifier saved in preferences.
        palette: Color roles.
        chrome: Glyph treatment.
        blurb: One line describing the look, shown when it is chosen.
    """

    key: str
    palette: Palette
    chrome: Chrome
    blurb: str


def _palette(name: str, mood: str, dark: bool, **roles: str) -> Palette:
    """Build a palette, deriving the stage and panel shades from the background."""
    background = roles["background"]
    ink = roles["foreground"]
    return Palette(
        name=name,
        mood=mood,
        dark=dark,
        background=background,
        stage=roles.get("stage", mix(background, "#000000" if dark else "#ffffff", 0.35)),
        panel=roles.get("panel", mix(background, ink, 0.06)),
        foreground=ink,
        muted=roles["muted"],
        accent=roles["accent"],
        accent2=roles["accent2"],
        success=roles["success"],
        warning=roles["warning"],
        error=roles["error"],
        meter=roles.get("meter", roles["success"]),
        progress=roles["progress"],
        selection=roles["selection"],
        border=roles["border"],
    )


# Barbie pink, the dollhouse signature. It is 4.0:1 on the dollhouse paper, so it
# carries borders, the rail, and ornaments (3:1 floor), while heading text uses
# the deeper `_BARBIE_INK` to reach 4.5:1.
BARBIE_PINK = "#e0218a"
_BARBIE_INK = "#c4157a"

THEMES: tuple[Theme, ...] = (
    Theme(
        "steampunk",
        _palette(
            "steampunk",
            "brass · gaslight",
            True,
            background="#1a120b",
            foreground="#f3e2c3",
            muted="#b8a07c",
            accent="#e8b04f",
            accent2="#d0814a",
            success="#7fcdb0",
            warning="#f0c75e",
            error="#f28a6a",
            progress="#e8b04f",
            selection="#4f3419",
            border="#9a7744",
        ),
        Chrome(
            frame="╔╗╚╝═║",
            rail=Rail("═", "─", "⚙", "╪", "┼", "╞╡", "gradient"),
            ornament="⚙",
            theme_accent=True,
            fill=True,
        ),
        "Brass, copper, and gaslight; riveted double frames and a gear on the timeline.",
    ),
    Theme(
        "psychedelic",
        _palette(
            "psychedelic",
            "blacklight · bloom",
            True,
            background="#14002a",
            foreground="#fff3ff",
            muted="#c9aef0",
            accent="#ff5fdc",
            accent2="#3dfcff",
            success="#a6ff5c",
            warning="#ffe24a",
            error="#ff7a7a",
            progress="#ff5fdc",
            selection="#4d1784",
            border="#b07bff",
        ),
        Chrome(
            frame="╭╮╰╯─│",
            rail=Rail("━", "╌", "◉", "┻", "┴", "", "rainbow"),
            ornament="✺",
            theme_accent=True,
            fill=True,
        ),
        "Blacklight violet with a rainbow timeline.",
    ),
    Theme(
        "botanical",
        _palette(
            "botanical",
            "fern · petal",
            True,
            background="#0f1a12",
            foreground="#e8f2df",
            muted="#a3ba96",
            accent="#94d870",
            accent2="#f2a7c3",
            success="#94d870",
            warning="#f1cf6b",
            error="#f39484",
            progress="#94d870",
            selection="#2b4c2d",
            border="#628f5a",
        ),
        Chrome(
            frame="╭╮╰╯─│",
            rail=Rail("━", "┄", "❀", "┸", "┴", "", "gradient"),
            ornament="❦",
            theme_accent=True,
            fill=True,
        ),
        "Forest-floor greens with a blossom playhead.",
    ),
    Theme(
        "plain",
        _palette(
            "plain terminal",
            "no frills",
            True,
            background="#000000",
            stage="#000000",
            panel="#0a0a0a",
            foreground="#e5e5e5",
            muted="#a8a8a8",
            accent="#ffffff",
            accent2="#c0c0c0",
            success="#87d787",
            warning="#ffd75f",
            error="#ff8787",
            progress="#e5e5e5",
            selection="#444444",
            border="#808080",
        ),
        Chrome(
            frame=ASCII_FRAME,
            rail=Rail("=", "-", ">", "+", "|", "[]", "solid"),
            ornament="",
            theme_accent=True,
            fill=True,
        ),
        "Black and white with plain ASCII lines, for any terminal or screen reader.",
    ),
    Theme(
        "gaudy",
        _palette(
            "gaudy",
            "gold leaf · velvet",
            True,
            background="#1b0624",
            foreground="#fff4d6",
            muted="#dcb8e4",
            accent="#ffcc33",
            accent2="#ff4d9a",
            success="#3dff9a",
            warning="#ffd700",
            error="#ff5c7a",
            progress="#ffcc33",
            selection="#6b1a7a",
            border="#ffcc33",
        ),
        Chrome(
            frame="┏┓┗┛━┃",
            rail=Rail("▰", "▱", "★", "▮", "┃", "", "stripes"),
            ornament="★",
            theme_accent=True,
            fill=True,
        ),
        "Gold leaf on royal velvet, heavy frames, and a striped timeline.",
    ),
    Theme(
        "dollhouse",
        _palette(
            "dollhouse",
            "barbie pink · tulle",
            False,
            background="#fff0f7",
            stage="#ffe3f1",
            panel="#fff7fb",
            foreground="#4a0a2e",
            muted="#8c3a68",
            accent=_BARBIE_INK,
            accent2=BARBIE_PINK,
            success="#2f7d4f",
            warning="#9a5a00",
            error="#b3122e",
            progress=BARBIE_PINK,
            selection="#ffc2e0",
            border=BARBIE_PINK,
        ),
        Chrome(
            frame="╭╮╰╯─│",
            rail=Rail("━", "┄", "♥", "┻", "┴", "", "gradient"),
            ornament="♥",
            theme_accent=True,
            fill=True,
        ),
        "Barbie pink on tulle, with a heart for a playhead.",
    ),
)

_CHROME_BY_NAME = {theme.palette.name: theme.chrome for theme in THEMES}


def chrome_for(palette: Palette) -> Chrome:
    """Return the chrome registered for `palette`, or `DEFAULT_CHROME`.

    Args:
        palette: Any palette; matched by name.

    Returns:
        The theme's chrome, or the original look for unregistered palettes.
    """
    return _CHROME_BY_NAME.get(palette.name, DEFAULT_CHROME)


def frame_glyphs(palette: Palette, color_mode: str) -> str:
    """Return six border glyphs for `palette`, ASCII when color is off.

    No-color output targets the most limited terminals, so it always uses ASCII.
    """
    return ASCII_FRAME if color_mode == "none" else chrome_for(palette).frame


def theme_key(name: str) -> str:
    """Normalize a typed theme name: ``Plain-Terminal`` becomes ``plain terminal``."""
    return " ".join(name.replace("-", " ").replace("_", " ").casefold().split())


def find_theme(name: str) -> Theme | None:
    """Resolve a theme by key or display name, ignoring case, hyphens, and spaces.

    Args:
        name: For example ``steampunk``, ``plain``, or ``plain-terminal``.

    Returns:
        The theme, or None when no theme matches.
    """
    wanted = theme_key(name)
    for theme in THEMES:
        if wanted in {theme.key, theme_key(theme.palette.name)}:
            return theme
    return None


def theme_palette(name: str) -> Palette:
    """Return the palette for a named theme.

    Raises:
        PaletteError: No theme has that name.
    """
    theme = find_theme(name)
    if theme is None:
        names = ", ".join(item.key for item in THEMES)
        raise PaletteError(f"unknown theme {name!r}; themes: {names}")
    return theme.palette


def theme_cycle(launch: Palette) -> tuple[Palette, ...]:
    """Return the order `T` steps through: the launch palette, then every theme.

    The launch palette (Omarchy, a built-in, or a saved theme) comes first so a
    full cycle returns to it. A theme is not listed twice.
    """
    return (launch, *(theme.palette for theme in THEMES if theme.palette.name != launch.name))


def next_theme(current: Palette, cycle: tuple[Palette, ...]) -> Palette:
    """Return the palette after `current` in `cycle`, wrapping at the end."""
    names = [palette.name for palette in cycle]
    index = names.index(current.name) if current.name in names else -1
    return cycle[(index + 1) % len(cycle)]


def describe(palette: Palette) -> str:
    """Return the status note shown after a theme change."""
    theme = find_theme(palette.name)
    blurb = f" · {theme.blurb}" if theme else ""
    return f"Theme: {palette.name}{blurb}  (T for next)"


def rail_colors(
    rail: Rail, filled: int, accent: str, palette: Palette, steps: int = 8
) -> list[str]:
    """Return one color per played cell for `rail.colors`.

    Colors change in at most `steps` bands (or per cell for stripes) so that
    `render_ansi` emits few color changes per frame. The gradient matches the
    original rail: it starts dim and reaches `accent` at the playhead, so the
    played/unplayed boundary always shows at full contrast.

    Args:
        rail: Rail treatment.
        filled: Number of played cells.
        accent: Legible rail color.
        palette: Active palette.
        steps: Gradient bands.

    Returns:
        `filled` hex colors.
    """
    if filled <= 0:
        return []
    if rail.colors == "solid":
        return [accent] * filled
    if rail.colors == "stripes":
        other = palette.accent2
        return [accent if (col // 2) % 2 == 0 else other for col in range(filled)]
    if rail.colors == "rainbow":
        bands = []
        for col in range(filled):
            band = (col * steps) // max(1, filled)
            hue = band / steps * 0.85
            red, green, blue = colorsys.hsv_to_rgb(hue, 0.62, 1.0)
            color = f"#{round(red * 255):02x}{round(green * 255):02x}{round(blue * 255):02x}"
            bands.append(color)
        return bands
    dim = mix(palette.background, accent, 0.35)
    ramp = [mix(dim, accent, step / steps) for step in range(1, steps + 1)]
    return [ramp[(col * steps) // max(1, filled)] for col in range(filled)]


__all__ = [
    "ASCII_FRAME",
    "BARBIE_PINK",
    "DEFAULT_CHROME",
    "THEMES",
    "Chrome",
    "Rail",
    "Theme",
    "chrome_for",
    "describe",
    "find_theme",
    "frame_glyphs",
    "next_theme",
    "rail_colors",
    "theme_cycle",
    "theme_key",
    "theme_palette",
]
