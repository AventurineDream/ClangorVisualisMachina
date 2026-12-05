from pathlib import Path

import pytest


@pytest.mark.parametrize(
    "changed",
    [
        "bands/B-05-community.md",
        "bands/rigs/B-05-community.toml",
        "visual-groups/styles/V-05.toml",
    ],
)
def test_shared_changes_audit_the_studio_album_using_them(tmp_path, monkeypatch, changed):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "tools"))
    from check_album_submission import _affected_albums

    band = tmp_path / "bands/B-05-community.md"
    band.parent.mkdir()
    band.write_text('```toml\n[band]\nrig = "rigs/B-05-community.toml"\n```\n')
    album = tmp_path / "albums/B-05-community/A-01-studio"
    (album / "performance").mkdir(parents=True)
    (album / "performance/01.toml").touch()
    (album / "album.md").write_text(
        '```toml\n[album]\nspec = 2\nband = "B-05"\nvisual_group = "V-05"\n```\n'
    )
    assert _affected_albums(tmp_path, {Path(changed)}) == {album}
    assert _affected_albums(tmp_path, {Path("visual-groups/styles/V-06.toml")}) == set()


@pytest.mark.parametrize("previously_published", [True, False])
def test_legacy_album_edits_are_allowed_but_new_albums_require_studio(
    tmp_path, monkeypatch, previously_published
):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "tools"))
    import check_album_submission

    monkeypatch.chdir(tmp_path)
    card = Path("albums/B-05-community/A-01-studio/album.md")
    card.parent.mkdir(parents=True)
    card.write_text('```toml\n[album]\nband = "B-05"\n```\n')
    changed = str(card).encode() + b"\0"
    previous = changed if previously_published else b""
    monkeypatch.setattr(check_album_submission.sys, "argv", ["checker", "base"])
    monkeypatch.setattr(
        check_album_submission,
        "check_output",
        lambda command: changed if command[1] == "diff" else previous,
    )
    if previously_published:
        check_album_submission.main()
    else:
        with pytest.raises(ValueError, match="requires a Spec v2 card"):
            check_album_submission.main()
