"""Exercise Coupon Seance's haunt painters: A-02's six chapters and A-03's six rooms.

Score fixtures pass through `normalize_track("haunt", ...)`, the same path native extraction
uses, so these tests cover the object-row layout as well as the picture behavior.
"""

import itertools
from dataclasses import replace

import numpy as np
import pytest

from clangor_visualis_machina.viz.albums import coupon
from clangor_visualis_machina.viz.albums.haunt import (
    _MARK,
    _bow_extension,
    _bow_progress,
    _coda_widen,
    _ellipse_reach,
    _entry_time,
    _fold_depth,
    _Haunt,
    _mark_weight,
    _moon_radii,
    _quantized,
    _ribbon_span,
    _Room,
    _scored_frame,
    _section_blend,
    _seven_eight,
    build_scene,
)
from clangor_visualis_machina.viz.audio import SILENT
from clangor_visualis_machina.viz.fx import tone_map
from clangor_visualis_machina.viz.glyphs import fit
from clangor_visualis_machina.viz.png import rasterize
from clangor_visualis_machina.viz.safety import FlashMeter
from clangor_visualis_machina.viz.scene import Frame, Movement
from clangor_visualis_machina.viz.score import Score, Section, normalize_track
from clangor_visualis_machina.viz.stage import _calmed_score
from clangor_visualis_machina.viz.surface import Surface

# Scene, label, duration, bpm, palette (bg, warm, cool), meter: the album's tracks 1-6.
_CHAPTERS = (
    ("perihelion", "ARRIVAL / RINGS OPEN", 271, 88, ("#120d24", "#f0b45a", "#7fd8e6"), (4, 4)),
    ("haunt-free", "BARGAIN / BOWED WALTZ", 259, 104, ("#170f1f", "#e98aa6", "#d9d0ff"), (3, 4)),
    ("aisle", "PURSUIT / CROOKED GRID", 254, 120, ("#0d1418", "#c6f25b", "#ff7a3d"), (7, 8)),
    ("coin-return", "MEMORY / GHOST LINE", 286, 66, ("#0b0f1e", "#b9c7ff", "#ffd27a"), (4, 4)),
    ("layaway", "GRAVITY / DYING STAR", 256, 112, ("#1a0b0b", "#ff6b4a", "#f7d9a8"), (5, 4)),
    ("change", "RETURN / ORBIT REOPENS", 277, 104, ("#0e1420", "#9fe3b0", "#f3c969"), (4, 4)),
)
# Coupon movement whose page colours match each haunt chapter's painter in spirit.
_COUPON_PAIRS = (
    ("perihelion", "arrival"),
    ("haunt-free", "friction"),
    ("aisle", "pursuit"),
    ("coin-return", "memory"),
    ("layaway", "gravity"),
    ("change", "return"),
)


def _movement(index):
    scene, label, duration, bpm, palette, meter = _CHAPTERS[index]
    return Movement(
        "haunt", index, 6, label, scene, label, duration, palette, bpm, meter, 505000 + index
    )


def _frame(tau=10, *, dt=1 / 30, energy=1, **changes):
    frame = Frame(tau, tau, dt, energy, tau / 300, SILENT, None, None, None)
    return replace(frame, **changes)


def _score(scale=1.0, spacing=0.125):
    """Build a haunt score: bass, keys, ether, violin and tube rows, in seconds."""
    rows = []
    for index, onset in enumerate(np.arange(0, 5, spacing)):
        onset = float(onset)
        rows.append(
            {
                "part": "bass",
                "kind": "note",
                "time": onset,
                "duration": 0.2,
                "midi": 36 + index % 12,
                "velocity": 0.9 * scale,
                "pan": 0,
                "voice": "walk",
            }
        )
        rows.append(
            {
                "part": "keys",
                "kind": "note",
                "time": onset,
                "duration": 0.6,
                "midi": 60 + index % 24,
                "velocity": 0.7 * scale,
                "pan": 0.2,
                "voice": "side-slip" if index % 3 == 0 else "comp",
            }
        )
        rows.append(
            {
                "part": "violin",
                "kind": "note",
                "time": onset,
                "duration": 0.4,
                "midi": 64 + index % 16,
                "velocity": 0.6 * scale,
                "pan": -0.2,
                "voice": "head",
            }
        )
        if index % 4 == 0:
            rows.append(
                {
                    "part": "ether",
                    "kind": "note",
                    "time": onset,
                    "duration": 0.1,
                    "midi": 80 + index % 12,
                    "velocity": 0.6 * scale,
                    "pan": 0.3,
                    "voice": "blip",
                }
            )
    rows.append(
        {
            "part": "tube",
            "kind": "noise",
            "time": 0.0,
            "duration": 5.0,
            "midi": 0,
            "velocity": 0.2 * scale,
            "pan": 0,
            "voice": "fluorescent tube and room air",
        }
    )
    payload = normalize_track(
        "haunt",
        {
            "events": rows,
            "bpm": 96,
            "meter": "4/4",
            "color": list(_CHAPTERS[0][4]),
            "sections": [{"name": "union", "start": 0, "end": 10, "intensity": 0.8}],
        },
    )
    return Score.from_payload(payload)


def _render(index, tau, **changes):
    surface = Surface(80, 24, 2, 4)
    build_scene(_movement(index)).render(surface, _frame(tau, **changes))
    return surface.rgb.copy()


@pytest.mark.parametrize("index", range(6))
def test_deterministic_finite_and_animated(index):
    movement = _movement(index)
    a, b = build_scene(movement), build_scene(movement)
    sa, sb = Surface(80, 24, 2, 4), Surface(80, 24, 2, 4)
    images = []
    for tau in (10, 11, movement.duration_s * 0.5, movement.duration_s * 0.9):
        frame = _frame(tau)
        a.render(sa, frame)
        b.render(sb, frame)
        np.testing.assert_array_equal(sa.rgb, sb.rgb)
        assert sa.rgb.dtype == np.float32
        assert np.isfinite(sa.rgb).all()
        assert sa.rgb.max() - sa.rgb.min() > 0.015
        assert np.count_nonzero(sa.rgb) > sa.rgb.size * 0.3
        images.append(sa.rgb.copy())
    assert not np.array_equal(images[0], images[1])
    assert np.mean(np.abs(images[0] - images[-1])) > 0.0001


def test_each_scene_paints_a_distinct_picture():
    # Every chapter must read differently from every other one at the same picture time.
    images = [_render(index, 40) for index in range(6)]
    for a, b in itertools.combinations(range(6), 2):
        assert np.mean(np.abs(images[a] - images[b])) > 0.005


@pytest.mark.parametrize("index", range(6))
def test_hold_resize_and_seek(index):
    scene = build_scene(_movement(index))
    surface = Surface(72, 20, 2, 4)
    scene.render(surface, _frame())
    held = surface.rgb.copy()
    for t in (11, 500, 1000):
        scene.render(surface, _frame(10, dt=0, t=t, score=_score(), progress=0.99))
        np.testing.assert_array_equal(surface.rgb, held)
    small = Surface(31, 12, 1, 2)
    scene.resize(small)
    scene.render(small, _frame(20))
    assert np.isfinite(small.rgb).all()
    scene.seek()
    fresh = build_scene(_movement(index))
    other = Surface(31, 12, 1, 2)
    frame = _frame(31, dt=0, energy=0)
    scene.render(small, frame)
    fresh.render(other, frame)
    np.testing.assert_array_equal(small.rgb, other.rgb)


@pytest.mark.parametrize("index", range(6))
def test_zero_energy_ignores_audio_score_section_and_progress(index):
    movement = _movement(index)
    a, b = build_scene(movement), build_scene(movement)
    sa, sb = Surface(60, 18, 2, 4), Surface(60, 18, 2, 4)
    hostile = replace(
        SILENT,
        bands=np.ones(7, dtype=np.float32),
        bass=1,
        mid=1,
        treble=1,
        kick=1,
        snare=1,
        hat=1,
        slow_bass=1,
        slow_loud=1,
        travel=1,
    )
    for tau in (10, 11, 30):
        a.render(
            sa,
            _frame(
                tau,
                energy=0,
                levels=hostile,
                score=_score(),
                section=Section("union", 0, 10, "union", 1.0),
                progress=0.99,
            ),
        )
        b.render(sb, _frame(tau, energy=0))
        np.testing.assert_array_equal(sa.rgb, sb.rgb)


@pytest.mark.parametrize("index", range(6))
def test_scored_notes_mark_each_chapter(index):
    movement = _movement(index)
    a, b = build_scene(movement), build_scene(movement)
    sa, sb = Surface(80, 24, 2, 4), Surface(80, 24, 2, 4)
    for _ in range(30):
        a.render(sa, _frame(100, t=2.0, score=_score()))
        b.render(sb, _frame(100, t=2.0))
    assert np.mean(np.abs(sa.rgb - sb.rgb)) > 0.00001


@pytest.mark.parametrize("index", range(6))
def test_a_bass_and_keys_onset_never_steps_the_picture_brightness(index):
    # Audio moves geometry, not beat-synchronized light. Smoothed envelopes may swell the
    # light, but no single 30 fps frame across one loud bass and keys onset may carry a
    # step: a frame change over 1% of the light must stay under a third of the total swing.
    rows = [
        {
            "part": part,
            "kind": "note",
            "time": 5.0,
            "duration": 0.5,
            "midi": midi,
            "velocity": 1.0,
            "pan": 0,
            "voice": "comp",
        }
        for part, midi in (("bass", 40), ("keys", 64))
    ]
    payload = normalize_track(
        "haunt",
        {
            "events": rows,
            "bpm": 88,
            "meter": "4/4",
            "color": list(_CHAPTERS[0][4]),
            "sections": [{"name": "a", "start": 0, "end": 10, "intensity": 0.5}],
        },
    )
    score = Score.from_payload(payload)
    scene = build_scene(_movement(index))
    surface = Surface(80, 24, 2, 4)
    light = []
    for step in range(12):
        t = 4.9 + step / 30
        scene.render(surface, _frame(10 + step / 30, t=t, score=score))
        light.append(float(surface.rgb.sum()))
    light = np.asarray(light)
    steps = np.abs(np.diff(light))
    stepped = (steps > 0.01 * light[:-1]) & (steps > np.ptp(light) / 3)
    assert not stepped.any(), light


def test_aisle_lean_changes_continuously_through_seven_eight_bar():
    # At 120 quarter-note BPM a 7/8 bar lasts 1.75 s; its alternating lean must not step.
    def image(tau):
        surface = Surface(80, 24, 2, 4)
        build_scene(_movement(2)).render(surface, _frame(tau))
        return surface.rgb

    within = np.mean(np.abs(image(1.6) - image(1.7)))
    across = np.mean(np.abs(image(1.7) - image(1.8)))
    assert across < within


@pytest.mark.parametrize("haunt_scene, coupon_scene", _COUPON_PAIRS)
def test_haunt_chapters_do_not_reuse_the_coupon_painters(haunt_scene, coupon_scene):
    """Same palette and seed: each haunt chapter must not match its A-01 counterpart."""
    index = [c[0] for c in _CHAPTERS].index(haunt_scene)
    movement = _movement(index)
    sa, sb = Surface(80, 24, 2, 4), Surface(80, 24, 2, 4)
    build_scene(movement).render(sa, _frame(40))
    coupon_movement = replace(movement, family="coupon", scene=coupon_scene)
    coupon.build_scene(coupon_movement).render(sb, _frame(40))
    assert np.mean(np.abs(sa.rgb - sb.rgb)) > 0.001


@pytest.mark.parametrize("index", range(6))
@pytest.mark.parametrize("energy, rate", [(1, 1), (0.35, 0.22)])
@pytest.mark.parametrize("fixture", ["174bpm", "fast", "alternating"])
def test_adversarial_rasterized_output(index, energy, rate, fixture):
    scene = build_scene(_movement(index))
    surface = Surface(80, 24, 2, 4)
    meter = FlashMeter()
    score = _score(energy, spacing=0.1 if fixture == "alternating" else 0.125)
    for tick in range(76):
        t = tick / 30
        kick_hz = 174 / 60 if fixture == "174bpm" else 4
        kick = float((t * kick_hz) % 1 < 0.24)
        hat = float((t * 8) % 1 < 0.3)
        bass = 0.5 + 0.5 * np.sin(t * 2 * np.pi * 12)
        levels = replace(
            SILENT,
            bands=np.full(7, bass, dtype=np.float32),
            bass=bass,
            mid=kick,
            treble=hat,
            slow_bass=0.5,
            slow_loud=0.5,
            kick=kick,
            snare=1 - kick,
            hat=hat,
            beat=t * kick_hz,
            travel=t,
            drive=t,
            balance=(-1 if int(t * 5) % 2 else 1),
        ).calmed(energy)
        frame = _frame(
            t * rate,
            dt=rate / 30,
            energy=energy,
            t=t,
            levels=levels,
            score=score,
            section=Section("union", 0, 10, "union", energy),
        )
        scene.render(surface, frame)
        assert np.isfinite(surface.rgb).all()
        tone_map(surface)
        displayed = rasterize(fit(surface.rgb, "octant"), cell_px=(2, 4))
        meter.push(t, displayed)
    report = meter.report()
    assert report["passed"], report


def test_unknown_scene_is_rejected():
    with pytest.raises(ValueError, match="unknown haunt scene"):
        build_scene(replace(_movement(0), scene="unknown"))


# Coupon Seance A-03 rooms: scene, label, card duration, quarter-note BPM,
# palette (background, warm, cool), and prevailing meter. Track 4's B sections
# switch to 7/8; its album-level meter remains 4/4.
_ROOMS = (
    ("open-ellipse", "GRAVITY / DOORWAY", 256, 120, ("#071321", "#efd29a", "#507f99"), (4, 4)),
    ("unequal-moons", "MOON / EXCHANGE", 258, 112, ("#081221", "#f1d8a7", "#829bb3"), (4, 4)),
    ("missing-landing", "LANDING / BREAK", 267, 108, ("#091322", "#e9c17b", "#5c8291"), (4, 4)),
    ("one-open-sector", "SECTOR / SEVEN", 244, 124, ("#0a1425", "#edcb83", "#7690ac"), (4, 4)),
    ("folded-return", "FOLD / RETURN", 256, 90, ("#101329", "#e6c59b", "#8b8da8"), (12, 8)),
    ("unclosed-horizon", "HORIZON / CODA", 268, 100, ("#081421", "#f0d7a4", "#839bac"), (4, 4)),
)


def _room_movement(index, palette=None):
    scene, label, duration, bpm, colours, meter = _ROOMS[index]
    return Movement(
        "haunt",
        index,
        6,
        label,
        scene,
        label,
        duration,
        palette or colours,
        bpm,
        meter,
        606000 + index,
    )


def _room_score(velocity=0.8, notes=True):
    """Build an A-03 room score: bass, keys, violin and ether rows with the room voices.

    Sections cover Intro, A1, a Break and B1, so the Break hole and section blends are reached
    at fixed score times. Every note row carries `velocity`, so a test can change velocity
    alone. With notes=False the same sections come with no rows, for still-picture checks.

    Args:
        velocity: Velocity in 0..1 given to every note row.
        notes: Whether the score includes its note rows.

    Returns:
        A Score with the room's sections and, when notes is true, its note rows.
    """
    rows = []
    for index, onset in enumerate(np.arange(0, 24, 0.5)):
        onset = float(onset)
        rows.append(
            {
                "part": "bass",
                "kind": "note",
                "time": onset,
                "duration": 0.4,
                "midi": 36 + index % 12,
                "velocity": velocity,
                "pan": 0,
                "voice": "phrase" if index % 4 == 0 else "walk",
            }
        )
        rows.append(
            {
                "part": "keys",
                "kind": "note",
                "time": onset,
                "duration": 0.5,
                "midi": 60 + index % 12,
                "velocity": velocity,
                "pan": 0.2,
                "voice": "head",
            }
        )
        rows.append(
            {
                "part": "violin",
                "kind": "note",
                "time": onset,
                "duration": 0.4,
                "midi": 64 + index % 9,
                "velocity": velocity,
                "pan": -0.2,
                "voice": "feature" if index % 8 == 0 else "phrase",
            }
        )
        if index % 3 == 0:
            rows.append(
                {
                    "part": "ether",
                    "kind": "note",
                    "time": onset,
                    "duration": 0.2,
                    "midi": 80 + index % 12,
                    "velocity": velocity,
                    "pan": 0.3,
                    "voice": "side-slip" if index % 2 == 0 else "blip",
                }
            )
    payload = normalize_track(
        "haunt",
        {
            "events": rows if notes else [],
            "bpm": 90,
            "meter": "12/8",
            "color": list(_ROOMS[0][4]),
            "sections": [
                {"name": "Intro", "start": 0, "end": 4, "intensity": 0.3},
                {"name": "A1", "start": 4, "end": 12, "intensity": 0.6},
                {"name": "Break", "start": 12, "end": 16, "intensity": 0.2},
                {"name": "B1", "start": 16, "end": 24, "intensity": 0.9},
            ],
        },
    )
    return Score.from_payload(payload)


def _room_render(index, tau, **changes):
    surface = Surface(80, 24, 2, 4)
    build_scene(_room_movement(index)).render(surface, _frame(tau, **changes))
    return surface.rgb.copy()


@pytest.mark.parametrize("index", range(6))
def test_rooms_are_deterministic_finite_and_animated(index):
    movement = _room_movement(index)
    score = _room_score()
    a, b = build_scene(movement), build_scene(movement)
    sa, sb = Surface(80, 24, 2, 4), Surface(80, 24, 2, 4)
    images = []
    for tau in (10, 11, movement.duration_s * 0.5, movement.duration_s * 0.9):
        frame = _frame(tau, score=score)
        a.render(sa, frame)
        b.render(sb, frame)
        np.testing.assert_array_equal(sa.rgb, sb.rgb)
        assert sa.rgb.dtype == np.float32
        assert np.isfinite(sa.rgb).all()
        assert np.count_nonzero(sa.rgb) > sa.rgb.size * 0.3
        images.append(sa.rgb.copy())
    assert not np.array_equal(images[0], images[1])
    assert np.mean(np.abs(images[0] - images[-1])) > 0.0001


def test_rooms_each_paint_a_distinct_picture():
    score = _room_score()
    images = [_room_render(index, 40, score=score) for index in range(6)]
    for a, b in itertools.combinations(range(6), 2):
        assert np.mean(np.abs(images[a] - images[b])) > 0.004


@pytest.mark.parametrize("index", range(6))
def test_rooms_hold_resize_and_seek(index):
    score = _room_score()
    scene = build_scene(_room_movement(index))
    surface = Surface(72, 20, 2, 4)
    scene.render(surface, _frame(10, score=score))
    held = surface.rgb.copy()
    for t in (11, 500, 1000):
        scene.render(surface, _frame(10, dt=0, t=t, score=score, progress=0.99))
        np.testing.assert_array_equal(surface.rgb, held)
    small = Surface(31, 12, 1, 2)
    scene.resize(small)
    scene.render(small, _frame(20, score=score))
    assert np.isfinite(small.rgb).all()
    scene.seek()
    fresh = build_scene(_room_movement(index))
    other = Surface(31, 12, 1, 2)
    frame = _frame(31, dt=0, energy=0)
    scene.render(small, frame)
    fresh.render(other, frame)
    np.testing.assert_array_equal(small.rgb, other.rgb)


@pytest.mark.parametrize("index", range(6))
def test_rooms_still_ignores_velocity_and_levels(index):
    """At zero energy, note velocity and audio levels leave a room's still picture unchanged.

    Soft and loud notes at the same score times, and hostile levels, paint the same picture:
    brightness comes only from score positions at a fixed gain.
    """
    movement = _room_movement(index)
    soft, loud = _room_score(velocity=0.2), _room_score(velocity=0.9)
    hostile = replace(
        SILENT,
        bands=np.ones(7, dtype=np.float32),
        bass=1,
        kick=1,
        slow_bass=1,
        slow_loud=1,
        travel=1,
    )
    for tau in (10, 14, 20):
        pictures = []
        for score, levels in ((soft, SILENT), (loud, SILENT), (soft, hostile)):
            surface = Surface(60, 18, 2, 4)
            frame = _frame(tau, energy=0, levels=levels, score=score, section=score.section(tau))
            build_scene(movement).render(surface, frame)
            pictures.append(surface.rgb.copy())
        np.testing.assert_array_equal(pictures[1], pictures[0])
        np.testing.assert_array_equal(pictures[2], pictures[0])


@pytest.mark.parametrize("index", range(6))
def test_rooms_still_holds_the_section_entry_frame(index):
    """A Still picture is the Full picture at its section's entry instant, marks included.

    B1 starts at 16 s, so its entry is 18 s. Still at 20 s paints what Full paints at 18 s with
    the same section, and it repeats exactly.
    """
    score = _room_score()
    section = score.section(20)
    still = _room_render(index, 20, energy=0, score=score, section=section)
    entry = _room_render(index, 20, energy=1, t=18.0, score=score, section=section)
    np.testing.assert_array_equal(still, entry)
    again = _room_render(index, 20, energy=0, score=score, section=section)
    np.testing.assert_array_equal(still, again)


@pytest.mark.parametrize("index", range(6))
def test_rooms_still_draws_marks_present_at_entry(index):
    """Still keeps the score marks present at its entry instant, so a noted score differs.

    Both sides share the instant and the sections; only the notes differ.
    """
    notes, bare = _room_score(), _room_score(notes=False)
    scored = _room_render(index, 20, energy=0, score=notes, section=notes.section(20))
    empty = _room_render(index, 20, energy=0, score=bare, section=bare.section(20))
    assert np.mean(np.abs(scored - empty)) > 0.0001


@pytest.mark.parametrize("index", (0, 1, 3))
def test_rooms_still_picture_keeps_section_geometry(index):
    """At zero energy a room's section geometry still moves, with no note marks at all.

    Intro and B1 sit at the two ends of the form. B1 is a bridge: the moon exchange and the
    sector's 7/8 spacing key to its name, and the doorway follows its place in the form. The
    folded return is left out because its depth follows phrase lengths, which this note-free
    score does not carry.
    """
    movement = _room_movement(index)
    bare = _room_score(notes=False)
    pictures = []
    for section in (bare.sections[0], bare.sections[3]):
        surface = Surface(60, 18, 2, 4)
        build_scene(movement).render(surface, _frame(30, energy=0, score=bare, section=section))
        pictures.append(surface.rgb.copy())
    assert np.mean(np.abs(pictures[0] - pictures[1])) > 0.0002


@pytest.mark.parametrize("index", range(6))
def test_reduced_motion_paints_its_own_copied_rule(index):
    """Reduced (energy 0.35, calmed as Stage calms it) paints a different picture from Full.

    Each room applies its copied Reduced rule: quarter or half travel, boundary-only moves, or
    phrase-boundary updates. Track 6 widens only in its Coda, so 255 s is checked too.
    Each Reduced picture repeats exactly.
    """
    score = _room_score()
    reduced = _calmed_score(score, 0.35)
    differences = []
    for tau in (14, 20, 255):
        full = _room_render(index, tau, score=score, section=score.section(tau))
        low = _room_render(index, tau, energy=0.35, score=reduced, section=reduced.section(tau))
        again = _room_render(index, tau, energy=0.35, score=reduced, section=reduced.section(tau))
        np.testing.assert_array_equal(low, again)
        differences.append(np.mean(np.abs(full - low)))
    assert max(differences) > 0.0001


def test_reduced_track1_travels_a_quarter_of_full_from_rest():
    """Track 1 Reduced moves the open ellipses a quarter of their Full distance from rest."""
    rest = _ellipse_reach(0.5, 0.0, 1.0)
    assert _ellipse_reach(0.5, 0.0, 0.25) == pytest.approx(rest)
    for reg, door in ((0.9, 0.5), (0.1, 1.0), (0.7, 0.25)):
        full = _ellipse_reach(reg, door, 1.0) - rest
        reduced = _ellipse_reach(reg, door, 0.25) - rest
        assert reduced == pytest.approx(0.25 * full)


def test_reduced_track2_halves_the_moon_swap_about_one_centre():
    """Track 2 Reduced swaps the moons' diameters half as far, about the same centre."""
    full_rest, full_swap = _moon_radii(0.0, 1.0), _moon_radii(1.0, 1.0)
    reduced_rest, reduced_swap = _moon_radii(0.0, 0.5), _moon_radii(1.0, 0.5)
    assert full_rest == pytest.approx((0.48, 0.13))
    assert full_swap == pytest.approx((0.13, 0.48))
    assert sum(reduced_rest) == pytest.approx(sum(full_rest))
    assert sum(reduced_swap) == pytest.approx(sum(full_swap))
    assert reduced_rest[0] - reduced_swap[0] == pytest.approx(0.5 * (full_rest[0] - full_swap[0]))


def test_reduced_quantizes_landings_and_layout_to_eight_bar_boundaries():
    """Reduced moves only at eight-bar boundaries; Full keeps the frame's own time."""
    span = 8 * 4 * 60 / 108  # track 3: eight 4/4 bars at 108 bpm
    assert _quantized(_frame(span * 1.5, energy=0.35), span).t == pytest.approx(span)
    assert _quantized(_frame(span * 1.9, energy=0.35), span).t == pytest.approx(span)
    assert _quantized(_frame(span * 1.5), span).t == pytest.approx(span * 1.5)


def test_reduced_track4_layout_holds_between_eight_bar_boundaries():
    """Track 4's 4/7 layout changes at Reduced only at eight-bar boundaries; Full blends at 16 s."""
    span = 8 * 4 * 60 / 124  # track 4: eight 4/4 bars at 124 bpm
    score = _room_score()

    def layout(t, energy):
        frame = _frame(t, energy=energy, score=score, section=score.section(t))
        return _section_blend(_quantized(frame, span), _seven_eight, 4.0)

    assert layout(20.0, 1.0) == pytest.approx(7.0)
    assert layout(20.0, 0.35) == pytest.approx(4.0)
    assert layout(22.0, 0.35) == pytest.approx(4.0)


def test_reduced_track4_ribbons_are_half_length():
    """Track 4 Reduced ribbons span half the Full arc for the same note gates."""
    gates = np.array([0.5, 2.0])
    full = _ribbon_span(gates, 1.0)
    np.testing.assert_allclose(full, [0.4, 1.2])
    np.testing.assert_allclose(_ribbon_span(gates, 0.5), 0.5 * full)


def test_reduced_track6_widens_half_as_far_and_holds_from_second_17():
    """Track 6 Reduced widens half as far as Full, and both hold from Coda second 17 on."""
    begin, stop = 230.0, 267.0  # final section start, and Coda second 17 (Coda starts at 250 s)
    full = _coda_widen(_frame(240.0), begin, stop)
    assert 0.0 < full < 1.0
    assert _coda_widen(_frame(240.0, energy=0.35), begin, stop) == pytest.approx(0.5 * full)
    assert _coda_widen(_frame(300.0), begin, stop) == pytest.approx(1.0)
    assert _coda_widen(_frame(300.0, energy=0.35), begin, stop) == pytest.approx(0.5)


def test_bow_tip_travels_through_the_coda_and_holds_after_release():
    """Full moves the bow tip continuously from Coda start, releases at second 17 and holds."""
    coda = 250.0

    def progress(local):
        return _bow_progress(_frame(coda + local), coda)

    assert progress(-1.0) == 0.0
    assert progress(0.0) == 0.0
    assert progress(8.5) == pytest.approx(0.5)
    assert progress(17.0) == pytest.approx(1.0)
    assert progress(18.0) == pytest.approx(1.0)


def test_reduced_bow_tip_steps_only_at_the_coda_landmarks():
    """Reduced steps the bow tip at the Bb onset (0 s), Ab resolution (16 s) and release (17 s)."""
    coda = 250.0

    def progress(local):
        return _bow_progress(_frame(coda + local, energy=0.35), coda)

    assert progress(0.0) == 0.0
    assert progress(15.9) == 0.0
    assert progress(16.0) == pytest.approx(16 / 17)
    assert progress(16.9) == pytest.approx(16 / 17)
    assert progress(17.0) == pytest.approx(1.0)
    assert progress(18.0) == pytest.approx(1.0)


def test_track6_still_holds_the_coda_entry_frame():
    """Track 6 Still paints the Coda-entry instant itself: ellipses frozen, bow at its arc."""
    score = _room_score()
    still = _room_render(5, 262, energy=0, score=score)
    entry = _room_render(5, 262, energy=1, t=250.0, score=score)
    np.testing.assert_array_equal(still, entry)


def test_track6_still_draws_the_completed_feature_arc_not_a_sounding_one():
    """The held Still shows a feature that ended before Coda start, not one that starts later."""
    ended = _phrase_score([(4.0, 2.0)], voice="feature")
    later = _phrase_score([(300.0, 2.0)], voice="feature")
    shown = _room_render(5, 262, energy=0, score=ended)
    hidden = _room_render(5, 262, energy=0, score=later)
    assert not np.array_equal(shown, hidden)


def test_track6_feature_arc_appears_when_its_note_ends_not_when_it_starts():
    """The central return arc waits for the feature to finish; the lower cloth may already react."""
    ended = _phrase_score([(4.0, 2.0)], voice="feature")  # ends at 6 s
    later = _phrase_score([(300.0, 2.0)], voice="feature")
    surface = Surface(80, 24, 2, 4)
    # The remembered arc occupies the central upper band, separate from the woven horizon.
    arc = (surface.v > 0.05) & (surface.v < 0.35) & (np.abs(surface.u) < 0.7)
    np.testing.assert_array_equal(
        _room_render(5, 5, score=ended)[arc], _room_render(5, 5, score=later)[arc]
    )
    assert not np.array_equal(
        _room_render(5, 7, score=ended)[arc], _room_render(5, 7, score=later)[arc]
    )


def test_bow_extension_runs_from_the_arc_end_to_the_tip():
    """The Coda extension starts at the arc's end and reaches the tip at full progress."""
    np.testing.assert_allclose(_bow_extension(0.0), [[0.6, 0.12]] * 3)
    np.testing.assert_allclose(_bow_extension(0.5), [[0.6, 0.12], [0.675, 0.21], [0.75, 0.23]])
    np.testing.assert_allclose(_bow_extension(1.0), [[0.6, 0.12], [0.75, 0.3], [0.9, 0.2]])


@pytest.mark.parametrize("index", range(6))
def test_rooms_never_read_section_intensity(index):
    """Section intensity never moves a room: intensity 0 and intensity 1 paint the same frame.

    Covers all six rooms, including the folded return, whose depth follows phrase lengths.
    """
    bare = _room_score(notes=False)
    low = replace(bare, sections=tuple(replace(s, intensity=0.0) for s in bare.sections))
    high = replace(bare, sections=tuple(replace(s, intensity=1.0) for s in bare.sections))
    for tau in (6, 14, 20):
        np.testing.assert_array_equal(
            _room_render(index, tau, score=low, section=low.section(tau)),
            _room_render(index, tau, score=high, section=high.section(tau)),
        )


def _phrase_score(phrases, voice="phrase"):
    """Return a score whose violin carries the given notes, with Intro 0-8 and B1 8-16.

    Args:
        phrases: (onset, gate) pairs in seconds; the gate is the note length.
        voice: Violin voice for every note, such as phrase or feature.

    Returns:
        A Score with only those violin phrase rows.
    """
    rows = [
        {
            "part": "violin",
            "kind": "note",
            "time": onset,
            "duration": gate,
            "midi": 64,
            "velocity": 0.5,
            "pan": 0,
            "voice": voice,
        }
        for onset, gate in phrases
    ]
    payload = normalize_track(
        "haunt",
        {
            "events": rows,
            "bpm": 90,
            "meter": "4/4",
            "color": list(_ROOMS[4][4]),
            "sections": [
                {"name": "Intro", "start": 0, "end": 8, "intensity": 0.5},
                {"name": "B1", "start": 8, "end": 16, "intensity": 0.5},
            ],
        },
    )
    return Score.from_payload(payload)


def _depth_at(score, t, energy=1.0):
    """Return the folded return's depth for a score at movement second t and an energy."""
    frame = _frame(t, energy=energy, score=score, section=score.section(t))
    return _fold_depth(_scored_frame(frame, _entry_time(frame)))


def test_folded_depth_follows_phrase_length_and_ignores_intensity():
    """Longer violin phrases deepen the fold, and section intensity never does."""
    shorter, longer = _phrase_score([(2.0, 0.5)]), _phrase_score([(2.0, 3.0)])
    assert _depth_at(shorter, 10) < _depth_at(longer, 10)
    loud = replace(longer, sections=tuple(replace(s, intensity=1.0) for s in longer.sections))
    quiet = replace(longer, sections=tuple(replace(s, intensity=0.0) for s in longer.sections))
    assert _depth_at(loud, 10) == _depth_at(quiet, 10)


def test_folded_still_holds_entry_depth_and_reduced_halves_at_phrase_onsets():
    """Still holds the depth the section entered with; Reduced halves it and steps only on phrases.

    B1 starts at 8 s. A 3 s phrase at 2 s comes before it; a 0.5 s phrase at 10 s sits inside B1.
    """
    score = _phrase_score([(2.0, 3.0), (10.0, 0.5)])
    entry = _depth_at(score, 8)
    assert _depth_at(score, 8, energy=0.0) == entry
    assert _depth_at(score, 12, energy=0.0) == entry
    assert _depth_at(score, 12) < entry
    assert _depth_at(score, 12, energy=0.35) == pytest.approx(0.5 * _depth_at(score, 12))
    assert _depth_at(score, 10.2, energy=0.35) == _depth_at(score, 11.9, energy=0.35)


def test_a02_still_reads_section_intensity_at_full_energy():
    """A-02 keeps reading section intensity, so the A-03 room changes leave its picture alone."""
    base = _score()
    quiet = replace(base, sections=tuple(replace(s, intensity=0.0) for s in base.sections))
    loud = replace(base, sections=tuple(replace(s, intensity=1.0) for s in base.sections))
    pictures = []
    for score in (quiet, loud):
        surface = Surface(60, 18, 2, 4)
        frame = _frame(5, score=score, section=score.section(5))
        build_scene(_movement(0)).render(surface, frame)
        pictures.append(surface.rgb.copy())
    assert np.mean(np.abs(pictures[0] - pictures[1])) > 0.0001


@pytest.mark.parametrize("index", range(6))
def test_rooms_brightness_ignores_note_velocity(index):
    """Note velocity never sets a room's brightness: soft and loud scores paint the same frame."""
    soft, loud = _room_score(velocity=0.2), _room_score(velocity=0.9)
    for tau in (14, 31):
        np.testing.assert_array_equal(
            _room_render(index, tau, score=soft), _room_render(index, tau, score=loud)
        )


def test_mark_gain_is_one_fixed_value_while_present():
    """A mark has one gain from onset to removal, and none before onset or after its span.

    Presence is a delayed removal, not a fade: no weight between 0 and _MARK at any age.
    """
    ages = np.array([-1.0, -0.001, 0.0, 0.5, 1.999, 2.0, 2.5], dtype=np.float64)
    weights = _mark_weight(ages, 2.0)
    assert weights.dtype == np.float32
    expected = np.array([0.0, 0.0, _MARK, _MARK, _MARK, 0.0, 0.0], dtype=np.float32)
    np.testing.assert_array_equal(weights, expected)


@pytest.mark.parametrize("index", range(6))
def test_rooms_draw_every_stroke_at_a_fixed_gain(index, monkeypatch):
    """Every positive stroke or square weight a room paints is one of a fixed set of gains.

    The recorder wraps both drawing primitives across renders at several times, with notes and
    at zero energy, so a brightness ramp would add a new value and fail the set check.
    """
    gains = set()
    stroke, squares = _Haunt._stroke, _Room._squares

    def record(weight):
        for value in np.unique(np.asarray(weight, dtype=np.float64)):
            if value > 0.0:
                gains.add(round(float(value), 4))

    def recording_stroke(self, surface, x, y, color, weight=1.0):
        record(weight)
        return stroke(self, surface, x, y, color, weight)

    def recording_squares(self, surface, x, y, color, weight):
        record(weight)
        return squares(self, surface, x, y, color, weight)

    monkeypatch.setattr(_Haunt, "_stroke", recording_stroke)
    monkeypatch.setattr(_Room, "_squares", recording_squares)
    scored = _room_score()
    for tau in (10, 14, 22, 31, 60):
        _room_render(index, tau, score=scored)
    _room_render(index, 14, energy=0, score=scored)
    assert gains <= {0.4, 0.6, 0.7, 0.8, 0.85, round(float(_MARK), 4)}


@pytest.mark.parametrize("index", range(6))
def test_rooms_read_score_position_and_never_audio_levels(index):
    movement = _room_movement(index)
    score = _room_score()
    hostile = replace(
        SILENT,
        bands=np.ones(7, dtype=np.float32),
        bass=1,
        kick=1,
        slow_bass=1,
        slow_loud=1,
        travel=1,
    )
    loud, quiet, bare = (build_scene(movement) for _ in range(3))
    sl, sq, sb = (Surface(64, 20, 2, 4) for _ in range(3))
    loud.render(sl, _frame(14, score=score, levels=hostile))
    quiet.render(sq, _frame(14, score=score))
    bare.render(sb, _frame(14))
    np.testing.assert_array_equal(sl.rgb, sq.rgb)
    assert np.mean(np.abs(sq.rgb - sb.rgb)) > 0.00001


@pytest.mark.parametrize("index", range(6))
def test_rooms_on_a_monochrome_palette_stay_neutral(index):
    room = build_scene(_room_movement(index, palette=("#202020", "#808080", "#808080")))
    surface = Surface(64, 20, 2, 4)
    room.render(surface, _frame(14, score=_room_score()))
    rgb = surface.rgb
    np.testing.assert_allclose(rgb[..., 0], rgb[..., 1], atol=1e-6)
    np.testing.assert_allclose(rgb[..., 1], rgb[..., 2], atol=1e-6)
    assert rgb.max() - rgb.min() > 0.015


# Quiet Machinery A-04 microbe slides: scene, label, card duration, quarter-note BPM,
# six-colour palette (background, midground, primary, secondary, accent, highlight), meter.
_MICROBES = (
    (
        "amoeba-noon",
        "AMOEBA / NOON",
        252,
        84,
        ("#0d0221", "#3a0ca3", "#ff3c8e", "#2ec4b6", "#ffd23f", "#c6ff4d"),
        (4, 4),
    ),
    (
        "rotifer-rope",
        "ROTIFER / ROPE",
        246,
        88,
        ("#04151f", "#183a37", "#ef6f6c", "#7dd3fc", "#f9c80e", "#ff99c8"),
        (5, 4),
    ),
    (
        "volvox-bells",
        "VOLVOX / BELLS",
        240,
        87,
        ("#011627", "#1b4965", "#56e39f", "#c86bfa", "#ff9f1c", "#f7f052"),
        (12, 8),
    ),
    (
        "paramecia-pocket",
        "PARAMECIA / POCKET",
        236,
        102,
        ("#14001f", "#2d0a4e", "#ff6b35", "#00c2d1", "#f6f930", "#ff4fa3"),
        (4, 4),
    ),
    (
        "euglena-updraft",
        "EUGLENA / UPDRAFT",
        189,
        132,
        ("#001a23", "#31263e", "#9bf00b", "#ff5e5b", "#00e5ff", "#fff275"),
        (9, 8),
    ),
    (
        "phage-engine",
        "PHAGE / ENGINE",
        187,
        126,
        ("#0b0033", "#370031", "#00f5d4", "#f15bb5", "#fee440", "#9b5de5"),
        (7, 8),
    ),
    (
        "diatom-static",
        "DIATOM / STATIC",
        181,
        138,
        ("#000814", "#3c096c", "#ffbe0b", "#3a86ff", "#ff006e", "#8ac926"),
        (4, 4),
    ),
    (
        "tardigrade-seven",
        "TARDIGRADE / SEVEN",
        191,
        132,
        ("#1a0b2e", "#0f4c5c", "#ff7f51", "#c77dff", "#72efdd", "#ffd60a"),
        (7, 4),
    ),
    (
        "conjugation-light",
        "CONJUGATION / LIGHT",
        240,
        76,
        ("#10002b", "#5a189a", "#ff85a1", "#48cae4", "#ffb703", "#e0aaff"),
        (4, 4),
    ),
    (
        "slime-mold-floor",
        "SLIME MOLD / FLOOR",
        238,
        96,
        ("#03071e", "#370617", "#ffba08", "#00b4d8", "#f72585", "#b5e48c"),
        (5, 4),
    ),
    (
        "stentor-breath",
        "STENTOR / BREATH",
        251,
        69,
        ("#000f1f", "#023e8a", "#4cc9f0", "#f72585", "#fca311", "#80ffdb"),
        (3, 4),
    ),
    (
        "settling-bloom",
        "BLOOM / SETTLING",
        275,
        64,
        ("#050014", "#240046", "#ff9e00", "#00f5d4", "#ff0a54", "#e9ff70"),
        (4, 4),
    ),
)


def _microbe_movement(index):
    scene, label, duration, bpm, palette, meter = _MICROBES[index]
    return Movement(
        "haunt", index, 12, label, scene, label, duration, palette, bpm, meter, 707000 + index
    )


def _microbe_score():
    """Build a Quiet Machinery score: bass, mallets, winds and drums with sections."""
    rows = []
    for index, onset in enumerate(np.arange(0, 24, 0.5)):
        for part, midi in (
            ("bass", 38),
            ("marimba", 64),
            ("vibraphone", 72),
            ("flute", 79),
            ("clarinet", 58),
            ("drums", 36),
        ):
            rows.append(
                {
                    "part": part,
                    "kind": "note",
                    "time": float(onset),
                    "duration": 0.3,
                    "midi": midi + index % 7,
                    "velocity": 0.7,
                    "pan": 0,
                    "voice": "head",
                }
            )
    payload = normalize_track(
        "haunt",
        {
            "events": rows,
            "bpm": 96,
            "meter": "4/4",
            "color": list(_MICROBES[0][4]),
            "sections": [
                {"name": "Intro", "start": 0, "end": 4, "intensity": 0.3},
                {"name": "A1", "start": 4, "end": 12, "intensity": 0.6},
                {"name": "Solo", "start": 12, "end": 18, "intensity": 0.8},
                {"name": "A3", "start": 18, "end": 24, "intensity": 0.9},
            ],
        },
    )
    return Score.from_payload(payload)


@pytest.mark.parametrize("index", range(12))
def test_microbes_are_deterministic_finite_and_animated(index):
    movement = _microbe_movement(index)
    score = _microbe_score()
    a, b = build_scene(movement), build_scene(movement)
    sa, sb = Surface(80, 24, 2, 4), Surface(80, 24, 2, 4)
    images = []
    for tau in (2, 10, 15, 21):
        frame = _frame(tau, score=score, section=score.section(tau))
        a.render(sa, frame)
        b.render(sb, frame)
        np.testing.assert_array_equal(sa.rgb, sb.rgb)
        assert sa.rgb.dtype == np.float32
        assert np.isfinite(sa.rgb).all()
        assert np.count_nonzero(sa.rgb) > sa.rgb.size * 0.3
        images.append(sa.rgb.copy())
    assert not np.array_equal(images[0], images[1])
    assert np.mean(np.abs(images[0] - images[-1])) > 0.001


def test_microbes_each_paint_a_distinct_colourful_picture():
    score = _microbe_score()
    images = []
    for index in range(12):
        surface = Surface(80, 24, 2, 4)
        build_scene(_microbe_movement(index)).render(
            surface, _frame(15, score=score, section=score.section(15))
        )
        images.append(surface.rgb.copy())
        # Saturated palette: channels genuinely separate somewhere in the frame.
        assert np.max(np.abs(surface.rgb[..., 0] - surface.rgb[..., 2])) > 0.05
    for a, b in itertools.combinations(images, 2):
        assert np.mean(np.abs(a - b)) > 0.004
