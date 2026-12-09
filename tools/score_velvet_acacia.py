"""Realize the selected Velvet Acacia takes as deterministic Studio note scores.

The track documents supply the form, every chord and the eight-bar heads. This
arranger supplies only the recorded choices: short offbeat guitar fragments,
late backbeats, descending bass pickups, written woodwind breaths and sparse
theremin answers. Run from any directory; --check verifies the checked-in scores.
"""

from __future__ import annotations

import argparse
import itertools
import math
import random
import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALBUM = ROOT / "albums/B-05-velvet-acacia/A-01-every-path-leans-closer"
DRUMS, BASS, GUITAR, REED, HALO = ("Bram Moss", "Tavi Root", "Neri Coil", "Olin Reed", "Suri Halo")
PITCHES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
KEYS = {
    "Db": dict.fromkeys("BEADG", -1),
    "Fmin": dict.fromkeys("BEAD", -1),
    "Eb": dict.fromkeys("BEA", -1),
    "Ador": {"F": 1},
    "G": {"F": 1},
    "Bb": dict.fromkeys("BE", -1),
}


@dataclass(frozen=True)
class Section:
    """One metered form section, carrying its complete harmonic chart."""

    name: str
    bars: int
    chords: tuple[str, ...]


@dataclass(frozen=True)
class Movement:
    """Composition metadata and counted head events in eighth-note units."""

    card: dict
    sections: tuple[Section, ...]
    head: tuple[tuple[tuple[int | None, int], ...], ...]

    @property
    def number(self) -> int:
        """Return the album sequence number used for the fixed performance seed."""
        return self.card["number"]

    @property
    def duration(self) -> int:
        """Return the delivery duration, including the release, in seconds."""
        minutes, seconds = map(int, self.card["length"].split(":"))
        return 60 * minutes + seconds

    @property
    def tempo(self) -> float:
        """Return quarter or dotted-quarter pulses per minute."""
        return float(self.card["tempo"].split("=")[1])

    @property
    def compound(self) -> bool:
        """Return whether each pulse contains three eighth notes."""
        return self.card["meter"] == "12/8"


def read_movement(path: Path) -> Movement:
    """Read this album's deliberately simple chord charts and ABC head notation."""
    text = path.read_text()
    card = tomllib.loads(re.search(r"```toml\n(.*?)\n```", text, re.S)[1])["track"]
    chart = re.search(r"```chords\n(.*?)\n```", text, re.S)[1]
    chords: dict[str, list[str]] = {}
    label = ""
    for line in chart.splitlines():
        prefix, *bars = line.split("|")
        if prefix.strip():
            label = prefix.strip()
            chords[label] = []
        chords[label].extend(bar.strip() for bar in bars if bar.strip())
    form = re.search(r"### Form\n(.*?)\n### Harmony", text, re.S)[1]
    sections = []
    for name, bars in re.findall(r"^\| ([^|]+?) \| (\d+) \|", form, re.M):
        if len(chords[name]) != int(bars):
            raise ValueError(f"{path}: chord count does not match {name}")
        sections.append(Section(name, int(bars), tuple(chords[name])))
    abc = re.search(r"```abc\n(.*?)\n```", text, re.S)[1]
    key, music = re.search(r"^K:([^\n]+)\n(.*)", abc, re.M | re.S).groups()
    head = []
    for bar in music.replace("]", "").split("|"):
        if not bar.strip():
            continue
        notes = []
        for name, length in re.findall(r"([A-Ga-gz])(\d*)", bar):
            pitch = None
            if name != "z":
                pitch = 60 + PITCHES[name.upper()] + KEYS[key].get(name.upper(), 0)
                pitch += 12 if name.islower() else 0
            notes.append((pitch, int(length or 1)))
        if sum(length for _, length in notes) != (12 if card["meter"] == "12/8" else 8):
            raise ValueError(f"{path}: unsupported or uncounted head bar")
        head.append(tuple(notes))
    if len(head) != 8:
        raise ValueError(f"{path}: expected the commissioned eight-bar head")
    return Movement(card, tuple(sections), tuple(head))


def chord(symbol: str) -> tuple[int, tuple[int, ...]]:
    """Resolve root and chord tones, retaining minor thirds and borrowed harmony."""
    name, accidental, quality = re.fullmatch(r"([A-G])([b#]?)(.*)", symbol).groups()
    root = (PITCHES[name] + {"": 0, "b": -1, "#": 1}[accidental]) % 12
    intervals = {
        "maj9": (0, 4, 7, 11, 14),
        "m9": (0, 3, 7, 10, 14),
        "m7": (0, 3, 7, 10),
        "m7b5": (0, 3, 6, 10),
        "7": (0, 4, 7, 10),
        "9": (0, 4, 7, 10, 14),
        "13": (0, 4, 7, 10, 14, 21),
    }
    return root, intervals[quality]


def voicing(symbol: str, previous: tuple[int, ...]) -> tuple[int, ...]:
    """Choose a close three-note upper fragment with gentle voice leading."""
    root, tones = chord(symbol)
    selected = (tones[1], tones[3], tones[-1]) if len(tones) > 4 else tones[1:4]
    classes = [(root + interval) % 12 for interval in selected]
    candidates = [
        tuple(sorted(notes))
        for notes in itertools.product(*[[p + octave for octave in (48, 60, 72)] for p in classes])
        if min(notes) >= 55 and max(notes) <= 80 and max(notes) - min(notes) <= 16
    ]
    return min(
        candidates,
        key=lambda notes: (sum(abs(a - b) for a, b in zip(notes, previous, strict=True)), notes),
    )


class Session:
    """Bound event timing and reproducible small performance variations."""

    def __init__(self, movement: Movement):
        self.movement = movement
        self.rng = random.Random(5000 + movement.number)
        self.notes: list[dict] = []
        self.previous = (60, 65, 70)

    def note(self, member, beat, duration, midi, velocity, *, voice="", **controls):
        """Record one rig-compatible event without overrunning its delivery tail."""
        seconds = 60 / self.movement.tempo
        onset = max(0, beat * seconds + self.rng.uniform(-0.003, 0.003))
        length = min(duration * seconds, self.movement.duration - onset - 0.025)
        if length < 0.005:
            return
        event = dict(
            member=member,
            time=round(onset, 6),
            duration=round(length, 6),
            midi=midi,
            velocity=round(max(0.01, min(0.98, velocity)), 5),
        )
        if voice:
            event["voice"] = voice
        event.update(controls)
        self.notes.append(event)

    def head(self, member: str, start: int, local: int, level: float):
        """State one exact bar of the written head, preserving every rest."""
        offset = 0
        subdivision = 3 if self.movement.compound else 2
        for pitch, length in self.movement.head[local % 8]:
            if pitch is not None:
                self.note(
                    member,
                    start * 4 + offset / subdivision,
                    length / subdivision - 0.045,
                    pitch - (12 if member == REED else 0),
                    level * (0.83 + 0.13 * math.sin(local * 0.7 + offset)),
                    voice="head",
                    **({"pressure": 0.52} if member == REED else {}),
                )
            offset += length

    def level(self, section: Section, local: int) -> float:
        """Shape section dynamics and long phrases without a master-volume pump."""
        ratio = local / max(1, section.bars - 1)
        levels = {
            "Intro": 0.18 + 0.25 * ratio,
            "A1": 0.58,
            "B1": 0.51,
            "A2": 0.67,
            "Feature": 0.35 + 0.16 * ratio,
            "Bridge": 0.47 + 0.13 * ratio,
            "Return": 0.62 + 0.22 * ratio,
            "Coda": 0.48 * (1 - ratio) + 0.09,
        }
        return levels[section.name] * (0.96 + 0.04 * math.sin(local * 0.63))

    def kit(self, start: int, local: int, section: Section, level: float):
        """Keep the backbeat, shifted kick and conga ghost chosen in round one."""
        number = self.movement.number
        intro = section.name == "Intro"
        beat = start * 4
        if intro and local < 4 and number in (2, 3, 4, 5):
            if number == 4 and local == 1:
                self.note(DRUMS, beat + 1.5, 0.30, 65, 0.33, voice="timbale")
            return
        if intro and local < 4 and number == 6:
            for offset in (1.035, 3.035):
                self.note(DRUMS, beat + offset, 0.18, 37, 0.45 * level, voice="rim")
            self.note(DRUMS, beat + 3.5, 0.18, 63, 0.42 * level, voice="conga")
            return
        for offset, weight in ((0, 0.93), (8 / 3 if self.movement.compound else 2.5, 0.73)):
            self.note(DRUMS, beat + offset, 0.38, 36, weight * level, voice="kick")
        if not (intro and local < 4 and number in (1, 3)):
            for offset in (1.045, 3.045):
                self.note(DRUMS, beat + offset, 0.30, 38, 0.81 * level, voice="snare")
            self.note(
                DRUMS,
                beat + (11 / 3 if self.movement.compound else 3.5),
                0.22,
                63,
                0.46 * level,
                voice="conga",
                articulation="ghost",
            )
        if section.name != "Coda":
            offsets = [
                pulse + sub
                for pulse in range(4)
                for sub in ((0, 2 / 3) if self.movement.compound else (0, 0.5))
            ]
            for index, offset in enumerate(offsets):
                self.note(
                    DRUMS,
                    beat + offset,
                    0.14,
                    42,
                    level * (0.34 if index % 2 else 0.46) * self.rng.uniform(0.93, 1.07),
                    voice="hat",
                )
        if number == 4 and section.name == "Feature" and local % 16 == 6:
            self.note(
                DRUMS, beat + 3.5, 0.35, 65 if local < 16 else 66, level * 0.98, voice="timbale"
            )

    def bass(
        self, start: int, local: int, section: Section, symbol: str, following: str, level: float
    ):
        """Play short root/fifth answers and descend into every eighth-bar turn."""
        number = self.movement.number
        intro = section.name == "Intro"
        if intro and local < {1: 2, 2: 2, 3: 0, 4: 4, 5: 2, 6: 1}[number]:
            return
        root, tones = chord(symbol)
        low = 36 + root
        if low > 43:
            low -= 12
        if intro and number == 3 and local < 4:
            for pulse in range(4):
                self.note(BASS, start * 4 + pulse, 0.63, low, level * 0.90, voice="pocket")
            return
        feature = section.name == "Feature"
        if feature and number == 3 and local < 16:
            pitches = (low + 12, low + (tones[1] if local % 4 < 2 else 7) + 12)
            for offset, pitch in zip((0.1, 2.0), pitches, strict=True):
                self.note(
                    BASS,
                    start * 4 + offset,
                    0.73,
                    pitch,
                    level * (1.45 if local % 4 < 2 else 1.15),
                    voice="feature",
                )
            return
        if feature and number == 5 and local % 4 >= 2:
            for offset, interval in ((0.15, 12), (1.65, tones[1] + 12)):
                self.note(
                    BASS, start * 4 + offset, 0.43, low + interval, level * 1.32, voice="feature"
                )
            return
        pattern = [(0, low, 0.64), (1.75, low + (6 if tones[2] == 6 else 7), 0.42)]
        if not feature:
            if local % 8 == 7:
                target = 36 + chord(following)[0]
                if target > 43:
                    target -= 12
                pattern.extend(
                    (offset, target + interval, 0.22)
                    for offset, interval in ((2.75, 7), (3.25, 5), (3.75, 2))
                )
            else:
                pattern.append((3.3, low + 12, 0.34))
        for offset, pitch, length in pattern:
            self.note(
                BASS,
                start * 4 + offset,
                length,
                pitch,
                level * (0.88 if offset == 0 else 0.73),
                voice="pocket",
            )

    def guitar(self, start: int, local: int, section: Section, symbol: str, level: float):
        """Trade one head statement for close offbeat comping and the chosen solos."""
        number = self.movement.number
        intro = section.name == "Intro"
        if intro and local < {1: 4, 2: 4, 3: 4, 4: 0, 5: 0, 6: 4}[number]:
            return
        if section.name == "A1" and local < 8:
            self.head(GUITAR, start, local, level)
            return
        fragment = voicing(symbol, self.previous)
        self.previous = fragment
        if intro and number == 5 and local < 4:
            if local % 2 == 0:
                self.note(GUITAR, start * 4 + 0.5, 1.0, fragment[1], level * 0.8, voice="intro")
            return
        feature = section.name == "Feature"
        if feature and local % 4 == 3:
            return
        if feature and (number == 2 or (number == 4 and local % 16 >= 8)):
            root, _ = chord(symbol)
            base = 60 + root
            cells = ((0.5, 7, 0.45), (1.5, 2, 0.7))
            if local % 4 == 2:
                cells += ((2.5, 3 if "m" in symbol and "maj" not in symbol else 4, 0.35),)
            for offset, interval, length in cells:
                self.note(
                    GUITAR,
                    start * 4 + offset,
                    length,
                    base + interval,
                    level * 1.28,
                    voice="feature",
                    articulation="tenuto",
                )
            return
        offsets = (0.5, 2.5) if intro else (1.5, 3.5)
        if section.name == "Return" and local >= section.bars // 2:
            offsets = (0.5, 1.5, 2.5, 3.5)
        if feature:
            offsets = (1.5,)
        if section.name == "Coda":
            offsets = (1.5,) if local % 2 else (0.5, 2.5)
        pitches = (
            fragment[:2]
            if (intro and number == 4 and local < 4) or section.name == "Coda"
            else fragment
        )
        for offset in offsets:
            for index, pitch in enumerate(pitches):
                self.note(
                    GUITAR,
                    start * 4 + offset + index * 0.008,
                    0.28 if section.name != "Coda" else 0.55,
                    pitch,
                    level * (0.70 + 0.055 * index),
                    voice="comp",
                    articulation="muted",
                )

    def reed(self, start: int, local: int, section: Section, symbol: str, level: float):
        """Let the written low head breathe and give the feature its own space."""
        number = self.movement.number
        if section.name == "Intro":
            if number == 2:
                self.head(REED, start, local, level * 1.7)
            return
        if section.name == "A1":
            if local >= 8:
                self.head(REED, start, local, level)
            return
        if section.name in ("A2", "Return"):
            self.head(REED, start, local, level)
            return
        root, tones = chord(symbol)
        base = 48 + root
        if section.name == "Feature":
            if number == 1:
                if local % 8 < 2:
                    return
                intervals = (tones[1], tones[2], tones[3], 14, tones[3], tones[2])
                for offset, interval in (
                    (0.5, intervals[(local - 2) % 6]),
                    (2.0, intervals[(local - 1) % 6]),
                ):
                    self.note(
                        REED,
                        start * 4 + offset,
                        0.75,
                        base + interval,
                        level * 1.28,
                        voice="feature",
                        pressure=0.56,
                    )
                return
            if number == 5:
                if local % 4 >= 2:
                    return
                for offset, interval in ((0.15, tones[1]), (1.25, 7), (2.1, 14)):
                    self.note(
                        REED,
                        start * 4 + offset,
                        0.58,
                        base + interval,
                        level * 1.12,
                        voice="feature",
                        pressure=0.51,
                    )
                return
            if local % 8 < 6:
                return
        elif section.name == "Coda":
            if local not in (1, 3, 5):
                return
        elif local % 4 < 2:
            return
        for offset, interval in ((0.5, tones[1]), (2.0, tones[-1])):
            self.note(
                REED,
                start * 4 + offset,
                0.82,
                base + interval,
                level * 0.67,
                voice="answer",
                pressure=0.36,
            )

    def halo(self, start: int, local: int, section: Section, symbol: str, level: float):
        """Place quiet chord-tone answers, with a single short feature approach."""
        number = self.movement.number
        root, tones = chord(symbol)
        if section.name == "Intro":
            if number == 3 and local == 1:
                self.note(
                    HALO,
                    start * 4 + 2,
                    1.6,
                    72 + root + tones[1],
                    0.30,
                    voice="intro",
                    vibrato_depth=0.08,
                    vibrato_delay=0.65,
                )
            if number == 5 and local == 0:
                self.note(
                    HALO,
                    start * 4,
                    5.8,
                    72 + root + 7,
                    0.27,
                    voice="intro",
                    vibrato_depth=0,
                    vibrato_delay=0.8,
                )
            return
        if section.name == "Return" and local >= section.bars - 8:
            return
        feature = section.name == "Feature"
        if feature and number == 6:
            if local % 4 == 0:
                pitch = 72 + root + (tones[1] if (local // 4) % 2 == 0 else 2)
                self.note(
                    HALO,
                    start * 4 + 0.2,
                    5.8,
                    pitch,
                    level * 1.22,
                    voice="feature",
                    glide_from=pitch - 1,
                    glide_seconds=0.12,
                    vibrato_depth=0.08,
                    vibrato_delay=0.65,
                )
            return
        if feature and number == 3 and local >= 16:
            if local % 4 == 0:
                pitch = 72 + root + tones[1]
                self.note(
                    HALO,
                    start * 4 + 0.25,
                    5.5,
                    pitch,
                    level * 1.15,
                    voice="feature",
                    glide_from=pitch - 1,
                    glide_seconds=0.12,
                    vibrato_depth=0.08,
                    vibrato_delay=0.65,
                )
            return
        if local % 4 != 3:
            return
        # Bars four and eight contain the head's written breath in both meters.
        pitch = 72 + root + (tones[1] if (local // 4) % 2 == 0 else 7)
        controls = dict(vibrato_depth=0.08, vibrato_rate=4.8, vibrato_delay=0.55)
        if feature and local % 8 == 3:
            controls.update(glide_from=pitch - 1, glide_seconds=0.12)
        self.note(HALO, start * 4 + 2.25, 1.4, pitch, level * 0.58, voice="answer", **controls)

    def perform(self) -> list[dict]:
        """Arrange all sections, then let the last charted guitar dyad decay."""
        start = 0
        chart = tuple(
            itertools.chain.from_iterable(section.chords for section in self.movement.sections)
        )
        for section in self.movement.sections:
            for local, symbol in enumerate(section.chords):
                level = self.level(section, local)
                # Section-boundary pickups aim at the next section, including the bridge.
                following = chart[min(start + 1, len(chart) - 1)]
                self.kit(start, local, section, level)
                self.bass(start, local, section, symbol, following, level)
                self.guitar(start, local, section, symbol, level)
                self.reed(start, local, section, symbol, level)
                self.halo(start, local, section, symbol, level)
                start += 1
        end = start * 4
        final = voicing(self.movement.sections[-1].chords[-1], self.previous)
        for pitch in final[:2]:
            self.note(GUITAR, end - 0.12, 6.0, pitch, 0.24, voice="release")
        return sorted(self.notes, key=lambda note: (note["time"], note["member"], note["midi"]))


def score_text(movement: Movement) -> str:
    """Serialize a complete repeatable rig score with no renderer-specific shortcut."""
    notes = Session(movement).perform()
    lines = [
        f'title = "{movement.card["title"]}"',
        f"duration = {movement.duration}",
        f"tempo = {movement.tempo:g}",
        "beats_per_bar = 4",
        f"seed = {5000 + movement.number}",
        f'scene = "{movement.card["slug"]}"',
        f'key = "{movement.card["key"]}"',
    ]
    for note in notes:
        lines.extend(("", "[[notes]]"))
        for key, value in note.items():
            lines.append(f'{key} = "{value}"' if isinstance(value, str) else f"{key} = {value}")
    return "\n".join(lines) + "\n"


def main() -> int:
    """Generate the six Studio inputs, or compare them without modifying files."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--output", type=Path, default=ALBUM / "performance")
    args = parser.parse_args()
    if not args.check:
        args.output.mkdir(parents=True, exist_ok=True)
    for path in sorted((ALBUM / "tracks").glob("*.md")):
        movement = read_movement(path)
        text = score_text(movement)
        target = args.output / f"{movement.number:02}.toml"
        if args.check:
            if not target.exists() or target.read_text() != text:
                raise ValueError(f"stale performance: {target}")
        else:
            target.write_text(text)
        print(f"{target.name}: {text.count('[[notes]]')} events, {movement.duration}s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
