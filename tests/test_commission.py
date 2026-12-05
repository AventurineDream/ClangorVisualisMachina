from pathlib import Path

from clangor_visualis_machina.cli import main
from clangor_visualis_machina.commission import Choice, _rank
from clangor_visualis_machina.library import LibraryState, apply_library_key
from clangor_visualis_machina.releases import parse_index


def test_wizard_fills_spec_v2_prompt_and_saves(tmp_path, monkeypatch):
    root = Path(__file__).resolve().parents[1]
    index = parse_index((root / "catalog-index.json").read_bytes())
    monkeypatch.setattr("clangor_visualis_machina.commission.load_catalog", lambda: index)
    path = tmp_path / "commission.md"
    answers = iter(
        [
            "1",
            "",
            "",
            "2",
            "openai/codex",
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
    assert "ALBUM: A-04" in prompt
    assert "MODEL: openai/codex" in prompt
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
