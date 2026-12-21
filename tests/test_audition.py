"""Check Studio kit expression, legacy playback and optional auditions."""

import json
import shutil
from dataclasses import replace

import numpy as np
import pytest
from scipy.io import wavfile

from clangor_visualis_machina.cli import main
from clangor_visualis_machina.studio.audition import demo, passage
from clangor_visualis_machina.studio.instruments import RATE, _percussion, synthesize
from clangor_visualis_machina.studio.mix import _measure, mix
from clangor_visualis_machina.studio.rig import BandRig
from clangor_visualis_machina.studio.score import Note, PerformanceScore


def play(note):
    return synthesize(note, np.random.default_rng(31), 10)


@pytest.mark.parametrize(
    "midi", [35, 36, 37, 38, 40, 41, 43, 45, 47, 48, 50, 42, 44, 46, 49, 51, 53, 57, 59]
)
def test_kit_voices_are_distinct_and_repeatable(midi):
    hit = Note("Player", "drums", 0, 0.18, midi)
    felt = replace(hit, kit="felt")
    chrome = replace(hit, kit="chrome")
    assert np.array_equal(play(felt), play(felt))
    assert not np.allclose(play(felt), play(chrome))
    assert not np.allclose(play(hit), play(felt))
    assert np.isfinite(play(chrome)).all()


def test_default_kit_keeps_original_voice_and_rng():
    note = Note("Kit", "drums", 0, 0.2, 38)
    audio = play(note)
    t = np.arange(len(audio)) / RATE
    noise = np.random.default_rng(31).standard_normal(len(t))
    envelope = np.minimum(t / 0.003, 1) * np.clip((note.gate + 0.08 - t) / 0.08, 0, 1) ** 2
    expected = 0.32 * note.velocity**1.25 * envelope * _percussion(note, t, noise)
    np.testing.assert_allclose(audio, expected)
    score = demo()
    changed = replace(
        score,
        notes=tuple(
            replace(n, kit="chrome") if n.instrument == "drums" else n for n in score.notes
        ),
    )
    assert np.array_equal(mix(score, solo="Keys")[0], mix(changed, solo="Keys")[0])
    conga = replace(note, midi=63)
    assert np.array_equal(play(conga), play(replace(conga, kit="chrome")))


def test_damping_bite_and_wire_brightness_change_a_stroke():
    note = Note("Player", "drums", 0, 0.4, 38, kit="felt")
    tail = slice(RATE // 10, None)
    assert np.linalg.norm(play(replace(note, pressure=1))[tail]) < np.linalg.norm(play(note)[tail])
    assert not np.allclose(play(replace(note, bite=1)), play(note))
    assert not np.allclose(play(replace(note, brightness=0)), play(note))
    with pytest.raises(ValueError, match="kit"):
        replace(note, instrument="piano")
    with pytest.raises(ValueError, match="kit"):
        replace(note, kit="unknown")


def test_hat_choke_is_local_to_one_player():
    opened = Note("One", "drums", 0, 0.7, 46, kit="chrome")
    foot = Note("One", "drums", 0.15, 0.04, 44, kit="chrome")

    def tail(pedal):
        score = PerformanceScore("Test", 1, (opened, pedal), room_seconds=0)
        return np.linalg.norm(mix(score)[0][RATE // 3 :])

    assert tail(foot) < 0.01 * tail(replace(foot, member="Two"))
    assert tail(replace(foot, midi=42)) < 0.01 * tail(replace(foot, midi=36))


def test_rig_selects_a_kit_and_preserves_locked_controls(tmp_path):
    path = tmp_path / "band.toml"
    path.write_text("""version = 1
band = "B-07"
room_seconds = 0.25
room_seed = 21
[[members]]
name = "Kit"
instrument = "drums"
kit = "felt"
velocity = [0.15, 1]
controls = ["bite"]
""")
    rig = BandRig.load(path)
    event = dict(member="Kit", time=0, duration=0.2, midi=38, bite=0.8)
    assert rig.note(event).kit == "felt"
    with pytest.raises(ValueError, match="locked"):
        rig.note(dict(event, kit="chrome"))


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="needs ffmpeg")
def test_command_matches_wav_loudness_and_protects_existing_files(tmp_path):
    folder = tmp_path / "hear"
    args = ["audition", "--output", str(folder), "--seconds", "2"]
    assert main(args) == 0
    report = json.loads((folder / "audition.json").read_text())
    assert len(report) == 6
    for row in report:
        file = folder / row["file"]
        rate, pcm = wavfile.read(file)
        assert rate == RATE and pcm.shape == (RATE * 2, 2)
        measured = _measure(file.read_bytes(), ["-f", "wav"])
        assert abs(measured.lufs - row["target_lufs"]) < 0.15
        assert measured.true_peak <= -1.8
    assert main(args) == 2
    assert (
        main(["audition", "--member", "Keys", "--kit", "felt", "--output", str(tmp_path / "bad")])
        == 2
    )
    assert not (tmp_path / "bad").exists()


def test_window_limits_and_late_notes():
    score = demo()
    for start, length in [(-1, 1), (0, 31), (float("nan"), 2), (7.6, 2)]:
        with pytest.raises(ValueError):
            passage(score, start, length)
    clip, first, last = passage(score, 6.5, 5)
    assert last - first == round(1.5 * RATE)
    assert clip.duration < 3
    assert score.duration == 8
