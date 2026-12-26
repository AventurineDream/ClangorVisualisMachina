"""Tests for native album playback: extraction, frames, players, and the loop.

The bundled archives are 70-112 MB of HTML, so tests build tiny synthetic
`.html.gz` documents in each album's shape and pass them as `source`. A fake
player stands in for mpv/ffplay, and a pipe stands in for the TTY, so
`play_native` never touches real audio or the terminal. Every loop run has a
watchdog, so a regression that stops a key from landing fails instead of
hanging the suite.
"""

from __future__ import annotations

import base64
import dataclasses
import gzip
import json
import os
import re
import signal
import subprocess
import threading
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np
import pyte
import pytest

from clangor_visualis_machina import nowplaying
from clangor_visualis_machina.catalog import ALBUMS, Album, CatalogEntry, Track
from clangor_visualis_machina.library import AlbumError
from clangor_visualis_machina.native import (
    Ffplay,
    Mpv,
    NativeError,
    _player_for,
    _write_output,
    extract_album,
    movement_signals,
    play_native,
    shuttle,
)
from clangor_visualis_machina.nowplaying import Panel, layout, status_parts
from clangor_visualis_machina.palette import builtin_palettes
from clangor_visualis_machina.themes import theme_palette
from clangor_visualis_machina.tty import _PlayerTerminatedError
from clangor_visualis_machina.viz.albums.dusk import _SCENES as _DUSK_SCENES
from clangor_visualis_machina.viz.albums.haunt import _SCENES
from clangor_visualis_machina.viz.albums.pocket import _SCENES as _POCKET_SCENES
from clangor_visualis_machina.viz.albums.undertow import _SCENES as _UNDERTOW_SCENES
from clangor_visualis_machina.viz.albums.vellum import _SCENES as _VELLUM_SCENES
from clangor_visualis_machina.viz.audio import AudioError, Segment, analyze
from clangor_visualis_machina.viz.cover import ArtworkError
from clangor_visualis_machina.viz.score import NOTE

FOREST = "nurse-log-ground-moves-anyway.html.gz"
AQUATIC = "drowning-collective-are-we-fish.html.gz"
COUPON = "coupon-seance-saturn.html.gz"
ROOMS = "quiet-machinery-atlas-unlit-rooms.html.gz"
POCKET = "nurse-log-the-forest-has-a-pocket.html.gz"
DC2 = "drowning-collective-the-shape-that-stays.html.gz"
HAUNT = "coupon-seance-buy-one-haunt-one-free.html.gz"
DUSK = "quiet-machinery-instruments-for-measuring-dusk.html.gz"
MORE_ROOM = "coupon-seance-more-room-to-move.html.gz"
BUOYANT = "drowning-collective-buoyant.html.gz"
SUNLIGHT = "nurse-log-sunlight-in-the-rot.html.gz"
LOW_WATER = "nurse-log-low-water-ward.html.gz"
ANTIPHONS = "coupon-seance-antiphons-for-heavy-shoes.html.gz"
LANTERNS = "drowning-collective-lanterns-under-load.html.gz"
SOFT_GROUND = "quiet-machinery-soft-ground-overhead.html.gz"

# Distinct payloads prove each movement gets its own file.
NAMES = (b"ONE", b"TWO", b"THREE")


@pytest.fixture(autouse=True)
def _synthetic_analysis(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep playback tests independent of ffmpeg and actual audio payloads."""
    features = analyze(np.zeros((2205, 2), dtype=np.float32))
    monkeypatch.setattr("clangor_visualis_machina.native.load_features", lambda *_args: features)


def _b64(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def _gz(html: str) -> bytes:
    return gzip.compress(html.encode("utf-8"))


def _forest_html(count: int = 2) -> str:
    """Nurse-Log shape: `window.NURSE_LOG_ALBUM` with a data URI per track."""
    scenes = ("root", "rain", "spiral")
    tracks = [
        {
            "number": index + 1,
            "scene": scenes[index],
            "events": [["harp", 0.0, 1.0, 60, 0.5, 0.0]] if index == 0 else [],
            "sections": [
                {"name": "Ground", "start": 0, "end": 30, "intensity": 0.5},
                {"name": "Canopy", "start": 30, "end": 60, "intensity": 0.7},
            ],
            "audio": f"data:audio/mpeg;base64,{_b64(NAMES[index])}",
        }
        for index in range(count)
    ]
    return f"<script>window.NURSE_LOG_ALBUM={json.dumps({'tracks': tracks})};</script>"


def _pocket_html(count: int = 2) -> str:
    """Pocket-album shape: `window.NL2_ALBUM` with one inline MP3 per track."""
    scenes = ("root", "rain", "spiral")
    tracks = [
        {
            "number": index + 1,
            "scene": scenes[index],
            "bpm": 88,
            "meter": "5/4" if index == 1 else "4/4",
            "color": ["#091c18", "#497453", "#d0b575"],
            "duration": 60,
            "events": [
                {
                    "part": "harp",
                    "kind": "note",
                    "time": 2,
                    "duration": 1,
                    "midi": 72,
                    "velocity": 0.5,
                    "pan": -0.2,
                    "voice": "held-center",
                },
            ],
            "audio": f"data:audio/mpeg;base64,{_b64(NAMES[index])}",
        }
        for index in range(count)
    ]
    album = {"band": "Nurse Log", "tracks": tracks}
    return f"<script>window.NL2_ALBUM={json.dumps(album)};</script>"


def _haunt_html(count: int = 2) -> str:
    """Coupon Seance A-02 shape: `window.CS2_ALBUM` with object rows and inline MP3s."""
    scenes = ("perihelion", "haunt-free", "aisle")
    tracks = [
        {
            "number": index + 1,
            "scene": scenes[index],
            "bpm": 104,
            "meter": "3/4" if index == 1 else "4/4",
            "color": ["#120c22", "#e2b25a", "#7fd6c2"],
            "duration": 60,
            "events": [
                {
                    "part": "violin",
                    "kind": "note",
                    "time": 3.5,
                    "duration": 2,
                    "midi": 74,
                    "velocity": 0.6,
                    "pan": 0.3,
                    "voice": "head",
                },
            ],
            "audio": f"data:audio/mpeg;base64,{_b64(NAMES[index])}",
        }
        for index in range(count)
    ]
    album = {
        "band": "Coupon Seance",
        "made_with": {"model": "anthropic/claude-opus-5-5"},
        "tracks": tracks,
    }
    return f"<script>window.CS2_ALBUM={json.dumps(album)};</script>"


def _dusk_html(count: int = 2) -> str:
    """Dusk-album shape: `window.QM2_ALBUM` with object rows and inline MP3s."""
    scenes = ("survey", "sheets", "bell")
    tracks = [
        {
            "number": index + 1,
            "scene": scenes[index],
            "bpm": 76,
            "meter": "6/8" if index == 1 else "4/4",
            "color": ["#0b1220", "#c98a5a", "#7f9cc7"],
            "duration": 60,
            "events": [
                {
                    "part": "marimba",
                    "kind": "note",
                    "time": 3.5,
                    "duration": 2,
                    "midi": 74,
                    "velocity": 0.6,
                    "pan": 0.3,
                    "voice": "cell",
                },
            ],
            "audio": f"data:audio/mpeg;base64,{_b64(NAMES[index])}",
        }
        for index in range(count)
    ]
    album = {
        "band": "Quiet Machinery",
        "made_with": {"model": "anthropic/claude-opus-5-5"},
        "tracks": tracks,
    }
    return f"<script>window.QM2_ALBUM={json.dumps(album)};</script>"


def _more_room_html(count: int = 6) -> str:
    """Coupon Seance A-03 shape: `window.CS3_ALBUM` with six room tracks and inline MP3s."""
    scenes = (
        "open-ellipse",
        "unequal-moons",
        "missing-landing",
        "one-open-sector",
        "folded-return",
        "unclosed-horizon",
    )
    meters = ("4/4", "4/4", "4/4", "4/4", "12/8", "4/4")
    # Each track's (background, warm, cool) from its A-03 track card, in haunt palette order.
    palettes = (
        ["#071321", "#efd29a", "#507f99"],
        ["#081221", "#f1d8a7", "#829bb3"],
        ["#091322", "#e9c17b", "#5c8291"],
        ["#0a1425", "#edcb83", "#7690ac"],
        ["#101329", "#e6c59b", "#8b8da8"],
        ["#081421", "#f0d7a4", "#839bac"],
    )
    tracks = [
        {
            "number": index + 1,
            "scene": scenes[index],
            "bpm": (120, 112, 108, 124, 90, 100)[index],
            "meter": meters[index],
            "color": palettes[index],
            "duration": 60,
            "events": [
                {
                    "part": "keys",
                    "kind": "note",
                    "time": 3.5,
                    "duration": 2,
                    "midi": 74,
                    "velocity": 0.6,
                    "pan": 0.3,
                    "voice": "head",
                },
                {
                    "part": "violin",
                    "kind": "note",
                    "time": 4,
                    "duration": 1,
                    "midi": 62,
                    "velocity": 0.5,
                    "pan": -0.2,
                    "voice": "phrase",
                },
            ],
            "audio": f"data:audio/mpeg;base64,{_b64(f'M{index + 1}'.encode())}",
        }
        for index in range(count)
    ]
    album = {
        "band": "Coupon Seance",
        "made_with": {"model": "anthropic/claude-opus-5-5"},
        "tracks": tracks,
    }
    return f"<script>window.CS3_ALBUM={json.dumps(album)};</script>"


def _aquatic_html() -> str:
    """Drowning shape: track `audio` paths keyed into `band02-assets`."""
    events = {"tracks": [{"audio": "../audio/mix.mp3"}, {"audio": "../track-02/audio/mix.mp3"}]}
    assets = {
        "../audio/mix.mp3": f"data:audio/mpeg;base64,{_b64(b'ONE')}",
        "../track-02/audio/mix.mp3": f"data:audio/mpeg;base64,{_b64(b'TWO')}",
    }
    return (
        f"<script>window.BAND02_VISUAL_EVENTS={json.dumps(events)};</script>"
        f'<script type="application/json" id="band02-assets">{json.dumps(assets)}</script>'
    )


def _coupon_html() -> str:
    """Coupon shape: one album `<audio>` and a `const tracks=[...]` literal."""
    return (
        f'<audio id="audio" src="data:audio/mpeg;base64,{_b64(b"ONE")}"></audio>'
        "<script>const tracks=["
        "{start:0,title:'Customs',text:'01'},"
        "{start:77.5,title:'Rosin',text:'02'},"
        "{start:150,title:'Grid',text:'03'}"
        "];</script>"
    )


def _album(asset: str, starts: tuple[float, ...], duration_s: float) -> Album:
    return Album(
        artist="Test Band",
        band="Test Band",
        title="Test Album",
        duration_s=duration_s,
        asset=asset,
        tracks=tuple(
            Track(number=index + 1, title=f"Movement {index + 1}", start_s=start)
            for index, start in enumerate(starts)
        ),
    )


COUPON_ALBUM = _album(COUPON, (0.0, 77.5, 150.0), 200.0)
FOREST_ALBUM = _album(FOREST, (0.0, 60.0, 120.0), 180.0)


# --- extraction ------------------------------------------------------------


def test_per_movement_audio_gets_its_own_file(tmp_path: Path) -> None:
    """Nurse Log inlines one MP3 per movement; each plays from zero."""
    native = extract_album(FOREST, tmp_path, _gz(_forest_html()))
    assert native.family == "forest"
    assert [t.audio.read_bytes() for t in native.tracks] == [b"ONE", b"TWO"]
    assert [t.offset_s for t in native.tracks] == [0.0, 0.0]
    assert [t.scene for t in native.tracks] == ["root", "rain"]
    assert native.tracks[0].score["events"]["harp"][0][:5] == [0, 1, 60, 0.5, 0]


def test_pocket_album_reads_its_own_window_and_normalizes_rows(tmp_path: Path) -> None:
    """Nurse Log A-02 keeps its own window, family and object-shaped score rows."""
    native = extract_album(POCKET, tmp_path, _gz(_pocket_html()))
    assert native.family == "pocket"
    assert [t.audio.read_bytes() for t in native.tracks] == [b"ONE", b"TWO"]
    assert [t.scene for t in native.tracks] == ["root", "rain"]
    assert native.tracks[0].score["palette"] == ["#091c18", "#497453", "#d0b575"]
    assert native.tracks[1].score["bpm"] == 88
    assert native.tracks[1].score["meter"] == [5, 4]
    assert native.tracks[0].score["events"]["harp"][0][:5] == [2, 1, 72, 0.5, -0.2]


def test_drowning_a02_extracts_separate_audio_and_both_piano_hands(tmp_path: Path) -> None:
    """DC2's new window retains separate MP3s and performed hand timing in its sidecar."""
    events = [
        dict(
            part="piano",
            kind="note",
            time=0.993,
            duration=0.7,
            midi=50,
            velocity=0.4,
            pan=-0.13,
            voice="left",
        ),
        dict(
            part="piano",
            kind="note",
            time=1.013,
            duration=1.2,
            midi=74,
            velocity=0.6,
            pan=0.12,
            voice="right",
        ),
    ]
    tracks = [
        dict(
            number=i + 1,
            scene=scene,
            duration=60,
            events=events,
            audio=f"data:audio/mpeg;base64,{_b64(NAMES[i])}",
        )
        for i, scene in enumerate(("seam", "shoal"))
    ]
    html = f"<script>window.DC2_ALBUM={json.dumps({'tracks': tracks})};</script>"
    native = extract_album(DC2, tmp_path, _gz(html))
    assert native.family == "undertow"
    assert [t.audio.read_bytes() for t in native.tracks] == [b"ONE", b"TWO"]
    assert [t.offset_s for t in native.tracks] == [0, 0]
    assert [t.scene for t in native.tracks] == ["seam", "shoal"]
    payload = native.tracks[0].score
    notes = payload["events"]["piano"]
    assert [row[:5] for row in notes] == [[0.993, 0.7, 50, 0.4, -0.13], [1.013, 1.2, 74, 0.6, 0.12]]
    assert [payload["voices"][int(row[6])] for row in notes] == ["left", "right"]


def test_haunt_album_reads_its_own_window_and_keeps_object_rows(tmp_path: Path) -> None:
    """Coupon Seance A-02 reads `window.CS2_ALBUM` into the `haunt` family, not A-01 coupon."""
    native = extract_album(HAUNT, tmp_path, _gz(_haunt_html()))
    assert native.family == "haunt"
    assert [t.audio.read_bytes() for t in native.tracks] == [b"ONE", b"TWO"]
    assert [t.scene for t in native.tracks] == ["perihelion", "haunt-free"]
    assert native.tracks[1].score["meter"] == [3, 4]
    assert native.tracks[0].score["events"]["violin"][0][:5] == [3.5, 2, 74, 0.6, 0.3]


def test_dusk_album_reads_its_own_window_and_keeps_object_rows(tmp_path: Path) -> None:
    """Quiet Machinery A-02 reads `window.QM2_ALBUM` into the `dusk` family, not A-01 rooms."""
    native = extract_album(DUSK, tmp_path, _gz(_dusk_html()))
    assert native.family == "dusk"
    assert [t.audio.read_bytes() for t in native.tracks] == [b"ONE", b"TWO"]
    assert [t.scene for t in native.tracks] == ["survey", "sheets"]
    assert native.tracks[1].score["meter"] == [6, 8]
    assert native.tracks[0].score["events"]["marimba"][0][:5] == [3.5, 2, 74, 0.6, 0.3]


def test_more_room_album_reads_six_rooms_with_offline_audio(tmp_path: Path) -> None:
    """Coupon Seance A-03 reads `window.CS3_ALBUM` into `haunt`: six rooms, each with its MP3."""
    native = extract_album(MORE_ROOM, tmp_path, _gz(_more_room_html()))
    assert native.family == "haunt"
    assert [t.audio.read_bytes() for t in native.tracks] == [f"M{n}".encode() for n in range(1, 7)]
    assert [t.scene for t in native.tracks] == [
        "open-ellipse",
        "unequal-moons",
        "missing-landing",
        "one-open-sector",
        "folded-return",
        "unclosed-horizon",
    ]
    assert all(t.scene in _SCENES for t in native.tracks)
    assert native.tracks[4].score["meter"] == [12, 8]
    assert native.tracks[0].score["events"]["keys"][0][:5] == [3.5, 2, 74, 0.6, 0.3]


def test_buoyant_reads_eight_undertow_scenes_with_separate_hands(tmp_path: Path) -> None:
    """Drowning Collective A-03 reads `window.DC3_ALBUM` into `undertow`, hands kept apart."""
    scenes = (
        "borrowed-light",
        "shoal-in-sevens",
        "slack-water",
        "up-for-air",
        "lopsided-swim",
        "hole-in-the-reef",
        "three-moons-one-tide",
        "everybody-float",
    )
    meters = ("4/4", "7/8", "5/4", "4/4", "9/8", "4/4", "7/4", "12/8")
    rows = [
        ("piano", "note", "right", 76),
        ("piano", "note", "left", 52),
        ("bass", "bass", "riff", 40),
        ("drums", "hit", "kick", 36),
        ("memory", "memory", "piano-memory", 76),
    ]
    tracks = [
        {
            "number": index + 1,
            "side": "A" if index < 4 else "B",
            "scene": scene,
            "scene_label": scene.upper(),
            "bpm": 120,
            "meter": meters[index],
            "palette": ["#041019", "#56656b", "#d4a24c"],
            "duration": 60,
            "sections": [{"name": "A1", "start": 1, "end": 60, "mode": "head", "intensity": 0.7}],
            "events": [
                {
                    "part": part,
                    "kind": kind,
                    "voice": voice,
                    "time": 2.0,
                    "duration": 0.5,
                    "midi": midi,
                    "velocity": 0.6,
                    "pan": 0,
                }
                for part, kind, voice, midi in rows
            ],
            "audio": f"data:audio/mpeg;base64,{_b64(f'B{index + 1}'.encode())}",
        }
        for index, scene in enumerate(scenes)
    ]
    html = f"<script>window.DC3_ALBUM={json.dumps({'tracks': tracks})};</script>"
    native = extract_album(BUOYANT, tmp_path, _gz(html))
    assert native.family == "undertow"
    assert [t.audio.read_bytes() for t in native.tracks] == [f"B{n}".encode() for n in range(1, 9)]
    assert [t.scene for t in native.tracks] == list(scenes)
    assert all(t.scene in _UNDERTOW_SCENES for t in native.tracks)
    score = native.tracks[7].score
    assert score["meter"] == [12, 8]
    assert {"right", "left"} <= set(score["voices"])
    assert "kick" in score["kinds"]
    assert score["sections"][0]["name"] == "A1"


def test_buoyant_and_sunlight_albums_extract_all_scenes(tmp_path: Path) -> None:
    """Drowning Collective A-03 and Nurse Log A-03 extract into undertow and pocket families."""
    dc3_scenes = (
        "borrowed-light",
        "shoal-in-sevens",
        "slack-water",
        "up-for-air",
        "lopsided-swim",
        "hole-in-the-reef",
        "three-moons-one-tide",
        "everybody-float",
    )
    dc3_tracks = [
        {
            "number": i + 1,
            "scene": scene,
            "bpm": 122,
            "meter": "7/8" if i == 1 else "4/4",
            "color": ["#041019", "#56656b", "#d4a24c"],
            "duration": 60,
            "events": [
                {
                    "part": "piano",
                    "kind": "note",
                    "time": 1.0,
                    "duration": 0.5,
                    "midi": 72,
                    "velocity": 0.6,
                    "pan": 0.2,
                    "voice": "right",
                }
            ],
            "audio": f"data:audio/mpeg;base64,{_b64(f'DC{i + 1}'.encode())}",
        }
        for i, scene in enumerate(dc3_scenes)
    ]
    dc3_html = f"<script>window.DC3_ALBUM={json.dumps({'tracks': dc3_tracks})};</script>"
    dc3 = extract_album(BUOYANT, tmp_path, _gz(dc3_html))
    assert dc3.family == "undertow"
    assert [t.scene for t in dc3.tracks] == list(dc3_scenes)
    assert all(t.scene in _UNDERTOW_SCENES for t in dc3.tracks)

    nl3_scenes = (
        "canopy-gears",
        "mycelium-switchboard",
        "rain-corridor-shuttle",
        "taproot-turbines",
        "ring-lattice-carousel",
        "river-clockwork-canopy",
    )
    nl3_tracks = [
        {
            "number": i + 1,
            "scene": scene,
            "bpm": 120,
            "meter": "12/8" if i == 2 else "4/4",
            "color": ["#0a120e", "#4e8c6f", "#f2c166"],
            "duration": 60,
            "events": [
                {
                    "part": "harp",
                    "kind": "note",
                    "time": 1.0,
                    "duration": 0.5,
                    "midi": 67,
                    "velocity": 0.6,
                    "pan": 0.1,
                    "voice": "offbeat-route",
                }
            ],
            "audio": f"data:audio/mpeg;base64,{_b64(f'NL{i + 1}'.encode())}",
        }
        for i, scene in enumerate(nl3_scenes)
    ]
    nl3_html = f"<script>window.NL3_ALBUM={json.dumps({'tracks': nl3_tracks})};</script>"
    nl3 = extract_album(SUNLIGHT, tmp_path, _gz(nl3_html))
    assert nl3.family == "pocket"
    assert [t.scene for t in nl3.tracks] == list(nl3_scenes)
    assert all(t.scene in _POCKET_SCENES for t in nl3.tracks)


def test_low_water_ward_extracts_all_scenes(tmp_path: Path) -> None:
    """Nurse Log A-04 extracts into the dusk family with its three fractal scenes."""
    scenes = ("fractal-ward", "search-sweep", "recovery-beacon")
    tracks = [
        {
            "number": i + 1,
            "scene": scene,
            "bpm": (54, 72, 66)[i],
            "meter": "5/4" if i == 2 else "4/4",
            "color": ["#04140f", "#0d3327", "#c77dff"],
            "duration": 60,
            "events": [
                {
                    "part": "drums",
                    "kind": "kick",
                    "time": 1.0,
                    "duration": 0.2,
                    "midi": 36,
                    "velocity": 0.8,
                    "pan": 0,
                    "voice": "kick",
                },
                {
                    "part": "harp",
                    "kind": "note",
                    "time": 1.5,
                    "duration": 0.3,
                    "midi": 67,
                    "velocity": 0.6,
                    "pan": 0.1,
                    "voice": "offbeat-route",
                },
            ],
            "audio": f"data:audio/mpeg;base64,{_b64(f'NL4-{i + 1}'.encode())}",
        }
        for i, scene in enumerate(scenes)
    ]
    html = f"<script>window.NL4_ALBUM={json.dumps({'tracks': tracks})};</script>"
    nl4 = extract_album(LOW_WATER, tmp_path, _gz(html))
    assert nl4.family == "dusk"
    assert [t.scene for t in nl4.tracks] == list(scenes)
    assert all(t.scene in _DUSK_SCENES for t in nl4.tracks)


def test_antiphons_extracts_all_scenes(tmp_path: Path) -> None:
    """Coupon Seance A-04 extracts into the vellum family with its four paper scenes."""
    scenes = (
        "vellum-pan-yard",
        "kopanitsa-parchment-wheel",
        "radial-subfloor-papyrus",
        "manila-gong-corridor",
    )
    tracks = [
        {
            "number": i + 1,
            "scene": scene,
            "scene_label": scene.upper(),
            "bpm": (160, 140, 180, 150)[i],
            "meter": ("4/4", "7/8", "12/8", "5/4")[i],
            "color": ["#e8dec8", "#b89f82", "#e07a68", "#64b6a4", "#9e7cc8", "#e8b856"],
            "duration": 60,
            "events": [
                {
                    "part": "bass",
                    "kind": "note",
                    "time": 1.0,
                    "duration": 0.4,
                    "midi": 38,
                    "velocity": 0.8,
                    "pan": 0,
                    "voice": "core-rhythm",
                },
                {
                    "part": "violin",
                    "kind": "bow",
                    "time": 1.5,
                    "duration": 0.6,
                    "midi": 74,
                    "velocity": 0.6,
                    "pan": 0.35,
                    "voice": "head",
                },
            ],
            "audio": f"data:audio/mpeg;base64,{_b64(f'CS4-{i + 1}'.encode())}",
        }
        for i, scene in enumerate(scenes)
    ]
    html = f"<script>window.CS4_ALBUM={json.dumps({'tracks': tracks})};</script>"
    cs4 = extract_album(ANTIPHONS, tmp_path, _gz(html))
    assert cs4.family == "vellum"
    assert [t.scene for t in cs4.tracks] == list(scenes)
    assert all(t.scene in _VELLUM_SCENES for t in cs4.tracks)
    assert all(len(t.score["palette"]) == 6 for t in cs4.tracks)
    assert all(t.score["events"]["bass"] and t.score["events"]["violin"] for t in cs4.tracks)


def test_lanterns_under_load_extracts_all_scenes(tmp_path: Path) -> None:
    """Drowning Collective A-04 extracts into pocket with its eight festival scenes."""
    scenes = (
        "berth-of-low-lanterns",
        "fifth-step-approach",
        "step-lift-canopy",
        "canopy-tether-drift",
        "rootwell-soundcheck",
        "seven-step-river",
        "crown-garland",
        "two-banks-one-ferry",
    )
    tracks = [
        {
            "number": i + 1,
            "scene": scene,
            "bpm": 96,
            "meter": "4/4",
            "color": ["#101631", "#263f59", "#ffc76a", "#86bc94", "#f28bab", "#7ce9ff"],
            "duration": 60,
            "events": [
                {
                    "part": "piano",
                    "kind": "note",
                    "time": 1.0,
                    "duration": 0.4,
                    "midi": 69,
                    "velocity": 0.6,
                    "pan": 0.22,
                    "voice": "right",
                },
                {
                    "part": "bass",
                    "kind": "note",
                    "time": 1.2,
                    "duration": 0.8,
                    "midi": 38,
                    "velocity": 0.6,
                    "pan": 0,
                    "voice": "answer",
                },
                {
                    "part": "drums",
                    "kind": "rim",
                    "time": 1.5,
                    "duration": 0.1,
                    "midi": 37,
                    "velocity": 0.6,
                    "pan": 0.08,
                    "voice": "rim",
                },
            ],
            "audio": f"data:audio/mpeg;base64,{_b64(f'DC4-{i + 1}'.encode())}",
        }
        for i, scene in enumerate(scenes)
    ]
    html = f"<script>window.DC4_ALBUM={json.dumps({'tracks': tracks})};</script>"
    dc4 = extract_album(LANTERNS, tmp_path, _gz(html))
    assert dc4.family == "pocket"
    assert [t.scene for t in dc4.tracks] == list(scenes)
    assert all(t.scene in _POCKET_SCENES for t in dc4.tracks)


def test_soft_ground_extracts_all_scenes(tmp_path: Path) -> None:
    """Quiet Machinery A-04 extracts into the haunt family with its twelve microbe scenes."""
    scenes = (
        "amoeba-noon",
        "rotifer-rope",
        "volvox-bells",
        "paramecia-pocket",
        "euglena-updraft",
        "phage-engine",
        "diatom-static",
        "tardigrade-seven",
        "conjugation-light",
        "slime-mold-floor",
        "stentor-breath",
        "settling-bloom",
    )
    tracks = [
        {
            "number": i + 1,
            "scene": scene,
            "bpm": 84,
            "meter": "4/4",
            "color": ["#0d0221", "#3a0ca3", "#ff3c8e", "#2ec4b6", "#ffd23f", "#c6ff4d"],
            "duration": 60,
            "events": [
                {
                    "part": "bass",
                    "kind": "note",
                    "time": 1.0,
                    "duration": 0.4,
                    "midi": 41,
                    "velocity": 0.7,
                    "pan": 0,
                    "voice": "centered-root",
                },
                {
                    "part": "marimba",
                    "kind": "note",
                    "time": 1.5,
                    "duration": 0.3,
                    "midi": 65,
                    "velocity": 0.6,
                    "pan": 0,
                    "voice": "head",
                },
            ],
            "audio": f"data:audio/mpeg;base64,{_b64(f'QM4-{i + 1}'.encode())}",
        }
        for i, scene in enumerate(scenes)
    ]
    html = f"<script>window.QM4_ALBUM={json.dumps({'tracks': tracks})};</script>"
    qm4 = extract_album(SOFT_GROUND, tmp_path, _gz(html))
    assert qm4.family == "haunt"
    assert [t.scene for t in qm4.tracks] == list(scenes)
    assert all(t.scene in _SCENES for t in qm4.tracks)


def test_drowning_audio_resolves_through_asset_manifest(tmp_path: Path) -> None:
    native = extract_album(AQUATIC, tmp_path, _gz(_aquatic_html()))
    assert native.family == "aquatic"
    assert [t.audio.read_bytes() for t in native.tracks] == [b"ONE", b"TWO"]
    assert native.tracks[0].scene == "kindness"


def test_coupon_movements_share_one_mix_at_their_start(tmp_path: Path) -> None:
    native = extract_album(COUPON, tmp_path, _gz(_coupon_html()))
    assert len({t.audio for t in native.tracks}) == 1
    assert native.tracks[0].audio.read_bytes() == b"ONE"
    assert [t.offset_s for t in native.tracks] == [0.0, 77.5, 150.0]
    assert [t.scene for t in native.tracks] == ["arrival", "friction", "commerce"]


def test_repeat_plays_read_the_score_cache_not_the_archive(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    source = _gz(_forest_html())
    first = extract_album(FOREST, tmp_path, source)

    def no_decompress(_data: bytes) -> bytes:
        raise AssertionError("archive decompressed on a warm cache")

    monkeypatch.setattr("clangor_visualis_machina.native.gzip.decompress", no_decompress)
    assert extract_album(FOREST, tmp_path, source) == first
    assert first.tracks[0].score["events"]["harp"]


def test_missing_cached_audio_forces_a_fresh_extraction(tmp_path: Path) -> None:
    source = _gz(_forest_html())
    first = extract_album(FOREST, tmp_path, source)
    first.tracks[1].audio.unlink()
    again = extract_album(FOREST, tmp_path, source)
    assert again.tracks[1].audio.read_bytes() == b"TWO"


def test_extraction_rejects_assets_outside_the_catalog(tmp_path: Path) -> None:
    with pytest.raises(AlbumError):
        extract_album("not-in-catalog.html.gz", tmp_path, _gz("<html></html>"))


@pytest.mark.parametrize(
    "html",
    [
        "<html></html>",
        '<script>window.QUIET_MACHINERY={"tracks":[{"scene":"void"}]};</script>',
    ],
    ids=["no-track-data", "movement-without-audio"],
)
def test_extraction_fails_cleanly_without_data_or_audio(tmp_path: Path, html: str) -> None:
    with pytest.raises(NativeError):
        extract_album(ROOMS, tmp_path, _gz(html))


# --- frames ------------------------------------------------------------------


def _status_line(
    width: int, playing: bool, title: str, note: str = "", motion: str = "full", position=""
) -> str:
    """Join the styled status runs into the text a terminal would show."""
    parts = status_parts(
        width,
        playing=playing,
        clock="0:12 / 1:56",
        position=position,
        title=title,
        scene="Orbital traffic",
        motion=motion,
        note=note,
    )
    return "".join(text for text, _ in parts)


def test_status_line_keeps_clock_and_way_out_at_80_columns() -> None:
    title = "Mall Cop on the Astral Plane Has Opinions About Saturn"
    line = _status_line(80, True, title, position="2/7")
    assert len(line) <= 80
    assert line.startswith(" ▸ PLAYING  0:12 / 1:56  2/7  Mall Cop")
    assert line.rstrip().endswith("q back")
    noted = _status_line(80, False, title, "ffplay cannot seek", "still")
    assert "0:12 / 1:56" in noted and "ffplay cannot seek" in noted and "q back" in noted
    assert "q back" in _status_line(12, True, title)


def test_a_long_note_gives_way_before_the_clock() -> None:
    line = _status_line(60, False, "Rain Has Teeth", "ffplay cannot seek; choose another movement")
    assert len(line) <= 60
    assert line.startswith(" ❚❚ PAUSED  0:12 / 1:56")
    assert line.rstrip().endswith("q back")


def test_status_line_never_overflows_and_always_offers_a_way_out() -> None:
    title = "Mall Cop on the Astral Plane Has Opinions About Saturn"
    for width in range(1, 140):
        for playing in (True, False):
            line = _status_line(width, playing, title, position="7/7")
            assert len(line) <= width, width
            if width < len("q back") + 1:
                assert line == "q back"[:width], width
            else:
                assert "q back" in line, width
            # State, clock, and way out fit together from 30 columns.
            if width >= 30:
                assert "0:12 / 1:56" in line, width


# --- playback loop -------------------------------------------------------------


class FakePlayer:
    """Stand-in for mpv: `time-pos` is the clock; records seeks and close."""

    def __init__(
        self,
        media: Path,
        offset: float,
        *,
        late_s: float,
        tick_s: float,
        exit_code: int | None = None,
    ) -> None:
        self.media = media
        self.offset = offset
        self.time_pos = offset + late_s
        self.tick_s = tick_s
        self.seeks: list[float] = []
        self.speeds: list[float] = []
        self.pauses: list[bool] = []
        self.closed = False
        self.proc = None if exit_code is None else SimpleNamespace(poll=lambda: exit_code)

    def get(self, name: str) -> Any:
        """Report `time-pos` like mpv IPC, advancing `tick_s` per read."""
        if name != "time-pos":
            return None
        value = self.time_pos
        self.time_pos += self.tick_s
        return value

    def seek(self, seconds: float) -> None:
        """Record an absolute seek and jump the clock there."""
        self.seeks.append(seconds)
        self.time_pos = seconds

    def set_pause(self, paused: bool) -> None:
        """Record the request; the clock does not stop."""
        self.pauses.append(paused)

    def set_speed(self, rate: float) -> None:
        """Record a shuttle speed; the clock does not change rate."""
        self.speeds.append(rate)

    def close(self) -> None:
        """Mark the player stopped."""
        self.closed = True


class _Pipe:
    """Readable fd with `fileno`, standing in for the TTY input."""

    def __init__(self, fd: int) -> None:
        self.fd = fd

    def fileno(self) -> int:
        return self.fd


class _Sink:
    """Output that keeps frames and queues scripted keys after given frames."""

    def __init__(
        self,
        write_fd: int,
        script: dict[int, Any],
        loading_seen: threading.Event | None = None,
    ) -> None:
        self.frames: list[str] = []
        self.write_fd = write_fd
        self.script = script
        self.loading_seen = loading_seen
        self.loading_count = 0

    def write(self, text: str) -> int:
        self.frames.append(text)
        assert isinstance(text, str)
        if self.loading_seen is not None and "Listening…" in text:
            self.loading_count += 1
            if self.loading_count >= 2:
                self.loading_seen.set()
        # The first write is the loading line, not a playback frame.
        keys = self.script.get(len(self.frames) - 1)
        if callable(keys):
            keys(self.write_fd)
        elif keys:
            os.write(self.write_fd, keys)
        return len(text)

    def flush(self) -> None:
        pass


def _play(
    tmp_path: Path,
    html: str,
    number: int,
    album: Album,
    keys: bytes,
    *,
    after_switch: bytes = b"",
    quit_after_frames: int | None = None,
    keys_after_frames: dict[int, Any] | None = None,
    motion: str = "full",
    late_s: float = 0.0,
    tick_s: float = 0.0,
    glyphs: str = "half",
    color_mode: str = "none",
    player_exit_code: int | None = None,
    loading_seen: threading.Event | None = None,
    queue: list[CatalogEntry] | None = None,
    on_theme: Any = None,
    palette: Any = None,
) -> tuple[list[FakePlayer], list[str]]:
    """Run `play_native` on a pipe preloaded with `keys`.

    `after_switch` is written when the second player starts: a quit in the
    same read as a track key returns before the switch. `keys_after_frames`
    maps a playback frame number (from 1) to keys queued once it is drawn.
    `late_s` starts only the first player that far into its movement.
    Returns the players and the frames written after the loading line.
    """
    entries = [CatalogEntry(album, track) for track in album.tracks]
    players: list[FakePlayer] = []
    read_fd, write_fd = os.pipe()
    os.write(write_fd, keys)
    script = dict(keys_after_frames or {})
    if quit_after_frames is not None:
        script[quit_after_frames] = script.get(quit_after_frames, b"") + b"q"
    sink = _Sink(write_fd, script, loading_seen)
    timed_out = threading.Event()

    def rescue() -> None:
        timed_out.set()
        os.write(write_fd, b"q")

    def factory(media: Path, offset: float) -> FakePlayer:
        late = late_s if not players else 0.0
        players.append(
            FakePlayer(media, offset, late_s=late, tick_s=tick_s, exit_code=player_exit_code)
        )
        if len(players) == 2 and after_switch:
            os.write(write_fd, after_switch)
        return players[-1]

    watchdog = threading.Timer(5.0, rescue)
    watchdog.start()
    try:
        result = play_native(
            entries[number - 1],
            entries,
            palette or builtin_palettes()[0],
            color_mode,
            motion=motion,
            input_stream=_Pipe(read_fd),
            output_stream=sink,
            glyphs=glyphs,
            cache_home=tmp_path,
            source=_gz(html),
            player_factory=factory,
            queue=queue,
            on_theme=on_theme,
        )
    finally:
        watchdog.cancel()
        os.close(read_fd)
        os.close(write_fd)
    assert not timed_out.is_set(), "playback ignored its keys; the watchdog quit it"
    assert result == "quit"
    return players, sink.frames[1:]


def test_playback_starts_the_selected_movement_and_q_stops_it(tmp_path: Path) -> None:
    players, _ = _play(tmp_path, _coupon_html(), 2, COUPON_ALBUM, b"q")
    assert [p.offset for p in players] == [77.5]
    assert players[0].closed


def test_comma_and_period_skip_relative_to_the_movement_in_a_shared_mix(tmp_path: Path) -> None:
    """Comma and period each move the media position by ten seconds from movement 2."""
    players, _ = _play(
        tmp_path,
        _coupon_html(),
        2,
        COUPON_ALBUM,
        b"",
        keys_after_frames={1: b",.", 3: b"q"},
        late_s=20,
    )
    assert players[0].seeks[:2] == [87.5, 97.5]


def test_n_and_p_step_through_per_movement_files(tmp_path: Path) -> None:
    forward, _ = _play(tmp_path, _forest_html(3), 2, FOREST_ALBUM, b"n", after_switch=b"q")
    back, _ = _play(tmp_path, _forest_html(3), 2, FOREST_ALBUM, b"p", after_switch=b"q")
    assert [p.media.read_bytes() for p in forward] == [b"TWO", b"THREE"]
    assert [p.media.read_bytes() for p in back] == [b"TWO", b"ONE"]
    assert all(p.closed for p in forward + back)


def test_arrow_keys_step_through_per_movement_files(tmp_path: Path) -> None:
    forward, _ = _play(tmp_path, _forest_html(3), 2, FOREST_ALBUM, b"\x1b[C", after_switch=b"q")
    back, _ = _play(tmp_path, _forest_html(3), 2, FOREST_ALBUM, b"\x1b[D", after_switch=b"q")
    assert [p.media.read_bytes() for p in forward] == [b"TWO", b"THREE"]
    assert [p.media.read_bytes() for p in back] == [b"TWO", b"ONE"]


def test_p_at_a_movement_end_goes_back_not_forward(tmp_path: Path) -> None:
    """Auto-advance must not override a key the listener pressed."""
    players, _ = _play(
        tmp_path, _forest_html(3), 2, FOREST_ALBUM, b"p", after_switch=b"q", late_s=1000.0
    )
    assert [p.media.read_bytes() for p in players] == [b"TWO", b"ONE"]


def test_previous_movement_is_not_skipped_by_a_stale_position(tmp_path: Path) -> None:
    """`p` from Coupon's second movement lands on the first and stays there.

    The second movement's clock reads 77.5 s into the shared mix, exactly the
    first movement's length; judging the new movement by it would skip on.
    """
    players, _ = _play(tmp_path, _coupon_html(), 2, COUPON_ALBUM, b"p", after_switch=b"q")
    assert [p.offset for p in players] == [77.5, 0.0]


def test_p_holds_when_the_new_movement_clock_is_stale(tmp_path: Path) -> None:
    """A fresh movement's stale clock must not end it at once (issue #7).

    After `p` opens the previous movement, the new player's first position
    reading can still carry the previous movement's clock (mpv seek
    settling). If that stale reading is already past the new movement's end,
    judging the new movement by it would auto-advance immediately, and
    repeated advances wrap to track 1. The player must hold the new movement
    while the seek settles.
    """
    entries = [CatalogEntry(COUPON_ALBUM, track) for track in COUPON_ALBUM.tracks]
    players: list[FakePlayer] = []
    read_fd, write_fd = os.pipe()
    # `p` after a few frames, then `q` soon after so the run ends inside the
    # settle window.
    sink = _Sink(write_fd, {4: b"p", 7: b"q"})
    timed_out = threading.Event()

    def rescue() -> None:
        timed_out.set()
        os.write(write_fd, b"q")

    def factory(media: Path, offset: float) -> FakePlayer:
        # First player: movement 2 (offset 77.5), honest clock. Second
        # player: movement 1 (offset 0) whose clock reports 1000 s, far past
        # movement 1's 77.5 s length, as a not-yet-settled seek would.
        late = 1000.0 if players else 0.0
        players.append(FakePlayer(media, offset, late_s=late, tick_s=0.0))
        return players[-1]

    watchdog = threading.Timer(5.0, rescue)
    watchdog.start()
    try:
        result = play_native(
            entries[1],
            entries,
            builtin_palettes()[0],
            "none",
            motion="full",
            input_stream=_Pipe(read_fd),
            output_stream=sink,
            glyphs="half",
            cache_home=tmp_path,
            source=_gz(_coupon_html()),
            player_factory=factory,
        )
    finally:
        watchdog.cancel()
        os.close(read_fd)
        os.close(write_fd)
    assert not timed_out.is_set(), "playback ignored its keys; the watchdog quit it"
    assert result == "quit"
    # Movement 2, then movement 1, and it stays there: the stale clock must
    # not auto-advance it onward (which would wrap back toward track 1).
    assert [p.offset for p in players] == [77.5, 0.0]


def _pictures(frames: list[str]) -> list[tuple[str, ...]]:
    """Interpret cursor writes into the consumer's canvas, retaining skipped rows."""
    grid = [[" "] * 80 for _ in range(24)]
    pictures = []
    token = re.compile(r"\x1b\[([0-9;?]*)([A-Za-z])|([^\x1b]+)")
    for frame in frames:
        row = col = 0
        for match in token.finditer(frame):
            if match[2] == "H":
                fields = match[1].split(";")
                row = int(fields[0] or 1) - 1
                col = int(fields[1] or 1) - 1 if len(fields) > 1 else 0
            elif match[3]:
                for char in match[3]:
                    if char == "\r":
                        col = 0
                    elif char == "\n":
                        row += 1
                    elif 0 <= row < 24 and 0 <= col < 80:
                        grid[row][col] = char
                        col += 1
        pictures.append(tuple("".join(line) for line in grid[:-2]))
    return pictures


@pytest.mark.parametrize(
    ("motion", "keys", "held"),
    [("full", b"", False), ("still", b"", True), ("full", b"m", True)],
    ids=["full-moves", "still-holds", "m-holds"],
)
def test_motion_modes_hold_or_move_the_picture(
    tmp_path: Path, motion: str, keys: bytes, held: bool
) -> None:
    _, frames = _play(
        tmp_path,
        _forest_html(),
        1,
        FOREST_ALBUM,
        keys,
        quit_after_frames=3,
        motion=motion,
        tick_s=7.0,
    )
    pictures = _pictures(frames)
    assert (pictures[1] == pictures[2]) is held


def test_leaving_still_rejoins_the_audio_clock(tmp_path: Path) -> None:
    """Hold for two frames, release: frame 4 matches plain full motion's."""
    _, plain = _play(
        tmp_path, _forest_html(), 1, FOREST_ALBUM, b"", quit_after_frames=4, tick_s=7.0
    )
    _, toggled = _play(
        tmp_path,
        _forest_html(),
        1,
        FOREST_ALBUM,
        b"",
        keys_after_frames={1: b"m", 3: b"m", 4: b"q"},
        tick_s=7.0,
    )
    held = _pictures(toggled)
    assert held[1] == held[2]
    assert held[3] == _pictures(plain)[3]
    assert held[3] != held[2]


# --- players -----------------------------------------------------------------


def _spawn_sleeper(monkeypatch: pytest.MonkeyPatch) -> list[subprocess.Popen[bytes]]:
    """Make the players launch `sleep 30` instead of mpv/ffplay."""
    real = subprocess.Popen
    spawned: list[subprocess.Popen[bytes]] = []

    def fake(_args: list[str], **kwargs: Any) -> subprocess.Popen[bytes]:
        spawned.append(real(["sleep", "30"], **kwargs))
        return spawned[-1]

    monkeypatch.setattr("clangor_visualis_machina.native.subprocess.Popen", fake)
    return spawned


def _state(pid: int) -> str:
    """Linux process state letter from /proc (T = stopped)."""
    return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0]


@pytest.mark.skipif(not Path("/proc/self/stat").exists(), reason="needs Linux /proc")
def test_ffplay_pause_stops_the_audio_process(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Ffplay has no pause input here, so pause must stop the process itself."""
    spawned = _spawn_sleeper(monkeypatch)
    player = Ffplay(tmp_path / "a.mp3", 0.0)
    pid = spawned[0].pid
    try:
        player.set_pause(True)
        deadline = time.monotonic() + 2.0
        while _state(pid) != "T" and time.monotonic() < deadline:
            time.sleep(0.01)
        assert _state(pid) == "T"
        player.set_pause(False)
        deadline = time.monotonic() + 2.0
        while _state(pid) == "T" and time.monotonic() < deadline:
            time.sleep(0.01)
        assert _state(pid) != "T"
        player.set_pause(True)
    finally:
        player.close()
    # A stopped child still ends on SIGTERM rather than waiting out the kill.
    assert spawned[0].returncode == -signal.SIGTERM


def test_nonzero_audio_process_exit_is_reported_before_auto_advance(tmp_path: Path) -> None:
    """A failed player reports an error instead of silently cycling the album."""
    with pytest.raises(NativeError, match="audio player exited with status 1"):
        _play(
            tmp_path,
            _forest_html(),
            1,
            FOREST_ALBUM,
            b"",
            player_exit_code=1,
        )


def test_sigterm_during_mpv_startup_leaves_no_child(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    spawned = _spawn_sleeper(monkeypatch)
    real_sleep = time.sleep
    fired: list[bool] = []

    def interrupted(seconds: float) -> None:
        # The first wait for mpv's socket is where SIGTERM lands; later
        # sleeps (subprocess's own waits) must behave normally.
        if not fired:
            fired.append(True)
            raise _PlayerTerminatedError
        real_sleep(seconds)

    monkeypatch.setattr("clangor_visualis_machina.native.time.sleep", interrupted)
    with pytest.raises(_PlayerTerminatedError):
        Mpv(tmp_path / "a.mp3", 0.0)
    assert spawned[0].poll() is not None


def test_missing_players_raise_a_listener_facing_error(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr("clangor_visualis_machina.native._mpv_available", lambda: False)
    monkeypatch.setattr("clangor_visualis_machina.native._ffplay_available", lambda: False)
    with pytest.raises(NativeError, match="install mpv or ffplay"):
        _player_for(tmp_path / "a.mp3", 0.0)


def test_movement_signals_share_analysis_and_cache_score(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """One mix is analyzed with all movement hints; views reset the time base."""
    import numpy as np

    from clangor_visualis_machina.native import NativeAlbum, TrackData

    audio = tmp_path / "mix.mp3"
    native = NativeAlbum(
        (
            TrackData(audio, 0, score={"bpm": 120, "duration": 1}),
            TrackData(audio, 1, score={"bpm": 150, "duration": 2}),
        ),
        "coupon",
    )
    analyzed = analyze(np.zeros((3 * 22050, 2), dtype=np.float32))
    calls = []

    def load(path, segments):
        calls.append((path, segments))
        return analyzed

    monkeypatch.setattr("clangor_visualis_machina.native.load_features", load)
    first = movement_signals(native, 0)
    second = movement_signals(native, 1)
    assert movement_signals(native, 1) is second
    assert first[0].duration_s == 1
    assert second[0].duration_s == 2
    assert second[0].sample(0).travel == 0
    assert second[1].bpm == 150
    assert calls == [(audio, [Segment(0, 1, 120), Segment(1, 3, 150)])]
    assert second[1].recent("unknown", 0, 1).dtype == NOTE


def test_movement_signals_cache_audio_error_without_losing_score(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from clangor_visualis_machina.native import NativeAlbum, TrackData

    calls = []

    def fail(path, segments):
        calls.append(path)
        raise AudioError("ffmpeg missing")

    monkeypatch.setattr("clangor_visualis_machina.native.load_features", fail)
    native = NativeAlbum((TrackData(tmp_path / "audio.mp3", score={"bpm": 84}),), "aquatic")
    features, score = movement_signals(native, 0)
    assert features is None and score.bpm == 84
    assert movement_signals(native, 0) == (features, score)
    assert len(calls) == 1


def test_frames_are_single_sync_wrapped_writes_without_canvas_clear(tmp_path: Path) -> None:
    """Incremental canvas rows and transport arrive inside one synchronized write."""
    _, frames = _play(
        tmp_path, _forest_html(), 1, FOREST_ALBUM, b"", quit_after_frames=3, tick_s=0.1
    )
    for frame in frames:
        assert frame.startswith("\x1b[?2026h")
        assert frame.endswith("\x1b[?2026l")
        assert frame.count("\x1b[?2026h") == 1
        assert "\x1b[J" not in frame and "\x1b[2J" not in frame
        assert not re.search(r"\x1b\[[0-9;]*m", frame)


@pytest.mark.parametrize("pause_key", [b" ", b"k"])
def test_pause_key_holds_display_even_if_player_clock_advances(
    tmp_path: Path, pause_key: bytes
) -> None:
    """Space and k hold the last pixels, rather than merely freezing geometric tau."""
    _, frames = _play(
        tmp_path,
        _forest_html(),
        1,
        FOREST_ALBUM,
        b"",
        keys_after_frames={1: pause_key, 3: b"q"},
        tick_s=7,
    )
    pictures = _pictures(frames)
    assert pictures[0] == pictures[1] == pictures[2]
    assert "PAUSED" in frames[1]


def test_paused_tier_redraw_reuses_the_captured_visual_clock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A held tier change redraws at the displayed instant, not before its visual lead."""
    from clangor_visualis_machina import native

    real_stage = native.Stage
    clocks: list[tuple[float, float]] = []

    class RecordingStage:
        def __init__(self, *args, **kwargs):
            self.stage = real_stage(*args, **kwargs)

        def __getattr__(self, name):
            return getattr(self.stage, name)

        def frame(self, t, tau, *, motion, **overlay):
            clocks.append((t, tau))
            return self.stage.frame(t, tau, motion=motion, **overlay)

    monkeypatch.setattr(native, "Stage", RecordingStage)
    _play(
        tmp_path,
        _forest_html(),
        1,
        FOREST_ALBUM,
        b"",
        keys_after_frames={1: b" ", 2: b"g"},
        quit_after_frames=4,
        tick_s=0.5,
    )
    assert len(clocks) == 2
    assert clocks[0] == clocks[1]


def test_g_cycles_tier_and_explicit_tier_overrides_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The actual consumer sees the tier selection and its runtime replacement.

    At 80 columns the status row gives the tier's room to the `? keys` hint, so
    this runs at 100 columns, where the scene label shows in full.
    """
    monkeypatch.setenv("AAV_GLYPHS", "invalid-but-ignored-by-explicit")
    monkeypatch.setattr("clangor_visualis_machina.native._size", lambda _fd: (100, 24))
    _, frames = _play(
        tmp_path,
        _forest_html(),
        1,
        FOREST_ALBUM,
        b"g",
        quit_after_frames=2,
        glyphs="half",
    )
    assert "half" in frames[0]
    assert "braille" in frames[1]
    assert _pictures(frames)[0] != _pictures(frames)[1]


def test_auto_tier_honors_environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Native auto selects AAV_GLYPHS before consulting the terminal hint."""
    monkeypatch.setenv("AAV_GLYPHS", "ascii")
    monkeypatch.setattr("clangor_visualis_machina.native._size", lambda _fd: (100, 24))
    _, frames = _play(tmp_path, _forest_html(), 1, FOREST_ALBUM, b"q", glyphs="auto")
    assert "ascii" in frames[0]


def test_analysis_failure_is_visible_and_audio_still_starts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A quiet scene is an explicit degraded mode, not fabricated live analysis."""

    def fail(*_args):
        raise AudioError("ffmpeg unavailable")

    monkeypatch.setattr("clangor_visualis_machina.native.load_features", fail)
    players, frames = _play(tmp_path, _forest_html(), 1, FOREST_ALBUM, b"q")
    assert players[0].closed
    assert "analysis unavailable" in frames[0]
    assert any(char.strip() for row in _pictures(frames)[0] for char in row)


def test_output_boundary_writes_utf8_bytes_to_binary_buffer() -> None:
    """Text streams decode explicitly; a real TextIOWrapper uses its byte buffer."""
    import io

    buffer = io.BytesIO()
    stream = io.TextIOWrapper(buffer, encoding="utf-8")
    payload = "─ mosaic".encode()
    _write_output(stream, payload)
    assert buffer.getvalue() == payload


def test_output_boundary_rejects_short_writes() -> None:
    """Transport errors must propagate instead of silently losing half a frame."""

    class Short:
        def write(self, value):
            return len(value) - 1

        def flush(self):
            pass

    with pytest.raises(OSError, match="short terminal"):
        _write_output(Short(), b"frame")


def test_analysis_is_single_flight_across_simultaneous_movements(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A next-movement prefetch and foreground open share one cache publication."""
    from clangor_visualis_machina.native import NativeAlbum, TrackData

    entered = threading.Event()
    release = threading.Event()
    features = analyze(np.zeros((2205, 2), dtype=np.float32))
    calls = []

    def load(*_args):
        calls.append(True)
        entered.set()
        assert release.wait(2)
        return features

    monkeypatch.setattr("clangor_visualis_machina.native.load_features", load)
    album = NativeAlbum((TrackData(tmp_path / "mix.mp3"),) * 2, "coupon")
    first = threading.Thread(target=movement_signals, args=(album, 0))
    second = threading.Thread(target=movement_signals, args=(album, 1))
    first.start()
    assert entered.wait(2)
    second.start()
    release.set()
    first.join(2)
    second.join(2)
    assert not first.is_alive() and not second.is_alive()
    assert len(calls) == 1


def test_seeking_updates_a_held_picture(tmp_path: Path) -> None:
    """Still mode holds between seeks, but a successful seek captures a new instant."""
    _, frames = _play(
        tmp_path,
        _forest_html(),
        1,
        FOREST_ALBUM,
        b"",
        keys_after_frames={1: b".", 3: b"q"},
        motion="still",
    )
    pictures = _pictures(frames)
    assert pictures[0] != pictures[1]
    assert pictures[1] == pictures[2]


def test_changing_speed_while_paused_keeps_the_held_picture(tmp_path: Path) -> None:
    """A speed change is not a seek: a paused picture stays exactly as it was."""
    _, frames = _play(
        tmp_path,
        _forest_html(),
        1,
        FOREST_ALBUM,
        b"",
        keys_after_frames={2: b" ", 4: b"l", 6: b"j", 8: b"q"},
        tick_s=0.25,
    )
    pictures = _pictures(frames)
    assert pictures[0] != pictures[2]
    assert len(set(pictures[3:])) == 1


def test_large_terminal_applies_tier_budget(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The native caller budgets the actual canvas, not just the detection default."""
    monkeypatch.setattr("clangor_visualis_machina.native._size", lambda _fd: (300, 80))
    _, frames = _play(tmp_path, _forest_html(), 1, FOREST_ALBUM, b"q", glyphs="octant")
    assert "quadrant" in frames[0]


@pytest.mark.parametrize("size", [(1, 1), (12, 4), (40, 10)])
@pytest.mark.parametrize("mode", ["truecolor", "256", "none"])
def test_small_terminal_frames_keep_exit_and_valid_color_transport(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, size: tuple[int, int], mode: str
) -> None:
    """Native output remains drawable across short/narrow grids and color modes."""
    monkeypatch.setattr("clangor_visualis_machina.native._size", lambda _fd: size)
    _, frames = _play(tmp_path, _forest_html(), 1, FOREST_ALBUM, b"q", color_mode=mode)
    assert frames[0].startswith("\x1b[?2026h")
    assert frames[0].endswith("\x1b[?2026l")
    if size[0] >= 12:
        assert "q back" in frames[0]
    if mode == "none":
        assert not re.search(r"\x1b\[[0-9;]*m", frames[0])


def test_background_analysis_never_delays_quit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The next movement can remain in analysis after the audio controller closes."""
    started = threading.Event()
    release = threading.Event()
    finished = threading.Event()
    features = analyze(np.zeros((2205, 2), dtype=np.float32))
    calls = []

    def load(*_args):
        calls.append(True)
        if len(calls) > 1:
            started.set()
            assert release.wait(3)
            finished.set()
        return features

    monkeypatch.setattr("clangor_visualis_machina.native.load_features", load)
    try:
        players, _ = _play(tmp_path, _forest_html(), 1, FOREST_ALBUM, b"", quit_after_frames=2)
        assert started.wait(1)
        assert players[0].closed
        assert not finished.is_set()
    finally:
        release.set()
        assert finished.wait(2)


def test_quit_remains_responsive_while_foreground_analysis_waits_for_prefetch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A cold-cache n press still accepts q while serialized analysis is busy."""
    prefetch_waiting = threading.Event()
    loading_line = threading.Event()
    release = threading.Event()
    prefetch_timed_out = threading.Event()
    calls = []
    features = analyze(np.zeros((2205, 2), dtype=np.float32))

    def load(*_args):
        calls.append(True)
        if len(calls) == 2:
            prefetch_waiting.set()
            if not release.wait(2):
                prefetch_timed_out.set()
        return features

    monkeypatch.setattr("clangor_visualis_machina.native.load_features", load)

    def switch_then_quit(write_fd):
        os.write(write_fd, b"n")

        def quit_when_loading_line():
            if prefetch_waiting.wait(2):
                loading_line.wait(0.5)
                os.write(write_fd, b"q")

        threading.Thread(target=quit_when_loading_line, daemon=True).start()

    start = time.monotonic()
    try:
        players, _ = _play(
            tmp_path,
            _forest_html(),
            1,
            FOREST_ALBUM,
            b"",
            keys_after_frames={1: switch_then_quit},
            loading_seen=loading_line,
        )
        elapsed = time.monotonic() - start
    finally:
        release.set()
        deadline = time.monotonic() + 2
        while (
            any(
                thread.name in {"aav-analysis", "aav-current-analysis"} and thread.is_alive()
                for thread in threading.enumerate()
            )
            and time.monotonic() < deadline
        ):
            time.sleep(0.01)
    assert prefetch_waiting.is_set()
    assert loading_line.is_set()
    assert elapsed < 1.0
    assert not prefetch_timed_out.is_set()
    assert players[0].closed


def test_section_and_rail_are_visible_in_transport(tmp_path: Path) -> None:
    """The source score reaches listener-visible section text and a section tick."""
    _, frames = _play(tmp_path, _forest_html(), 1, FOREST_ALBUM, b"q")
    assert "Ground" in frames[0]
    rail = _replay(frames[:1], 80, 24).display[22]
    # The second section starts halfway through the 60 s movement: column 40.
    assert rail[40] == "┴"
    assert set(rail[:40] + rail[41:]) <= {"─", "━", "╸"}


@pytest.mark.parametrize(
    ("motion", "cost_s", "expected_s"),
    [("full", 0.01, 1 / 24 - 0.01), ("still", 0.01, 0.19), ("full", 0.1, 0)],
)
def test_frame_deadlines_drop_slow_work_without_queued_catchup(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    motion: str,
    cost_s: float,
    expected_s: float,
) -> None:
    """Each loop subtracts only this frame's measured cost from its own cadence."""
    from types import SimpleNamespace

    ticks = iter(index * cost_s for index in range(20))
    monkeypatch.setattr(
        "clangor_visualis_machina.native.time", SimpleNamespace(monotonic=lambda: next(ticks))
    )
    import select

    real_select = select.select
    waits = []

    def observe(read, write, error, timeout):
        waits.append(timeout)
        return real_select(read, write, error, timeout)

    monkeypatch.setattr("clangor_visualis_machina.native.select.select", observe)
    _play(
        tmp_path,
        _forest_html(),
        1,
        FOREST_ALBUM,
        b"",
        quit_after_frames=2,
        motion=motion,
        tick_s=0.1,
    )
    assert waits == pytest.approx([expected_s, expected_s])


# --- album cover panel ---------------------------------------------------------

_SYNC_MARK = re.compile(r"\x1b\[\?2026[hl]")
_SGR_SEQUENCE = re.compile(r"\x1b\[[0-9;]*m")
_CATALOG_POCKET = next(album for album in ALBUMS if album.asset == POCKET)
# The catalog's A-02 record lists six movements; the playback harness replays two, so the
# real cover rides on a two-movement album.
POCKET_ALBUM = dataclasses.replace(_album(POCKET, (0.0, 60.0), 120.0), cover=_CATALOG_POCKET.cover)


def _replay(frames: list[str], width: int, height: int) -> pyte.Screen:
    """Feed the frames, in order, to a terminal of the given size."""
    screen = pyte.Screen(width, height)
    stream = pyte.Stream(screen)
    for frame in frames:
        stream.feed(_SYNC_MARK.sub("", frame))
    return screen


def _painted(screen: pyte.Screen, rows: range, cols: range) -> int:
    """Count cells in the box that show a glyph or carry a color."""
    return sum(
        1
        for row in rows
        for col in cols
        if screen.buffer[row][col].data != " "
        or screen.buffer[row][col].fg != "default"
        or screen.buffer[row][col].bg != "default"
    )


def _glyphs(screen: pyte.Screen, rows: range, cols: range) -> str:
    """Return the characters in the box, row by row."""
    return "".join(screen.buffer[row][col].data for row in rows for col in cols)


def _assert_playback_cover(screen: pyte.Screen, width: int, height: int) -> None:
    plan, row_count = nowplaying.playback_layout(width, height, 2.0, 1.0, fullscreen=False)
    cover = plan.cover
    assert cover is not None
    image_rows = range(cover.top - 1, cover.top - 1 + cover.rows)
    image_cols = range(cover.left, cover.left + cover.cols)
    assert _painted(screen, image_rows, image_cols) == cover.rows * cover.cols
    stage_rows = range(plan.stage_top - 1, plan.stage_top - 1 + row_count)
    stage_cols = range(plan.stage_left, plan.stage_left + plan.stage_cols)
    assert _painted(screen, stage_rows, stage_cols) == row_count * plan.stage_cols
    assert not screen.display[height - 3].strip()


def test_shuffled_album_change_keeps_the_new_cover_and_stage_frames(tmp_path, monkeypatch):
    def extract(asset, cache, source=None):
        return extract_album(asset, cache, source if source is not None else _gz(_pocket_html(2)))

    monkeypatch.setattr("clangor_visualis_machina.native.extract_album", extract)
    queue = [CatalogEntry(album, album.tracks[0]) for album in (FOREST_ALBUM, POCKET_ALBUM)]
    players, frames = _play(
        tmp_path,
        _forest_html(3),
        1,
        FOREST_ALBUM,
        b"",
        keys_after_frames={2: b"n", 8: b"q"},
        color_mode="truecolor",
        queue=queue,
    )
    assert len(players) == 2
    screen = _replay(frames, 80, 24)
    assert screen.display[0].count("╭") == 2
    _assert_playback_cover(screen, 80, 24)


def test_a02_shows_its_framed_captioned_cover_left_of_the_stage_in_color(tmp_path: Path) -> None:
    _, frames = _play(
        tmp_path, _pocket_html(2), 1, POCKET_ALBUM, b"", quit_after_frames=2, color_mode="truecolor"
    )
    screen = _replay(frames, 80, 24)
    _assert_playback_cover(screen, 80, 24)
    assert screen.display[0][0] == "╭"
    assert any(POCKET_ALBUM.title in row for row in screen.display[:22])
    assert any(POCKET_ALBUM.artist in row for row in screen.display[:22])
    assert "PLAYING" in screen.display[23]


def test_a02_cover_is_glyphs_only_without_color(tmp_path: Path) -> None:
    _, frames = _play(tmp_path, _pocket_html(2), 1, POCKET_ALBUM, b"", quit_after_frames=2)
    assert not any(_SGR_SEQUENCE.search(frame) for frame in frames)
    screen = _replay(frames, 80, 24)
    assert _glyphs(screen, range(1, 17), range(2, 34)).strip()
    assert screen.display[0][0] == "+"
    assert "PLAYING" in screen.display[23]


def test_linux_console_tier_draws_the_cover_in_ascii(tmp_path: Path) -> None:
    _, frames = _play(
        tmp_path, _pocket_html(2), 1, POCKET_ALBUM, b"", quit_after_frames=2, glyphs="ascii"
    )
    screen = _replay(frames, 80, 24)
    panel = _glyphs(screen, range(1, 17), range(2, 34))
    assert panel.strip()
    assert all(ord(char) < 128 for char in panel)


def test_albums_without_a_cover_keep_the_full_width_stage(tmp_path: Path) -> None:
    _, frames = _play(
        tmp_path, _forest_html(3), 1, FOREST_ALBUM, b"", quit_after_frames=2, color_mode="truecolor"
    )
    screen = _replay(frames, 80, 24)
    assert screen.display[0].count("╭") == 1
    assert _painted(screen, range(1, 20), range(1, 79)) == 19 * 78
    assert not screen.display[21].strip()


def test_resizing_the_panel_leaves_no_stale_pixels(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[int] = []

    def size(_fd: int) -> tuple[int, int]:
        calls.append(len(calls))
        return (80, 24) if len(calls) <= 3 else (100, 24)

    monkeypatch.setattr("clangor_visualis_machina.native._size", size)
    _, frames = _play(
        tmp_path, _pocket_html(2), 1, POCKET_ALBUM, b"", quit_after_frames=8, color_mode="truecolor"
    )
    assert len(calls) >= 4, "the widening must happen before the quit"
    screen = _replay(frames, 100, 24)
    _assert_playback_cover(screen, 100, 24)
    assert any(POCKET_ALBUM.title in row for row in screen.display[:22])
    assert "PLAYING" in screen.display[23]


@pytest.mark.parametrize(
    ("key", "expected_title"),
    [(b"n", POCKET_ALBUM.tracks[1].title), (b"g", POCKET_ALBUM.tracks[0].title)],
)
def test_cover_remains_visible_after_movement_and_tier_changes(
    tmp_path: Path, key: bytes, expected_title: str
) -> None:
    _, frames = _play(
        tmp_path,
        _pocket_html(2),
        1,
        POCKET_ALBUM,
        b"",
        keys_after_frames={1: key, 6: b"q"},
        color_mode="truecolor",
        glyphs="half",
    )
    screen = _replay(frames, 80, 24)
    assert expected_title in screen.display[23]
    _assert_playback_cover(screen, 80, 24)


def test_a_cover_that_fails_verification_is_omitted_with_a_note(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refuse(asset: str, sha256: str) -> np.ndarray:
        raise ArtworkError(f"{asset} does not match the approved SHA-256 {sha256}")

    monkeypatch.setattr("clangor_visualis_machina.native.load_cover", refuse)
    _, frames = _play(tmp_path, _pocket_html(2), 1, POCKET_ALBUM, b"", quit_after_frames=2)
    screen = _replay(frames, 80, 24)
    assert screen.display[0].count("+") == 2
    assert "cover art unavailable" in screen.display[23]


def test_cover_layout_keeps_the_stage_share_and_drops_the_panel_when_small() -> None:
    plan = layout(80, 22, 2.0, 1.0)
    panel = plan.cover
    assert (panel.top, panel.left, panel.cols, panel.rows) == (2, 2, 32, 16)
    assert (plan.stage_left, plan.stage_cols) == (36, 44)
    assert plan.caption == Panel(top=19, left=2, cols=32, rows=2)
    assert layout(80, 22, 2.0, None).cover is None
    # Too short for a caption: the cover keeps its rows and the caption goes first.
    short = layout(80, 8, 2.0, 1.0)
    assert short.cover is not None and short.cover.rows == 8 and short.caption is None
    for width, rows in ((40, 22), (80, 5)):
        small = layout(width, rows, 2.0, 1.0)
        assert small.cover is None
        assert (small.stage_left, small.stage_cols) == (0, width)


def test_each_movement_opens_with_a_title_card_over_the_stage(tmp_path: Path) -> None:
    _, frames = _play(
        tmp_path, _pocket_html(2), 1, POCKET_ALBUM, b"", quit_after_frames=2, color_mode="truecolor"
    )
    screen = _replay(frames, 80, 24)
    assert "MOVEMENT 1 OF 2" in screen.display[17][35:]
    assert POCKET_ALBUM.tracks[0].title in screen.display[18][35:]
    _assert_playback_cover(screen, 80, 24)


def test_an_expired_title_card_restores_the_picture_beneath_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def still_screen(card_s: float) -> pyte.Screen:
        monkeypatch.setattr(nowplaying, "TITLE_CARD_S", card_s)
        _, frames = _play(
            tmp_path / str(card_s),
            _pocket_html(2),
            1,
            POCKET_ALBUM,
            b"",
            quit_after_frames=12,
            motion="still",
            color_mode="truecolor",
        )
        if card_s:
            first = "".join(_replay(frames[:1], 80, 24).display)
            assert "MOVEMENT 1 OF 2" in first, "the card must show first"
        return _replay(frames, 80, 24)

    expired, never = still_screen(0.1), still_screen(0.0)
    assert not any("MOVEMENT" in row for row in expired.display[:22])
    # Text and scrim both gone: the held picture matches a run that never had a card.
    for row in range(22):
        for col in range(36, 80):
            got, want = expired.buffer[row][col], never.buffer[row][col]
            assert (got.data, got.fg, got.bg) == (want.data, want.fg, want.bg), (row, col)


# --- speed shuttle, themes, and the controls guide --------------------------------


def test_shuttle_cycles_forward_and_reverse_speeds() -> None:
    """l: 1x, 2x, 4x, 1x; j: rewind 1x, 2x, 4x, 1x; each key leaves the other's mode."""
    forward = [1.0]
    for _ in range(3):
        forward.append(shuttle(forward[-1], "l"))
    assert forward == [1.0, 2.0, 4.0, 1.0]
    reverse = [shuttle(1.0, "j")]
    for _ in range(3):
        reverse.append(shuttle(reverse[-1], "j"))
    assert reverse == [-1.0, -2.0, -4.0, -1.0]
    assert shuttle(4.0, "j") == -1.0
    assert shuttle(-4.0, "l") == 1.0


def test_l_steps_the_audio_player_through_2x_4x_and_back(tmp_path: Path) -> None:
    """Each l changes the player's speed and names it in the transport."""
    players, frames = _play(
        tmp_path,
        _forest_html(),
        1,
        FOREST_ALBUM,
        b"",
        keys_after_frames={1: b"l", 3: b"l", 5: b"l", 7: b"q"},
        late_s=20,
    )
    assert players[0].speeds == [2.0, 4.0, 1.0]
    text = "".join(frames)
    assert "2x FAST" in text and "4x FAST" in text
    assert "▸ PLAYING" in frames[-1]


def test_j_rewinds_silently_and_l_resumes_where_the_rewind_stopped(tmp_path: Path) -> None:
    """Rewind pauses the audio and runs the clock back; l seeks there and plays at 1x."""
    players, frames = _play(
        tmp_path,
        _forest_html(),
        1,
        FOREST_ALBUM,
        b"",
        keys_after_frames={1: b"j", 6: b"l", 8: b"q"},
        late_s=30,
    )
    player = players[0]
    assert player.pauses[:2] == [True, False]
    assert "1x REWIND" in "".join(frames)
    assert player.speeds[-1] == 1.0
    # The movement starts at 0 s in its own file, so the seek is the rewound position.
    assert len(player.seeks) == 1
    assert 29.0 < player.seeks[0] < 30.0


def test_rewinding_to_the_start_resumes_normal_play(tmp_path: Path) -> None:
    """Reaching the movement start while rewinding seeks to 0 and plays at 1x."""
    players, frames = _play(
        tmp_path,
        _forest_html(),
        1,
        FOREST_ALBUM,
        b"",
        keys_after_frames={1: b"jjj", 12: b"q"},
        late_s=0.05,
    )
    assert players[0].seeks == [0.0]
    assert players[0].pauses[-1] is False
    assert "Back at the start" in "".join(frames)


def test_a_player_without_speed_control_explains_itself(tmp_path: Path) -> None:
    """A player that cannot change speed keeps playing at 1x and says why."""

    class Fixed(FakePlayer):
        set_speed = None

    read_fd, write_fd = os.pipe()
    album = FOREST_ALBUM
    entries = [CatalogEntry(album, track) for track in album.tracks]
    sink = _Sink(write_fd, {1: b"l", 3: b"q"})
    try:
        play_native(
            entries[0],
            entries,
            builtin_palettes()[0],
            "none",
            input_stream=_Pipe(read_fd),
            output_stream=sink,
            glyphs="half",
            cache_home=tmp_path,
            source=_gz(_forest_html()),
            player_factory=lambda media, offset: Fixed(media, offset, late_s=0, tick_s=0),
        )
    finally:
        os.close(read_fd)
        os.close(write_fd)
    assert "cannot change speed" in "".join(sink.frames)
    assert "FAST" not in "".join(sink.frames)


def test_t_asks_for_the_next_theme_and_restyles_the_timeline(tmp_path: Path) -> None:
    """T calls the library's theme callback; the rail switches to the theme's glyphs."""
    calls: list[str] = []

    def next_theme():
        calls.append("t")
        return theme_palette("plain")

    _, frames = _play(
        tmp_path,
        _forest_html(),
        1,
        FOREST_ALBUM,
        b"",
        keys_after_frames={1: b"t", 3: b"q"},
        on_theme=next_theme,
        late_s=20,
    )
    assert calls == ["t"]
    assert "[=" not in frames[0]
    assert "[=" in frames[-1] and "Theme: plain terminal" in frames[-1]


def test_question_mark_shows_the_controls_and_any_key_closes_them(tmp_path: Path) -> None:
    """? draws the playback controls; the next key closes them without acting."""
    players, frames = _play(
        tmp_path,
        _forest_html(),
        1,
        FOREST_ALBUM,
        b"",
        keys_after_frames={1: b"?", 3: b"l", 5: b"q"},
        late_s=20,
    )
    assert "PLAYBACK CONTROLS" in frames[2]
    assert "PLAYBACK CONTROLS" not in frames[-1]
    assert players[0].speeds == []


def test_status_clicks_map_to_their_keys() -> None:
    """The state label pauses and every hint segment sends its own key."""
    parts = nowplaying.status_parts(
        120,
        playing=True,
        clock="0:00 / 1:00",
        position="",
        title="T",
        scene="s",
        motion="full",
        note="",
    )
    text = "".join(value for value, _ in parts)
    assert nowplaying.status_click(parts, text.index("PLAYING")) == " "
    for label, key in (
        ("j/l speed", "l"),
        ("t theme", "t"),
        ("tab play along", "tab"),
        ("? keys", "?"),
        ("q back", "q"),
    ):
        assert nowplaying.status_click(parts, text.index(label) + 1) == key
    assert nowplaying.status_click(parts, text.index("0:00")) is None


def test_play_along_status_clicks_pause_change_movement_and_leave() -> None:
    """While playing along the hints still click: space, the arrows, and Tab to leave."""
    parts = nowplaying.status_parts(
        120,
        playing=True,
        clock="0:00 / 1:00",
        position="",
        title="T",
        scene="s",
        motion="full",
        note="",
        playalong=True,
    )
    text = "".join(value for value, _ in parts)
    for label, key in (("space pause", " "), ("←/→ track", "right"), ("tab leave", "tab")):
        assert nowplaying.status_click(parts, text.index(label) + 1) == key


def _launches(monkeypatch: pytest.MonkeyPatch) -> list[list[str]]:
    """Record ffplay argument lists while launching harmless sleepers."""
    real = subprocess.Popen
    launched: list[list[str]] = []
    spawned: list[subprocess.Popen[bytes]] = []

    def fake(args: list[str], **kwargs: Any) -> subprocess.Popen[bytes]:
        launched.append(args)
        spawned.append(real(["sleep", "30"], **kwargs))
        return spawned[-1]

    monkeypatch.setattr("clangor_visualis_machina.native.subprocess.Popen", fake)
    return launched


def test_ffplay_seeks_and_changes_speed_by_relaunching(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Ffplay has no runtime controls, so seek and speed relaunch it in place."""
    launched = _launches(monkeypatch)
    player = Ffplay(tmp_path / "a.mp3", 5.0)
    try:
        player.seek(42.0)
        assert launched[-1][launched[-1].index("-ss") + 1] == "42.000"
        assert player.position() == pytest.approx(37.0, abs=0.2)
        player.set_speed(4.0)
        assert "atempo=2.0,atempo=2.0" in launched[-1]
        player.set_speed(2.0)
        assert "atempo=2.0" in launched[-1]
        player.set_speed(1.0)
        assert "-af" not in launched[-1]
        assert len(launched) == 5
    finally:
        player.close()
