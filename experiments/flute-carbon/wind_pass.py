"""Play Carbon's flute beside Blackthorn and Nightjar and test the #113 player feed."""

import argparse
import json
import sys
import tomllib
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from flute_carbon import load_score, parse_score_text, synthesize_score
from flute_carbon.cli import SCORES_DIR, _prepare_output_dir
from scipy import signal
from scipy.io import wavfile

RATE = 44100
# Match the medium concert C4/G5/C6 benchmark against the existing soprano chair.
TRIM = 10 ** (-9.2 / 20)


def bed(length, tempo):
    """Perform the three original parts on the actual Studio instruments at written dynamics."""
    from clangor_visualis_machina.studio import clarinet, sax
    from clangor_visualis_machina.studio.score import Note

    parts = tomllib.loads((SCORES_DIR / "winds_backing.toml").read_text())
    accompaniment = np.zeros((length, 2))
    for role, voice, instrument, model, pan in [
        ("bass_clarinet", clarinet, "blackthorn", "bass", 0.08),
        ("clarinet", clarinet, "blackthorn", "soprano", -0.35),
        ("alto_wind", sax, "sax", "alto", 0.39),
    ]:
        angle = np.pi * (1 + pan) / 4
        for e in parts[role]:
            start = e["beat"] * 60 / tempo
            note = Note(
                role,
                instrument,
                start,
                e["beats"] * 60 / tempo,
                e["midi"],
                e["velocity"],
                synth={"model": model},
            )
            x = voice.voice(note, RATE)
            i = round(start * RATE)
            accompaniment[i : i + len(x)] += x[:, None] * [np.cos(angle), np.sin(angle)]
    return accompaniment


def throat_air(motion, air, fold, count):
    """Off-axis output for the held flute study, with two changing resonances."""
    from habits import ease

    flow = air.sample(air.flow, count)
    gate = air.sample(1 - motion.close, count)
    puff = air.sample(motion.push, count)
    t = np.arange(count) / RATE
    rng = np.random.default_rng([motion.seed, 99, 13])
    noise = rng.standard_normal(count)
    breath, weight, settle = np.zeros((3, count))
    for event in motion.events:
        for offset in [0, 0.21] if event["double"] else [0]:
            u = (t - event["start_s"]) / event["stretch"] - offset - 0.065
            # Two expulsions share the same pressure clock. The first opens
            # the mouth more, and the second trails off in a narrower outlet.
            release = ease(u / 0.005) * ease((0.31 - u) / 0.165)
            k = 0.44 if offset else 1.0
            weight += k * release
            settle += k * release * ease((u + (0.04 if offset else 0)) / 0.115)
            breath += k * release * (0.08 + 0.92 * np.exp(-np.maximum(0, u) / 0.078))

    # Shape the noisy flow through a wider then narrower opening, leaving
    # irregular voicing to the player's seeded fold source.
    def band(x, a, b):
        return signal.sosfilt(signal.butter(2, [a, b], btype="bandpass", fs=RATE, output="sos"), x)

    source = 0.25 * weight * fold + noise * (breath + 0.64 * weight * puff + 0.22 * weight)
    wide = 1.26 * band(source, 585, 920) + 0.69 * band(source, 1210, 1600)
    narrow = 1.32 * band(source, 375, 770) + 0.50 * band(source, 1050, 1550)
    mix = settle / np.maximum(0.001, weight)
    vowel = (1 - mix) * wide + mix * narrow
    edge = band(noise, 2100, 5300) * breath
    core = band(fold, 105, 410)
    amount = np.minimum(1.0, flow / 0.17) * gate
    return amount * (0.18 * vowel + 0.102 * edge + 0.046 * weight * core)


def held(name, seed, *, soft_fold=False, shaped_throat=False, studio=False):
    """Play #113's five-second D4 through a provisional flute load."""
    import habits
    import player

    folder = Path(player.__file__).parent
    body = player.profile(tomllib.loads((folder / "bodies" / f"{name}.toml").read_text())["body"])
    score = parse_score_text("""seed=127
tail_seconds=0.45
notes=[{midi=62,time=0,duration=5,velocity=0.66,tongue=0.25,vibrato=0}]""")
    count = round(score.total_seconds * RATE)
    gate = 5 * RATE
    line = SimpleNamespace(
        rate=RATE,
        frames=count,
        seed=127,
        motion=1,
        habit=None,
        cough=int(seed is not None),
        cough_seed=seed,
        notes=[SimpleNamespace(start=0, end=gate, join=False)],
    )
    report = {}
    motion = habits.resolve(line, body, name, folder / "habits.toml", report)
    # Artistic pressure scale and effective area, not a measured flute impedance.
    load = player.Load(1.6, 12.0)
    t = np.arange(count) / RATE
    demand = 0.66 * habits.ease(t / 0.07) * habits.ease((5 - t) / 0.32)
    air = player.perform(
        body, load, RATE, demand, [player.Step(0, gate, player.Gesture())], motion=motion
    )
    jaw, interruption, fold = motion.couple(air)
    report["air"] = air.summary(body, RATE, coughing=bool(motion.events))
    jet = np.clip(air.sample(air.pressure, count) / load.pressure_kpa, 0, 1)
    # During a cough some of the air misses the edge. A separate direct
    # fold source makes the interruption audible alongside the decaying tube.
    x = synthesize_score(score, delivered=jet * (1 - 0.94 * interruption), jaw_cents=jaw)
    if motion.events and studio:
        from clangor_visualis_machina.studio.winds.outlet import outlet

        x += outlet(motion, air, fold)
    elif motion.events and shaped_throat:
        x += throat_air(motion, air, fold, count)
    elif motion.events:
        # High pressure at a closed glottis should not sound. Radiate the
        # unvoiced component from expelled flow only, on an independent stream.
        flow = air.sample(air.flow, count)
        burst = air.sample(motion.push * (1 - motion.close), count)
        rng = np.random.default_rng([motion.seed, 99, 3])
        noise = rng.standard_normal(count)

        def band(lo, hi):
            return signal.sosfilt(
                signal.butter(2, [lo, hi], btype="bandpass", fs=RATE, output="sos"), noise
            )

        wind = 0.42 * band(410, 4500) + 0.92 * band(630, 1450) + 0.38 * band(1700, 2850)
        strength = np.clip(flow / 0.17, 0, 1)
        if soft_fold:
            # Preserve closure, expulsion and recovery. Soften the train of
            # narrow pulses and let the noisy part open before the voiced tail.
            low = signal.sosfilt(signal.butter(2, 490, fs=RATE, output="sos"), fold)
            rasp = 0.65 * band(240, 1020) + 0.49 * band(990, 2200) + 0.28 * band(2200, 5100)
            shape = np.zeros(count)
            for event in motion.events:
                for offset in [0, 0.21] if event["double"] else [0]:
                    elapsed = (t - event["start_s"]) / event["stretch"] - offset - 0.065
                    shape += habits.ease(elapsed / 0.004) * np.exp(-np.maximum(elapsed, 0) / 0.048)
            expelled = strength * burst
            x += expelled * (0.15 + 0.30 * shape) * rasp + strength * 0.070 * low
        else:
            x += strength * (0.067 * fold + 0.31 * wind * burst)
    return x, report


def review(out, players):
    """Print raw takes and matched auditions, leaving source and player checkouts untouched."""
    from clangor_visualis_machina.studio.mix import _measure

    (out / "raw").mkdir()
    (out / "matched").mkdir()

    def meter(x):
        return _measure(x.astype("<f4").tobytes(), ["-f", "f32le", "-ar", str(RATE), "-ac", "2"])

    report = {}

    def save(name, x):
        if not np.isfinite(x).all() or max(abs(x.ravel())) >= 1:
            raise ValueError(f"check {name} levels")
        wavfile.write(out / "raw" / (name + ".wav"), RATE, x.astype("float32"))
        if x.ndim == 1:
            x = np.column_stack([x, x]) / np.sqrt(2)
        m = meter(x)
        y = x * 10 ** (min(-22 - m.lufs, -2.2 - m.true_peak) / 20)
        scaled = np.rint(y * 32767).astype("<i2")
        wavfile.write(out / "matched" / (name + ".wav"), RATE, scaled)
        result = meter(scaled / 32768)
        report[name] = dict(
            raw_lufs=m.lufs, matched_lufs=result.lufs, matched_dbtp=result.true_peak
        )
        return scaled

    score = load_score(SCORES_DIR / "07_pastoral_solo.toml")
    x = synthesize_score(score)
    winds = bed(len(x), score.tempo)
    save("reeds", winds)
    for name, flute in [("neutral", x), ("airy", synthesize_score(score.with_overrides(air=0.80)))]:
        save(name, flute)
        save(name + "-quartet", winds + TRIM * flute[:, None] / np.sqrt(2))
    if players:
        for name, seed in [
            ("rowan", None),
            ("mica", None),
            ("ember", 1),
            ("ember", 3),
            ("ember", 17),
        ]:
            key = name if seed is None else f"{name}-{seed}"
            sound, data = held(name, seed, studio=True)
            repeat, again = held(name, seed, studio=True)
            if not np.array_equal(sound, repeat) or data != again:
                raise ValueError(f"{key} did not reproduce")
            save(key, sound)
            report[key]["player"] = data
    (out / "pass.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")


def main():
    """Use the separate Studio checkout and optional player directory for an offline review."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--studio", required=True, type=Path)
    parser.add_argument("--players", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(args.studio.resolve() / "src"))
    if args.players:
        sys.path.insert(0, str(args.players.resolve()))
    review(_prepare_output_dir(args.output), args.players)


if __name__ == "__main__":
    main()
