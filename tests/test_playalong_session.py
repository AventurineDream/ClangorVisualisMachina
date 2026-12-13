"""Play-along across a playback session: mode, movements, memory and the sound process."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from clangor_visualis_machina.playalong.keys import parse_key
from clangor_visualis_machina.playalong.session import PlayAlong, movement_key, preferences_path
from clangor_visualis_machina.tty import Key
from clangor_visualis_machina.viz.score import Score, normalize_track


class Engine:
    """Synthesizer double that records commands; `status` sets how it started."""

    def __init__(self, status: str = "ready") -> None:
        self.status = status
        self.events: list[dict[str, Any]] = []
        self.closed = False

    @property
    def failed(self) -> bool:
        """Whether the engine could not start."""
        return self.status not in ("starting", "ready")

    def send(self, event: dict[str, Any]) -> None:
        """Record one engine command."""
        self.events.append(event)

    def close(self) -> None:
        """Note that the session shut the engine down."""
        self.closed = True


def _along(path: Path | None = None, engines: list[Engine] | None = None) -> PlayAlong:
    made = engines if engines is not None else []

    def factory() -> Engine:
        made.append(Engine())
        return made[-1]

    return PlayAlong(path=path, engine_factory=factory)


def _follow(along: PlayAlong, band: str = "Nurse Log", key: str | None = "D dorian") -> None:
    along.follow(
        band=band,
        family="forest",
        palette=("#102018", "#80c080", "#e0d090"),
        seed=3,
        key=parse_key(key) if key else None,
        bpm=96.0,
    )


def test_the_sound_process_starts_on_first_use_and_stays_for_later_visits() -> None:
    engines: list[Engine] = []
    along = _along(engines=engines)
    _follow(along)
    assert not engines and along.view() is None
    assert along.toggle() is True
    assert len(engines) == 1 and along.view().band == "Nurse Log"
    sent = engines[0].events
    assert sent[0]["op"] == "patches" and {"op": "tempo", "bpm": 96.0} in sent
    assert along.toggle() is False
    along.toggle()
    assert len(engines) == 1
    along.close()
    assert engines[0].closed


def test_a_failed_sound_process_is_replaced_on_the_next_visit() -> None:
    engines: list[Engine] = []
    along = _along(engines=engines)
    along.toggle()
    engines[0].status = "no audio output for play-along: install pw-cat"
    assert "CVM_PLAYALONG_SINK" in along.status()
    along.toggle()
    along.toggle()
    assert len(engines) == 2 and engines[0].closed and along.status() == ""


def test_keys_route_only_while_open_and_focus_loss_lets_notes_go() -> None:
    engines: list[Engine] = []
    along = _along(engines=engines)
    _follow(along)
    assert along.route(Key("a")) is False  # closed: the transport's key
    along.toggle()
    along.set_enhanced(True)
    assert along.route(Key("a")) is True
    assert along.route("tab") is False and along.route(" ") is False
    assert along.route("focus_out") is True
    ops = [event["op"] for event in engines[0].events]
    assert ops[-2:] == ["off", "release"]
    assert along.route("focus_in") is True


def test_movement_changes_follow_band_key_and_look() -> None:
    engines: list[Engine] = []
    along = _along(engines=engines)
    _follow(along)
    along.toggle()
    assert along.view().key_label == "D dorian"
    assert along.visuals.look == "growth"
    along.follow(
        band="Quiet Machinery",
        family="rooms",
        palette=("#000000", "#ffffff"),
        seed=1,
        key=None,
        bpm=None,
    )
    view = along.view()
    assert view.band == "Quiet Machinery" and view.key_label == ""
    assert along.visuals.look == "trace"
    assert [event["op"] for event in engines[0].events].count("patches") == 2


def test_letting_go_rings_out_and_the_visuals_hear_notes() -> None:
    engines: list[Engine] = []
    along = _along(engines=engines)
    _follow(along)
    along.toggle()
    along.set_enhanced(True)
    along.route(Key("j"))
    along.frame()
    assert along.visuals.active and along.lively
    along.let_go()
    assert [event["op"] for event in engines[0].events][-2:] == ["off", "release"]


def test_settings_are_remembered_per_band_only_after_play_along_is_used(tmp_path: Path) -> None:
    path = tmp_path / "data" / "playalong.json"
    unused = _along(path)
    unused.close()
    assert not path.exists()
    along = _along(path)
    _follow(along)
    along.toggle()
    for key in ("3", "=", "0"):
        along.route(key)
    along.toggle()
    saved = json.loads(path.read_text())
    nurse = saved["bands"]["B-03"]
    assert nurse["slot"] == 2 and nurse["dynamic"] == 4 and nurse["key_mode"] == 1
    again = _along(path)
    _follow(again)
    again.toggle()
    view = again.view()
    assert view.slot == 2 and view.dynamic == "f" and view.key_mode == "in key"
    # Each band keeps its own choices.
    _follow(again, band="Velvet Acacia")
    assert again.view().slot == 0


def test_a_corrupt_settings_file_is_ignored(tmp_path: Path) -> None:
    path = tmp_path / "playalong.json"
    path.write_text("{not json")
    along = _along(path)
    _follow(along)
    along.toggle()
    assert along.view().slot == 0


def test_preferences_live_beside_the_library(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    assert preferences_path() == tmp_path / "clangor-visualis-machina" / "playalong.json"


def test_movement_key_prefers_the_archives_declaration_then_curated_then_score() -> None:
    empty = Score.from_payload(normalize_track("studio", {"events": [], "duration": 1.0}))
    declared = movement_key("any.html.gz", 0, {"key": {"name": "E minor"}}, empty)
    assert declared is not None and declared.label == "E minor"
    saturn = movement_key("coupon-seance-saturn.html.gz", 2, {}, empty)
    assert saturn is not None and saturn.label == "D dorian" and saturn.source == "curated"
    assert movement_key("coupon-seance-saturn.html.gz", 3, {}, empty) is None
    assert movement_key("unknown.html.gz", 9, {}, empty) is None


def test_the_strip_and_help_card_paint_only_while_open() -> None:
    from clangor_visualis_machina.palette import builtin_palettes

    palette = builtin_palettes()[0]
    along = _along()
    _follow(along)
    common = {"palette": palette, "accent": "#ffaa00", "color_mode": "256", "ascii_only": False}
    assert along.strip(width=100, top=20, rows=4, **common) == b""
    along.toggle()
    along.set_enhanced(True)  # every press counts, however quick
    assert b"PLAY-ALONG" in along.strip(width=100, top=20, rows=4, **common)
    along.route("?")
    card, closed = along.help(left=0, top=1, cols=100, rows=18, **common)
    assert b"PLAY-ALONG KEYS" in card and not closed
    along.route("?")
    card, closed = along.help(left=0, top=1, cols=100, rows=18, **common)
    assert card == b"" and closed
