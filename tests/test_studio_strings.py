"""Measure the dry stem, including its unforced tail, rather than pinning a waveform."""

from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from clangor_visualis_machina.studio.score import Note, PerformanceScore
from clangor_visualis_machina.studio.strings import (
    Contact,
    Setup,
    String,
    load_setup,
    render_player,
)

RATE = 16000
STUDY = Path(__file__).resolve().parents[1] / "tools/strings"


def _score(midi=50, **kwargs):
    return PerformanceScore("Dry", 1, (Note("A", "violin", 0, 0.48, midi=midi, **kwargs),), seed=17)


def _rms(audio):
    return np.sqrt(np.mean(audio**2))


def _spectrum(audio, rate):
    size = 4 * rate
    return np.fft.rfftfreq(size, 1 / rate), abs(np.fft.rfft(audio * np.hanning(len(audio)), size))


@pytest.mark.parametrize(
    ("string", "midi", "rate"),
    [
        (
            String(
                tuning_midi=28,
                gauge_mm=1.1,
                scale_mm=940,
                construction="roundwound",
                winding="phosphor-bronze",
            ),
            28,
            22050,
        ),
        (String(gauge_mm=0.28), 50, 44100),
        (String(gauge_mm=0.45), 57, 48000),
        (String(tuning_midi=69, gauge_mm=0.22, scale_mm=360), 81, 16000),
    ],
)
@pytest.mark.parametrize("gesture", ["pluck", "bow"])
def test_pitch_and_free_decay_across_registers(string, midi, rate, gesture):
    audio = render_player(_score(midi), "A", Setup((string,)), Contact(gesture), rate=rate)
    hz, spectrum = _spectrum(audio[rate // 2 :], rate)
    target = 440 * 2 ** ((midi - 69) / 12)
    band = (hz > 0.9 * target) & (hz < 1.1 * target)
    measured = hz[band][spectrum[band].argmax()]
    assert abs(measured - target) < max(0.3, target * 0.001)
    assert spectrum[band].max() > spectrum.max() * 0.15
    assert 0 < _rms(audio[-rate // 10 :]) < 0.8 * _rms(audio[rate // 2 : rate * 6 // 10])


def test_settled_bow_has_no_prominent_folded_partials():
    string = String(tuning_midi=77, gauge_mm=0.17, scale_mm=250)
    bow = Contact("bow", position=0.05, width_mm=0.2, noise=0)
    audio = render_player(_score(89, pressure=1), "A", Setup((string,)), bow, rate=RATE)
    hz, spectrum = _spectrum(audio[RATE // 4 : round(0.43 * RATE)], RATE)
    pitch = 440 * 2 ** (20 / 12)
    distance = abs(hz - np.rint(hz / pitch) * pitch)
    assert np.sum(spectrum[distance > 45] ** 2) < 1e-5 * np.sum(spectrum**2)


def test_open_nut_is_replaced_by_finger_and_other_controls_are_audible():
    def take(midi, *args, **kwargs):
        return render_player(_score(midi), "A", *args, rate=RATE, **kwargs)

    open_d, stopped = take(50), take(55)
    soft_nut = Setup(nut="polymer")
    assert _rms(take(50, soft_nut)) < _rms(open_d)
    assert np.array_equal(stopped, take(55, soft_nut))
    assert _rms(take(55, Setup(saddle="brass"))) > _rms(stopped)
    assert _rms(take(55, Setup(action_mm=0.5))) < _rms(stopped)
    assert _rms(take(55, Setup((String(damping=3),)))[-2000:]) < 0.5 * _rms(stopped[-2000:])
    for edit in (Contact(width_mm=15), Contact(attack_ms=2)):
        assert _rms(take(50, contact=edit) - open_d) > 0.001 * _rms(open_d)


@pytest.mark.parametrize("gesture", ["pluck", "bow"])
def test_contact_moves_upper_energy_and_bow_sustains(gesture):
    def take(position):
        return render_player(_score(), "A", contact=Contact(gesture, position), rate=RATE)

    bridge, board = take(0.085), take(0.31)
    assert _rms(np.diff(bridge)) / _rms(bridge) > 1.35 * _rms(np.diff(board)) / _rms(board)
    if gesture == "bow":
        assert _rms(board[5000:6500]) > 0.7 * _rms(board[1800:3300])
        assert _rms(board[8100:9200]) > 0.05 * _rms(board[5000:6500])


def test_sympathetic_string_survives_deliberate_damping_without_runaway():
    score = _score(articulation="muted")
    strings = (String(), String(name="other"))
    isolated = render_player(score, "A", Setup(strings, coupling=0), rate=RATE)
    coupled = render_player(score, "A", Setup(strings, coupling=1), rate=RATE)
    tail = _rms(coupled[-4000:])
    assert _rms(isolated[-4000:]) < tail * 0.001
    assert 0.001 * _rms(coupled[:4000]) < tail < 0.2 * _rms(coupled[:4000])
    # With the bridge disconnected, adding an independently played string is linear.
    second = replace(score.notes[0], voice="other", time=0.1, midi=55, articulation="normal")
    duet = replace(score, notes=(*score.notes, second))
    setup = Setup(strings, coupling=0)
    other = render_player(replace(score, notes=(second,)), "A", setup, rate=RATE)
    np.testing.assert_allclose(
        render_player(duet, "A", setup, rate=RATE), isolated + other, atol=1e-12
    )


def test_local_seed_and_studio_member_isolation():
    score = PerformanceScore.load(STUDY / "afterlight.toml")
    setup = load_setup(STUDY / "setup.toml", "Study")
    short = replace(score, notes=score.notes[:2], duration=1.5)
    guest = Note("B", "upright-bass", 0, 0.6, midi=36)

    def play(piece, noise=0.5):
        return render_player(piece, "Study", setup, Contact("bow", noise=noise), rate=RATE)

    audio = play(short)
    assert np.array_equal(audio, play(replace(short, notes=(guest, *short.notes))))
    assert not np.array_equal(audio, play(replace(short, seed=18)))
    assert np.array_equal(play(short, 0), play(replace(short, seed=18), 0))


def test_extreme_contacts_and_full_bridge_are_finite():
    strings = tuple(String(name=str(i), damping=0.25) for i in range(12))
    setup = Setup(strings, coupling=1, action_mm=12)
    notes = tuple(
        Note("A", "violin", 0, 0.18, voice=s.name, midi=50, velocity=1, pressure=1) for s in strings
    )
    score = PerformanceScore("All", 0.25, notes)
    for contact, rate in [
        (Contact("bow", 0.035, 15, 300, 1), 16000),
        (Contact("pluck", 0.95, 0.2, 0.1, 1), 96000),
    ]:
        audio = render_player(score, "A", setup, contact, rate=rate)
        assert np.isfinite(audio).all() and 0 < _rms(audio) < 5


@pytest.mark.parametrize(
    ("fields", "message"),
    [
        ({"gauge_mm": float("nan")}, "gauge_mm"),
        ({"core": "glass"}, "core"),
        ({"scale_mm": True}, "scale_mm"),
        ({"winding": "nickel"}, "remove winding"),
        ({"construction": "flatwound"}, "winding"),
        ({"gauge_mm": 3.5}, "change gauge"),
        ({"tuning_midi": 74, "gauge_mm": 0.15}, "strain"),
    ],
)
def test_bad_setups_suggest_a_correction(fields, message):
    with pytest.raises(ValueError, match=message):
        String(**fields)


def test_unplayable_fingerings_and_invalid_numerics():
    score = _score()
    with pytest.raises(ValueError, match="overlapping"):
        render_player(replace(score, notes=score.notes * 2), "A")
    with pytest.raises(ValueError, match="retune"):
        render_player(_score(49), "A")
    with pytest.raises(ValueError, match="voice"):
        render_player(_score(voice="E"), "A")
    with pytest.raises(ValueError, match="sample rate"):
        render_player(score, "A", rate=8000)
    with pytest.raises(ValueError, match="split"):
        render_player(replace(score, duration=3600), "A")
    with pytest.raises(ValueError, match="position"):
        Contact(position=float("inf"))
    with pytest.raises(ValueError, match="width"):
        render_player(_score(74), "A", contact=Contact(position=0.035, width_mm=15))
