"""The score view: keys, focus and drawing, as a player overlay or a window of its own.

`ScoreView` holds no terminal and no audio. The native player owns one as an overlay (it
passes the playhead in, draws the view where the stage was, keeps its transport rows, and acts
on the `Outcome` a key returns: a seek, or closing back to the visualizer). `run_viewer` gives
the same view its own terminal, either alone or following a player's clock feed
(`scores.clock`) from another terminal window; a follower never controls playback.

Keys (shown with ``?``): 1-6 tabs, ``{`` ``}`` previous/next tab, ``[`` ``]`` previous/next bar,
Up/Down a system, PgUp/PgDn a page, Home/End first/last bar, Enter plays from the selected
bar, ``c`` follows the playhead, ``w`` written/sounding pitch, ``z`` zoom, ``-`` ``+`` part,
``M`` open in MuseScore, ``W`` open a score window that follows this player, ``o`` or Esc back.
In the Print tab ``s`` saves text and MusicXML, ``d`` makes a PDF with MuseScore and ``r``
(twice) sends the text to ``lp``. Every other key is the player's.
"""

from __future__ import annotations

import os
import select
import shlex
import shutil
import signal
import subprocess
import sys
import termios
import textwrap
import time
import tty as tty_mode
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from clangor_visualis_machina.paint import Cell, _put, _text_row, render_ansi
from clangor_visualis_machina.palette import Palette
from clangor_visualis_machina.scores import catalog as score_catalog
from clangor_visualis_machina.scores import clock as player_clock
from clangor_visualis_machina.scores import musescore
from clangor_visualis_machina.scores.model import ScoreMap
from clangor_visualis_machina.scores.views import (
    RENDERERS,
    TABS,
    Glyphs,
    Line,
    ScoreIndex,
    ViewState,
    guitar_cell_width,
    print_text,
)

TOAST_S = 4.0
# Longer messages stay longer (reading time), up to this; they wrap onto FOOTER_MAX lines.
TOAST_MAX_S = 12.0
FOOTER_MAX = 3
# tmux panes narrower or shorter than these after a split are too small to read a score.
SPLIT_SIDE_COLS = 100
SPLIT_STACK_ROWS = 32
CONFIRM_S = 5.0
SYNC_BEGIN = b"\x1b[?2026h"
SYNC_END = b"\x1b[?2026l"
_TAB_KEYS = {str(n): name for n, (name, _) in enumerate(TABS, start=1)}
HELP = (
    ("1-6  { }", "choose tab / previous, next tab"),
    ("[ ]", "previous / next bar"),
    ("Up Down", "previous / next system"),
    ("PgUp PgDn", "page up / down"),
    ("Home End", "first / last bar"),
    ("Enter", "play from the selected bar"),
    ("c", "follow the playhead"),
    ("w", "written / sounding pitch"),
    ("z", "zoom the arrangement"),
    ("- +", "previous / next part"),
    ("M", "open in MuseScore"),
    ("W", "score window that follows this player"),
    ("s d r", "Print tab: save, PDF, printer"),
    ("o Esc", "back to the visualizer"),
    ("player keys", "Space k , . j l Left Right m t q keep working"),
)


@dataclass(frozen=True, slots=True)
class Outcome:
    """What a key did: ``pass`` (not ours), ``used``, ``seek`` (to `seconds`) or ``close``."""

    kind: str
    seconds: float | None = None


def export_dir(track_id: str) -> Path:
    """Folder for files the score view writes (under ``$XDG_DATA_HOME``)."""
    base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return base / "clangor-visualis-machina" / "scores" / track_id.replace("/", "-")


class Actions:
    """Side effects the view can ask for; tests replace them."""

    def __init__(self, *, folder: Callable[[str], Path] = export_dir) -> None:
        """Use `folder` to choose where files go."""
        self.folder = folder

    def _musicxml(self, score: ScoreMap, layout: str = "arrangement") -> Path:
        from clangor_visualis_machina.scores.musicxml import export_bytes

        target = self.folder(score.track.id)
        target.mkdir(parents=True, exist_ok=True)
        path = target / f"{score.track.slug or 'score'}-{layout}.musicxml"
        path.write_bytes(export_bytes(score, layout=layout))
        return path

    def save(self, score: ScoreMap) -> str:
        """Write print text and MusicXML (arrangement, lead sheet); return a message."""
        target = self.folder(score.track.id)
        target.mkdir(parents=True, exist_ok=True)
        text = target / f"{score.track.slug or 'score'}-print.txt"
        text.write_text(print_text(score), encoding="utf-8")
        self._musicxml(score, "arrangement")
        self._musicxml(score, "lead-sheet")
        return f"Saved print text and MusicXML to {target}"

    def pdf(self, score: ScoreMap) -> str:
        """Engrave a PDF with MuseScore when it is installed."""
        found = musescore.find()
        if found is None:
            return "PDF needs MuseScore (not found); s saves MusicXML to engrave elsewhere"
        source = self._musicxml(score, "arrangement")
        target = source.with_suffix(".pdf")
        try:
            musescore.convert(found, source, target)
        except musescore.MuseScoreError as error:
            return f"PDF failed: {error}"
        return f"PDF written: {target}"

    def printer(self, score: ScoreMap) -> str:
        """Send the print text to the default printer with ``lp``."""
        lp = shutil.which("lp")
        if lp is None:
            return "No lp command here; s saves the print text instead"
        target = self.folder(score.track.id)
        target.mkdir(parents=True, exist_ok=True)
        text = target / f"{score.track.slug or 'score'}-print.txt"
        text.write_text(print_text(score), encoding="utf-8")
        done = subprocess.run([lp, str(text)], capture_output=True, text=True, check=False)
        return (done.stdout or done.stderr).strip() or f"lp exited {done.returncode}"

    def musescore(self, score: ScoreMap) -> str:
        """Open the arrangement in MuseScore's own window, detached from this terminal."""
        found = musescore.find()
        path = self._musicxml(score)
        if found is None:
            return f"MuseScore not found; MusicXML saved to {path}"
        try:
            musescore.open_window(found, path)
        except musescore.MuseScoreError as error:
            return f"MuseScore cannot open here ({error}); MusicXML saved to {path}"
        return f"Opened in MuseScore {found.version}; playback continues here"

    def window(self, score: ScoreMap, feed: Path | None) -> str:
        """Open another terminal with a score view following `feed`."""
        command = [sys.executable, "-m", "clangor_visualis_machina.scores", "view"]
        # A window the player opens closes with it; a hand-started follower stays.
        command += (
            ["--follow", str(feed), "--close-with-player"] if feed is not None else [score.track.id]
        )
        quoted = " ".join(shlex.quote(part) for part in command)
        if os.environ.get("TMUX") and shutil.which("tmux"):
            opened = _tmux_window(quoted)
            if opened is not None:
                return opened
        terminal = _terminal_command()
        if terminal is not None and musescore.can_open_window()[0]:
            try:
                musescore.reap(
                    subprocess.Popen(
                        [*terminal, *command],
                        stdin=subprocess.DEVNULL,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        start_new_session=True,
                    )
                )
            except OSError as error:
                return f"Could not open a terminal ({error}); run: {quoted}"
            return "Score window opened; it follows this player"
        return f"No graphical terminal here; in another terminal run: {quoted}"


def _tmux(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["tmux", *args], capture_output=True, text=True, check=False)


def _tmux_window(command: str) -> str | None:
    """Open `command` in tmux where both views stay readable; focus stays with the player.

    A wide pane splits side by side, a tall one splits top and bottom, and a small one gets
    a new tmux window instead of two panes too narrow to read.
    """
    size = _tmux("display-message", "-p", "#{pane_width} #{pane_height}").stdout.split()
    cols, rows = (int(size[0]), int(size[1])) if len(size) == 2 else (0, 0)
    if cols >= SPLIT_SIDE_COLS:
        done = _tmux("split-window", "-h", "-d", command)
        where = "in a tmux pane beside this one"
    elif rows >= SPLIT_STACK_ROWS:
        done = _tmux("split-window", "-v", "-d", command)
        where = "in a tmux pane below this one"
    else:
        done = _tmux("new-window", "-d", "-P", "-F", "#{window_index}", "-n", "score", command)
        where = f"in tmux window {done.stdout.strip()} (playback continues here)"
    if done.returncode != 0:
        return None
    return f"Score window opened {where}; focus stays here"


def _terminal_command() -> list[str] | None:
    """Return a terminal emulator prefix that runs a command (``-e``), or None."""
    configured = os.environ.get("CVM_TERMINAL") or os.environ.get("TERMINAL")
    names = [configured] if configured else []
    names += ["x-terminal-emulator", "foot", "alacritty", "kitty", "wezterm", "xterm"]
    for name in names:
        if name and shutil.which(name.split()[0]):
            parts = shlex.split(name)
            return [*parts, "start", "--"] if parts[0] == "wezterm" else [*parts, "-e"]
    return None


_STYLE_ROLES = {
    "text": ("foreground", "background"),
    "muted": ("muted", "background"),
    "heading": ("accent2", "background"),
    "accent": ("accent", "background"),
    "rule": ("border", "background"),
    "badge": ("warning", "background"),
    "warn": ("error", "background"),
    "playhead": ("accent", "panel"),
    "focus": ("foreground", "selection"),
    "tab": ("muted", "panel"),
    "tab-focus": ("foreground", "selection"),
    "bar": ("foreground", "panel"),
}


def paint_line(line: Line, width: int, palette: Palette) -> list[Cell]:
    """Turn styled runs into exactly `width` cells (clipped, padded with background)."""
    row = _text_row("", width, palette.foreground, palette.background)
    column = 0
    for text, style in line:
        fg_role, bg_role = _STYLE_ROLES.get(style, _STYLE_ROLES["text"])
        _put(row, column, text, getattr(palette, fg_role), getattr(palette, bg_role))
        column += len(text)
        if column >= width:
            break
    return row


class ScoreView:
    """One track's score view: state, keys and drawing."""

    def __init__(
        self,
        score: ScoreMap,
        *,
        tab: str = "arrangement",
        ascii_only: bool = False,
        can_seek: bool = True,
        actions: Actions | None = None,
        feed: Callable[[], Path | None] | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        """Open on `tab`, following the playhead.

        Args:
            score: The track's score map.
            tab: Opening tab id (``arrangement``, ``lead-sheet``, ``parts``, ``guitar``,
                ``drums`` or ``print``).
            ascii_only: Use ASCII glyphs.
            can_seek: Whether Enter may ask the owner to seek (False in follower windows).
            actions: Side effects; defaults to `Actions`.
            feed: Returns the player's clock feed path for ``W`` (starting it if needed).
            clock: Monotonic time source.
        """
        if tab not in dict(TABS):
            raise ValueError(f"unknown score tab {tab!r}; choose from {', '.join(dict(TABS))}")
        self.score = score
        self.index = ScoreIndex(score)
        self.glyphs = Glyphs.ascii() if ascii_only else Glyphs()
        self.state = ViewState(tab=tab, bar=0)
        self.follow = True
        self.help = False
        self.can_seek = can_seek
        self.actions = actions or Actions()
        self.feed = feed
        self.clock = clock
        self.toast = ""
        self.toast_until = 0.0
        self.confirm_until = 0.0
        self.position: float | None = None
        self.playing = False
        self.status = ""
        self._step = 4
        self._page = 16
        self._print_pages: list[str] | None = None
        self._cache: tuple[tuple | None, bytes] = (None, b"")
        self._tools: tuple[str, str] | None = None
        fretted = [i for i, p in enumerate(score.parts) if p.kind == "fretted"]
        self.state.part = fretted[0] if fretted else 0

    # -------------------------------------------------------------------------------- state

    def set_position(self, seconds: float | None, *, playing: bool, status: str = "") -> None:
        """Move the playhead; while following, the selected bar follows it."""
        self.position = seconds
        self.playing = playing
        self.status = status
        if seconds is None:
            self.state.playhead_q = None
            return
        self.state.playhead_q = self.index.q_at(seconds)
        if self.follow:
            self.state.bar = self.index.index_at_q(self.state.playhead_q)

    def say(self, message: str) -> None:
        """Show a message in the view's footer, longer for longer messages."""
        hold = min(TOAST_MAX_S, TOAST_S + len(message) / 25)
        self.toast, self.toast_until = message, self.clock() + hold

    def _move(self, item: int) -> None:
        self.state.bar = max(0, min(len(self.index.measures) - 1, item))
        if self.follow:
            self.follow = False
            if self.position is not None:
                self.say("Follow off · c follows the playhead again")

    def _tab(self, name: str) -> None:
        self.state.tab = name
        self.help = False
        self.state.page = 0
        if name == "guitar":
            fretted = [i for i, p in enumerate(self.score.parts) if p.kind == "fretted"]
            if fretted:
                self.state.part = 0
        if name == "drums":
            self.state.part = 0

    # -------------------------------------------------------------------------------- keys

    def handle(self, key: object) -> Outcome:
        """Act on one key; returns ``pass`` for keys that belong to the player."""
        if not isinstance(key, str):
            return Outcome("pass")
        now = self.clock()
        if self.help and key not in ("q", "Q", "quit"):
            if key in ("?", "esc", "o", "O") or key in _TAB_KEYS:
                self.help = False
                if key in _TAB_KEYS:
                    self._tab(_TAB_KEYS[key])
                return Outcome("used")
            if key in ("enter", "[", "]", "up", "down", "pgup", "pgdn", "home", "end"):
                self.help = False
            else:
                return Outcome("pass")
        names = [name for name, _ in TABS]
        current = names.index(self.state.tab)
        measures = self.index.measures
        if key in _TAB_KEYS:
            self._tab(_TAB_KEYS[key])
        elif key in ("{", "}"):
            self._tab(names[(current + (1 if key == "}" else -1)) % len(names)])
        elif key in ("o", "O", "esc"):
            return Outcome("close")
        elif key == "?":
            self.help = True
        elif key in ("[", "]"):
            self._move(self.state.bar + (1 if key == "]" else -1))
        elif key in ("up", "down"):
            if self.state.tab == "print":
                self.state.page = max(0, self.state.page + (1 if key == "down" else -1))
            else:
                self._move(self.state.bar + (self._step if key == "down" else -self._step))
        elif key in ("pgup", "pgdn"):
            if self.state.tab == "print":
                self.state.page = max(0, self.state.page + (8 if key == "pgdn" else -8))
            else:
                self._move(self.state.bar + (self._page if key == "pgdn" else -self._page))
        elif key in ("home", "end"):
            self._move(0 if key == "home" else len(measures) - 1)
        elif key in ("c", "C"):
            self.follow = not self.follow
            if self.follow and self.state.playhead_q is not None:
                self.state.bar = self.index.index_at_q(self.state.playhead_q)
            self.say("Following the playhead" if self.follow else "Follow off")
        elif key == "w":
            self.state.pitch = "sounding" if self.state.pitch == "written" else "written"
            self.say(f"Showing {self.state.pitch} pitch")
        elif key in ("z", "Z"):
            self.state.zoom = 2 if self.state.zoom == 1 else 1
        elif key in ("-", "+", "="):
            count = {
                "guitar": len(self.index.parts_of("fretted")),
                "drums": len(self.index.parts_of("percussion")),
            }.get(self.state.tab, len(self.score.parts))
            self.state.part = (self.state.part + (-1 if key == "-" else 1)) % max(1, count)
        elif key == "enter":
            measure = measures[self.state.bar]
            if not self.can_seek:
                self.say("This window follows the player; seek from the player window")
                return Outcome("used")
            self.follow = True
            self.say(f"Playing from bar {measure.number}")
            return Outcome("seek", self.index.seconds_at(self.state.bar))
        elif key == "M":
            self.say(self.actions.musescore(self.score))
        elif key == "W":
            self.say(self.actions.window(self.score, self.feed() if self.feed else None))
        elif self.state.tab == "print" and key in ("s", "d", "r"):
            if key == "s":
                self.say(self.actions.save(self.score))
            elif key == "d":
                self.say(self.actions.pdf(self.score))
            elif now < self.confirm_until or shutil.which("lp") is None:
                # Without lp nothing would print, so there is nothing to confirm.
                self.confirm_until = 0.0
                self.say(self.actions.printer(self.score))
            else:
                self.confirm_until = now + CONFIRM_S
                self.say("Press r again within 5 s to send the print text to lp")
        else:
            return Outcome("pass")
        return Outcome("used")

    # -------------------------------------------------------------------------------- drawing

    def _tab_line(self, width: int) -> Line:
        full: Line = []
        for number, (name, label) in enumerate(TABS, start=1):
            focused = name == self.state.tab
            text = f"[{number} {label}]" if focused else f" {number} {label} "
            full.append((text, "tab-focus" if focused else "tab"))
        if sum(len(t) for t, _ in full) <= width:
            return full
        short: Line = []
        for number, (name, label) in enumerate(TABS, start=1):
            focused = name == self.state.tab
            short.append(
                (
                    f"[{number} {label}]" if focused else f" {number} ",
                    "tab-focus" if focused else "tab",
                )
            )
        if sum(len(t) for t, _ in short) <= width:
            return short
        label = dict(TABS)[self.state.tab]
        return [(f"[{names_index(self.state.tab)}/6 {label}]", "tab-focus")]

    def _title_line(self, width: int) -> Line:
        track = self.score.track
        right = ""
        if self.position is not None:
            measure = self.index.measures[self.index.index_at_q(self.state.playhead_q or 0)]
            mark = ">" if self.glyphs.bar == "|" else "▶"
            state = mark if self.playing else "||"
            minutes, seconds = divmod(int(self.position), 60)
            right = f"{state} {minutes}:{seconds:02d} bar {measure.number} {measure.section}"
        if self.status:
            right = f"{self.status} · {right}" if right else self.status
        left = f"{track.title} · {track.band}"
        space = max(0, width - len(right) - 1)
        if len(left) > space:
            left = left[: max(0, space - 1)] + "…" if space > 1 else ""
        return [(left.ljust(space), "heading"), (" " + right if right else "", "accent")]

    def _help_lines(self) -> list[Line]:
        lines: list[Line] = [[("Score view keys · ? or Esc closes", "heading")]]
        for keys, meaning in HELP:
            lines.append([(f" {keys:<12}", "accent"), (meaning, "text")])
        return lines

    def _print_lines(self, width: int, rows: int) -> list[Line]:
        if self._print_pages is None:
            self._print_pages = print_text(self.score, ascii_only=self.glyphs.bar == "|").split(
                "\f\n"
            )
        pages = self._print_pages
        if self._tools is None:
            found = musescore.find()
            self._tools = (
                f"MuseScore {found.version}" if found else "MuseScore not found",
                "lp available" if shutil.which("lp") else "lp not installed",
            )
        ms, lp = self._tools
        head: list[Line] = [
            [(f"Print · 80-column text, {len(pages)} pages · MusicXML for engraving", "heading")],
            [
                (" s ", "accent"),
                (f"save print text + MusicXML to {_home(export_dir(self.score.track.id))}", "text"),
            ],
            [(" d ", "accent"), (f"PDF via MuseScore ({ms})", "text")],
            [(" r ", "accent"), (f"send print text to a printer, asks first ({lp})", "text")],
            [(f"Preview · line {self.state.page + 1} · Up/Down PgUp/PgDn scroll", "muted")],
        ]
        text_lines = "\n".join(pages).splitlines()
        start = min(self.state.page, max(0, len(text_lines) - 1))
        body = [[(line, "text")] for line in text_lines[start : start + max(0, rows - len(head))]]
        return head + body

    def lines(self, width: int, rows: int) -> list[Line]:
        """Compose the view as styled lines for a `width` x `rows` area."""
        lines: list[Line] = [self._title_line(width), self._tab_line(width)]
        message = self.toast if self.clock() < self.toast_until else ""
        if not message:
            hints = ["? keys", "o back"]
            # Only offer what this window can do: seeking needs the player, following a clock.
            if self.can_seek and self.position is not None and width >= 48:
                hints.append("Enter play from bar")
            if self.position is not None:
                hints.append("following" if self.follow else "c follow")
            message = " · ".join(hints)
        # A long message (a command to copy, say) wraps rather than losing its end.
        footer = textwrap.wrap(message, max(1, width), break_on_hyphens=False)[:FOOTER_MAX]
        body_rows = max(1, rows - 2 - len(footer))
        if self.help:
            body = self._help_lines()
        elif self.state.tab == "print":
            body = self._print_lines(width, body_rows)
        else:
            body = RENDERERS[self.state.tab](self.index, self.state, width, body_rows, self.glyphs)
            self._remember_steps(width, body_rows)
        lines += body[:body_rows]
        lines += [[]] * (rows - len(footer) - len(lines))
        lines += [[(part, "muted")] for part in footer]
        return lines[:rows]

    def _remember_steps(self, width: int, rows: int) -> None:
        """Record bars per system and per page so Up/Down and PgUp/PgDn move by what is seen."""
        tab = self.state.tab
        if tab == "parts":
            self._step, self._page = 1, max(1, rows - 3)
            return
        label = {"arrangement": 4 if width < 40 else 6, "drums": 3, "guitar": 2, "lead-sheet": 0}[
            tab
        ]
        cw = {
            "arrangement": 1 if width < 60 else self.state.zoom,
            "drums": 1,
            "guitar": guitar_cell_width(width),
        }
        per_bar = 16 * cw.get(tab, 2 if width >= 50 else 1) // (2 if tab == "lead-sheet" else 1) + 1
        self._step = max(1, (width - label) // per_bar)
        rows_each = {
            "arrangement": len(self.score.parts) + 4,
            "lead-sheet": 5,
            "guitar": 8,
            "drums": 9,
        }[tab]
        self._page = self._step * max(1, rows // rows_each)

    def cells(self, width: int, rows: int, palette: Palette) -> list[list[Cell]]:
        """Compose the view as cell rows."""
        return [paint_line(line, width, palette) for line in self.lines(width, rows)]

    def _signature(
        self, width: int, rows: int, palette: Palette, color_mode: str, top: int
    ) -> tuple:
        """Everything a frame depends on; equal signatures draw identical frames."""
        cell = None if self.state.playhead_q is None else round(self.state.playhead_q * 4)
        second = None if self.position is None else int(self.position)
        toast = self.toast if self.clock() < self.toast_until else ""
        return (
            width, rows, palette.name, color_mode, top, cell, second, self.playing, self.status,
            toast, self.help, self.follow, self.state.tab, self.state.bar, self.state.part,
            self.state.pitch, self.state.zoom, self.state.page,
        )  # fmt: skip

    def render(
        self, width: int, rows: int, palette: Palette, color_mode: str, *, top: int = 1
    ) -> bytes:
        """Encode the view for rows `top`..`top + rows - 1`, each row positioned explicitly.

        A frame whose inputs have not changed since the last call is reused, so a player
        redrawing at its own rate does not recompose the score.
        """
        signature = self._signature(width, rows, palette, color_mode, top)
        if signature == self._cache[0]:
            return self._cache[1]
        frame = self.cells(width, rows, palette)
        out = []
        for offset, row in enumerate(frame):
            out.append(f"\x1b[{top + offset};1H" + render_ansi([row], color_mode))
        encoded = "".join(out).encode("utf-8")
        self._cache = (signature, encoded)
        return encoded


def _home(path: Path) -> str:
    """Show a path with the home folder as ``~``."""
    home = str(Path.home())
    text = str(path)
    return "~" + text[len(home) :] if text.startswith(home + os.sep) else text


def names_index(tab: str) -> int:
    """1-based position of a tab id."""
    return [name for name, _ in TABS].index(tab) + 1


# ------------------------------------------------------------------------------------------
# A terminal of its own


def plain(view: ScoreView, width: int = 80, rows: int = 24) -> str:
    """Render the view once as plain text (for pipes and tests)."""
    return "\n".join(
        "".join(text for text, _ in line).ljust(width)[:width].rstrip()
        for line in view.lines(width, rows)
    )


def _resolve_follow(follow: str) -> Path | None:
    return player_clock.newest() if follow == "newest" else Path(follow)


def run_viewer(
    track: str | None,
    *,
    follow: str | None = None,
    tab: str = "arrangement",
    input_stream=None,
    output_stream=None,
    color_mode: str | None = None,
    close_with_player: bool = False,
) -> int:
    """Open the score view in this terminal until o, Esc or q.

    With `follow`, the view follows a running player's clock feed (``newest`` picks the most
    recent). Without a TTY it prints one plain frame and returns.

    Returns:
        0 on a normal exit, 1 when the track has no score or no player can be followed.
    """
    from clangor_visualis_machina.themes import THEMES

    follower = None
    if follow is not None:
        path = _resolve_follow(follow)
        if path is None:
            print(
                "cvm score view: no player is publishing a clock (press W in the player)",
                file=sys.stderr,
            )
            return 1
        follower = player_clock.ClockFollower(path)
        reading = follower.poll()
        track = track or reading.track_id
    if track is None:
        print("cvm score view: name a track id or use --follow", file=sys.stderr)
        return 1
    try:
        score = score_catalog.load_score(track)
    except KeyError as error:
        print(f"cvm score view: {error.args[0] if error.args else error}", file=sys.stderr)
        return 1
    source = input_stream or sys.stdin
    target = output_stream or sys.stdout
    no_color = os.environ.get("NO_COLOR") is not None or os.environ.get("TERM") == "dumb"
    mode = color_mode or ("none" if no_color else "truecolor")
    view = ScoreView(score, tab=tab, can_seek=False, ascii_only=os.environ.get("TERM") == "dumb")
    palette = THEMES[0].palette
    if not (hasattr(source, "isatty") and source.isatty() and target.isatty()):
        if follower is not None:
            reading = follower.poll()
            view.set_position(
                reading.position_s, playing=reading.state == "playing", status=reading.state
            )
        print(plain(view))
        return 0
    fd = source.fileno()
    out = target.buffer if hasattr(target, "buffer") else target
    saved = termios.tcgetattr(fd)
    previous = signal.getsignal(signal.SIGTERM)

    def stop(_signum: int, _frame: object) -> None:
        raise SystemExit(0)

    signal.signal(signal.SIGTERM, stop)
    try:
        tty_mode.setraw(fd)
        out.write(b"\x1b[?1049h\x1b[?25l\x1b[2J")
        out.flush()
        loop(view, fd, out, palette, mode, follower=follower, close_with_player=close_with_player)
        return 0
    finally:
        try:
            out.write(b"\x1b[0m\x1b[?25h\x1b[?1049l")
            out.flush()
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, saved)
            signal.signal(signal.SIGTERM, previous)


def loop(
    view: ScoreView,
    fd: int,
    out,
    palette: Palette,
    mode: str,
    *,
    follower: player_clock.ClockFollower | None = None,
    on_theme: Callable[[], Palette] | None = None,
    close_with_player: bool = False,
) -> str:
    """Draw and run `view` on an already raw terminal until o, Esc (``close``) or q (``quit``).

    With `close_with_player`, a follower also returns ``close`` once the player's feed is gone.

    The caller owns terminal modes and the alternate screen; this only draws (one
    synchronized write per frame) and reads keys.
    """
    from clangor_visualis_machina.tty import KeyDecoder, _size

    # A caller with mouse tracking on (the library) sends reports; they decode and are ignored.
    decoder = KeyDecoder(mouse=True)
    score = view.score
    out.write(b"\x1b[2J")
    while True:
        started = time.monotonic()
        if follower is not None:
            reading = follower.poll(started)
            if close_with_player and reading.state == "closed":
                return "close"
            label = {"playing": "following player", "paused": "player paused"}.get(
                reading.state, f"player {reading.state}"
            )
            same = reading.track_id == score.track.id
            if reading.track_id is not None and not same:
                label = f"player is on {reading.track_id}"
            view.set_position(
                reading.position_s if same else None,
                playing=reading.state == "playing",
                status=label,
            )
        width, height = _size(fd)
        out.write(SYNC_BEGIN + view.render(width, height, palette, mode) + SYNC_END)
        out.flush()
        period = 0.1 if follower is not None else 0.5
        timeout = max(0.0, period - (time.monotonic() - started))
        remaining = decoder.hold_remaining()
        if remaining is not None:
            timeout = min(timeout, remaining)
        readable, _, _ = select.select([fd], [], [], timeout)
        keys = decoder.feed(os.read(fd, 64)) if readable else decoder.flush()
        for key in keys:
            if key in ("q", "Q", "quit"):
                return "quit"
            if key in ("t", "T") and on_theme is not None:
                palette = on_theme()
                continue
            outcome = view.handle(key)
            if outcome.kind == "close":
                return "close"


def run_embedded(
    track_id: str,
    source,
    target,
    palette: Palette,
    color_mode: str,
    *,
    on_theme: Callable[[], Palette] | None = None,
) -> str:
    """Open the score view inside a caller that already owns a raw terminal (the library).

    Returns:
        ``close`` or ``quit`` (as `loop`), or the no-score message when the track has none.

    Raises:
        KeyError: The track has no score map yet (message: `catalog.NO_SCORE`).
    """
    score = score_catalog.load_score(track_id)
    view = ScoreView(score, can_seek=False)
    view.say("Library view: play the track and press o to follow it with audio")
    out = target.buffer if hasattr(target, "buffer") else target
    return loop(view, source.fileno(), out, palette, color_mode, on_theme=on_theme)
