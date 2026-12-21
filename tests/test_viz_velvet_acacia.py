"""Exercise Softtrail Cartography's seekable trails and native/style agreement."""

from dataclasses import replace
from itertools import pairwise
from pathlib import Path

import numpy as np
import pytest

from clangor_visualis_machina.viz.albums import build_scene
from clangor_visualis_machina.viz.albums.velvet_acacia import SCENES, VelvetAcaciaScene
from clangor_visualis_machina.viz.audio import SILENT
from clangor_visualis_machina.viz.scene import Frame, Movement
from clangor_visualis_machina.viz.score import Score
from clangor_visualis_machina.viz.stage import Stage
from clangor_visualis_machina.viz.styles import Style, StyleScene
from clangor_visualis_machina.viz.surface import Surface

ROOT = Path(__file__).resolve().parents[1]


def _movement(index=0):
    # Chapters 0-5 are A-01 (six movements); 6-8 are A-02 (three movements).
    within, count = (index, 6) if index < 6 else (index - 6, 3)
    return Movement(
        "velvet_acacia", within, count, "Trail", SCENES[index], "TRAIL", 320, (), 96, (4, 4), 5005
    )


def _frame(t=35, score=None):
    return Frame(t, t, 1 / 30, 1, t / 320, SILENT, None, score, None)


def _picture(scene, frame):
    surface = Surface(64, 24, 2, 3)
    scene.render(surface, frame)
    return surface.rgb.copy()


@pytest.mark.parametrize("index", range(len(SCENES)))
def test_trails_stay_composed_in_silence_and_seek_exactly(index):
    movement = _movement(index)
    scene = build_scene(movement)
    assert isinstance(scene, VelvetAcaciaScene)
    first = _picture(scene, _frame())
    _picture(scene, _frame(190))
    scene.seek()
    repeated = _picture(scene, _frame())
    np.testing.assert_array_equal(first, repeated)
    np.testing.assert_array_equal(first, _picture(build_scene(movement), _frame()))
    assert np.isfinite(first).all()
    # Contrast within both halves leaves a visible sky, horizon and planted terrain.
    assert first[: first.shape[0] // 2].std() > 0.006
    assert first[first.shape[0] // 2 :].std() > 0.006
    assert not np.allclose(first, _picture(scene, _frame(50)))


def test_chapters_change_the_camera_and_terrain_composition():
    pictures = [
        _picture(build_scene(_movement(index)), _frame(120)) for index in range(len(SCENES))
    ]
    for left, right in pairwise(pictures):
        assert np.abs(left - right).mean() > 0.004


def test_nearby_plants_leave_continuously_before_the_world_recycles():
    scene = build_scene(_movement())
    for plant in scene.plants:
        crossing = float(plant[0] * 48 / 0.32)
        before = _picture(scene, _frame(crossing - 1 / 60))
        after = _picture(scene, _frame(crossing + 1 / 60))
        assert np.abs(before - after).mean() < 0.003


@pytest.mark.parametrize("part", ["drums", "Tavi Root", "Neri Coil", "Olin Reed", "Suri Halo"])
def test_each_performed_part_bends_geometry_without_needing_audio_analysis(part):
    score = Score.from_payload({"events": {part: [[34, 3, 60, 1, 0, 0, 0]]}})
    plain = _picture(build_scene(_movement()), _frame())
    active = _picture(build_scene(_movement()), _frame(score=score))
    assert np.abs(plain - active).max() > 0.00001
    # Still mode suppresses score influences before the painter receives them.
    still = _picture(build_scene(_movement()), replace(_frame(score=score), energy=0))
    np.testing.assert_array_equal(plain, still)


@pytest.mark.parametrize("index", [6, 7, 8])
def test_second_breath_ring_opens_with_the_clarinet(index):
    score = Score.from_payload({"events": {"Olin Reed": [[34, 3, 60, 1, 0, 0, 0]]}})
    plain = _picture(build_scene(_movement(index)), _frame())
    active = _picture(build_scene(_movement(index)), _frame(score=score))
    assert np.abs(plain - active).max() > 0.01


def test_style_preview_paints_the_native_trail_instead_of_a_generic_fractal():
    movement = _movement()
    style = Style.load(ROOT / "visual-groups/styles/V-05.toml")
    native = _picture(build_scene(movement), _frame())
    preview = _picture(StyleScene(movement, style), _frame())
    np.testing.assert_array_equal(native, preview)


@pytest.mark.parametrize("motion", ["full", "reduced", "still"])
def test_monochrome_trails_hold_and_resize_in_all_motion_modes(motion):
    stage = Stage(60, 20, tier="half", color_mode="none")
    stage.open(_movement(), None, None)
    assert stage.frame(35, 35, motion=motion)
    picture = stage.surface.rgb.copy()
    stage.frame(65, 35, motion=motion)
    np.testing.assert_array_equal(picture, stage.surface.rgb)
    assert len(set(stage.cells.glyph.ravel())) >= 3
    stage.resize(40, 15)
    assert stage.frame(65, 35, motion=motion)
    assert stage.cells.glyph.shape == (15, 40)


def test_unknown_scene_fails_instead_of_silently_using_other_art():
    with pytest.raises(ValueError, match="unknown Velvet Acacia scene"):
        build_scene(replace(_movement(), scene="unknown"))
