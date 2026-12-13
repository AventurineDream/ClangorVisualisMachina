"""Exercise Coupon Seance A-04's vellum paintings with real scene contracts.

Tiny object-row scores follow the same normalizer as bundled extraction. Tests measure
visible paper pictures, exact holds, still frames, color variety, and the stamped
hinge phrases; no media playback or package archive is needed.
"""

from dataclasses import replace

import numpy as np
import pytest

from clangor_visualis_machina.viz.albums.vellum import _SCENES, build_scene
from clangor_visualis_machina.viz.audio import SILENT
from clangor_visualis_machina.viz.scene import Frame, Movement
from clangor_visualis_machina.viz.score import Score, Section, normalize_track
from clangor_visualis_machina.viz.surface import Surface

_SCENE_KEYS = (
    "vellum-pan-yard",
    "kopanitsa-parchment-wheel",
    "radial-subfloor-papyrus",
    "manila-gong-corridor",
)
_PALETTES = (
    ("#e8dec8", "#b89f82", "#e07a68", "#64b6a4", "#9e7cc8", "#e8b856"),
    ("#e5d9c3", "#9e7b88", "#4fb3bf", "#e88d5a", "#7884d4", "#dce068"),
    ("#ebe1cd", "#c49a6c", "#d96b98", "#68b88e", "#5da6dc", "#ede07b"),
    ("#e6d8be", "#6f789a", "#eb8c78", "#88c98c", "#cf7eb8", "#f2cf7e"),
)
_TIME = ((160, (4, 4)), (140, (7, 8)), (180, (12, 8)), (150, (5, 4)))
_DURATIONS = (326, 330, 331, 327)


def _movement(index):
    bpm, meter = _TIME[index]
    return Movement(
        "vellum",
        index,
        4,
        "Antiphons for Heavy Shoes",
        _SCENE_KEYS[index],
        _SCENE_KEYS[index],
        _DURATIONS[index],
        _PALETTES[index],
        bpm,
        meter,
        4400 + index,
    )


def _score():
    rows = []
    for i, onset in enumerate(np.arange(0, 6, 0.25)):
        for part, kind, pitch in (
            ("bass", "note", 38),
            ("keys", "tine", 72),
            ("ether", "blip", 84),
            ("violin", "bow", 76),
            ("bowed", "chop", 55),
        ):
            rows.append(
                dict(
                    part=part,
                    kind=kind,
                    voice="test",
                    time=float(onset),
                    duration=0.5,
                    midi=pitch + (i % 3),
                    velocity=0.7,
                    pan=0,
                )
            )
    return Score.from_payload(normalize_track("vellum", {"events": rows}))


def _frame(t=3.0, tau=60.0, **changes):
    base = Frame(t, tau, 1 / 30, 1, 0.3, SILENT, None, _score(), None)
    return replace(base, **changes)


@pytest.mark.parametrize("index", range(4))
def test_pictures_are_seeded_colorful_and_move(index):
    """Each axis paints a deterministic, many-colored paper picture that travels."""
    a, b = build_scene(_movement(index)), build_scene(_movement(index))
    sa, sb = Surface(96, 28, 2, 4), Surface(96, 28, 2, 4)
    pictures = []
    for tau in (20.0, 21.0, 120.0):
        a.render(sa, _frame(tau=tau))
        b.render(sb, _frame(tau=tau))
        np.testing.assert_array_equal(sa.rgb, sb.rgb)
        assert sa.rgb.dtype == np.float32 and np.isfinite(sa.rgb).all()
        # Worn paper stays light while pastel roles separate by hue, not just value.
        assert sa.rgb.mean() > 0.35
        chroma = sa.rgb.max(axis=-1) - sa.rgb.min(axis=-1)
        assert (chroma > 0.04).mean() > 0.08
        pictures.append(sa.rgb.copy())
    assert not np.array_equal(pictures[0], pictures[1])
    assert np.mean(np.abs(pictures[0] - pictures[-1])) > 0.001


@pytest.mark.parametrize("index", range(4))
def test_hold_and_still_replay_exact_pixels(index):
    """Zero dt holds the picture; still captures its instant deterministically."""
    scene = build_scene(_movement(index))
    surface = Surface(80, 24, 2, 4)
    scene.render(surface, _frame(t=30.0, tau=30.0))
    held = surface.rgb.copy()
    scene.render(surface, _frame(t=31.0, tau=30.0, dt=0.0))
    np.testing.assert_array_equal(surface.rgb, held)

    still_a, still_b = build_scene(_movement(index)), build_scene(_movement(index))
    sa, sb = Surface(80, 24, 2, 4), Surface(80, 24, 2, 4)
    frame = _frame(t=90.0, tau=0.0, dt=0.0, energy=0.0)
    still_a.render(sa, frame)
    still_b.render(sb, frame)
    np.testing.assert_array_equal(sa.rgb, sb.rgb)
    assert np.ptp(sa.rgb) > 0.05


def test_stamp_appears_only_in_its_hinge_window():
    """The Lift stamp inks bold letters for its window and leaves other sections clean."""
    section = Section("Lift", 24.0, 48.0, "bridge", 0.78)
    surface = Surface(120, 34, 2, 4)
    scene = build_scene(_movement(0))
    scene.render(surface, _frame(t=23.0, tau=23.0, section=Section("Chant", 0, 24, "intro", 0.3)))
    before = surface.rgb.copy()
    scene.render(surface, _frame(t=27.0, tau=27.0, section=section))
    # Ink is much darker than paper; the stamp adds a clear block of it.
    dark_before = (before.mean(axis=-1) < 0.12).mean()
    dark_during = (surface.rgb.mean(axis=-1) < 0.12).mean()
    assert dark_during > dark_before + 0.004


def test_unknown_vellum_scene_is_rejected():
    """A misspelled scene key fails loudly instead of painting a fallback."""
    movement = replace(_movement(0), scene="vellum-pan-yrad")
    with pytest.raises(ValueError, match="unknown vellum scene"):
        build_scene(movement)
    assert set(_SCENES) == set(_SCENE_KEYS)
