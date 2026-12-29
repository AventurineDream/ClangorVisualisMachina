"""Exercise private drafting, asynchronous exchanges and voluntary memory."""

import io
import json
import shutil
import sys
from pathlib import Path

import pytest

from clangor_visualis_machina.cli import main


@pytest.fixture
def room(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    monkeypatch.setenv("CVM_SCHOOL", "school")
    monkeypatch.setenv("CVM_SESSION", "first")
    monkeypatch.setenv("CVM_ARTIST", "Maker")

    def invoke(*args, error=False):
        status = main(["room", *map(str, args)])
        output = capsys.readouterr()
        assert status == (2 if error else 0), output.err
        if error:
            return output.err
        return output.out if args[0] == "jam" else json.loads(output.out)

    return invoke


def test_visual_offer_and_private_fork(room, tmp_path):
    first = Path(room("enter", "--support", "step")["private"])
    (first / "private.md").write_text("withheld")
    sketch = first / "study.svg"
    sketch.write_text("<svg/>")
    item = room("share", "Can the floor move first?", sketch, "--cue", "1.5", "--tempo", "120")
    assert item["beat"] == 3
    sketch.write_text("later version")
    assert room("invite", "Player", "Want to score this?")["recipient"] == "Player"
    assert room("enter", "--as", "Player")["support"] == "open"
    assert "withheld" not in str(room("history", "--as", "Player"))
    seen = room("listen", item["id"], "--as", "Player")
    read = Path(seen["private"]) / sketch.name
    assert read.read_text() == "<svg/>" and read.stat().st_mode & 0o222 == 0
    branch = Path(room("fork", item["id"], "--as", "Player")["private"])
    (branch / sketch.name).write_text("counterpoint")
    assert len(room("history")) == 2
    response = room("respond", item["id"], "Try this", branch / sketch.name, "--as", "Player")
    assert response["parent"] == item["id"] and response["artist"] == "Player"
    again = Path(room("listen", item["id"])["private"])
    assert (again / sketch.name).read_text() == "<svg/>"
    assert room("enter")["support"] == "step"
    assert room("enter", "--support", "guided")["support"] == "guided"
    assert room("enter")["private"] == str(first)


def test_memories_are_chosen_and_scoped(room, monkeypatch):
    room("enter")
    sent = room("share", "one beat")
    monkeypatch.setattr(sys, "stdin", io.StringIO("Leave room for the bass"))
    key = room("remember", "-", "--topic", "unfinished")["remembered"]
    assert len(room("history")) == 1
    room("enter", "--as", "Other")
    assert not room("recall", "--as", "Other")
    room("forget", key, "--as", "Other", error=True)
    room("enter", "--school", "another")
    assert not room("recall", "--school", "another")
    room("enter", "--session", "second")
    assert not room("history", "--session", "second")
    room("respond", sent["id"], "wrong room", "--session", "second", error=True)
    assert (
        room("recall", "--topic", "unfinished", "--session", "second")[0]["words"]
        == "Leave room for the bass"
    )
    room("forget", key)
    assert room("recall") == []


def test_failed_attachment_is_atomic(room, tmp_path):
    room("enter")
    file = tmp_path / "test"
    file.write_bytes(b"abc")
    link = tmp_path / "link"
    link.symlink_to(file)
    for bad in [link, file, tmp_path / "missing", tmp_path]:
        room("share", "sketch", file, bad, error=True)
    room("share", "cue", "--tempo", "120", error=True)
    room("share", "cue", "--cue", "nan", error=True)
    assert room("history") == []


def test_avoid_checkout(room, tmp_path):
    (tmp_path / ".git").mkdir()
    assert "outside" in room("enter", error=True)


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="Studio needs FFmpeg")
def test_jam_is_private_until_shared(room, tmp_path):
    from test_jam import ANSWER, CALL, RIG

    room("enter")
    score = tmp_path / "score.toml"
    score.write_text(CALL)
    reply = tmp_path / "reply.toml"
    reply.write_text(ANSWER)
    entry = room("share", "try this", score)
    player = room("enter", "--as", "Player")
    room("jam", entry["id"], "--as", "Player", "--rig", RIG, "--reply", reply)
    result = next(Path(player["private"]).glob("jam-*/jam.wav"))
    assert result.read_bytes()[:4] == b"RIFF"
    assert len(room("history")) == 1
    room("respond", entry["id"], "answer", result, result.with_suffix(".toml"), "--as", "Player")
    assert len(room("history")) == 2


def test_optional_support_follows_the_artist_and_the_post(room, tmp_path):
    room("enter")
    image = tmp_path / "study.png"
    image.write_bytes(b"fixture")
    offer = room("share", "cue", image, "--cue", 1.5)
    later = room("share", "more")
    assert room("history", "--after", offer["id"], "--limit", 1) == [later]
    assert room("history", "--limit", 1) == [offer]
    room("history", "--limit", 0, error=True)
    assert "listen" not in room("guide", offer["id"])["suggestion"]
    room("enter", "--support", "step")
    suggestion = room("guide", offer["id"])["suggestion"]
    assert "1.5s" in suggestion and "room listen" in suggestion
    room("enter", "--support", "guided")
    assert "rhythm" in room("guide", offer["id"])["suggestion"]
    assert len(room("history")) == 2
