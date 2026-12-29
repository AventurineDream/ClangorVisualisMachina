"""Regression checks for the shared wind player audition."""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from flute_carbon import parse_score_text, synthesize_score


def line(extra=""):
    """Hold one D4 with a neutral lip."""
    return parse_score_text("[[notes]]\ntime=0\nduration=0.50\nmidi=62\n" + extra)


def test_touching():
    """Reject an orphan slur and a written gap even shorter than a breath."""
    with pytest.raises(ValueError, match="attack"):
        line("join=true")
    with pytest.raises(ValueError, match="rest"):
        line("[[notes]]\nmidi=74\ntime=0.510\nduration=0.4\nlegato=true")


def test_supply():
    """Close the jet at the player, then deliver the same pressure under two score dynamics."""
    a = line("velocity=0.22\nbreath=0.3")
    b = line("velocity=0.8\nbreath=0.92")
    frames = round(a.sample_rate * a.total_seconds)
    assert not np.any(synthesize_score(a, delivered=np.zeros(frames)))
    t = np.arange(frames) / a.sample_rate
    pressure = 0.6 * np.clip(np.minimum(t, 0.45 - t) / 0.06, 0, 1)
    sample = synthesize_score(a, delivered=pressure)
    assert np.max(np.abs(sample)) > 0.1
    assert np.array_equal(sample, synthesize_score(b, delivered=pressure))
    assert not np.array_equal(
        sample, synthesize_score(a, delivered=pressure, jaw_cents=pressure * 20)
    )
    assert np.max(np.abs(sample[-1000:])) < 1e-5
    with pytest.raises(ValueError, match="delivered"):
        synthesize_score(a, delivered=pressure[:-1])
    with pytest.raises(ValueError, match="jaw_cents"):
        synthesize_score(a, jaw_cents=np.full(frames, np.nan))


def test_register_handoff(monkeypatch):
    """A shared-tube octave should interpolate the two fingerings without a C sharp shortcut."""
    from flute_carbon import model

    keys = set()
    original = model._calibrate_state

    def observe(midi, *args, **kwargs):
        keys.add(midi)
        return original(midi, *args, **kwargs)

    monkeypatch.setattr(model, "_calibrate_state", observe)
    x = synthesize_score(line("[[notes]]\nmidi=74\ntime=0.50\nduration=0.4\nlegato=true"))
    assert keys == {62, 74}
    assert np.isfinite(x).all() and np.max(np.abs(x)) < 1
    assert np.std(x[27000:34000]) > 0.05


def test_no_staccato_afterpuff():
    """The nominal end of an already stopped gate must not open the jet again."""
    a = line('articulation="staccato"')
    x = synthesize_score(a)
    assert np.max(np.abs(x[round(0.5 * a.sample_rate) :])) < 1e-5
