"""Read an offline wind score and inspect its air budget without rendering audio."""

import argparse
import copy
import json
import time
import tomllib
from dataclasses import asdict
from pathlib import Path

import numpy as np
from habits import phrases
from session import RATE, THRESHOLD, prepare_take


def stamp(take, seconds):
    """Give time from zero and musical location from bar one, beat one."""
    b = round(seconds * take.tempo / 60, 3)
    return dict(
        seconds=round(float(seconds), 5),
        bar=int(b // take.meter) + 1,
        beat=round(float(b % take.meter + 1), 3),
    )


def starts(mask):
    """Find the first tick of each true interval."""
    return np.flatnonzero(mask & ~np.r_[False, mask[:-1]])


def events(t):
    """Report control evidence without claiming to have heard a scheduled gesture."""
    a, tl, m = t.air, t.timeline, t.motion
    result = []

    def mark(kind, mask, **extra):
        for k in starts(mask):
            result.append(
                dict(
                    kind=kind, **stamp(t, m.time[k]), remaining_l=round(float(a.air[k]), 6), **extra
                )
            )

    # Detect lost or refused tone only inside an intended sustain. Protect the
    # scored ramps and classify cough interventions separately.
    lost = np.zeros(len(a.frame), dtype=bool)
    for i, (n, horn) in enumerate(zip(t.line.notes, t.horns, strict=True)):
        if not n.breath:
            continue
        end = n.end
        if i + 1 == len(t.line.notes) or not t.line.notes[i + 1].join:
            end -= min(round(0.38 * (n.end - n.start)), round(RATE * n.release_ms / 1000))
        onset = 0 if n.join else min(round(0.11 * RATE), round(0.42 * (n.end - n.start)))
        left, right = np.searchsorted(a.frame, [n.start + onset, end])
        sl = slice(left, right)
        lost[sl] = (a.pressure[sl] < THRESHOLD[horn] * tl.scale[sl]) & (m.interrupt[sl] < 0.05)
    mark("cut", lost)
    mark("empty", a.air == 0)
    mark("strain", a.strain >= 0.45)
    mark("rasp", (m.rasp > 0.15) & (a.pressure > 0.04))
    mark("wheeze", t.wheeze > 0.015)
    mark("forced inhale", (tl.forced > 0) & (a.intake > 0))
    mark("refill", (tl.forced == 0) & (a.intake > 0))
    for e in m.events:
        lo, hi = np.searchsorted(
            m.time, [e["start_s"] + 0.07 * e["stretch"], e["start_s"] + 0.23 * e["stretch"]]
        )
        fed = np.flatnonzero((a.pressure[lo:hi] > 0.025) & (t.demand[a.frame[lo:hi]] > 0.04))
        result.append(
            dict(
                kind="cough draw",
                **stamp(t, e["start_s"]),
                double=e["double"],
                driven=bool(fed.size),
            )
        )
        if fed.size:
            result.append(dict(kind="cough driven", **stamp(t, m.time[lo + fed[0]])))
    return sorted(result, key=lambda r: r["seconds"])


def ledger(t, left, right):
    """Spent excludes leak. Replenished includes only admitted air, never spill."""
    tl, a = t.timeline, t.air
    sl = slice(left, right)
    start = a.air[left - 1] if left else a.start_l
    incoming = a.intake[sl].sum() * tl.hop / RATE
    leak = tl.leak[sl].sum()
    spent = a.flow[sl].sum() * tl.hop / RATE - leak
    spill = tl.spill[sl].sum()
    final = a.air[right - 1]
    if abs(start + incoming - spent - leak - spill - final) > 1e-8:
        raise ArithmeticError("air ledger failed to balance")
    return {
        k: round(float(v), 8)
        for k, v in dict(
            start_l=start,
            spent_l=spent,
            leak_l=leak,
            replenished_l=incoming,
            spill_l=spill,
            minimum_l=min(start, a.air[sl].min()),
            final_l=final,
            used_l=spent + leak,
            capacity_l=tl.capacity[right - 1],
            used_over_capacity=(spent + leak) / tl.capacity[right - 1],
        ).items()
    }


def report(t, probes=()):
    """Sample each connected phrase and rest. Compare a numeric hold to the written future."""
    a, tl = t.air, t.timeline
    total = ledger(t, 0, len(a.frame))
    ev = events(t)
    empty = np.flatnonzero(a.air == 0)

    def first(kind):
        return next((e for e in ev if e["kind"] == kind), None)

    def horizon(seconds, reason):
        return dict(
            seconds=None if seconds is None else round(float(seconds), 5),
            beats=None if seconds is None else round(float(seconds * t.tempo / 60), 4),
            reason=reason,
        )

    def sample(k):
        future = np.searchsorted(empty, k)
        written = (
            horizon(t.motion.time[empty[future]] - t.motion.time[k], "crossing")
            if future < len(empty)
            else horizon(None, "none through end")
        )
        constant = a.air[k] / a.flow[k] if a.flow[k] > 1e-12 else None
        return dict(
            **stamp(t, t.motion.time[k]),
            air_l=round(float(a.air[k]), 6),
            capacity_l=round(float(tl.capacity[k]), 6),
            pressure_kpa=round(float(a.pressure[k]), 5),
            strain=round(float(a.strain[k]), 5),
            drain_lps=round(float(a.flow[k]), 6),
            smoke=round(float(tl.smoke[k]), 5),
            linear_rate=horizon(
                constant, "instantaneous only" if constant is not None else "no drain"
            ),
            written=written,
        )

    rows = []
    for no, (start, end) in enumerate(phrases(t.line), 1):
        left, right = np.searchsorted(t.motion.time, [start, end])
        k = min(right - 1, left + round(0.25 * RATE / tl.hop))
        reading = sample(k)
        reading["held"] = horizon(*tl.hold(k))
        rows.append(
            dict(
                phrase=no,
                **stamp(t, start),
                end_s=round(end, 5),
                ledger=ledger(t, left, right),
                probe=reading,
            )
        )
    indices = set(range(0, len(a.frame), round(0.25 * RATE / tl.hop)))
    indices.update([len(a.frame) - 1, int(a.air.argmin())])
    indices.update(np.searchsorted(a.frame, [n.start for n in t.line.notes]))
    requested = []
    for beat in probes:
        instant = beat * 60 / t.tempo
        if not 0 <= instant < t.line.frames / RATE:
            raise ValueError("probe beat outside performance")
        k = max(0, np.searchsorted(t.motion.time, instant, side="right") - 1)
        point = sample(k)
        point["held"] = horizon(*tl.hold(k))
        requested.append(point)
    return dict(
        probes=requested,
        player=t.name,
        tempo=t.tempo,
        meter=t.meter,
        seed=t.line.seed,
        first_empty=first("empty"),
        first_empty_crossing=next(
            (e for e in ev if e["kind"] == "empty" and e["seconds"] > 0), None
        ),
        first_cut=first("cut"),
        ledger=total,
        phrases=rows,
        events=ev,
        samples=[sample(i) for i in sorted(indices)],
        controls=t.details,
        snapshots=[asdict(state) for state in tl.snapshots.values()],
    )


def repair(source, t):
    """Try quantized rests taken from the previous gate. Keep all later onsets fixed."""
    failure = next((e for e in events(t) if e["kind"] in ("empty", "cut")), None)
    if not failure:
        return {"status": "clear"}, None
    # Work on the written rows so the musician can see exactly which gate to shorten.
    candidate = copy.deepcopy(source)
    blocks = candidate.get("blocks", [candidate])
    notes = [row for block in blocks for row in block["notes"]]
    seams = [
        i
        for i in range(1, len(notes))
        if notes[i]["at"] * 60 / t.tempo < failure["seconds"]
        and abs(notes[i - 1]["at"] + notes[i - 1]["beats"] - notes[i]["at"]) < 1e-7
    ]
    # Prefer a bar line and enough room for the previous note to keep speaking.
    seams.sort(key=lambda i: (notes[i]["at"] % t.meter != 0, -notes[i]["at"]))
    tries = 0
    for i in seams:
        prior, attack = notes[i - 1 : i + 1]
        before = prior["beats"]
        old = attack.copy()
        for beats in (0.5, 1, 1.5, 2, 3, 4):
            if before - beats < max(0.25, t.tempo / 600) or tries >= 8:
                break
            prior["beats"] = before - beats
            attack.pop("join", None)
            if attack.pop("tie", False):
                # A severed tie needs the old note's explicitly authored controls.
                parent = next(row for row in reversed(notes[:i]) if not row.get("tie"))
                attack.update(
                    {
                        key: v
                        for key, v in parent.items()
                        if key not in ("at", "beats", "midi", "join", "tie")
                    }
                )
            tries += 1
            fixed = prepare_take(candidate)
            if not any(e["kind"] in ("empty", "cut") for e in events(fixed)):
                return dict(
                    status="rescued",
                    before_note=i + 1,
                    shorten_to_beats=prior["beats"],
                    rest_beats=beats,
                    rest_seconds=round(60 * beats / t.tempo, 5),
                    **stamp(t, (attack["at"] - beats) * 60 / t.tempo),
                    reforecast=report(fixed),
                ), candidate
            prior["beats"] = before
            attack.clear()
            attack.update(old)
    return dict(
        status="rewrite",
        tried=tries,
        reason="No tested single rest saved the line. Divide the phrase or reduce demand.",
    ), None


def table(data):
    """Return plain text suitable for a small terminal or a screen reader."""

    def where(e):
        return f"{e['seconds']:.3f}s ({e['bar']}/{e['beat']:.2f})" if e else "none"

    def eta(v):
        return f"{v['seconds']:.2f}s/{v['beats']:.2f}b" if v["seconds"] is not None else v["reason"]

    rows = [
        f"{data['player']}   empty {where(data['first_empty'])}"
        f"   lost tone {where(data['first_cut'])}",
        "Phrase  probe s   air/cap L    held to empty    written to empty",
    ]
    for r in data["phrases"]:
        p = r["probe"]
        rows.append(
            f"{r['phrase']:>3}     {p['seconds']:6.2f}   {p['air_l']:.2f}/{p['capacity_l']:.2f}"
            f"     {eta(p['held']):16} {eta(p['written'])}"
        )
    for p in data["probes"]:
        rows.append(f"At {where(p)}   held {eta(p['held'])}   written {eta(p['written'])}")
    b = data["ledger"]
    rows.extend(
        [
            f"L   start {b['start_l']:.3f}   spent {b['spent_l']:.3f}   leak {b['leak_l']:.3f}"
            f"   refill {b['replenished_l']:.3f}   spill {b['spill_l']:.3f}",
            f"L   min {b['minimum_l']:.3f}   final {b['final_l']:.3f}"
            f"   used/cap {b['used_l']:.3f}/{b['capacity_l']:.3f}",
        ]
    )
    for e in data["events"]:
        note = "  (no driven pulse)" if e.get("driven") is False else ""
        rows.append(f"{e['kind']}   {where(e)}{note}")
    if fix := data.get("repair"):
        if fix["status"] == "rescued":
            rows.append(
                f"Option at {where(fix)}  rest {fix['rest_beats']} beats ({fix['rest_seconds']}s)"
                f", reattack note {fix['before_note']}."
            )
            rows.append(f"Recheck clear. Final {fix['reforecast']['ledger']['final_l']:.3f} L.")
        elif fix["status"] == "rewrite":
            rows.append(fix["reason"])
    return "\n".join(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score", type=Path)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--suggest", action="store_true")
    parser.add_argument("--at", action="append", type=float, default=[], metavar="BEAT")
    args = parser.parse_args()
    start = time.perf_counter()
    source = tomllib.loads(args.score.read_text())
    take = prepare_take(source)
    result = report(take, args.at)
    result["forecast_s"] = round(time.perf_counter() - start, 4)
    if args.suggest:
        result["repair"], _ = repair(source, take)
    print(table(result))
    if args.json:
        with args.json.open("x") as f:
            json.dump(result, f, indent=2, allow_nan=False)
