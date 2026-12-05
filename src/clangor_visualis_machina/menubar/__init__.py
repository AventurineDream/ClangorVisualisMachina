"""Packaged menubar shortcut and 2-color trumpet mushroom icon helpers.

The menubar icon is a simple 2-color trumpet mushroom: a golden chanterelle
cap and stem (``#e8a838``) with a deep umber funnel hollow and decurrent gill
ridges (``#3b2314``). The SVG master and 18/36/54 px PNGs are packaged both in
this subpackage and under ``assets/icons/piano-camera-icons-final/menubar/``.
On Linux, installing the app icon or menubar shortcut writes the hicolor
``clangor-visualis-machina-menubar`` icons and the
``clangor-visualis-machina-menubar.desktop`` shortcut launcher.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import subprocess
import sys
from importlib.resources import files
from pathlib import Path

from clangor_visualis_machina.paint import Cell
from clangor_visualis_machina.palette import Palette

TRUMPET_MUSHROOM_PRIMARY = "#e8a838"
TRUMPET_MUSHROOM_SECONDARY = "#3b2314"
TRUMPET_MUSHROOM_COLORS: tuple[str, str] = (
    TRUMPET_MUSHROOM_PRIMARY,
    TRUMPET_MUSHROOM_SECONDARY,
)

MENUBAR_ICON_NAME = "clangor-visualis-machina-menubar"
MENUBAR_DESKTOP_FILENAME = "clangor-visualis-machina-menubar.desktop"
MENUBAR_SIZES: tuple[int, ...] = (18, 36, 54)

# Compact 3-row terminal art of the 2-color trumpet mushroom:
# `C` = primary cap/stem color, `G` = secondary hollow/gill color, ` ` = background.
_TERMINAL_MUSHROOM_MASK: tuple[str, ...] = (
    "▄█▀▀▀█▄",
    " ▀▓█▓▀ ",
    "  ▄█▄  ",
)


def menubar_package_dir() -> Path:
    """Return the packaged directory holding the menubar SVG and PNGs."""
    return Path(__file__).resolve().parent


def menubar_asset_bytes(filename: str = "MenuBarIconTemplate.png") -> bytes:
    """Read one packaged menubar icon asset by filename.

    Args:
        filename: Asset basename inside the menubar package directory.

    Returns:
        Raw bytes of the SVG or PNG asset.
    """
    return files("clangor_visualis_machina.menubar").joinpath(filename).read_bytes()


def menubar_svg() -> str:
    """Return the 2-color trumpet mushroom SVG master text."""
    return menubar_asset_bytes("MenuBarIconTemplate.svg").decode("utf-8")


def _data_home(env: dict[str, str] | None) -> Path:
    """Resolve the XDG data home directory."""
    variables = os.environ if env is None else env
    return Path(variables.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))


def menubar_desktop_path(
    *, env: dict[str, str] | None = None, data_home: Path | None = None
) -> Path:
    """Return the desktop entry path for the packaged menubar shortcut.

    Args:
        env: Optional environment mapping for XDG overrides.
        data_home: Optional XDG data home override, primarily for tests.
    """
    home = data_home if data_home is not None else _data_home(env)
    return home / "applications" / MENUBAR_DESKTOP_FILENAME


def _quote(value: str) -> str:
    """Quote a desktop-entry executable path when it contains spaces."""
    return f'"{value}"' if " " in value else value


def menubar_desktop_entry(executable: Path, *, command: str = "menubar tray") -> str:
    """Build the freedesktop ``.desktop`` contents for the menubar shortcut.

    Args:
        executable: Path to the CLI entry point.
        command: Subcommand to pass to the executable when launched.

    Returns:
        Complete UTF-8 desktop entry text.
    """
    quoted = _quote(str(executable))
    exec_line = f"{quoted} {command}".strip() if command else quoted
    return (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=ClangorVisualisMachina Menubar\n"
        "GenericName=Trumpet Mushroom Music Shortcut\n"
        "Comment=Menubar shortcut for the terminal album library and visual player\n"
        f"Exec={exec_line}\n"
        f"TryExec={quoted}\n"
        "Terminal=false\n"
        f"Icon={MENUBAR_ICON_NAME}\n"
        "Categories=AudioVideo;Player;\n"
    )


def trumpet_mushroom_cells(
    palette: Palette | None = None,
    *,
    color_mode: str = "truecolor",
    background: str | None = None,
) -> list[list[Cell]]:
    """Render the 2-color trumpet mushroom icon as a 3x7 terminal cell badge.

    In color modes the mushroom uses the two trumpet mushroom colors
    (golden cap/stem ``#e8a838`` and deep umber gills ``#3b2314``). In
    no-color mode it preserves the silhouette with monochrome ASCII/block
    characters.

    Args:
        palette: Optional active palette for the surrounding background color.
        color_mode: ``truecolor``, ``256``, or ``none``.
        background: Optional explicit background hex color override.

    Returns:
        Three rows of seven ``Cell`` objects.
    """
    bg = background if background is not None else (palette.background if palette else "")
    if color_mode == "none":
        mono_lines = (
            "/\\___/\\",
            " \\ | / ",
            "   |   ",
        )
        return [[Cell(ch, "", "") for ch in row] for row in mono_lines]
    primary = TRUMPET_MUSHROOM_PRIMARY
    secondary = TRUMPET_MUSHROOM_SECONDARY
    rows: list[list[Cell]] = []
    for line in _TERMINAL_MUSHROOM_MASK:
        row: list[Cell] = []
        for ch in line:
            if ch == "▓":
                row.append(Cell("▓", secondary, primary))
            elif ch == "▀" and line == _TERMINAL_MUSHROOM_MASK[0]:
                row.append(Cell("▀", secondary, primary))
            elif ch != " ":
                row.append(Cell(ch, primary, bg))
            else:
                row.append(Cell(" ", primary, bg))
        rows.append(row)
    return rows


def install_menubar_shortcut(
    *,
    env: dict[str, str] | None = None,
    data_home: Path | None = None,
    executable: Path | None = None,
    platform: str | None = None,
    refresh: bool = True,
    root: Path | None = None,
) -> Path:
    """Install the menubar shortcut and 2-color trumpet mushroom icon on Linux.

    Args:
        env: Optional environment mapping for XDG overrides.
        data_home: Optional XDG data home override.
        executable: Optional CLI executable override.
        platform: Optional platform override (defaults to ``sys.platform``).
        refresh: Refresh desktop and icon caches when their tools exist.
        root: Legacy installer argument; the shortcut uses its packaged assets.

    Returns:
        Path to the written ``clangor-visualis-machina-menubar.desktop`` file.
    """
    from clangor_visualis_machina.icons import IconError, _cvm_executable, _refresh_caches

    if not (sys.platform if platform is None else platform).startswith("linux"):
        raise IconError("the menubar shortcut installs on Linux")
    launcher = _cvm_executable(executable=executable)
    home = data_home if data_home is not None else _data_home(env)
    icons = home / "icons" / "hicolor"
    for size, suffix in zip(MENUBAR_SIZES, ("", "@2x", "@3x"), strict=True):
        target = icons / f"{size}x{size}" / "apps" / f"{MENUBAR_ICON_NAME}.png"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(menubar_asset_bytes(f"MenuBarIconTemplate{suffix}.png"))
    svg = icons / "scalable" / "apps" / f"{MENUBAR_ICON_NAME}.svg"
    svg.parent.mkdir(parents=True, exist_ok=True)
    svg.write_bytes(menubar_asset_bytes("MenuBarIconTemplate.svg"))
    shortcut = menubar_desktop_path(data_home=home)
    shortcut.parent.mkdir(parents=True, exist_ok=True)
    shortcut.write_text(menubar_desktop_entry(launcher), encoding="utf-8")
    if refresh:
        _refresh_caches(shortcut.parent, icons)
    return shortcut


def launch_menubar_shortcut(
    *,
    executable: Path | None = None,
    runner=subprocess.run,
) -> int:
    """Launch the player from the menubar shortcut.

    Args:
        executable: Optional CLI executable path override.
        runner: Callable compatible with ``subprocess.run`` for testing.

    Returns:
        Process exit code (0 on success).
    """
    from clangor_visualis_machina.icons import _cvm_executable

    launcher = _cvm_executable(executable=executable)
    completed = runner([str(launcher), "play"], check=False)
    return int(getattr(completed, "returncode", 0))


def _parser() -> argparse.ArgumentParser:
    """Build the ``cvm menubar`` command-line parser."""
    parser = argparse.ArgumentParser(
        prog="cvm menubar",
        description="Manage or launch the 2-color trumpet mushroom menubar shortcut.",
    )
    subparsers = parser.add_subparsers(dest="action")
    subparsers.add_parser("show", help="show the menubar shortcut and trumpet mushroom icon state")
    subparsers.add_parser("install", help="install the menubar shortcut and trumpet mushroom icon")
    subparsers.add_parser("tray", help="register a live StatusNotifier tray icon")
    subparsers.add_parser("status", help="verify registration with the desktop tray host")
    subparsers.add_parser("launch", help="launch the player from the menubar shortcut")
    return parser


def main(argv: list[str] | None = None) -> int:
    """Dispatch ``cvm menubar`` commands.

    Args:
        argv: Arguments after ``menubar`` (or full argv for ``aav-menubar``).

    Returns:
        Zero on success, 2 on error.
    """
    from clangor_visualis_machina.icons import IconError, installed_menubar

    from .tray import TrayError, run, status

    parsed = _parser().parse_args(argv)
    try:
        if parsed.action == "tray":
            asyncio.run(run())
            return 0
        if parsed.action == "status":
            print(asyncio.run(status()))
            return 0
        if parsed.action == "install":
            shortcut = install_menubar_shortcut()
            sizes = installed_menubar()
            print(
                "Installed 2-color trumpet mushroom menubar icon "
                f"({', '.join(str(s) for s in sizes)} px)."
            )
            print(f"Menubar shortcut: {shortcut}")
            return 0
        if parsed.action == "launch":
            return launch_menubar_shortcut()
        shortcut = menubar_desktop_path()
        sizes = installed_menubar()
        print(
            "Menubar icon: 2-color trumpet mushroom "
            f"({TRUMPET_MUSHROOM_PRIMARY}, {TRUMPET_MUSHROOM_SECONDARY})"
        )
        if sizes:
            print(f"Menu-bar template: installed ({', '.join(str(size) for size in sizes)} px)")
        else:
            print("Menu-bar template: none — run `cvm menubar install`")
        status = "present" if shortcut.is_file() else "missing"
        print(f"Menubar shortcut: {shortcut} ({status})")
        return 0
    except KeyboardInterrupt:
        return 130
    except (IconError, OSError, TrayError) as error:
        print(f"cvm: {error}", file=sys.stderr)
        return 2


__all__ = [
    "MENUBAR_DESKTOP_FILENAME",
    "MENUBAR_ICON_NAME",
    "MENUBAR_SIZES",
    "TRUMPET_MUSHROOM_COLORS",
    "TRUMPET_MUSHROOM_PRIMARY",
    "TRUMPET_MUSHROOM_SECONDARY",
    "install_menubar_shortcut",
    "launch_menubar_shortcut",
    "main",
    "menubar_asset_bytes",
    "menubar_desktop_entry",
    "menubar_desktop_path",
    "menubar_package_dir",
    "menubar_svg",
    "trumpet_mushroom_cells",
]
