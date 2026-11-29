"""Check A-03 human touch without altering authored pitch, timing, rests or musical structure.

The production renderer is a standalone tool. Load it directly so tests exercise the same
velocity shaping and sustain envelopes that produce the bundled MP3s, without rendering albums.
"""

import copy
import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

_ROOT = Path(__file__).resolve().parents[1]
_SPEC = importlib.util.spec_from_file_location(
    "_a03_dynamics_renderer", _ROOT / "tools/render_coupon_seance_a03.py"
)
renderer = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = renderer
_SPEC.loader.exec_module(renderer)


def _repeated_chords():
    """Return eight equal keyboard attacks in one four-beat phrase, with seconds as time units."""
    events = [
        renderer.Ev("keys", "tine", i * 0.5, 0.48, pitch, 0.4, -0.25, "")
        for i in range(8)
        for pitch in (60, 64, 67)
    ]
    return SimpleNamespace(
        doc=SimpleNamespace(number=1, quarter_bpm=120),
        tl=SimpleNamespace(
            bars=[SimpleNamespace(start=0, end=4)],
            spans=[SimpleNamespace(start=0, end=4)],
        ),
        events=events,
    )


def test_repeated_chords_breathe_as_gestures_with_a_voiced_top_line():
    score = _repeated_chords()
    renderer._humanize_dynamics(score)
    levels = np.array([event.velocity for event in score.events]).reshape(8, 3)
    assert np.all(levels[:, 2] > levels[:, :2].max(axis=1) * 1.04)
    chord_levels = levels.mean(axis=1)
    assert chord_levels[2:5].mean() > chord_levels[[0, -1]].mean() * 1.06
    assert np.all(levels.max(axis=1) / levels.min(axis=1) < 1.2)
    assert np.ptp(chord_levels) > 0.03


def test_one_players_touch_does_not_change_when_another_part_is_added():
    original = _repeated_chords()
    repeat = copy.deepcopy(original)
    augmented = copy.deepcopy(original)
    augmented.events.extend(
        renderer.Ev("bass", "pluck", i * 0.5, 0.35, 36, 0.5, 0, "") for i in range(8)
    )
    for score in (original, repeat, augmented):
        renderer._humanize_dynamics(score)
    expected = [event.velocity for event in original.events]
    assert expected == [event.velocity for event in repeat.events]
    assert expected == [event.velocity for event in augmented.events if event.part == "keys"]


@pytest.mark.parametrize("number", range(1, 7))
def test_real_tracks_keep_every_authored_pitch_onset_gate_and_rest(number):
    doc = renderer.load_doc(
        _ROOT / renderer.ALBUM_DIR / "tracks" / renderer.TRACK_FILES[number - 1]
    )
    timeline = renderer.build_timeline(doc)
    original = renderer.Score(doc, timeline)
    renderer.TRACK_BUILDERS[number](original)
    original.events.sort(key=lambda e: (e.time, e.part, e.midi, e.voice, e.kind))
    result = renderer.build_score(doc, timeline)
    repeat = renderer.build_score(doc, timeline)
    assert result.events == repeat.events
    assert len(result.events) == len(original.events)
    ratios = []
    for before, after in zip(original.events, result.events, strict=True):
        assert (
            before.part,
            before.kind,
            before.time,
            before.duration,
            before.midi,
            before.voice,
        ) == (after.part, after.kind, after.time, after.duration, after.midi, after.voice)
        assert 0 < after.velocity < 1
        ratios.append(after.velocity / before.velocity)
    assert min(ratios) > 0.7
    assert max(ratios) < 1.5
    assert np.std(ratios) > 0.02
    for part in ("keys", "bass", "violin", "ether"):
        changes = [
            b.velocity / a.velocity
            for a, b in zip(original.events, result.events, strict=True)
            if a.part == part
        ]
        # Even the two isolated theremin replies in track 6 receive their own touch.
        assert any(abs(change - 1) > 0.005 for change in changes)
        assert len(set(changes)) == len(changes)


def test_held_theremin_note_has_a_pressure_arc_not_a_flat_sustain():
    event = renderer.Ev("ether", "theremin", 0, 4, 69, 0.5, 0, "feature")
    sr = 8000
    signal = renderer._theremin(event, sr)
    rms = [
        np.sqrt(np.mean(signal[int(a * sr) : int(b * sr)] ** 2))
        for a, b in ((0.4, 0.8), (1.8, 2.2), (3.5, 3.9))
    ]
    assert rms[1] > rms[0] * 1.04
    assert rms[1] > rms[2] * 1.04
