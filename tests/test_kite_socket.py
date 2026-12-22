"""Exercise the puppet theatre through the player clock and terminal fitter."""

import numpy as np
import pytest

from clangor_visualis_machina.viz.scene import Movement
from clangor_visualis_machina.viz.score import Score
from clangor_visualis_machina.viz.stage import Stage


@pytest.mark.parametrize("index", range(4))
def test_wrong_foot_stage(index):
    stage = Stage(80, 24, tier="octant", color_mode="none")
    movement = Movement("kite_socket", index, 4, "", "", "", 300, (), None, None, 1)
    stage.open(movement, None, None)
    assert stage.frame(20, 20, motion="full")
    study = stage.surface.rgb.copy()
    assert study.std() > 0.05
    stage.frame(20.42, 20.42, motion="full")
    assert not np.array_equal(stage.surface.rgb, study)
    stage.seek()
    stage.frame(20, 20, motion="full")
    np.testing.assert_array_equal(stage.surface.rgb, study)
    stage.frame(21, 21, motion="still")
    still = stage.surface.rgb.copy()
    stage.frame(44, 44, motion="still")
    np.testing.assert_array_equal(stage.surface.rgb, still)
    stage.seek()
    stage.frame(20, 20, motion="reduced")
    assert not np.array_equal(stage.surface.rgb, study)

    # With the same pose clock a note can swivel an ear without retiming the glove.
    score = Score.from_payload({"events": {"Lumi Vale": [[20, 1, 72, 0.9, 0, 0, 0]]}})
    stage = Stage(80, 24, tier="octant", color_mode="none")
    stage.open(movement, None, score)
    stage.frame(20, 20, motion="full")
    assert not np.array_equal(stage.surface.rgb[:40], study[:40])
    np.testing.assert_array_equal(stage.surface.rgb[72:], study[72:])


def test_last_a_closes_the_gap_between_mitts():
    stage = Stage(144, 42, tier="octant", color_mode="truecolor")
    stage.open(Movement("kite_socket", 3, 4, "", "", "", 312, (), 180, (4, 4), 1), None, None)

    def center_green(bar):
        t = bar * 4 / 3
        stage.frame(t, t, motion="full")
        return stage.surface.rgb[107:113, 142:146, 1].mean()

    assert center_green(230) < 0.08
    assert center_green(231) > 0.15
