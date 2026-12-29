"""Shared respiratory players through public Studio score and mixer paths."""

from dataclasses import replace
from pathlib import Path
from shutil import which

import numpy as np
import pytest

from clangor_visualis_machina.studio.audition import passage
from clangor_visualis_machina.studio.mix import RATE, mix
from clangor_visualis_machina.studio.rig import BandRig
from clangor_visualis_machina.studio.score import Note, PerformanceScore
from clangor_visualis_machina.studio.winds import BRASS, WINDS
from clangor_visualis_machina.studio.winds.session import forecast

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    "instrument,model",
    [(s, None) for s in sorted(WINDS)]
    + [("sax", "alto"), ("sax", "baritone"), ("sax", "bass"), ("blackthorn", "bass")],
)
def test_wind_needs_real_air(instrument, model):
    if instrument in BRASS and not which("cc"):
        pytest.skip("the lip solver requires cc")
    note = Note(
        "Solo",
        instrument,
        0,
        0.4,
        65 if "flute" in instrument else 56,
        synth={"model": model} if model else None,
    )
    score = PerformanceScore("Air", 0.8, (note,), players={"Solo": {}})
    assert forecast(score)["Solo"]["used_l"] > 0
    dry = replace(score, players={"Solo": {"fill": 0}})
    assert not mix(dry)[0].any()
    audio = mix(score)[0]
    assert np.isfinite(audio).all() and np.std(audio) > 1e-4


def test_change_instrument_keeps_air_and_solo_clock():
    score = PerformanceScore.load(ROOT / "docs/examples/wind-players.toml")
    info = forecast(score)["River"]
    assert info["refill_l"] > 0 and info["coughs"]
    assert info["start_l"] + info["refill_l"] == pytest.approx(
        info["final_l"] + info["used_l"] + info["spill_l"], abs=1e-8
    )
    silent = replace(score, players={"River": dict(score.players["River"], inhale_sound=0)})
    assert forecast(silent) == forecast(score)
    clip, a, b = passage(score, 3.9, 2.0)
    assert (a, b) == (round(3.9 * RATE), round(5.9 * RATE))
    first = mix(score)[0]
    np.testing.assert_array_equal(first, mix(clip, solo="River")[0])
    without = replace(score, players={"River": dict(score.players["River"], cough=0)})
    plain = mix(without)[0]
    # FFT room convolution can propagate roundoff from later differences.
    np.testing.assert_allclose(first[: 3 * RATE], plain[: 3 * RATE], atol=1e-11, rtol=0)
    assert not np.allclose(first[a:b], plain[a:b])


def test_no_free_air_on_swap():
    a = Note("River", "clarinet", 0, 0.5, 60)
    b = Note("River", "tenor-sax", 0.5, 0.5, 60)
    score = PerformanceScore("Dry", 2, (a, b), players={"River": {"fill": 0}})
    assert not mix(score)[0].any()
    refill = replace(score, notes=(a, replace(b, time=1)))
    assert forecast(refill)["River"]["refill_l"] > 0
    assert np.std(mix(refill)[0][RATE:]) > 0.001
    with pytest.raises(ValueError, match="overlapping"):
        replace(score, notes=(a, replace(b, time=0.25)))
    with pytest.raises(ValueError, match="wind instruments"):
        replace(score, notes=(replace(a, instrument="piano"),))
    with pytest.raises(ValueError, match="increasing beat"):
        replace(score, players={"River": {"smoke": [[1, 0], [1, 1]]}})


def test_existing_rig_opt_in(tmp_path):
    rig = BandRig.load(ROOT / "bands/rigs/B-05-velvet-acacia.toml")
    source = tmp_path / "olin.toml"
    source.write_text(
        'title="Home"\nduration=1\n[[notes]]\nmember="Olin Reed"\ntime=0\nduration=0.5\nmidi=50\n'
    )
    legacy = PerformanceScore.load(source, rig)
    assert forecast(legacy) == {}
    source.write_text(source.read_text() + '[players."Olin Reed"]\nfill=0.4\n')
    player = PerformanceScore.load(source, rig)
    assert forecast(player)["Olin Reed"]["used_l"] > 0
    assert not np.array_equal(mix(legacy)[0], mix(player)[0])


def test_double_cough_tracks_expulsion():
    from clangor_visualis_machina.studio.winds.outlet import outlet
    from clangor_visualis_machina.studio.winds.session import prepare

    note = Note("River", "concert-flute", 0, 5, 62)
    config = {"River": {"body": "ember", "cough": 1, "cough_seed": 17}}
    song = PerformanceScore("Catch", 6, (note,), players=config)
    line, _, air, motion, _, _ = prepare(song, "River", [note])
    assert len(motion.events) == 1 and motion.events[0]["double"]
    event = motion.events[0]
    _, _, fold = motion.couple(air)
    cough = outlet(motion, air, fold)
    assert len(cough) == line.frames

    def burst(offset):
        a = round((event["start_s"] + offset * event["stretch"]) * RATE)
        return np.std(cough[a : a + round(0.10 * RATE)])

    assert burst(0.08) > burst(0.29) > 0.005
    air.flow[:] = 0
    assert not outlet(motion, air, fold).any()
