"""Check Buoyant's human touch and section dynamics without moving a single authored note.

The production renderer is a standalone tool. Load it directly so these tests exercise the same
velocity shaping, section gain and bass envelope that produce the bundled MP3s, without
rendering the album.
"""

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_ROOT / "tools"))  # the renderer imports the house mastering module
_SPEC = importlib.util.spec_from_file_location(
    "_buoyant_renderer", _ROOT / "tools/render_drowning_collective_a03.py"
)
renderer = importlib.util.module_from_spec(_SPEC)
sys.modules[_SPEC.name] = renderer
_SPEC.loader.exec_module(renderer)
_PERFORMED = ("piano", "bass", "drums")


def _load(number):
    doc = renderer.load_doc(
        _ROOT / renderer.ALBUM_DIR / "tracks" / renderer.TRACK_FILES[number - 1]
    )
    return doc, renderer.build_timeline(doc)


def _arranged(number, *, humanized):
    """Return one track's performed events, before or after the touch pass, in a stable order."""
    doc, timeline = _load(number)
    arrangement = renderer.Arr(doc, timeline)
    renderer.TRACK_BUILDERS[number](arrangement)
    if humanized:
        renderer.humanize(arrangement)
    events = [e for e in arrangement.events if e.part in _PERFORMED]
    return sorted(events, key=lambda e: (e.time, e.part, e.voice, e.kind, e.midi, e.duration))


@pytest.mark.parametrize("number", range(1, 9))
def test_real_tracks_keep_every_note_and_gain_a_varied_touch(number):
    before = _arranged(number, humanized=False)
    after = _arranged(number, humanized=True)
    again = _arranged(number, humanized=True)
    assert [e.velocity for e in after] == [e.velocity for e in again]
    assert len(before) == len(after)
    ratios = []
    for a, b in zip(before, after, strict=True):
        assert (a.part, a.voice, a.kind, a.time, a.duration, a.midi) == (
            b.part,
            b.voice,
            b.kind,
            b.time,
            b.duration,
            b.midi,
        )
        assert 0 < b.velocity < 1
        ratios.append(b.velocity / a.velocity)
    assert min(ratios) > 0.55
    assert max(ratios) < 1.8
    assert np.std(ratios) > 0.04
    for part in _PERFORMED:
        changes = {
            round(b.velocity / a.velocity, 6)
            for a, b in zip(before, after, strict=True)
            if a.part == part
        }
        assert len(changes) > 10, part


def test_the_kick_leans_on_the_downbeat_more_than_on_beat_two():
    """Borrowed Light's 4/4 kick: bar-start kicks gain more than kicks on the second beat."""
    _, timeline = _load(1)
    before = _arranged(1, humanized=False)
    after = _arranged(1, humanized=True)
    downbeat, second = [], []
    for a, b in zip(before, after, strict=True):
        if a.kind != "kick":
            continue
        bar = next(bar for bar in timeline.bars if bar.start - 0.01 <= a.time < bar.end)
        eighth = round((a.time - bar.start) / bar.unit)
        gain = 20 * np.log10(b.velocity / a.velocity)
        if eighth == 0:
            downbeat.append(gain)
        elif eighth == 2:
            second.append(gain)
    assert len(downbeat) > 40 and len(second) > 40
    assert np.mean(downbeat) > np.mean(second) + 0.8


def test_an_early_downbeat_keeps_its_downbeat_accent():
    """Kicks the timing looseness pulled just before the bar line still lead their bar."""
    _, timeline = _load(1)
    starts = np.array([bar.start for bar in timeline.bars])
    before = _arranged(1, humanized=False)
    after = _arranged(1, humanized=True)
    early, on_time, second = [], [], []
    for a, b in zip(before, after, strict=True):
        if a.kind != "kick":
            continue
        gain = 20 * np.log10(b.velocity / a.velocity)
        nearest = starts[np.argmin(np.abs(starts - a.time))]
        unit = timeline.bars[0].unit
        if -0.01 < a.time - nearest < 0:
            early.append(gain)
        elif 0 <= a.time - nearest < 0.01:
            on_time.append(gain)
        elif abs(a.time - nearest - 2 * unit) < 0.01:
            second.append(gain)
    assert len(early) > 20 and len(on_time) > 20
    assert np.mean(early) > np.mean(second) + 0.8
    assert abs(np.mean(early) - np.mean(on_time)) < 0.6


def _chords():
    """Eight equal four-note piano attacks in one 4/4 bar run, half a second apart."""
    bars = [
        SimpleNamespace(start=2.0 * i, end=2.0 * (i + 1), unit=0.25, meter="4/4") for i in range(2)
    ]
    span = SimpleNamespace(start=0.0, end=4.0)
    events = [
        renderer.Ev("piano", "right", "note", i * 0.5, 0.45, pitch, 0.5, 0.2)
        for i in range(8)
        for pitch in (60, 64, 67, 72)
    ]
    return SimpleNamespace(
        doc=SimpleNamespace(number=1, eighth_s=0.25),
        tl=SimpleNamespace(bars=bars, spans=[span]),
        events=events,
    )


def test_a_chord_sings_from_its_top_note_and_breathes_as_one_gesture():
    arrangement = _chords()
    renderer.humanize(arrangement)
    levels = np.array([e.velocity for e in arrangement.events]).reshape(8, 4)
    assert np.all(levels[:, 3] > levels[:, :3].max(axis=1) * 1.04)
    assert np.all(levels.max(axis=1) / levels.min(axis=1) < 1.25)
    assert np.ptp(levels.mean(axis=1)) > 0.03


def test_section_gain_makes_the_form_marks_audible():
    """Up for Air: the piano-alone p Intro sits far below the f key-change hooks."""
    _, timeline = _load(4)
    total = int(timeline.card_s * renderer.SAMPLE_RATE)
    gain = renderer.section_gain(timeline, total, 0)

    def level(name):
        span = timeline.span(name)
        middle = int((span.start + span.end) / 2 * renderer.SAMPLE_RATE)
        return 20 * np.log10(gain[middle])

    assert level("Hook3") - level("Intro") > 8
    assert abs(level("A1") - level("A2")) < 0.1  # equal marks, equal level


def test_section_gain_crescendo_rises_through_its_section():
    """Hole in the Reef's Ladder is marked mf to ff, so the level climbs bar by bar."""
    _, timeline = _load(6)
    total = int(timeline.card_s * renderer.SAMPLE_RATE)
    gain = renderer.section_gain(timeline, total, 0)
    span = timeline.span("Ladder")
    probes = np.linspace(span.start + 1.0, span.end - 1.0, 6)
    values = gain[(probes * renderer.SAMPLE_RATE).astype(int)]
    assert np.all(np.diff(values) > 0)


def test_held_bass_note_swells_and_relaxes():
    event = renderer.Ev("bass", "pedal", "bass", 0.0, 4.0, 38, 0.6, 0.0)
    signal = renderer._bass(event)
    sr = renderer.SAMPLE_RATE
    rms = [
        np.sqrt(np.mean(signal[int(a * sr) : int(b * sr)] ** 2))
        for a, b in ((0.4, 0.8), (1.8, 2.2), (3.4, 3.8))
    ]
    assert rms[1] > rms[0] * 1.04
    assert rms[1] > rms[2] * 1.04
