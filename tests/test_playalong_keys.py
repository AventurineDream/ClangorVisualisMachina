"""Play-along's computer keyboard map and each movement's key for key lock."""

from __future__ import annotations

import numpy as np
import pytest

from clangor_visualis_machina.playalong.keyboard import (
    NOTE_KEYS,
    control_for,
    instrument_for,
    note_for,
    note_name,
)
from clangor_visualis_machina.playalong.keys import (
    CURATED,
    estimate_key,
    key_from_classes,
    parse_key,
    resolve_key,
)
from clangor_visualis_machina.viz.score import Score, normalize_track


def test_home_row_plays_c_to_c_and_the_row_above_plays_the_sharps() -> None:
    naturals = [note_for(key).semitone for key in "asdfjkl;"]
    sharps = [note_for(key).semitone for key in "weiop"]
    assert naturals == [0, 2, 4, 5, 7, 9, 11, 12]
    assert sharps == [1, 3, 6, 8, 10]
    # g and h rest between the two groups of black keys, as on a piano.
    assert note_for("g") is None and note_for("h") is None
    assert [semitone for _, semitone in NOTE_KEYS] == list(range(13))


def test_shift_accents_a_note_in_every_input_form() -> None:
    assert note_for("A") == note_for("a", shift=True)
    assert note_for("A").accent and note_for("A").key == "a"
    assert note_for(":").key == ";" and note_for(":").accent
    assert not note_for("a").accent


def test_numbers_choose_instruments_and_punctuation_shapes_sound() -> None:
    assert [instrument_for(key) for key in "12345"] == [0, 1, 2, 3, 4]
    assert instrument_for("!") == 0 and instrument_for("%") == 4
    assert instrument_for("6") is None
    controls = {key: control_for(key) for key in ",.-=[]'/\\0?"}
    assert controls == {
        ",": "octave_down",
        ".": "octave_up",
        "-": "softer",
        "=": "louder",
        "[": "darker",
        "]": "brighter",
        "'": "sustain",
        "/": "vibrato",
        "\\": "space",
        "0": "key_lock",
        "?": "help",
    }
    # A held Shift never turns a control into nothing.
    assert control_for("<") == "octave_down" and control_for("}") == "brighter"
    assert control_for("backspace") == "silence"
    assert note_name(60) == "C4" and note_name(54) == "F♯3"
    assert note_name(54, ascii_only=True) == "F#3"


@pytest.mark.parametrize(
    ("text", "tonic", "classes", "label"),
    [
        ("D dorian", 2, {2, 4, 5, 7, 9, 11, 0}, "D dorian"),
        ("F# minor", 6, {6, 8, 9, 11, 1, 2, 4}, "F♯ minor"),
        ("E-flat Dorian", 3, {3, 5, 6, 8, 10, 0, 1}, "E♭ dorian"),
        ("Db major", 1, {1, 3, 5, 6, 8, 10, 0}, "D♭ major"),
        ("A", 9, {9, 11, 1, 2, 4, 6, 8}, "A major"),
    ],
)
def test_declared_key_names_parse(text: str, tonic: int, classes: set[int], label: str) -> None:
    key = parse_key(text)
    assert key is not None
    assert key.tonic == tonic and key.pitch_classes == frozenset(classes)
    assert key.label == label and key.source == "declared"


def test_compound_key_allows_both_modes_and_nonsense_is_refused() -> None:
    key = parse_key("G major / borrowed minor")
    assert key is not None and key.tonic == 7
    assert {10, 3}.issubset(key.pitch_classes)  # B♭ and E♭ from G minor
    assert parse_key("no key at all") is None
    assert parse_key("H mixolydian") is None


def test_snap_moves_to_the_nearest_allowed_note_preferring_above() -> None:
    key = parse_key("C major")
    assert key is not None
    assert key.nearest(61) == 62  # C♯ is equally near C and D: up wins
    assert key.nearest(66) == 67
    assert key.nearest(64) == 64
    assert key.contains(72) and not key.contains(73)


def test_stored_root_and_classes_build_a_key_that_always_holds_its_tonic() -> None:
    key = key_from_classes(62, "dorian", [])
    assert key.tonic == 2 and key.pitch_classes == parse_key("D dorian").pitch_classes
    sparse = key_from_classes(9, "minor", [0, 4])
    assert sparse.pitch_classes == frozenset({9, 0, 4})


def _score(notes: list[tuple[float, float, int]], part: str = "keys") -> Score:
    events = [
        {"part": part, "time": t, "duration": d, "midi": m, "velocity": 0.8} for t, d, m in notes
    ]
    payload = normalize_track("studio", {"events": events, "duration": 60.0})
    return Score.from_payload(payload)


def test_estimate_reads_the_collection_and_tonic_from_a_scored_movement() -> None:
    # A D dorian line with a D bass: the white keys, leaning on D and A.
    line = [62, 64, 65, 67, 69, 71, 72, 74, 69, 65, 62]
    notes = [(i * 0.5, 0.5, midi) for i, midi in enumerate(line * 4)]
    notes += [(i * 2.0, 2.0, 38) for i in range(10)] + [(i * 2.0 + 1, 1.0, 45) for i in range(10)]
    key = estimate_key(_score(notes))
    assert key is not None and key.source == "estimated"
    assert key.tonic == 2 and key.pitch_classes == parse_key("D dorian").pitch_classes


def test_estimate_refuses_chromatic_or_unpitched_material() -> None:
    chromatic = [(i * 0.25, 0.25, 60 + i % 12) for i in range(96)]
    assert estimate_key(_score(chromatic)) is None
    drums = [(i * 0.25, 0.1, 36 + i % 12) for i in range(96)]
    assert estimate_key(_score(drums, part="drums")) is None


def test_resolve_prefers_declared_then_curated_then_estimate() -> None:
    empty = _score([])
    declared = resolve_key({"name": "Bb major"}, empty)
    assert declared is not None and declared.label == "B♭ major"
    rooted = resolve_key({"root": 7, "mode": "mixolydian", "pitch_classes": []}, empty)
    assert rooted is not None and rooted.label == "G mixolydian"
    curated = resolve_key(None, empty, curated="D dorian")
    assert curated is not None and curated.source == "curated"
    assert resolve_key(None, empty) is None


def test_declared_key_keeps_the_colors_the_band_leans_on() -> None:
    # C major with a strong B♭: a mixolydian color the band itself plays.
    notes = [(i * 0.5, 0.5, midi) for i, midi in enumerate([60, 64, 67, 70, 72, 70] * 8)]
    key = resolve_key({"name": "C major"}, _score(notes))
    assert key is not None and 10 in key.colors and key.contains(70)


def test_saturn_movements_have_reviewed_keys_or_none() -> None:
    saturn = CURATED["coupon-seance-saturn.html.gz"]
    assert len(saturn) == 7
    for name in saturn:
        assert name is None or parse_key(name) is not None


def test_a_published_studio_album_plays_along_in_its_track_doc_keys() -> None:
    """Every Path Leans Closer's archive predates score keys; its reviewed keys follow the docs."""
    import tomllib
    from pathlib import Path

    album = Path(__file__).resolve().parents[1] / "albums/B-05-velvet-acacia"
    album = album / "A-01-every-path-leans-closer"
    keys = [
        tomllib.loads(path.read_text(encoding="utf-8").split("```toml\n")[1].split("```")[0])[
            "track"
        ]["key"]
        for path in sorted((album / "tracks").glob("*.md"))
    ]
    assert list(CURATED["velvet-acacia-every-path-leans-closer.html.gz"]) == keys
    assert all(parse_key(key) is not None for key in keys)


def test_score_payload_carries_only_a_declared_key() -> None:
    plain = normalize_track("studio", {"events": [], "duration": 1.0})
    assert "key" not in plain
    named = normalize_track("studio", {"events": [], "duration": 1.0, "key": " A dorian "})
    assert named["key"] == {"name": "A dorian"}
    rooted = normalize_track(
        "studio",
        {"events": [], "duration": 1.0, "root": 62, "mode": "dorian", "allowed_pitch_classes": [2]},
    )
    assert rooted["key"] == {"root": 2, "mode": "dorian", "pitch_classes": [2]}
    assert np.isfinite(rooted["duration"])
