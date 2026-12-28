"""Exercise a studio exchange through the public command."""

import json
import shutil
from pathlib import Path

import numpy as np
import pytest
from scipy.io import wavfile

from clangor_visualis_machina.cli import main
from clangor_visualis_machina.studio.instruments import RATE
from clangor_visualis_machina.studio.mix import _measure

RIG = Path(__file__).resolve().parents[1] / "bands/rigs/B-08-kite-socket.toml"
CALL = """title = "Exchange"
duration = 6
tempo = 120
seed = 51

[[notes]]
member = "Nico Rill"
time = 0
duration = 1.5
midi = 38
velocity = 0.5
"""
ANSWER = """[[phrases]]
member = "Lumi Vale"
beat = 4
pitches = [64, 65, 69, 62]
beats = [0.5, 0.5, 1, 2]
velocity = 0.48
"""
KIT = """[[drums]]
member = "Pip Orra"
at = [0, 2, 4, 6]
midi = 36
velocity = 0.65
"""


def jam(score, output, *args):
    return main(["jam", str(score), "--rig", str(RIG), "--output", str(output), *map(str, args)])


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="FFmpeg required")
def test_reply_returns_to_originator_and_can_be_forked(tmp_path):
    call, reply, kit = [tmp_path / name for name in ("call.toml", "reply.toml", "kit.toml")]
    for file, text in zip((call, reply, kit), (CALL, ANSWER, KIT), strict=True):
        file.write_text(text)
    duo, trio = tmp_path / "first", tmp_path / "return"
    assert jam(call, duo, "--reply", reply) == 0
    prior = duo / "jam.toml"
    assert (
        jam(prior, trio, "--reply", kit, "--challenge", prior, "--start", 0.5, "--seconds", 4) == 0
    )
    assert call.read_text() == CALL and reply.read_text() == ANSWER
    assert prior.read_bytes() == (trio / "challenge.toml").read_bytes()
    assert prior.read_text() in (trio / "jam.toml").read_text()
    report = json.loads((trio / "jam.json").read_text())
    assert report["takes"]["jam"]["members"] == ["Lumi Vale", "Nico Rill", "Pip Orra"]
    assert report["takes"]["challenge"]["members"] == ["Lumi Vale", "Nico Rill"]
    takes = []
    for name in ("jam", "challenge"):
        rate, pcm = wavfile.read(trio / f"{name}.wav")
        assert rate == RATE and pcm.shape == (4 * RATE, 2)
        measurement = _measure(
            pcm.astype("<i2").tobytes(), ["-f", "s16le", "-ar", str(rate), "-ac", "2"]
        )
        assert measurement.lufs == pytest.approx(report["target_lufs"], abs=0.15)
        takes.append(pcm)
    assert not np.array_equal(*takes)
    assert jam(call, duo) == 2
    assert prior.read_bytes() == (trio / "challenge.toml").read_bytes()


@pytest.mark.parametrize(
    "bad", ["tempo=80", "", ANSWER.replace("Lumi Vale", "Unlisted"), "[[notes]]\nmember = "]
)
def test_bad_reply_preserves_session(tmp_path, bad):
    score = tmp_path / "session.toml"
    reply = tmp_path / "answer.toml"
    score.write_text(CALL)
    reply.write_text(bad)
    output = tmp_path / "take"
    assert jam(score, output, "--reply", reply) == 2
    assert not output.exists() and score.read_text() == CALL


def test_multiple_replies_keep_the_original_clock_and_order(tmp_path):
    from clangor_visualis_machina.studio.jam import overlay

    paths = [tmp_path / name for name in ("call", "answer", "kit")]
    for path, text in zip(paths, (CALL, ANSWER, KIT), strict=True):
        path.write_text(text)
    assert overlay(paths[0], paths[1:]) == "\n\n".join((CALL, ANSWER, KIT))
    paths[1].write_text('phrases = [{member="Lumi Vale"}]')
    with pytest.raises(ValueError, match="explicit"):
        overlay(paths[0], paths[1:])
