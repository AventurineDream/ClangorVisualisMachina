"""Audition a named wind player on trumpet or tenor, or replay both checkpoints."""

import argparse
import hashlib
import time
import tomllib
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import tenor
import trumpet
from backing import rhythm
from bank import BODIES, location, names, read_body, save_body
from play import inspect, match, prepare, save
from player import Gesture, Load, bounded, profile
from trumpet import RATE, ROOT


@dataclass(frozen=True)
class Note:
    """Performance values only. Fingering and instrument hardware stay local."""

    start: int
    end: int
    midi: int
    velocity: float
    tongue: float
    breath: float
    join: bool
    release_ms: float
    gesture: Gesture


@dataclass(frozen=True)
class Line:
    """One list of sounding events and an explicit common ring-out."""

    notes: tuple
    seed: int
    fill: float = 0.82
    inhale_sound: float = 0
    rate: int = RATE

    @property
    def frames(self):
        """Include 450 ms of silence or ring-out after the final gate."""
        return self.notes[-1].end + round(0.45 * self.rate)


ATTACK = {"soft": 0.16, "normal": 0.5, "firm": 0.86}
BREATH = {"light": 0.62, "steady": 0.85, "full": 1.0}
RELEASE = {"taper off": 145, "short": 40, "regular": 72}


def read_line(path):
    """Read the common, deliberately small performance vocabulary."""
    data = tomllib.loads(Path(path).read_text())
    data.pop("title", None)
    intake = data.pop("inhale_sound", 0)
    bounded("inhale_sound", intake, 0, 1)
    fill = data.pop("fill", 0.82)
    bounded("fill", fill, 0, 1)
    tempo = data.pop("tempo", 100)
    bounded("tempo", tempo, 30, 240)
    seed = data.pop("seed", 113)
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("use an unsigned 32-bit seed")
    feel = data.pop("feel", "soft attack, steady breath, taper off")
    if not isinstance(feel, str):
        raise ValueError("use a string for feel")
    choices = [part.strip() for part in feel.split(",")]
    if (
        len(choices) != 3
        or not choices[0].endswith(" attack")
        or not choices[1].endswith(" breath")
    ):
        raise ValueError("try 'soft attack, steady breath, taper off'")
    rows = data.pop("notes", None)
    if data or not isinstance(rows, list) or not rows:
        raise ValueError("choose tempo, seed, fill, inhale_sound, feel and a nonempty notes array")
    notes = []
    scale = 60 * RATE / tempo
    for i, row in enumerate(rows, 1):
        try:
            if not isinstance(row, dict):
                raise ValueError("use a note table")
            at, beats, midi = row.pop("at"), row.pop("beats"), row.pop("midi")
            bounded("at", at, 0, 512)
            bounded("beats", beats, 0.01, 128)
            start, end = round(at * scale), round((at + beats) * scale)
            v = row.pop("velocity", 0.62)
            bounded("velocity", v, 0.05, 1)
            join = row.pop("join", False)
            if type(midi) is not int or not 0 <= midi <= 127:
                raise ValueError("supply integer sounding MIDI")
            if end > 120 * RATE or end - start < 0.075 * RATE:
                raise ValueError("use notes >=75 ms within a 120 second line")
            if type(join) is not bool or (join and (not notes or start != notes[-1].end)):
                raise ValueError("join=true needs a touching previous note")
            if notes and start < notes[-1].end:
                raise ValueError("one chair cannot overlap")
            stroke = ATTACK[row.pop("attack", choices[0].removesuffix(" attack"))]
            breath = BREATH[row.pop("breath", choices[1].removesuffix(" breath"))]
            release = RELEASE[row.pop("release", choices[2])]
            notes.append(Note(start, end, midi, v, stroke, breath, join, release, Gesture(**row)))
        except (KeyError, TypeError, ValueError) as err:
            raise ValueError(f"note {i}: {err}. Check at, beats, midi and the wind card.") from err
    return Line(tuple(notes), seed, fill, intake)


def perform_line(line, name, horn, folder=BODIES, setup=ROOT / "setups.toml"):
    """Reopen a body for every take. Keep all instrument choices out of the bank."""
    body = read_body(name, folder)
    setups = tomllib.loads(Path(setup).read_text())
    required = {
        "trumpet": {"pressure_kpa", "area_mm2", "bell_round"},
        "tenor": {"pressure_kpa", "area_mm2", "reed_hz", "closure_kpa"},
    }
    if (
        horn not in required
        or horn not in setups
        or not isinstance(setups[horn], dict)
        or set(setups[horn]) != required[horn]
    ):
        raise ValueError(f"check setup for {horn}, expected {sorted(required.get(horn, ()))}")
    hardware = setups[horn]
    report = dict(
        body=name,
        body_sha256=hashlib.sha256(location(name, folder).read_bytes()).hexdigest(),
        horn=horn,
        setup=hardware.copy(),
    )
    if horn == "tenor":
        x = tenor.render(line, body, report=report, **hardware)
    elif horn == "trumpet":
        notes = []
        for n in line.notes:
            e = trumpet.event(
                1,
                at=n.start / RATE,
                beats=(n.end - n.start) / RATE,
                midi=n.midi,
                velocity=n.velocity,
                tongue=n.tongue,
                join=n.join,
                breath=n.breath,
                ending="air" if n.release_ms > 100 else "stop" if n.release_ms < 50 else "original",
                release_ms=n.release_ms,
                bell_round=hardware["bell_round"],
            )
            notes.append(replace(e, gesture=n.gesture))
        score = trumpet.Score("Wind line", 60, line.seed, tuple(notes), body, line.fill)
        x = trumpet.render(
            score,
            report=report,
            inhale_sound=line.inhale_sound,
            load=Load(hardware["pressure_kpa"], hardware["area_mm2"]),
        )
    else:
        raise ValueError("choose trumpet or tenor")
    return x, report


def record(out, takes, label, score, render):
    """Check recall from disk and collect onset, pitch and gate-relative decay."""
    start = time.perf_counter()
    x, details = render()
    elapsed = time.perf_counter() - start
    again, second = render()
    if not np.array_equal(x, again) or details != second:
        raise RuntimeError(f"recall failed: {label}")
    if len(x) != score.frames or not np.isfinite(x).all() or max(abs(x)) >= 1:
        raise ValueError(f"check levels or duration in {label}")
    measurements = inspect(score, x)
    last = score.notes[-1]
    # Last 5 ms RMS block within 35 dB of the final note's strongest block.
    width = round(0.005 * RATE)
    tail = x[last.start :]
    blocks = tail[: len(tail) // width * width].reshape(-1, width)
    rms = np.sqrt(np.mean(blocks**2, axis=1))
    above = np.flatnonzero(rms > max(1e-8, rms.max() * 10 ** (-35 / 20)))
    end_ms = (
        round(float((last.start + (above[-1] + 1) * width - last.end) * 1000 / RATE), 2)
        if above.size
        else None
    )
    takes[label] = dict(
        seed=score.seed,
        seconds=len(x) / RATE,
        render_seconds=round(elapsed, 5),
        identical=True,
        player=details,
        end_minus_gate_ms=end_ms,
        **measurements,
        raw=save(out / "raw", label, x),
    )
    if details:
        print(label, details["body_sha256"][:12], *details["warnings"])
    return x


def replay(out, score_path, folder, body=None, horn=None, setup=ROOT / "setups.toml"):
    """Make a single requested take or the full two-by-two comparison and release pair."""
    out = prepare(out)
    line = read_line(score_path)
    line_hash = hashlib.sha256(Path(score_path).read_bytes()).hexdigest()
    takes = {}
    for instrument in [horn] if horn else ["trumpet", "tenor"]:
        for name in [body] if body else ["rowan", "mica"]:

            def play(who=name, which=instrument):
                return perform_line(read_line(score_path), who, which, folder, setup)

            label = f"{instrument}-{name}"
            record(out, takes, label, line, play)
            takes[label]["line_sha256"] = line_hash
            if (
                not horn
                and instrument == "tenor"
                and (
                    takes[label]["player"]["body_sha256"]
                    != takes[f"trumpet-{name}"]["player"]["body_sha256"]
                )
            ):
                raise RuntimeError(f"body changed during comparison: {name}")
    if not horn and not body:
        bed = rhythm(trumpet.load(ROOT / "lantern.toml"))
        takes["backing"] = dict(raw=save(out / "raw", "backing", bed))
        for title in ["release", "endings", "lantern"]:
            path = ROOT / f"{title}.toml"
            score = trumpet.load(path)
            for mode in ["original", "stop", "air"]:

                def play_release(source=path, ending=mode):
                    s = trumpet.load(source)
                    s = replace(s, notes=tuple(replace(n, ending=ending) for n in s.notes))
                    return trumpet.render(s), {}

                label = f"{title}-{mode}"
                x = record(out, takes, label, score, play_release)
                if title == "lantern":
                    takes[label + "-mix"] = dict(raw=save(out / "raw", label + "-mix", x + bed))
    return match(out, dict(sample_rate=RATE, takes=takes))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", nargs="?", type=Path)
    parser.add_argument("--line", type=Path, default=ROOT / "line.toml")
    parser.add_argument("--setup", type=Path, default=ROOT / "setups.toml")
    parser.add_argument("--bank", type=Path, default=BODIES)
    parser.add_argument("--body")
    parser.add_argument("--horn", choices=["trumpet", "tenor"])
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--list", action="store_true")
    action.add_argument("--save", nargs=2, metavar=("NAME", "BODY_TOML"))
    args = parser.parse_args()
    if args.list:
        print(*names(args.bank))
    elif args.save:
        name, path = args.save
        print(save_body(name, profile(tomllib.loads(Path(path).read_text())), args.bank))
    elif args.out:
        replay(args.out, args.line, args.bank, args.body, args.horn, args.setup)
    else:
        parser.error("supply a fresh output directory, --list or --save")
