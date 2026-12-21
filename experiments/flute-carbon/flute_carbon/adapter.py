"""TOML score and gesture adapter aligned with CVM V2 #90 and #95 wind units.

Supports both minimal low-context scores (only ``midi``, ``beat``, ``beats``) and
expressive continuous gestures (``breath``, ``embouchure``, ``tongue``, ``air``,
``vibrato``, ``bend``) written as scalars, uniform lists, or normalized
``[[fraction, value], ...]`` gate curves.
"""

from __future__ import annotations

import itertools
import math
import tomllib
from dataclasses import dataclass, replace
from pathlib import Path

MIDI_MIN = 59.0  # B3 (Boehm B-foot concert flute)
MIDI_MAX = 96.0  # C7
DEFAULT_RATE = 44_100

_TOP_FIELDS = frozenset({"title", "tempo", "sample_rate", "seed", "tail_seconds", "synth", "notes"})
_SYNTH_FIELDS = frozenset(
    {
        "breath",
        "embouchure",
        "tongue",
        "air",
        "vibrato",
        "vibrato_rate_hz",
        "bend",
        "release_ms",
        "glide_ms",
    }
)
_NOTE_FIELDS = frozenset(
    {
        "midi",
        "at",
        "beat",
        "time",
        "beats",
        "duration",
        "velocity",
        "articulation",
        "legato",
        "join",
        "breath",
        "embouchure",
        "tongue",
        "air",
        "vibrato",
        "vibrato_rate_hz",
        "bend",
        "release_ms",
        "glide_ms",
        "overblow_octave",
    }
)
_ARTICULATIONS = frozenset({"tongued", "legato", "staccato", "breath"})

Curve = tuple[tuple[float, float], ...]


def _is_number(value: object) -> bool:
    """Return True for finite int/float values while rejecting booleans."""
    return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)


def _check_range(label: str, value: object, low: float, high: float) -> float:
    """Validate that ``value`` is a finite number within ``[low, high]``."""
    if not _is_number(value):
        raise ValueError(f"{label} must be a finite number in [{low}, {high}]")
    num = float(value)
    if not (low <= num <= high):
        raise ValueError(f"{label} must be in [{low}, {high}], got {num}")
    return num


def parse_curve(label: str, raw: object, default: float) -> Curve:
    """Normalize a 0..1 gesture from a scalar, uniform list, or [u, value] knots."""
    if raw is None:
        return ((0.0, default), (1.0, default))
    if _is_number(raw):
        val = _check_range(label, raw, 0.0, 1.0)
        return ((0.0, val), (1.0, val))
    if not isinstance(raw, list) or not raw:
        raise ValueError(
            f"{label} expects a number in [0, 1], [v0, v1, ...], or [[u, v], ...] knots"
        )
    if isinstance(raw[0], list):
        if len(raw) < 2:
            raise ValueError(f"{label} knot list needs at least 2 [fraction, value] pairs")
        knots: list[tuple[float, float]] = []
        prev_u = -1.0
        for item in raw:
            if not isinstance(item, list) or len(item) != 2:
                raise ValueError(f"{label} knots must each be [fraction, value]")
            u = _check_range(f"{label} fraction", item[0], 0.0, 1.0)
            v = _check_range(label, item[1], 0.0, 1.0)
            if u <= prev_u:
                raise ValueError(f"{label} knot fractions must increase strictly")
            prev_u = u
            knots.append((u, v))
        return tuple(knots)
    if len(raw) == 1:
        val = _check_range(label, raw[0], 0.0, 1.0)
        return ((0.0, val), (1.0, val))
    count = len(raw)
    uniform: list[tuple[float, float]] = []
    for idx, item in enumerate(raw):
        val = _check_range(label, item, 0.0, 1.0)
        uniform.append((idx / (count - 1), val))
    return tuple(uniform)


def eval_curve(curve: Curve, u: float) -> float:
    """Evaluate a piecewise-linear normalized gate curve at ``u`` in ``[0, 1]``."""
    if len(curve) == 1 or u <= curve[0][0]:
        return curve[0][1]
    if u >= curve[-1][0]:
        return curve[-1][1]
    for (u0, v0), (u1, v1) in itertools.pairwise(curve):
        if u <= u1:
            span = max(1e-9, u1 - u0)
            return v0 + (v1 - v0) * ((u - u0) / span)
    return curve[-1][1]


@dataclass(frozen=True, slots=True)
class FluteDefaults:
    """Score-level default performance settings (equivalent to #90 ``synth.*``)."""

    breath: float = 0.76
    embouchure: float = 0.50
    tongue: float = 0.48
    air: float = 0.34
    vibrato: float = 0.14
    vibrato_rate_hz: float = 5.3
    bend: float = 0.50
    release_ms: float = 75.0
    glide_ms: float = 22.0


@dataclass(frozen=True, slots=True)
class FluteNote:
    """One validated monophonic concert-flute note and its continuous gestures."""

    midi: float
    onset_seconds: float
    duration_seconds: float
    velocity: float = 0.68
    articulation: str = "tongued"
    breath: Curve = ((0.0, 0.76), (1.0, 0.76))
    embouchure: Curve = ((0.0, 0.50), (1.0, 0.50))
    tongue: float = 0.48
    air: Curve = ((0.0, 0.34), (1.0, 0.34))
    vibrato: Curve = ((0.0, 0.14), (1.0, 0.14))
    vibrato_rate_hz: float = 5.3
    bend: Curve = ((0.0, 0.50), (1.0, 0.50))
    release_ms: float = 75.0
    glide_ms: float = 22.0
    overblow_octave: bool = False

    @property
    def end_seconds(self) -> float:
        """Gate release timestamp in seconds."""
        return self.onset_seconds + self.duration_seconds

    @property
    def joined(self) -> bool:
        """True when this step continues the previous breath without re-tonguing."""
        return self.articulation == "legato"


@dataclass(frozen=True, slots=True)
class FluteScore:
    """Validated monophonic concert-flute performance score."""

    title: str
    notes: tuple[FluteNote, ...]
    tempo: float = 96.0
    sample_rate: int = DEFAULT_RATE
    seed: int = 99
    tail_seconds: float = 0.40
    defaults: FluteDefaults = FluteDefaults()

    @property
    def total_seconds(self) -> float:
        """Total rendered duration in seconds including post-release room/bore tail."""
        last_end = max((n.end_seconds for n in self.notes), default=0.0)
        return last_end + self.tail_seconds

    def with_overrides(
        self,
        *,
        embouchure: float | None = None,
        air: float | None = None,
        breath_scale: float | None = None,
        vibrato: float | None = None,
    ) -> FluteScore:
        """Return a copy with uniform gesture adjustments for matched A/B listening."""
        updated: list[FluteNote] = []
        for note in self.notes:
            n = note
            if embouchure is not None:
                val = _check_range("embouchure", embouchure, 0.0, 1.0)
                n = replace(n, embouchure=((0.0, val), (1.0, val)))
            if air is not None:
                val = _check_range("air", air, 0.0, 1.0)
                n = replace(n, air=((0.0, val), (1.0, val)))
            if vibrato is not None:
                val = _check_range("vibrato", vibrato, 0.0, 1.0)
                n = replace(n, vibrato=((0.0, val), (1.0, val)))
            if breath_scale is not None:
                scale = _check_range("breath_scale", breath_scale, 0.0, 2.0)
                scaled = tuple((u, min(1.0, max(0.0, v * scale))) for u, v in n.breath)
                n = replace(n, breath=scaled)
            updated.append(n)
        return replace(self, notes=tuple(updated))


def _unknown_field_error(scope: str, unknown: set[str], valid: frozenset[str]) -> ValueError:
    """Format an actionable validation error suggesting valid field names."""
    bad = ", ".join(repr(k) for k in sorted(unknown))
    allowed = ", ".join(sorted(valid))
    return ValueError(f"unknown {scope} setting {bad}; valid options: {allowed}")


def _parse_defaults(raw: object) -> FluteDefaults:
    """Validate optional score-level ``[synth]`` defaults."""
    if raw is None:
        return FluteDefaults()
    if not isinstance(raw, dict):
        raise ValueError("synth must be a TOML table")
    unknown = set(raw) - _SYNTH_FIELDS
    if unknown:
        raise _unknown_field_error("synth", unknown, _SYNTH_FIELDS)
    base = FluteDefaults()
    return FluteDefaults(
        breath=_check_range("synth.breath", raw.get("breath", base.breath), 0.0, 1.0),
        embouchure=_check_range(
            "synth.embouchure", raw.get("embouchure", base.embouchure), 0.0, 1.0
        ),
        tongue=_check_range("synth.tongue", raw.get("tongue", base.tongue), 0.0, 1.0),
        air=_check_range("synth.air", raw.get("air", base.air), 0.0, 1.0),
        vibrato=_check_range("synth.vibrato", raw.get("vibrato", base.vibrato), 0.0, 1.0),
        vibrato_rate_hz=_check_range(
            "synth.vibrato_rate_hz",
            raw.get("vibrato_rate_hz", base.vibrato_rate_hz),
            3.0,
            8.5,
        ),
        bend=_check_range("synth.bend", raw.get("bend", base.bend), 0.0, 1.0),
        release_ms=_check_range(
            "synth.release_ms", raw.get("release_ms", base.release_ms), 15.0, 400.0
        ),
        glide_ms=_check_range("synth.glide_ms", raw.get("glide_ms", base.glide_ms), 5.0, 250.0),
    )


def parse_score_text(text: str) -> FluteScore:
    """Parse and validate a TOML concert-flute score string."""
    data = tomllib.loads(text)
    unknown_top = set(data) - _TOP_FIELDS
    if unknown_top:
        raise _unknown_field_error("score", unknown_top, _TOP_FIELDS)

    title = data.get("title", "Untitled flute study")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("title must be a non-empty string")

    tempo = _check_range("tempo", data.get("tempo", 96.0), 24.0, 280.0)

    sample_rate = data.get("sample_rate", DEFAULT_RATE)
    if isinstance(sample_rate, bool) or not isinstance(sample_rate, int):
        raise ValueError("sample_rate must be an integer in [22050, 96000]")
    if not (22_050 <= sample_rate <= 96_000):
        raise ValueError(f"sample_rate must be in [22050, 96000], got {sample_rate}")

    seed = data.get("seed", 99)
    if isinstance(seed, bool) or not isinstance(seed, int) or not (0 <= seed <= 2**32 - 1):
        raise ValueError("seed must be an unsigned 32-bit integer")

    tail_seconds = _check_range("tail_seconds", data.get("tail_seconds", 0.40), 0.08, 3.0)
    defaults = _parse_defaults(data.get("synth"))

    raw_notes = data.get("notes")
    if not isinstance(raw_notes, list) or not raw_notes:
        raise ValueError("score requires a non-empty [[notes]] list")

    sec_per_beat = 60.0 / tempo
    parsed: list[FluteNote] = []

    for idx, entry in enumerate(raw_notes):
        loc = f"note {idx}"
        if not isinstance(entry, dict):
            raise ValueError(f"{loc} must be a TOML table")
        unknown = set(entry) - _NOTE_FIELDS
        if unknown:
            raise _unknown_field_error(loc, unknown, _NOTE_FIELDS)
        if "midi" not in entry:
            raise ValueError(f"{loc} missing required 'midi' (concert MIDI {MIDI_MIN}..{MIDI_MAX})")

        midi = _check_range(f"{loc} midi", entry["midi"], MIDI_MIN, MIDI_MAX)

        onset_keys = [k for k in ("time", "beat", "at") if k in entry]
        if len(onset_keys) != 1:
            raise ValueError(f"{loc} must specify exactly one of 'beat', 'at', or 'time'")
        onset_key = onset_keys[0]
        raw_onset = _check_range(f"{loc} {onset_key}", entry[onset_key], 0.0, 600.0)
        onset = raw_onset if onset_key == "time" else raw_onset * sec_per_beat

        dur_keys = [k for k in ("duration", "beats") if k in entry]
        if len(dur_keys) != 1:
            raise ValueError(f"{loc} must specify exactly one of 'beats' or 'duration'")
        dur_key = dur_keys[0]
        raw_dur = _check_range(f"{loc} {dur_key}", entry[dur_key], 0.02, 240.0)
        duration = raw_dur if dur_key == "duration" else raw_dur * sec_per_beat
        if duration < 0.045:
            raise ValueError(f"{loc} gate duration must be at least 0.045 s, got {duration:.4f} s")

        velocity = _check_range(f"{loc} velocity", entry.get("velocity", 0.68), 0.02, 1.0)

        join_flags = [k for k in ("articulation", "legato", "join") if k in entry]
        if len(join_flags) > 1:
            raise ValueError(f"{loc} cannot combine {', '.join(join_flags)}; choose one")
        if "legato" in entry or "join" in entry:
            flag_key = "legato" if "legato" in entry else "join"
            flag_val = entry[flag_key]
            if not isinstance(flag_val, bool):
                raise ValueError(f"{loc} {flag_key} must be a boolean")
            articulation = "legato" if flag_val else "tongued"
        else:
            articulation = str(entry.get("articulation", "tongued"))
            if articulation not in _ARTICULATIONS:
                valid_art = ", ".join(sorted(_ARTICULATIONS))
                raise ValueError(f"{loc} unknown articulation {articulation!r}; try {valid_art}")

        if idx == 0 and articulation == "legato":
            raise ValueError("note 0 needs an attack before a legato join")
        default_tongue = 0.04 if articulation == "breath" else defaults.tongue
        tongue = _check_range(f"{loc} tongue", entry.get("tongue", default_tongue), 0.0, 1.0)

        overblow = entry.get("overblow_octave", False)
        if not isinstance(overblow, bool):
            raise ValueError(f"{loc} overblow_octave must be a boolean")
        if overblow and midi > 73.5:
            raise ValueError(
                f"{loc} overblow_octave requires a first-octave fingering (MIDI 59..73)"
            )

        parsed.append(
            FluteNote(
                midi=midi,
                onset_seconds=onset,
                duration_seconds=duration,
                velocity=velocity,
                articulation=articulation,
                breath=parse_curve(f"{loc} breath", entry.get("breath"), defaults.breath),
                embouchure=parse_curve(
                    f"{loc} embouchure", entry.get("embouchure"), defaults.embouchure
                ),
                tongue=tongue,
                air=parse_curve(f"{loc} air", entry.get("air"), defaults.air),
                vibrato=parse_curve(f"{loc} vibrato", entry.get("vibrato"), defaults.vibrato),
                vibrato_rate_hz=_check_range(
                    f"{loc} vibrato_rate_hz",
                    entry.get("vibrato_rate_hz", defaults.vibrato_rate_hz),
                    3.0,
                    8.5,
                ),
                bend=parse_curve(f"{loc} bend", entry.get("bend"), defaults.bend),
                release_ms=_check_range(
                    f"{loc} release_ms",
                    entry.get("release_ms", defaults.release_ms),
                    15.0,
                    400.0,
                ),
                glide_ms=_check_range(
                    f"{loc} glide_ms",
                    entry.get("glide_ms", defaults.glide_ms),
                    5.0,
                    250.0,
                ),
                overblow_octave=overblow,
            )
        )

    # Verify strict monophonic ordering on a single flute chair (no overlapping gates).
    for idx in range(1, len(parsed)):
        prev = parsed[idx - 1]
        curr = parsed[idx]
        if curr.onset_seconds < prev.onset_seconds - 1e-7:
            raise ValueError(
                f"note {idx} onset ({curr.onset_seconds:.4f}s) precedes note {idx - 1}"
            )
        if curr.onset_seconds < prev.end_seconds - 1e-6:
            raise ValueError(
                f"note {idx} overlaps note {idx - 1} on a monophonic flute chair; "
                "use separate members for chords or end the previous gate first"
            )
        if curr.joined and abs(curr.onset_seconds - prev.end_seconds) > 1e-6:
            gap = curr.onset_seconds - prev.end_seconds
            raise ValueError(
                f"note {idx} uses legato/join across a {gap:.3f}s rest; "
                "touch the previous gate end or use tongued articulation"
            )

    if parsed[-1].end_seconds > 180.0:
        raise ValueError("score exceeds 180 s study limit")

    return FluteScore(
        title=title.strip(),
        notes=tuple(parsed),
        tempo=tempo,
        sample_rate=sample_rate,
        seed=seed,
        tail_seconds=tail_seconds,
        defaults=defaults,
    )


def load_score(path: str | Path) -> FluteScore:
    """Read and validate a TOML concert-flute score file from disk."""
    return parse_score_text(Path(path).read_text(encoding="utf-8"))
