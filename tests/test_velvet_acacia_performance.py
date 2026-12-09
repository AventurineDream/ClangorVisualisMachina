"""Exercise the delivered band's entrances, phrase rests and borrowed harmony."""

import re
import subprocess
import sys
from pathlib import Path

import pytest

from clangor_visualis_machina.studio.rig import BandRig
from clangor_visualis_machina.studio.score import PerformanceScore

ROOT = Path(__file__).resolve().parents[1]
ALBUM = ROOT / "albums/B-05-velvet-acacia/A-01-every-path-leans-closer"
NAMES = {"Bram Moss", "Tavi Root", "Neri Coil", "Olin Reed", "Suri Halo"}


@pytest.fixture(scope="module")
def performances():
    rig = BandRig.load(ROOT / "bands/rigs/B-05-velvet-acacia.toml")
    return [
        PerformanceScore.load(path, rig) for path in sorted((ALBUM / "performance").glob("*.toml"))
    ]


def test_delivered_scores_have_the_lp_durations_and_exact_roster(performances):
    assert [score.duration for score in performances] == [284, 292, 310, 300, 318, 324]
    assert sum(score.duration for score in performances) == 1828
    assert [score.tempo for score in performances] == [96, 100, 88, 104, 92, 96]
    assert all(score.beats_per_bar == 4 for score in performances)
    assert all({note.member for note in score.notes} == NAMES for score in performances)
    assert all(
        note.onset + note.duration <= score.duration
        for score in performances
        for note in score.notes
    )


def test_openings_use_the_selected_entrances(performances):
    # Pairs give the first entrance in pulse units; rig offsets stay below 40 ms.
    expected = [
        {"Bram Moss": 0, "Tavi Root": 8, "Neri Coil": 16.5},
        {"Olin Reed": 0, "Tavi Root": 8, "Bram Moss": 16, "Neri Coil": 16.5},
        {"Tavi Root": 0, "Suri Halo": 6, "Bram Moss": 16, "Neri Coil": 16.5},
        {"Neri Coil": 0.5, "Bram Moss": 5.5, "Tavi Root": 16},
        {"Suri Halo": 0, "Neri Coil": 0.5, "Tavi Root": 8, "Bram Moss": 16},
        {"Bram Moss": 1.035, "Tavi Root": 4, "Neri Coil": 16.5},
    ]
    for score, entrances in zip(performances, expected, strict=True):
        for member, pulse in entrances.items():
            actual = min(note.onset for note in score.notes if note.member == member)
            assert actual == pytest.approx(pulse * 60 / score.tempo, abs=0.04)


def test_selected_guitar_leaves_every_fourth_feature_bar_empty(performances):
    for score in performances:
        feature_start = 56 * 4 * 60 / score.tempo
        bar_seconds = 4 * 60 / score.tempo
        feature_end = feature_start + 32 * bar_seconds
        for note in score.notes:
            if note.member == "Neri Coil" and feature_start <= note.onset < feature_end:
                bar = int((note.onset - feature_start) / bar_seconds)
                assert bar % 4 != 3


def test_head_transfers_from_guitar_to_low_clarinet_without_pitch_changes(performances):
    for score in performances:
        pulse = 60 / score.tempo
        guitar = [
            note for note in score.notes if note.member == "Neri Coil" and note.voice == "head"
        ]
        reed = [
            note
            for note in score.notes
            if note.member == "Olin Reed"
            and note.voice == "head"
            and 64 * pulse <= note.onset < 96 * pulse
        ]
        assert len(guitar) >= 16
        assert len(reed) == len(guitar)
        assert [note.midi - 12 for note in guitar] == [note.midi for note in reed]
        assert [note.onset + 32 * pulse for note in guitar] == pytest.approx(
            [note.onset for note in reed], abs=0.015
        )


def test_rooted_orbit_uses_four_dotted_pulses_and_two_solo_windows(performances):
    score = performances[2]
    pulse = 60 / 88
    first_bar = [
        note for note in score.notes if note.member == "Tavi Root" and note.onset < 4 * pulse - 0.03
    ]
    assert len(first_bar) == 4
    assert [note.onset for note in first_bar] == pytest.approx(
        [i * pulse for i in range(4)], abs=0.02
    )
    feature_bass = [
        note for note in score.notes if note.member == "Tavi Root" and note.voice == "feature"
    ]
    feature_halo = [
        note for note in score.notes if note.member == "Suri Halo" and note.voice == "feature"
    ]
    assert len(feature_bass) == 32
    assert len(feature_halo) == 4
    assert max(note.onset for note in feature_bass) < (56 + 16) * 4 * pulse
    assert min(note.onset for note in feature_halo) > (56 + 16) * 4 * pulse


def test_bass_pickup_targets_the_next_section_instead_of_wrapping(performances):
    score = performances[0]
    pulse = 60 / score.tempo
    # Last A1 bar leads to Gbmaj9, so the pickup descends Db, B, Ab into Gb.
    pickup = [
        note
        for note in score.notes
        if note.member == "Tavi Root"
        and (23 * 4 + 2.7) * pulse < note.onset < 24 * 4 * pulse - 0.04
    ]
    assert [note.midi for note in pickup] == [49, 47, 44]


def test_borrowed_minor_chord_is_audible_in_the_final_bridge(performances):
    score = performances[-1]
    pulse = 60 / score.tempo
    # B1 bar two is Ebm9; its upper comp fragment must retain Gb, not G.
    notes = [
        note
        for note in score.notes
        if note.member == "Neri Coil" and 25 * 4 * pulse <= note.onset < 26 * 4 * pulse
    ]
    assert 6 in {note.midi % 12 for note in notes}
    assert 7 not in {note.midi % 12 for note in notes}


def test_scores_are_exact_outputs_of_the_committed_arranger():
    result = subprocess.run(
        [sys.executable, str(ROOT / "tools/score_velvet_acacia.py"), "--check"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert len(re.findall(r"events, \d+s", result.stdout)) == 6
