"""Check the delivered Trotline Purridise scores against their track documents."""

import re
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from clangor_visualis_machina.studio.rig import BandRig
from clangor_visualis_machina.studio.score import PerformanceScore

ROOT = Path(__file__).resolve().parents[1]
ALBUM = ROOT / "albums/B-06-tin-pail-hepcats/A-01-trotline-purridise"
PLAYING = {
    "piano",
    "banjo",
    "acoustic guitar",
    "washboard",
    "cajon",
    "snare drum",
    "double bass",
}


def _cards():
    cards = []
    for path in sorted((ALBUM / "tracks").glob("*.md")):
        text = path.read_text(encoding="utf-8")
        cards.append(tomllib.loads(re.search(r"```toml\n(.*?)\n```", text, re.S)[1]))
    return cards


@pytest.fixture(scope="module")
def performances():
    rig = BandRig.load(ROOT / "bands/rigs/B-06-tin-pail-hepcats.toml")
    return [
        PerformanceScore.load(path, rig) for path in sorted((ALBUM / "performance").glob("*.toml"))
    ]


def test_scores_match_the_cards_lengths_scenes_and_2lp_total(performances):
    cards = _cards()
    assert len(performances) == len(cards) == 12
    for score, card in zip(performances, cards, strict=True):
        minutes, seconds = map(int, card["track"]["length"].split(":"))
        assert score.duration == 60 * minutes + seconds
        assert score.scene == card["track"]["slug"]
        assert score.title == card["track"]["title"]
    assert sum(score.duration for score in performances) == 2929


def test_every_credited_player_and_only_they_are_heard(performances):
    for score, card in zip(performances, _cards(), strict=True):
        credited = {item["member"] for item in card["credits"] if item["part"] in PLAYING}
        assert {note.member for note in score.notes} == credited
        assert all(note.onset + note.duration <= score.duration for note in score.notes)


def test_snare_drum_tracks_use_the_brushes_and_cajon_tracks_the_box(performances):
    for score, card in zip(performances, _cards(), strict=True):
        parts = {item["part"] for item in card["credits"] if item["member"] == "Ossie Crane"}
        kinds = {note.instrument for note in score.notes if note.member == "Ossie Crane"}
        expected = {"cajon"} if "cajon" in parts else set()
        expected |= {"brush-snare"} if "snare drum" in parts else set()
        assert kinds == expected


def test_openings_follow_the_written_entrances(performances):
    # Track 1 opens on banjo alone; track 6 on bass alone; track 12 on guitar and piano.
    def first(score, member):
        return min(note.onset for note in score.notes if note.member == member)

    one, six, twelve = performances[0], performances[5], performances[11]
    bar = 2.0
    assert first(one, "Rook Halliday") < 0.05
    assert first(one, "Marlo Fennick") == pytest.approx(2 * bar, abs=0.05)
    assert first(one, "Ossie Crane") >= 4 * bar - 0.05
    assert first(six, "Dorrie Mudd") < 0.05
    assert first(six, "Tansy Burl") > 4.0
    # Lantern Low is 6/8 at 3/8=48: a 2.5-second bar, so the bass waits ten seconds.
    assert first(twelve, "Dorrie Mudd") > 4 * 2.5 - 0.05


def test_washboard_feature_plays_with_only_bass_and_guitar(performances):
    score = performances[10]
    beat = 60 / score.tempo
    # Sardines: Intro 4, A1-A2 8 each, B1 8, A3 8 bars of 4/4 precede the feature.
    start, end = 36 * 4 * beat, 52 * 4 * beat
    heard = {note.member for note in score.notes if start + 0.1 <= note.onset < end - 0.1}
    assert heard == {"Tansy Burl", "Dorrie Mudd", "Marlo Fennick"}


def test_checked_in_scores_are_what_the_arranger_writes():
    result = subprocess.run(
        [sys.executable, str(ROOT / "tools/score_tin_pail_hepcats.py"), "--check"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
