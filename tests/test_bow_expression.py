"""Check the phrase through the editable string-score adapter."""

from itertools import pairwise
from pathlib import Path

import numpy as np
import pytest

from clangor_visualis_machina.studio.strings.performance import load_take
from clangor_visualis_machina.studio.strings.playing import allocate
from clangor_visualis_machina.studio.strings.section import _seat

HERE = Path(__file__).resolve().parents[1] / "tools/strings"


def note(tmp_path, controls):
    score = tmp_path / "bow.toml"
    score.write_text(
        'preset="violin"\nduration=0.7\n[[notes]]\nmidi=71\nduration=0.64\n' + controls
    )
    return load_take(score)


def events(take):
    return allocate(
        list(zip(take.score.notes, take.gestures, strict=True)), take.setup, take.contact, 16000
    )


def test_speed_and_weight_come_before_friction(tmp_path):
    for control in ("bow_speed", "bow_weight"):
        assert not note(tmp_path, control + "=[[0,0]]").render(16000).any()
    soft = note(tmp_path, "bow_speed=[[0,0.42],[1,0.42]]").render(16000)
    swell = note(tmp_path, "bow_speed=[[0,0.4],[0.7,1.3],[1,0.4]]").render(16000)
    assert np.std(swell[5500:7600]) > 1.5 * np.std(soft[5500:7600])


def test_independent_lift_and_vibrato(tmp_path):
    long = note(tmp_path, "release_ms=380").render(16000)
    short = note(tmp_path, "release_ms=35").render(16000)
    np.testing.assert_array_equal(long[:4000], short[:4000])
    assert np.std(long[8500:9600]) < np.std(short[8500:9600]) * 0.65
    take = note(
        tmp_path, "vibrato_depth=0.32\nvibrato_delay=0\nvibrato_scale=[[0,1],[0.5,1],[0.75,0]]"
    )
    event = events(take)[0]
    assert np.ptp([event.pitch(t) for t in np.linspace(0.15, 0.5, 40)]) > 0.48
    assert np.ptp([event.pitch(t) for t in np.linspace(0.78, 1, 40)]) < 0.001


@pytest.mark.parametrize(
    "controls",
    [
        "release_ms=0",
        "bow_weight=[[0,2.1]]",
        "bow_speed=[[0,1]]\nspeed_m_s=[[0,0.2]]",
        "bow_weight=[[0,1]]\nforce_n=[[0,1]]",
        "vibrato_scale=[[0,-0.1]]",
    ],
)
def test_reject_conflicts_and_invalid_controls(tmp_path, controls):
    with pytest.raises(ValueError, match="note 1"):
        note(tmp_path, controls)


def test_split_desk_slurs_four_bows_against_six_attacks():
    take = load_take(HERE / "cantabile.toml", "Split", rig=HERE / "desks.toml")
    original = load_take(HERE / "motif.toml")
    assert [(n.onset, n.midi) for n in original.score.notes] == [
        (n.onset, n.midi) for n in take.score.notes
    ]
    for index in range(6):
        strokes = events(_seat(take, index, 0))
        assert [j for j, e in enumerate(strokes) if e.linked] == ([] if index < 3 else [2, 4])
        for a, b in pairwise(strokes):
            if b.linked:
                assert a.connects and a.contact.direction == b.contact.direction


def test_chamber_first_violins_change_fingers_without_restarting_the_bow():
    take = load_take(HERE / "weir.toml", "First", rig=HERE / "chamber.toml")
    strokes = events(take)
    assert any(e.linked for e in strokes)
    for a, b in pairwise(strokes):
        if b.gesture.technique == "legato":
            assert b.linked and a.connects and a.contact.direction == b.contact.direction


def test_slow_and_fast_strokes_change_color_at_equal_energy(tmp_path):
    """Track the upper band separately from the increase in volume."""

    def edge(speed):
        path = tmp_path / "edge.toml"
        path.write_text(
            'preset="violin"\nseed=1905\nduration=1.25\n[[notes]]\n'
            'midi=69\nvoice="D"\nvelocity=0.62\nduration=1.0\n'
            f"bow_speed=[[0,{speed}]]\n"
        )
        a = load_take(path).render(32000)[9600:22400]
        power = np.abs(np.fft.rfft(a * np.hanning(len(a)))) ** 2
        assert np.argmax(power) == 176
        return power[800:].sum() / power.sum()

    assert edge(1.3) > 1.6 * edge(0.7)


def test_long_bow_moves_between_attacks_without_randomizing_recall(tmp_path):
    path = tmp_path / "long.toml"
    path.write_text(
        'preset="violin"\nseed=627\nduration=2.6\n[[notes]]\n'
        'midi=69\nvoice="D"\nvelocity=0.58\nduration=2.42\n'
        "contact={noise=0.59}\nbow_speed=[[0,0.96]]\nposition=[[0,0.19]]\n"
    )
    take = load_take(path)
    stroke = take.render(16000)
    np.testing.assert_array_equal(stroke, take.render(16000))
    # Measure the moving level over 150 ms to suppress individual slip cycles.
    windows = stroke[4800:33600].reshape(-1, 2400)
    levels = 10 * np.log10(np.mean(windows**2, axis=1))
    assert 1.2 < np.ptp(levels) < 8
