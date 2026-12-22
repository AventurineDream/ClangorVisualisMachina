"""Audible contracts for CVM #109. Run pytest experiments/piano-vesper."""

import numpy as np
import pytest
from replay import probe, rms, takes, write_take
from scipy.io import wavfile
from study import RATE, ROOT, prepare, read, render

PIANO = read(ROOT / "felt.toml")
SMALL = dict(PIANO, keys=[57, 69])
NOTE = {"time": 0.0, "midi": 57, "duration": 0.21, "velocity": 0.62}
SCORE = dict(notes=[NOTE], tail=0.84)


@pytest.mark.parametrize(
    ("bad", "location"),
    [
        ([0.12, 1.1], r"pedal\[1\]\[1\]"),
        ([0.12, np.nan], r"pedal\[1\]\[1\]"),
        ([0.01, 0.5], r"pedal\[1\]\[0\]"),
        ([0.1, 0.5], r"pedal\[1\]\[0\]"),
        ([0.15], r"pedal\[1\]"),
        ([2, 1], r"pedal\[1\]"),
    ],
)
def test_bad_pedal(bad, location):
    """A player should be able to find a bad point without reading the DSP."""
    with pytest.raises(ValueError, match=location):
        prepare(SMALL, dict(SCORE, pedal=[[0.1, 0.3], bad]))


@pytest.mark.parametrize(
    "change", [dict(midi=59), dict(velocity=0), dict(velocity=True), dict(duration=-1)]
)
def test_invalid_note(change):
    """Reject silent substitutes and invalid strike coordinates."""
    with pytest.raises(ValueError, match=r"notes\[0\]"):
        prepare(SMALL, dict(notes=[dict(NOTE, **change)]))


def test_curve():
    """No pedal until the first point. Interpolate, then hold."""
    _, curve = prepare(SMALL, dict(SCORE, pedal=[[0.25, 1.0], [0.75, 0.5]]))
    assert list(curve[:: RATE // 4]) == [0, 1, 0.75, 0.5, 0.5]


def test_lift_and_catch():
    """A late catch preserves surviving vibrations without reviving a dead string."""

    def tail(curve):
        audio, _ = render(SMALL, dict(SCORE, pedal=curve))
        return rms(audio[3 * RATE // 4 :])

    full = tail([[0, 1]])
    half = tail([[0, 0.5]])
    dry = tail([])
    caught = tail([[0.225, 0], [0.25, 1]])
    assert full > caught > half > dry * 5
    assert tail([[0, 1], [0.36, 1], [0.41, 0]]) < full * 0.06
    # Compare to the dry room floor. The lid response outlives the closed string.
    late = tail([[0.7, 0], [0.75, 1]])
    assert abs(late - dry) < 0.01 * dry


def test_bridge():
    """An unplayed octave receives energy through the bridge with dampers up."""
    score = dict(SCORE, pedal=[[0, 1]])
    _, open_keys = render(SMALL, score)
    _, separate = render(dict(SMALL, bridge=0), score)
    _, closed = render(SMALL, SCORE)
    assert open_keys[1] > closed[1] > separate[1] == 0


def test_restrike():
    """An older key-up cannot mute a later attack. The second hit keeps prior motion."""
    repeat = dict(NOTE, time=0.16, duration=0.65, velocity=0.31)
    both, _ = render(SMALL, dict(notes=[NOTE, repeat], tail=0.24))
    first, _ = render(SMALL, SCORE)
    fresh, _ = render(SMALL, dict(notes=[repeat], tail=0.24))
    cut = round(0.16 * RATE)
    np.testing.assert_allclose(both[:cut], first[:cut], atol=1e-12)
    assert rms(both[cut:] - fresh[cut:]) > 1e-4
    assert rms(both[RATE // 2 :]) > 5 * rms(first[RATE // 2 :])
    extended, _ = render(SMALL, dict(notes=[dict(NOTE, duration=0.73), repeat], tail=0.24))
    np.testing.assert_array_equal(both, extended)


def test_replay_and_gain(tmp_path):
    """Fresh render is exact and the matching operation is a single factor."""
    raw, energy = render(SMALL, SCORE)
    again, residue = render(SMALL, SCORE)
    np.testing.assert_array_equal(raw, again)
    np.testing.assert_array_equal(energy, residue)
    report = write_take(tmp_path, "test", SCORE, raw)
    rate, matched = wavfile.read(tmp_path / "matched" / "test.wav")
    assert rate == RATE
    np.testing.assert_array_equal(
        matched, (raw.astype("f").astype(float) * report["gain"]).astype("f")
    )


@pytest.mark.parametrize("midi", [33, 57, 88])
def test_hammer(midi):
    """Check actual pitch, dynamic range, decay and color shift on three registers."""
    instruments = dict(PIANO, keys=[midi])
    reports = []
    for velocity in [0.26, 0.85]:
        note = dict(NOTE, duration=1.1, midi=midi, velocity=velocity)
        audio, _ = render(instruments, dict(notes=[note], tail=0.5))
        assert np.isfinite(audio).all() and 0 < abs(audio).max() < 1
        report = probe(audio, note)
        assert abs(report["cents"]) < 4
        assert report["held_change_db"] < -1
        reports.append((rms(audio), report["attack_centroid_hz"]))
    assert reports[1][0] > reports[0][0] * 2
    assert reports[1][1] > reports[0][1]


def test_comparisons():
    """Pedal variants use identical notes. The held course changes after the attack."""
    suite = list(takes())
    for _, score, _ in suite:
        prepare(PIANO, score)
    phrases = [s for name, s, _ in suite if name.startswith("sill-")]
    assert len(phrases) == 5
    assert all(s["notes"] == phrases[0]["notes"] for s in phrases)
    score = dict(notes=[dict(NOTE, duration=2.5)], tail=0.1)
    solo, _ = render(SMALL, score, single=57)
    coupled, _ = render(SMALL, score)

    def decay(y):
        return rms(y[2 * RATE :]) / rms(y[: RATE // 3])

    assert abs(decay(solo) - decay(coupled)) > 0.01


def test_bass_can_outlast_a_short_press():
    """Protect the bottom of the chord through a long, exposed pedal hold."""
    bass = dict(PIANO, keys=[33])
    note = dict(NOTE, midi=33, duration=0.30, velocity=0.54)
    score = dict(notes=[note], tail=5.8, pedal=[[0, 1], [4.4, 1], [4.65, 0]])
    audio, energy = render(bass, score)

    # Look specifically at the low A, excluding its overtones and the attack.
    def fundamental(t):
        start = round(t * RATE)
        y = audio[start : start + RATE // 2].mean(axis=1)
        spectrum = np.abs(np.fft.rfft(y * np.hanning(len(y))))
        return max(spectrum[26:30])

    assert fundamental(3.8) > 0.08 * fundamental(0.1)
    assert fundamental(5.55) < 0.015 * fundamental(3.8)
    assert energy[0] < 1e-8


def test_shallow_changes_redistribute_the_chord():
    """Half and two-thirds travel differ, and treble dampers return earlier."""

    def decay(midi, lift):
        note = dict(NOTE, midi=midi, duration=0.3, velocity=0.54)
        audio, _ = render(dict(PIANO, keys=[midi]), dict(notes=[note], tail=1.1, pedal=[[0, lift]]))
        return rms(audio[RATE:]) / rms(audio[: RATE // 3])

    bass = [decay(33, x) for x in (0.32, 0.50, 0.66, 1)]
    assert bass[0] < bass[1] < bass[2] < bass[3]
    treble = decay(76, 0.5) / decay(76, 1)
    assert bass[1] / bass[3] > treble * 2


def test_return_then_press_again():
    """A partial return shortens sustain even when the final pedal position agrees."""
    down = dict(SCORE, pedal=[[0, 1]])
    skim = dict(SCORE, pedal=[[0, 1], [0.32, 1], [0.42, 0.25], [0.56, 0.25], [0.64, 1]])
    seated = dict(SCORE, pedal=[[0, 1], [0.32, 1], [0.42, 0], [0.56, 0], [0.64, 1]])
    full, partial, short = [render(SMALL, score)[0] for score in (down, skim, seated)]
    for track in (partial, short):
        np.testing.assert_allclose(
            track[: round(0.32 * RATE)], full[: round(0.32 * RATE)], atol=1e-12
        )
    assert rms(full[-9600:]) > 2 * rms(partial[-9600:]) > 4 * rms(short[-9600:])


def test_treble_octave_and_touch():
    """Listen for a clear soft E6 and a brighter, still pitch-led hard E6."""
    octave_levels = []
    for velocity in (0.26, 0.52, 0.85):
        note = dict(NOTE, midi=88, duration=0.45, velocity=velocity)
        audio, _ = render(PIANO, dict(notes=[note], tail=0.1))
        # After the knock, compare partial peaks with room for tuning and
        # dispersion. Measure the audible stereo mix folded to mono.
        window = audio[round(0.015 * RATE) : round(0.175 * RATE)].mean(axis=1)
        spectrum = np.abs(np.fft.rfft(window * np.hanning(len(window)), RATE))
        root = max(spectrum[1304:1335])
        octave = max(spectrum[2624:2655])
        octave_levels.append(octave / root)
    soft, medium, hard = octave_levels
    assert 0 < soft < medium < hard < 0.35
    assert hard > 1.5 * soft


def test_clerestory_uses_the_two_upper_keys():
    """Keep the exposed, firm and returning high E in the listening suite."""
    score = next(score for name, score, _ in takes() if name == "clerestory")
    strikes, _ = prepare(PIANO, score)
    assert strikes[0][1] == PIANO["keys"].index(88)
    assert any(PIANO["keys"][key] == 81 for _, key, _, _ in strikes)
    high = [v for _, key, _, v in strikes if PIANO["keys"][key] == 88]
    assert high[-1] < high[0] < max(high)
