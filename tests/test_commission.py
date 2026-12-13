"""Commission wizard checks: release formats, model search, and next-ID reservation."""

from pathlib import Path

import pytest

from clangor_visualis_machina.cli import main
from clangor_visualis_machina.commission import Choice, _rank
from clangor_visualis_machina.library import LibraryState, apply_library_key
from clangor_visualis_machina.releases import parse_index


@pytest.mark.parametrize(
    ("format_choice", "scope", "model_inputs", "model"),
    [
        ("1", "EP", ["openai/codex"], "openai/codex"),
        ("", "LP", ["opus", "1"], "anthropic/claude-opus-5-5"),
        ("3", "2LP", ["gemini", "1"], "google/gemini-2.5-pro"),
    ],
)
def test_wizard_fills_spec_v2_prompt_and_saves(
    tmp_path, monkeypatch, capsys, format_choice, scope, model_inputs, model
):
    root = Path(__file__).resolve().parents[1]
    index = parse_index((root / "catalog-index.json").read_bytes())
    monkeypatch.setattr("clangor_visualis_machina.commission.load_catalog", lambda: index)
    path = tmp_path / "commission.md"
    answers = iter(
        [
            "1",
            "",
            format_choice,
            "2",
            *model_inputs,
            r"More bass with a \\ slide.",
            "",
            "More teal and amber.",
            "",
            "s",
            str(path),
        ]
    )
    monkeypatch.setattr("builtins.input", lambda *_: next(answers))
    assert main(["commission", "--root", str(root)]) == 0
    prompt = path.read_text()
    assert "BAND: B-01" in prompt
    assert "VISUAL GROUP: V-01" in prompt
    assert "ALBUM: A-05" in prompt
    assert f"SCOPE: {scope}\n" in prompt
    output = capsys.readouterr().out
    assert "Review previous work (optional)" in output
    menu = output.split("3. Release format\n")[1].split("Target harness")[0]
    assert menu.splitlines()[:4] == ["  1. EP", "  2. LP", "  3. 2LP", "  4. Local test"]
    assert f"MODEL: {model}\n" in prompt
    assert "VISUAL DIRECTION: More teal and amber." in prompt
    assert "# Coupon Seance" in prompt
    assert "[provenance]" in prompt
    assert "HARNESS: Codex CLI" in prompt


def test_band_picker_matches_misspellings_and_hotkey_keeps_end():
    assert (
        _rank("chaneler", [Choice("first", "Chandelier"), Choice("second", "Nurse")])[0].value
        == "first"
    )
    state = LibraryState()
    assert apply_library_key(state, "N", count=10) == "commission"
    assert apply_library_key(state, "G", count=10) == "stay"
    assert state.selected == 9


def test_new_commission_can_search_and_print_with_published_ids_reserved(
    tmp_path, monkeypatch, capsys
):
    import json

    repository = Path(__file__).resolve().parents[1]
    root = tmp_path
    data = json.loads((repository / "catalog-index.json").read_text())
    # Keep the published-only reservation independent of catalog and checkout growth.
    data["albums"] = data["albums"][:1]
    data["albums"][0].update(band_id="B-05", visual_group_id="V-05")
    index = parse_index(json.dumps(data).encode())
    (root / "prompts").mkdir()
    (root / "prompts/swarm.md").write_text((repository / "prompts/swarm.md").read_text())
    monkeypatch.setattr("clangor_visualis_machina.commission.load_catalog", lambda: index)
    answers = iter(["new band", "1", "New music", "", "New visuals", "", "2", "", "", "", "p"])
    monkeypatch.setattr("builtins.input", lambda *_: next(answers))
    assert main(["commission", "--root", str(root)]) == 0
    prompt = capsys.readouterr().out
    assert "BAND: NEW B-06" in prompt
    assert "VISUAL GROUP: NEW V-06" in prompt
    assert "MODEL: Identify your actual provider/model" in prompt
    assert "BAND SEED: New music" in prompt


def test_test_commission_uses_local_paths_and_reserves_checkout_ids(tmp_path, monkeypatch, capsys):
    import shutil

    root = Path(__file__).resolve().parents[1]
    index = parse_index((root / "catalog-index.json").read_bytes())
    monkeypatch.setattr("clangor_visualis_machina.commission.load_catalog", lambda: index)
    for folder in ("bands", "visual-groups", "prompts"):
        shutil.copytree(root / folder, tmp_path / folder)
    (tmp_path / "albums/B-01-coupon-seance/A-04-local").mkdir(parents=True)
    band = next((tmp_path / "bands").glob("B-01-*.md"))
    band.write_text(band.read_text() + "\n| A-05 | An unreleased album |\n")
    answers = iter(["1", "", "4", "2", "", "", "", "", "", "p"])
    monkeypatch.setattr("builtins.input", lambda *_: next(answers))
    assert main(["commission", "--root", str(tmp_path)]) == 0
    prompt = capsys.readouterr().out
    assert "ALBUM: A-06" in prompt
    assert "SCOPE: test" in prompt
    assert "File: docs/spec/worked-test/" in prompt
    assert "File: albums/" not in prompt


def test_commission_edits_answers_before_copying_to_agent(monkeypatch, capsys):
    from clangor_visualis_machina.commission import main as commission

    root = Path(__file__).resolve().parents[1]
    index = parse_index((root / "catalog-index.json").read_bytes())
    monkeypatch.setattr("clangor_visualis_machina.commission.load_catalog", lambda: index)
    copied = []
    prompts = []

    def copy(prompt):
        copied.append(prompt)
        return True

    monkeypatch.setattr("clangor_visualis_machina.commission._clipboard", copy)
    answers = iter(
        [
            "1",
            "",
            "",
            "2",
            "",
            "Old direction",
            "",
            "Keep these colors",
            "",
            "e",
            "6",
            "New direction",
            "e",
            "3",
            "1",
            "e",
            "",
            "",
            "",
        ]
    )

    def answer(prompt):
        prompts.append(prompt)
        return next(answers)

    monkeypatch.setattr("builtins.input", answer)
    assert commission(["--root", str(root)], pause_on_finish=True) == 0
    assert len(copied) == 1
    assert "DIRECTION: New direction" in copied[0]
    assert "Old direction" not in copied[0]
    assert "VISUAL DIRECTION: Keep these colors" in copied[0]
    assert "SCOPE: EP" in copied[0]
    assert "Prompt copied. Paste it into your agent and send it." in capsys.readouterr().out
    assert prompts[-1] == "Press Enter to return to the library."
