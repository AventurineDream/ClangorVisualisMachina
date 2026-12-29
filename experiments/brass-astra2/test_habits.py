"""Audio regressions for cross-horn sustain habits and the optional cough."""

from dataclasses import replace

import numpy as np
import pytest
from bank import read_body
from habits import HABITS, Motion, reflexes
from holds import middle, movement
from play import pitch
from trumpet import RATE, ROOT
from winds import perform_line, read_line


@pytest.mark.parametrize("horn", ["trumpet", "tenor"])
def test_middle(horn):
    """On the very same body, a different habit remains legible without either edge."""
    line = replace(read_line(ROOT / "long-tone.toml"), seed=211)
    quick, info = perform_line(line, "rowan", horn)
    slow, other = perform_line(replace(line, habit="mica"), "rowan", horn)
    assert info["body_sha256"] == other["body_sha256"]
    assert np.array_equal(quick[: RATE // 8], slow[: RATE // 8])
    assert not np.array_equal(middle(quick), middle(slow))
    a, b = (movement(x, 62) for x in (quick, slow))
    assert abs(a["median_cents"]) < 2 and abs(b["median_cents"]) < 2
    assert a["level_rate_hz"] > 4 and b["level_rate_hz"] < 1.25
    assert b["pitch_span_cents"] > 2 * a["pitch_span_cents"]


@pytest.mark.parametrize("horn", ["trumpet", "tenor"])
def test_reflex(horn):
    """Reroll only the cough. Check the leading audio, airflow, recovery and silence."""
    line = read_line(ROOT / "interruption.toml")
    clean, stats = perform_line(replace(line, cough=0, cough_seed=None), "ember", horn)
    empty, _ = perform_line(replace(line, cough_seed=1), "ember", horn)
    assert np.array_equal(clean, empty)
    x, report = perform_line(line, "ember", horn)
    again, repeated = perform_line(line, "ember", horn)
    assert np.array_equal(x, again) and report == repeated
    (event,) = report["reflex"]["events"]
    assert event["double"]
    start = round((event["start_s"] - 0.005) * RATE)
    assert np.array_equal(clean[:start], x[:start])
    assert np.std(x[start : start + RATE // 2] - clean[start : start + RATE // 2]) > 0.01
    assert report["exhaled_l"] != stats["exhaled_l"]
    assert np.isfinite(x).all() and np.max(abs(x)) < 0.9
    assert abs(pitch(x[start + RATE : start + 2 * RATE], 62)) < 6
    assert np.max(abs(x[-RATE // 10 :])) < 1e-5


def test_independent_streams():
    """Protect slurs, the fresh stroke, the rest and the end of a taper."""
    line = read_line(ROOT / "after-hours.toml")
    body = read_body("ember")
    plain = Motion(line, body, "ember", HABITS, {})
    busy = Motion(replace(line, cough=1, cough_seed=0), body, "ember", HABITS, {})
    for field in ("jaw", "support"):
        assert np.array_equal(getattr(plain, field), getattr(busy, field))
    # A valve change in the slur cannot restart the shared gesture.
    same = replace(line, notes=(replace(line.notes[0], end=line.notes[2].end), *line.notes[3:]))
    assert np.array_equal(plain.jaw, Motion(same, body, "ember", HABITS, {}).jaw)
    for seed in range(60):
        _, events = reflexes(replace(line, cough=1), body, seed)
        times = [e["start_s"] for e in events]
        assert np.all(np.diff(times) >= 2.5)
        for t in times:
            assert any(
                line.notes[i].start / RATE + 0.319 < t < line.notes[i + 2].end / RATE - 0.999
                for i in (0, 3)
            )


def test_threshold_and_no_air():
    """No scheduled effect at low exposure or with the speculative response disabled."""
    line = read_line(ROOT / "interruption.toml")
    body = read_body("ember")
    for p in [read_body("mica"), replace(body, years=1), replace(body, smoke_response=0)]:
        assert reflexes(line, p, 17) == (0, [])
    (single,) = reflexes(line, body, 3)[1]
    assert not single["double"]
    for horn in ("trumpet", "tenor"):
        x, _ = perform_line(replace(line, fill=0), "ember", horn)
        assert not np.any(x)


def test_inputs(tmp_path):
    """Reject typos and dangerous amounts before rendering."""
    path = tmp_path / "line.toml"
    for setting in [
        "motion=true",
        "motion=1.5",
        'habit="mica"',
        "cough_seed=4",
        "cough=1\ncough_seed=-1",
        "cough=-0.1",
    ]:
        path.write_text(setting + "\nnotes=[{at=0, beats=2, midi=62}]")
        with pytest.raises(ValueError):
            read_line(path)
    line = read_line(ROOT / "long-tone.toml")
    with pytest.raises(ValueError, match="habit"):
        perform_line(replace(line, habit="absent"), "rowan", "tenor")
    path.write_text(HABITS.read_text().replace("5.15", "80"))
    with pytest.raises(ValueError, match="support_hz"):
        perform_line(line, "rowan", "trumpet", habits=path)
