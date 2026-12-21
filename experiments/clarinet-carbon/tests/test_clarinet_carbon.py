"""Unit and acoustic verification tests for experiments/clarinet-carbon."""

from __future__ import annotations

import sys
import wave
from pathlib import Path

import numpy as np
import pytest

EXPERIMENT_DIR = Path(__file__).resolve().parents[1]
if str(EXPERIMENT_DIR) not in sys.path:
    sys.path.insert(0, str(EXPERIMENT_DIR))

import clarinet_carbon as cc  # noqa: E402
from clarinet_carbon import cli as cc_cli  # noqa: E402
from clarinet_carbon import qa as cc_qa  # noqa: E402


def test_adapter_parses_beats_seconds_and_breath_forms() -> None:
    """Verify beat/second timing conversion, legato shorthand, and breath normalization."""
    score = cc.parse_score_text(
        "\n".join(
            [
                'title = "Adapter check"',
                "tempo = 120",
                "seed = 42",
                "[[notes]]",
                "midi = 55",
                "beat = 0.0",
                "beats = 1.0",
                "velocity = 0.5",
                "breath = [0.2, 0.8, 0.6]",
                "[[notes]]",
                "midi = 69",
                "time = 0.5",
                "duration = 0.6",
                "velocity = 0.7",
                "legato = true",
                "breath = [[0.0, 0.5], [1.0, 0.9]]",
            ]
        )
    )
    assert score.title == "Adapter check"
    assert len(score.notes) == 2
    assert score.notes[0].onset_seconds == pytest.approx(0.0)
    assert score.notes[0].duration_seconds == pytest.approx(0.5)
    assert score.notes[1].articulation == "legato"
    assert score.notes[0].breath_curve == ((0.0, 0.2), (0.5, 0.8), (1.0, 0.6))


@pytest.mark.parametrize(
    ("bad_toml", "match"),
    [
        ("notes = [{ midi = 42, time = 0.0, duration = 0.5 }]", "outside Bb clarinet range"),
        ("notes = [{ midi = 95, time = 0.0, duration = 0.5 }]", "outside Bb clarinet range"),
        ("notes = [{ midi = 60, time = 0.0, beat = 0.0, duration = 0.5 }]", "exactly one of"),
        (
            "notes = [{ midi = 60, time = 0.0, duration = 1.0 }, "
            "{ midi = 62, time = 0.5, duration = 0.5 }]",
            "overlap",
        ),
        (
            "notes = [{ midi = 60, time = 0.0, duration = 0.5, "
            "breath = [[0.6, 0.5], [0.2, 0.8]] }]",
            "non-decreasing",
        ),
        ("unknown_key = 1\nnotes = [{ midi = 60, time = 0.0, duration = 0.5 }]", "unknown score"),
    ],
)
def test_adapter_rejects_invalid_inputs(bad_toml: str, match: str) -> None:
    """Reject out-of-range pitches, overlaps, ambiguous timing, and unknown fields."""
    with pytest.raises(ValueError, match=match):
        cc.parse_score_text(bad_toml)


def test_deterministic_double_render_and_pcm16_export(tmp_path: Path) -> None:
    """Ensure identical seeds render bit-exact waveforms and valid 16-bit mono WAVs."""
    score = cc.load_score(EXPERIMENT_DIR / "scores" / "05_middle_medium.toml")
    first = cc.synthesize_score(score)
    second = cc.synthesize_score(score)
    assert np.array_equal(first, second)

    wav_path = tmp_path / "middle_medium.wav"
    cc_cli.write_wav_pcm16(wav_path, first, score.sample_rate)
    with wave.open(str(wav_path), "rb") as wf:
        assert wf.getnchannels() == 1
        assert wf.getsampwidth() == 2
        assert wf.getframerate() == 44_100
        assert wf.getnframes() == len(first)


def test_registers_and_dynamics_pitch_monotonicity_and_odd_harmonics() -> None:
    """Verify pitch stability, dynamic ordering, headroom, and odd-harmonic core."""
    groups = [
        ("01_low_soft.toml", "02_low_medium.toml", "03_low_loud.toml"),
        ("04_middle_soft.toml", "05_middle_medium.toml", "06_middle_loud.toml"),
        ("07_high_soft.toml", "08_high_medium.toml", "09_high_loud.toml"),
    ]
    for soft_name, med_name, loud_name in groups:
        reports = []
        for fname in (soft_name, med_name, loud_name):
            sc = cc.load_score(EXPERIMENT_DIR / "scores" / fname)
            wav = cc.synthesize_score(sc)
            rep = cc_qa.analyze_render(sc, wav)
            assert rep.non_finite_count == 0
            assert rep.clipped_count == 0
            assert rep.peak_linear < 0.95
            assert rep.tail_rms_dbfs < -85.0
            note_m = rep.notes[0]
            assert abs(note_m.cents_error) <= 10.0
            assert abs(note_m.drift_cents) <= 5.0
            reports.append(rep)

        r_soft, r_med, r_loud = (r.notes[0].rms_dbfs for r in reports)
        assert r_soft + 2.5 < r_med < r_loud - 2.0
        # Chalumeau and clarion maintain cylindrical odd-harmonic dominance (H3 > H2).
        if reports[1].notes[0].midi < 80:
            assert reports[1].notes[0].h3_rel_db > reports[1].notes[0].h2_rel_db + 6.0


def test_crescendo_tonguing_break_crossing_and_silence_release() -> None:
    """Verify swell range, tongued separation, break pitch lock, and silence decay."""
    # 1. Held crescendo swells > 10 dB across the note without clipping.
    sc_cresc = cc.load_score(EXPERIMENT_DIR / "scores" / "10_held_crescendo.toml")
    w_cresc = cc.synthesize_score(sc_cresc)
    rep_cresc = cc_qa.analyze_render(sc_cresc, w_cresc)
    assert rep_cresc.non_finite_count == 0 and rep_cresc.clipped_count == 0
    sr = sc_cresc.sample_rate
    early_rms = np.sqrt(np.mean(w_cresc[int(0.38 * sr) : int(0.68 * sr)] ** 2))
    peak_rms = np.sqrt(np.mean(w_cresc[int(3.10 * sr) : int(3.45 * sr)] ** 2))
    assert 20.0 * np.log10(peak_rms / max(early_rms, 1e-12)) > 10.0

    # 2. Repeated tonguing creates clear inter-note articulation dips.
    sc_tongue = cc.load_score(EXPERIMENT_DIR / "scores" / "11_repeated_tonguing.toml")
    w_tongue = cc.synthesize_score(sc_tongue)
    rep_tongue = cc_qa.analyze_render(sc_tongue, w_tongue)
    assert rep_tongue.non_finite_count == 0 and rep_tongue.clipped_count == 0
    n0_end = round((sc_tongue.notes[0].onset_seconds + sc_tongue.notes[0].duration_seconds) * sr)
    boundary_rms = np.sqrt(
        np.mean(w_tongue[n0_end - round(0.012 * sr) : n0_end + round(0.006 * sr)] ** 2)
    )
    mid_rms = np.sqrt(np.mean(w_tongue[n0_end - round(0.12 * sr) : n0_end - round(0.05 * sr)] ** 2))
    assert boundary_rms < 0.55 * mid_rms

    # 3. Register crossing locks onto both throat and 3x overblown clarion targets.
    sc_break = cc.load_score(EXPERIMENT_DIR / "scores" / "12_register_crossing.toml")
    w_break = cc.synthesize_score(sc_break)
    rep_break = cc_qa.analyze_render(sc_break, w_break)
    assert rep_break.non_finite_count == 0 and rep_break.clipped_count == 0
    assert len(rep_break.break_transitions) == 3
    for nm in rep_break.notes:
        assert abs(nm.cents_error) <= 12.0
    for bt in rep_break.break_transitions:
        if bt.to_midi >= 68.5:
            assert bt.settle_ms <= 20.0
            assert bt.subharmonic_rel_db < -20.0
        else:
            assert bt.settle_ms <= 120.0

    # 4. Release into silence decays cleanly below -60 dBFS and settles below -95 dBFS.
    sc_rel = cc.load_score(EXPERIMENT_DIR / "scores" / "13_release_into_silence.toml")
    w_rel = cc.synthesize_score(sc_rel)
    rep_rel = cc_qa.analyze_render(sc_rel, w_rel)
    assert rep_rel.tail_decay_to_minus60_ms <= 120.0
    assert rep_rel.tail_rms_dbfs <= -95.0
