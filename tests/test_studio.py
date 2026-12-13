import json
import shutil
from dataclasses import replace

import numpy as np
import pytest

from clangor_visualis_machina.cli import main
from clangor_visualis_machina.studio.instruments import synthesize
from clangor_visualis_machina.studio.render import _intro, score_payload
from clangor_visualis_machina.studio.score import Note, PerformanceScore
from clangor_visualis_machina.viz.preview import main as preview
from clangor_visualis_machina.viz.score import Score


@pytest.mark.parametrize("instrument", ["piano", "violin", "tenor-sax", "sub-bass"])
def test_performed_notes_have_deterministic_expression(instrument):
    note = Note("Player", instrument, 0, 0.55)
    dry = synthesize(note, np.random.default_rng(3), 10)
    repeated = synthesize(note, np.random.default_rng(3), 10)
    expressed = synthesize(
        replace(note, vibrato_depth=0.7, bite_to=0.9), np.random.default_rng(3), 10
    )
    assert np.array_equal(dry, repeated)
    assert not np.allclose(dry, expressed)


def test_winds_have_distinct_spectra():
    spectra = []
    for instrument in ["tenor-sax", "baritone-sax", "clarinet", "flute"]:
        note = Note("Player", instrument, 0, 0.6)
        voice = synthesize(note, np.random.default_rng(3), 10)
        spectrum = np.abs(np.fft.rfft(voice))
        spectra.append(spectrum / np.linalg.norm(spectrum))
    assert all(
        np.linalg.norm(left - right) > 0.15
        for i, left in enumerate(spectra)
        for right in spectra[i + 1 :]
    )


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg required for MP3 encoding")
def test_cli_deterministically_renders_master_and_stage_score(tmp_path):
    performance = tmp_path / "performance"
    performance.mkdir()
    (performance / "01.toml").write_text(
        """title = "Studio test"
duration = 5
seed = 13

[[notes]]
member = "Iris"
instrument = "piano"
voice = "right"
time = 0.1
duration = 3.5
articulation = "staccato"
velocity = 0.05
midi = 64

[[notes]]
member = "Mica"
instrument = "sub-bass"
time = 0.2
duration = 4.5
midi = 42
velocity = 0.05

[[notes]]
member = "Pax"
instrument = "drums"
time = 0.8
duration = 0.4
midi = 35
velocity = 0.05
""",
        encoding="utf-8",
    )
    outputs = [tmp_path / "first", tmp_path / "second"]
    for output in outputs:
        assert main(["render", str(tmp_path), "--output", str(output)]) == 0

    for filename in ("01.mp3", "01.score.json", "audio-qa.json"):
        assert (outputs[0] / filename).read_bytes() == (outputs[1] / filename).read_bytes()

    [audit] = json.loads((outputs[0] / "audio-qa.json").read_text())
    assert audit["lufs"] == pytest.approx(-16, abs=0.15)
    assert audit["true_peak"] <= -1.2
    assert audit["member_rms"]["Pax"] > 0

    stage_score = Score.from_payload(json.loads((outputs[0] / "01.score.json").read_text()))
    assert len(stage_score.sounding("Iris", 0.4)) == 1
    assert not len(stage_score.sounding("Iris", 2.0))
    assert stage_score.level("drums", 0.9, kind="kick", voice="Pax") > 0
    image = tmp_path / "preview.png"
    assert (
        preview(
            [
                "generic",
                "1",
                "--rendered",
                str(outputs[0]),
                "--size",
                "30x10",
                "--out",
                str(image),
            ]
        )
        == 0
    )
    assert image.read_bytes().startswith(b"\x89PNG")


def test_round_three_snippets_fit_the_commission_limits():
    from pathlib import Path

    source = Path(__file__).resolve().parents[1] / "prompts" / "round-3-review-snippets.md"
    reviews = [
        line.split("|")[2].strip()
        for line in source.read_text().splitlines()
        if line.startswith(("| B-0", "| V-0"))
    ]
    assert len(reviews) == 8
    assert all(review.startswith("A-03: ") and len(review[6:]) <= 220 for review in reviews)


def test_intro_distinguishes_performed_articulation():
    note = Note("Player", "violin", 0, 2)
    legato = PerformanceScore("Long bow", 3, (note,))
    staccato = replace(legato, notes=(replace(note, articulation="staccato"),))
    assert _intro(legato) != _intro(staccato)


def test_harmonic_sidecar_exports_the_performed_pitch():
    note = Note("Player", "violin", 0, 0.5, midi=60, articulation="harmonic")
    score = Score.from_payload(score_payload(PerformanceScore("Harmonic", 1, (note,))))
    assert score.sounding("Player", 0.2)["midi"].tolist() == [72]


def test_a_declared_key_reaches_the_native_score_for_play_along():
    note = Note("Player", "violin", 0, 0.5, midi=62)
    payload = score_payload(PerformanceScore("Keyed", 1, (note,), key="D dorian"))
    assert payload["key"] == {"name": "D dorian"}
    assert "key" not in score_payload(PerformanceScore("Unkeyed", 1, (note,)))
    with pytest.raises(ValueError, match="tonic and mode"):
        PerformanceScore("Bad", 1, (note,), key="somewhere nice")
