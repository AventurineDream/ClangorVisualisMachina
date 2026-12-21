"""Breath budget, chunk equivalence and score-facing failure regressions."""

import json
from dataclasses import replace

import numpy as np
import pytest
import tenor
import trumpet
from bank import read_body
from breath import read
from forecast import events, repair, report, table
from jet_example import jet_inputs
from player import Load
from respiration import deliver
from session import RATE, prepare_take
from winds import parse_line, perform_line


def test_no_synthesis(monkeypatch):
    """A player can find a failure, try a breath and keep the score unchanged."""

    def forbid(*args, **kwargs):
        pytest.fail("forecast called an acoustic solver")

    monkeypatch.setattr(trumpet, "solver", forbid)
    monkeypatch.setattr(tenor, "reed", forbid)
    score = read("margin")
    t = prepare_take(score)
    r = report(t)
    assert r["first_cut"]["seconds"] < r["first_empty"]["seconds"]
    assert r["first_empty"]["bar"] == 3
    assert any(e["kind"] == "forced inhale" for e in r["events"])
    probe = r["phrases"][0]["probe"]
    assert probe["held"]["beats"] != probe["written"]["beats"]
    assert probe["seconds"] + probe["written"]["seconds"] == pytest.approx(
        r["first_empty"]["seconds"], abs=2e-5
    )
    fixed, edit = repair(score, t)
    assert score == read("margin") and edit == read("saved")
    assert fixed["rest_beats"] == 1 and fixed["reforecast"]["first_cut"] is None
    assert "Recheck clear" in table(dict(r, repair=fixed))
    json.dumps(r, allow_nan=False)
    impossible = dict(score, notes=[dict(at=0, beats=24, midi=62)])
    assert repair(impossible, prepare_take(impossible))[0]["status"] == "rewrite"


def test_split_tie_and_chunk():
    """Splits during a slur and after real exhaustion produce the same samples."""
    reference = prepare_take(read("margin"))
    ref = reference.audio()
    for score in ["ties", "blocks"]:
        cuts = [17, 12345, round(7.38 * RATE)]
        t = prepare_take(read(score), chunks=cuts)
        assert np.array_equal(np.concatenate(list(t.chunks(cuts))), ref)
        for field in ["pressure", "air", "effort", "strain", "intake"]:
            assert np.array_equal(getattr(t.air, field), getattr(reference.air, field))
        assert any(state.forced_at for state in t.timeline.snapshots.values())
        for k, state in t.timeline.snapshots.items():
            assert state.litres == t.air.air[k - 1] and state.debt == t.air.strain[k - 1]


def test_swap():
    """An instrument change carries debt, permits only the scored breath and changes the load."""
    swap = prepare_take(read("swap"))
    k = np.searchsorted(swap.air.frame, 5 * RATE)
    rest = np.searchsorted(swap.air.frame, 4.4 * RATE)
    assert swap.air.air[rest] < swap.air.air[k] < swap.air.start_l
    assert 0 < swap.air.strain[k] < swap.air.strain[rest]
    assert swap.timeline.scale[rest] == 9 and swap.timeline.scale[k] == 5.2
    assert any(e["kind"] == "cut" for e in events(swap))
    x = swap.audio()
    assert min(np.std(x[RATE : 3 * RATE]), np.std(x[6 * RATE : 8 * RATE])) > 0.005


def test_spill_and_sealed_projection():
    """Neither a growing capacity nor a low pressure ceiling promises free air."""
    t = prepare_take(dict(read("long-tone"), fill=1, smoke=[[0, 0], [1, 1], [3, 0]]))
    b = report(t)["ledger"]
    assert b["spill_l"] > 1 and b["replenished_l"] == 0
    assert b["start_l"] == pytest.approx(b["final_l"] + b["spill_l"] + b["leak_l"] + b["spent_l"])
    assert np.all(np.diff(t.air.air) <= 0)
    assert np.all(t.air.air <= t.timeline.capacity)
    line = replace(t.line, fill=0.01)
    body = replace(read_body("rowan"), leak_mm2=0)
    demand = np.full(line.frames, 0.65)
    demand[-RATE:] = 0
    tl, a, *_ = deliver(line, "rowan", body, demand, [Load(9, 4)], 96)
    assert tl.hold(10) == (None, "sealed low-air limit") and tl.hold(-1) == (None, "no drain")
    assert a.air.min() > 0


@pytest.mark.parametrize("horn", ["trumpet", "tenor"])
def test_zero_effect_and_bridge(horn):
    """A neutral score retains the named player's sound and exposes pressure to a jet."""
    source = read("long-tone")
    t = prepare_take(dict(source, body="mica", horn=horn, smoke=[[0, 0], [5, 0]]))
    x, _ = perform_line(parse_line(source), "mica", horn)
    assert np.array_equal(x, t.audio())
    inputs = jet_inputs(t.line, "mica", t.demand, load=t.parts[horn][2], tempo=t.tempo)
    assert np.array_equal(inputs["pressure_kpa"], t.air.sample(t.air.pressure, len(x)))
    assert inputs["jaw_cents"].any() and not inputs["interruption"].any()


def test_draw_is_not_a_sound():
    """A scheduled reflex on empty lungs cannot create audio or an active event."""
    score = dict(read("long-tone"), body="choirboy", fill=0, smoke=1, cough=1, cough_seed=4)
    t = prepare_take(score)
    assert any(e["kind"] == "cough draw" and not e["driven"] for e in events(t))
    assert not any(e["kind"] == "cough driven" for e in events(t))
    assert report(t)["first_empty_crossing"] is None
    assert not t.audio().any()


def test_risk_and_controls():
    """The exposure lane works without a history. Cough seeds leave other streams intact."""
    base = dict(read("long-tone"), body="choirboy", smoke=1, cough=1)
    a, b = [prepare_take(dict(base, cough_seed=seed)) for seed in (3, 17)]
    assert a.motion.events != b.motion.events
    assert a.details["noise_sha256"] == b.details["noise_sha256"]
    assert np.array_equal(a.motion.jaw, b.motion.jaw)
    assert np.array_equal(a.motion.support, b.motion.support)
    assert not prepare_take(dict(base, cough=0)).motion.events
    for key, bad in [
        ("smoke", True),
        ("aperture", -0.1),
        ("tension", [[2, 1], [1, 0]]),
        ("rasp", 1.1),
    ]:
        with pytest.raises(ValueError):
            prepare_take(dict(base, **{key: bad}))
    split = read("blocks")
    split["blocks"][1]["fill"] = 1
    with pytest.raises(ValueError, match="fill"):
        prepare_take(split)


def test_design_and_probe(tmp_path):
    """Normalized authoring resolves to one physical preset. A rest has no drain."""
    from bank import save_body
    from design import design

    save_body("old", read_body("tidal"), tmp_path)
    design("old", "new", tmp_path, capacity=0.5, leak=0, pressure=0)
    p = read_body("new", tmp_path)
    assert p.vital_l == 5 and p.leak_mm2 == 0 and p.max_pressure_kpa == 1
    assert p.inhale_lps == read_body("old", tmp_path).inhale_lps
    with pytest.raises(FileExistsError):
        design("new", "old", tmp_path)
    r = report(prepare_take(read("saved")), [7.5, 9])
    assert r["probes"][0]["held"]["reason"] == "no drain"
    assert r["probes"][1]["written"]["seconds"] is None
