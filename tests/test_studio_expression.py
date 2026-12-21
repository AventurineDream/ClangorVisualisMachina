"""Exercise playing gestures, loose bridges and sympathetic chords."""

from dataclasses import replace

import numpy as np
import pytest

from clangor_visualis_machina.studio.instruments import RATE
from clangor_visualis_machina.studio.mix import mix
from clangor_visualis_machina.studio.score import Note, PerformanceScore
from clangor_visualis_machina.studio.wavetable import parse_synth, voice


def key(**p):
    return Note("Keys", "wavetable", 0, 0.48, 57, synth={"body": "string", **p})


@pytest.mark.parametrize(
    "bad",
    [
        {"friction": 0.4},
        {"exciter": "air", "routes": ["lfo friction 1"]},
        {"exciter": "pluck", "breath": 1},
        {"exciter": "oscillator", "routes": ["env breath 1"]},
        {"rattle": 1.4},
        {"strain": -0.3},
        {"coupling": True},
        {"routes": ["env coupling .5"]},
        {"routes": ["lfo strain -1.1"]},
        {"coupling": float("nan")},
    ],
)
def test_bad_control(bad):
    with pytest.raises(ValueError):
        key(**bad)


@pytest.mark.parametrize("name", ["friction", "breath", "strain", "rattle"])
def test_gesture_is_seeded_and_audible(name):
    p = dict(exciter="bow", hardness=0.74, body_seed=123, force=0.91)
    patch = parse_synth(["body=string", "exciter=bow", name + "=.81"])
    assert patch[name] == 0.81
    a = voice(key(**p), RATE)
    b = voice(key(**p, **{name: 0}), RATE)
    np.testing.assert_array_equal(a, b)
    active = key(**p, routes=[f"env {name} .96"])
    y = voice(active, RATE)
    np.testing.assert_array_equal(y, voice(active, RATE))
    assert np.isfinite(y).all() and np.std(y - a) > 1e-4
    assert not np.any(voice(replace(active, synth={**active.synth, "force": 0}), RATE))


def listen(*notes, solo=None):
    return mix(PerformanceScore("Ribs", 1.6, notes, room_seconds=0), solo=solo)[0]


def pair():
    sender = replace(key(exciter="bow", ring=0.16, coupling=1, release=0.04), time=0.12, pan=-1)
    receiver = replace(key(force=0, ring=2.5, coupling=1), duration=1.21, pan=1)
    return sender, receiver


def test_held_silent_key_receives_pitch_and_rings_after_sender_stops():
    sender, receiver = pair()
    assert not listen(receiver).any()
    both = listen(sender, receiver)
    np.testing.assert_array_equal(both, listen(receiver, sender))
    np.testing.assert_array_equal(both, listen(sender, receiver, solo="Keys"))
    np.testing.assert_allclose(both[:, 0], listen(sender)[:, 0], atol=1e-12)
    assert not both[: round(0.12 * RATE), 1].any()
    tail = both[round(0.69 * RATE) : RATE, 1]
    assert np.std(tail) > 0.001
    assert np.argmax(abs(np.fft.rfft(tail, RATE))) == pytest.approx(220, abs=1)
    detuned = listen(sender, replace(receiver, midi=58))
    assert np.std(tail) > 5 * np.std(detuned[round(0.69 * RATE) : RATE, 1])


def test_participation_both_ways_and_per_member():
    a, b = pair()
    for first, second in [
        (a, replace(b, member="Bass")),
        (a, replace(b, time=0.67, duration=0.5)),
        (a, replace(b, synth={**b.synth, "coupling": 0})),
        (replace(a, synth={**a.synth, "coupling": 0}), b),
    ]:
        np.testing.assert_array_equal(listen(first, second), listen(first))
    np.testing.assert_array_equal(listen(a, b, solo="Other"), np.zeros((round(1.6 * RATE), 2)))


def test_multiple_simultaneous_keys_no_self_or_feedback():
    a, b = pair()
    b = replace(b, time=a.time)
    c = replace(b, pan=0)
    np.testing.assert_allclose(listen(a, b, c), listen(c, b, a), atol=1e-12)
    dry = listen(a)
    np.testing.assert_array_equal(dry, listen(replace(a, synth={**a.synth, "coupling": 0})))
    np.testing.assert_allclose(
        listen(a, b, c) - dry, (listen(a, b) - dry) + (listen(a, c) - dry), atol=1e-11
    )


def test_extreme_layers_glide_and_score_boundary():
    n = key(
        body="plate",
        body_to="string",
        exciter="air",
        breath=1,
        rattle=1,
        strain=1,
        coupling=1,
        grain=0.36,
        space=0.23,
        sub=0.86,
        routes=["progress morph 1"],
    )
    both = listen(
        n, replace(n, midi=112, time=0.21, glide_from=75), replace(n, time=1.57, duration=0.025)
    )
    assert np.isfinite(both).all() and np.max(abs(both)) < 1.5
