"""Carbon Parade continuity and score gates."""

import numpy as np
import pytest

from clangor_visualis_machina.viz.albums import build_scene
from clangor_visualis_machina.viz.albums.the_spare_keys import CHARTS, pressure, speaker
from clangor_visualis_machina.viz.audio import SILENT
from clangor_visualis_machina.viz.scene import Frame, Movement
from clangor_visualis_machina.viz.score import Score
from clangor_visualis_machina.viz.surface import Surface


@pytest.mark.parametrize("number", range(1, 7))
def test_paper(number):
    bpm, meter, *_ = CHARTS[number - 1]
    scene = build_scene(
        Movement("the_spare_keys", number - 1, 6, "", "", "", 380, (), bpm, (meter, 4), 7)
    )
    canvas = Surface(80, 24, 2, 3)
    scene.resize(canvas)

    def paint(t, tau, energy):
        scene.render(canvas, Frame(t, tau, 0, energy, 0, SILENT, None, None, None))
        return canvas.rgb.copy()

    first = paint(0, 0, 0)
    assert first.std() > 0.05
    assert not np.array_equal(first, paint(6, 6, 1))
    scene.seek()
    np.testing.assert_array_equal(first, paint(9, 0, 0))


def test_ticket_exchange():
    assert speaker(1, 14.9) is None
    assert speaker(1, 15) == "Iris Current"
    assert speaker(1, 22.5) == "Vera Rosin"
    score = Score.from_payload({"events": {"Vera Rosin": [[22.5, 0.1, 70, 0.8, 0, 0, 0]]}})

    def strength(t):
        return pressure(1, Frame(t, t, 0, 1, 0, SILENT, None, score, None))

    assert strength(23) == pytest.approx(0.8)
    assert strength(22.5) == strength(23.6) == 0
