"""Local TOML score parser and control-trajectory builder for clarinet-carbon.

This adapter is intentionally self-contained inside ``experiments/clarinet-carbon/``
so the prototype stays decoupled from shared Studio files until V2 reed interfaces
are agreed on tracker #89 / #90 / #96.
"""

from __future__ import annotations

import math
import tomllib
from dataclasses import dataclass
from pathlib import Path

# Concert (sounding) compass of an ordinary Bb soprano clarinet: written E3..A6 -> D3..G6.
MIN_SOUNDING_MIDI = 50.0
MAX_SOUNDING_MIDI = 91.0
ARTICULATIONS = frozenset({"tongued", "legato", "staccato"})


@dataclass(frozen=True, slots=True)
class ClarinetNote:
    """One timed sounding clarinet event with an optional normalized breath curve."""

    midi: float
    onset_seconds: float
    duration_seconds: float
    velocity: float = 0.65
    articulation: str = "tongued"
    breath_curve: tuple[tuple[float, float], ...] | None = None

    def __post_init__(self) -> None:
        """Validate physical clarinet range and normalized control bounds."""
        if not (math.isfinite(self.midi) and MIN_SOUNDING_MIDI <= self.midi <= MAX_SOUNDING_MIDI):
            raise ValueError(
                f"sounding midi {self.midi} outside Bb clarinet range "
                f"[{MIN_SOUNDING_MIDI}, {MAX_SOUNDING_MIDI}]"
            )
        if not math.isfinite(self.onset_seconds) or self.onset_seconds < 0.0:
            raise ValueError("note onset must be a finite non-negative time")
        if not math.isfinite(self.duration_seconds) or not (0.02 <= self.duration_seconds <= 120.0):
            raise ValueError("note duration must be in [0.02, 120.0] seconds")
        if not math.isfinite(self.velocity) or not (0.0 < self.velocity <= 1.0):
            raise ValueError("note velocity must be in (0.0, 1.0]")
        if self.articulation not in ARTICULATIONS:
            choices = sorted(ARTICULATIONS)
            raise ValueError(f"unknown articulation {self.articulation!r}; expected {choices}")
        if self.breath_curve is not None:
            if len(self.breath_curve) < 2:
                raise ValueError("breath curve requires at least 2 breakpoints")
            prev_u = -1.0
            for u, level in self.breath_curve:
                if not (math.isfinite(u) and 0.0 <= u <= 1.0):
                    raise ValueError("breath curve progress u must be in [0.0, 1.0]")
                if u < prev_u:
                    raise ValueError("breath curve progress u must be non-decreasing")
                if not (math.isfinite(level) and 0.0 <= level <= 1.0):
                    raise ValueError("breath curve level must be in [0.0, 1.0]")
                prev_u = u

    @property
    def gate_seconds(self) -> float:
        """Return active breath-supported gate duration before note release."""
        if self.articulation == "staccato":
            return max(0.035, min(self.duration_seconds * 0.48, self.duration_seconds - 0.02))
        return self.duration_seconds


@dataclass(frozen=True, slots=True)
class ClarinetScore:
    """Validated monophonic clarinet phrase ready for waveguide synthesis."""

    title: str
    notes: tuple[ClarinetNote, ...]
    tempo: float = 96.0
    sample_rate: int = 44_100
    seed: int = 97
    tail_seconds: float = 0.35

    def __post_init__(self) -> None:
        """Enforce non-overlapping monophonic ordering and valid audio framing."""
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("score title must be a nonempty string")
        if not self.notes:
            raise ValueError("score must contain at least one note")
        if not (math.isfinite(self.tempo) and 20.0 <= self.tempo <= 320.0):
            raise ValueError("tempo must be in [20.0, 320.0] BPM")
        if not isinstance(self.sample_rate, int) or not (22_050 <= self.sample_rate <= 96_000):
            raise ValueError("sample_rate must be an integer in [22050, 96000]")
        if not (math.isfinite(self.tail_seconds) and 0.05 <= self.tail_seconds <= 10.0):
            raise ValueError("tail_seconds must be in [0.05, 10.0]")
        for idx in range(1, len(self.notes)):
            prev = self.notes[idx - 1]
            curr = self.notes[idx]
            if curr.onset_seconds < prev.onset_seconds - 1e-9:
                raise ValueError("notes must be ordered by non-decreasing onset time")
            if curr.onset_seconds < prev.onset_seconds + prev.duration_seconds - 1e-6:
                raise ValueError(f"monophonic clarinet notes {idx - 1} and {idx} overlap in time")

    @property
    def total_seconds(self) -> float:
        """Return full render duration including the post-release silence tail."""
        last_end = max(n.onset_seconds + n.duration_seconds for n in self.notes)
        return last_end + self.tail_seconds


def _parse_breath(raw: object) -> tuple[tuple[float, float], ...] | None:
    """Normalize optional breath input from uniform list or [u, level] pairs."""
    if raw is None:
        return None
    if not isinstance(raw, list) or len(raw) < 2:
        raise ValueError("breath must be a list of at least 2 numbers or [u, level] pairs")
    if isinstance(raw[0], list):
        pairs: list[tuple[float, float]] = []
        for item in raw:
            if not isinstance(item, list) or len(item) != 2:
                raise ValueError("breath breakpoint pairs must each have [u, level]")
            u, level = item
            if not isinstance(u, int | float) or not isinstance(level, int | float):
                raise ValueError("breath breakpoint entries must be numbers")
            pairs.append((float(u), float(level)))
        return tuple(pairs)
    count = len(raw)
    uniform: list[tuple[float, float]] = []
    for idx, val in enumerate(raw):
        if not isinstance(val, int | float) or isinstance(val, bool):
            raise ValueError("breath values must be numeric")
        uniform.append((idx / (count - 1), float(val)))
    return tuple(uniform)


def parse_score_text(text: str) -> ClarinetScore:
    """Parse a tiny TOML clarinet score string into a validated ``ClarinetScore``."""
    data = tomllib.loads(text)
    allowed_top = {"title", "tempo", "sample_rate", "seed", "tail_seconds", "notes"}
    unknown_top = set(data) - allowed_top
    if unknown_top:
        raise ValueError(f"unknown score fields: {sorted(unknown_top)}")

    title = data.get("title", "Untitled clarinet study")
    tempo = float(data.get("tempo", 96.0))
    if not (math.isfinite(tempo) and 20.0 <= tempo <= 320.0):
        raise ValueError("tempo must be in [20.0, 320.0] BPM")
    sample_rate = data.get("sample_rate", 44_100)
    if isinstance(sample_rate, bool) or not isinstance(sample_rate, int):
        raise ValueError("sample_rate must be an integer")
    seed = data.get("seed", 97)
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")
    tail_seconds = float(data.get("tail_seconds", 0.35))

    raw_notes = data.get("notes")
    if not isinstance(raw_notes, list) or not raw_notes:
        raise ValueError("score requires a non-empty [[notes]] list")

    sec_per_beat = 60.0 / tempo
    parsed_notes: list[ClarinetNote] = []
    allowed_note = {
        "midi",
        "time",
        "beat",
        "duration",
        "beats",
        "velocity",
        "articulation",
        "legato",
        "breath",
    }
    for idx, entry in enumerate(raw_notes):
        if not isinstance(entry, dict):
            raise ValueError(f"note {idx} must be a table")
        unknown = set(entry) - allowed_note
        if unknown:
            raise ValueError(f"note {idx} has unknown fields: {sorted(unknown)}")
        if "midi" not in entry:
            raise ValueError(f"note {idx} missing required 'midi'")

        has_time = "time" in entry
        has_beat = "beat" in entry
        if has_time == has_beat:
            raise ValueError(f"note {idx} must specify exactly one of 'time' or 'beat'")
        onset = float(entry["time"]) if has_time else float(entry["beat"]) * sec_per_beat

        has_dur = "duration" in entry
        has_beats = "beats" in entry
        if has_dur == has_beats:
            raise ValueError(f"note {idx} must specify exactly one of 'duration' or 'beats'")
        duration = float(entry["duration"]) if has_dur else float(entry["beats"]) * sec_per_beat

        velocity = float(entry.get("velocity", 0.65))
        if "articulation" in entry and "legato" in entry:
            raise ValueError(f"note {idx} cannot specify both 'articulation' and 'legato'")
        if "legato" in entry:
            if not isinstance(entry["legato"], bool):
                raise ValueError(f"note {idx} 'legato' must be a boolean")
            articulation = "legato" if entry["legato"] else "tongued"
        else:
            articulation = str(entry.get("articulation", "tongued"))

        parsed_notes.append(
            ClarinetNote(
                midi=float(entry["midi"]),
                onset_seconds=onset,
                duration_seconds=duration,
                velocity=velocity,
                articulation=articulation,
                breath_curve=_parse_breath(entry.get("breath")),
            )
        )

    parsed_notes.sort(key=lambda n: n.onset_seconds)
    return ClarinetScore(
        title=str(title),
        notes=tuple(parsed_notes),
        tempo=tempo,
        sample_rate=sample_rate,
        seed=seed,
        tail_seconds=tail_seconds,
    )


def load_score(path: str | Path) -> ClarinetScore:
    """Read and validate a TOML clarinet score file from disk."""
    return parse_score_text(Path(path).read_text(encoding="utf-8"))
