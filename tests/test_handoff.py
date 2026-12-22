"""A change of player is a score cue even when the incoming part rests."""

import json
import shutil

import numpy as np
import pytest
from scipy.io import wavfile

from clangor_visualis_machina.cli import main
from clangor_visualis_machina.studio.arrangement import Clock
from clangor_visualis_machina.studio.handoff import cues
from clangor_visualis_machina.studio.instruments import RATE
from clangor_visualis_machina.studio.score import Note, PerformanceScore


def rehearsal():
    return PerformanceScore(
        "Transfer",
        9,
        (
            Note("A", "tine-keys", 1, 4),
            Note("B", "tine-keys", 4.5, 1),
            Note("C", "electric-bass", 3, 2, 43),
        ),
        beats_per_bar=3,
    )


def test_meter_held_gates_and_pickups():
    report = cues(rehearsal(), Clock(120, []), 4, "A", "B")
    assert [b["bar"] for b in report["bars"]] == [2, 3, 4, 5]
    assert [b["index"] for b in report["bars"]] == [1, 2, 3, 4]
    assert report["last_gate_end_s"] == 5
    assert report["change_s"] == report["first_attack_s"] == 4.5
    before, after = report["bars"][1:3]
    assert before["parts"]["B"]["rest"]
    assert after["parts"]["A"]["held_midi"] == [60]
    assert not after["parts"]["A"]["rest"]
    assert after["parts"]["B"]["attacks"] == [dict(at_s=4.5, gate_end_s=5.5, midi=60)]


def test_edges_do_not_invent_bars_or_attacks():
    report = cues(rehearsal(), Clock(120, []), 1, "B", "A")
    assert report["start_s"] == 0 and len(report["bars"]) == 2
    assert report["last_gate_end_s"] is None
    report = cues(rehearsal(), Clock(120, []), 6, "A", "B")
    assert report["end_s"] == 9 and len(report["bars"]) == 3
    assert report["first_attack_s"] is None
    for invalid in [0, 7]:
        with pytest.raises(ValueError, match="bar"):
            cues(rehearsal(), Clock(120, []), invalid, "A", "B")
    with pytest.raises(ValueError, match="distinct"):
        cues(rehearsal(), Clock(120, []), 2, "A", "A")


def request(tmp_path, curve=False):
    path = tmp_path / "song.toml"
    path.write_text(
        'title = "Phrase"\nduration = 10\ntempo = 120\n'
        + ("tempo_curve = [[8, 90]]\n" if curve else "")
        + """[[notes]]
member="A"
instrument="tine-keys"
time=2
duration=1
[[notes]]
member="B"
instrument="tine-keys"
time=4
duration=1
[[notes]]
member="C"
instrument="electric-bass"
time=3
duration=2
midi=43
"""
    )
    return [
        "handoff",
        str(path),
        "--output",
        str(tmp_path / "clip"),
        "--from",
        "A",
        "--to",
        "B",
        "--bar",
        "3",
    ]


def test_clock_reuse_cues_only_and_non_overwrite(tmp_path, capsys):
    args = [*request(tmp_path, True), "--cues-only"]
    assert main(args) == 0
    clip = tmp_path / "clip"
    report = json.loads((clip / "handoff.json").read_text())
    assert not list(clip.glob("*.wav"))
    assert report["change_s"] == pytest.approx(Clock(120, [[8, 90]]).at(8), abs=1 / RATE)
    assert main(args) == 2
    assert "already exists" in capsys.readouterr().err
    assert main([*args, "--to", "Unknown", "--output", str(tmp_path / "oops")]) == 2
    assert not (tmp_path / "oops").exists()


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="audio matching needs FFmpeg")
def test_cli_exports_aligned_pair_and_mix(tmp_path):
    assert main([*request(tmp_path), "--pair"]) == 0
    d = tmp_path / "clip"
    report = json.loads((d / "handoff.json").read_text())
    a, b = [wavfile.read(d / f"{view}.wav") for view in ("pair", "mix")]
    assert a[0] == b[0] == RATE
    assert a[1].shape == b[1].shape == (8 * RATE, 2)
    assert np.any(a[1]) and not np.array_equal(a[1], b[1])
    assert report["files"]["mix.wav"]["target_lufs"] == report["files"]["pair.wav"]["target_lufs"]


def test_silent_response_survives(tmp_path):
    args = request(tmp_path)
    path = tmp_path / "song.toml"
    path.write_text(path.read_text().replace("duration = 10", "duration = 30"))
    assert main([*args, "--bar", "12", "--pair"]) == 0
    for view in ("pair", "mix"):
        assert not np.any(wavfile.read(tmp_path / f"clip/{view}.wav")[1])
