"""Tie play-along to native playback: mode, band, movement, sound process and memory.

`native.play_native` owns one `PlayAlong`. Tab calls `toggle`; while play-along is
open, the terminal reader thread hands each key to `route`, which plays it at
once or declines it for the playback loop (Space, arrows, Tab, Escape). The loop
calls `follow` when a movement opens, `let_go` when it leaves one, `frame` once
per drawn frame to move note events into the visuals, and `strip` for the HUD.

The synthesizer process starts the first time play-along opens (a moment of
"tuning up…") and lives until playback ends, so later visits are instant.
Settings are remembered per band in ``playalong.json`` next to the library's
preferences, along with the learned key-repeat delay of a terminal without the
kitty keyboard protocol.
"""

from __future__ import annotations

import contextlib
import json
import os
import time
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from .engine import SINK_ENV, EngineClient
from .hud import help_card, rows_for, strip
from .keys import CURATED, MusicalKey, resolve_key
from .patches import BandInstruments, instruments_for
from .performer import Performer, Settings, View
from .visuals import LiveVisuals

_VERSION = 1
_STARTING = "tuning up…"


def preferences_path() -> Path:
    """Return where play-along settings live: beside the library's ``library.json``."""
    base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return base / "clangor-visualis-machina" / "playalong.json"


def movement_key(asset: str, index: int, payload: Any, score: Any) -> MusicalKey | None:
    """Find a movement's key: declared in its score, curated, or estimated.

    Args:
        asset: Album archive filename, which names any curated keys.
        index: Zero-based movement number within the album.
        payload: The movement's normalized score payload (its ``key`` entry).
        score: The movement's `Score`.

    Returns:
        The key, or None when no key can be trusted (key lock then plays all notes).
    """
    curated = CURATED.get(asset, ())
    declared = payload.get("key") if hasattr(payload, "get") else None
    return resolve_key(declared, score, curated=curated[index] if index < len(curated) else None)


class PlayAlong:
    """Play-along state for one native playback session.

    Args:
        path: Settings file; None keeps settings in memory only.
        engine_factory: Starts the sound process; tests pass a recorder.
        clock: Monotonic clock in seconds.
    """

    def __init__(
        self,
        *,
        path: Path | None = None,
        engine_factory: Callable[[], Any] | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.active = False
        self.path = path
        self._engine_factory = engine_factory or EngineClient
        self._clock = clock
        self.engine: Any = None
        self.performer: Performer | None = None
        self.instruments: BandInstruments = instruments_for()
        self.visuals = LiveVisuals()
        self.key: MusicalKey | None = None
        self.bpm: float | None = None
        self._help_drawn = False
        self._saved = self._load()

    # -- memory -----------------------------------------------------------------

    def _load(self) -> dict[str, Any]:
        if self.path is None:
            return {"version": _VERSION, "bands": {}}
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {"version": _VERSION, "bands": {}}
        if not isinstance(data, dict) or not isinstance(data.get("bands"), dict):
            return {"version": _VERSION, "bands": {}}
        return data

    def _remember(self) -> None:
        """Copy the performer's settings into the saved state (no disk I/O)."""
        if self.performer is None:
            return
        self._saved.setdefault("bands", {})[self.instruments.band] = (
            self.performer.settings.to_json()
        )
        delay = self.performer.repeat_delay
        if delay is not None and 0.1 <= delay <= 1.5:
            self._saved["repeat_delay"] = round(delay, 3)

    def save(self) -> None:
        """Write settings once play-along has been used; a failed write never stops playback."""
        if self.performer is None:
            return
        self._remember()
        if self.path is None:
            return
        with contextlib.suppress(OSError):
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_name(f".{self.path.name}.partial")
            temporary.write_text(json.dumps(self._saved, indent=2, sort_keys=True), "utf-8")
            os.replace(temporary, self.path)

    def _settings_for(self, band: BandInstruments) -> Settings:
        return Settings.from_json(self._saved.get("bands", {}).get(band.band))

    # -- movement ---------------------------------------------------------------

    def follow(
        self,
        *,
        band: str,
        family: str,
        palette: Sequence[str],
        seed: int,
        key: MusicalKey | None,
        bpm: float | None,
    ) -> None:
        """Take up a newly opened movement: its band, look, key and tempo.

        Args:
            band: The album's band credit; picks the instruments.
            family: Scene family; picks the visual look.
            palette: The movement's colors for the visuals.
            seed: Stable movement seed.
            key: The movement's key, or None.
            bpm: The movement's tempo, or None.
        """
        instruments = instruments_for(band_name=band)
        if instruments.band != self.instruments.band:
            self._remember()
            self.instruments = instruments
            if self.performer is not None:
                self.performer.set_instruments(instruments, self._settings_for(instruments))
        self.key, self.bpm = key, bpm
        self.visuals.set_scene(family, palette)
        self.visuals.clear()
        if self.performer is not None:
            self.performer.set_key(key)
            self.performer.set_tempo(bpm)

    # -- mode -------------------------------------------------------------------

    def toggle(self) -> bool:
        """Open or close play-along; returns whether it is now open."""
        if self.active:
            self.close_mode()
        else:
            self.open_mode()
        return self.active

    def open_mode(self) -> None:
        """Open play-along, starting the sound process on first use."""
        if self.engine is None or getattr(self.engine, "failed", False):
            if self.engine is not None:
                self.engine.close()
            self.engine = self._engine_factory()
            self.performer = None
        if self.performer is None:
            self.performer = Performer(
                self.instruments,
                self.engine.send,
                settings=self._settings_for(self.instruments),
                repeat_delay=self._saved.get("repeat_delay"),
                clock=self._clock,
            )
            self.performer.set_key(self.key)
            self.performer.set_tempo(self.bpm)
        self.active = True

    def close_mode(self) -> None:
        """Close play-along: notes ring out, settings are saved, the visuals fade."""
        self.active = False
        if self.performer is not None:
            self.performer.help = False
            self.performer.release_all()
            self.frame()
        self.save()

    def set_enhanced(self, enhanced: bool) -> None:
        """Record whether the terminal confirmed the kitty keyboard protocol."""
        if self.performer is not None:
            self.performer.set_enhanced(enhanced)

    # -- input (reader thread) ---------------------------------------------------

    def route(self, key: object) -> bool:
        """Play a key now, or decline it for the playback loop.

        Runs on the terminal reader thread. Focus loss lets every note go, so a
        key released in another window cannot hold a note forever.

        Returns:
            True when play-along used the key.
        """
        performer = self.performer
        if not self.active or performer is None:
            return False
        if key == "focus_out":
            performer.release_all()
            return True
        if key == "focus_in":
            return True
        return performer.handle(key)

    def idle(self) -> float | None:
        """Infer legacy key releases; returns seconds until the next one is due."""
        performer = self.performer
        if performer is None:
            return None
        wait = performer.tick()
        return None if wait is None else max(0.005, wait)

    # -- playback events ----------------------------------------------------------

    def let_go(self) -> None:
        """Release every held and sustained note so it rings out: the movement changed.

        A seek keeps playing notes; only leaving the movement lets them go.
        """
        if self.performer is not None:
            self.performer.release_all()

    def frame(self) -> None:
        """Move note events from the performer into the visuals (render loop)."""
        if self.performer is not None:
            self.visuals.feed(self.performer.drain())

    @property
    def lively(self) -> bool:
        """Whether the picture must keep redrawing for the play-along layer."""
        return self.visuals.active or (self.active and self.performer is not None)

    def view(self) -> View | None:
        """HUD state, or None before play-along first opens."""
        return None if self.performer is None else self.performer.view()

    def status(self) -> str:
        """Sound-process status for the HUD: empty when notes will sound."""
        engine = self.engine
        if engine is None:
            return ""
        state = getattr(engine, "status", "ready")
        if state == "ready":
            return ""
        if state == "starting":
            return _STARTING
        return f"{state} · set {SINK_ENV} to choose another output"

    # -- painting ---------------------------------------------------------------

    def strip(
        self,
        *,
        width: int,
        top: int,
        rows: int,
        palette: Any,
        accent: str,
        color_mode: str,
        ascii_only: bool,
    ) -> bytes:
        """Paint the HUD rows; empty when play-along is closed."""
        view = self.view()
        if not self.active or view is None:
            return b""
        return strip(
            view,
            width=width,
            top=top,
            rows=rows,
            palette=palette,
            accent=accent,
            color_mode=color_mode,
            ascii_only=ascii_only,
            status=self.status(),
        )

    def help(
        self,
        *,
        left: int,
        top: int,
        cols: int,
        rows: int,
        palette: Any,
        accent: str,
        color_mode: str,
        ascii_only: bool,
    ) -> tuple[bytes, bool]:
        """Paint the help card while open.

        Returns:
            The card's bytes, and whether a card drawn earlier has just closed,
            in which case the caller repaints the stage beneath it.
        """
        view = self.view()
        showing = self.active and view is not None and view.help
        closed = self._help_drawn and not showing
        self._help_drawn = showing
        if not showing:
            return b"", closed
        assert view is not None
        card = help_card(
            left=left,
            top=top,
            cols=cols,
            rows=rows,
            palette=palette,
            accent=accent,
            color_mode=color_mode,
            enhanced=view.enhanced,
            ascii_only=ascii_only,
        )
        return card, False

    def close(self) -> None:
        """End of playback: silence, save, and stop the sound process."""
        if self.performer is not None:
            self.performer.silence()
        self.save()
        if self.engine is not None:
            self.engine.close()
            self.engine = None


__all__ = ["PlayAlong", "movement_key", "preferences_path", "rows_for"]
