"""Exercise Hourglass Bloom's seekable desktop lake and native/style agreement."""

from dataclasses import replace
from itertools import pairwise
from pathlib import Path

import numpy as np
import pytest

from clangor_visualis_machina.playalong.performer import Activity
from clangor_visualis_machina.playalong.visuals import LiveVisuals
from clangor_visualis_machina.viz.albums import build_scene
from clangor_visualis_machina.viz.albums.tin_pail_hepcats import (
    CHAPTERS,
    SCENES,
    HourglassBloomScene,
)
from clangor_visualis_machina.viz.audio import SILENT
from clangor_visualis_machina.viz.scene import Frame, Movement
from clangor_visualis_machina.viz.score import Score
from clangor_visualis_machina.viz.stage import Stage
from clangor_visualis_machina.viz.styles import Style, StyleScene
from clangor_visualis_machina.viz.surface import Surface

ROOT = Path(__file__).resolve().parents[1]
MEMBERS = (
    "Juniper Pell",
    "Rook Halliday",
    "Marlo Fennick",
    "Tansy Burl",
    "Ossie Crane",
    "Dorrie Mudd",
)


def _movement(index=0):
    return Movement(
        "tin_pail_hepcats", index, 12, "Cue", SCENES[index], "CUE", 240, (), 120, (4, 4), 6006
    )


def _frame(t=35, score=None):
    return Frame(t, t, 1 / 30, 1, t / 240, SILENT, None, score, None)


def _picture(scene, frame):
    surface = Surface(64, 24, 2, 3)
    scene.render(surface, frame)
    return surface.rgb.copy()


@pytest.mark.parametrize("index", range(12))
def test_cues_stay_composed_in_silence_and_seek_exactly(index):
    movement = _movement(index)
    scene = build_scene(movement)
    assert isinstance(scene, HourglassBloomScene)
    first = _picture(scene, _frame())
    _picture(scene, _frame(190))
    scene.seek()
    np.testing.assert_array_equal(first, _picture(scene, _frame()))
    np.testing.assert_array_equal(first, _picture(build_scene(movement), _frame()))
    assert np.isfinite(first).all()
    # The sky and the lake both carry visible structure, and the picture keeps moving.
    assert first[: first.shape[0] // 2].std() > 0.006
    assert first[first.shape[0] // 2 :].std() > 0.006
    assert not np.allclose(first, _picture(scene, _frame(50)))


def test_chapters_change_palette_and_composition():
    pictures = [_picture(build_scene(_movement(index)), _frame(120)) for index in range(12)]
    for left, right in pairwise(pictures):
        assert np.abs(left - right).mean() > 0.004
    assert len({chapter.axis for chapter in CHAPTERS}) >= 2


@pytest.mark.parametrize("member", MEMBERS)
def test_each_member_bends_geometry_and_still_mode_removes_it(member):
    score = Score.from_payload({"events": {member: [[33, 2, 60, 1, 0, 0, 0]]}})
    plain = _picture(build_scene(_movement(7)), _frame())
    active = _picture(build_scene(_movement(7)), _frame(score=score))
    assert np.abs(plain - active).max() > 0.00001
    still = _picture(build_scene(_movement(7)), replace(_frame(score=score), energy=0))
    np.testing.assert_array_equal(plain, still)


def test_score_moves_shape_not_overall_light():
    events = {member: [[t, 0.4, 60, 1, 0, 0, 0] for t in range(20, 35)] for member in MEMBERS}
    score = Score.from_payload({"events": events})
    plain = _picture(build_scene(_movement(0)), _frame())
    active = _picture(build_scene(_movement(0)), _frame(score=score))
    assert abs(float(plain.mean()) - float(active.mean())) < 0.01


def test_windows_take_turns_holding_focus():
    scene = build_scene(_movement(0))
    for tau in (0.0, 3.0, 9.0, 40.0):
        weights = scene._focus(tau, 4)
        assert weights.sum() == pytest.approx(1)
        assert np.count_nonzero(weights) <= 2


def test_style_preview_paints_the_native_cue_instead_of_a_generic_fractal():
    movement = _movement(3)
    style = Style.load(ROOT / "visual-groups/styles/V-06.toml")
    assert style.material == "bloom"
    native = _picture(build_scene(movement), _frame())
    preview = _picture(StyleScene(movement, style), _frame())
    np.testing.assert_array_equal(native, preview)


def test_style_preview_of_another_album_borrows_the_house_palette():
    movement = replace(_movement(), family="velvet_acacia", scene="resin-gate")
    style = Style.load(ROOT / "visual-groups/styles/V-06.toml")
    picture = _picture(StyleScene(movement, style), _frame())
    assert np.isfinite(picture).all() and picture.std() > 0.006


def test_v06_rejects_another_material(tmp_path):
    text = (ROOT / "visual-groups/styles/V-06.toml").read_text(encoding="utf-8")
    path = tmp_path / "V-06.toml"
    path.write_text(text.replace('material = "bloom"', 'material = "grain"'), encoding="utf-8")
    with pytest.raises(ValueError, match="hourglass bloom painter"):
        Style.load(path)


@pytest.mark.parametrize("motion", ["full", "reduced", "still"])
def test_monochrome_cues_hold_and_resize_in_all_motion_modes(motion):
    stage = Stage(60, 20, tier="half", color_mode="none")
    stage.open(_movement(5), None, None)
    assert stage.frame(35, 35, motion=motion)
    picture = stage.surface.rgb.copy()
    stage.frame(65, 35, motion=motion)
    np.testing.assert_array_equal(picture, stage.surface.rgb)
    assert len(set(stage.cells.glyph.ravel())) >= 3
    stage.resize(40, 15)
    assert stage.frame(65, 35, motion=motion)
    assert stage.cells.glyph.shape == (15, 40)


def test_unknown_scene_fails_instead_of_silently_using_other_art():
    with pytest.raises(ValueError, match="unknown Tin Pail Hepcats scene"):
        build_scene(replace(_movement(), scene="unknown"))


def _bloom_after(seconds, *, release_at=None):
    """Hold middle G from t=0 (optionally let go) and return the light the layer adds."""
    card = (ROOT / "visual-groups/V-06-hourglass-bloom.md").read_text(encoding="utf-8")
    visuals = LiveVisuals("tin_pail_hepcats", ("#0f3b3f", "#c9bfa5", "#8a63c9"), 3)
    assert f'playalong = "{visuals.look}"' in card and visuals.group == "V-06"
    visuals.feed([Activity("on", 1, 67, 0.9, 0, 0.0)])
    surface = Surface(60, 20, 2, 3, 2.0)
    for frame in range(1, int(seconds * 30) + 1):
        t = frame / 30
        if release_at is not None and abs(t - release_at) < 1e-9:
            visuals.feed([Activity("off", 1, 67, 0.0, 0, t)])
        surface.rgb[:] = 0.02
        visuals.paint(surface, t, "full")
    return surface.rgb - 0.02


def test_play_along_notes_open_windows_whose_petals_unfold_while_held():
    opening, open_ = _bloom_after(0.1), _bloom_after(1.0)
    assert (np.abs(open_).sum(axis=-1) > 0.004).sum() > (np.abs(opening).sum(axis=-1) > 0.004).sum()
    folding = _bloom_after(1.6, release_at=1.0)
    assert float(np.abs(folding).max()) > 0.004  # the hourglass tips while the window fades
