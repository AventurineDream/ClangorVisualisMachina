"""Check the commissioned band's acoustic identities and repeatable expression."""

from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from clangor_visualis_machina.studio.instruments import RATE, synthesize
from clangor_visualis_machina.studio.rig import BandRig
from clangor_visualis_machina.studio.score import Note


def _voice(instrument, midi=48, **expression):
    note = Note("Player", instrument, 0, 0.8, midi=midi, **expression)
    return synthesize(note, np.random.default_rng(5005), 10)


@pytest.mark.parametrize("instrument", ["clean-guitar", "bass-clarinet", "upright-bass"])
def test_new_voices_reproduce_finite_sound_and_obey_articulation(instrument):
    normal = _voice(instrument)
    assert np.array_equal(normal, _voice(instrument))
    assert np.isfinite(normal).all()
    assert np.sqrt(np.mean(normal**2)) > 0.01
    muted = _voice(instrument, articulation="muted")
    assert len(muted) < len(normal)
    assert np.sum(muted**2) < np.sum(normal**2)


@pytest.mark.parametrize(
    ("instrument", "older_voice"),
    [
        ("clean-guitar", "fuzz-guitar"),
        ("bass-clarinet", "clarinet"),
        ("upright-bass", "electric-bass"),
    ],
)
def test_new_voices_have_distinct_spectra_from_existing_models(instrument, older_voice):
    spectra = [np.abs(np.fft.rfft(_voice(name))) for name in (instrument, older_voice)]
    normalized = [spectrum / np.linalg.norm(spectrum) for spectrum in spectra]
    assert np.linalg.norm(normalized[0] - normalized[1]) > 0.12


def test_plucked_voices_decay_while_the_reed_keeps_speaking():
    ratios = {}
    for instrument in ("clean-guitar", "upright-bass", "bass-clarinet"):
        voice = _voice(instrument)
        early = voice[round(0.08 * RATE) : round(0.18 * RATE)]
        late = voice[round(0.58 * RATE) : round(0.68 * RATE)]
        ratios[instrument] = np.sqrt(np.mean(late**2) / np.mean(early**2))
    assert ratios["clean-guitar"] < 0.3
    assert ratios["upright-bass"] < 0.3
    assert ratios["bass-clarinet"] > 0.7


def test_bass_clarinet_retains_delayed_vibrato():
    note = Note("Player", "bass-clarinet", 0, 0.8, midi=48)
    plain = synthesize(note, np.random.default_rng(3), 10)
    moving = synthesize(
        replace(note, vibrato_depth=0.2, vibrato_delay=0.3), np.random.default_rng(3), 10
    )
    assert np.array_equal(plain[: round(0.29 * RATE)], moving[: round(0.29 * RATE)])
    assert not np.allclose(plain[round(0.5 * RATE) :], moving[round(0.5 * RATE) :])


def test_latin_kit_has_distinct_conga_and_timbale_hits():
    conga = _voice("drums", midi=63)
    timbale = _voice("drums", midi=65)
    assert not np.allclose(conga, timbale)
    frequencies = np.fft.rfftfreq(len(conga), 1 / RATE)
    peaks = [frequencies[np.argmax(np.abs(np.fft.rfft(voice)))] for voice in (conga, timbale)]
    assert peaks[0] == pytest.approx(190, abs=3)
    assert peaks[1] == pytest.approx(290, abs=3)


def test_velvet_acacia_rig_fixes_the_commissioned_instrument_roster():
    path = Path(__file__).resolve().parents[1] / "bands/rigs/B-05-velvet-acacia.toml"
    rig = BandRig.load(path)
    assert rig.band == "B-05"
    assert rig.room_seconds == 0.38
    assert rig.room_seed == 5005
    assert {name: preset.instrument for name, preset in rig.members.items()} == {
        "Neri Coil": "clean-guitar",
        "Olin Reed": "bass-clarinet",
        "Tavi Root": "upright-bass",
        "Suri Halo": "theremin",
        "Bram Moss": "drums",
    }
    assert not rig.layers
    for name in rig.members:
        event = dict(member=name, time=0.1, duration=0.5, midi=48, velocity=0.6)
        with pytest.raises(ValueError, match="locked parameters: instrument"):
            rig.note(event | {"instrument": "piano"})
