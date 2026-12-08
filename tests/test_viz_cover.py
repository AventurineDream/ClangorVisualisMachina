"""Verify the bundled album covers: receipt bytes, refusal paths, and bounded rendering.

The receipt hashes and sizes come from the records in docs/decisions/0002. Rendering
tests replay the emitted bytes through pyte, so they check what a terminal would show:
which cells the panel paints, whether its gap stays clear, and whether no-color output
carries any SGR sequence.
"""

from __future__ import annotations

import hashlib
import re
from importlib.resources import files

import numpy as np
import pyte
import pytest

from clangor_visualis_machina.catalog import ALBUMS, validate_catalog
from clangor_visualis_machina.viz.cover import ArtworkError, decode_cover, load_cover, render_cover

_ASSET = "nurse-log-the-forest-has-a-pocket.jpg"
_POCKET_ALBUM = "nurse-log-the-forest-has-a-pocket.html.gz"
_RECEIPT_SHA256 = "e42821bc820a81a7f6b6e168dc772d1540aebfe256bfda23387bc9aecc9fdab6"
_RECEIPT_BYTES = 370_848
_DC2_ASSET = "drowning-collective-the-shape-that-stays.jpg"
_DC2_ALBUM = "drowning-collective-the-shape-that-stays.html.gz"
_DC2_SHA256 = "15ebebe5901876171853a20858d7f828b989bbca8c3d4fd4d78f15f2a2933d4a"
# Coupon Seance A-02's agent-proposed cover (ADR 0002 amendment); Aven's merge approves it.
_HAUNT_ALBUM = "coupon-seance-buy-one-haunt-one-free.html.gz"
_HAUNT_ASSET = "coupon-seance-buy-one-haunt-one-free.jpg"
_HAUNT_SHA256 = "4e0418ab45a0285967c980318bf976a11cf120f1a72243f05d7d49a8b5e3047f"
# Quiet Machinery A-02's agent-proposed cover (ADR 0002 amendment); Aven's merge approves it.
_DUSK_ALBUM = "quiet-machinery-instruments-for-measuring-dusk.html.gz"
_DUSK_ASSET = "quiet-machinery-instruments-for-measuring-dusk.jpg"
_DUSK_SHA256 = "cd29193cde9fc0a53e40fd8b37fda8fa845ffc397dd0c39451fb19bf1db4c81a"
_CS3_ALBUM = "coupon-seance-more-room-to-move.html.gz"
_CS3_ASSET = "coupon-seance-more-room-to-move.jpg"
_CS3_SHA256 = "996305da005216f1a5f7b28e1c02f987fb7bbe57258b53b19314c3bacc46c257"
_DC3_ALBUM = "drowning-collective-buoyant.html.gz"
_DC3_ASSET = "drowning-collective-buoyant.jpg"
_DC3_SHA256 = "5d2749b9d470340679e066af7fb304fe18b139dffa6e1b0d408d7a316681912e"
_NL3_ALBUM = "nurse-log-sunlight-in-the-rot.html.gz"
_NL3_ASSET = "nurse-log-sunlight-in-the-rot.jpg"
_NL3_SHA256 = "2b4aaf41045bb8028ed7b95d608ef7ea128af976ad844e8a1297b2988e056bd8"
# Quiet Machinery A-03's agent-proposed cover (ADR 0002 amendment); Aven's merge approves it.
_QM3_ALBUM = "quiet-machinery-rooms-that-keep-time.html.gz"
_QM3_ASSET = "quiet-machinery-rooms-that-keep-time.jpg"
_QM3_SHA256 = "b76a0d86d44a1fdf9d667efa35a42cdab8918c29e6da5813e86a86821cb870d7"
# Nurse Log A-04's agent-proposed cover; Aven's merge approves it.
_NL4_ALBUM = "nurse-log-low-water-ward.html.gz"
_NL4_ASSET = "nurse-log-low-water-ward.jpg"
_NL4_SHA256 = "8ab1bd4e0222947d31a699453df7a08ab7e87f55e8e07ef1503baa102f2d19d4"
# Coupon Seance A-04's agent-proposed cover (chosen Direction A); Aven's merge approves it.
_CS4_ALBUM = "coupon-seance-antiphons-for-heavy-shoes.html.gz"
_CS4_ASSET = "coupon-seance-antiphons-for-heavy-shoes.jpg"
_CS4_SHA256 = "a13662a79d3724c9644e00a43021af49c717bbd16c1ea7716b687cf693e62b9b"
# Drowning Collective A-04's agent-proposed cover; Aven's merge approves it.
_DC4_ALBUM = "drowning-collective-lanterns-under-load.html.gz"
_DC4_ASSET = "drowning-collective-lanterns-under-load.jpg"
_DC4_SHA256 = "1ed051c8d0fb0ed3a2e033b6a2d984f76d12d95049fd526daa51d6cf9e042c9b"
# Quiet Machinery A-04's agent-proposed cover; Aven's merge approves it.
_QM4_ALBUM = "quiet-machinery-soft-ground-overhead.html.gz"
_QM4_ASSET = "quiet-machinery-soft-ground-overhead.jpg"
_QM4_SHA256 = "8ffb2fb00036681147f518feb27105d7bd0a7627803821db9cd8752cb0a6d602"
# The four A-01 covers Aven selected on 2026-11-18 (ADR 0002 amendment):
# album asset -> (cover asset, receipt SHA-256, receipt bytes).
_A01_RECEIPTS = {
    "coupon-seance-saturn.html.gz": (
        "coupon-seance-saturn.jpg",
        "b44173b91ff51c4bada8fb601180858a414c931d049e429f4205049d608d1dbe",
        402_633,
    ),
    "drowning-collective-are-we-fish.html.gz": (
        "drowning-collective-are-we-fish.jpg",
        "07eb2ef0caa9977f9f4f905dce13bb92fece2e6f0a049468c609dcff72c38385",
        416_511,
    ),
    "nurse-log-ground-moves-anyway.html.gz": (
        "nurse-log-ground-moves-anyway.jpg",
        "76762a94a87b14db5f5b8a1cb2576fe3784cb9012eba710a33cad57c2ed8cbbd",
        779_334,
    ),
    "quiet-machinery-atlas-unlit-rooms.html.gz": (
        "quiet-machinery-atlas-unlit-rooms.jpg",
        "d479b0d15146192fa17fe76f4929c3e520b4bc1c56861a4ed9bc06294901244f",
        315_007,
    ),
}
_SGR = re.compile(r"\x1b\[[0-9;]*m")


def _artwork_bytes() -> bytes:
    return files("clangor_visualis_machina").joinpath("artwork", _ASSET).read_bytes()


def _replay(frame: bytes | str, width: int, height: int) -> pyte.Screen:
    text = frame.decode("utf-8") if isinstance(frame, bytes) else frame
    screen = pyte.Screen(width, height)
    pyte.Stream(screen).feed(text)
    return screen


def _painted(screen: pyte.Screen) -> set[tuple[int, int]]:
    """Zero-based (row, col) of cells that show a glyph or carry a color."""
    cells = set()
    for row in range(screen.lines):
        for col in range(screen.columns):
            char = screen.buffer[row][col]
            if char.data != " " or char.fg != "default" or char.bg != "default":
                cells.add((row, col))
    return cells


def test_packaged_cover_is_the_approved_receipt_file() -> None:
    data = _artwork_bytes()
    assert len(data) == _RECEIPT_BYTES
    assert hashlib.sha256(data).hexdigest() == _RECEIPT_SHA256
    pixels = load_cover(_ASSET, _RECEIPT_SHA256)
    assert pixels.shape == (1024, 1024, 3)
    assert pixels.dtype == np.uint8


def test_catalog_cover_records_match_bundled_artwork() -> None:
    """Bundled cover records must match the packaged JPEG bytes and names."""
    validate_catalog()
    covered = {
        album.asset: (album.cover.asset, album.cover.sha256)
        for album in ALBUMS
        if album.cover is not None
    }
    assert covered == {
        _POCKET_ALBUM: (_ASSET, _RECEIPT_SHA256),
        _DC2_ALBUM: (_DC2_ASSET, _DC2_SHA256),
        _HAUNT_ALBUM: (_HAUNT_ASSET, _HAUNT_SHA256),
        _DUSK_ALBUM: (_DUSK_ASSET, _DUSK_SHA256),
        _CS3_ALBUM: (_CS3_ASSET, _CS3_SHA256),
        _DC3_ALBUM: (_DC3_ASSET, _DC3_SHA256),
        _NL3_ALBUM: (_NL3_ASSET, _NL3_SHA256),
        _QM3_ALBUM: (_QM3_ASSET, _QM3_SHA256),
        _NL4_ALBUM: (_NL4_ASSET, _NL4_SHA256),
        _CS4_ALBUM: (_CS4_ASSET, _CS4_SHA256),
        _DC4_ALBUM: (_DC4_ASSET, _DC4_SHA256),
        _QM4_ALBUM: (_QM4_ASSET, _QM4_SHA256),
        **{album: (asset, sha256) for album, (asset, sha256, _) in _A01_RECEIPTS.items()},
    }
    names = sorted(
        path.name
        for path in files("clangor_visualis_machina").joinpath("artwork").iterdir()
        if not path.name.startswith(".") and path.name != "__pycache__"
    )
    assert names == sorted(
        [
            _ASSET,
            _DC2_ASSET,
            _HAUNT_ASSET,
            _DUSK_ASSET,
            _CS3_ASSET,
            _DC3_ASSET,
            _NL3_ASSET,
            _QM3_ASSET,
            _NL4_ASSET,
            _CS4_ASSET,
            _DC4_ASSET,
            _QM4_ASSET,
        ]
        + [asset for asset, _, _ in _A01_RECEIPTS.values()]
    )
    dc2 = files("clangor_visualis_machina").joinpath("artwork", _DC2_ASSET).read_bytes()
    assert len(dc2) == 404_381
    assert hashlib.sha256(dc2).hexdigest() == _DC2_SHA256
    assert load_cover(_DC2_ASSET, _DC2_SHA256).shape == (1024, 1024, 3)
    haunt = files("clangor_visualis_machina").joinpath("artwork", _HAUNT_ASSET).read_bytes()
    assert hashlib.sha256(haunt).hexdigest() == _HAUNT_SHA256
    assert load_cover(_HAUNT_ASSET, _HAUNT_SHA256).shape == (1024, 1024, 3)
    dusk = files("clangor_visualis_machina").joinpath("artwork", _DUSK_ASSET).read_bytes()
    assert hashlib.sha256(dusk).hexdigest() == _DUSK_SHA256
    assert load_cover(_DUSK_ASSET, _DUSK_SHA256).shape == (1024, 1024, 3)
    cs3 = files("clangor_visualis_machina").joinpath("artwork", _CS3_ASSET).read_bytes()
    assert hashlib.sha256(cs3).hexdigest() == _CS3_SHA256
    assert load_cover(_CS3_ASSET, _CS3_SHA256).shape == (1024, 1024, 3)
    dc3 = files("clangor_visualis_machina").joinpath("artwork", _DC3_ASSET).read_bytes()
    assert hashlib.sha256(dc3).hexdigest() == _DC3_SHA256
    assert load_cover(_DC3_ASSET, _DC3_SHA256).shape == (1024, 1024, 3)
    qm3 = files("clangor_visualis_machina").joinpath("artwork", _QM3_ASSET).read_bytes()
    assert len(qm3) == 68_119
    assert hashlib.sha256(qm3).hexdigest() == _QM3_SHA256
    assert load_cover(_QM3_ASSET, _QM3_SHA256).shape == (1024, 1024, 3)
    nl4 = files("clangor_visualis_machina").joinpath("artwork", _NL4_ASSET).read_bytes()
    assert len(nl4) == 137_119
    assert hashlib.sha256(nl4).hexdigest() == _NL4_SHA256
    assert load_cover(_NL4_ASSET, _NL4_SHA256).shape == (1024, 1024, 3)
    cs4 = files("clangor_visualis_machina").joinpath("artwork", _CS4_ASSET).read_bytes()
    assert len(cs4) == 113_183
    assert hashlib.sha256(cs4).hexdigest() == _CS4_SHA256
    assert load_cover(_CS4_ASSET, _CS4_SHA256).shape == (1024, 1024, 3)
    dc4 = files("clangor_visualis_machina").joinpath("artwork", _DC4_ASSET).read_bytes()
    assert len(dc4) == 244_690
    assert hashlib.sha256(dc4).hexdigest() == _DC4_SHA256
    assert load_cover(_DC4_ASSET, _DC4_SHA256).shape == (1024, 1024, 3)
    qm4 = files("clangor_visualis_machina").joinpath("artwork", _QM4_ASSET).read_bytes()
    assert len(qm4) == 137_707
    assert hashlib.sha256(qm4).hexdigest() == _QM4_SHA256
    assert load_cover(_QM4_ASSET, _QM4_SHA256).shape == (1024, 1024, 3)


@pytest.mark.parametrize(("asset", "sha256", "size"), list(_A01_RECEIPTS.values()))
def test_a01_cover_is_the_selected_receipt_file(asset: str, sha256: str, size: int) -> None:
    data = files("clangor_visualis_machina").joinpath("artwork", asset).read_bytes()
    assert len(data) == size
    assert hashlib.sha256(data).hexdigest() == sha256
    assert load_cover(asset, sha256).shape == (1024, 1024, 3)


def test_altered_bytes_are_refused_before_decoding() -> None:
    with pytest.raises(ArtworkError, match="SHA-256"):
        decode_cover(_artwork_bytes() + b"\0", _RECEIPT_SHA256)


def test_a_matching_digest_still_needs_a_jpeg() -> None:
    data = b"not an image"
    with pytest.raises(ArtworkError, match="JPEG"):
        decode_cover(data, hashlib.sha256(data).hexdigest())


@pytest.mark.parametrize("color_mode", ["truecolor", "256"])
def test_color_cover_paints_exactly_its_panel(color_mode: str) -> None:
    pixels = load_cover(_ASSET, _RECEIPT_SHA256)
    top, left, cols, rows = 3, 5, 20, 10
    frame = render_cover(
        pixels, cols=cols, rows=rows, tier="half", color_mode=color_mode, top=top, left=left
    )
    screen = _replay(frame, 40, 20)
    box = {(row, col) for row in range(top - 1, top - 1 + rows) for col in range(left, left + cols)}
    assert _painted(screen) == box
    colors = {screen.buffer[row][col].bg for row, col in box}
    assert len(colors) >= 4


def test_fine_detail_averages_as_light_not_as_srgb_codes() -> None:
    """A one-pixel black/white checkerboard must read as 50% light (sRGB 188).

    Averaging sRGB codes instead would give 128, the muddy gray this guards against.
    """
    y, x = np.indices((512, 512))
    checker = np.where((x + y) % 2 == 0, 255, 0).astype(np.uint8)
    pixels = np.repeat(checker[..., None], 3, axis=-1)
    frame = render_cover(pixels, cols=4, rows=2, tier="half", color_mode="truecolor", top=1, left=0)
    screen = _replay(frame, 10, 4)
    assert {screen.buffer[row][col].bg for row in range(2) for col in range(4)} == {"bcbcbc"}


@pytest.mark.parametrize("tier", ["half", "ascii"])
def test_colorless_cover_has_glyphs_inside_the_panel_and_no_sgr(tier: str) -> None:
    pixels = load_cover(_ASSET, _RECEIPT_SHA256)
    top, left, cols, rows = 2, 4, 24, 8
    frame = render_cover(
        pixels, cols=cols, rows=rows, tier=tier, color_mode="none", top=top, left=left
    )
    text = frame.decode("utf-8")
    assert _SGR.search(text) is None
    screen = _replay(text, 40, 16)
    box = {(row, col) for row in range(top - 1, top - 1 + rows) for col in range(left, left + cols)}
    ink = {
        (row, col)
        for row in range(screen.lines)
        for col in range(screen.columns)
        if screen.buffer[row][col].data != " "
    }
    assert ink
    assert ink <= box
    if tier == "ascii":
        assert all(ord(screen.buffer[row][col].data) < 128 for row, col in ink)
