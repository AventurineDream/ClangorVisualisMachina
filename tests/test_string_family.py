"""Player-facing checks for the opt-in physical string family and its listening tools."""

import json
from collections import Counter
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest
from scipy.io import wavfile

from clangor_visualis_machina.studio.strings import acoustic, bowed, electric, pickups
from clangor_visualis_machina.studio.strings.performance import load_take, preset

HERE = Path(__file__).resolve().parents[1] / "tools/strings"
RATE = 16000


def _read(tmp_path, source):
    file = tmp_path / "score.toml"
    file.write_text(source)
    return load_take(file)


def _note(tmp_path, name="om", fields="", note="midi=52"):
    return _read(
        tmp_path, f'preset="{name}"\nduration=0.65\n{fields}\n[[notes]]\nduration=0.36\n{note}'
    )


def _rms(x):
    return np.sqrt(np.mean(x**2))


def test_one_line_start_and_saved_players(tmp_path):
    assert _read(tmp_path, "notes=[{midi=52}]").setup == preset("om").setup
    wood = load_take(HERE / "hinge.toml", "Wood", rig=HERE / "players.toml")
    wire = load_take(HERE / "hinge.toml", "Wire", rig=HERE / "players.toml")
    assert wood.contact.pick == "nail" and not wood.pickups
    assert len(wire.pickups) == 2
    assert wire.score.notes[-1].voice == "E2"
    assert wire.score.notes[-1].time - wire.score.notes[-6].time == pytest.approx(0.058)
    assert wood.setup != wire.setup
    assert _rms(wire.render(RATE) - wood.render(RATE)) > 0.001


def test_reachable_voicing_and_retune(tmp_path):
    take = _note(tmp_path, fields="capo=2\n[strings.E2]\ntuning_midi=38", note='voice="E2"\nfret=2')
    assert take.score.notes[0].midi == 42
    assert take.setup.strings[0].tuning_midi == 40
    assert take.setup.strings[0].scale_mm < 645
    with pytest.raises(ValueError, match="out of reach"):
        _note(tmp_path, note='voice="E4"\nfret=0\nbend=[[0,0],[1,-2]]').render(RATE)
    with pytest.raises(ValueError, match="overlapping"):
        _read(tmp_path, 'notes=[{voice="G3",fret=0},{time=0.1,voice="G3",fret=2}]').render(RATE)
    with pytest.raises(ValueError, match="increase strictly"):
        _note(tmp_path, note="midi=52\nposition=[[0.5,0.1],[0.5,0.2]]")


def test_acoustic_volume_and_independent_edits(tmp_path):
    assert len(acoustic.PRESETS) == 18
    assert preset("concert") == preset("0")
    base = acoustic.PRESETS["om"]
    assert (
        replace(base, depth_mm=120).instrument().body.modes[0].hz
        < base.instrument().body.modes[0].hz
    )
    assert replace(base, cutaway=True).air_l < base.air_l
    assert preset("travel").body.modes[0].hz > preset("jumbo").body.modes[0].hz
    dry = _note(tmp_path).render(RATE)
    for edit in (
        '[build]\nsides="cypress"',
        "[build.top]\ngpa=8",
        '[contact]\npick="finger"',
        "[strings.D3]\ngauge_mm=0.75",
        "[build]\ndepth_mm=115",
    ):
        changed = _note(tmp_path, fields=edit).render(RATE)
        assert _rms(dry - changed) > 0.001 * _rms(dry)
    assert _rms(_note(tmp_path, note="midi=52\nvelocity=0.12").render(RATE)) < _rms(dry) / 4
    for name in acoustic.PRESETS:
        assert len(preset(name).setup.strings) == 6


@pytest.mark.parametrize(
    ("name", "tuning"),
    [("viola", [48, 55, 62, 69]), ("cello", [36, 43, 50, 57]), ("double-bass", [28, 33, 38, 43])],
)
def test_bow_sounding_pitch_and_repeatability(tmp_path, name, tuning):
    assert [s.tuning_midi for s in bowed.PRESETS[name].strings] == tuning
    take = _note(tmp_path, name, note=f"midi={tuning[2]}")
    audio = take.render(32000)
    assert np.array_equal(audio, take.render(32000))
    assert np.isfinite(audio).all() and _rms(audio[7200:10500]) > 0.001
    spectrum = abs(np.fft.rfft(audio[5000:] * np.hanning(len(audio) - 5000), 32000))
    target = round(440 * 2 ** ((tuning[2] - 69) / 12))
    assert max(spectrum[target - 3 : target + 4]) > max(spectrum) * 0.07
    assert _rms(audio[-1500:]) < _rms(audio[8000:10000])


def test_connected_pitch_keeps_energy_and_release(tmp_path):
    take = _read(
        tmp_path,
        'preset="telecaster"\nduration=1\n'
        'notes=[{voice="D3",fret=2,duration=0.25},'
        '{voice="D3",fret=4,technique="slide",glide_from=52,duration=0.4}]',
    )
    audio = take.render(RATE)
    assert _rms(audio[4000:4400]) > 0.4 * _rms(audio[3500:3900])
    assert abs(audio[4000] - audio[3999]) < 0.5 * max(abs(audio))
    assert _rms(audio[-1000:]) > 0
    assert (
        _rms(_note(tmp_path, note='midi=52\ntechnique="palm-mute"').render(RATE)[-1000:]) < 0.0001
    )


def test_bow_controls_and_double_stop(tmp_path):
    source = 'preset="cello"\nduration=0.65\n[[notes]]\nfrets=[-1,0,0,-1]\nduration=0.52\n'
    full = _read(tmp_path, source).render(32000)
    for curve in (
        "speed_m_s=[[0,0.2],[1,-0.2]]",
        "position=[[0,0.09],[1,0.31]]",
        "force_n=[[0,0.18],[1,0.6]]",
        "hair=[[0,0.1],[1,0.8]]",
        "rosin=[[0,1]]",
    ):
        edited = _read(tmp_path, source + curve).render(32000)
        assert _rms(edited - full) > 0.01 * _rms(full)
    assert not np.any(_read(tmp_path, source + "force_n=[[0,0]]").render(RATE))


def test_di_independence_and_lap_steel():
    assert len(electric.PRESETS) == 9
    assert len({p.instrument().body for p in electric.PRESETS.values()}) == 9
    assert all(p.pickup in pickups.PRESETS for p in electric.PRESETS.values())
    take = load_take(HERE / "tide.toml")
    assert [s.tuning_midi for s in take.setup.strings] == [48, 52, 55, 57, 60, 64]
    audio = take.render(RATE)
    assert _rms(audio[2 * RATE : 3 * RATE]) > 0.01 * _rms(audio[RATE : RATE + 2000])
    other = replace(take, body=preset("es-150").body).render(RATE)
    assert _rms(audio - other) > 0.001 * _rms(audio)


def test_pickup_cancellation_loading_and_nodes(tmp_path):
    assert Counter(p.kind for p in pickups.PRESETS.values()) == {
        "humbucker": 4,
        "single": 4,
        "strip": 1,
        "saddles": 1,
        "contact": 1,
    }
    p = replace(pickups.PRESETS["strat"], position_mm=162)
    weights = p.weights(np.arange(1, 9), 648)
    assert abs(weights[3]) < 1e-10 and abs(weights[1]) > 0.9
    take = _note(tmp_path, "telecaster", fields='pickups="strat"')
    raw = take.render(RATE)
    assert np.array_equal(raw, take.render(RATE))
    assert max(abs(replace(take, pickups=(p, replace(p, phase=-1))).render(RATE))) < 1e-10
    heavy = replace(take, pickups=(replace(take.pickups[0], load_kohm=12, cable_pf=4700),))
    assert _rms(np.diff(heavy.render(RATE))) < _rms(np.diff(raw))
    with pytest.raises(ValueError, match="nonmagnetic"):
        _note(tmp_path, "classical", fields='pickups="strat"').render(RATE)
    with pytest.raises(ValueError, match="load_kohm"):
        replace(p, load_kohm=0)
    for sensor in pickups.PRESETS.values():
        extreme = replace(sensor, load_kohm=3000, preamp_mohm=50, height_mm=0.5, noise=1)
        out = replace(take, pickups=(extreme,)).render(RATE)
        assert np.isfinite(out).all() and _rms(out) > 0


def test_blind_pack_matches_preserves_and_separates_key(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(HERE))
    import listening

    source = tmp_path / "pair"
    source.mkdir()
    tone = np.sin(2 * np.pi * 220 * np.arange(RATE) / RATE)
    for i, gain in enumerate((0.05, 0.7)):
        wavfile.write(source / f"{i}.wav", RATE, gain * tone)
    out = tmp_path / "comparison"
    listening.main(["pack", str(source), str(out), "--seed", "1"])
    assert not (out / "blind/key.json").exists()
    assert json.loads((out / "private/key.json").read_text())["seed"] == 1
    levels = [
        listening.integrated_lufs(wavfile.read(p)[1], RATE) for p in (out / "blind").glob("*.wav")
    ]
    assert len(levels) == 2 and abs(levels[0] - levels[1]) < 0.03
    assert listening._report(out, [])["unknown_preferences"] == 1
    assert np.array_equal(wavfile.read(source / "0.wav")[1], 0.05 * tone)
