"""Listen through the public score and player-card path."""

from pathlib import Path

import numpy as np
import pytest

from clangor_visualis_machina.studio.strings.performance import load_take
from clangor_visualis_machina.studio.strings.section import Section

EXAMPLES = Path(__file__).resolve().parents[1] / "tools/strings"


def line(tmp_path, settings, notes="{midi=69, duration=0.46}"):
    path = tmp_path / "line.toml"
    path.write_text(f"duration=0.55\n{settings}\nnotes=[{notes}]\n")
    return load_take(path)


def test_violins_play_in_stereo_and_repeat(tmp_path):
    take = line(tmp_path, 'preset="violin"\nsection={players=3,pizzicato=1}')
    assert [s.tuning_midi for s in take.setup.strings] == [55, 62, 69, 76]
    audio = take.render(16000)
    assert audio.shape == (8800, 2)
    assert np.isfinite(audio).all()
    assert np.std(audio[:, 0] - audio[:, 1]) > 1e-5
    np.testing.assert_array_equal(audio, take.render(16000))


def test_written_strokes_and_split_have_distinct_sustain(tmp_path):
    def stroke(technique):
        return line(
            tmp_path, 'preset="cello"', f'{{midi=52,duration=0.46,technique="{technique}"}}'
        ).render(16000)

    pluck, bow = stroke("pizzicato"), stroke("arco")
    assert pluck.ndim == bow.ndim == 1
    assert np.std(pluck[:500]) > np.std(pluck[5600:7200]) * 2 > 0
    assert np.std(bow[5600:7200]) > np.std(bow[:500])
    mix = line(
        tmp_path,
        'preset="cello"\nsection={players=2,pizzicato=1,width=0,variation=0,timing_ms=0,tuning_cents=0}',
        "{midi=52,duration=0.46}",
    ).render(16000)
    np.testing.assert_allclose(mix[:, 0], (pluck + bow) / 2, atol=1e-10)
    np.testing.assert_allclose(mix[:, 0], mix[:, 1], atol=1e-10)


def test_no_pressure_is_silent_in_a_section(tmp_path):
    take = line(tmp_path, 'preset="viola"\ncontact={force_n=0}\nsection={players=2}')
    assert not take.render(16000).any()


def test_harp_courses_overlap_and_ring(tmp_path):
    take = line(
        tmp_path, 'preset="harp"', "{time=0,midi=24,duration=0.1},{time=0,midi=103,duration=0.1}"
    )
    audio = take.render(16000)
    assert np.isfinite(audio).all() and np.std(audio[3200:]) > 1e-5
    for note in ('{midi=50,technique="arco"}', "{midi=104}", "{midi=23}"):
        with pytest.raises(ValueError, match="harp"):
            line(tmp_path, 'preset="harp"', note).render(16000)


@pytest.mark.parametrize(
    "values",
    [
        dict(players=0),
        dict(players=True),
        dict(players=17),
        dict(players=2, pizzicato=3),
        dict(width=-1),
    ],
)
def test_invalid_seating(values):
    with pytest.raises(ValueError, match="section"):
        Section(**values)


def test_same_motif_different_players():
    for player, count in zip(
        ("SoloPizz", "SixPizz", "SoloBow", "SixBow", "Split"), (1, 6, 0, 0, 3), strict=True
    ):
        take = load_take(EXAMPLES / "motif.toml", player, rig=EXAMPLES / "desks.toml")
        assert take.section.pizzicato == count
        assert len(take.gestures) == 6


def test_vibrato_has_room_below_the_open_violin_a(tmp_path):
    from clangor_visualis_machina.studio.strings.playing import allocate

    def stroke(extra):
        note = (
            "{midi=69,duration=0.5,vibrato_rate=5,vibrato_depth=0.3,vibrato_delay=0" + extra + "}"
        )
        take = line(tmp_path, 'preset="violin"', note)
        return allocate(
            list(zip(take.score.notes, take.gestures, strict=True)), take.setup, take.contact, 16000
        )[0]

    event = stroke("")
    pitches = [event.pitch(f) for f in np.linspace(0.21, 0.99, 100)]
    assert event.string.name == "D"
    assert min(pitches) < 68.78 and max(pitches) > 69.22
    assert stroke(',voice="A"').string.name == "A"
    assert stroke(',technique="pizzicato"').string.name == "A"


def test_bowed_vibrato_leaves_room_for_double_stops(tmp_path):
    take = line(
        tmp_path,
        'preset="violin"',
        '{midi=69,duration=0.46,vibrato_depth=0.3},{voice="D",midi=62,time=0,duration=0.46}',
    )
    assert np.std(take.render(16000)) > 0


def test_weir_bass_joins_plucked_attacks_to_sustained_vibrato():
    def take(member):
        return load_take(EXAMPLES / "weir.toml", member, rig=EXAMPLES / "chamber.toml")

    pulse, line = take("Bass"), take("BassBow")
    assert pulse.section.players == line.section.players == 1
    assert pulse.contact.gesture == "pluck" and line.contact.gesture == "bow"
    attacks = {(n.time, n.midi) for n in pulse.score.notes}
    for note in line.score.notes:
        assert (note.time, note.midi) in attacks
        assert note.duration > 2
        assert note.vibrato_depth >= 0.28 if note.midi > 28 else note.vibrato_depth == 0
