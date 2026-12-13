"""Run the player in an alternate-screen TTY with no runtime dependencies.

The terminal is returned to its prior mode even when rendering or key handling
raises, and when SIGTERM asks the process to stop. Cleanup restores canonical
mode, echo, the cursor, and the primary screen, then puts the previous SIGTERM
handler back. This module is the sole terminal I/O boundary; paint remains pure.
Incomplete CSI sequences are held across reads; a lone Escape waits out a
short silence so a split arrow is not Escape plus a letter.

The decoder also reads the kitty keyboard protocol (``CSI … u``), which play-along
turns on to learn when keys are released, and focus reports (``CSI I``/``CSI O``).
Its keys are `Key` strings that also carry the event type and Shift, so callers
that compare plain strings keep working. Release events are dropped unless a
caller asks for them. `KeyPump` reads the terminal on a thread so a note key is
acted on at once rather than after the frame being drawn.
"""

from __future__ import annotations

import contextlib
import fcntl
import os
import select
import signal
import struct
import sys
import termios
import threading
import time
import tty
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass

from clangor_visualis_machina.icons import IconError, load_follow_theme, sync_followed_icon
from clangor_visualis_machina.omarchy import OmarchyTheme, load_omarchy
from clangor_visualis_machina.paint import FrameRequest, compose, render_ansi
from clangor_visualis_machina.palette import PaletteError
from clangor_visualis_machina.session import Session

_ESC = "\x1b"
# 50 ms joins a CSI split across read(fd, 64) without making a lone Escape
# wait through the 250 ms idle poll. ncurses' 1 s ESCDELAY would feel stuck.
ESCAPE_HOLD_S = 0.05
_ARROWS = {"A": "up", "B": "down", "C": "right", "D": "left", "H": "home", "F": "end"}
# Focus reports (`ESC [ I` / `ESC [ O`) arrive only while play-along asks for them.
_CSI = {**_ARROWS, "I": "focus_in", "O": "focus_out"}
# `ESC [ n ~` editing keys, and `ESC O x` (SS3) keys that terminals send for F1 and,
# in application cursor mode, for arrows and Home/End.
_TILDE = {
    "1": "home",
    "7": "home",
    "4": "end",
    "8": "end",
    "2": "insert",
    "3": "delete",
    "5": "pgup",
    "6": "pgdn",
}
_SS3 = {"P": "f1", **_ARROWS}
# Kitty keyboard protocol flags play-along pushes: disambiguate escape codes (1),
# report press/repeat/release (2), report the shifted key (4), and report every
# key as an escape code (8) so plain letters have releases too.
KITTY_FLAGS = 0b1111
KITTY_PUSH = f"\x1b[>{KITTY_FLAGS}u".encode()
KITTY_POP = b"\x1b[<u"
KITTY_QUERY = b"\x1b[?u"
FOCUS_ON = b"\x1b[?1004h"
FOCUS_OFF = b"\x1b[?1004l"
_EVENTS = {1: "press", 2: "repeat", 3: "release"}
# Kitty key codes with names of their own. Keypad keys act like the main keys.
_KITTY_NAMED = {9: "tab", 13: "enter", 27: "esc", 127: "backspace", 8: "backspace", 32: " "}
_KITTY_KEYPAD = {57399 + digit: str(digit) for digit in range(10)} | {
    57409: ".",
    57410: "/",
    57411: "*",
    57412: "-",
    57413: "+",
    57414: "enter",
    57415: "=",
}
# Modifier bits after the protocol's +1 (Caps Lock and Num Lock bits are ignored).
_SHIFT, _ALT, _CTRL, _SUPER, _HYPER, _META = 1, 2, 4, 8, 16, 32


@dataclass(frozen=True, slots=True)
class MouseEvent:
    """An SGR mouse event with one-based terminal coordinates."""

    button: int
    col: int
    row: int
    pressed: bool

    @property
    def primary_click(self) -> bool:
        """Return whether this event starts a left-button press."""
        return self.pressed and self.button & 0b1100011 == 0


def _mouse(text: str) -> MouseEvent | None:
    try:
        button, col, row = map(int, text[3:-1].split(";"))
        if min(col, row) > 0 and button >= 0:
            return MouseEvent(button, col, row, text[-1] == "M")
    except ValueError:
        pass
    return None


class Key(str):
    """A decoded key name that also says how it was pressed.

    It compares, hashes and prints as the plain key name (``"a"``, ``"tab"``,
    ``"up"``), so code that only knows strings is unaffected.

    Attributes:
        event: ``press``, ``repeat`` or ``release``. Legacy input is always a press.
        shift: Shift was held, as the kitty protocol reports it.
    """

    event: str
    shift: bool

    def __new__(cls, name: str, event: str = "press", *, shift: bool = False) -> Key:
        """Make a key from the kitty keyboard protocol.

        Args:
            name: Key name, as legacy decoding would produce it.
            event: ``press``, ``repeat`` or ``release``.
            shift: Shift was held.
        """
        key = super().__new__(cls, name)
        key.event = event
        key.shift = shift
        return key


@dataclass(frozen=True, slots=True)
class KeyboardReport:
    """The terminal's answer to `KITTY_QUERY`: the keyboard flags now in effect.

    Attributes:
        flags: Kitty keyboard protocol flags; bit 2 means releases are reported.
    """

    flags: int


def _kitty_numbers(field: str) -> list[int]:
    """Read one ``:``-separated CSI field; an empty part reads as 0."""
    return [int(part) if part else 0 for part in field.split(":")]


def _kitty_key(text: str) -> str | KeyboardReport | None:
    """Decode a kitty protocol ``CSI … u``/``~``/letter sequence, or None to skip it.

    Ctrl+C still quits. Other Ctrl, Alt and Super chords of text keys, lock
    and modifier keys alone, and keys with no name here decode to None. Arrows
    and other named keys keep their name under any modifier, as before.

    Args:
        text: One complete CSI sequence, starting with Escape.
    """
    body, final = text[2:-1], text[-1]
    if body.startswith("?"):
        if final == "u":
            with contextlib.suppress(ValueError):
                return KeyboardReport(int(body[1:] or 0))
        return "unknown"
    fields = body.split(";")
    try:
        codes = _kitty_numbers(fields[0]) if fields[0] else [1]
        modifiers = _kitty_numbers(fields[1]) if len(fields) > 1 and fields[1] else [1]
    except ValueError:
        return "unknown"
    bits = max(0, modifiers[0] - 1)
    event = _EVENTS.get(modifiers[1] if len(modifiers) > 1 else 1, "press")
    shift = bool(bits & _SHIFT)
    code = codes[0]
    if final != "u":
        name = _TILDE.get(str(code)) if final == "~" else _SS3.get(final)
        return None if name is None else Key(name, event, shift=shift)
    if bits & _CTRL:
        return Key("quit", event) if code == ord("c") and not bits & (_ALT | _SUPER) else None
    if bits & (_ALT | _SUPER | _HYPER | _META):
        return None
    if code in _KITTY_NAMED:
        return Key(_KITTY_NAMED[code], event, shift=shift)
    if code in _KITTY_KEYPAD:
        return Key(_KITTY_KEYPAD[code], event, shift=shift)
    if 0xE000 <= code <= 0xF8FF or not 0x20 < code < 0x110000:
        return None  # Modifier and lock keys alone, media keys, F13 and beyond.
    char = chr(code)
    if not char.isprintable():
        return None
    # Only Shift changes the key: Caps Lock is a typing aid, and play-along (the
    # only reader of this protocol) would otherwise accent every note.
    if shift and len(codes) > 1 and codes[1]:
        char = chr(codes[1])
    elif shift and char.isalpha():
        char = char.upper()
    return Key(char, event, shift=shift)


def _take_one(
    text: str, *, mouse: bool = False
) -> tuple[str | MouseEvent | KeyboardReport | None, int, bool]:
    """Take one action from the front of `text`.

    Returns:
        Key or None, characters consumed, and whether the remainder is an
        incomplete escape prefix that must be held.
    """
    char = text[0]
    if char == _ESC:
        if len(text) == 1 or (text[1] in "[O" and len(text) == 2):
            return None, 0, True
        if text[1] == "[" and not _csi_final(text):
            return None, 0, True
        if text[1] == "O":
            return _SS3.get(text[2], "unknown"), 3, False
        if text[1] != "[":
            return "esc", 1, False
        end = _csi_end(text)
        if mouse and text.startswith("\x1b[<") and text[end] in "Mm":
            return _mouse(text[: end + 1]), end + 1, False
        sequence = text[: end + 1]
        if text[end] in "u~" or text.startswith("\x1b[?") or ";" in sequence:
            # Kitty keys, the query reply, editing keys such as ``CSI 5~`` and
            # modified arrows such as ``CSI 1;2A`` (with ``:3`` for a release
            # under the protocol). A key with no meaning here (a lone Shift,
            # Ctrl+D) is dropped.
            return _kitty_key(sequence), end + 1, False
        return _CSI.get(text[end], "unknown"), end + 1, False
    if char == "\x03":
        return "quit", 1, False
    if char in ("\r", "\n"):
        return "enter", 1, False
    if char == "\t":
        return "tab", 1, False
    if char in ("\x7f", "\x08"):
        return "backspace", 1, False
    if char.isprintable():
        return char, 1, False
    return None, 1, False


def _csi_end(text: str) -> int:
    """Return the index of the CSI final byte, or the length if it is absent."""
    end = 2
    while end < len(text) and not text[end].isalpha() and text[end] != "~":
        end += 1
    return end


def _csi_final(text: str) -> bool:
    """Report whether `text` contains a finished CSI sequence."""
    end = _csi_end(text)
    return end < len(text) and (text[end].isalpha() or text[end] == "~")


class KeyDecoder:
    """Join escape sequences split across raw ``read(fd, 64)`` calls.

    ``ESC [`` then ``C`` becomes ``right``. A lone Escape is emitted only after
    ``hold_s`` seconds of silence, so the gallery still closes.
    """

    def __init__(
        self,
        *,
        clock: Callable[[], float] | None = None,
        hold_s: float = ESCAPE_HOLD_S,
        mouse: bool = False,
        releases: bool = False,
    ) -> None:
        """Hold incomplete escapes until more bytes arrive or silence elapses.

        Args:
            clock: Monotonic time source in seconds. Tests inject this.
            hold_s: Silence, in seconds, before a lone Escape is emitted.
            mouse: Decode SGR mouse reports for a caller using mouse tracking.
            releases: Keep kitty protocol key releases. Without this a release
                is dropped, so a late one cannot repeat a press's action.
        """
        self._mouse_reports = mouse
        self._releases = releases
        self._clock = clock or time.monotonic
        self._hold_s = hold_s
        self._pending = ""
        self._held_since: float | None = None

    def feed(
        self, data: bytes, *, now: float | None = None
    ) -> list[str | MouseEvent | KeyboardReport]:
        """Append one read and return actions that are now complete.

        Args:
            data: Next raw chunk. Empty input does not restart the silence timer.
            now: Optional monotonic time in seconds. Overrides `clock`.

        Returns:
            Named actions. An incomplete escape prefix is retained.
        """
        moment = self._moment(now)
        if data:
            self._pending += data.decode("utf-8", errors="ignore")
            # Silence is measured from the latest byte, not the first ESC.
            self._held_since = moment
        return self._take_complete()

    def flush(self, *, now: float | None = None) -> list[str]:
        """Emit a held Escape once `hold_s` has elapsed with no continuation.

        Args:
            now: Optional monotonic time in seconds. Overrides `clock`.

        Returns:
            ``['esc']`` after the hold, else an empty list. An unfinished CSI
            is dropped rather than replayed as digits, which would change themes.
        """
        moment = self._moment(now)
        if not self._pending or self._held_since is None:
            return []
        if moment - self._held_since < self._hold_s or not _take_one(self._pending)[2]:
            return []
        self._pending = ""
        self._held_since = None
        return ["esc"]

    def hold_remaining(self, *, now: float | None = None) -> float | None:
        """Return seconds until a held Escape should be flushed.

        Args:
            now: Optional monotonic time in seconds. Overrides `clock`.

        Returns:
            Remaining silence in seconds, or None when no escape prefix is held.
        """
        if self._held_since is None or not self._pending.startswith(_ESC):
            return None
        return max(0.0, self._hold_s - (self._moment(now) - self._held_since))

    def _moment(self, now: float | None) -> float:
        return self._clock() if now is None else now

    def _take_complete(self) -> list[str | MouseEvent | KeyboardReport]:
        keys: list[str | MouseEvent | KeyboardReport] = []
        while self._pending:
            key, consumed, incomplete = _take_one(self._pending, mouse=self._mouse_reports)
            if incomplete:
                break
            if key is not None and (self._releases or getattr(key, "event", "") != "release"):
                keys.append(key)
            self._pending = self._pending[consumed:]
        if not self._pending:
            self._held_since = None
        return keys


class KeyPump:
    """Read the terminal on a thread and act on keys the moment they arrive.

    The render loop draws a frame between reads, so a key read there can wait a
    whole frame. A pump reads in its own thread instead: `route` acts on a key
    at once (play-along notes) or declines it, and declined keys queue for the
    render loop, which collects them with `wait`. While a pump runs it owns the
    descriptor and the decoder; after `stop` the caller reads them again.

    Args:
        fd: Terminal input descriptor.
        decoder: Decoder whose held partial sequence carries over.
        route: Called on the pump thread for each key; True when it used the key.
        idle: Called on the pump thread after each wake; returns seconds until
            it wants another call (inferred key releases), or None.
    """

    def __init__(
        self,
        fd: int,
        decoder: KeyDecoder,
        route: Callable[[object], bool],
        idle: Callable[[], float | None] | None = None,
    ) -> None:
        self._fd = fd
        self._decoder = decoder
        self._route = route
        self._idle = idle
        self._queue: deque[object] = deque()
        self._lock = threading.Lock()
        self._wake_r, self._wake_w = os.pipe()
        self._stop_r, self._stop_w = os.pipe()
        for descriptor in (self._wake_r, self._wake_w, self._stop_r):
            os.set_blocking(descriptor, False)
        self._thread = threading.Thread(target=self._run, name="cvm-keys", daemon=True)
        self._thread.start()

    def _run(self) -> None:
        reading = True
        while True:
            timeout = self._decoder.hold_remaining()
            if self._idle is not None:
                wanted = self._idle()
                if wanted is not None:
                    timeout = wanted if timeout is None else min(timeout, wanted)
            sources = [self._stop_r, self._fd] if reading else [self._stop_r]
            try:
                readable, _, _ = select.select(sources, [], [], timeout)
            except (OSError, ValueError):
                return
            if self._stop_r in readable:
                return
            if self._fd in readable:
                try:
                    data = os.read(self._fd, 256)
                except OSError:
                    data = b""
                if not data:
                    reading = False  # End of input: stop polling a closed descriptor.
                keys = self._decoder.feed(data)
            else:
                keys = self._decoder.flush()
            declined = [key for key in keys if not self._routed(key)]
            if declined:
                with self._lock:
                    self._queue.extend(declined)
                with contextlib.suppress(BlockingIOError):
                    os.write(self._wake_w, b"k")

    def _routed(self, key: object) -> bool:
        """Offer a key to `route`; a failure declines it rather than stopping the reader.

        A reader thread that died would leave the render loop without Tab, Escape
        or Ctrl-C, so a broken route hands its key to the render loop instead.
        """
        try:
            return bool(self._route(key))
        except Exception:
            return False

    def wait(self, timeout: float) -> list[object]:
        """Wait up to `timeout` seconds for declined keys and return them all.

        Args:
            timeout: Longest wait in seconds; zero only collects.

        Returns:
            Keys in arrival order, possibly empty.
        """
        with self._lock:
            ready = bool(self._queue)
        if not ready:
            select.select([self._wake_r], [], [], max(0.0, timeout))
        with contextlib.suppress(BlockingIOError):
            os.read(self._wake_r, 4096)
        with self._lock:
            keys = list(self._queue)
            self._queue.clear()
        return keys

    def stop(self) -> list[object]:
        """Stop reading and return keys still queued; safe to call twice.

        Returns:
            Declined keys the render loop has not collected yet.
        """
        if self._stop_w >= 0:
            with contextlib.suppress(OSError):
                os.write(self._stop_w, b"s")
            self._thread.join(timeout=1.0)
            for descriptor in (self._wake_r, self._wake_w, self._stop_r, self._stop_w):
                with contextlib.suppress(OSError):
                    os.close(descriptor)
            self._stop_w = -1
        with self._lock:
            keys = list(self._queue)
            self._queue.clear()
        return keys


def _size(fd: int) -> tuple[int, int]:
    """Read current TTY rows and columns, with a usable fallback."""
    try:
        rows, columns, _, _ = struct.unpack("HHHH", fcntl.ioctl(fd, termios.TIOCGWINSZ, b"\0" * 8))
        return max(1, columns), max(1, rows)
    except OSError:
        return 80, 24


def _terminal_frame(frame: str) -> str:
    """Convert the painter's LF rows to CRLF for raw-mode terminal output.

    `tty.setraw` disables OPOST, including ONLCR, so bare line feeds do not
    reset the column. Preview output remains LF-only.
    """
    return frame.replace("\n", "\r\n")


def _draw(session: Session, width: int, height: int) -> str:
    """Compose one full-screen frame from current session state.

    Still motion paints the held program. The playhead may already be in the
    next chapter; that position still drives the meter, not the picture.
    """
    position = session.playhead.position
    program_index, program = session.visual_program()
    # Commit once per frame. Scaling absolute position would rewind reduced motion.
    field_time = session.advance_visual_time()
    request = FrameRequest(
        show=session.show,
        palette=session.palette,
        themes=session.themes,
        width=width,
        height=height,
        position_s=position,
        playing=session.playhead.playing,
        rate=session.playhead.rate,
        program=program,
        program_index=program_index,
        theme_index=session.gallery_index,
        mode=session.mode,
        motion=session.motion,
        field_time_s=field_time,
        color_mode=session.color_mode,
        sync_note=session.omarchy_note,
    )
    return render_ansi(compose(request), session.color_mode)


def _set_theme(session: Session, theme_index: int) -> None:
    """Apply one built-in palette and clear any Omarchy status note.

    Args:
        session: Session whose palette and gallery selection are updated.
        theme_index: Built-in index. A negative index is no selection and is
            ignored so it cannot wrap onto the last palette.
    """
    count = len(session.themes)
    if count == 0 or theme_index < 0:
        return
    session.gallery_index = theme_index % count
    session.palette = session.themes[session.gallery_index]
    session.theme_id = session.palette.name
    session.omarchy_note = ""


def _step_gallery(session: Session, step: int) -> None:
    """Move gallery selection by one card, including from no selection.

    Args:
        session: Active session. A negative gallery index means nothing is selected.
        step: +1 toward the next built-in, -1 toward the previous.
    """
    count = len(session.themes)
    if count == 0:
        return
    if session.gallery_index < 0:
        session.gallery_index = 0 if step > 0 else count - 1
        return
    session.gallery_index = (session.gallery_index + step) % count


def _sync_omarchy(session: Session) -> None:
    """Refresh Omarchy colors, preserving the last good palette on failure."""
    try:
        current = load_omarchy()
    except PaletteError:
        session.omarchy_note = "unavailable"
        return
    session.omarchy = current
    session.palette = current.palette
    session.theme_id = "omarchy"
    session.omarchy_note = "ok"
    session.align_gallery_index()


def _sync_followed_icon(theme: OmarchyTheme) -> None:
    """Best-effort: install the followed icon variant for a loaded theme.

    Failures never break the player; the next theme change retries.
    """
    with contextlib.suppress(IconError, OSError, PaletteError):
        sync_followed_icon(theme=theme)


def _handle(session: Session, key: str) -> bool:
    """Apply one key action; return False only when the player should quit.

    q and Ctrl-C quit from the stage, help, and the gallery. Esc returns to
    the stage and does not quit. Leaving the gallery restores the cycle index
    to the active palette, so a canceled card is not the next theme. Space in
    still mode toggles transport without replacing the held picture. A negative
    gallery index is no built-in selection: Enter leaves without applying a
    palette.

    Args:
        session: Active playback and display state.
        key: Action name from ``KeyDecoder``.

    Returns:
        False when the player should exit. True after any other action.
    """
    rates = (0.5, 1.0, 2.0)
    if key in ("q", "quit"):
        return False
    if key in ("esc", "backspace"):
        # Gallery browsing is not a theme change. A canceled card must not
        # become the index the next `t` cycles from.
        if session.mode == "gallery":
            session.align_gallery_index()
        session.mode = "play"
        return True
    if session.mode == "gallery":
        if key in ("j", "down", "right"):
            _step_gallery(session, 1)
        elif key in ("k", "up", "left"):
            _step_gallery(session, -1)
        elif key == "enter":
            if session.gallery_index >= 0:
                _set_theme(session, session.gallery_index)
            session.mode = "play"
        elif key == "o":
            _sync_omarchy(session)
            session.mode = "play"
        return True
    if key == " ":
        session.playhead.toggle()
    elif key == "left":
        session.seek_field(-5)
    elif key == "right":
        session.seek_field(5)
    elif key in ("j", "k"):
        session.seek_chapter(-1 if key == "j" else 1)
    elif key == "t":
        next_theme = 0 if session.gallery_index < 0 else session.gallery_index + 1
        _set_theme(session, next_theme)
    elif key == "T":
        session.mode = "gallery"
    elif key == "o":
        _sync_omarchy(session)
    elif key == "m":
        modes = ("full", "reduced", "still")
        nxt = modes[(modes.index(session.motion) + 1) % len(modes)]
        session.commit_motion(nxt)
    elif key == "?":
        session.mode = "help"
    elif key in ("[", "]"):
        index = min(range(len(rates)), key=lambda i: abs(rates[i] - session.playhead.rate))
        next_index = (index + (1 if key == "]" else -1)) % len(rates)
        session.playhead.set_rate(rates[next_index])
    elif key.isdigit() and key != "0":
        _set_theme(session, int(key) - 1)
    return True


class _PlayerTerminatedError(BaseException):
    """SIGTERM arrived while the terminal may be in raw mode.

    A ``BaseException``, not a failure: the name ends in Error so the naming
    lint accepts a class in the exception hierarchy. A broad ``except Exception``
    cannot swallow it and skip the restoration in ``run_player``.
    """


def _on_sigterm(_signum: int, _frame: object) -> None:
    """Unwind raw mode through ``run_player``'s finally block.

    The default SIGTERM action ends the process without running ``finally``,
    which leaves echo off, the cursor hidden, and the alternate screen up.
    """
    raise _PlayerTerminatedError


def run_player(
    session: Session,
    *,
    input_stream=None,
    output_stream=None,
    follow_icon: bool | None = None,
) -> int:
    """Run the interactive player until Q or Ctrl-C, including from help and gallery.

    SIGTERM is catchable around raw mode so it also leaves through cleanup.
    Canonical mode, echo, the cursor, and the primary screen are restored,
    and the previous SIGTERM handler is put back afterward.

    Args:
        session: Prepared session with palette, show, and transport.
        input_stream: Optional TTY stream for isolated integration tests.
        output_stream: Optional TTY stream for isolated integration tests.
        follow_icon: Optional icon-follow override; None reads the saved
            preference. Tests pass False so a developer's live preference
            cannot install icons during a player test.

    Returns:
        Zero after orderly terminal restoration, including after SIGTERM.

    Raises:
        RuntimeError: Input or output is not an interactive terminal.
    """
    source = input_stream or sys.stdin
    target = output_stream or sys.stdout
    if not source.isatty() or not target.isatty():
        raise RuntimeError("interactive play needs a TTY; use `aav preview` for captured output")
    fd = source.fileno()
    original = termios.tcgetattr(fd)
    previous_sigterm = signal.getsignal(signal.SIGTERM)
    last_sync = 0.0
    last_icon_sync = 0.0
    last_icon_generation: str | None = None
    follow_override = follow_icon
    decoder = KeyDecoder()
    try:
        # Before setraw: the default SIGTERM action would skip the finally below.
        signal.signal(signal.SIGTERM, _on_sigterm)
        tty.setraw(fd)
        target.write("\x1b[?1049h\x1b[?25l")
        target.flush()
        active = True
        while active:
            width, height = _size(fd)
            frame = _terminal_frame(_draw(session, width, height))
            target.write("\x1b[H" + frame + "\x1b[J")
            target.flush()
            now = time.monotonic()
            if session.theme_id == "omarchy" and now - last_sync >= 2:
                try:
                    current = load_omarchy()
                    if session.omarchy is None or current.generation != session.omarchy.generation:
                        session.omarchy = current
                        session.palette = current.palette
                    session.omarchy_note = "ok"
                except PaletteError:
                    session.omarchy_note = "unavailable"
                last_sync = now
            if now - last_icon_sync >= 2:
                # The icon follows the live theme even when the stage uses a
                # built-in palette; the stage palette is never touched here.
                # The preference is re-read each poll, so a pick in another
                # terminal (which turns follow off) takes effect mid-session.
                last_icon_sync = now
                follow_on = load_follow_theme() if follow_override is None else follow_override
                if follow_on:
                    try:
                        current = load_omarchy()
                        if current.generation != last_icon_generation:
                            _sync_followed_icon(current)
                            last_icon_generation = current.generation
                    except PaletteError:
                        pass
            timeout = 1 / 12 if session.playhead.playing or session.mode != "play" else 0.25
            # Wake for a lone Escape before the frame poll, or a 250 ms idle
            # select would both delay Esc and flush a split CSI too early.
            remaining = decoder.hold_remaining()
            if remaining is not None:
                timeout = min(timeout, remaining)
            readable, _, _ = select.select([fd], [], [], timeout)
            keys = decoder.feed(os.read(fd, 64)) if readable else decoder.flush()
            for key in keys:
                if not _handle(session, key):
                    active = False
                    break
    except _PlayerTerminatedError:
        pass
    finally:
        # The handler raises. Ignore a second SIGTERM until the screen and
        # attributes are back, or that raise would skip the rest of cleanup.
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        try:
            termios.tcsetattr(fd, termios.TCSADRAIN, original)
            target.write("\x1b[0m\x1b[?25h\x1b[?1049l")
            target.flush()
        finally:
            signal.signal(signal.SIGTERM, previous_sigterm)
    return 0
