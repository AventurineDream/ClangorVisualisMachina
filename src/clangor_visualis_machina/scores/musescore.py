"""Find MuseScore, convert files with it, and open it beside CVM without blocking playback.

MuseScore is optional. Every score feature works without it; when present it converts
MusicXML (``mscore -o out in``, run headless with ``QT_QPA_PLATFORM=offscreen``) and opens
scores for editing in its own window, started in a new session so closing CVM never closes it
and MuseScore never holds CVM's terminal. Set ``CVM_MUSESCORE`` to a path, or to ``off`` to
behave as if it were absent.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import threading
from dataclasses import dataclass
from pathlib import Path

ENV = "CVM_MUSESCORE"
# Command names tried in order: MuseScore 4, then 3, then unversioned names.
CANDIDATES = (
    "mscore4portable",
    "mscore4",
    "musescore4",
    "MuseScore4",
    "mscore3",
    "musescore3",
    "mscore",
    "musescore",
    "MuseScore",
)
MAC_APPS = (
    "/Applications/MuseScore 4.app/Contents/MacOS/mscore",
    "/Applications/MuseScore 3.app/Contents/MacOS/mscore",
)
CONVERT_TIMEOUT_S = 300
VERSION_TIMEOUT_S = 20


class MuseScoreError(RuntimeError):
    """MuseScore failed to convert or could not be started."""


@dataclass(frozen=True, slots=True)
class MuseScore:
    """An installed MuseScore: its executable, version text and major version."""

    path: str
    version: str
    major: int | None


def _headless_env() -> dict[str, str]:
    env = dict(os.environ)
    env.setdefault("QT_QPA_PLATFORM", "offscreen")
    return env


def _version(path: str) -> str:
    try:
        done = subprocess.run(
            [path, "--version"],
            capture_output=True,
            text=True,
            timeout=VERSION_TIMEOUT_S,
            env=_headless_env(),
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return "unknown"
    text = (done.stdout or done.stderr).strip().splitlines()
    match = re.search(r"\d+(\.\d+)+", text[-1] if text else "")
    return match.group(0) if match else "unknown"


def find(explicit: str | None = None) -> MuseScore | None:
    """Return the MuseScore to use, or None when it is absent or turned off.

    Args:
        explicit: ``off``, a path, ``auto`` or None (``auto`` and None check ``CVM_MUSESCORE``,
            then PATH, then the usual macOS application paths).
    """
    choice = explicit if explicit not in (None, "auto") else os.environ.get(ENV, "auto")
    if choice == "off":
        return None
    paths: list[str] = []
    if choice and choice != "auto":
        resolved = shutil.which(choice) or (choice if Path(choice).is_file() else None)
        if resolved is None:
            return None
        paths.append(resolved)
    else:
        paths += [p for p in (shutil.which(name) for name in CANDIDATES) if p]
        if sys.platform == "darwin":
            paths += [p for p in MAC_APPS if Path(p).is_file()]
    if not paths:
        return None
    path = paths[0]
    version = _version(path)
    major = int(version.split(".")[0]) if version[:1].isdigit() else None
    return MuseScore(path, version, major)


def convert(musescore: MuseScore, source: Path, target: Path) -> None:
    """Convert `source` to `target` (format from its suffix: musicxml, mxl, pdf, png, mid).

    Raises:
        MuseScoreError: MuseScore exited with an error, timed out, or wrote nothing.
    """
    try:
        done = subprocess.run(
            [musescore.path, "-o", str(target), str(source)],
            capture_output=True,
            text=True,
            timeout=CONVERT_TIMEOUT_S,
            env=_headless_env(),
            stdin=subprocess.DEVNULL,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise MuseScoreError(f"MuseScore timed out after {CONVERT_TIMEOUT_S} s") from error
    except OSError as error:
        raise MuseScoreError(f"MuseScore could not start: {error}") from error
    produced = target.exists() or any(target.parent.glob(f"{target.stem}-*{target.suffix}"))
    if done.returncode != 0 or not produced:
        tail = " ".join((done.stderr or done.stdout).strip().splitlines()[-3:])
        raise MuseScoreError(f"MuseScore exited {done.returncode}: {tail or 'no output'}")


def can_open_window() -> tuple[bool, str]:
    """Return whether a MuseScore window can open here, and why not when it cannot."""
    if sys.platform in {"darwin", "win32"}:
        return True, ""
    if os.environ.get("WAYLAND_DISPLAY") or os.environ.get("DISPLAY"):
        return True, ""
    return False, "no graphical display (DISPLAY/WAYLAND_DISPLAY unset)"


def open_window(musescore: MuseScore, path: Path) -> subprocess.Popen[bytes]:
    """Open `path` in MuseScore's own window, detached from CVM's terminal and process group.

    Raises:
        MuseScoreError: No display is available or MuseScore cannot start.
    """
    ok, reason = can_open_window()
    if not ok:
        raise MuseScoreError(reason)
    try:
        process = subprocess.Popen(
            [musescore.path, str(path)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
            close_fds=True,
        )
    except OSError as error:
        raise MuseScoreError(f"MuseScore could not start: {error}") from error
    return reap(process)


def reap(process: subprocess.Popen[bytes]) -> subprocess.Popen[bytes]:
    """Wait for a detached window in the background, so closing it leaves no zombie.

    The window outlives CVM when CVM quits first (it is the listener's editing session).
    """
    threading.Thread(target=process.wait, name="cvm-window-reaper", daemon=True).start()
    return process
