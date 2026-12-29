"""Studio contracts for the shared, full-keyboard Vesper grand."""

import shutil
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from clangor_visualis_machina.studio import grand
from clangor_visualis_machina.studio.audition import passage
from clangor_visualis_machina.studio.instruments import RATE
from clangor_visualis_machina.studio.mix import mix
from clangor_visualis_machina.studio.render import score_payload
from clangor_visualis_machina.studio.rig import BandRig
from clangor_visualis_machina.studio.score import Note, PerformanceScore
from clangor_visualis_machina.studio.takes import VoiceCache
from clangor_visualis_machina.studio.wavetable import edit_synth, parse_synth

KEY = Note("Keys", "grand-piano", 0, 0.09, 60, 0.7)
SCORE = PerformanceScore("Foot", 0.65, (KEY,), room_seconds=0)
DEMOS = Path(__file__).resolve().parents[1] / "tools/grand/performance"


@pytest.mark.parametrize("midi", [20, 58.5, 109])
def test_whole_keyboard_only(midi):
    with pytest.raises(ValueError, match="21 to 108"):
        replace(KEY, midi=midi)


@pytest.mark.parametrize(
    "settings",
    [
        {"pedal": True},
        {"glide_from": 59},
        {"articulation": "harmonic"},
        {"synth": {"seed": True}},
        {"synth": {"hardness": np.nan}},
        {"synth": {"bridge": 1.01}},
        {"synth": {"spread": -1}},
        {"synth": {"cutoff": 1}},
    ],
)
def test_unsupported_performance_fails_before_render(settings):
    with pytest.raises(ValueError, match="grand-piano"):
        replace(KEY, **settings)


@pytest.mark.parametrize(
    "points",
    [
        [[0, 0], [0.000001, 1]],
        [[0.3, 0.4], [0.2, 0.6]],
        [[0, True]],
        [[0, 1.1]],
        [[0.66, 0]],
        [1],
        None,
    ],
)
def test_pedal_coordinates(points):
    with pytest.raises(ValueError, match=r"pedals.Keys"):
        replace(SCORE, pedals={"Keys": points})


def test_shared_piano_validation():
    with pytest.raises(ValueError, match="simultaneous"):
        replace(SCORE, notes=(KEY, replace(KEY, time=0.000001)))
    with pytest.raises(ValueError, match="keep one"):
        replace(SCORE, notes=(KEY, replace(KEY, time=0.1, synth={"gain": 1.6})))
    with pytest.raises(ValueError, match="members"):
        replace(SCORE, pedals={"Other": [[0, 1]]})


def test_phrases_and_stage_events():
    solo = PerformanceScore.load(DEMOS / "01.toml")
    payload = score_payload(solo)
    assert payload["pedals"] == solo.pedals
    assert "pedals" not in score_payload(SCORE)
    keys = payload["events"]["Keys"]
    assert len(keys) == 27
    assert {21, 108} <= {row[2] for row in keys}
    assert sum(row[0] == 5.25 for row in keys) == 10
    band = PerformanceScore.load(DEMOS / "02.toml")
    assert {n.member for n in band.notes} == {"Keys", "Kit", "Bass"}


def test_rig_and_audition_patch(tmp_path):
    path = tmp_path / "rig.toml"
    path.write_text("""version=1
band="Trio"
room_seconds=0.35
room_seed=4
[[members]]
name="Keys"
instrument="grand-piano"
velocity=[0.1,1]
controls=["articulation"]
synth={hardness=0.82}
""")
    rig = BandRig.load(path)
    note = rig.note(dict(member="Keys", time=0, duration=0.2, midi=108))
    edits = parse_synth(["seed=8", "spread=1.3"], partial=True)
    assert edit_synth(note.synth, edits, note.instrument) == dict(hardness=0.82, seed=8, spread=1.3)


def test_mid_tail_keeps_earlier_strikes_and_interpolates_cut():
    score = replace(SCORE, duration=10, pedals={"Keys": [[0, 1], [10, 0]]})
    clip, a, b = passage(score, 4, 1)
    assert clip.notes == (KEY,) and (a, b) == (4 * RATE, 5 * RATE)
    assert clip.pedals["Keys"][-1] == pytest.approx([5.1, 0.49])
    assert score.pedals["Keys"][-1] == [10, 0]


def test_one_board_per_member_and_reuse_between_views(monkeypatch):
    calls = []

    def record(params, events, pedal):
        calls.append((params, events, pedal))
        return np.zeros((len(pedal), 2)), None

    monkeypatch.setattr(grand, "perform", record)
    repeated = replace(KEY, time=0.045, microtiming=-0.005, articulation="staccato")
    other = replace(KEY, member="Guest", midi=108)
    score = replace(SCORE, notes=(repeated, KEY, other), pedals={"Keys": [[0, 0.5]]})
    cache = VoiceCache()
    mix(score, cache=cache)
    mix(score, solo="Keys", cache=cache)
    assert len(calls) == 2 and cache.hits == 1
    assert list(calls[0][0]["keys"]) == list(range(21, 109))
    assert calls[0][1] == [(0, 39, 4320, 0.7), (1920, 39, 4166, 0.7)]
    assert np.all(calls[0][2] == 0.5) and np.all(calls[1][2] == 0)
    mix(replace(score, pedals={}), solo="Keys", cache=cache)
    assert len(calls) == 3


@pytest.mark.skipif(shutil.which("c++") is None, reason="requires C++17")
def test_shared_dampers_and_reproducible_stereo():
    dry = mix(SCORE)[0]
    half = mix(replace(SCORE, pedals={"Keys": [[0, 0.5]]}))[0]
    held = replace(SCORE, pedals={"Keys": [[0, 1]]})
    wet = mix(held)[0]
    assert wet.shape == (round(RATE * SCORE.duration), 2)
    assert np.isfinite(wet).all() and not np.allclose(wet[:, 0], wet[:, 1])
    assert np.array_equal(wet, mix(held)[0])

    def tail(x):
        return np.linalg.norm(x[round(RATE * 0.4) :])

    assert tail(dry) < tail(half) < tail(wet)
