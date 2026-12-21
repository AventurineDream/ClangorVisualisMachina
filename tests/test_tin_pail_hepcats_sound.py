"""Check the Tin Pail Hepcats voices: plucked strings, hand percussion and the rig."""

from pathlib import Path

import numpy as np
import pytest

from clangor_visualis_machina.studio.instruments import RATE, synthesize
from clangor_visualis_machina.studio.rig import BandRig
from clangor_visualis_machina.studio.score import Note

ROOT = Path(__file__).resolve().parents[1]


def _voice(instrument, midi=55, duration=0.8, **expression):
    note = Note("Player", instrument, 0, duration, midi=midi, **expression)
    return synthesize(note, np.random.default_rng(6006), 10)


def _rms(samples):
    return float(np.sqrt(np.mean(samples**2)))


@pytest.mark.parametrize("instrument", ["banjo", "acoustic-guitar"])
def test_plucked_voices_reproduce_finite_sound_and_obey_articulation(instrument):
    normal = _voice(instrument)
    assert np.array_equal(normal, _voice(instrument))
    assert np.isfinite(normal).all()
    assert _rms(normal) > 0.005
    muted = _voice(instrument, articulation="muted")
    assert len(muted) < len(normal)
    assert np.sum(muted**2) < np.sum(normal**2)


def test_banjo_rings_shorter_and_brighter_than_the_acoustic_guitar():
    ratios, centroids = {}, {}
    for instrument in ("banjo", "acoustic-guitar"):
        voice = _voice(instrument)
        early = voice[round(0.05 * RATE) : round(0.15 * RATE)]
        late = voice[round(0.55 * RATE) : round(0.65 * RATE)]
        ratios[instrument] = _rms(late) / _rms(early)
        spectrum = np.abs(np.fft.rfft(voice))
        frequencies = np.fft.rfftfreq(len(voice), 1 / RATE)
        centroids[instrument] = float(np.sum(frequencies * spectrum) / np.sum(spectrum))
    assert ratios["banjo"] < ratios["acoustic-guitar"]
    assert centroids["banjo"] > centroids["acoustic-guitar"]


@pytest.mark.parametrize("instrument", ["banjo", "acoustic-guitar"])
def test_new_strings_differ_from_the_existing_clean_guitar(instrument):
    spectra = [np.abs(np.fft.rfft(_voice(name))) for name in (instrument, "clean-guitar")]
    normalized = [spectrum / np.linalg.norm(spectrum) for spectrum in spectra]
    assert np.linalg.norm(normalized[0] - normalized[1]) > 0.12


@pytest.mark.parametrize(
    ("instrument", "strokes"),
    [("washboard", (69, 73, 74, 56)), ("cajon", (36, 37, 38)), ("brush-snare", (37, 38, 39, 40))],
)
def test_each_hand_stroke_is_audible_and_distinct(instrument, strokes):
    voices = [_voice(instrument, midi=stroke, duration=0.5) for stroke in strokes]
    assert all(np.isfinite(voice).all() and _rms(voice) > 0.002 for voice in voices)
    spectra = [np.abs(np.fft.rfft(voice)) for voice in voices]
    spectra = [spectrum / np.linalg.norm(spectrum) for spectrum in spectra]
    for index, left in enumerate(spectra):
        for right in spectra[index + 1 :]:
            assert np.linalg.norm(left - right) > 0.1


def test_hand_percussion_ignores_harmonic_transposition():
    note = Note("Player", "washboard", 0, 0.3, midi=69, articulation="harmonic")
    assert note.sounding_midi == 69


def test_brush_sweep_rises_and_falls_without_a_hit():
    sweep = _voice("brush-snare", midi=39, duration=2.0)
    window = RATE // 20
    blocks = sweep[: len(sweep) // window * window].reshape(-1, window)
    levels = np.sqrt(np.mean(blocks**2, axis=1))
    assert levels.argmax() > 3
    assert np.max(np.abs(np.diff(levels))) < 0.5 * levels.max()


def test_long_scrape_outlasts_a_thimble_tap():
    tap = _voice("washboard", midi=69, duration=0.6)
    scrape = _voice("washboard", midi=74, duration=0.6)
    tail = slice(round(0.3 * RATE), round(0.5 * RATE))
    assert _rms(scrape[tail]) > 5 * _rms(tap[tail])


def test_rig_routes_ossie_cranes_snare_voice_to_the_brush_snare():
    rig = BandRig.load(ROOT / "bands/rigs/B-06-tin-pail-hepcats.toml")
    box = rig.note({"member": "Ossie Crane", "time": 0, "duration": 0.3, "midi": 38})
    snare = rig.note(
        {"member": "Ossie Crane", "time": 0, "duration": 0.3, "midi": 38, "voice": "snare"}
    )
    assert (box.instrument, snare.instrument) == ("cajon", "brush-snare")
    bass = rig.note({"member": "Dorrie Mudd", "time": 0, "duration": 1, "midi": 40})
    assert bass.instrument == "upright-bass"
