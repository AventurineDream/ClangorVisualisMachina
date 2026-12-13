"""The scene's answer to the listener's notes: per-group looks, safe light, exact holds."""

from __future__ import annotations

import numpy as np
import pytest

from clangor_visualis_machina.native import _ALBUM_DATA
from clangor_visualis_machina.playalong.performer import Activity
from clangor_visualis_machina.playalong.visuals import FAMILY_GROUPS, LOOKS, LiveVisuals
from clangor_visualis_machina.viz.safety import FlashMeter
from clangor_visualis_machina.viz.surface import Surface

PALETTE = ("#1b1030", "#ff3a20", "#40e0d0", "#ffd700", "#e0e0ff")
ALL_LOOKS = sorted({*LOOKS.values(), "halo"})
_LUMA = np.array([0.2126, 0.7152, 0.0722])


def _srgb8(linear: np.ndarray) -> np.ndarray:
    linear = np.clip(linear, 0, 1)
    encoded = np.where(linear <= 0.0031308, 12.92 * linear, 1.055 * linear ** (1 / 2.4) - 0.055)
    return np.round(encoded * 255).astype(np.uint8)


def _visuals(look: str) -> LiveVisuals:
    visuals = LiveVisuals("", PALETTE, 7)
    visuals.look = look
    return visuals


def _surface(level: float = 0.02) -> Surface:
    surface = Surface(60, 20, 2, 3, 2.0)
    surface.rgb[:] = level
    return surface


def _mash(t: float) -> list[tuple[int, int, bool]]:
    """Adversarial playing: thirteen-note chords struck four times a second."""
    on = (t * 4) % 1 < 0.5
    return [(int(t * 4) * 20 + i, 60 + i, on) for i in range(13)]


def _trill(t: float) -> list[tuple[int, int, bool]]:
    """Two keys alternated fifteen times a second, an octave and a fifth apart."""
    k = int(t * 15)
    return [(k, 60 if k % 2 else 79, (t * 15) % 1 < 0.6)]


def _play(visuals, pattern, *, seconds=3.0, fps=30, level=0.02, motion="full", meter=None):
    """Feed a pattern frame by frame; return the last surface and the light added."""
    sounding: dict[int, int] = {}
    added = []
    surface = _surface(level)
    for frame in range(int(seconds * fps)):
        t = frame / fps
        wanted = {note: midi for note, midi, on in pattern(t) if on}
        events = [
            Activity("on", note, midi, 1.0, note % 5, t)
            for note, midi in wanted.items()
            if note not in sounding
        ]
        events += [
            Activity("off", note, midi, 0.0, note % 5, t)
            for note, midi in sounding.items()
            if note not in wanted
        ]
        sounding = wanted
        visuals.feed(events)
        surface.rgb[:] = level
        visuals.paint(surface, 1000.0 + t, motion)
        added.append(float((surface.rgb @ _LUMA).mean()) - level)
        if meter is not None:
            meter.push(t, _srgb8(surface.rgb))
    return surface, added


def test_every_album_family_answers_with_its_visual_groups_look() -> None:
    families = {family for family, _ in _ALBUM_DATA.values()} | {"velvet_acacia"}
    assert families <= set(FAMILY_GROUPS)
    assert set(FAMILY_GROUPS.values()) == set(LOOKS)
    assert len(set(LOOKS.values())) == len(LOOKS)  # each group plays along its own way
    assert LiveVisuals("forest", PALETTE).look == "growth"
    assert LiveVisuals("unknown family", PALETTE).look == "halo"


@pytest.mark.parametrize("look", ALL_LOOKS)
@pytest.mark.parametrize("pattern", [_mash, _trill], ids=["chords", "trill"])
@pytest.mark.parametrize("level", [0.02, 0.5], ids=["dark", "light"])
def test_mashing_keys_never_flashes(look: str, pattern, level: float) -> None:
    meter = FlashMeter()
    _play(_visuals(look), pattern, level=level, meter=meter)
    report = meter.report()
    assert report["passed"], report["violations"]
    assert report["max_mean_delta_100ms"] <= 0.04


@pytest.mark.parametrize("look", ALL_LOOKS)
def test_a_note_shows_on_the_next_frame_and_fades_when_let_go(look: str) -> None:
    visuals = _visuals(look)
    surface = _surface()
    visuals.paint(surface, 0.0, "full")
    assert not visuals.active
    visuals.feed([Activity("on", 1, 67, 0.8, 0, 0.0)])
    surface.rgb[:] = 0.02
    visuals.paint(surface, 1 / 30, "full")
    assert visuals.active and float(np.abs(surface.rgb - 0.02).max()) > 0.01
    visuals.feed([Activity("off", 1, 67, 0.0, 0, 0.1)])
    for frame in range(2, 30 * 12):
        surface.rgb[:] = 0.02
        visuals.paint(surface, frame / 30, "full")
    assert not visuals.active
    assert np.allclose(surface.rgb, 0.02)


@pytest.mark.parametrize("look", ALL_LOOKS)
def test_reduced_motion_is_dimmer_and_still_draws_nothing(look: str) -> None:
    _, full = _play(_visuals(look), _mash)
    _, reduced = _play(_visuals(look), _mash, motion="reduced")
    assert 0 < max(reduced) < max(full)
    surface, still = _play(_visuals(look), _mash, motion="still")
    assert max(abs(light) for light in still) < 1e-6 and np.allclose(surface.rgb, 0.02)


def test_the_same_playing_draws_the_same_picture() -> None:
    first, _ = _play(_visuals("growth"), _mash, seconds=1.0)
    second, _ = _play(_visuals("growth"), _mash, seconds=1.0)
    assert np.array_equal(first.rgb, second.rgb)


def test_light_backgrounds_still_show_the_notes() -> None:
    for look in ALL_LOOKS:
        surface, _ = _play(_visuals(look), _mash, seconds=1.0, level=0.7)
        changed = np.abs(surface.rgb - 0.7).max(axis=-1) > 0.02
        assert changed.mean() > 0.002, look


def test_the_stage_holds_its_exact_picture_under_the_layer() -> None:
    from clangor_visualis_machina.viz.scene import Movement
    from clangor_visualis_machina.viz.stage import Stage

    movement = Movement("unknown", 0, 1, "Test", "ribbons", "Ribbons", 60, (), 120, (4, 4), 13)
    stage = Stage(40, 12, tier="half", color_mode="truecolor")
    stage.open(movement, None, None)
    stage.frame(1.0, 1.0, motion="full")
    held = stage._picture.copy()
    visuals = LiveVisuals("forest", PALETTE, 1)
    visuals.feed([Activity("on", 1, 64, 1.0, 0, 0.0)])
    stage.frame(1.0, 1.0, motion="full", overlay=visuals, now=0.1)
    assert np.array_equal(stage._picture, held)
    assert not np.array_equal(stage.surface.rgb, held)
    stage.frame(1.0, 1.0, motion="full")
    assert np.array_equal(stage.surface.rgb, held)
