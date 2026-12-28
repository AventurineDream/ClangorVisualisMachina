"""Score discovery, diagnostic render and paired native excerpt export."""

import json
import shutil
import subprocess
import wave
from dataclasses import replace

import numpy as np
import pytest
from PIL import Image

from clangor_visualis_machina.viz import preview, rehearsal
from clangor_visualis_machina.viz.score import Score
from test_viz_preview import _args, _source

PAYLOAD = {
    "events": {"drums": [[0.25, 0.1, 36, 1, 0, 1, 1]], "silent": []},
    "voices": ["", "Pip Orra"],
    "kinds": ["", "kick"],
    "duration": 4.0,
}


def test_score_only_lane_list_and_voice_hint(tmp_path, capsys):
    (tmp_path / "01.score.json").write_text(json.dumps(PAYLOAD))
    cmd = ["guest", "1", "--rendered", str(tmp_path), "--lanes"]
    assert preview.main([*cmd, "--require-lane", "drums"]) == 0
    info = json.loads(capsys.readouterr().out)
    assert info["lanes"]["drums"] == {
        "events": 1,
        "first_s": 0.25,
        "voices": ["Pip Orra"],
        "kinds": ["kick"],
        "example": "score.level('drums', t)",
    }
    assert info["lanes"]["silent"]["first_s"] is None
    for key, hint in [
        ("Pip Orra", "voice='Pip Orra'"),
        ("drms", "Try 'drums'"),
        ("silent", "no events"),
    ]:
        with pytest.raises(SystemExit):
            preview.main([*cmd, "--require-lane", key])
        assert hint in capsys.readouterr().err


def test_probe_observes_unknown_lookup_and_only_changes_real_lane(monkeypatch, capsys, tmp_path):
    score = Score.from_payload(PAYLOAD)
    src = replace(_source(), score=score)

    class TestView:
        def __init__(self, src):
            self.score = src.score

        def seek(self):
            pass

        def frame(self, t, tau, **kwargs):
            assert self.score.level("Pip Orra", t) == 0
            self.value = self.score.level("drums", t)

    monkeypatch.setattr(preview, "_stage", lambda src, args: TestView(src))
    monkeypatch.setattr(
        preview,
        "_raster",
        lambda view, **kwargs: np.full((2, 2, 3), int(view.value * 255), dtype=np.uint8),
    )
    sheet = tmp_path / "lanes.png"
    args = _args("--probe-lanes", "--at", "0,0.25", "--lane-sheet", str(sheet))
    report = rehearsal.report(src, args)
    with Image.open(sheet) as image:
        assert image.getpixel((700, 100)) == (255, 185, 80)
        assert image.getpixel((700, 400)) == (20, 24, 40)
    with pytest.raises(ValueError, match="new --lane-sheet"):
        rehearsal.report(src, args)
    assert report["missing_lookups"] == ["Pip Orra"]
    assert "score.level('drums', t, voice='Pip Orra')" in capsys.readouterr().err
    assert report["lanes"]["drums"]["changed_frames"] == 1
    assert report["lanes"]["drums"]["peak_s"] == 0.25
    assert report["lanes"]["silent"]["changed_frames"] == 0
    assert report["lanes"]["silent"]["peak_s"] is None
    assert len(score.notes["drums"]) == 1


@pytest.mark.parametrize(
    "flags",
    [
        ["--rehearse", "-1", "2"],
        ["--rehearse", "1", "3.5"],
        ["--rehearse", "nan", "0"],
        ["--rehearse", "0", "1", "--seconds", "0"],
        ["--rehearse", "0", "1", "--seconds", "inf"],
    ],
)
def test_invalid_passage_is_rejected_before_rendering(flags, tmp_path):
    args = _args("--seconds", "1", *flags, "--out", str(tmp_path / "out.mp4"))
    with pytest.raises(ValueError):
        rehearsal.movie(_source(), args)
    assert not list(tmp_path.iterdir())


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="FFmpeg required")
def test_movie_uses_shared_mix_offset_and_switches_sound(tmp_path):
    audio = tmp_path / "whole album.wav"
    rate = 24000
    rng = np.random.default_rng(73)
    samples = rng.integers(-8000, 8000, 5 * rate, dtype="<i2")
    with wave.open(str(audio), "wb") as out:
        out.setparams((1, 2, rate, len(samples), "NONE", ""))
        out.writeframes(samples.tobytes())
    target = tmp_path / "take.mp4"
    src = replace(_source(), audio=audio, offset_s=1)
    args = _args("--rehearse", "0", "2", "--seconds", "0.5", "--out", str(target))
    rehearsal.movie(src, args)
    cmd = ["ffmpeg", "-v", "error", "-i", str(target)]
    raw = subprocess.check_output([*cmd, "-vn", "-ac", "1", "-ar", str(rate), "-f", "s16le", "-"])
    got = np.frombuffer(raw, "<i2")
    for i, at in enumerate((1, 3)):
        take = got[i * rate // 2 : (i + 1) * rate // 2]
        expected = samples[at * rate : at * rate + rate // 2]
        assert np.corrcoef(take[1200:-1200], expected[1200:-1200])[0, 1] > 0.9
    video = subprocess.check_output([*cmd, "-an", "-pix_fmt", "gray", "-f", "rawvideo", "-"])
    frames = np.frombuffer(video, "u1").reshape(24, 136, 644)
    assert frames[0, 37, :320].mean() > frames[0, 37, 324:].mean()
    assert frames[12, 37, :320].mean() < frames[12, 37, 324:].mean()
    with pytest.raises(ValueError, match="new --out"):
        rehearsal.movie(src, args)


def test_return_labels_and_cli(monkeypatch, capsys):
    sections = [
        dict(name=name, start=i * 4, end=i * 4 + 4)
        for i, name in enumerate(("A", "B", "A2", "A reprise"))
    ]
    src = replace(_source(16), score=Score.from_payload(dict(sections=sections)))
    monkeypatch.setattr(preview, "_load", lambda *_: src)
    calls = []
    monkeypatch.setattr(rehearsal, "movie", lambda s, a: calls.append(a.rehearse))
    assert preview.main(["guest", "1", "--return-pair", "--seconds", "4"]) == 0
    assert calls == [[0, 12]]
    assert "A reprise" in capsys.readouterr().out


def test_return_without_sections_and_no_match():
    notes = [[base + i * 0.25, 0.1, 60 + i, 1, 0, 0, 0] for base in (1, 3, 13) for i in range(4)]
    src = replace(_source(16), score=Score.from_payload(dict(events={"keys": notes})))
    assert rehearsal.return_pair(src, _args("--from", "1", "--seconds", "2"))[:2] == (1, 13)
    assert rehearsal.return_pair(src, _args("--seconds", "2"))[1] >= 12
    with pytest.raises(ValueError, match="no clear"):
        rehearsal.return_pair(_source(16), _args())
    with pytest.raises(ValueError, match="two complete"):
        rehearsal.return_pair(src, _args("--from", "12"))


def test_flash_spot_windows(monkeypatch, capsys):
    src = replace(_source(), features=object())
    monkeypatch.setattr(preview, "_load", lambda *_: src)

    class FakeStage:
        def __init__(self, tier, start):
            self.tier = tier
            self.t = start

        def frame(self, t, *args, **kwargs):
            self.t = t

    monkeypatch.setattr(preview, "_warm", lambda s, a, t: FakeStage(a.tier, t))

    def pixels(view, **kw):
        flash = view.tier == "octant" and int(view.t * 12) % 2
        return np.full((6, 12, 3), 255 if flash else 0, dtype=np.uint8)

    monkeypatch.setattr(preview, "_raster", pixels)
    assert preview.main(["guest", "1", "--flash-check", "--at", "1,1", "--seconds", "1.5"]) == 1
    data = json.loads(capsys.readouterr().out)
    assert data["warning"]
    assert [(r["tier"], r["fps"], r["passed"]) for r in data["windows"]] == [
        ("half", 24, True),
        ("half", 30, True),
        ("octant", 24, False),
        ("octant", 30, False),
    ]
    assert all(1 <= v["end_s"] <= 2.5 for r in data["windows"] for v in r["violations"])
    with pytest.raises(ValueError, match="real audio"):
        rehearsal.flash_check(_source(), _args())
    with pytest.raises(ValueError, match="fit"):
        rehearsal.flash_check(src, _args("--at", "3"))
    assert len(rehearsal.flash_check(src, _args())["windows"]) == 12


def test_arc_places_three_complete_windows_and_accepts_custom_cues(monkeypatch):
    assert rehearsal.arc_times(100, _args("--arc")) == [5, 47.5, 90]
    args = _args("--arc")
    assert rehearsal.arc_times(3, args) == [0, 1, 2]
    assert args.seconds == 1
    for cues in ("1,2", "0,0,1", "0,2,1", "0,2,8"):
        with pytest.raises(ValueError, match="three increasing"):
            rehearsal.arc_times(10, _args("--arc", "--at", cues))
    with pytest.raises(ValueError, match="three complete"):
        rehearsal.arc_times(4, _args("--arc", "--seconds", "2"))
    calls = []
    monkeypatch.setattr(preview, "_load", lambda *_: _source(30))
    monkeypatch.setattr(rehearsal, "movie", lambda s, a: calls.append(a.rehearse))
    assert preview.main(["coupon", "1", "--arc", "--at", "0,10,24"]) == 0
    assert calls == [[0, 10, 24]]


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="FFmpeg required")
def test_arc_cycles_all_three_soundtracks_in_sync(tmp_path):
    rate = 24000
    audio = tmp_path / "mix.wav"
    samples = np.random.default_rng(11).integers(-8000, 8000, 5 * rate, dtype="<i2")
    with wave.open(str(audio), "wb") as wav:
        wav.setparams((1, 2, rate, len(samples), "NONE", ""))
        wav.writeframes(samples.tobytes())
    target = tmp_path / "arc.mp4"
    args = _args("--arc", "--at", "0,1,3", "--seconds", "0.5", "--out", str(target))
    args.rehearse = rehearsal.arc_times(4, args)
    rehearsal.movie(replace(_source(), audio=audio, offset_s=1), args)
    cmd = ["ffmpeg", "-v", "error", "-i", str(target)]
    raw = subprocess.check_output([*cmd, "-vn", "-ac", "1", "-ar", str(rate), "-f", "s16le", "-"])
    got = np.frombuffer(raw, "<i2")
    raw = subprocess.check_output([*cmd, "-an", "-pix_fmt", "gray", "-f", "rawvideo", "-"])
    frames = np.frombuffer(raw, "u1").reshape(36, 136, 968)
    for i, start in enumerate((1, 2, 4)):
        take = got[i * rate // 2 : (i + 1) * rate // 2]
        expected = samples[start * rate : start * rate + rate // 2]
        assert np.corrcoef(take[1200:-1200], expected[1200:-1200])[0, 1] > 0.9
        active = [frames[12 * i, 37, x : x + 320].mean() for x in (0, 324, 648)]
        assert np.argmax(active) == i
