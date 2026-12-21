"""Automated acoustic, gesture, adapter, and replay tests for ``flute-carbon`` (#99)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

EXP_ROOT = Path(__file__).resolve().parents[1]
if str(EXP_ROOT) not in sys.path:
    sys.path.insert(0, str(EXP_ROOT))

from flute_carbon import (  # noqa: E402
    evaluate_render,
    load_score,
    parse_score_text,
    synthesize_score,
)
from flute_carbon.cli import SCORES_DIR, SUITE_SCORES, run_replay  # noqa: E402
from flute_carbon.winds import render_winds_backing  # noqa: E402


def test_minimal_low_context_score_renders_in_tune() -> None:
    """A three-field score (midi, beat, beats) plays cleanly without extra knobs."""
    score = load_score(SCORES_DIR / "05_low_context_minimal.toml")
    audio = synthesize_score(score)
    report = evaluate_render(score, audio)

    assert report.non_finite_count == 0
    assert report.clipped_count == 0
    assert report.peak_dbfs < -3.0
    assert abs(report.dc_offset) < 1e-3
    assert report.last_100ms_dbfs < -60.0
    for note_rep in report.notes:
        assert note_rep.cents_error is not None
        assert abs(note_rep.cents_error) <= 6.0
        assert note_rep.tonal_to_noise_db is not None
        assert note_rep.tonal_to_noise_db > 25.0


def test_pitch_stability_and_subharmonics_across_three_octaves() -> None:
    """Low (B3..A4), middle (D5..G5), and high (D6..C7) notes lock within 6 cents."""
    score = load_score(SCORES_DIR / "06_register_compass.toml")
    audio = synthesize_score(score)
    report = evaluate_render(score, audio)

    assert report.non_finite_count == 0
    assert report.clipped_count == 0
    for note_rep in report.notes:
        assert note_rep.cents_error is not None, f"MIDI {note_rep.midi} failed pitch lock"
        assert abs(note_rep.cents_error) <= 6.0, (
            f"MIDI {note_rep.midi} detuned by {note_rep.cents_error} cents"
        )
        if note_rep.drift_cents is not None:
            assert abs(note_rep.drift_cents) <= 4.0
        assert note_rep.subharmonic_rel_db is not None
        assert note_rep.subharmonic_rel_db < -35.0, (
            f"MIDI {note_rep.midi} leaked subharmonic ({note_rep.subharmonic_rel_db} dB)"
        )
        assert note_rep.h2_rel_db is not None and note_rep.h3_rel_db is not None
        assert note_rep.h2_rel_db > note_rep.h3_rel_db, (
            f"MIDI {note_rep.midi} lost flute H2 > H3 hierarchy"
        )


def test_air_to_tone_bifurcation_and_zero_breath_closure() -> None:
    """Breath=0 is silent, sub-threshold breath gives tube air, and higher breath locks tone."""
    silent_score = parse_score_text(
        """
        title = "Closed jet"
        [[notes]]
        midi = 62
        time = 0.0
        duration = 0.5
        breath = 0.0
        """
    )
    silent_audio = synthesize_score(silent_score)
    assert float(np.max(np.abs(silent_audio))) < 1e-9

    sub_score = parse_score_text(
        """
        title = "Sub-threshold breath air"
        [[notes]]
        midi = 62
        time = 0.0
        duration = 0.7
        velocity = 0.45
        breath = 0.12
        air = 0.55
        vibrato = 0.0
        """
    )
    soft_score = parse_score_text(
        """
        title = "Soft speaking tone"
        [[notes]]
        midi = 62
        time = 0.0
        duration = 0.7
        velocity = 0.55
        breath = 0.48
        air = 0.35
        vibrato = 0.0
        """
    )
    loud_score = parse_score_text(
        """
        title = "Strong speaking tone"
        [[notes]]
        midi = 62
        time = 0.0
        duration = 0.7
        velocity = 0.92
        breath = 0.94
        air = 0.35
        vibrato = 0.0
        """
    )

    sub_rep = evaluate_render(sub_score, synthesize_score(sub_score)).notes[0]
    soft_rep = evaluate_render(soft_score, synthesize_score(soft_score)).notes[0]
    loud_rep = evaluate_render(loud_score, synthesize_score(loud_score)).notes[0]

    # Sub-threshold breath produces audible pitched air without full limit-cycle tone.
    assert -68.0 < sub_rep.rms_dbfs < -35.0
    assert sub_rep.tonal_to_noise_db is not None
    assert soft_rep.tonal_to_noise_db is not None
    assert loud_rep.tonal_to_noise_db is not None
    assert soft_rep.tonal_to_noise_db > sub_rep.tonal_to_noise_db + 18.0
    assert sub_rep.rms_dbfs < soft_rep.rms_dbfs < loud_rep.rms_dbfs
    assert loud_rep.rms_dbfs - soft_rep.rms_dbfs > 4.5


def test_low_breathy_entry_condenses_from_air_to_tone() -> None:
    """Study 01 starts with breath-dominated low C4 air and blooms into steady tone."""
    score = load_score(SCORES_DIR / "01_low_breathy_entry.toml")
    audio = synthesize_score(score)
    sr = score.sample_rate
    report = evaluate_render(score, audio)

    assert report.non_finite_count == 0
    assert report.clipped_count == 0

    # Compare early sub-threshold air window (40..240 ms) vs settled tone (1.1..1.9 s).
    early = audio[round(0.04 * sr) : round(0.24 * sr)]
    settled = audio[round(1.10 * sr) : round(1.90 * sr)]
    early_rms = float(np.sqrt(np.mean(early * early)))
    settled_rms = float(np.sqrt(np.mean(settled * settled)))
    assert early_rms > 1e-5
    assert settled_rms > early_rms * 8.0
    assert report.notes[1].cents_error is not None
    assert abs(report.notes[1].cents_error) <= 6.0


def test_octave_slurs_and_unvented_single_tube_overblow() -> None:
    """Study 02 executes smooth octave slurs and physical overblowing on a D4 tube."""
    score = load_score(SCORES_DIR / "02_octave_changes.toml")
    audio = synthesize_score(score)
    report = evaluate_render(score, audio)

    assert report.non_finite_count == 0
    assert report.clipped_count == 0
    for idx, note_rep in enumerate(report.notes):
        assert note_rep.cents_error is not None
        tol = 10.0 if score.notes[idx].overblow_octave else 6.5
        assert abs(note_rep.cents_error) <= tol, (
            f"note {idx} off target {note_rep.target_hz} Hz by {note_rep.cents_error}c"
        )
        assert note_rep.boundary_step_ratio < 2.0

    # Last note is fixed D4 fingering (MIDI 62) overblown purely by jet & embouchure to D5!
    overblown = report.notes[-1]
    assert overblown.measured_hz is not None
    assert 580.0 <= overblown.measured_hz <= 595.0
    assert overblown.subharmonic_rel_db is not None
    assert overblown.subharmonic_rel_db < -35.0


def test_tongued_repeats_articulate_distinct_valleys_and_attack_speeds() -> None:
    """Hard tonguing rises faster than soft tonguing and separates repeated pitches."""
    score = load_score(SCORES_DIR / "03_tongued_repeats.toml")
    audio = synthesize_score(score)
    sr = score.sample_rate
    report = evaluate_render(score, audio)

    assert report.non_finite_count == 0
    assert report.clipped_count == 0

    soft_attack = report.notes[0].attack_ms
    hard_attack = report.notes[8].attack_ms
    assert soft_attack is not None and hard_attack is not None
    assert hard_attack < soft_attack

    # Verify audible articulatory dip between touching repeated A4 notes (beat 0.75).
    boundary = round(score.notes[1].onset_seconds * sr)
    mid_prev = audio[boundary - round(0.18 * sr) : boundary - round(0.06 * sr)]
    seam_dip = audio[boundary - round(0.012 * sr) : boundary + round(0.008 * sr)]
    rms_mid = float(np.sqrt(np.mean(mid_prev * mid_prev)))
    rms_dip = float(np.sqrt(np.mean(seam_dip * seam_dip)))
    assert rms_dip < 0.60 * rms_mid


def test_decrescendo_to_silence_fades_monotonically_with_clean_tail() -> None:
    """Study 04 decays smoothly across quarter-phrase windows into <-65 dBFS silence."""
    score = load_score(SCORES_DIR / "04_decrescendo_to_silence.toml")
    audio = synthesize_score(score)
    sr = score.sample_rate
    report = evaluate_render(score, audio)

    assert report.non_finite_count == 0
    assert report.clipped_count == 0
    assert report.last_100ms_dbfs < -65.0

    # Check monotonic RMS decrease across 4 windows of the final G4 decrescendo note.
    final_note = score.notes[-1]
    s0 = round(final_note.onset_seconds * sr)
    s1 = round(final_note.end_seconds * sr)
    chunks = np.array_split(audio[s0:s1], 4)
    chunk_rms = [float(np.sqrt(np.mean(c * c))) for c in chunks]
    assert chunk_rms[0] > chunk_rms[1] > chunk_rms[2] > chunk_rms[3]
    assert chunk_rms[3] < 0.05 * chunk_rms[0]


def test_embouchure_control_shapes_harmonic_color_and_focus() -> None:
    """Tightening embouchure shifts spectral brightness and H2 harmonic prominence."""
    loose = parse_score_text(
        """
        title = "Loose embouchure"
        [[notes]]
        midi = 67
        time = 0.0
        duration = 0.8
        velocity = 0.72
        breath = 0.76
        embouchure = 0.15
        vibrato = 0.0
        """
    )
    focused = loose.with_overrides(embouchure=0.85)

    rep_loose = evaluate_render(loose, synthesize_score(loose)).notes[0]
    rep_focus = evaluate_render(focused, synthesize_score(focused)).notes[0]

    assert rep_loose.h2_rel_db is not None and rep_focus.h2_rel_db is not None
    assert rep_focus.h2_rel_db > rep_loose.h2_rel_db + 3.0
    assert rep_focus.centroid_hz > rep_loose.centroid_hz


def test_deterministic_double_render_and_winds_independence() -> None:
    """Repeated renders produce bit-identical buffers and independent wind stems."""
    score = load_score(SCORES_DIR / "07_pastoral_solo.toml")
    first = synthesize_score(score)
    second = synthesize_score(load_score(SCORES_DIR / "07_pastoral_solo.toml"))
    assert np.array_equal(first, second)

    winds_path = SCORES_DIR / "winds_backing.toml"
    bed1 = render_winds_backing(score, winds_path)
    bed2 = render_winds_backing(score.with_overrides(embouchure=0.80, air=0.18), winds_path)
    assert np.array_equal(bed1, bed2)
    assert np.isfinite(bed1).all()
    assert float(np.max(np.abs(first + bed1))) < 0.95


def test_validation_rejects_bad_inputs_with_clear_guidance() -> None:
    """Invalid pitches, unknown fields, bad knots, and overlapping notes fail cleanly."""
    with pytest.raises(ValueError, match="valid options"):
        parse_score_text("[[notes]]\nmidi = 62\nbeat = 0\nbeats = 1\nflutter_valve = 0.5\n")

    with pytest.raises(ValueError, match=r"\[59\.0, 96\.0\]"):
        parse_score_text("[[notes]]\nmidi = 48\nbeat = 0\nbeats = 1\n")

    with pytest.raises(ValueError, match="increase strictly"):
        parse_score_text(
            "[[notes]]\nmidi = 64\nbeat = 0\nbeats = 1\nbreath = [[0.5, 0.4], [0.2, 0.8]]\n"
        )

    with pytest.raises(ValueError, match="overlaps"):
        parse_score_text(
            "[[notes]]\nmidi = 64\nbeat = 0\nbeats = 2\n[[notes]]\nmidi = 67\nbeat = 1\nbeats = 1\n"
        )


def test_cli_replay_writes_matched_suite_and_refuses_git_paths(tmp_path: Path) -> None:
    """CLI replay renders custom scores cleanly and refuses non-empty or Git folders."""
    inside_repo = EXP_ROOT / "illegal_out"
    with pytest.raises(ValueError, match="outside the repository"):
        run_replay(inside_repo, custom_score=SCORES_DIR / "05_low_context_minimal.toml", quiet=True)

    out_dir = tmp_path / "custom_solo"
    report = run_replay(
        out_dir,
        custom_score=SCORES_DIR / "05_low_context_minimal.toml",
        quiet=True,
    )
    assert (out_dir / "raw" / "05_low_context_minimal.wav").is_file()
    assert (out_dir / "matched" / "05_low_context_minimal.wav").is_file()
    assert (out_dir / "report.json").is_file()
    take = report["takes"]["05_low_context_minimal"]
    assert take["identical_double_render"] is True
    assert take["matched"]["dbtp"] <= -2.0
    assert len(SUITE_SCORES) == 7
