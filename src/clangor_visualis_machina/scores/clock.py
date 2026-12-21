"""Share the player's clock with score windows: ``cvm.player-clock/1`` (proposal, see docs).

The player publishes one small JSON file while a follower is wanted; a score view in another
terminal reads it and extrapolates between samples. The feed is one-way: a follower never
controls playback, so it cannot take keys, seek or audio from the player. Files live in
``$XDG_RUNTIME_DIR/clangor-visualis-machina`` (a private temp folder when unset), are replaced
atomically, and are removed when the player closes. A sample older than `STALE_S` while the
player process is alive reads as stalled; a missing file or dead process reads as closed.

Fields: ``schema``, ``track_id``, ``position_s`` (performance seconds into the track),
``paused``, ``speed`` (negative while rewinding), ``seek_seq`` (bumps on every seek or
movement change), ``sampled`` (``time.monotonic()`` of the sample; one clock per machine),
``wall`` (``time.time()``), ``pid``.
"""

from __future__ import annotations

import json
import os
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

SCHEMA = "cvm.player-clock/1"
PUBLISH_PERIOD_S = 0.1
STALE_S = 2.0


def feed_dir() -> Path:
    """Return (and create, mode 0700) the folder clock feeds are written to."""
    runtime = os.environ.get("XDG_RUNTIME_DIR")
    base = Path(runtime) if runtime else Path(tempfile.gettempdir())
    name = "clangor-visualis-machina" if runtime else f"clangor-visualis-machina-{os.getuid()}"
    folder = base / name
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    return folder


@dataclass(frozen=True, slots=True)
class ClockSample:
    """One published reading of the player clock."""

    track_id: str
    position_s: float
    paused: bool
    speed: float
    seek_seq: int
    sampled: float
    wall: float
    pid: int

    def position_at(self, now: float) -> float:
        """Extrapolate the position to monotonic time `now` (held while paused)."""
        if self.paused:
            return self.position_s
        return max(0.0, self.position_s + (now - self.sampled) * self.speed)


class ClockWriter:
    """Publish the player clock, at most every `PUBLISH_PERIOD_S` unless forced."""

    def __init__(self, folder: Path | None = None, pid: int | None = None) -> None:
        """Choose the feed file for this process; nothing is written until `publish`."""
        self.pid = pid or os.getpid()
        self.path = (folder or feed_dir()) / f"player-{self.pid}.json"
        self._last = 0.0
        self._seek_seq = 0

    def bump(self) -> None:
        """Record a seek or movement change so followers snap instead of easing."""
        self._seek_seq += 1

    def publish(
        self,
        track_id: str,
        position_s: float,
        *,
        paused: bool,
        speed: float,
        now: float | None = None,
        force: bool = False,
    ) -> bool:
        """Write a sample; returns False when throttled or the write failed (never raises)."""
        now = time.monotonic() if now is None else now
        if not force and now - self._last < PUBLISH_PERIOD_S:
            return False
        sample = {
            "schema": SCHEMA,
            "track_id": track_id,
            "position_s": round(position_s, 4),
            "paused": paused,
            "speed": speed,
            "seek_seq": self._seek_seq,
            "sampled": now,
            "wall": time.time(),
            "pid": self.pid,
        }
        temporary = self.path.with_suffix(".tmp")
        try:
            temporary.write_text(json.dumps(sample), encoding="utf-8")
            os.replace(temporary, self.path)
        except OSError:
            return False
        self._last = now
        return True

    def close(self) -> None:
        """Remove the feed so followers see the player close."""
        for path in (self.path, self.path.with_suffix(".tmp")):
            try:
                path.unlink()
            except FileNotFoundError:
                pass
            except OSError:
                pass


def read(path: Path) -> ClockSample | None:
    """Read one feed file; None when it is missing, unreadable or another schema."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        return None
    try:
        return ClockSample(
            track_id=str(data["track_id"]),
            position_s=float(data["position_s"]),
            paused=bool(data["paused"]),
            speed=float(data["speed"]),
            seek_seq=int(data["seek_seq"]),
            sampled=float(data["sampled"]),
            wall=float(data["wall"]),
            pid=int(data["pid"]),
        )
    except (KeyError, TypeError, ValueError):
        return None


def newest(folder: Path | None = None) -> Path | None:
    """Return the most recently written feed, or None when no player publishes."""
    try:
        feeds = sorted(
            (folder or feed_dir()).glob("player-*.json"), key=lambda p: p.stat().st_mtime
        )
    except OSError:
        return None
    return feeds[-1] if feeds else None


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


@dataclass(frozen=True, slots=True)
class Reading:
    """What a follower knows now: state is playing, paused, stalled or closed."""

    state: str
    track_id: str | None
    position_s: float | None
    seek_seq: int


class ClockFollower:
    """Follow one feed file and report the extrapolated position."""

    def __init__(self, path: Path) -> None:
        """Follow `path` (a feed file written by `ClockWriter`)."""
        self.path = path
        self._last: ClockSample | None = None

    def poll(self, now: float | None = None) -> Reading:
        """Read the feed and extrapolate to `now` (monotonic seconds)."""
        now = time.monotonic() if now is None else now
        sample = read(self.path)
        if sample is not None:
            self._last = sample
        last = self._last
        if last is None:
            return Reading("closed", None, None, 0)
        if sample is None or not _alive(last.pid):
            return Reading("closed", last.track_id, last.position_s, last.seek_seq)
        if last.paused:
            return Reading("paused", last.track_id, last.position_s, last.seek_seq)
        if now - last.sampled > STALE_S:
            return Reading("stalled", last.track_id, last.position_s, last.seek_seq)
        return Reading("playing", last.track_id, last.position_at(now), last.seek_seq)
