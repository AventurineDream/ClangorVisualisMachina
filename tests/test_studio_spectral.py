"""Check spectral control, linked dynamics, note sends and audition boundaries."""

from dataclasses import replace

import numpy as np
import pytest

from clangor_visualis_machina.studio import spectral
from clangor_visualis_machina.studio.audition import _release
from clangor_visualis_machina.studio.instruments import RATE
from clangor_visualis_machina.studio.score import Note
from clangor_visualis_machina.studio.wavetable import parse_synth, voice


def key(**settings):
    return Note("Keys", "wavetable", 0, 0.5, 57, synth=settings)


@pytest.mark.parametrize(
    "bad",
    [
        dict(freeze=-1),
        dict(freeze_at=1.2),
        dict(shift_hz=1801),
        dict(shift=-0.22),
        dict(low_comp=True),
        dict(mid_comp=-1),
        dict(high_comp=1.1),
        dict(comp_db=1),
        dict(comp_attack=0),
        dict(comp_release=0),
        dict(lift=float("nan")),
        dict(orbit=-0.5),
        dict(feedback=0.95),
        dict(diffusion=1.1),
        dict(orbit_beats=0),
        dict(orbit_width=-1),
        dict(orbit_damping=1.2),
        dict(routes=["env shift_hz -1801"]),
        dict(routes=["lfo feedback 1"]),
    ],
)
def test_reject_invalid_spectral_control(bad):
    with pytest.raises(ValueError):
        key(**bad)


def peak(x):
    return np.argmax(abs(np.fft.rfft(x * np.hanning(len(x)), RATE)))


def test_hold_locks_off_bin_pitch_past_silence():
    t = np.arange(RATE) / RATE
    a = np.sin(2 * np.pi * 337 * t) * (t < 0.39)
    y = spectral.hold(a, RATE, 1, 0.21, 1)
    np.testing.assert_array_equal(a[:8800], y[:8800])
    assert peak(y[RATE // 2 :]) == pytest.approx(337, abs=1)
    assert 0.67 < np.std(y[RATE // 2 :]) < 0.75
    assert max(abs(np.diff(y))) < 0.061
    np.testing.assert_array_equal(a, spectral.hold(a, RATE, 1, 0.21, 0))
    assert not spectral.hold(a * 0, RATE, 1, 0.3, 0.7).any()


@pytest.mark.parametrize("hz", [-93, 147])
def test_shift_adds_same_offset_to_each_partial(hz):
    t = np.arange(RATE) / RATE
    x = np.sin(2 * np.pi * 375 * t) + 0.8 * np.sin(2 * np.pi * 750 * t)
    y = spectral.translate(x, RATE, RATE, hz, 1)
    top = np.argsort(abs(np.fft.rfft(y)))[-2:]
    assert sorted(top) == [375 + hz, 750 + hz]
    np.testing.assert_allclose(
        y, spectral.translate(x, RATE, RATE, np.full(len(x), hz), 1), atol=1e-8
    )


def test_upshift_at_nyquist_does_not_fold():
    x = np.sin(2 * np.pi * 21500 * np.arange(RATE) / RATE)
    assert np.std(spectral.translate(x, RATE, RATE, 1800, 1)[1000:-1000]) < 1e-4


@pytest.mark.parametrize("i,f", [(0, 55), (1, 690), (2, 7500)])
def test_linked_band_compressor_and_quiet_lift(i, f):
    t = np.arange(RATE) / RATE
    x = np.sin(2 * np.pi * f * t)
    comps = np.eye(3)[i]
    y, z = spectral.compress(x, 0.6 * x, RATE, {}, comps)
    np.testing.assert_allclose(z, y * 0.6, atol=1e-9)
    assert np.std(y[-5000:]) < 0.45 * np.std(x)
    soft, _ = spectral.compress(0.012 * x, x * 0, RATE, {"lift": 1}, comps)
    assert np.std(soft[-5000:]) > 0.012
    assert not spectral.compress(x * 0, x * 0, RATE, {"lift": 1}, comps)[0].any()


def test_orbit_timing_feedback_and_diffusion():
    ir = spectral._response(RATE, 0.125, 2, 0.66, 0, 0.41)
    first = round(RATE * 0.125)
    assert not ir[:first].any()
    assert abs(ir[first, 0]) > 0.5 and not ir[: 2 * first, 1].any()
    assert abs(ir[2 * first, 1]) > 0.12
    fog = spectral._response(RATE, 0.125, 2, 0.66, 0.95, 0.41)
    assert np.count_nonzero(abs(fog) > 0.001) > 5 * np.count_nonzero(abs(ir) > 0.001)
    assert np.isfinite(fog).all() and np.linalg.norm(fog) < 2
    assert not fog[-1].any()


def test_orbit_width_does_not_change_mono_and_audition_keeps_tail():
    n = key(body="plate", feedback=0.88, orbit_beats=0.75, routes=["velocity orbit .91"])
    a = voice(n, RATE)
    b = voice(key(**n.synth, orbit_width=0), RATE)
    assert _release(n, 120) == pytest.approx(7.25)
    assert len(a) == round((n.gate + _release(n, 120)) * RATE) - 1
    assert np.std(a[RATE:, 0] - a[RATE:, 1]) > 1e-5
    np.testing.assert_allclose(a.mean(axis=1), b[:, 0], atol=1e-12)
    np.testing.assert_array_equal(b[:, 0], b[:, 1])


def test_dedicated_sub_and_zero_depth():
    patch = dict(body="string", force=0, sub=0.75, release=0.17)
    x = voice(key(**patch), RATE)
    y = voice(key(**patch, shift_hz=336, freeze=1, low_comp=0.9, mid_comp=1, high_comp=0.7), RATE)
    np.testing.assert_array_equal(x, y)
    base = dict(voices=3, width=0.65, warp=0.41, grain=0.73, grain_seed=211)
    a = voice(key(**base), RATE)
    b = voice(key(**base, freeze=0, shift=0, shift_hz=-31, high_comp=0, orbit=0), RATE)
    np.testing.assert_array_equal(a, b)


def test_very_short_note_and_routed_oversampling():
    p = parse_synth(
        [
            "warp=.8",
            "orbit_beats=.0625",
            "feedback=.9",
            "space=.32",
            "echo=.21",
            "freeze_at=1",
            "diffusion=.47",
            "shift=.36",
            'routes=["lfo shift_hz -650","env high_comp .76","amp orbit .6","progress freeze .93"]',
        ]
    )
    n = replace(key(**p, release=0.01), duration=0.005)
    y = voice(n, RATE, 400)
    assert y.ndim == 2 and np.isfinite(y).all() and np.std(y) > 0
    np.testing.assert_array_equal(y, voice(n, RATE, 400))
