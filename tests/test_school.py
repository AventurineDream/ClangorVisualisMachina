"""School notes, member memory and who-did-what pages (spec §1.10, §1.11)."""

from __future__ import annotations

from pathlib import Path

import pytest

from clangor_visualis_machina.commission import (
    Commission,
    build_prompt,
    new_commission_state,
    rendered_prompt,
)
from clangor_visualis_machina.registry import validate_roots
from clangor_visualis_machina.releases import parse_index
from clangor_visualis_machina.school import build, main, stale
from test_registry import solo_fixture, write_fixture

ROOT = Path(__file__).resolve().parents[1]
NOTE = (
    "- Member One — preference: What this member would like kept or done differently "
    "with their work."
)
BAND_MEMORY = Path("memory/B-99-fixture-band.md")
GROUP_MEMORY = Path("memory/V-99-fixture-visuals.md")
PAGE = Path("docs/contributions/B-99-A-02-album-title.md")


def released(root: Path, *, solo: bool = False) -> dict[str, Path]:
    """Turn the registry's one-track test fixture into a valid 25:53 released album."""
    files = solo_fixture(root) if solo else write_fixture(root)
    for kind, old, new in (
        ("album", 'scope = "test"', 'scope = "album"'),
        ("album", "| 1 | Track Title | 1:05 |", "| 1 | Track Title | 25:53 |"),
        ("track", "| Coda | 10s |", "| Coda | 1500s |"),
        ("track", 'length = "1:05"', 'length = "25:53"'),
        (
            "band",
            "|---|---|---|---|---|---|\n",
            "|---|---|---|---|---|---|\n"
            "| A-02 | Album Title | 2026 | 25:53 | 1 | provider/model |\n",
        ),
    ):
        swap(files[kind], old, new)
    assert [str(problem) for problem in validate_roots([root])] == []
    return files


def swap(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text, f"fixture no longer contains {old!r}"
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


def test_repository_pages_are_current() -> None:
    old = [str(path) for path in stale(ROOT)]
    assert old == [], "run: uv run python -m clangor_visualis_machina.school"


def test_notes_reach_their_speakers_memory_and_the_album_page(tmp_path: Path) -> None:
    files = released(tmp_path)
    swap(
        files["album"],
        NOTE,
        "- Member One — preference: Leave the last bar ringing.\n"
        "- the band — comment: We would play this one slower.\n"
        "- the school — comment: Thank you for asking.",
    )
    pages = build(tmp_path)
    band, group = pages[BAND_MEMORY], pages[GROUP_MEMORY]

    one, two = band.split("## Member Two")
    assert "Leave the last bar ringing." not in two
    assert "- **Preference** (A-02 Album Title): Leave the last bar ringing." in one
    assert "- **Declined** (A-02 Album Title, track 1): What was asked" in two
    assert "We would play this one slower." in band and "slower" not in group
    assert "Thank you for asking." in band and "Thank you for asking." in group
    assert "- **Comment** (A-02 Album Title, track 1): What this member thinks" in group
    assert "**Own words:** none recorded yet." in group.split("## Visual Two")[1]
    for note in ("Leave the last bar ringing.", "Thank you for asking."):
        assert note in pages[PAGE]


def test_album_page_attributes_picks_and_kept_takes(tmp_path: Path) -> None:
    released(tmp_path)
    page = build(tmp_path)[PAGE]
    # Round 1 and round 2 picks, then the decision, exactly as the template's track doc logs them.
    assert (
        "| Member One — instrument | take 2, by Member Two | take 1, by the band | "
        "round 2, take 1 |" in page
    )
    assert (
        "| Visual Two — visuals | take 2, by Visual One | take 1, by Visual One | "
        "round 1, take 2 |" in page
    )
    assert "| Member Two | instrument, mastering | 0 | 6 | 1 + 0 | 1 | provider/model |" in page
    assert "Up to 220 characters from the person commissioning the album" in page


def test_missing_notes_and_no_notes_read_differently(tmp_path: Path) -> None:
    files = released(tmp_path)
    text = files["album"].read_text(encoding="utf-8")
    start, end = text.index("## School notes"), text.index("## Self-review")
    files["album"].write_text(text[:start] + "## School notes\n\n- None offered.\n\n" + text[end:])
    assert build(tmp_path)[PAGE].endswith("## School notes\n\nNone offered.\n")
    files["album"].write_text(text[:start] + text[end:])
    assert "no school notes section" in build(tmp_path)[PAGE]


@pytest.mark.parametrize(
    ("note", "expected"),
    [
        ("- Stranger — comment: Hello.", "Stranger is not a member of this album's school"),
        ("- Member One — comment (track 9): Hello.", "the album has no track 9"),
        ("- Member One — complaint: Hello.", "expected '- <member> — <preference, declined"),
        ("", "expected"),
    ],
)
def test_malformed_notes_are_reported(tmp_path: Path, note: str, expected: str) -> None:
    files = write_fixture(tmp_path)
    if note:
        swap(files["album"], NOTE, note)
    else:
        text = files["album"].read_text(encoding="utf-8")
        start, end = text.index("## School notes"), text.index("## Self-review")
        files["album"].write_text(text[:start] + "## School notes\n\n" + text[end:])
        expected = "needs notes, or '- None offered.'"
    problems = [problem.message for problem in validate_roots([tmp_path])]
    assert any(expected in problem for problem in problems), problems


def test_command_writes_checks_and_clears_renamed_pages(tmp_path: Path, capsys) -> None:
    files = released(tmp_path)
    assert main([str(tmp_path), "--check"]) == 1
    assert not (tmp_path / BAND_MEMORY).exists()
    assert main([str(tmp_path)]) == 0
    assert main([str(tmp_path), "--check"]) == 0
    renamed = tmp_path / PAGE.with_name("B-99-A-02-old-title.md")
    (tmp_path / PAGE).rename(renamed)
    by_hand = renamed.with_name("notes.md")
    by_hand.write_text("Written by a person.\n")
    assert main([str(tmp_path)]) == 0
    assert (tmp_path / PAGE).is_file() and not renamed.exists() and by_hand.is_file()
    swap(files["album"], 'mastered_by = "Member Two"', 'mastered_by = "Nobody"')
    assert main([str(tmp_path)]) == 1
    assert "fix the docs first" in capsys.readouterr().err


def test_wizard_prompt_carries_memory_for_known_bands_only(monkeypatch) -> None:
    index = parse_index((ROOT / "catalog-index.json").read_bytes())
    monkeypatch.setattr("clangor_visualis_machina.commission.load_catalog", lambda: index)
    state = new_commission_state(ROOT)
    state.band, state.visual_group = "B-02", "V-03"
    prompt = rendered_prompt(state)
    fence = prompt[prompt.index("School memory (paste") : prompt.index("Nothing below this line")]
    assert "# Drowning Collective: memory" in fence
    assert "# Nurse Log House Visuals: memory" in fence
    assert "# Coupon Seance: memory" not in prompt

    state.band, state.visual_group = "NEW B-07", "NEW V-07"
    prompt = rendered_prompt(state)
    fence = prompt[prompt.index("School memory (paste") : prompt.index("Nothing below this line")]
    assert fence.rstrip().endswith("````markdown\n````")


def test_memory_stays_in_its_own_fence_without_band_docs() -> None:
    template = (ROOT / "prompts" / "school.md").read_text(encoding="utf-8")
    request = Commission("NEW B-07", "NEW V-07", "A-01", "LP", "Claude Code", "")
    prompt = build_prompt(template, request, memory="REMEMBERED")
    assert prompt.index("School memory (paste") < prompt.index("REMEMBERED")
    assert prompt.index("REMEMBERED") < prompt.index("Nothing below this line")


@pytest.mark.parametrize("scope", ["EP", "test"])
def test_visual_rehearsal_in_commission_matches_native_preview(scope: str) -> None:
    """The pasted brief should lead from a study to the same instant in the player."""
    import shlex

    from clangor_visualis_machina.viz.preview import _parser

    template = (ROOT / "prompts" / "school.md").read_text(encoding="utf-8")
    request = Commission("B-06", "V-06", "A-03", scope, "Codex", "")
    prompt = build_prompt(template, request)
    directions = prompt.split("### 2.5 Visuals", 1)[1].split("### 2.6", 1)[0]
    assert directions.index("visual_round1_order") < directions.index("visual_round2_order")
    commands = [
        shlex.split(line) for line in prompt.splitlines() if line.lstrip().startswith("uv run ")
    ]
    study = next(cmd for cmd in commands if "tools/tidal/show.py" in cmd and "--frame" in cmd)
    cue = float(study[study.index("--start") + 1]) + float(study[study.index("--frame") + 1])
    native = [
        _parser().parse_args(cmd[5:])
        for cmd in commands
        if cmd[:5] == ["uv", "run", "python", "-m", "clangor_visualis_machina.viz.preview"]
    ]
    assert any(
        cue in args.at and args.rendered and not args.style and not args.sheet and not args.audit
        for args in native
    )
    assert any(args.sheet and args.movement.isdigit() for args in native)
    assert any(args.color == "none" and args.motion == "still" for args in native)
    assert any(args.audit and args.movement == "all" for args in native)


def test_whole_track_rehearsal_is_available_with_the_installed_brief() -> None:
    """Follow the visual rehearsal link using only the packaged prompt files."""
    import tomllib

    metadata = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    data = metadata["tool"]["setuptools"]["data-files"]
    prompts = data["share/clangor-visualis-machina/prompts"]
    files = {p.name: p for pattern in prompts for p in ROOT.glob(pattern)}
    template = files["school.md"].read_text(encoding="utf-8")
    request = Commission("B-08", "V-08", "A-02", "test", "Codex", "")
    prompt = build_prompt(template, request)
    companion = files["school-companion.md"].read_text(encoding="utf-8")
    assert "(school-companion.md#watch-the-whole-track)" in prompt
    assert "### Watch the whole track" in companion


def test_prompt_gives_members_a_say_they_can_leave_unused() -> None:
    prompt = (ROOT / "prompts" / "school.md").read_text(encoding="utf-8")
    assert "### 2.10 The school's say" in prompt
    assert "Any member may decline" in prompt
    assert "Don't make up a note" in prompt
    assert "swarm" not in prompt.lower()


def test_spacing_the_registry_accepts_does_not_change_the_pages(tmp_path: Path) -> None:
    """The registry ignores stray spaces around names, so the generator must too."""
    files = released(tmp_path)
    tidy = build(tmp_path)
    for old, new in (
        ("- Member One — instrument: Round 2", "- Member One — instrument : Round 2"),
        ("- Visual Two: Round 1", "- Visual Two : Round 1"),
        ("- Picked by Member Two: Take 2", "- Picked by Member Two : Take 2"),
    ):
        swap(files["track"], old, new)
    assert [str(problem) for problem in validate_roots([tmp_path])] == []
    assert build(tmp_path) == tidy


def test_portable_build_finds_its_bundled_prompt(tmp_path: Path, monkeypatch) -> None:
    """A frozen app reads the share folder bundled inside it, not a checkout beside it."""
    import sys

    from clangor_visualis_machina.commission import _root

    share = tmp_path / "share" / "clangor-visualis-machina"
    (share / "prompts").mkdir(parents=True)
    (share / "prompts" / "school.md").write_text("prompt\n")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path), raising=False)
    assert _root() == share
    monkeypatch.delattr(sys, "frozen")
    assert _root() == ROOT


def test_solo_credit_and_memory_follow_the_participant(tmp_path: Path) -> None:
    released(tmp_path, solo=True)
    pages = build(tmp_path)
    assert "Visual One — visuals | take 3, by Visual One | take 2, by Visual One" in pages[PAGE]
    assert "Visual Two — visuals" not in pages[PAGE]
    one, two = pages[GROUP_MEMORY].split("## Visual Two")
    assert "visuals on 1" in one
    assert "nothing recorded by member yet" in two
    assert "Kept take" not in two


def test_artist_invitation_stands_alone_in_both_prompts() -> None:
    prompts = ROOT / "prompts"
    school = (prompts / "school.md").read_text()
    invitation = school.split("**Invitation**\n\n", 1)[1].split("\n\n", 1)[0]
    assert invitation in (prompts / "school-companion.md").read_text()
    assert "alone" in invitation and "invite" in invitation
    assert "audit" not in invitation and "visual_round" not in invitation
