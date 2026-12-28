"""Command-line interface for the album library, themes, visual play, and icon.

The ``cvm`` entry point opens the library by default.
`tracks` prints the public catalog without a TTY. Bare `cvm` or `cvm play`
opens the album library. `demo`, and `play` with `--show` or `--scene`, keep
the abstract visual player. `icons` lists, picks, and installs the piano-camera
app icon; `menubar` manages the piano-camera menubar shortcut. The
library never rewrites bundled album archives or Omarchy configuration.
"""

from __future__ import annotations

import argparse
import contextlib
import os
import sys
from pathlib import Path

from clangor_visualis_machina import VERSION_LABEL
from clangor_visualis_machina.icons import (
    IconError,
    desktop_path,
    install,
    installed_menubar,
    installed_variant,
    load_follow_theme,
    load_variant,
    menubar_files,
    pick_variant,
    resolve_variant,
    save_follow_theme,
    sync_followed_icon,
    variant_description,
    variant_names,
)
from clangor_visualis_machina.menubar import main as menubar_main
from clangor_visualis_machina.menubar import menubar_desktop_path
from clangor_visualis_machina.omarchy import load_omarchy
from clangor_visualis_machina.paint import FrameRequest, compose, render_ansi, render_plain
from clangor_visualis_machina.palette import Palette, PaletteError, builtin_palettes
from clangor_visualis_machina.session import Session
from clangor_visualis_machina.show import PROGRAMS, ShowError, demo_show, load_show
from clangor_visualis_machina.themes import THEMES, find_theme
from clangor_visualis_machina.transport import Playhead

DEFAULT_COMMAND = "cvm"


def color_mode(env: dict[str, str] | None = None, *, stdout_tty: bool | None = None) -> str:
    """Choose truecolor, xterm-256, or no-color output from terminal hints.

    256-color mode is used only when ``TERM`` contains ``256color``. ``xterm``
    and ``linux`` without that capability, and an empty ``TERM``, are no-color
    unless ``COLORTERM`` advertises truecolor.

    Args:
        env: Environment mapping; defaults to the live process environment.
        stdout_tty: Optional TTY status override for testing.

    Returns:
        One of ``truecolor``, ``256``, or ``none``.
    """
    variables = os.environ if env is None else env
    if "NO_COLOR" in variables or variables.get("TERM", "") == "dumb":
        return "none"
    is_tty = sys.stdout.isatty() if stdout_tty is None else stdout_tty
    if not is_tty:
        return "none"
    if variables.get("COLORTERM", "").casefold() in {"truecolor", "24bit"}:
        return "truecolor"
    term = variables.get("TERM", "")
    # An advertised 256-color capability is required. Any other non-empty TERM
    # used to fall through to 256 and tint xterm/linux previews.
    return "256" if "256color" in term else "none"


def _resolve_theme(name: str) -> tuple[Palette, str, object | None, str]:
    """Resolve a built-in palette, a library theme, or a live Omarchy request."""
    if name.casefold() in {"omarchy", "sync", "system"}:
        try:
            resolved = load_omarchy()
            return resolved.palette, "omarchy", resolved, "ok"
        except PaletteError as error:
            return builtin_palettes()[0], "tungsten", None, str(error)
    for palette in builtin_palettes():
        if palette.name == name.casefold():
            return palette, palette.name, None, ""
    theme = find_theme(name)
    if theme is not None:
        return theme.palette, theme.key, None, ""
    available = ", ".join(
        [*(palette.name for palette in builtin_palettes()), *(item.key for item in THEMES)]
    )
    raise PaletteError(f"unknown theme {name!r}; built-ins: {available}, omarchy")


def _theme_name(args: argparse.Namespace) -> str:
    """Return the requested theme: `--theme`, then `AAV_THEME`, then omarchy."""
    return args.theme or os.environ.get("AAV_THEME") or "omarchy"


def _theme_explicit(args: argparse.Namespace) -> bool:
    """Report whether the listener named a theme for this launch."""
    return bool(args.theme or os.environ.get("AAV_THEME"))


def _make_parser() -> argparse.ArgumentParser:
    """Build the CLI parser with shared options and focused subcommands."""
    parser = argparse.ArgumentParser(
        prog=DEFAULT_COMMAND,
        description=(
            "ClangorVisualisMachina. Play a bundled album in the terminal "
            "or play abstract visual programs."
        ),
        epilog=(
            "Run `cvm shell-init` to opt into `watch music`. "
            "Library: j/k bands, h/l albums, tab album details, enter play, "
            "a/r install/uninstall, b band page, v album page, i available, "
            "p/c playlists, / search, 1-5/* rate, x shuffle, s sort, ? help, "
            "t theme, q quit. Album: l faster (1x/2x/4x), j rewind (1x/2x/4x), "
            "k/space pause, ,/. skip 10 s, arrows movement, f full, m motion, g glyphs, "
            "t theme, tab play along, o score view, q back. Play-along: a s d f j k l ; naturals, "
            "w e i o p sharps, 1-5 instrument, ? every key, tab leave. Visual: space "
            "play/pause, arrows seek, t themes, m motion, ? help, q quit. Scores: `cvm score` "
            "lists, views, exports and imports score maps (MusicXML). Icons: `cvm icons` "
            "lists the piano-camera variants; `pick` saves and installs one, `install` "
            "applies the saved choice, "
            "`follow` follows the live Omarchy theme, `show` reports it."
        ),
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION_LABEL}")
    parser.add_argument(
        "command",
        nargs="?",
        choices=(
            "play",
            "demo",
            "tracks",
            "themes",
            "preview",
            "gallery",
            "icons",
            "menubar",
            "shell-init",
            "render",
            "mix",
            "audition",
            "handoff",
            "jam",
            "room",
            "preset",
            "commission",
        ),
        default="play",
        help="cvm opens the album library unless --show or --scene is set",
    )
    parser.add_argument(
        "--theme",
        default=None,
        help=(
            "theme name (steampunk, psychedelic, botanical, plain, gaudy, dollhouse, "
            "or a built-in), or omarchy for live sync; default: AAV_THEME, else the "
            "theme last chosen with T, else omarchy"
        ),
    )
    parser.add_argument(
        "--show",
        type=Path,
        help="TOML show for the visual player; with play, skips the album library",
    )
    parser.add_argument(
        "--scene",
        choices=sorted(PROGRAMS),
        help="force one abstract visual program; with play, skips the album library",
    )
    parser.add_argument("--at", type=float, default=0.0, help="preview position in seconds")
    parser.add_argument("--width", type=int, default=80, help="preview columns")
    parser.add_argument("--height", type=int, default=24, help="preview rows")
    parser.add_argument(
        "--motion", choices=("full", "reduced", "still"), default="full", help="visual motion level"
    )
    parser.add_argument(
        "--no-color", action="store_true", help="use monochrome glyphs without ANSI colors"
    )
    parser.add_argument(
        "--glyphs",
        choices=("auto", "octant", "sextant", "quadrant", "half", "braille", "ascii"),
        default="auto",
        help="album mosaic tier; auto honors AAV_GLYPHS, then terminal capabilities",
    )
    return parser


def _load_requested_show(path: Path | None):
    """Choose the demo reel or parse the user's explicitly selected show."""
    return load_show(path) if path else demo_show()


def _request(session: Session, width: int, height: int, *, mode: str = "play") -> FrameRequest:
    """Build a paint request and commit one visual-time step.

    Preview sessions are paused, so the step is zero and `--at` stays put.
    Reduced motion continues from that time instead of rescaling it.
    Still motion keeps the program selected at the held picture.
    """
    position = session.playhead.position
    index, program = session.visual_program()
    return FrameRequest(
        show=session.show,
        palette=session.palette,
        themes=session.themes,
        width=width,
        height=height,
        position_s=position,
        playing=session.playhead.playing,
        rate=session.playhead.rate,
        program=session.show.programs[index] if session.mode == "play" else program,
        program_index=index,
        theme_index=session.gallery_index,
        mode=mode,
        motion=session.motion,
        field_time_s=session.advance_visual_time(),
        color_mode=session.color_mode,
        sync_note=session.omarchy_note,
    )


def _session(args: argparse.Namespace, show) -> Session:
    """Construct an initial session without persisting any user setting."""
    palette, theme_id, omarchy, note = _resolve_theme(_theme_name(args))
    mode = "none" if args.no_color else color_mode()
    if args.no_color:
        mode = "none"
    playhead = Playhead(show.duration, position_s=args.at % show.duration, playing=False)
    if args.command in {"play", "demo"}:
        playhead.toggle()
    if args.scene:
        show = type(show)(show.title, show.detail, show.duration, show.tempo, (args.scene,))
    themes = builtin_palettes()
    return Session(
        show,
        playhead,
        palette,
        theme_id,
        themes,
        mode,
        args.motion,
        field_time_s=playhead.position,
        motion_anchor_s=playhead.position,
        omarchy=omarchy,
        omarchy_note="ok" if omarchy else ("unavailable" if note else ""),
    )


def _themes(session: Session) -> int:
    """List available palettes and report whether Omarchy sync is available."""
    print("AAV THEMES   /   select with t or Shift-T while playing\n")
    for index, palette in enumerate(builtin_palettes(), start=1):
        default = "  ← default" if palette.name == session.palette.name else ""
        print(f" {index:>2}  {palette.name.upper():<12} {palette.mood}{default}")
    try:
        current = load_omarchy()
        print(f"  O  omarchy     live · {current.slug} ({current.palette.name})")
    except PaletteError as error:
        print(f"  O  omarchy     unavailable ({error})")
    print("\nLIBRARY THEMES   /   press T in the album library or while an album plays\n")
    for theme in THEMES:
        print(f"  ·  {theme.key.upper():<12} {theme.blurb}")
    return 0


def _preview(session: Session, args: argparse.Namespace, *, gallery: bool = False) -> int:
    """Print one composed frame or the complete theme gallery."""
    if args.width < 1 or args.height < 1:
        print("cvm: width and height must be positive", file=sys.stderr)
        return 2
    if gallery:
        rows: list[list] = []
        # Contact sheet of stages. In-player Shift-T is the scrolling atlas.
        for index, palette in enumerate(builtin_palettes()):
            session.palette = palette
            session.gallery_index = index
            request = _request(session, args.width, max(12, args.height), mode="play")
            rows.extend(compose(request))
        print(
            render_plain(rows)
            if session.color_mode == "none"
            else render_ansi(rows, session.color_mode)
        )
        return 0
    request = _request(session, args.width, args.height)
    rows = compose(request)
    print(
        render_plain(rows)
        if session.color_mode == "none"
        else render_ansi(rows, session.color_mode)
    )
    return 0


def _uses_album_library(args: argparse.Namespace) -> bool:
    """Return whether this invocation opens the album library.

    Bare `cvm` and `cvm play` open the library. `--show` and `--scene`
    stay on the visual player so an existing show file keeps its contract.
    """
    return args.command == "play" and args.show is None and args.scene is None


def _sync_followed_icon() -> None:
    """Best-effort: if icon follow is on, install the live theme's variant.

    Failures (no Omarchy theme, an install error) never break play; the
    next launch or theme change retries.
    """
    with contextlib.suppress(IconError, OSError, PaletteError):
        sync_followed_icon()


def _open_library(args: argparse.Namespace) -> int:
    """Resolve the palette and run the interactive album library.

    Args:
        args: Parsed CLI arguments. Theme, no-color, motion, and glyph tier
            apply to the library and its native album playback.

    Returns:
        Zero after the library restores the terminal.

    Raises:
        PaletteError: The requested theme name is unknown.
        RuntimeError: Standard input or output is not a TTY.
    """
    _sync_followed_icon()
    palette, _theme_id, _omarchy, _note = _resolve_theme(_theme_name(args))
    mode = "none" if args.no_color else color_mode()
    from clangor_visualis_machina.library import run_library

    kwargs = {"theme_label": palette.name, "motion": args.motion, "glyphs": args.glyphs}
    if _theme_explicit(args):
        kwargs["prefer_saved_theme"] = False
    return run_library(palette, mode, **kwargs)


def _tracks() -> int:
    """Print the sorted public catalog without a TTY or a browser launch."""
    from clangor_visualis_machina.catalog import (
        catalog_entries,
        format_catalog,
        sort_entries,
    )
    from clangor_visualis_machina.releases import load_catalog

    albums = [release.album for release in load_catalog().values()]
    print(format_catalog(sort_entries(albums) or catalog_entries()))
    return 0


def _icons_parser() -> argparse.ArgumentParser:
    """Build the `cvm icons` parser with list, pick, install, follow, and show."""
    parser = argparse.ArgumentParser(
        prog="cvm icons",
        description="List, choose, and install the piano-camera app icon.",
    )
    subparsers = parser.add_subparsers(dest="action")
    subparsers.add_parser("list", help="list the icon variants")
    pick = subparsers.add_parser("pick", help="save and install one variant")
    pick.add_argument("variant", help="variant name, or default")
    subparsers.add_parser("install", help="install the saved variant (or the default)")
    subparsers.add_parser(
        "follow",
        help="follow the live Omarchy theme for the icon",
    )
    subparsers.add_parser("show", help="show the saved variant and install state")
    return parser


def _icons_list() -> int:
    """Print the icon variants, marking the saved choice and the followed one."""
    saved = load_variant()
    followed = None
    if load_follow_theme():
        try:
            theme = load_omarchy()
            followed = resolve_variant(theme.palette, theme.slug)
        except PaletteError:
            followed = None
    print("AAV ICONS   /   pick with `cvm icons pick <variant>`\n")
    for index, name in enumerate(variant_names(), start=1):
        marker = "  ← saved" if name == saved else ""
        if name == followed:
            marker += "  ← followed (live theme)"
        print(f" {index:>2}  {name:<14} {variant_description(name)}{marker}")
    if menubar_files():
        print("Menu bar: menubar/PianoCameraMenubar.png (piano-camera, default variant)")
    return 0


def _icons_pick(variant: str) -> int:
    """Save an icon variant and install it, reporting what was written."""
    result = pick_variant(variant)
    print(f"Icon set to {variant}.")
    print("Theme follow is off; a manual pick wins over the live theme.")
    print(f"Installed {len(result.icon_paths)} icon sizes and {result.desktop_path}.")
    if result.svg_path is not None:
        print(f"Scalable SVG: {result.svg_path}")
    if result.menubar_paths:
        print(f"Menubar icon: {len(result.menubar_paths)} sizes installed.")
    if not result.refreshed:
        print("Restart your launcher to pick up the new icon.")
    return 0


def _icons_install() -> int:
    """Install the saved icon variant, or the default when none is saved."""
    result = install()
    print(f"Installed the {result.variant} icon: {len(result.icon_paths)} sizes.")
    if result.svg_path is not None:
        print(f"Scalable SVG: {result.svg_path}")
    if result.menubar_paths:
        print(f"Menubar icon: {len(result.menubar_paths)} sizes installed.")
    print(f"Launcher: {result.desktop_path}")
    if not result.refreshed:
        print("Restart your launcher to pick up the new icon.")
    return 0


def _icons_follow() -> int:
    """Turn on theme follow and install the live theme's variant."""
    save_follow_theme(True)
    try:
        theme = load_omarchy()
    except PaletteError:
        print("Icon follow is on. No Omarchy theme is available right now;")
        print("the icon will follow the live theme once one is available.")
        return 0
    resolved = resolve_variant(theme.palette, theme.slug)
    was_installed = installed_variant()
    sync_followed_icon(theme=theme)
    change = "installed" if was_installed != resolved else "already installed"
    print(f"Icon follow is on: {resolved} matches the live Omarchy theme ({theme.slug}).")
    print(f"The {resolved} icon is {change}.")
    return 0


def _icons_show() -> int:
    """Print the saved icon variant and whether it is installed."""
    saved = load_variant()
    installed = installed_variant()
    launcher = desktop_path()
    print(f"Saved icon: {saved}")
    follow = load_follow_theme()
    print(f"Follow theme: {'on' if follow else 'off'}")
    if follow:
        try:
            theme = load_omarchy()
            resolved = resolve_variant(theme.palette, theme.slug)
            print(f"Followed variant: {resolved} (live theme: {theme.slug})")
        except PaletteError:
            print("Followed variant: unavailable (no Omarchy theme)")
    if installed is None:
        print("Installed icon: none — run `cvm icons install`")
    elif installed == saved:
        print(f"Installed icon: {saved}")
    else:
        print(f"Installed icon: {installed} (saved choice is {saved})")
    sizes = installed_menubar()
    if sizes:
        print(f"Menubar icon: installed ({', '.join(str(size) for size in sizes)} px)")
    else:
        print("Menubar icon: none — run `cvm icons install`")
    menubar_launcher = menubar_desktop_path()
    print(
        f"Menubar shortcut: {menubar_launcher} "
        f"({'present' if menubar_launcher.is_file() else 'missing'})"
    )
    print(f"Launcher: {launcher} ({'present' if launcher.is_file() else 'missing'})")
    return 0


def _icons_command(args: list[str]) -> int:
    """Dispatch `cvm icons` subcommands; return a process exit code.

    Args:
        args: Arguments after `icons`; an empty list lists the variants.

    Returns:
        Zero for success, 2 for an unknown variant or an unavailable install.
    """
    parsed = _icons_parser().parse_args(args)
    try:
        if parsed.action in (None, "list"):
            return _icons_list()
        if parsed.action == "pick":
            return _icons_pick(parsed.variant)
        if parsed.action == "install":
            return _icons_install()
        if parsed.action == "follow":
            return _icons_follow()
        return _icons_show()
    except (IconError, OSError) as error:
        print(f"cvm: {error}", file=sys.stderr)
        return 2


def main(argv: list[str] | None = None) -> int:
    """Dispatch `cvm` commands; return a process exit code.

    Args:
        argv: Optional argument sequence; defaults to the process command line.

    Returns:
        Zero for success, 2 for invalid input or unavailable interactive mode.
    """
    args_list = list(sys.argv[1:] if argv is None else argv)
    # Keep the paired invocation from the previous aav command form.
    if args_list[:2] == ["watch", "music"]:
        args_list = args_list[2:]
    if args_list and args_list[0] == "commission":
        from clangor_visualis_machina.commission import main as commission

        return commission(args_list[1:])
    if args_list and args_list[0] == "score":
        from clangor_visualis_machina.scores.cli import main as score

        return score(args_list[1:])
    if args_list and args_list[0] == "preset":
        from clangor_visualis_machina.studio.presets import command

        return command(args_list[1:])
    if args_list and args_list[0] == "room":
        from clangor_visualis_machina.room import command

        return command(args_list[1:])
    if args_list and args_list[0] == "jam":
        from clangor_visualis_machina.studio.jam import command

        return command(args_list[1:])
    if args_list and args_list[0] == "handoff":
        from clangor_visualis_machina.studio.handoff import command

        return command(args_list[1:])
    if args_list and args_list[0] == "audition":
        from clangor_visualis_machina.studio.audition import command

        return command(args_list[1:])
    if args_list and args_list[0] == "mix":
        from clangor_visualis_machina.studio.quickmix import command

        return command(args_list[1:])
    if args_list and args_list[0] == "render":
        from clangor_visualis_machina.studio.render import command

        return command(args_list[1:])
    if args_list and args_list[0] == "shell-init":
        from clangor_visualis_machina.shell import shell_init

        return shell_init(args_list[1:])
    if args_list and args_list[0] == "icons":
        return _icons_command(args_list[1:])
    if args_list and args_list[0] == "menubar":
        return menubar_main(args_list[1:])
    parser = _make_parser()
    args = parser.parse_args(args_list)
    if args.command == "commission":
        from clangor_visualis_machina.commission import main as commission

        forwarded: list[str] = []
        if args.theme:
            forwarded.extend(["--theme", args.theme])
        if args.no_color:
            forwarded.append("--no-color")
        return commission(forwarded)
    try:
        if args.command == "tracks":
            return _tracks()
        if _uses_album_library(args):
            return _open_library(args)
        show = _load_requested_show(args.show)
        session = _session(args, show)
        if args.command == "themes":
            return _themes(session)
        if args.command == "preview":
            return _preview(session, args)
        if args.command == "gallery":
            return _preview(session, args, gallery=True)
        _sync_followed_icon()
        from clangor_visualis_machina.tty import run_player

        return run_player(session)
    except (PaletteError, ShowError, OSError, RuntimeError, ValueError) as error:
        print(f"cvm: {error}", file=sys.stderr)
        return 2
