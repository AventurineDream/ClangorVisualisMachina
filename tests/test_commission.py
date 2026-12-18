"""Commission wizard checks: themed TUI, plain-language copy, mouse/PTY, and Spec v2 prompts."""

from __future__ import annotations

import fcntl
import json
import os
import pty
import re
import shutil
import struct
import termios
import threading
from pathlib import Path

import pytest

from clangor_visualis_machina.cli import main
from clangor_visualis_machina.commission import (
    Choice,
    _mouse_commission_key,
    _rank,
    apply_commission_key,
    commission_action_bar,
    compose_commission,
    new_commission_state,
    rendered_prompt,
    run_commission,
)
from clangor_visualis_machina.library import LibraryState, action_bar, apply_library_key
from clangor_visualis_machina.paint import render_ansi, render_plain
from clangor_visualis_machina.palette import builtin_palettes
from clangor_visualis_machina.releases import parse_index
from clangor_visualis_machina.themes import THEMES, theme_palette
from clangor_visualis_machina.tty import MouseEvent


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
    assert "everyday words" in output
    menu = output.split("3. Release format\n")[1].split("Target harness")[0]
    assert menu.splitlines()[1:5] == [
        "  1. EP · Short record — 2-5 tracks · 20-30 min",
        "  2. LP · Full album (recommended) — 2-10 tracks · 30-44 min",
        "  3. 2LP · Double album — 4-20 tracks · 44-88 min",
        "  4. Local test · 1-track practice run — 1 track · test folder only",
    ]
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
    assert "Commission" in [b.label for _, _, b in action_bar(state, 130, "truecolor")]
    assert apply_library_key(state, "G", count=10) == "stay"
    assert state.selected == 9


def test_new_commission_can_search_and_print_with_published_ids_reserved(
    tmp_path, monkeypatch, capsys
):
    repository = Path(__file__).resolve().parents[1]
    root = tmp_path
    data = json.loads((repository / "catalog-index.json").read_text())
    # Keep the published-only reservation independent of catalog and checkout growth.
    data["albums"] = data["albums"][:1]
    data["albums"][0].update(band_id="B-05", visual_group_id="V-05")
    index = parse_index(json.dumps(data).encode())
    (root / "prompts").mkdir()
    (root / "prompts/school.md").write_text((repository / "prompts/school.md").read_text())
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


@pytest.mark.parametrize("theme", THEMES, ids=tuple(t.key for t in THEMES))
def test_commission_tui_matches_every_library_theme_and_no_color(monkeypatch, theme) -> None:
    """Every commission screen wears the active theme's chrome and honors no-color."""
    root = Path(__file__).resolve().parents[1]
    index = parse_index((root / "catalog-index.json").read_bytes())
    monkeypatch.setattr("clangor_visualis_machina.commission.load_catalog", lambda: index)
    state = new_commission_state(root, pause_on_finish=True)
    frame = theme.chrome.frame

    rows = compose_commission(state, 100, 26, theme.palette)
    text = render_plain(rows)
    assert "WATCH MUSIC · COMMISSION AN ALBUM" in text
    assert frame[0] in text and frame[3] in text
    if theme.chrome.ornament:
        assert theme.chrome.ornament in text.splitlines()[0]
    ansi = render_ansi(rows, "truecolor")
    red, green, blue = (int(theme.palette.background[i : i + 2], 16) for i in (1, 3, 5))
    assert f"48;2;{red};{green};{blue}m" in ansi

    no_color_rows = compose_commission(state, 100, 26, theme.palette, color_mode="none")
    plain = render_plain(no_color_rows)
    assert "+---" in plain and "╔" not in plain and "┏" not in plain
    assert not re.search(r"\x1b\[", render_ansi(no_color_rows, "none"))


def test_commission_tui_explains_seeds_and_directions_in_plain_language(monkeypatch) -> None:
    """Seed, musical direction, visual direction, and glossary screens explain jargon plainly."""
    root = Path(__file__).resolve().parents[1]
    index = parse_index((root / "catalog-index.json").read_bytes())
    monkeypatch.setattr("clangor_visualis_machina.commission.load_catalog", lambda: index)
    palette = theme_palette("botanical")
    state = new_commission_state(root)

    # Highlighting '+ Invent a new band' explains what a seed is before asking for one.
    state.focus = len(state.catalog.band_options) - 1
    band_new_screen = render_plain(compose_commission(state, 100, 26, palette))
    assert "Invent a New Band" in band_new_screen
    assert "starting spark" in band_new_screen

    # Entering band_seed shows plain-language explanation, instrumental guidance, and examples.
    apply_commission_key(state, "enter")
    assert state.step == "band_seed"
    seed_screen = render_plain(compose_commission(state, 100, 26, palette))
    assert "WHAT IS A BAND SEED?" in seed_screen
    assert "EXAMPLES YOU CAN TRY" in seed_screen
    assert "Surprise me" in seed_screen

    # Step forward to musical direction and check everyday-language guidance + skip button.
    for key in ("enter", "enter", "enter", "enter", "enter", "enter"):
        apply_commission_key(state, key)
    assert state.step == "direction"
    direction_screen = render_plain(compose_commission(state, 100, 26, palette))
    assert "IDEAS FOR MUSICAL DIRECTION" in direction_screen
    assert "No music-theory terms needed" in direction_screen
    assert "Skip (band decides)" in [
        b.label for _, _, b in commission_action_bar(state, 100, "truecolor")
    ]

    # Step forward to visual direction and check visual explanation + glossary help.
    apply_commission_key(state, "enter")
    assert state.step == "visual_direction"
    visual_screen = render_plain(compose_commission(state, 100, 26, palette))
    assert "IDEAS FOR VISUAL DIRECTION" in visual_screen
    assert "Skip (artists decide)" in [
        b.label for _, _, b in commission_action_bar(state, 100, "truecolor")
    ]

    apply_commission_key(state, "enter")
    assert state.step == "summary"
    apply_commission_key(state, "?")
    assert state.show_help
    help_screen = render_plain(compose_commission(state, 100, 26, palette))
    assert "PLAIN-ENGLISH GLOSSARY" in help_screen
    assert "You don't need any terminal or music-theory experience" in help_screen


def test_commission_mouse_clicks_inspect_choose_edit_text_and_jump_steps(monkeypatch) -> None:
    """Newcomers can click options to inspect them, click again to pick, and click buttons."""
    root = Path(__file__).resolve().parents[1]
    index = parse_index((root / "catalog-index.json").read_bytes())
    monkeypatch.setattr("clangor_visualis_machina.commission.load_catalog", lambda: index)
    palette = builtin_palettes()[0]
    state = new_commission_state(root)

    hits: list = []
    compose_commission(state, 100, 26, palette, hits=hits)
    option_hits = [h for h in hits if h[3][0] == "option"]
    # First click on band #2 highlights it so its bio/instruments appear; second click chooses it.
    row2, start2, _end2, _ = option_hits[1]
    assert _mouse_commission_key(MouseEvent(0, start2 + 3, row2, True), hits, state) is None
    assert state.focus == 1
    second_card = render_plain(compose_commission(state, 100, 26, palette))
    assert "Drowning Collective" in second_card
    assert _mouse_commission_key(MouseEvent(0, start2 + 3, row2, True), hits, state) == "enter"
    apply_commission_key(state, "enter")
    assert state.step == "group"
    assert state.band == "B-02"

    # Clicking step 1 in the top progress bar jumps back to Band without losing selection.
    hits.clear()
    compose_commission(state, 100, 26, palette, hits=hits)
    step1_hit = next(h for h in hits if h[3] == ("step", 0))
    assert (
        _mouse_commission_key(MouseEvent(0, step1_hit[1] + 2, step1_hit[0], True), hits, state)
        is None
    )
    assert state.step == "band"
    assert state.focus == 1

    # Advance to Musical direction, type text, edit with cursor keys, and click Clear text button.
    for _ in range(5):
        apply_commission_key(state, "enter")
    assert state.step == "direction"
    for ch in "Warm groove":
        apply_commission_key(state, ch)
    for _ in range(6):
        apply_commission_key(state, "left")
    for ch in "bass ":
        apply_commission_key(state, ch)
    assert state.text_draft == "Warm bass groove"

    hits.clear()
    compose_commission(state, 100, 26, palette, hits=hits)
    clear_btn = next(h for h in hits if h[3] == ("key", "clear"))
    key = _mouse_commission_key(MouseEvent(0, clear_btn[1] + 1, clear_btn[0], True), hits, state)
    assert key == "clear"
    apply_commission_key(state, key)
    assert state.text_draft == ""


def test_cli_theme_flag_before_or_after_commission_reaches_runner(monkeypatch) -> None:
    """`cvm --theme dollhouse commission` and `cvm commission --theme` both forward the theme."""
    seen: list[tuple[str, str]] = []
    monkeypatch.setattr("sys.stdin.isatty", lambda: True)
    monkeypatch.setattr("sys.stdout.isatty", lambda: True)

    def fake_run(_root, palette, mode, **_kwargs):
        seen.append((palette.name, mode))
        return 0

    monkeypatch.setattr("clangor_visualis_machina.commission.run_commission", fake_run)
    assert main(["--theme", "dollhouse", "--no-color", "commission"]) == 0
    assert main(["commission", "--theme", "steampunk", "--no-color"]) == 0
    assert seen == [("dollhouse", "none"), ("steampunk", "none")]


def test_commission_pty_walkthrough_switches_theme_and_saves_prompt(
    monkeypatch, tmp_path: Path
) -> None:
    """Over a real PTY: T changes theme, arrow/Enter steps through, and S saves a valid prompt."""
    root = Path(__file__).resolve().parents[1]
    index = parse_index((root / "catalog-index.json").read_bytes())
    monkeypatch.setattr("clangor_visualis_machina.commission.load_catalog", lambda: index)
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    monkeypatch.setenv("TERM", "xterm-256color")
    saved_file = tmp_path / "my-commission.md"

    master, slave = pty.openpty()
    fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 26, 100, 0, 0))
    output = bytearray()
    steps = [
        (b"Who will play the music?", b"T"),
        (b"Theme: steampunk", b"\r"),
        (b"Who will paint the moving visuals?", b"\r"),
        (b"How long should the record be?", b"\x1b[A\r"),
        (b"Which AI app will make this album?", b"\r"),
        (b"Which AI model are you using?", b"\r"),
        (b"Musical direction", b"Warm evening basslines\r"),
        (b"Earlier album feedback", b"\r"),
        (b"Visual direction", b"Amber lanterns on dark water\r"),
        (b"Earlier visual feedback", b"\r"),
        (b"Review & copy your commission", b"s"),
        (b"Save commission prompt to a file", b""),
    ]

    def drain() -> None:
        sent_save = False
        while True:
            try:
                output.extend(os.read(master, 65536))
            except OSError:
                return
            if steps and steps[0][0] in output:
                _cue, payload = steps.pop(0)
                del output[:]
                if payload:
                    os.write(master, payload)
                elif not sent_save:
                    sent_save = True
                    # Clear suggested filename with Home + Delete or send custom path after Clear.
                    os.write(master, ("\x7f" * 60 + str(saved_file) + "\r").encode())
            elif sent_save and b"Saved commission prompt" in output:
                del output[:]
                os.write(master, b"\r")
                sent_save = False

    reader = threading.Thread(target=drain, daemon=True)
    reader.start()
    watchdog = threading.Timer(6.0, lambda: os.write(master, b"q"))
    watchdog.start()
    try:
        with (
            open(slave, "rb", buffering=0, closefd=False) as tty_in,
            open(slave, "w", encoding="utf-8", closefd=False) as tty_out,
        ):
            assert (
                run_commission(
                    root,
                    builtin_palettes()[0],
                    "truecolor",
                    input_stream=tty_in,
                    output_stream=tty_out,
                )
                == 0
            )
    finally:
        watchdog.cancel()
        os.close(slave)
        reader.join(timeout=2)
        os.close(master)

    assert not steps
    prompt_text = saved_file.read_text(encoding="utf-8")
    assert "BAND: B-01" in prompt_text
    assert "SCOPE: EP" in prompt_text
    assert "DIRECTION: Warm evening basslines" in prompt_text
    assert "VISUAL DIRECTION: Amber lanterns on dark water" in prompt_text
    saved_prefs = json.loads(
        (tmp_path / "data" / "clangor-visualis-machina" / "library.json").read_text()
    )
    assert saved_prefs["theme"] == "steampunk"
    assert "# ClangorVisualisMachina" in rendered_prompt(new_commission_state(root))
