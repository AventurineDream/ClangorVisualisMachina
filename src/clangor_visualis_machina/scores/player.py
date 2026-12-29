"""The score view as a native-player overlay, plus the clock feed for score windows.

The player keeps everything it owns: audio, the clock, the transport rows, seeking, the
visualizer and cleanup. This adapter only answers four questions from the player loop: is the
overlay up, what does this key do (`key`), what goes on screen (`draw`), and what changed
when the movement changed (`movement`). The visualizer stays the default: the overlay opens
only on ``o`` and closes on ``o``, Esc or Tab.
"""

from __future__ import annotations

import textwrap
from pathlib import Path

from clangor_visualis_machina.palette import Palette
from clangor_visualis_machina.scores import catalog as score_catalog
from clangor_visualis_machina.scores.clock import ClockWriter
from clangor_visualis_machina.scores.tui import Outcome, ScoreView

# Rows the player's transport keeps at the bottom (rail and status).
TRANSPORT_ROWS = 2
MIN_ROWS = 6
MIN_COLS = 24


def track_id(entry) -> str | None:
    """Return the score track id for a catalog entry, or None when it has none."""
    try:
        return score_catalog.track_id_for(entry.album.asset, entry.track.number)
    except (AttributeError, KeyError):
        return None


class ScoreOverlay:
    """Score view state for one player session."""

    def __init__(self, *, ascii_only: bool = False, feed_folder: Path | None = None) -> None:
        """Start hidden; nothing is loaded or published until asked."""
        self.view: ScoreView | None = None
        self.active = False
        self.ascii_only = ascii_only
        self.writer: ClockWriter | None = None
        self.feed_folder = feed_folder
        self._track: str | None = None

    def _feed(self) -> Path:
        """Start publishing the clock (on the first ``W``) and return the feed path."""
        if self.writer is None:
            self.writer = ClockWriter(self.feed_folder)
        return self.writer.path

    def _load(self, entry) -> str | None:
        """Load the entry's score; return a message when it has none."""
        identifier = track_id(entry)
        if identifier is None:
            return score_catalog.NO_SCORE
        if self.view is not None and self._track == identifier:
            return None
        try:
            score = score_catalog.load_score(identifier)
        except KeyError:
            return score_catalog.NO_SCORE
        tab = self.view.state.tab if self.view is not None else "arrangement"
        self.view = ScoreView(score, tab=tab, ascii_only=self.ascii_only, feed=self._feed)
        self._track = identifier
        return None

    def show(self, entry) -> str | None:
        """Open the overlay for `entry`; returns a message instead when it has no score."""
        message = self._load(entry)
        if message is not None:
            return message
        self.active = True
        return None

    def hide(self) -> None:
        """Close the overlay (the player repaints its stage)."""
        self.active = False

    def movement(self, entry) -> str | None:
        """Follow a movement change; closes with a message when the new track has no score."""
        if self.writer is not None:
            self.writer.bump()
        if not self.active:
            return None
        message = self._load(entry)
        if message is not None:
            self.active = False
        return message

    def seeked(self) -> None:
        """Tell followers the player jumped, so they snap instead of easing."""
        if self.writer is not None:
            self.writer.bump()

    def key(self, key: object) -> Outcome:
        """Handle a key while the overlay is up (``pass`` hands it to the player)."""
        if not self.active or self.view is None:
            return Outcome("pass")
        outcome = self.view.handle(key)
        if outcome.kind == "close":
            self.active = False
        return outcome

    def publish(self, entry, elapsed: float, *, playing: bool, speed: float) -> None:
        """Publish the clock for score windows, once a window has been asked for."""
        if self.writer is None:
            return
        identifier = track_id(entry)
        if identifier is not None:
            self.writer.publish(identifier, elapsed, paused=not playing or speed == 0, speed=speed)

    def draw(
        self,
        elapsed: float,
        *,
        playing: bool,
        width: int,
        rows: int,
        palette: Palette,
        color_mode: str,
        note: str = "",
    ) -> bytes:
        """Return the overlay's bytes for the top `rows` rows (empty when not shown)."""
        if not self.active or self.view is None:
            return b""
        if rows < MIN_ROWS or width < MIN_COLS:
            # Clear every overlay row so no earlier frame shows through, then wrap the note.
            words = textwrap.wrap("Score view needs a larger terminal · o returns", width)
            body = "".join(
                f"\x1b[{row + 1};1H{words[row] if row < len(words) else ''}\x1b[K"
                for row in range(rows)
            )
            return body.encode()
        self.view.set_position(elapsed, playing=playing, status=note)
        return self.view.render(width, rows, palette, color_mode)

    def close(self) -> None:
        """Remove the clock feed; called from the player's cleanup."""
        if self.writer is not None:
            self.writer.close()
            self.writer = None
