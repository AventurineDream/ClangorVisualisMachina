"""Check Silt Ledger's deterministic plate, score response and held monochrome view."""

from dataclasses import replace

import numpy as np
import pytest

from clangor_visualis_machina.playalong.visuals import group_for
from clangor_visualis_machina.viz.albums import build_scene
from clangor_visualis_machina.viz.albums.silt_ledger import PALETTE, SCENES, SiltLedgerScene
from clangor_visualis_machina.viz.audio import SILENT
from clangor_visualis_machina.viz.scene import Frame, Movement
from clangor_visualis_machina.viz.score import Score
from clangor_visualis_machina.viz.stage import Stage
from clangor_visualis_machina.viz.surface import Surface


@pytest.fixture(params=range(4))
def movement(request):
    """Construct each native cue without relying on the private score files."""
    name = SCENES[request.param]
    return Movement(
        "silt_ledger", request.param, 4, name, name, name.upper(), 310, PALETTE, 92, (4, 4), 11
    )


def test_each_plate_is_seekable_and_reacts_to_both_players(movement):
    """Independent reed and mallet events must each alter the same quiet plate."""
    painter = build_scene(movement)
    assert isinstance(painter, SiltLedgerScene)
    assert group_for(movement.family) == "V-11"
    surface = Surface(72, 26, 2, 3)
    painter.resize(surface)
    frame = Frame(10, 10, 0, 1, 10 / 310, SILENT, None, None, None)

    def paint(at):
        painter.render(surface, at)
        return surface.rgb.copy()

    quiet = paint(frame)
    assert np.isfinite(quiet).all() and quiet.std() > 0.01
    for part, note in (
        ("Neri Vell", [9.8, 0.3, 57, 0.8, 0, 0, 0]),
        ("Ada Quill", [8.0, 4.0, 50, 0.8, 0, 0, 0]),
    ):
        score = Score.from_payload({"events": {part: [note]}})
        assert not np.allclose(quiet, paint(replace(frame, score=score)))
    painter.seek()
    np.testing.assert_array_equal(quiet, paint(frame))


def test_monochrome_still_holds_the_exact_frame(movement):
    """Still mode keeps the captured picture even while the music advances."""
    stage = Stage(40, 12, tier="half", color_mode="none")
    stage.open(movement, None, None)
    assert stage.frame(10, 10, motion="still")
    assert not stage.frame(30, 30, motion="still")


def test_unknown_scene_is_rejected(movement):
    """A mistyped scene cannot silently substitute another plate."""
    with pytest.raises(ValueError, match="scene"):
        build_scene(replace(movement, scene="missing"))
