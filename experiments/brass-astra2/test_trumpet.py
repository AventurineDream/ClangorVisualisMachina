"""Acoustic and score checks for Second Astra's standalone trumpet."""

from dataclasses import replace

import numpy as np
import pytest
from auditions import adjust, measures
from compare import baseline, trace
from play import STUDIES, inspect, play
from scipy.io import wavfile
from trumpet import RATE, ROOT, Score, controls, event, load, render


@pytest.mark.parametrize("name", STUDIES)
def test_fixture(name):
    """Check every supplied dry gesture, including the weakest and loudest attacks."""
    path = ROOT / f"{name}.toml"
    score = load(path)
    x = render(score)
    assert np.array_equal(x, render(load(path)))
    assert np.isfinite(x).all() and 0.01 < abs(x).max() < 0.85
    results = inspect(score, x)
    assert results["last_100ms_dbfs"] < -90
    assert results["tail_above_minus60_ms"] < 100
    for row in results["notes"]:
        assert row["boundary_step_ratio"] < 1.2
        if not row["joined"]:
            assert 0 < row["attack_ms"] < 55
        if row["end_frame"] - row["start_frame"] >= 0.36 * RATE:
            assert abs(row["cents"]) < 6
    if name == "attacks":
        peaks = np.array([r["peak_dbfs"] for r in results["notes"]]).reshape(3, 3)
        assert np.all(np.diff(peaks, axis=0) > 3)
    if name == "tongue":
        starts = [r["attack_ms"] for r in results["notes"]]
        assert min(starts[:4]) > max(starts[4:8])


@pytest.mark.parametrize("velocity", [0.05, 1])
@pytest.mark.parametrize("lip", [0, 0.5, 1])
def test_range(velocity, lip):
    """Exercise 31 pitches at both velocity limits, alternating soft and hard tongue."""
    rows = tuple(
        event(
            0.5,
            at=i * 1.25,
            beats=1,
            midi=52 + i,
            velocity=velocity,
            embouchure=lip,
            tongue=i % 2,
            breath=0.85 if lip == 0.5 else 1,
        )
        for i in range(31)
    )
    score = Score("sweep", 120, 113, rows)
    x = render(score)
    assert abs(x).max() < 0.85
    for row in inspect(score, x)["notes"]:
        assert 0 < row["attack_ms"] < 55
        assert row["peak_dbfs"] > -40
        assert abs(row["cents"] - 60 * (lip - 0.5)) < (5 if lip == 0.5 else 10)


def test_air_and_tubing():
    """Separate valve motion from lip aim. A completely closed jet must fall silent."""
    slur = load(ROOT / "slur.toml")
    lanes = controls(slur)
    assert np.ptp(lanes[1]) < 1e-9
    assert [e.partial for e in slur.notes] == [2, 3, 4, 5, 4, 3]
    for e in slur.notes[1:]:
        assert lanes[2, e.start] == lanes[2, e.start - 1] > 0
    a = Score("valve", 100, 113, (event(0.6, at=0, beats=1, midi=62, valves="12"),))
    b = replace(a, notes=(replace(a.notes[0], valves="3"),))
    assert np.array_equal(controls(a)[0], controls(b)[0])
    assert not np.array_equal(controls(a)[1], controls(b)[1])
    assert np.std(render(a) - render(b)) > 1e-4
    silent = replace(a, notes=(event(0.6, at=0, beats=1, midi=62, breath=0),))
    assert not np.any(render(silent))


@pytest.mark.parametrize(
    "bad",
    [
        "midi=51",
        "midi=83",
        "midi=65, valves='1'",
        "midi=65, join=true",
        "midi=65, breath=nan",
        "midi=65, velocity=true",
        "midi=65, tongue=2",
        "midi=65, embouchure=[[1,0],[0,1]]",
        "midi=65, unknown=2",
    ],
)
def test_refuse(tmp_path, bad):
    """The error must name the bad event before sound is made."""
    path = tmp_path / "bad.toml"
    path.write_text("notes=[{at=0,beats=1," + bad + "}]")
    with pytest.raises(ValueError, match="note 1"):
        load(path)


def test_edited_score(tmp_path):
    """Check a private re-render and verify that matching applies only one scalar."""
    path = tmp_path / "custom.toml"
    path.write_text("notes=[{at=0,beats=1,midi=70,breath=[[0,0.8],[1,0.5]]}]")
    out = tmp_path / "listen"
    take = play(out, path)["takes"]["custom"]
    raw = wavfile.read(out / "raw/custom.wav")[1]
    matched = wavfile.read(out / "matched/custom.wav")[1]
    assert np.array_equal(matched, (raw.astype(float) * 10 ** (take["gain_db"] / 20)).astype("f4"))
    assert abs(take["matched"]["lufs"] + 22) < 0.1
    assert take["matched"]["dbtp"] < -2


@pytest.mark.parametrize("velocity", [0.23, 0.90])
def test_breath_motion(velocity):
    """Check the soft onset, moving partials, pitch trajectory and final quiet."""
    hold = load(ROOT / "hold.toml")
    score = replace(hold, notes=(replace(hold.notes[0], velocity=velocity),))
    note = score.notes[0]
    a, b = render(baseline(score)), render(score)
    assert np.array_equal(a[: int(0.4 * RATE)], b[: int(0.4 * RATE)])
    assert np.array_equal(a[-RATE // 10 :], b[-RATE // 10 :])
    old, new = trace(a, note), trace(b, note)
    assert len(new) == 5
    for before, after in zip(old, new, strict=True):
        assert abs(after["cents"]) < 3
        assert abs(after["cents"] - before["cents"]) < 0.5
    assert new[2]["upper_db"] > old[2]["upper_db"] + 1.5
    assert new[-1]["upper_db"] < old[-1]["upper_db"] - 0.5


def test_comparison_scope():
    """Protect original gestures, including the joined ladder and final cutoff."""
    for name in STUDIES:
        s = load(ROOT / f"{name}.toml")
        a, b = render(baseline(s)), render(s)
        if name == "lantern":
            top = max(s.notes, key=lambda e: e.midi)
            assert np.array_equal(
                a[: top.start + int(0.09 * RATE)], b[: top.start + int(0.09 * RATE)]
            )
            assert np.max(abs(a - b)) > 0.01
            assert np.array_equal(a[top.end + RATE // 20 :], b[top.end + RATE // 20 :])
        else:
            assert np.array_equal(a, b)


def test_maximum_edge():
    """Stress the highest partial at full pressure and both extremes of the gesture."""
    e = event(
        0.6,
        at=0,
        beats=2,
        midi=82,
        velocity=1,
        breath_edge=1,
        breath=[[0, 0.5], [0.25, 1], [0.65, 0.1], [0.85, 1], [1, 0.6]],
    )
    s = Score("crest", 100, 113, (e,))
    x = render(s)
    assert np.max(abs(x)) < 0.85
    assert inspect(s, x)["last_100ms_dbfs"] < -90
    with pytest.raises(ValueError, match="breath_edge"):
        event(0.6, at=0, beats=1, midi=77, breath_edge=1.1)


@pytest.mark.parametrize("velocity", [0.23, 0.90])
@pytest.mark.parametrize("moving", [True, False])
def test_upper_radiation(velocity, moving):
    """Keep the breath arc and pitch while reducing the high band, even on flat air."""
    s = adjust(load(ROOT / "hold.toml"), velocity=velocity)
    if not moving:
        s = adjust(s, breath=((0, 0.85),))
    a, b = render(s), render(adjust(s, bell_round=1))
    old, new = [measures(s, x)["notes"][0] for x in (a, b)]
    assert new["band_fraction_db"] < old["band_fraction_db"] - 2
    assert abs(new["cents"] - old["cents"]) < 0.5
    assert abs(new["attack_ms"] - old["attack_ms"]) <= 5
    assert np.array_equal(a[s.notes[0].end :], b[s.notes[0].end :])
    if moving:
        profile = new["trace"]
        assert profile[2]["upper_db"] - profile[0]["upper_db"] > 1
        assert profile[2]["upper_db"] - profile[-1]["upper_db"] > 1


def test_attack_focus():
    """Check definition, held level and isolated control of the lower attacks."""
    s = load(ROOT / "attacks.toml")
    a, b = render(s), render(adjust(s, attack_focus=1))
    old, new = [measures(s, x)["notes"] for x in (a, b)]
    for e, ref, take in zip(s.notes, old, new, strict=True):
        assert abs(ref["body_dbfs"] - take["body_dbfs"]) < 0.02
        assert abs(ref["cents"] - take["cents"]) < 0.5
        if e.velocity == 0.23:
            assert np.array_equal(a[e.start : e.end], b[e.start : e.end])
        elif e.midi <= 65:
            assert take["front_minus_body_db"] - ref["front_minus_body_db"] > 1
            assert 0 < take["attack_ms"] < ref["attack_ms"]
        assert take["boundary_step_ratio"] < 1.2


def test_independent_controls():
    """Only upper gates receive rounding. Only fresh low/mid pressure ramps change."""
    s = load(ROOT / "lantern.toml")
    a = render(s)
    b = render(adjust(s, bell_round=1))
    original = controls(s)
    focused = controls(adjust(s, attack_focus=1))
    assert np.array_equal(original, controls(adjust(s, bell_round=1)))
    assert np.array_equal(original[[0, 1, 3, 4, 5]], focused[[0, 1, 3, 4, 5]])
    for e in s.notes:
        if e.midi <= 70:
            assert np.array_equal(a[e.start : e.end], b[e.start : e.end])
        start = e.start if e.join or e.midi >= 70 else e.start + round(0.07 * RATE)
        assert np.array_equal(original[2, start : e.end], focused[2, start : e.end])
    for field in ("attack_focus", "bell_round"):
        with pytest.raises(ValueError, match=field):
            event(0.6, at=0, beats=1, midi=65, **{field: 1.1})
