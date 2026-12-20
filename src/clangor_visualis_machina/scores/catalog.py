"""Find a track's score map: catalog identity, packaged maps and honest absence.

The library and player know an album by its archive filename and a track by its number. Score
maps are keyed by the stable catalog identity ``B-NN/A-NN/NN`` from the packaged catalog index.
This module joins the two and loads maps from package data, caching each parsed map. A track
without a map gets a plain reason rather than an error, because only one prototype exists until
the #103 backfill.
"""

from __future__ import annotations

import json
from functools import lru_cache
from importlib.resources import files
from typing import Any

from clangor_visualis_machina.scores.model import ScoreMap, parse

# Shown when a track has no map yet.
NO_SCORE = "No score for this track yet — the full-catalog backfill is tracked in #103."


@lru_cache(maxsize=1)
def _index() -> dict[str, Any]:
    raw = files("clangor_visualis_machina").joinpath("catalog-index.json").read_text("utf-8")
    return json.loads(raw)


def track_id_for(asset: str, number: int) -> str | None:
    """Return ``B-NN/A-NN/NN`` for an archive filename and track number, or None if unknown."""
    for album in _index()["albums"]:
        if album["bundle"]["filename"] == asset and any(
            track["number"] == number for track in album["tracks"]
        ):
            return f"{album['band_id']}/{album['album_id']}/{number:02d}"
    return None


def _map_resource(track_id: str):
    name = track_id.replace("/", "-") + ".score.json.gz"
    return files("clangor_visualis_machina").joinpath("scores", "maps", name)


def available(track_id: str | None) -> bool:
    """Whether a packaged map exists for `track_id`."""
    return track_id is not None and _map_resource(track_id).is_file()


@lru_cache(maxsize=4)
def load_score(track_id: str) -> ScoreMap:
    """Load and validate a packaged map.

    Raises:
        KeyError: The track has no packaged map (message is `NO_SCORE`).
        ScoreMapError: The packaged map breaks the contract.
    """
    import gzip

    resource = _map_resource(track_id)
    if not resource.is_file():
        raise KeyError(NO_SCORE)
    return parse(json.loads(gzip.decompress(resource.read_bytes()).decode("utf-8")))


def coverage_rows() -> list[dict[str, Any]]:
    """List every catalog track with whether a score map is packaged for it."""
    rows = []
    for album in _index()["albums"]:
        for track in album["tracks"]:
            track_id = f"{album['band_id']}/{album['album_id']}/{track['number']:02d}"
            rows.append(
                {
                    "track_id": track_id,
                    "band": album["band"],
                    "album": album["title"],
                    "title": track["title"],
                    "available": available(track_id),
                }
            )
    return rows
