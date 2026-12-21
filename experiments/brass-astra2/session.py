"""One wind player's offline session. Score blocks share one respiratory clock."""

import copy
import hashlib
import tomllib
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import tenor
import trumpet
from bank import read_body
from player import Load, Timeline, bounded, inhalation
from respiration import Playing, deliver
from scipy import signal
from winds import RATE, ROOT, brass_score, parse_line

# Adapter speaking thresholds in fractions of that horn's pressure scale.
THRESHOLD = {"trumpet": 0.005, "tenor": 0.06}


def flatten(data, default):
    """A tie extends its original gesture, even across a new block."""
    blocks = data.pop("blocks", None)
    if blocks is not None and "notes" in data:
        raise ValueError("choose notes or blocks, not both")
    if blocks is None:
        blocks = [dict(notes=data.pop("notes", []))]
    if not isinstance(blocks, list) or not blocks:
        raise ValueError("supply notes or ordered blocks")
    notes, horns, splits = [], [], []
    for i, block in enumerate(blocks):
        if not isinstance(block, dict) or set(block) - {"notes", "horn"} or not block.get("notes"):
            raise ValueError("a block needs notes and optionally a horn, never another fill")
        if not isinstance(block["notes"], list):
            raise ValueError("supply an array of notes")
        horn = block.get("horn", default)
        if not isinstance(horn, str) or horn not in THRESHOLD:
            raise ValueError("choose trumpet or tenor")
        for j, row in enumerate(block["notes"]):
            if not isinstance(row, dict) or not {"at", "beats", "midi"} <= row.keys():
                raise ValueError("supply at, beats and sounding midi")
            bounded("at", row["at"], 0, 512)
            bounded("beats", row["beats"], 0.01, 128)
            if i and not j:
                splits.append(row["at"])
            tie = row.pop("tie", False)
            if type(tie) is not bool:
                raise ValueError("tie must be a boolean")
            if type(row["midi"]) is not int:
                raise ValueError("use integer sounding midi")
            if tie:
                if (
                    not notes
                    or horns[-1] != horn
                    or notes[-1]["midi"] != row["midi"]
                    or set(row) != {"at", "beats", "midi"}
                    or abs(notes[-1]["at"] + notes[-1]["beats"] - row["at"]) > 1e-8
                ):
                    raise ValueError(
                        "tie only touching identical pitches on the same horn, inherit all gestures"
                    )
                notes[-1]["beats"] += row["beats"]
                continue
            if row.get("join") and horns and horn != horns[-1]:
                raise ValueError("start a fresh articulation on a horn swap")
            notes.append(row)
            horns.append(horn)
    data["notes"] = notes
    return horns, splits


@dataclass
class Take:
    """A prepared control performance. Audio is optional and consumes this exact solution."""

    line: object
    name: str
    body: object
    tempo: float
    meter: int
    horns: list
    parts: dict
    demand: np.ndarray
    timeline: Timeline
    air: object
    motion: Playing
    wheeze: np.ndarray
    details: dict

    def audio(self):
        """Render each continuous bore once. Apply intake once across all horns."""
        x = np.zeros(self.line.frames)
        for horn, (score, setup, load) in self.parts.items():
            if horn == "trumpet":
                x += trumpet.render(score, load=load, motion=self.motion, delivered=self.air)
            else:
                x += tenor.render(
                    score, self.body, report={}, motion=self.motion, delivered=self.air, **setup
                )
        if self.line.inhale_sound:
            intake = inhalation(self.air, RATE, len(x), self.line.seed, self.line.inhale_sound)
            surf = self.details.get("habit", {}).get("surf", 0) * self.line.motion
            if surf:
                # Slow changes in opening colour an actual intake, never an empty rest.
                t = np.arange(len(x)) / RATE
                rng = np.random.default_rng([self.line.seed, 113, 13])
                sound = signal.sosfilt(
                    signal.butter(2, [150, 1150], fs=RATE, btype="bandpass", output="sos"),
                    rng.normal(size=len(x)),
                )
                q = self.air.sample(self.air.intake, len(x))
                shape = signal.lfilter([0.0016], [1, -0.9984], q)
                wash = (
                    0.014
                    * self.line.inhale_sound
                    * sound
                    * shape
                    * (0.8 + 0.27 * np.sin(t * 8.5) + 0.16 * np.sin(t * 13))
                )
                intake = (1 - 0.74 * surf) * intake + surf * wash
            x += intake
            if self.wheeze.any():
                rng = np.random.default_rng([self.line.seed, 113, 12])
                hiss = signal.lfilter(
                    *signal.iirpeak(1290, 9, fs=RATE), rng.standard_normal(len(x))
                )
                shaped = signal.lfilter([0.002], [1, -0.998], self.air.sample(self.wheeze, len(x)))
                x += 0.07 * shaped * hiss
        return x

    def chunks(self, boundaries):
        """Buffer the continuous offline horn and emit non-overlapping PCM views."""
        x = self.audio()
        if any(type(i) is not int or not 0 < i < len(x) for i in boundaries) or sorted(
            set(boundaries)
        ) != list(boundaries):
            raise ValueError("use ascending interior sample boundaries")
        yield from np.split(x, boundaries)


def prepare_take(source, *, chunks=()):
    """Forecast without running either acoustic solver. No body or score mutation."""
    data = (
        copy.deepcopy(source)
        if isinstance(source, dict)
        else tomllib.loads(Path(source).read_text())
    )
    tempo = data.get("tempo", 100)
    meter = data.pop("meter", 4)
    if type(meter) is not int or not 1 <= meter <= 16:
        raise ValueError("use 1 to 16 quarter notes per bar")
    name = data.pop("body", "rowan")
    body = read_body(name)
    horns, splits = flatten(data, data.pop("horn", "trumpet"))
    lanes = {
        key: data.pop(key, default)
        for key, default in (("smoke", 0), ("tension", 0.5), ("aperture", 0.5), ("rasp", 0))
    }
    line = parse_line(data)
    setups = tomllib.loads((ROOT / "setups.toml").read_text())
    parts = {}
    noise = {}
    demand = np.zeros(line.frames)
    for horn in dict.fromkeys(horns):
        setup = setups[horn]
        load = Load(setup["pressure_kpa"], setup["area_mm2"])
        notes = tuple(n for n, h in zip(line.notes, horns, strict=True) if h == horn)
        part = replace(line, notes=notes, duration=line.frames, inhale_sound=0)
        if horn == "trumpet":
            part = brass_score(part, body, setup)
            controls = trumpet.controls(part)
            demand += controls[2]
            noise[horn] = hashlib.sha256(controls[4]).hexdigest()
            del controls
        else:
            _, request, sound, _ = tenor.controls(part)
            demand += request
            noise[horn] = hashlib.sha256(sound).hexdigest()
        parts[horn] = (part, setup, load)
    edges = [round(beat * 60 * RATE / tempo) for beat in splits] + list(chunks)
    if any(type(k) is not int or not 0 < k < line.frames for k in edges):
        raise ValueError("use interior sample offsets for chunks")
    loads = [parts[horn][2] for horn in horns]
    timeline, air, motion, wheeze, info = deliver(
        line, name, body, demand, loads, tempo, edges=edges, lanes=lanes
    )
    info["noise_sha256"] = noise
    return Take(
        line, name, body, tempo, meter, horns, parts, demand, timeline, air, motion, wheeze, info
    )
