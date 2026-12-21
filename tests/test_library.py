"""Album catalog order, library frame bounds, and command dispatch."""

import gzip
import hashlib
import json
import os
from importlib.resources import files
from pathlib import Path

import pytest

from clangor_visualis_machina import VERSION_LABEL
from clangor_visualis_machina.catalog import (
    ALBUMS,
    Album,
    CatalogEntry,
    Track,
    catalog_entries,
    format_catalog,
    format_clock,
    sort_entries,
    validate_catalog,
)
from clangor_visualis_machina.cli import main
from clangor_visualis_machina.library import (
    LibraryState,
    _library_panel_bytes,
    _resort_preserving_selection,
    apply_library_key,
    compose_library,
    run_library,
)
from clangor_visualis_machina.paint import render_ansi, render_plain
from clangor_visualis_machina.palette import builtin_palettes
from clangor_visualis_machina.releases import parse_index
from clangor_visualis_machina.viz.cover import load_cover

_AUTHORIZED = (
    (
        "Coupon Seance",
        "Saturn Has a Dollar Store",
        722,
        "coupon-seance-saturn.html.gz",
        (
            0,
            77.5715,
            198.7715,
            301.7715,
            418.116375,
            507.116625,
            622.831,
        ),
    ),
    (
        "Drowning Collective",
        "Are We Fish?",
        1620,
        "drowning-collective-are-we-fish.html.gz",
        (0, 268, 520, 820, 1108, 1340),
    ),
    (
        "Nurse Log",
        "The Ground Moves Anyway",
        1680,
        "nurse-log-ground-moves-anyway.html.gz",
        (0, 312, 576, 828, 1128, 1356),
    ),
    (
        "Quiet Machinery",
        "The Atlas of Unlit Rooms",
        1620,
        "quiet-machinery-atlas-unlit-rooms.html.gz",
        (0, 288, 540, 816, 1080, 1320),
    ),
    (
        "Nurse Log",
        "The Forest Has a Pocket",
        1604,
        "nurse-log-the-forest-has-a-pocket.html.gz",
        (0, 272, 532, 784, 1076, 1284),
    ),
    (
        "Drowning Collective",
        "The Shape That Stays",
        1632,
        "drowning-collective-the-shape-that-stays.html.gz",
        (0, 268, 516, 808, 1084, 1316),
    ),
    (
        "Coupon Seance",
        "Buy One, Haunt One Free",
        1603,
        "coupon-seance-buy-one-haunt-one-free.html.gz",
        (0, 271, 530, 784, 1070, 1326),
    ),
    (
        "Quiet Machinery",
        "Instruments for Measuring Dusk",
        1596,
        "quiet-machinery-instruments-for-measuring-dusk.html.gz",
        (0, 276, 546, 823, 1096, 1346),
    ),
    (
        "Coupon Seance",
        "More Room to Move",
        1559,
        "coupon-seance-more-room-to-move.html.gz",
        (0, 258, 518, 787, 1033, 1291),
    ),
    (
        "Drowning Collective",
        "Buoyant",
        2067,
        "drowning-collective-buoyant.html.gz",
        (0, 287, 542, 804, 1054, 1300, 1550, 1821),
    ),
    (
        "Nurse Log",
        "Sunlight in the Rot",
        1810,
        "nurse-log-sunlight-in-the-rot.html.gz",
        (0, 294, 600, 906, 1200, 1506),
    ),
    (
        "Quiet Machinery",
        "Rooms That Keep Time",
        1693,
        "quiet-machinery-rooms-that-keep-time.html.gz",
        (0, 286, 569, 851, 1130, 1410),
    ),
    (
        "Nurse Log",
        "Low Water Ward",
        1276,
        "nurse-log-low-water-ward.html.gz",
        (0, 469, 876),
    ),
    (
        "Coupon Seance",
        "Antiphons for Heavy Shoes",
        1320,
        "coupon-seance-antiphons-for-heavy-shoes.html.gz",
        (0, 328, 660, 993),
    ),
    (
        "Drowning Collective",
        "Lanterns Under Load",
        2899,
        "drowning-collective-lanterns-under-load.html.gz",
        (0, 362, 734, 1084, 1450, 1808, 2185, 2539),
    ),
    (
        "Quiet Machinery",
        "Soft Ground Overhead",
        2748,
        "quiet-machinery-soft-ground-overhead.html.gz",
        (0, 254, 502, 744, 982, 1173, 1362, 1545, 1738, 1980, 2220, 2473),
    ),
)


_POCKET_ASSET = "nurse-log-the-forest-has-a-pocket.html.gz"
_POCKET_GZ_SHA256 = "bd7887dc5884230721fa3be9cd508697b0231fe6bdb8ced521b8f9770fec50a3"
_POCKET_HTML_SHA256 = "5b0387575231b1ef29d7c881a10f672688218b3099640399b8319690d0205a87"
_HAUNT_ASSET = "coupon-seance-buy-one-haunt-one-free.html.gz"
_HAUNT_GZ_SHA256 = "6d18ba3cd44f3ad2258907a8fc7719c372de9a7d6016e0f8fa71779d2ee96be9"
_HAUNT_HTML_SHA256 = "fa9672cdba93f7bc3a19a8689f89ebc0af865b166297baa043394274b534fced"
_DUSK_ASSET = "quiet-machinery-instruments-for-measuring-dusk.html.gz"
_DUSK_GZ_SHA256 = "881b22458e6d8bd1a04b5c330e5b276bd11a60036e559edb5841a2aff71c164b"
_DUSK_HTML_SHA256 = "9312ea491df87d3c75b0d9fe8d6011d084111682ab843120c2b7b7c37240a177"
_MORE_ROOM_ASSET = "coupon-seance-more-room-to-move.html.gz"
_MORE_ROOM_GZ_SHA256 = "58c99e52fc2d16779bd05401221082ad0c1f1598d3a207200a74feeef6194f96"
_MORE_ROOM_HTML_SHA256 = "507f4f6599a00f254529897f88150d93e2472f946ad88438c06fab1c5a2205ac"
_BUOYANT_ASSET = "drowning-collective-buoyant.html.gz"
_BUOYANT_GZ_BYTES = 49_514_643
_BUOYANT_GZ_SHA256 = "7c73997bc1a80f1eb2ebbca541f5bb7598cf8b424d35b076fb5d4eaba849557d"
_BUOYANT_HTML_BYTES = 68_466_801
_BUOYANT_HTML_SHA256 = "70057da286f9e6cec1a4377013a0c8c1ed7d5eb073e4cda7bd52d2898fbc106b"
_WARD_ASSET = "nurse-log-low-water-ward.html.gz"
_WARD_GZ_BYTES = 29_806_821
_WARD_GZ_SHA256 = "923e5c10faf46783c54bf66448944bfcb73254c2d2599c8b0abcae7e7df5fc97"
_WARD_HTML_BYTES = 41_646_798
_WARD_HTML_SHA256 = "8914cd91459ccaab787e31eb41e1071351a30d815d727e8b655d685adf1cca46"
_ANTIPHONS_ASSET = "coupon-seance-antiphons-for-heavy-shoes.html.gz"
_ANTIPHONS_GZ_BYTES = 30_331_962
_ANTIPHONS_GZ_SHA256 = "913b6485fb3a1dcab98bed0505d1ee12f8013c80834275dc30859e3725a23a5f"
_ANTIPHONS_HTML_BYTES = 43_724_840
_ANTIPHONS_HTML_SHA256 = "a941d4283e29c507ca163f7e214df5293024bbfff9d5726a8d4c62bda3190a1e"
_LANTERNS_ASSET = "drowning-collective-lanterns-under-load.html.gz"
_LANTERNS_GZ_BYTES = 66_982_384
_LANTERNS_GZ_SHA256 = "6b73f409bd703b0c9a18f17fa22b7e10a3348737899081e8ad148b16605d76b4"
_LANTERNS_HTML_BYTES = 95_662_974
_LANTERNS_HTML_SHA256 = "b934eed4a3800c949bd5856fd4559e323a3a99868172806f48f745e22724e746"
_SOFT_ASSET = "quiet-machinery-soft-ground-overhead.html.gz"
_SOFT_GZ_BYTES = 63_497_567
_SOFT_GZ_SHA256 = "120916a3498a8695d68950dbbccad3cad2ba2e5b758fd9054e7bfc065e0d68fe"
_SOFT_HTML_BYTES = 91_212_653
_SOFT_HTML_SHA256 = "25d926713d16e98eeff6ff521e9482db13befe4856100a7b606b5874a7b95e25"


def test_public_catalog_is_the_authorized_albums() -> None:
    """Band is the album artist; the four A-01 albums and approved A-02/A-03 albums are listed."""
    validate_catalog()
    assert len(ALBUMS) == 16
    assert all(album.artist == album.band for album in ALBUMS)
    found = {
        (album.artist, album.title, album.duration_s, album.asset): tuple(
            track.start_s for track in album.tracks
        )
        for album in ALBUMS
    }
    expected = {
        (artist, title, duration, asset): starts
        for artist, title, duration, asset, starts in _AUTHORIZED
    }
    assert found == expected
    index = parse_index(
        files("clangor_visualis_machina").joinpath("catalog-index.json").read_bytes()
    )
    assert set(index) >= {album.asset for album in ALBUMS}


def _archive(asset: str) -> bytes:
    configured = os.environ.get("CVM_TEST_ALBUMS")
    if configured:
        return (Path(configured) / asset / asset).read_bytes()
    local = files("clangor_visualis_machina").joinpath("albums", asset)
    if local.is_file():
        return local.read_bytes()
    pytest.skip("stage release fixtures with tools/stage_album_fixtures.py")


def test_pocket_catalog_metadata_and_archive_match_the_approved_source() -> None:
    """Nurse Log A-02 retains its exact movements and approved, unaltered page.

    The hashes come from the approved source HTML and the packaged gzip, so a replaced or
    re-encoded archive fails here before it can ship.
    """
    pocket = next(album for album in ALBUMS if album.asset == _POCKET_ASSET)
    assert (pocket.artist, pocket.band, pocket.title) == (
        "Nurse Log",
        "Nurse Log",
        "The Forest Has a Pocket",
    )
    assert pocket.duration_s == 1604
    assert [track.title for track in pocket.tracks] == [
        "A Root Learns the Offbeat",
        "Rain in the Hinges",
        "Bark, Bent Light",
        "The Canopy Has Elbows",
        "Five Spaces for a Fern",
        "The Forest Has a Pocket",
    ]
    starts = [track.start_s for track in pocket.tracks]
    ends = [*starts[1:], pocket.duration_s]
    assert [end - start for start, end in zip(starts, ends, strict=True)] == [
        272,
        260,
        252,
        292,
        208,
        320,
    ]
    data = _archive(_POCKET_ASSET)
    assert len(data) == 49_982_951
    assert hashlib.sha256(data).hexdigest() == _POCKET_GZ_SHA256
    html = gzip.decompress(data)
    assert len(html) == 72_058_058
    assert hashlib.sha256(html).hexdigest() == _POCKET_HTML_SHA256


def test_low_water_ward_catalog_metadata_and_archive_match_the_rendered_album() -> None:
    """Nurse Log A-04 resolves exact audio-page bytes, scenes and track durations."""
    ward = next(album for album in ALBUMS if album.asset == _WARD_ASSET)
    assert (ward.artist, ward.band, ward.title) == (
        "Nurse Log",
        "Nurse Log",
        "Low Water Ward",
    )
    assert ward.duration_s == 1276
    assert [track.title for track in ward.tracks] == [
        "Intake at Low Water",
        "Code Blue at Half Speed",
        "Beacon at First Light",
    ]
    starts = [track.start_s for track in ward.tracks]
    ends = [*starts[1:], ward.duration_s]
    assert [end - start for start, end in zip(starts, ends, strict=True)] == [469, 407, 400]
    data = _archive(_WARD_ASSET)
    assert len(data) == _WARD_GZ_BYTES
    assert hashlib.sha256(data).hexdigest() == _WARD_GZ_SHA256
    html = gzip.decompress(data)
    assert len(html) == _WARD_HTML_BYTES
    assert hashlib.sha256(html).hexdigest() == _WARD_HTML_SHA256
    source = html.decode("utf-8")
    marker = "window.NL4_ALBUM="
    payload, _ = json.JSONDecoder().raw_decode(source.split(marker, 1)[1])
    assert payload["album"] == "A-04"
    assert payload["album_duration"] == 1276
    assert [t["duration"] for t in payload["tracks"]] == [467, 405, 400]
    assert [t["scene"] for t in payload["tracks"]] == [
        "fractal-ward",
        "search-sweep",
        "recovery-beacon",
    ]
    assert all(t["audio"].startswith("data:audio/mpeg;base64,") for t in payload["tracks"])


def test_antiphons_catalog_metadata_and_archive_match_the_rendered_album() -> None:
    """Coupon Seance A-04 resolves exact audio-page bytes, scenes and track durations."""
    album = next(a for a in ALBUMS if a.asset == _ANTIPHONS_ASSET)
    assert (album.artist, album.band, album.title) == (
        "Coupon Seance",
        "Coupon Seance",
        "Antiphons for Heavy Shoes",
    )
    assert album.duration_s == 1320
    assert [track.title for track in album.tracks] == [
        "Vespers at the Pan Yard",
        "Ison for Eleven Ankles",
        "Twelve Strikes on the Subfloor",
        "Five-Legged Gong Parade",
    ]
    starts = [track.start_s for track in album.tracks]
    ends = [*starts[1:], album.duration_s]
    assert [end - start for start, end in zip(starts, ends, strict=True)] == [328, 332, 333, 327]
    data = _archive(_ANTIPHONS_ASSET)
    assert len(data) == _ANTIPHONS_GZ_BYTES
    assert hashlib.sha256(data).hexdigest() == _ANTIPHONS_GZ_SHA256
    html = gzip.decompress(data)
    assert len(html) == _ANTIPHONS_HTML_BYTES
    assert hashlib.sha256(html).hexdigest() == _ANTIPHONS_HTML_SHA256
    source = html.decode("utf-8")
    marker = "window.CS4_ALBUM="
    payload, _ = json.JSONDecoder().raw_decode(source.split(marker, 1)[1])
    assert payload["album"] == "A-04"
    assert payload["visual_group"] == "V-02"
    assert payload["album_duration"] == 1320
    assert payload["made_with"] == {"model": "antigravity/carbon-4", "harness": "Antigravity"}
    assert [t["duration"] for t in payload["tracks"]] == [326, 330, 331, 327]
    assert [t["scene"] for t in payload["tracks"]] == [
        "vellum-pan-yard",
        "kopanitsa-parchment-wheel",
        "radial-subfloor-papyrus",
        "manila-gong-corridor",
    ]
    assert [t["scene_axis"] for t in payload["tracks"]] == [
        "diagonal",
        "orbital",
        "radial",
        "depth",
    ]
    assert all(len(t["palette"]) == 6 for t in payload["tracks"])


def test_lanterns_under_load_catalog_metadata_and_archive_match_the_rendered_album() -> None:
    """Drowning Collective A-04 resolves exact audio-page bytes, scenes and durations."""
    album = next(album for album in ALBUMS if album.asset == _LANTERNS_ASSET)
    assert (album.artist, album.band, album.title) == (
        "Drowning Collective",
        "Drowning Collective",
        "Lanterns Under Load",
    )
    assert album.duration_s == 2899
    assert [track.title for track in album.tracks] == [
        "Hold the Lantern Low",
        "The Ramp Has a Backbeat",
        "The Lift Misses a Step",
        "The Canopy Lets Go",
        "Soundcheck Below the Roots",
        "The River Borrows a Bar",
        "The Roof Holds",
        "The Last Ferry Waits",
    ]
    starts = [track.start_s for track in album.tracks]
    ends = [*starts[1:], album.duration_s]
    assert [end - start for start, end in zip(starts, ends, strict=True)] == [
        362,
        372,
        350,
        366,
        358,
        377,
        354,
        360,
    ]
    data = _archive(_LANTERNS_ASSET)
    assert len(data) == _LANTERNS_GZ_BYTES
    assert hashlib.sha256(data).hexdigest() == _LANTERNS_GZ_SHA256
    html = gzip.decompress(data)
    assert len(html) == _LANTERNS_HTML_BYTES
    assert hashlib.sha256(html).hexdigest() == _LANTERNS_HTML_SHA256
    payload, _ = json.JSONDecoder().raw_decode(
        html.decode("utf-8").split("window.DC4_ALBUM=", 1)[1]
    )
    assert payload["album"] == "A-04"
    assert payload["album_duration"] == 2899
    assert [t["duration"] for t in payload["tracks"]] == [360, 370, 348, 364, 356, 375, 352, 360]
    assert [t["scene"] for t in payload["tracks"]] == [
        "berth-of-low-lanterns",
        "fifth-step-approach",
        "step-lift-canopy",
        "canopy-tether-drift",
        "rootwell-soundcheck",
        "seven-step-river",
        "crown-garland",
        "two-banks-one-ferry",
    ]
    assert all(len(t["color"]) == 6 for t in payload["tracks"])
    assert all(t["audio"].startswith("data:audio/mpeg;base64,") for t in payload["tracks"])


def test_soft_ground_catalog_metadata_and_archive_match_the_rendered_album() -> None:
    """Quiet Machinery A-04 resolves exact audio-page bytes, scenes and track durations."""
    soft = next(album for album in ALBUMS if album.asset == _SOFT_ASSET)
    assert (soft.artist, soft.band, soft.title) == (
        "Quiet Machinery",
        "Quiet Machinery",
        "Soft Ground Overhead",
    )
    assert soft.duration_s == 2748
    assert [track.title for track in soft.tracks] == [
        "Cumulus, Waist-Deep",
        "Rope Thrown Upward",
        "Every Step a Bell",
        "Nimbus Pocket",
        "Updraft, Downpull",
        "Hailstone Engine",
        "Static in the Overcast",
        "Seven Ways to Stop Sinking",
        "Lighter Than the Ground",
        "Fog Has a Floor",
        "Breathing Through Cloud",
        "Where the Sky Settles",
    ]
    starts = [track.start_s for track in soft.tracks]
    ends = [*starts[1:], soft.duration_s]
    assert [end - start for start, end in zip(starts, ends, strict=True)] == [
        254,
        248,
        242,
        238,
        191,
        189,
        183,
        193,
        242,
        240,
        253,
        275,
    ]
    data = _archive(_SOFT_ASSET)
    assert len(data) == _SOFT_GZ_BYTES
    assert hashlib.sha256(data).hexdigest() == _SOFT_GZ_SHA256
    html = gzip.decompress(data)
    assert len(html) == _SOFT_HTML_BYTES
    assert hashlib.sha256(html).hexdigest() == _SOFT_HTML_SHA256
    source = html.decode("utf-8")
    marker = "window.QM4_ALBUM="
    payload, _ = json.JSONDecoder().raw_decode(source.split(marker, 1)[1])
    assert payload["album"] == "A-04"
    assert payload["album_duration"] == 2748
    assert [t["duration"] for t in payload["tracks"]] == [
        252,
        246,
        240,
        236,
        189,
        187,
        181,
        191,
        240,
        238,
        251,
        275,
    ]
    assert [t["scene"] for t in payload["tracks"]] == [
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
    ]
    assert all(len(t["color"]) == 6 for t in payload["tracks"])
    assert all(t["audio"].startswith("data:audio/mpeg;base64,") for t in payload["tracks"])


def test_drowning_a02_metadata_and_archive_match_the_finished_album() -> None:
    """The new catalog entry resolves exact audio-page bytes and maker provenance."""
    asset = "drowning-collective-the-shape-that-stays.html.gz"
    album = next(a for a in ALBUMS if a.asset == asset)
    assert (album.artist, album.band, album.title, album.duration_s) == (
        "Drowning Collective",
        "Drowning Collective",
        "The Shape That Stays",
        1632,
    )
    assert [track.title for track in album.tracks] == [
        "A Handhold in Moving Water",
        "The Low Voice Keeps the Question",
        "Five Ways Past the Same Shore",
        "A Fault Held Gently",
        "Leave the Basin Unfilled",
        "The Shape That Stays",
    ]
    starts = [t.start_s for t in album.tracks]
    ends = [*starts[1:], album.duration_s]
    assert [end - start for start, end in zip(starts, ends, strict=True)] == [
        268,
        248,
        292,
        276,
        232,
        316,
    ]
    archive = _archive(asset)
    assert len(archive) == 38_275_169
    assert hashlib.sha256(archive).hexdigest() == (
        "e60a51ce7e5788c9a0b364c08a32e4a2ef5e81fa1a9eda6bb19e83504f090caa"
    )
    html = gzip.decompress(archive)
    assert len(html) == 53_318_791
    assert hashlib.sha256(html).hexdigest() == (
        "825ea4f55144a4ef0271c1a868034443487d776ca5730ee85005f54637067665"
    )
    source = html.decode("utf-8")
    marker = "window.DC2_ALBUM="
    data, _ = json.JSONDecoder().raw_decode(source.split(marker, 1)[1])
    assert data["made_with"]["model"] == "openai-codex/gpt-6.1-sol"
    assert data["album_duration"] == 1632
    assert [t["duration"] for t in data["tracks"]] == [268, 248, 292, 276, 232, 316]
    assert all(t["audio"].startswith("data:audio/mpeg;base64,") for t in data["tracks"])


def test_haunt_catalog_metadata_and_archive_match_the_built_page() -> None:
    """Coupon Seance A-02: exact movements, the unaltered built page, and its model credit.

    The hashes come from the built page and the packaged gzip, so a replaced or re-encoded
    archive fails here. The page's album JSON must keep the model that made the album.
    """
    haunt = next(album for album in ALBUMS if album.asset == _HAUNT_ASSET)
    assert (haunt.artist, haunt.band, haunt.title) == (
        "Coupon Seance",
        "Coupon Seance",
        "Buy One, Haunt One Free",
    )
    assert [track.title for track in haunt.tracks] == [
        "Doors Open at Perihelion",
        "Buy One, Haunt One Free",
        "Price Check on Aisle Infinity",
        "The Ghost in the Coin Return",
        "Layaway for a Dying Star",
        "We Kept the Change",
    ]
    starts = [track.start_s for track in haunt.tracks]
    ends = [*starts[1:], haunt.duration_s]
    assert [end - start for start, end in zip(starts, ends, strict=True)] == [
        271,
        259,
        254,
        286,
        256,
        277,
    ]
    data = _archive(_HAUNT_ASSET)
    assert len(data) == 38_493_904
    assert hashlib.sha256(data).hexdigest() == _HAUNT_GZ_SHA256
    html = gzip.decompress(data)
    assert len(html) == 52_431_005
    assert hashlib.sha256(html).hexdigest() == _HAUNT_HTML_SHA256
    assert b'"made_with":{"model":"anthropic/claude-opus-5-5"' in html


def test_buoyant_catalog_metadata_and_archive_match_the_built_page() -> None:
    """Drowning Collective A-03: an LP whose movement starts include each side's gaps."""
    buoyant = next(album for album in ALBUMS if album.asset == _BUOYANT_ASSET)
    assert (buoyant.artist, buoyant.title, buoyant.duration_s) == (
        "Drowning Collective",
        "Buoyant",
        2067,
    )
    data = _archive(_BUOYANT_ASSET)
    assert len(data) == _BUOYANT_GZ_BYTES
    assert hashlib.sha256(data).hexdigest() == _BUOYANT_GZ_SHA256
    html = gzip.decompress(data)
    assert len(html) == _BUOYANT_HTML_BYTES
    assert hashlib.sha256(html).hexdigest() == _BUOYANT_HTML_SHA256
    marker = b"window.DC3_ALBUM="
    start = html.index(marker) + len(marker)
    album, _ = json.JSONDecoder().raw_decode(html[start:].decode("utf-8"))
    assert (album["album"], album["band"], album["title"], album["scope"]) == (
        "A-03",
        "Drowning Collective",
        "Buoyant",
        "LP",
    )
    assert album["album_duration"] == buoyant.duration_s
    assert album["made_with"] == {"model": "anthropic/claude-opus-5-5", "harness": "Claude Code"}
    tracks = album["tracks"]
    assert [t["title"] for t in tracks] == [t.title for t in buoyant.tracks]
    assert [t["side"] for t in tracks] == ["A"] * 4 + ["B"] * 4
    # Card lengths plus the lead-in on each side's first track (tracks 1 and 5).
    assert [t["duration"] for t in tracks] == [285, 253, 259, 250, 244, 248, 268, 246]
    assert all(t["audio"].startswith("data:audio/mpeg;base64,") for t in tracks)
    voices = {e["voice"] for t in tracks for e in t["events"] if e["part"] == "piano"}
    assert voices == {"right", "left"}


def test_more_room_catalog_metadata_and_archive_match_the_built_page() -> None:
    """Coupon Seance A-03: local player metadata, exact audio page, and model provenance."""
    more_room = next(album for album in ALBUMS if album.asset == _MORE_ROOM_ASSET)
    assert (more_room.artist, more_room.band, more_room.title, more_room.duration_s) == (
        "Coupon Seance",
        "Coupon Seance",
        "More Room to Move",
        1559,
    )
    assert [track.title for track in more_room.tracks] == [
        "A Little More Gravity",
        "Leave Room for the Moon",
        "The Floor Has Other Plans",
        "One Step Outside",
        "Velvet Has a Memory",
        "Nobody Closes the Sky",
    ]
    starts = [track.start_s for track in more_room.tracks]
    assert starts == [0, 258, 518, 787, 1033, 1291]
    data = _archive(_MORE_ROOM_ASSET)
    assert len(data) == 27_227_059
    assert hashlib.sha256(data).hexdigest() == _MORE_ROOM_GZ_SHA256
    html = gzip.decompress(data)
    assert len(html) == 50_731_009
    assert hashlib.sha256(html).hexdigest() == _MORE_ROOM_HTML_SHA256
    marker = b"window.CS3_ALBUM="
    start = html.index(marker) + len(marker)
    album, _ = json.JSONDecoder().raw_decode(html[start:].decode("utf-8"))
    assert album["album"] == "A-03"
    assert album["band"] == "Coupon Seance"
    assert album["title"] == "More Room to Move"
    assert album["album_duration"] == more_room.duration_s
    assert album["made_with"] == {
        "model": "openai-codex/gpt-6.1-sol",
        "harness": "OhMyPi",
    }
    assert [track["title"] for track in album["tracks"]] == [
        track.title for track in more_room.tracks
    ]
    assert [track["duration"] for track in album["tracks"]] == [
        256,
        258,
        267,
        244,
        256,
        268,
    ]
    assert all(track["audio"].startswith("data:audio/mpeg;base64,") for track in album["tracks"])


def test_dusk_catalog_metadata_and_archive_match_the_built_page() -> None:
    """Quiet Machinery A-02: exact movements, the unaltered built page, and its model credit.

    The hashes come from the built page and the packaged gzip, so a replaced or re-encoded
    archive fails here. The page's album JSON must keep the model that made the album.
    """
    dusk = next(album for album in ALBUMS if album.asset == _DUSK_ASSET)
    assert (dusk.artist, dusk.band, dusk.title) == (
        "Quiet Machinery",
        "Quiet Machinery",
        "Instruments for Measuring Dusk",
    )
    assert [track.title for track in dusk.tracks] == [
        "The Cell Returns at Dusk",
        "Two Reeds Cross the Sheet",
        "A Bell Learns to Wait",
        "Salt Fault, Seven Steps",
        "The Warm Room Opens a Window",
        "Antenna, Lit",
    ]
    starts = [track.start_s for track in dusk.tracks]
    ends = [*starts[1:], dusk.duration_s]
    assert [end - start for start, end in zip(starts, ends, strict=True)] == [
        276,
        270,
        277,
        273,
        250,
        250,
    ]
    data = _archive(_DUSK_ASSET)
    assert len(data) == 38_256_695
    assert hashlib.sha256(data).hexdigest() == _DUSK_GZ_SHA256
    html = gzip.decompress(data)
    assert len(html) == 52_814_897
    assert hashlib.sha256(html).hexdigest() == _DUSK_HTML_SHA256
    assert b'"made_with":{"model":"anthropic/claude-opus-5-5"' in html
    # The catalog's titles are the page's own track titles, punctuation included.
    for track in dusk.tracks:
        assert f'"title":"{track.title}"'.encode() in html, track.title


def test_sort_orders_artist_band_album_then_track_number_and_title() -> None:
    """Each sort field participates, including when artist and band differ."""
    later = Album(
        "Zed",
        "Aaa",
        "Early",
        10,
        "z.html.gz",
        (Track(1, "B", 0), Track(2, "A", 1)),
    )
    band_second = Album("Aaa", "Zed", "Late", 10, "a.html.gz", (Track(1, "M", 0),))
    numbered = Album(
        "Aaa",
        "Mmm",
        "Mid",
        10,
        "m.html.gz",
        (Track(1, "Z", 0), Track(2, "A", 1), Track(1, "A", 0)),
    )
    folded = Album("aaa", "B", "Same", 10, "f.html.gz", (Track(1, "Q", 0),))
    ordered = sort_entries([later, band_second, numbered, folded])
    got = [
        (
            entry.album.artist,
            entry.album.band,
            entry.album.title,
            entry.track.number,
            entry.track.title,
        )
        for entry in ordered
    ]
    assert got == [
        ("aaa", "B", "Same", 1, "Q"),
        ("Aaa", "Mmm", "Mid", 1, "A"),
        ("Aaa", "Mmm", "Mid", 1, "Z"),
        ("Aaa", "Mmm", "Mid", 2, "A"),
        ("Aaa", "Zed", "Late", 1, "M"),
        ("Zed", "Aaa", "Early", 1, "B"),
        ("Zed", "Aaa", "Early", 2, "A"),
    ]
    public = catalog_entries()
    keys = [
        (
            entry.album.artist.casefold(),
            entry.album.band.casefold(),
            entry.album.title.casefold(),
            entry.track.number,
            entry.track.title.casefold(),
        )
        for entry in public
    ]
    assert keys == sorted(keys)
    assert len(public) == 102
    titles = [entry.track.title for entry in public]
    assert titles.index("We Kept the Receipt") < titles.index("An Uneven Kindness")
    assert titles.index("The Water Learns Major") < titles.index("Under Six Feet of Moss")
    assert titles.index("The Ground Moves Anyway") < titles.index("Copper Gravity")
    assert titles.index("We Kept the Change") < titles.index("Customs at the Edge of Saturn")
    assert titles.index("Antenna, Lit") < titles.index("Copper Gravity")


def test_library_sort_modes_keep_highlight_and_show_selected_album_details() -> None:
    """Sorting preserves the selected movement; its cover and blurb fill the side panel."""
    original = catalog_entries()
    assert all(album.description.strip() for album in ALBUMS)
    state = LibraryState(selected=17)
    highlighted = original[state.selected]
    assert apply_library_key(state, "s", count=len(original)) == "sort"
    assert state.sort_mode == "album"
    ordered, selected = _resort_preserving_selection(original, state.selected, state.sort_mode)
    assert ordered[selected] == highlighted
    titles = [entry.album.title.casefold() for entry in ordered]
    assert titles == sorted(titles)
    assert apply_library_key(state, "s", count=len(ordered)) == "sort"
    by_band, selected = _resort_preserving_selection(ordered, selected, state.sort_mode)
    assert by_band[selected] == highlighted
    bands = [entry.album.band.casefold() for entry in by_band]
    assert bands == sorted(bands)

    palette = builtin_palettes()[0]
    rows = compose_library(
        by_band, selected, 100, 30, palette, sort_mode=state.sort_mode, panel_start=62
    )
    assert all(len(row) == 100 for row in rows)
    assert "BAND SORT" in render_plain(rows)
    art = load_cover(highlighted.album.cover.asset, highlighted.album.cover.sha256)
    panel = _library_panel_bytes(
        highlighted,
        art,
        panel_start=62,
        width=100,
        height=30,
        palette=palette,
        color_mode="truecolor",
    )
    assert highlighted.album.title.encode() in panel
    assert highlighted.album.description.split()[0].encode() in panel
    assert b"[5;64H" in panel

    for height, note in ((16, ""), (16, "Status"), (30, "Status")):
        rows = compose_library(
            by_band, selected, 120, height, palette, panel_start=54, note=note, color_mode="none"
        )
        album_panel = _library_panel_bytes(
            highlighted,
            art,
            panel_start=54,
            width=120,
            height=height,
            palette=palette,
            color_mode="none",
            has_note=bool(note),
        )
        border_rows = [index for index, row in enumerate(rows, 1) if row[0].char == "+"]
        assert border_rows == [4, height - 1 - bool(note)]
        for row in border_rows:
            assert f"\x1b[{row};55H+".encode() in album_panel
        assert f"\x1b[5;56H{highlighted.album.title}".encode() in album_panel
        assert highlighted.album.description.split()[0].encode() in album_panel


def test_tracks_listing_follows_catalog_order_without_ansi(monkeypatch, capsys) -> None:
    """`aav tracks` is a sorted plain catalog and does not need a TTY."""
    from types import SimpleNamespace

    fake = {album.asset: SimpleNamespace(album=album) for album in ALBUMS}
    monkeypatch.setattr("clangor_visualis_machina.releases.load_catalog", lambda: fake)
    assert main(["tracks", "--theme", "made-up", "--no-color"]) == 0
    listed = capsys.readouterr().out
    assert "\x1b" not in listed
    assert listed == format_catalog() + "\n"
    positions = [
        listed.index(
            f"  {entry.track.number:02d}"
            f"  {format_clock(entry.track.start_s):>7}"
            f"  {entry.track.title}"
        )
        for entry in catalog_entries()
    ]
    assert positions == sorted(positions)
    assert "album artist: Coupon Seance" in listed
    assert "guitar" not in listed.casefold()
    assert "vocals" not in listed.casefold()


def test_library_frame_bounds_keep_the_selection_visible() -> None:
    """Every frame is exactly width by height, and the selected row stays inside it."""
    entries = catalog_entries()
    palette = builtin_palettes()[0]
    sizes = ((80, 24), (64, 8), (20, 3), (1, 1), (100, 40), (48, 5))
    for width, height in sizes:
        for selected in (0, 1, 12, len(entries) - 1, -1, 10_000):
            rows = compose_library(
                entries,
                selected,
                width,
                height,
                palette,
                note="Native playback stopped",
            )
            assert len(rows) == height
            assert all(len(row) == width for row in rows)
            assert all(len(cell.char) == 1 for row in rows for cell in row)
            assert all(cell.char.isprintable() for row in rows for cell in row)
            plain = render_plain(rows)
            assert "\x1b" not in render_ansi(rows, "none")
            if width >= 2 and height >= 1:
                assert any(line.lstrip("│").startswith(">") for line in plain.splitlines())
            if width >= 72 and height >= 1:
                title = entries[selected % len(entries)].track.title
                selected_rows = [
                    line for line in plain.splitlines() if line.lstrip("│").startswith(">")
                ]
                assert len(selected_rows) == 1
                assert title in selected_rows[0]
    help_rows = compose_library(
        entries, 3, 80, 16, palette, show_help=True, note="hidden while help is open"
    )
    assert len(help_rows) == 16
    assert all(len(row) == 80 for row in help_rows)
    help_text = render_plain(help_rows)
    assert VERSION_LABEL in help_text
    assert "plays the selected movement in the terminal" in help_text
    assert "click Play" not in help_text
    assert "j / down" in help_text
    assert "Enter" in help_text
    assert "q" in help_text
    colored = render_ansi(compose_library(entries, 1, 40, 8, palette), "truecolor")
    assert "\x1b[48;2;57;42;43m" in colored


def test_library_title_controls_cannot_break_the_grid() -> None:
    """ESC and CR in a title stay out of the fixed row."""
    album = Album(
        "A\x1b[2J",
        "A\x1b[2J",
        "T\r\n",
        10,
        "x.html.gz",
        (Track(1, "bad\x1b[0m", 0),),
    )
    entry = CatalogEntry(album, album.tracks[0])
    rows = compose_library([entry], 0, 36, 6, builtin_palettes()[0])
    plain = render_plain(rows)
    assert "\x1b" not in plain
    assert "\r" not in plain
    assert all(len(row) == 36 for row in rows)


def test_keys_select_wrap_and_ignore_o() -> None:
    """j/k and arrows move, Enter plays, and o has no library action."""
    state = LibraryState()
    assert apply_library_key(state, "k", count=25) == "stay"
    assert state.selected == 24
    assert apply_library_key(state, "down", count=25) == "stay"
    assert state.selected == 0
    assert apply_library_key(state, "j", count=25) == "stay"
    assert state.selected == 1
    assert apply_library_key(state, "up", count=25) == "stay"
    assert state.selected == 0
    assert apply_library_key(state, "G", count=25) == "stay"
    assert state.selected == 24
    assert apply_library_key(state, "?", count=25) == "stay"
    assert state.show_help
    held = state.selected
    assert apply_library_key(state, "j", count=25) == "stay"
    assert apply_library_key(state, "enter", count=25) == "stay"
    assert apply_library_key(state, "o", count=25) == "stay"
    assert state.selected == held
    assert state.show_help
    assert apply_library_key(state, "esc", count=25) == "stay"
    assert not state.show_help
    assert apply_library_key(state, "enter", count=25) == "open"
    assert apply_library_key(state, "o", count=25) == "stay"
    assert apply_library_key(state, "q", count=25) == "quit"
    state.show_help = True
    assert apply_library_key(state, "quit", count=25) == "quit"


def test_command_dispatch_separates_library_and_visual_player(
    monkeypatch, capsys, tmp_path: Path
) -> None:
    """Bare play is the library; demo, --show, and --scene stay on the visual player."""
    calls: list[str] = []

    def library(*_args, **_kwargs) -> int:
        calls.append("library")
        return 0

    def visual(*_args, **_kwargs) -> int:
        calls.append("visual")
        return 0

    monkeypatch.setattr("clangor_visualis_machina.library.run_library", library)
    monkeypatch.setattr("clangor_visualis_machina.tty.run_player", visual)
    assert main(["play", "--theme", "void", "--no-color"]) == 0
    assert main([]) == 0
    show = tmp_path / "show.toml"
    show.write_text(
        'title = "Reel"\ndetail = "study"\nduration = 12\nprograms = ["garden"]\n',
        encoding="utf-8",
    )
    assert main(["play", "--show", str(show), "--no-color"]) == 0
    assert main(["play", "--scene", "garden", "--theme", "phosphor", "--no-color"]) == 0
    assert main(["demo", "--theme", "newsprint", "--no-color"]) == 0
    assert calls == ["library", "library", "visual", "visual", "visual"]
    assert main(["preview", "--theme", "void", "--no-color", "--width", "20", "--height", "8"]) == 0
    assert "AAV" in capsys.readouterr().out


def test_library_and_visual_tty_errors_name_the_fallback(capsys) -> None:
    """A non-interactive play tells the listener which command still works."""
    assert main(["play", "--theme", "void", "--no-color"]) == 2
    assert "aav tracks" in capsys.readouterr().err
    assert main(["demo", "--no-color"]) == 2
    assert "aav preview" in capsys.readouterr().err
    assert main(["play", "--scene", "tide", "--no-color"]) == 2
    assert "aav preview" in capsys.readouterr().err


def test_motion_flag_reaches_native_playback(monkeypatch) -> None:
    """`aav play --motion still` holds the native picture, not just the demo's."""
    seen: list[str] = []

    def library(*_args, **kwargs) -> int:
        seen.append(kwargs["motion"])
        return 0

    monkeypatch.setattr("clangor_visualis_machina.library.run_library", library)
    assert main(["play", "--motion", "still", "--no-color"]) == 0
    assert main(["play", "--no-color"]) == 0
    assert seen == ["still", "full"]


@pytest.mark.parametrize(
    ("action", "requested"),
    [(b"\r", ""), (b"/Price Check on Aisle Infinity\r\r", "Price Check on Aisle Infinity")],
)
def test_library_sort_keeps_highlighted_song_for_native_playback(
    monkeypatch, tmp_path: Path, action: bytes, requested: str
) -> None:
    """Sort on a PTY, then ensure Enter keeps the song and reports playback errors."""
    import fcntl
    import os
    import pty
    import struct
    import termios
    import threading

    from clangor_visualis_machina.native import NativeError

    master, slave = pty.openpty()
    calls: list[str] = []

    def fake_native(entry, *_args, **kwargs) -> str:
        calls.append(f"{entry.track.title}:{kwargs['motion']}")
        assert kwargs["glyphs"] == "braille"
        raise NativeError("no audio player found; install mpv or ffplay")

    monkeypatch.setattr("clangor_visualis_machina.native.play_native", fake_native)
    output = bytearray()
    first = catalog_entries()[0].track.title
    visible: list[bytes] = []
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0))

    def drain() -> None:
        cues = [first.encode("utf-8"), b"ALBUM SORT", b"install mpv or ffplay"]
        keys = [b"s", action, b"q"]
        while True:
            try:
                output.extend(os.read(master, 65536))
            except OSError:
                return
            if cues and cues[0] in output:
                visible.append(cues.pop(0))
                del output[:]
                os.write(master, keys.pop(0))

    reader = threading.Thread(target=drain, daemon=True)
    reader.start()
    timed_out = threading.Event()

    def rescue() -> None:
        timed_out.set()
        os.write(master, b"q")

    watchdog = threading.Timer(5.0, rescue)
    watchdog.start()
    try:
        with (
            open(slave, "rb", buffering=0, closefd=False) as tty_in,
            open(slave, "w", encoding="utf-8", closefd=False) as tty_out,
        ):
            result = run_library(
                builtin_palettes()[0],
                "none",
                motion="reduced",
                glyphs="braille",
                input_stream=tty_in,
                output_stream=tty_out,
                cache_home=tmp_path,
                entries=catalog_entries(),
            )
    finally:
        watchdog.cancel()
        os.close(slave)
        reader.join(timeout=2)
        os.close(master)
    assert result == 0
    assert calls == [f"{requested or first}:reduced"]
    assert b"install mpv or ffplay" in visible
    assert not timed_out.is_set()
