"""Band, visual group, album and track docs against docs/spec/band-album-spec.md.

The negative cases fill in the four templates as a complete fixture album (which must pass in full),
then break one rule each, the way a generated album most plausibly would.
"""

import re
from pathlib import Path

import pytest

from clangor_visualis_machina.playalong.visuals import LOOKS
from clangor_visualis_machina.registry import (
    KINDS,
    main,
    slugify,
    validate_roots,
    validate_template,
)

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "templates"
WORKED_TEST = ROOT / "docs" / "spec" / "worked-test"

# 99 words: long enough for personas, descriptions, the concept and mastery prose.
PROSE = " ".join(["The member listens for the space between phrases and answers it."] * 9)
PASS_ONE = "Wrote the form and the head, keeping the coda open for the second member."
PASS_TWO = "Shortened the intro to four bars because the head needs to arrive sooner."
REASONS = "Round 2 keeps the head clear, and round 1 leaves the coda its silence."

COMMON = {
    "B-NN": "B-99",
    "V-NN": "V-99",
    "YYYY-MM-DD": "2026-11-21",
    "- [ ]": "- [x]",
    "Persona paragraph.": PROSE,
    "Description paragraph.": PROSE,
    "Concept paragraph.": PROSE,
    "Mastery notes.": PROSE,
    "What was written, and why.": PASS_ONE,
    "What changed, and why.": PASS_TWO,
    "Why the band chose this combination.": REASONS,
    "Why the group chose this combination.": REASONS,
}
FILLS = {
    "band": {"Band Name": "Fixture Band", "band-name": "fixture-band"},
    "visual-group": {
        "Visual Group Name": "Fixture Visuals",
        "visual-group-name": "fixture-visuals",
    },
    "album": {
        'id = "A-NN"': 'id = "A-02"',
        'album = "A-NN"': 'album = "A-01"',
        'scope = "album"': 'scope = "test"',
    },
    "track": {'album = "A-NN"': 'album = "A-02"'},
}
PATHS = {
    "instruments": "src/clangor_visualis_machina/playalong/instruments/B-99.toml",
    "band": "bands/B-99-fixture-band.md",
    "visual-group": "visual-groups/V-99-fixture-visuals.md",
    "album": "albums/B-99-fixture-band/A-02-album-title/album.md",
    "track": "albums/B-99-fixture-band/A-02-album-title/tracks/01-track-title.md",
}


# The fixture band's play-along instruments, named as the band template's table names them.
INSTRUMENTS = """version = 1
band = "B-99"
name = "Fixture Band"
""" + "".join(
    f"""
[[instruments]]
name = "{name} Instrument"
engine = "pluck"
summary = "A plucked string for the fixture band."
range = [36, 96]
octave = 4
"""
    for name in ("First", "Second", "Third")
)


def write_fixture(root: Path) -> dict[str, Path]:
    """Write the four templates, filled in, as a band, a visual group and a one-track album.

    The band's play-along instruments file goes where the spec puts it, beside the docs.
    """
    instruments = root / PATHS["instruments"]
    instruments.parent.mkdir(parents=True)
    instruments.write_text(INSTRUMENTS, encoding="utf-8")
    files = {"instruments": instruments}
    for kind in KINDS:
        text = (TEMPLATES / f"{kind}.md").read_text(encoding="utf-8")
        for old, new in [*FILLS[kind].items(), *COMMON.items()]:
            text = text.replace(old, new)
        path = root / PATHS[kind]
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        files[kind] = path
    return files


def problems_after(root: Path, path: Path, old: str, new: str) -> list[str]:
    """Replace the first ``old`` in ``path``, then validate ``root``."""
    text = path.read_text(encoding="utf-8")
    assert old in text, f"fixture no longer contains {old!r}"
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    return [problem.message for problem in validate_roots([root])]


def test_repository_and_worked_test_docs_meet_the_spec() -> None:
    assert [str(problem) for problem in validate_roots([ROOT, WORKED_TEST])] == []


@pytest.mark.parametrize("kind", KINDS)
def test_templates_meet_their_kind(kind: str) -> None:
    text = (TEMPLATES / f"{kind}.md").read_text(encoding="utf-8")
    assert [str(problem) for problem in validate_template(kind, text)] == []


def test_school_prompt_carries_every_template_verbatim() -> None:
    prompt = (ROOT / "prompts" / "school.md").read_text(encoding="utf-8")
    embedded = dict(
        re.findall(r"^#### Template: ([a-z-]+)\n\n````markdown\n(.*?)\n````$", prompt, re.M | re.S)
    )
    assert sorted(embedded) == sorted(KINDS)
    for kind, text in embedded.items():
        assert text + "\n" == (TEMPLATES / f"{kind}.md").read_text(encoding="utf-8"), kind


def test_filled_in_templates_pass_in_full(tmp_path: Path) -> None:
    write_fixture(tmp_path)
    assert [str(problem) for problem in validate_roots([tmp_path])] == []


@pytest.mark.parametrize(
    ("kind", "before", "after", "expected"),
    [
        ("album", 'visual_direction = ""', 'visual_direction = "' + "x" * 221 + '"', "max 220"),
        (
            "album",
            "custom_steering = false",
            "custom_steering = true",
            "agree with the interaction",
        ),
        ("track", "highlight=#f4e0aa", "primary=#f4e0aa", "palette roles must be unique"),
        (
            "track",
            "grain, figures, foreground light",
            "grain, figures",
            "three distinct depth layers",
        ),
        ("track", "Member Two / rings", "Unknown / rings", "one per musician"),
    ],
)
def test_spec_v2_rejects_invalid_commission_or_scene(tmp_path, kind, before, after, expected):
    files = write_fixture(tmp_path)
    assert any(
        expected in problem for problem in problems_after(tmp_path, files[kind], before, after)
    )


@pytest.mark.parametrize(
    ("kind", "old", "new", "expected"),
    [
        pytest.param(
            "band",
            'roles = ["musician"]\ninstruments = ["instrument"]',
            'roles = ["composer"]',
            "a band needs at least two musicians",
            id="one-musician",
        ),
        pytest.param(
            "band",
            'roles = ["musician", "composer"]',
            'roles = ["musician"]',
            "at least one musician must also be a composer",
            id="no-composer",
        ),
        pytest.param(
            "band",
            'instruments = ["instrument"]',
            'instruments = ["lead vocals"]',
            "no voice parts; albums are instrumental",
            id="voice-instrument",
        ),
        pytest.param(
            "band",
            'roles = ["musician"]\ninstruments = ["instrument"]',
            'roles = ["musician"]\ninstruments = ["drum kit"]',
            "Member Two — instrument: not one of their band-card instruments",
            id="part-not-on-band-card",
        ),
        pytest.param(
            "band",
            "| 2 | Second Instrument",
            "| 3 | Second Instrument",
            "play-along row 2 needs key 2",
            id="playalong-keys-out-of-order",
        ),
        pytest.param(
            "band",
            "| 3 | Third Instrument | What it sounds like | Why it fits beside the band. |\n",
            "",
            "'## Play-along' needs 3 to 5 instruments",
            id="playalong-two-instruments",
        ),
        pytest.param(
            "band",
            "| 1 | First Instrument |",
            "| 1 | Theremin |",
            "instruments in order: First Instrument, Second Instrument, Third Instrument",
            id="playalong-table-disagrees-with-instruments",
        ),
        pytest.param(
            "band",
            "| Why it fits beside the band. |\n| 2",
            "| Fits. |\n| 2",
            "say why First Instrument fits the band in a few words",
            id="playalong-reason-too-short",
        ),
        pytest.param(
            "band",
            "| Key | Instrument | Sound | Why it fits |",
            "| Key | Instrument | Why it fits |",
            "'## Play-along' needs a table: Key | Instrument | Sound | Why it fits",
            id="playalong-wrong-header",
        ),
        pytest.param(
            "instruments",
            'name = "Fixture Band"',
            'name = "Another Band"',
            "must name band 'B-99' and 'Fixture Band'",
            id="instruments-for-another-band",
        ),
        pytest.param(
            "instruments",
            'engine = "pluck"',
            'engine = "kazoo"',
            "play-along instruments: First Instrument: engine must be one of",
            id="instruments-file-invalid",
        ),
        pytest.param(
            "visual-group",
            'playalong = "halo"',
            'playalong = "orbit"',
            "the player answers V-99's scenes with 'halo'",
            id="group-claims-a-look-it-does-not-get",
        ),
        pytest.param(
            "visual-group",
            'playalong = "halo"',
            'playalong = "sparkle"',
            "`playalong` must be one of: " + ", ".join([*LOOKS.values(), "halo"]),
            id="group-look-unknown",
        ),
        pytest.param(
            "visual-group",
            "- **Play-along:**",
            "- **Answering:**",
            "'## Visual language' needs a '- **Play-along:** …' bullet",
            id="group-without-playalong-bullet",
        ),
        pytest.param(
            "album",
            'direction = "Up to 220 characters from the person commissioning the album; '
            'empty if none."',
            f'direction = "{"x" * 221}"',
            "the direction is 221 characters; max 220",
            id="direction-too-long",
        ),
        pytest.param(
            "album",
            'mastered_by = "Member Two"',
            'mastered_by = "Member One"',
            "mastering credit must be Member One",
            id="mastering-credit-mismatch",
        ),
        pytest.param(
            "album",
            'made_with = ["provider/model"]',
            'made_with = ["other/model"]',
            "made_with is missing provider/model",
            id="model-missing-from-made-with",
        ),
        pytest.param(
            "album",
            'scope = "test"',
            'scope = "album"',
            "the album runs 1:05; scope album needs 25:00 to 30:00",
            id="album-too-short",
        ),
        pytest.param(
            "album",
            'scope = "test"',
            'scope = "LP"',
            "the album runs 1:05; scope LP needs 30:00 to 44:00",
            id="lp-too-short",
        ),
        pytest.param(
            "album",
            'scope = "test"',
            'scope = "LP"',
            "scope LP needs 2 to 10 tracks",
            id="lp-one-track",
        ),
        pytest.param(
            "track",
            'side = "A"',
            'side = "E"',
            "`side`",
            id="side-not-a-to-d",
        ),
        pytest.param(
            "track",
            "- Take 3: How this take differs from takes 1 and 2.\n",
            "",
            "a take block is three '- Take N:' bullets and a '- Picked by'",
            id="two-takes",
        ),
        pytest.param(
            "track",
            "- Picked by Member Two: Take 2",
            "- Picked by Member One: Take 2",
            "Member One cannot pick their own take",
            id="self-pick",
        ),
        pytest.param(
            "track",
            "- Picked by Member One: Take 1",
            "- Picked by Stranger: Take 1",
            "Stranger is not a member who can pick",
            id="outside-pick",
        ),
        pytest.param(
            "track",
            'part = "mastering"\nmodel = "provider/model"\n',
            'part = "mastering"\n',
            "is missing `model`",
            id="credit-without-model",
        ),
        pytest.param(
            "track",
            '[[credits]]\nmember = "Visual Two"\npart = "visuals"\nmodel = "provider/model"\n',
            "",
            "credit each visual group member once with part `visuals`",
            id="visual-member-uncredited",
        ),
        pytest.param(
            "track",
            "| A | 8 |",
            "| A | 7 |",
            "section A has 7 bars in the form but 8 in the chart",
            id="form-and-chart-disagree",
        ),
        pytest.param(
            "track",
            "| B2 d2 c4 | A2",
            "| B2 d2 c2 | A2",
            "holds 6 of L:1/8 but 4/4 needs 8",
            id="head-bar-short",
        ),
        pytest.param(
            "track",
            'length = "1:05"',
            'length = "3:00"',
            "length 3:00 does not match the form",
            id="length-not-from-form",
        ),
        pytest.param(
            "track",
            "## Mastery\n",
            "## Arrangement\n\nStrings double the head.\n\n## Mastery\n",
            "unknown section '## Arrangement'",
            id="unknown-section",
        ),
        pytest.param(
            "track",
            f"### Pass 2 — Member One\n\n{PASS_TWO}\n\n",
            "",
            "Member One logged 1 pass; composers do two or three",
            id="one-pass",
        ),
        pytest.param(
            "track",
            "None — instrumental.",
            "Softly, the river sings.",
            "albums are instrumental",
            id="lyrics",
        ),
        pytest.param(
            "track",
            "- Member Two — instrument: Round 1, Take 1\n",
            "",
            "Band decision has no choice for Member Two — instrument",
            id="undecided-slot",
        ),
        pytest.param(
            "track",
            " Still: the exact frame held.",
            "",
            "'**Motion:**' covers full, reduced and still motion",
            id="scene-without-still-motion",
        ),
        pytest.param(
            "track",
            "- [x] Instrumental",
            "- [ ] Instrumental",
            "unchecked self-review item",
            id="unchecked-self-review",
        ),
    ],
)
def test_each_broken_rule_is_reported(
    tmp_path: Path, kind: str, old: str, new: str, expected: str
) -> None:
    files = write_fixture(tmp_path)
    problems = problems_after(tmp_path, files[kind], old, new)
    assert any(expected in problem for problem in problems), problems


def test_a_band_without_play_along_is_reported(tmp_path: Path) -> None:
    files = write_fixture(tmp_path)
    files["instruments"].unlink()
    problems = [problem.message for problem in validate_roots([tmp_path])]
    assert (
        "no play-along instruments: add "
        "src/clangor_visualis_machina/playalong/instruments/B-99.toml (spec §5.1)"
    ) in problems, problems
    start = files["band"].read_text(encoding="utf-8").index("## Play-along")
    end = files["band"].read_text(encoding="utf-8").index("## Discography")
    problems = problems_after(
        tmp_path, files["band"], files["band"].read_text(encoding="utf-8")[start:end], ""
    )
    assert "missing section '## Play-along'" in problems, problems


def test_bundled_bands_and_groups_declare_what_the_player_plays() -> None:
    """Every band doc names its bundled instruments; every group names the look it gets."""
    import tomllib

    from clangor_visualis_machina.playalong.patches import bundled_sets
    from clangor_visualis_machina.playalong.visuals import look_for

    sets = bundled_sets()
    for path in sorted((ROOT / "bands").glob("B-*.md")):
        text = path.read_text(encoding="utf-8")
        card = tomllib.loads(text.split("```toml\n", 1)[1].split("```", 1)[0])["band"]
        section = text.split("## Play-along", 1)[1].split("## Discography", 1)[0]
        rows = [line for line in section.splitlines() if re.match(r"^\| \d \|", line)]
        assert [row.split("|")[2].strip() for row in rows] == list(sets[card["id"]].names)
        assert 3 <= len(rows) <= 5
    for path in sorted((ROOT / "visual-groups").glob("V-*.md")):
        text = path.read_text(encoding="utf-8")
        card = tomllib.loads(text.split("```toml\n", 1)[1].split("```", 1)[0])["visual_group"]
        assert card["playalong"] == look_for(card["id"]) != "halo"


def test_record_sides_flip_by_twenty_two_minutes(tmp_path: Path) -> None:
    files = write_fixture(tmp_path)
    problems_after(tmp_path, files["album"], 'scope = "test"', 'scope = "EP"')
    assert not any(
        "side" in problem for problem in problems_after(tmp_path, files["track"], "", "")
    )
    problems_after(tmp_path, files["track"], "| Coda | 10s |", "| Coda | 1400s |")
    problems = problems_after(tmp_path, files["track"], 'length = "1:05"', 'length = "24:13"')
    assert "side A runs 24:13; flip the record by 22:00" in problems, problems
    problems = problems_after(tmp_path, files["track"], 'side = "A"', 'side = "B"')
    assert "track sides must run A, B, C, D in tracklist order, without gaps" in problems, problems
    problems = problems_after(tmp_path, files["track"], 'side = "B"', "")
    assert any("needs a `side` on every track card" in problem for problem in problems), problems


def test_cli_prints_located_problems_and_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    files = write_fixture(tmp_path)
    assert main([str(tmp_path)]) == 0
    problems_after(tmp_path, files["track"], 'length = "1:05"', 'length = "3:00"')
    assert main([str(tmp_path)]) == 1
    out = capsys.readouterr().out
    assert re.search(rf"^{re.escape(str(files['track']))}:\d+: length 3:00 does not", out, re.M)


@pytest.mark.parametrize(
    ("name", "slug"),
    [
        ("Buy One, Haunt One Free", "buy-one-haunt-one-free"),
        ("Don't Wake the Ferns", "dont-wake-the-ferns"),
        ("Café Ångström", "cafe-angstrom"),
        ("Are We Fish?", "are-we-fish"),
    ],
)
def test_slugs(name: str, slug: str) -> None:
    assert slugify(name) == slug


def solo_fixture(root: Path, *, solo_group: bool = False) -> dict[str, Path]:
    files = write_fixture(root)
    track = files["track"].read_text()
    track = re.sub(
        r'\[\[credits\]\]\nmember = "Visual Two"\npart = "visuals"\nmodel = "provider/model"\n',
        "",
        track,
        flags=re.S,
    )
    track = re.sub(r"#### Visual Two\n\n- Take.*?\n\n", "", track, flags=re.S)
    track = track.replace("- Visual Two: Round 1, Take 2\n", "")
    for picker in ("Visual Two", "the group"):
        track = track.replace(f"Picked by {picker}:", "Picked by Visual One:")
    if solo_group:
        group = files["visual-group"].read_text()
        group = re.sub(r'\[\[members\]\]\nname = "Visual Two".*?\n\n', "", group, flags=re.S)
        group = re.sub(r"### Visual Two\n.*?\n## ", "## ", group, flags=re.S)
        files["visual-group"].write_text(group.replace(', "Visual Two"', ""))
        album = (
            files["album"].read_text().replace(', "Visual Two"', "").replace('"Visual Two", ', "")
        )
        files["album"].write_text(album)
    else:
        track = track.replace("# visual_artists =", "visual_artists =")
    files["track"].write_text(track)
    return files


@pytest.mark.parametrize("solo_group", [True, False])
def test_solo_visual_artist_can_sign_both_rounds(tmp_path: Path, solo_group: bool) -> None:
    solo_fixture(tmp_path, solo_group=solo_group)
    assert [str(p) for p in validate_roots([tmp_path])] == []


@pytest.mark.parametrize(
    ("old", "new", "error"),
    [
        ('visual_artists = ["Visual One"]', "", "credit each visual group member"),
        (
            'visual_artists = ["Visual One"]',
            'visual_artists = ["Visual Two"]',
            "match visual_artists",
        ),
        ('["Visual One"]', '["Unknown"]', "distinct visual group members"),
        ('["Visual One"]', '["Visual One", "Visual One"]', "distinct visual group members"),
        ("Picked by Visual One:", "Picked by Visual Two:", "solo visual pick"),
        ("Picked by Visual One:", "Picked by the group:", "solo visual pick"),
        ("Picked by Member Two:", "Picked by Member One:", "cannot pick their own"),
    ],
)
def test_solo_visual_credit_rules(tmp_path: Path, old: str, new: str, error: str) -> None:
    files = solo_fixture(tmp_path)
    assert any(error in msg for msg in problems_after(tmp_path, files["track"], old, new))
