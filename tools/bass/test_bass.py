"""Acceptance probes for the opt-in adapter, run against the pinned PR dependency."""

import numpy as np
import pytest
from bass import CARD, phrase, read, render
from clangor_visualis_machina.studio.strings.playing import allocate
from play import GROOVE, drums


def test_agreed_fixture():
    """Resolve A1 explicitly, then by sounding pitch, with different gates."""
    take = phrase(
        [
            dict(at=0, beats=1, voice="E", fret=5, velocity=0.8),
            dict(
                at=1,
                beats=1,
                midi=33,
                velocity=0.6,
                play="mute",
                contact=dict(pick="pick", position=0.18),
            ),
        ],
        tempo=120,
    )
    events = allocate(
        list(zip(take.score.notes, take.gestures, strict=True)), take.setup, take.contact, 32000
    )
    assert [
        (
            e.string.name,
            e.note.midi,
            e.start,
            e.stop,
            e.contact.pick,
            e.contact.position,
            e.contact.mute,
        )
        for e in events
    ] == [("E", 33, 0, 16000, "finger", 0.24, 0), ("A", 33, 16000, 26400, "pick", 0.18, 0.65)]
    assert take.score.duration == 3


@pytest.mark.parametrize(
    ("row", "error"),
    [
        (dict(midi=33, voice="E", fret=5), "a fret needs a voice"),
        (dict(voice="A", fret=4.5), "integer fret"),
        (dict(midi=33, velocity=float("nan")), "velocity"),
        (dict(midi=33, play="palm"), "choose play"),
        (dict(midi=33, position=[[0.5, 0.1], [0.2, 0.4]]), "increase strictly"),
        (dict(midi=33, contact=dict(position=0.01)), "position"),
        (dict(midi=33, contact=dict(gesture="bow")), "pluck controls"),
    ],
)
def test_invalid(row, error):
    """Refuse unplayable controls with row context."""
    with pytest.raises(ValueError, match=f"note 1: .*{error}"):
        phrase([dict(at=0, **row)])


def test_no_stealing():
    """A named string must be free for a new note."""
    take = phrase([dict(at=t, voice="A", fret=2) for t in (0, 0.1)])
    with pytest.raises(ValueError, match="overlapping"):
        render(take, 16000)


def test_recall_and_control(tmp_path):
    """A saved card recalls the same take, with seed and velocity still effective."""
    card = tmp_path / "bass.toml"
    card.write_bytes(CARD.read_bytes())

    def play(v, seed=94, **kwargs):
        return render(
            phrase([dict(at=0, midi=33, velocity=v, **kwargs)], tail=0.25, card=card, seed=seed),
            16000,
        )

    x = play(0.85)
    assert np.array_equal(x, play(0.85))
    assert not np.array_equal(x, play(0.85, 95))
    assert np.std(x) > np.std(play(0.3))
    assert np.std(x) > np.std(play(0.85, play="ghost"))
    assert len(x) == 8800
    card.write_text(card.read_text().replace("position_mm=135", "position_mm=75"))
    assert not np.array_equal(x, play(0.85))


def test_score_and_kit():
    """The backbeat has a separate deterministic generator."""
    score = phrase(**read(GROOVE)).score
    assert np.array_equal(drums(score), drums(score))
    assert len(score.notes) == 28
    assert score.seed == 94


def test_line_chord_and_motion():
    """Play two touching notes under one finger, then a dyad with a moving mute."""
    take = phrase(
        [
            dict(at=0, voice="A", fret=3, velocity=0.8),
            dict(at=0.5, voice="A", fret=5, link="hammer", velocity=0.6),
            dict(at=1, voice="E", fret=5, mute=[[0, 0], [1, 0.9]]),
            dict(at=1, voice="D", fret=7, position=[[0, 0.15], [1, 0.3]]),
        ],
        tail=0.25,
    )
    events = allocate(
        list(zip(take.score.notes, take.gestures, strict=True)), take.setup, take.contact, 16000
    )
    assert events[0].connects and events[1].linked
    assert events[1].note.velocity == 0.6
    assert events[2].start == events[3].start
    assert events[2].value("mute", 0.5, 0) == 0.45
    assert np.std(render(take, 16000)) > 0


def test_loudness_and_stem():
    """Verify the listening path on a short attack using the actual meter."""
    from play import measure

    take = phrase([dict(at=0, midi=33)], tail=0.5)
    x = render(take, 32000)
    level, peak = measure(x, 32000)
    louder, _ = measure(x * 2, 32000)
    assert 5.95 < louder - level < 6.1
    assert level < peak < 0
