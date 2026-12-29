"""Check the new Tin Pail scene identities and deterministic held pictures."""

import numpy as np

from clangor_visualis_machina.viz.albums.tin_pail_hepcats import SCENES, build_scene
from clangor_visualis_machina.viz.audio import SILENT
from clangor_visualis_machina.viz.scene import Frame, Movement
from clangor_visualis_machina.viz.surface import Surface


def test_quiet_buoy_pictures_hold_and_differ():
    """Each new scene paints deterministically and has a distinct layout."""
    pictures = []
    for index, slug in enumerate(
        ("pin-on-the-water", "folded-shore-waltz", "seven-steps-to-the-bank")
    ):
        assert slug in SCENES
        movement = Movement(
            "tin_pail_hepcats",
            index,
            3,
            slug,
            slug,
            slug.upper(),
            415,
            (),
            112,
            (4, 4),
            6000 + index,
        )
        scene = build_scene(movement)
        surface = Surface(96, 48, 1, 2)
        frame = Frame(25, 25, 0, 0, 25 / 415, SILENT, None, None, None)
        scene.render(surface, frame)
        held = surface.rgb.copy()
        scene.render(surface, frame)
        np.testing.assert_array_equal(held, surface.rgb)
        pictures.append(held)
    assert all(not np.array_equal(pictures[i], pictures[j]) for i in range(3) for j in range(i))
