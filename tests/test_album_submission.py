"""Album submission gate: new Studio albums render; legacy albums stay smooth."""

from pathlib import Path

import pytest


def _checker(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "tools"))
    import check_album_submission

    return check_album_submission


def _write_album(root: Path, *, spec: int | None = 2, scores: int = 1, cover: bool = True) -> Path:
    band = root / "bands/B-05-community.md"
    band.parent.mkdir(parents=True, exist_ok=True)
    band.write_text(
        '```toml\n[band]\nid = "B-05"\nslug = "community"\nrig = "rigs/B-05-community.toml"\n```\n'
    )
    rig = root / "bands/rigs/B-05-community.toml"
    rig.parent.mkdir(parents=True, exist_ok=True)
    rig.write_text("version = 1\n")
    style = root / "visual-groups/styles/V-05.toml"
    style.parent.mkdir(parents=True, exist_ok=True)
    style.write_text("version = 1\n")
    album = root / "albums/B-05-community/A-01-studio"
    (album / "tracks").mkdir(parents=True, exist_ok=True)
    (album / "performance").mkdir(exist_ok=True)
    spec_line = f"spec = {spec}\n" if spec is not None else ""
    (album / "album.md").write_text(
        "```toml\n[album]\n"
        + spec_line
        + 'band = "B-05"\nvisual_group = "V-05"\nstatus = "final"\n'
        + 'tracks = ["tracks/01-one.md"]\n```\n'
    )
    (album / "tracks/01-one.md").write_text('```toml\n[track]\ntitle = "One"\n```\n')
    for number in range(1, scores + 1):
        (album / f"performance/{number:02d}.toml").write_text('title = "One"\n')
    if cover:
        (album / "cover.jpg").write_bytes(b"\xff\xd8\xff\xe0cover")
    elif (album / "cover.jpg").exists():
        (album / "cover.jpg").unlink()
    return album


@pytest.mark.parametrize(
    "changed",
    [
        "bands/B-05-community.md",
        "bands/rigs/B-05-community.toml",
        "visual-groups/styles/V-05.toml",
        "visual-groups/V-05-community-visuals.md",
    ],
)
def test_shared_changes_audit_the_studio_album_using_them(tmp_path, monkeypatch, changed):
    checker = _checker(monkeypatch)
    album = _write_album(tmp_path)
    assert checker._affected_albums(tmp_path, {Path(changed)}) == {album}
    assert checker._affected_albums(tmp_path, {Path("visual-groups/styles/V-06.toml")}) == set()


def test_legacy_album_edits_are_allowed_but_new_albums_require_studio(tmp_path, monkeypatch):
    checker = _checker(monkeypatch)
    album = _write_album(tmp_path, spec=None, scores=0, cover=False)
    assert checker._check_album(tmp_path, album, is_new=False, previously_studio=False) is False
    with pytest.raises(ValueError, match="final Spec v2"):
        checker._check_album(tmp_path, album, is_new=True, previously_studio=False)


def test_new_album_requires_score_per_track_and_cover(tmp_path, monkeypatch):
    checker = _checker(monkeypatch)
    album = _write_album(tmp_path, scores=0)
    with pytest.raises(ValueError, match="one Studio performance score per track"):
        checker._check_album(tmp_path, album, is_new=True, previously_studio=False)
    album = _write_album(tmp_path, cover=False)
    with pytest.raises(ValueError, match="JPEG cover"):
        checker._check_album(tmp_path, album, is_new=True, previously_studio=False)


def test_studio_scores_carry_the_track_key_for_play_along(tmp_path, monkeypatch):
    checker = _checker(monkeypatch)
    album = _write_album(tmp_path)
    track = album / "tracks/01-one.md"
    track.write_text('```toml\n[track]\ntitle = "One"\nkey = "F dorian"\n```\n')
    with pytest.raises(ValueError, match="key must copy the track doc's key 'F dorian'"):
        checker._check_album(tmp_path, album, is_new=True, previously_studio=False)
    (album / "performance/01.toml").write_text('title = "One"\nkey = "F dorian"\n')
    monkeypatch.setattr(checker.subprocess, "run", lambda command, check: None)
    past_the_key = "performance scores must match"  # the faked render writes no scores
    with pytest.raises(ValueError, match=past_the_key):
        checker._check_album(tmp_path, album, is_new=True, previously_studio=False)
    (album / "performance/01.toml").write_text('title = "One"\n')
    with pytest.raises(ValueError, match=past_the_key):  # a published album keeps its scores
        checker._check_album(tmp_path, album, is_new=False, previously_studio=True)
    track.write_text('```toml\n[track]\ntitle = "One"\nkey = "modal, drifting"\n```\n')
    (album / "performance/01.toml").write_text('title = "One"\n')
    with pytest.raises(ValueError, match=past_the_key):  # an unreadable key is not required
        checker._check_album(tmp_path, album, is_new=True, previously_studio=False)


def test_new_studio_album_renders_twice_and_audits(tmp_path, monkeypatch):
    checker = _checker(monkeypatch)
    album = _write_album(tmp_path)
    commands = []

    def fake_run(command, check):
        commands.append(command)
        if command[:2] == ["cvm", "render"]:
            output = Path(command[command.index("--output") + 1])
            output.mkdir(parents=True)
            (output / "01.score.json").write_text('{"title": "One", "duration": 1.0}')
            (output / "01.mp3").write_bytes(b"mp3")
            (output / "audio-qa.json").write_text('[{"track": "01"}]')

    monkeypatch.setattr(checker.subprocess, "run", fake_run)
    assert checker._check_album(tmp_path, album, is_new=True, previously_studio=False) is True
    assert [command[:2] for command in commands].count(["cvm", "render"]) == 2
    assert any("--audit" in command for command in commands)


def test_prompt_requires_render_then_preview_or_pr_choice():
    prompt = (Path(__file__).resolve().parents[1] / "prompts/school.md").read_text()
    assert "Would you like to preview it locally, or should I open a PR?" in prompt
    assert "Do not push, open a PR, merge, publish, or upload release assets" in prompt
    assert "chat-only" in prompt.lower()
    assert "not rendered" in prompt
    assert "catalog-index.json" in prompt
    assert (
        "install\n   the album into the player data root" in prompt
        or "install the album into the player data root" in prompt
    )


def test_school_session_checks_real_score_against_painter(tmp_path, monkeypatch):
    """Reject a drifted scene name before a long audio render."""
    root = Path(__file__).resolve().parents[1]
    monkeypatch.syspath_prepend(str(root / "tools"))
    from check_school_session import check

    album = _write_album(tmp_path)
    rig = root / "bands/rigs/B-05-velvet-acacia.toml"
    track = album / "tracks/01-one.md"
    track.write_text("""```toml
[track]
title="One"
key="F major"
length="0:02"
```

- **Scene:** resin-gate
""")
    path = album / "performance/01.toml"
    path.write_text("""title="One"
key="F major"
duration=2
scene="resin-gate"
[[notes]]
member="Olin Reed"
time=0
duration=1
midi=58
""")
    assert len(check(album, rig, "velvet_acacia")) == 1
    track.write_text(
        track.read_text()
        + "- Picked by Neri Coil: Take 2 — Leaves space.\n"
        + "- Picked by the band: Take 1 — leaves  space.\n"
    )
    session = check(album, rig, "velvet_acacia")
    assert "resin-gate" in session[0]
    assert "Review 2 picks" in session[1]
    path.write_text(path.read_text().replace("resin-gate", "lost"))
    with pytest.raises(ValueError, match="expected 'resin-gate'"):
        check(album, rig, "velvet_acacia")
    track.write_text(track.read_text().replace("resin-gate", "lost"))
    with pytest.raises(ValueError, match="register 'lost'"):
        check(album, rig, "velvet_acacia")
