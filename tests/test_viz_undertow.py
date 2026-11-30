"""Exercise Drowning Collective's native paintings (A-02 and A-03) with real Stage contracts.

Tiny object-row scores follow the same normalizer as bundled extraction. Tests measure
visible pictures, exact holds, seek reconstruction and conservative rasterized flash risk;
no media playback, desktop session, network or package archive is needed.
"""

from dataclasses import replace

import numpy as np
import pytest

from clangor_visualis_machina.viz.albums.undertow import build_scene
from clangor_visualis_machina.viz.audio import SILENT
from clangor_visualis_machina.viz.fx import tone_map
from clangor_visualis_machina.viz.glyphs import fit
from clangor_visualis_machina.viz.png import rasterize
from clangor_visualis_machina.viz.safety import FlashMeter
from clangor_visualis_machina.viz.scene import Frame, Movement
from clangor_visualis_machina.viz.score import Score, Section, normalize_track
from clangor_visualis_machina.viz.surface import Surface

_DC2 = ("seam", "shoal", "shelf", "fault", "hollow", "estuary")
_DC3 = (
    "borrowed-light",
    "shoal-in-sevens",
    "slack-water",
    "up-for-air",
    "lopsided-swim",
    "hole-in-the-reef",
    "three-moons-one-tide",
    "everybody-float",
)
_SCENES = _DC2 + _DC3
_DURATIONS = (268, 248, 292, 276, 232, 316, 285, 253, 259, 250, 244, 248, 268, 246)
# Buoyant's quarter-note tempo and meter per track, as its archive records them.
_DC3_TIME = (
    (122, (4, 4)),
    (120, (7, 8)),
    (116, (5, 4)),
    (88, (4, 4)),
    (126, (9, 8)),
    (126, (4, 4)),
    (132, (7, 4)),
    (150, (12, 8)),
)
_PALETTE = ("#07151b", "#337778", "#d4ccb0")
_COUNT = len(_SCENES)


def _movement(index):
    bpm, meter = (84, None) if index < 6 else _DC3_TIME[index - 6]
    return Movement(
        "undertow",
        index,
        _COUNT,
        "DC",
        _SCENES[index],
        _SCENES[index],
        _DURATIONS[index],
        _PALETTE,
        bpm,
        meter,
        2200 + index,
    )


def _frame(tau=60, **changes):
    return replace(Frame(2, tau, 1 / 30, 1, 0.3, SILENT, None, None, None), **changes)


def _score(voice=None, scale=1):
    rows = []
    for i, onset in enumerate(np.arange(0, 5, 0.125)):
        specs = (
            ("piano", "note", "right", 72),
            ("piano", "note", "left", 50),
            ("bass", "note", "question", 38),
            ("drums", "hit", "kick", 36),
            ("drums", "hit", "snare", 38),
            ("memory", "noise", "piano-memory", 72),
        )
        for part, kind, name, pitch in specs:
            if voice is not None and name != voice:
                continue
            rows.append(
                dict(
                    part=part,
                    kind=kind,
                    voice=name,
                    time=float(onset),
                    duration=0.6,
                    midi=pitch + (i % 3 if part == "piano" else 0),
                    velocity=0.65 * scale,
                    pan=0,
                )
            )
    return Score.from_payload(normalize_track("undertow", {"events": rows}))


@pytest.mark.parametrize("index", range(_COUNT))
def test_pictures_are_seeded_finite_and_move_without_fabricated_audio(index):
    """Silent fallback remains a composed, moving painting rather than a frozen blank."""
    a, b = build_scene(_movement(index)), build_scene(_movement(index))
    sa, sb = Surface(80, 24, 2, 4), Surface(80, 24, 2, 4)
    pictures = []
    for tau in (20, 21, 120, 220):
        a.render(sa, _frame(tau))
        b.render(sb, _frame(tau))
        np.testing.assert_array_equal(sa.rgb, sb.rgb)
        assert sa.rgb.dtype == np.float32 and np.isfinite(sa.rgb).all()
        assert np.ptp(sa.rgb) > 0.015
        pictures.append(sa.rgb.copy())
    assert not np.array_equal(pictures[0], pictures[1])
    assert np.mean(np.abs(pictures[0] - pictures[-1])) > 0.0001


@pytest.mark.parametrize("index", range(_COUNT))
def test_hold_resize_and_seek_reconstruct_complete_pictures(index):
    """Held pixels ignore arriving music; resize/seek cannot retain a stale-size image."""
    scene = build_scene(_movement(index))
    surface = Surface(72, 20, 2, 4)
    scene.render(surface, _frame(score=_score()))
    held = surface.rgb.copy()
    for t in (11, 500, 1000):
        scene.render(surface, _frame(dt=0, t=t, score=_score(), progress=0.99))
        np.testing.assert_array_equal(surface.rgb, held)
    small = Surface(31, 12, 1, 2)
    scene.resize(small)
    scene.render(small, _frame(20, score=_score()))
    assert small.rgb.shape == (24, 31, 3) and np.isfinite(small.rgb).all()
    scene.seek()
    fresh, other = build_scene(_movement(index)), Surface(31, 12, 1, 2)
    scene.render(small, _frame(31, score=_score()))
    fresh.render(other, _frame(31, score=_score()))
    np.testing.assert_array_equal(small.rgb, other.rgb)


@pytest.mark.parametrize("index", range(_COUNT))
def test_zero_energy_ignores_score_audio_and_section(index):
    """Still/zero-energy geometry cannot accidentally follow uncalmed incoming signals."""
    a, b = build_scene(_movement(index)), build_scene(_movement(index))
    sa, sb = Surface(60, 18, 2, 4), Surface(60, 18, 2, 4)
    hostile = replace(
        SILENT,
        bass=1,
        mid=1,
        treble=1,
        kick=1,
        snare=1,
        hat=1,
        slow_bass=1,
        travel=100,
        bands=np.ones(7, dtype=np.float32),
    )
    for tau in (10, 11, 30):
        a.render(
            sa,
            _frame(
                tau,
                energy=0,
                levels=hostile,
                score=_score(),
                section=Section("union", 0, 10, "union", 1),
                progress=0.99,
            ),
        )
        b.render(sb, _frame(tau, energy=0))
        np.testing.assert_array_equal(sa.rgb, sb.rgb)


@pytest.mark.parametrize("index", range(_COUNT))
def test_piano_hands_have_distinct_visible_routes(index):
    """Changing the scored speaker changes the painting even with identical audio envelopes."""
    a, b = build_scene(_movement(index)), build_scene(_movement(index))
    sa, sb = Surface(80, 24, 2, 4), Surface(80, 24, 2, 4)
    right, left = _score("right"), _score("left")
    for _ in range(30):
        a.render(sa, _frame(score=right))
        b.render(sb, _frame(score=left))
    assert np.mean(np.abs(sa.rgb - sb.rgb)) > 0.00001
    assert np.max(np.abs(sa.rgb - sb.rgb)) > 0.02


@pytest.mark.parametrize("index", range(_COUNT))
@pytest.mark.parametrize("energy,rate", [(1, 1), (0.35, 0.22)])
def test_fast_attacks_do_not_flash_rasterized_paintings(index, energy, rate):
    """Adversarial envelopes exercise the same conservative regional heuristic as playback."""
    scene = build_scene(_movement(index))
    surface = Surface(80, 24, 2, 4)
    meter = FlashMeter()
    score = _score(scale=energy)
    for tick in range(76):
        t = tick / 30
        pulse = float((t * 4) % 1 < 0.24)
        levels = replace(
            SILENT,
            bass=pulse,
            mid=1 - pulse,
            treble=pulse,
            slow_bass=0.5,
            kick=pulse,
            snare=1 - pulse,
            hat=pulse,
        ).calmed(energy)
        scene.render(
            surface, _frame(t * rate, dt=rate / 30, t=t, energy=energy, levels=levels, score=score)
        )
        tone_map(surface)
        meter.push(t, rasterize(fit(surface.rgb, "octant"), cell_px=(2, 4)))
    report = meter.report()
    assert report["passed"], report


def test_chapters_are_distinct_compositions():
    """Every scene key selects a different spatial design, not a palette-only variation."""
    pictures = []
    for index in range(_COUNT):
        surface = Surface(80, 24, 2, 4)
        build_scene(_movement(index)).render(surface, _frame())
        pictures.append(surface.rgb.copy())
    for i, image in enumerate(pictures):
        for other in pictures[i + 1 :]:
            assert np.mean(np.abs(image - other)) > 0.001


def test_unknown_scene_is_rejected():
    """A malformed known-album scene cannot silently fall back to a different composition."""
    with pytest.raises(ValueError, match="unknown undertow scene"):
        build_scene(replace(_movement(0), scene="unknown"))


def test_a_dense_counterhand_cannot_erase_the_other_hands_note():
    """A quiet right-hand mark survives more than twenty newer left-hand attacks."""
    left = [
        dict(
            part="piano",
            kind="note",
            time=1.8 + i * 0.003,
            duration=0.1,
            midi=50 + i % 3,
            velocity=0.6,
            voice="left",
        )
        for i in range(40)
    ]
    right = dict(
        part="piano", kind="note", time=0.8, duration=0.4, midi=74, velocity=0.6, voice="right"
    )
    images = []
    for rows in (left, [right, *left]):
        scene, surface = build_scene(_movement(0)), Surface(100, 32, 2, 4)
        score = Score.from_payload(normalize_track("undertow", {"events": rows}))
        # A fresh zero step leaves deformation at rest, isolating visible note marks.
        scene.render(surface, _frame(dt=0, score=score))
        images.append(surface.rgb.copy())
    assert np.max(np.abs(images[0] - images[1])) > 0.001


@pytest.mark.parametrize("index", range(_COUNT))
def test_authoritative_score_does_not_turn_cymbals_into_piano_motion(index):
    """Whole-mix treble and mids cannot move silent scored piano hands."""
    score = _score("question")
    a, b = build_scene(_movement(index)), build_scene(_movement(index))
    sa, sb = Surface(60, 18, 2, 4), Surface(60, 18, 2, 4)
    loud_bands = replace(SILENT, mid=1, treble=1)
    for _ in range(20):
        a.render(sa, _frame(score=score, levels=loud_bands))
        b.render(sb, _frame(score=score))
    np.testing.assert_array_equal(sa.rgb, sb.rgb)


def _sectioned(sections, rows):
    """A Buoyant-shaped score: named sections and object rows in movement seconds."""
    track = {
        "events": rows,
        "sections": [{"name": n, "start": a, "end": b} for n, a, b in sections],
    }
    return Score.from_payload(normalize_track("undertow", track))


def _picture(scene_key, t, score, tau=40.0):
    index = _SCENES.index(scene_key)
    scene = build_scene(_movement(index))
    surface = Surface(80, 24, 2, 4)
    section = score.section(t)
    scene.render(surface, _frame(tau, t=t, score=score, section=section))
    return surface.rgb.copy()


def _amber_mass(rgb):
    """Warm excess: red above blue, summed; Buoyant's amber is the only warm pigment."""
    return float(np.clip(rgb[..., 0] - rgb[..., 2], 0, None).sum())


def test_borrowed_light_earns_amber_only_in_the_last_two_hooks():
    """The bent surface takes an amber seam in Hook3, not in Hook1 (Borrowed Light scene)."""
    palette = ("#041019", "#56656b", "#d4a24c")
    score = _sectioned([("Hook1", 0, 20), ("A3", 20, 40), ("Hook3", 40, 60)], [])
    pictures = {}
    for t in (15.0, 55.0):
        scene = build_scene(replace(_movement(6), palette=palette))
        surface = Surface(80, 24, 2, 4)
        scene.render(surface, _frame(40, t=t, score=score, section=score.section(t)))
        pictures[t] = surface.rgb.copy()
    assert _amber_mass(pictures[55.0]) > 1.5 * _amber_mass(pictures[15.0]) + 0.05


def test_hole_in_the_reef_opens_its_centre_in_the_hole():
    """The two silent bars draw the widest dark opening, wider than the Ladder's first bar."""
    score = _sectioned([("Ladder", 0, 15.2), ("Hole", 15.2, 19.0), ("Drop", 19.0, 50)], [])
    ladder, hole = _picture("hole-in-the-reef", 0.5, score), _picture("hole-in-the-reef", 18, score)
    surface = Surface(80, 24, 2, 4)
    centre = np.abs(surface.u / surface.half_w) < 0.3
    low = surface.v > 0.6
    assert hole[centre & low].mean() < 0.7 * ladder[centre & low].mean()


def test_up_for_air_rises_one_step_per_note_in_the_space():
    """The body sits higher after the Space's melody than before it."""
    rows = [
        dict(
            part="piano",
            kind="note",
            voice="right",
            time=10 + 2 * k,
            duration=1.5,
            midi=72,
            velocity=0.6,
            pan=0,
        )
        for k in range(8)
    ]
    score = _sectioned([("Solo", 0, 10), ("Space", 10, 30), ("Hook3", 30, 50)], rows)
    before, after = _picture("up-for-air", 5, score), _picture("up-for-air", 40, score)
    surface = Surface(80, 24, 2, 4)
    band = (surface.v > 0.55) & (surface.v < 0.7)
    assert after[band].mean() > before[band].mean() + 0.002


def test_everybody_float_leaves_the_floor_in_the_coda():
    """In the Coda the cluster floats clear: the band just above the floor empties."""
    score = _sectioned([("A1", 0, 30), ("Coda", 30, 60)], [])
    verse, coda = _picture("everybody-float", 20, score), _picture("everybody-float", 55, score)
    surface = Surface(80, 24, 2, 4)
    band = (surface.v > 0.62) & (surface.v < 0.8) & (np.abs(surface.u / surface.half_w) < 0.4)
    assert coda[band].mean() < 0.8 * verse[band].mean()


def test_shoal_loses_bodies_through_the_outro():
    """The shoal thins one body per Outro bar, as the riff loses its notes."""
    score = _sectioned([("Hook4", 0, 20), ("Outro", 20, 34)], [])
    full, late = _picture("shoal-in-sevens", 10, score), _picture("shoal-in-sevens", 31, score)
    assert late.sum() < full.sum() - 0.5


def test_slack_water_builds_a_row_of_points_in_the_stops():
    """Each gap note of the Stops leaves a teal point; eight notes leave more than one."""
    rows = [
        dict(
            part="piano",
            kind="note",
            voice="right",
            time=2 + 2.5 * k,
            duration=0.7,
            midi=70 + k,
            velocity=0.6,
            pan=0,
        )
        for k in range(8)
    ]
    score = _sectioned([("Hook2", 0, 1), ("Stops", 1, 22), ("Solo", 22, 60)], rows)
    early, late = _picture("slack-water", 2.5, score), _picture("slack-water", 21.5, score)
    surface = Surface(80, 24, 2, 4)
    row = np.abs(surface.v + 0.62) < 0.05
    assert late[row][:, 1].sum() > early[row][:, 1].sum() + 0.05


def test_three_moons_holds_the_key_body_through_a_long_cycle_root():
    """A D flat root held for two bars keeps its body emphasized after six seconds."""
    rows = [
        dict(
            part="bass",
            kind="bass",
            voice="cycle",
            time=6.4,
            duration=6.25,
            midi=37,
            velocity=0.7,
            pan=0,
        )
    ]
    held = _sectioned([("Hook1", 0, 0.1), ("Cycle", 0.1, 26)], rows)
    empty = _sectioned([("Hook1", 0, 0.1), ("Cycle", 0.1, 26)], [])
    t = 6.4 + 6.0  # still inside the held root, past any short onset window
    with_root, without = (
        _picture("three-moons-one-tide", t, held),
        _picture("three-moons-one-tide", t, empty),
    )
    surface = Surface(80, 24, 2, 4)
    near_db = (np.abs(surface.u / surface.half_w - 0.06) < 0.3) & (np.abs(surface.v + 0.34) < 0.32)
    assert with_root[near_db].mean() > without[near_db].mean() + 0.003


def test_shoal_fits_all_seven_fish_on_a_narrow_stage():
    """On the 44x22 stage an 80x24 terminal leaves beside the cover, no fish leaves the canvas."""
    score = _sectioned([("Hook1", 0, 60)], [])
    scene = build_scene(_movement(7))
    surface = Surface(44, 22, 2, 4)
    scene.render(surface, _frame(40, t=20.0, score=score, section=score.section(20.0)))
    # A body is the only pigment bright and tall enough to fill three rows of the shoal's band.
    band = (surface.v > -0.1) & (surface.v < 0.7)
    body = ((surface.rgb.max(axis=2) > 0.12) & band).sum(axis=0) >= 3
    columns = np.flatnonzero(body)
    runs = 1 + np.count_nonzero(np.diff(columns) > 1)
    assert runs >= 6  # seven fish, two of which may touch
    assert columns.max() < surface.w - 4


def test_beat_slots_forget_the_previous_bar():
    """Just after a bar line, last bar's last kick no longer fills a ring (Borrowed Light)."""
    bar = 4 * 60 / 122
    rows = [
        dict(
            part="drums",
            kind="hit",
            voice="kick",
            time=3.75 * bar,
            duration=0.1,
            midi=36,
            velocity=0.9,
            pan=0,
        )
    ]
    score = _sectioned([("A1", 0, 40)], rows)
    empty = _sectioned([("A1", 0, 40)], [])
    t = 4 * bar + 0.15  # past the 0.6 s crack window, inside the old slot fade
    assert np.allclose(
        _picture("borrowed-light", t, score), _picture("borrowed-light", t, empty), atol=1e-4
    )
