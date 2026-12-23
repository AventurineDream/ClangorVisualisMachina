"""Check that the installed family and submission preview show the same performances."""

import tomllib
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from clangor_visualis_machina.playalong.visuals import FAMILY_GROUPS
from clangor_visualis_machina.viz.albums import build_scene
from clangor_visualis_machina.viz.albums.last_lamp_service import ApertureScene
from clangor_visualis_machina.viz.audio import SILENT
from clangor_visualis_machina.viz.scene import Frame, Movement
from clangor_visualis_machina.viz.score import Score
from clangor_visualis_machina.viz.stage import Stage
from clangor_visualis_machina.viz.styles import Style, StyleScene
from clangor_visualis_machina.viz.surface import Surface

ROOT = Path(__file__).resolve().parents[1]
SCORES = sorted(ROOT.glob("albums/B-10-*/A-01-*/performance/*.toml"))


@pytest.fixture(params=range(len(SCORES)))
def movement(request):
    """Use each editable score's actual cue, as the archive will."""
    index = request.param
    score = tomllib.loads(SCORES[index].read_text())
    return Movement(
        "last_lamp_service",
        index,
        len(SCORES),
        score["title"],
        score["scene"],
        score["title"].upper(),
        score["duration"],
        (),
        score["tempo"],
        (score.get("beats_per_bar", 4), 4),
        317,
    )


def test_native_picture_matches_study_after_seek(movement):
    """Silence and unrelated player seeds must preserve each selected composition."""
    assert FAMILY_GROUPS[movement.family] == "V-10"
    native = build_scene(movement)
    assert isinstance(native, ApertureScene)
    style = Style.load(ROOT / "visual-groups/styles/V-10.toml")
    study = StyleScene(replace(movement, seed=906), style)
    surface = Surface(52, 19, 2, 3)

    def paint(scene, t):
        scene.render(surface, Frame(t, t, 0, 1, t / movement.duration_s, SILENT, None, None, None))
        return surface.rgb.copy()

    native.resize(surface)
    study.resize(surface)
    start = paint(native, 15)
    assert np.isfinite(start).all() and start.std() > 0.01
    np.testing.assert_array_equal(start, paint(study, 15))
    assert not np.allclose(start, paint(native, 92))
    native.seek()
    np.testing.assert_array_equal(start, paint(native, 15))


def test_small_monochrome_player_holds_picture(movement):
    """A tiny terminal can pause each composition and hold it in still mode."""
    stage = Stage(40, 12, tier="half", color_mode="none")
    stage.open(movement, None, None)
    assert stage.frame(12, 4, motion="reduced")
    assert not stage.frame(12, 4, motion="reduced")
    stage.frame(13, 4, motion="still")
    assert not stage.frame(31, 4, motion="still")


def test_mistyped_scene_cannot_silently_reuse_another_picture(movement):
    with pytest.raises(ValueError, match="scene"):
        build_scene(replace(movement, scene="missing-cue"))


def test_kit_moves_the_architecture(movement):
    """Studio exports the kit under drums, separately from its player's bass."""
    painter = build_scene(movement)
    surface = Surface(100, 35, 2, 3)
    painter.resize(surface)
    t = 16.0
    frame = Frame(t, t, 0, 1, t / movement.duration_s, SILENT, None, None, None)
    painter.render(surface, frame)
    reference = surface.rgb.copy()
    score = Score.from_payload(
        {
            "voices": ["", "kit"],
            "events": {"drums": [[15.98, 0.15, 38, 1, 0, 0, 1]]},
        }
    )
    painter.render(surface, replace(frame, score=score))
    assert not np.array_equal(reference, surface.rgb)
