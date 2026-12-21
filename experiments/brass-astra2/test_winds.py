"""Regression and listening fixture checks for the wind player and trumpet releases."""

from dataclasses import replace

import numpy as np
import pytest
from bank import names, read_body, save_body
from play import inspect
from player import Gesture, Load, Player, Step, geometry, perform, profile
from trumpet import RATE, ROOT, controls, load, render
from winds import perform_line, read_line


def test_named_bank(tmp_path):
    """A named body round-trips without a mouthpiece, instrument or performance."""
    body = read_body("mica")
    path = save_body("visitor", body, tmp_path)
    before = path.read_bytes()
    assert names(tmp_path) == ["visitor"]
    assert read_body("visitor", tmp_path) == body
    with pytest.raises(FileExistsError):
        save_body("visitor", Player(), tmp_path)
    assert path.read_bytes() == before
    with pytest.raises(ValueError):
        save_body("../escape", body, tmp_path)
    for field in ("fill", "attack", "release", "valves", "reed_hz", "midi", "tongue"):
        with pytest.raises(ValueError):
            profile({field: 1})
    path.write_text('name="visitor"\nversion=2\n[body]\n')
    with pytest.raises(ValueError):
        read_body("visitor", tmp_path)


def test_two_by_two(tmp_path):
    """Recall each saved body on both instruments, including its response time."""
    line = read_line(ROOT / "line.toml")
    hashes = {}
    starts = {}
    for name in ["mica", "rowan"]:
        save_body(name, read_body(name), tmp_path)
        for horn in ["trumpet", "tenor"]:
            a, report = perform_line(line, name, horn, tmp_path)
            b, _ = perform_line(line, name, horn)
            assert np.array_equal(a, b)
            assert np.isfinite(a).all() and 0.01 < np.max(abs(a)) < 0.9
            assert hashes.setdefault(name, report["body_sha256"]) == report["body_sha256"]
            stats = inspect(line, a)
            starts[horn, name] = stats["notes"][0]["attack_ms"]
            assert stats["last_100ms_dbfs"] < -90
            for e in stats["notes"]:
                assert e["boundary_step_ratio"] < 1.25
                if not e["joined"]:
                    assert 0 < e["attack_ms"] < 90
                if e["end_frame"] - e["start_frame"] > 0.4 * RATE:
                    assert abs(e["cents"]) < 5
    assert hashes["rowan"] != hashes["mica"]
    for horn in ("trumpet", "tenor"):
        assert starts[horn, "rowan"] + 10 < starts[horn, "mica"]


def test_release_separation():
    """One shorter end, one comparable duration with reduced tonal ringing."""
    ref = load(ROOT / "release.toml")
    note = ref.notes[0]
    a, short, air = [
        render(replace(ref, notes=(replace(note, ending=mode),)))
        for mode in ("original", "stop", "air")
    ]
    for x in (short, air):
        assert np.array_equal(
            a[: note.end - round(0.14 * RATE)], x[: note.end - round(0.14 * RATE)]
        )
        assert inspect(ref, x)["last_100ms_dbfs"] < -90

    def cutoff(x):
        width = round(0.005 * RATE)
        rms = np.sqrt(np.mean(x[: len(x) // width * width].reshape(-1, width) ** 2, axis=1))
        return np.flatnonzero(rms > rms.max() * 10 ** (-35 / 20))[-1]

    assert abs(cutoff(air) - cutoff(a)) <= 3
    assert cutoff(short) < cutoff(a) - 8

    def tonal(x):
        window = x[note.end - 1542 : note.end - 222]
        w = abs(np.fft.rfft(window * np.hanning(len(window)), n=RATE)) ** 2
        f = np.arange(len(w))
        return w[abs(f - np.rint(f / 349) * 349) < 60].sum() / w.sum()

    assert tonal(air) < tonal(a) - 0.2


def test_joins():
    """No release motion between connected partials."""
    s = load(ROOT / "slur.toml")
    changed = replace(s, notes=tuple(replace(n, ending="stop") for n in s.notes))
    assert np.array_equal(
        controls(s)[:, : s.notes[-1].start], controls(changed)[:, : s.notes[-1].start]
    )


def test_reservoir():
    """Account for all supply in a line with and without a breath."""
    p = Player(vital_l=1)
    rate = 8000
    demand = np.full(rate * 4, 0.8)
    demand[rate * 2 : rate * 3] = 0
    for inhale in [0, 1]:
        steps = [Step(0, 2 * rate, Gesture()), Step(3 * rate, 4 * rate, Gesture(inhale=inhale))]
        air = perform(p, Load(9, 5), rate, demand, steps, fill=0.22)
        assert min(air.air) >= -1e-12 and max(air.air) <= p.vital_l
        assert air.starved_s > 0.5
        assert air.air[-1] == pytest.approx(0.22 + air.inhaled_l - air.exhaled_l)
        assert (air.inhaled_l > 0) == bool(inhale)
        assert (air.pressure[-1] > 1) == bool(inhale)


def test_metadata_and_geometry():
    """Record exposure without imposing a diagnosis or a timbre."""
    p = Player(smoking="former", years=12, cigarettes_day=10, years_since=3, vo2_max=28)
    assert p.pack_years == 6
    assert replace(p, fold_mm=12).voice_hz > p.voice_hz
    s = load(ROOT / "release.toml")
    assert np.array_equal(render(replace(s, player=p)), render(replace(s, player=Player())))
    assert np.all(geometry(p, Gesture()) > 0)
    for new in [
        replace(p, arch_mm=21),
        replace(p, tongue_width_mm=30),
        replace(p, tongue_shape="flat"),
        replace(p, tongue_front=0.9),
    ]:
        assert not np.array_equal(geometry(new, Gesture()), geometry(p, Gesture()))
    for invalid in [
        dict(vo2_max=float("nan")),
        dict(tongue_front=2),
        dict(smoking="current"),
        dict(years=2),
        dict(vital_l=False),
    ]:
        with pytest.raises(ValueError):
            Player(**invalid)


def test_extreme_storage_and_silence():
    """A narrow outlet with a large compliant cheek must vent at the end."""
    s = load(ROOT / "lantern.toml")
    extreme = replace(s, player=Player(cheek_ml_kpa=9, lip_gap_mm=0.1, lip_width_mm=6))
    assert inspect(extreme, render(extreme))["last_100ms_dbfs"] < -90
    assert not np.any(render(replace(load(ROOT / "release.toml"), player=Player(), fill=0)))


def test_bad_performance(tmp_path):
    """Reject bad joins, misplaced anatomy, and unsupported performance words."""
    path = tmp_path / "line.toml"
    for extra in ["join=true", "vital_l=4", "attack='blur'", "vowel='zz'", "inhale=1.1"]:
        path.write_text("notes=[{at=0,beats=1,midi=55," + extra + "}]")
        with pytest.raises(ValueError, match="note 1"):
            read_line(path)


def test_speculative_modes():
    """Isolate exposure, inspiratory flow, and fitness-dependent pressure sag."""
    from player import inhalation

    p = read_body("ember")
    assert p.pack_years == 25
    assert replace(p, years=10).obstruction < p.obstruction
    assert replace(p, cigarettes_day=10).obstruction < p.obstruction
    assert replace(p, smoking="former", years_since=4).obstruction < p.obstruction
    rate = 12000
    demand = np.full(rate * 5, 0.88)
    demand[rate * 3 : 4 * rate] = 0
    steps = [Step(0, 3 * rate, Gesture()), Step(rate * 4, rate * 5, Gesture())]

    def simulate(body):
        return perform(body, Load(9, 4.5), rate, demand, steps, fill=0.55)

    off = simulate(replace(p, smoke_response=0, fatigue_response=0))
    smoke = simulate(replace(p, fatigue_response=0))
    tired = simulate(replace(p, smoke_response=0))
    rested = simulate(replace(p, smoke_response=0, vo2_max=70))
    assert smoke.inhaled_l < off.inhaled_l
    assert smoke.pressure[800] < off.pressure[800]
    assert tired.strain[2800] > rested.strain[2800] > 0
    assert tired.pressure[2800] < rested.pressure[2800]
    assert tired.strain[3900] < tired.strain[3000]
    assert off.strain.max() == 0
    hiss = inhalation(smoke, rate, len(demand), 123, 0.8)
    assert np.array_equal(hiss, inhalation(smoke, rate, len(demand), 123, 0.8))
    assert max(abs(hiss[: 3 * rate])) == 0
    assert max(abs(hiss[3 * rate : 4 * rate])) > 0.001
    assert max(abs(hiss[4 * rate :])) == 0
    assert not np.any(inhalation(smoke, rate, len(demand), 123, 0))
    with pytest.raises(ValueError):
        replace(p, smoke_response=1.01)
