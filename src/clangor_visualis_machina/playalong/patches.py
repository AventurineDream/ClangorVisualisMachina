"""Read each band's play-along instruments: bounded patches for a fixed set of engines.

A band offers three to five instruments on the number keys. Each is a patch: one
of the synthesis engines in `ENGINES` plus a handful of bounded numbers, written
in ``playalong/instruments/B-NN.toml`` next to this module. A patch cannot name
code, samples or unbounded values, so a new band can add instruments the same way
it adds a Studio rig: by choosing an engine and tuning its controls.

File format (version 1)::

    version = 1
    band = "B-01"
    name = "Coupon Seance"

    [[instruments]]
    name = "Crooked Tines"
    engine = "fm"
    summary = "One line on what it is and why it fits the band."
    range = [36, 96]  # lowest and highest playable MIDI notes
    octave = 4  # the a key plays C4 (MIDI 60) at the default octave
    # optional: level, pan, room, attack, release, brightness, vibrato,
    # vibrato_depth, vibrato_rate, voices, glide
    [instruments.params]  # engine controls; omitted ones take ENGINES defaults
    ratio = 1.0

Times are seconds, pitches are MIDI notes, levels and amounts run 0 to 1, and
``pan`` runs -1 (left) to 1 (right). The bundled files are read-only data;
`parse_band` validates every value against the same bounds the synthesizer uses.
"""

from __future__ import annotations

import tomllib
from collections.abc import Mapping
from dataclasses import dataclass, field
from importlib import resources
from pathlib import Path
from typing import Any

# Each engine's controls: name -> (default, low, high). A tuple default is a list
# control whose items share the bounds; its length is bounded by `_LIST_LENGTHS`.
ENGINES: dict[str, dict[str, tuple[Any, float, float]]] = {
    # A harmonic string: plucked partials that die faster as they climb.
    "pluck": {
        "decay": (2.0, 0.1, 15.0),
        "damping": (0.5, 0.0, 1.0),
        "position": (0.18, 0.04, 0.5),
        "stiffness": (0.0, 0.0, 1.0),
        "noise": (0.3, 0.0, 1.0),
    },
    # Struck bars, bells and tines: inharmonic partial ratios with their own decays.
    "mallet": {
        "ratios": ((1.0, 3.93, 9.2), 0.25, 24.0),
        "decay": (1.5, 0.05, 12.0),
        "damping": (0.8, 0.0, 2.0),
        "hardness": (0.5, 0.0, 1.0),
        "beat": (0.0, 0.0, 8.0),
    },
    # Two-operator FM: tine pianos, glassy bells and soft electric keys.
    "fm": {
        "ratio": (1.0, 0.5, 14.0),
        "index": (2.0, 0.0, 10.0),
        "index_decay": (0.4, 0.01, 8.0),
        "decay": (2.5, 0.05, 20.0),
        "sustain": (0.0, 0.0, 1.0),
        "click": (0.3, 0.0, 1.0),
    },
    # Bowed strings and bowed metal: a bright harmonic stack through a body formant.
    "bowed": {
        "tilt": (1.0, 0.5, 3.0),
        "partials": (16.0, 1.0, 32.0),
        "formant": (900.0, 150.0, 4000.0),
        "formant_gain": (1.0, 0.0, 4.0),
        "noise": (0.2, 0.0, 1.0),
    },
    # Flutes and whistles: a few soft harmonics, breath, and a chiff at the start.
    "wind": {
        "harmonics": ((1.0, 0.3, 0.12, 0.05), 0.0, 1.0),
        "noise": (0.3, 0.0, 1.0),
        "chiff": (0.4, 0.0, 1.0),
    },
    # Reeds and brass: odd/even balance, a spectrum that blooms with breath.
    "reed": {
        "tilt": (1.2, 0.5, 3.0),
        "partials": (16.0, 2.0, 32.0),
        "odd": (0.0, 0.0, 1.0),
        "bloom": (0.5, 0.0, 1.0),
        "scoop": (0.0, 0.0, 2.0),
        "noise": (0.1, 0.0, 1.0),
    },
    # Drawbar organs and rubbed glass: fixed partial levels, optional rotor and chime.
    "organ": {
        "drawbars": ((0.0, 1.0, 0.0, 0.5, 0.0, 0.0, 0.0, 0.0, 0.0), 0.0, 1.0),
        "rotary": (0.0, 0.0, 1.0),
        "chime": (0.0, 0.0, 1.0),
        "air": (0.0, 0.0, 1.0),
    },
    # Pads: detuned harmonic stacks that breathe slowly.
    "pad": {
        "stack": (3.0, 1.0, 5.0),
        "detune": (8.0, 0.0, 40.0),
        "partials": (8.0, 1.0, 16.0),
        "tilt": (1.5, 0.5, 3.0),
        "movement": (0.3, 0.0, 1.0),
    },
    # Band-limited pulse waves with an optional falling blip at the attack.
    "pulse": {
        "width": (0.25, 0.05, 0.5),
        "drop": (0.0, 0.0, 24.0),
        "drop_time": (0.03, 0.005, 0.5),
        "decay": (0.3, 0.02, 4.0),
        "sustain": (0.0, 0.0, 1.0),
    },
    # Saturated guitar: a sawtooth stack through a soft clipper and a speaker cabinet.
    "fuzz": {
        "drive": (8.0, 1.0, 40.0),
        "partials": (24.0, 4.0, 48.0),
        "cab": (3200.0, 800.0, 8000.0),
        "decay": (3.0, 0.2, 20.0),
        "sustain": (0.4, 0.0, 1.0),
    },
}
_LIST_LENGTHS = {"ratios": (1, 8), "harmonics": (1, 6), "drawbars": (9, 9)}
# Shared controls: name -> (default, low, high).
_COMMON: dict[str, tuple[float, float, float]] = {
    "level": (0.8, 0.05, 1.0),
    "pan": (0.0, -1.0, 1.0),
    "room": (0.3, 0.0, 1.0),
    "attack": (0.004, 0.001, 2.0),
    "release": (0.25, 0.02, 6.0),
    "brightness": (0.5, 0.0, 1.0),
    "vibrato_depth": (0.1, 0.0, 1.0),
    "vibrato_rate": (5.0, 0.5, 9.0),
    "voices": (6, 1, 8),
    "glide": (0.0, 0.0, 1.0),
}
VIBRATO_KINDS = ("pitch", "amplitude")
MIN_INSTRUMENTS, MAX_INSTRUMENTS = 3, 5
_LOWEST, _HIGHEST = 21, 108  # The piano's range bounds every patch.
_INSTRUMENT_DIR = "instruments"


class PatchError(ValueError):
    """A play-along instruments file or patch breaks the format's bounds."""


@dataclass(frozen=True, slots=True)
class Patch:
    """One play-along instrument.

    Attributes:
        name: Instrument name shown on the HUD.
        engine: Key of `ENGINES`.
        summary: One public line on the sound and why it fits the band.
        low: Lowest playable MIDI note.
        high: Highest playable MIDI note.
        octave: Octave whose C the ``a`` key plays by default (C4 is MIDI 60).
        level: Output level before dynamics, 0 to 1.
        pan: Stereo position, -1 left to 1 right.
        room: Reverb send, 0 to 1.
        attack: Seconds to full level.
        release: Seconds for a released note to fall away.
        brightness: Resting tone, 0 dark to 1 bright; ``[`` and ``]`` move it.
        vibrato: ``pitch`` (strings, winds) or ``amplitude`` (a vibraphone motor).
        vibrato_depth: Natural depth: semitones for pitch, 0 to 1 for amplitude.
        vibrato_rate: Vibrato cycles per second.
        voices: Notes that may sound at once; 1 plays legato with `glide`.
        glide: Seconds a mono patch slides between legato notes.
        params: Engine controls with defaults filled in.
    """

    name: str
    engine: str
    summary: str
    low: int
    high: int
    octave: int
    level: float = 0.8
    pan: float = 0.0
    room: float = 0.3
    attack: float = 0.004
    release: float = 0.25
    brightness: float = 0.5
    vibrato: str = "pitch"
    vibrato_depth: float = 0.1
    vibrato_rate: float = 5.0
    voices: int = 6
    glide: float = 0.0
    params: Mapping[str, Any] = field(default_factory=dict)

    @property
    def base(self) -> int:
        """MIDI note the ``a`` key plays at the default octave."""
        return 12 * (self.octave + 1)

    def playable(self, midi: int) -> bool:
        """Return whether a MIDI note lies inside the patch's range."""
        return self.low <= midi <= self.high

    def to_json(self) -> dict[str, Any]:
        """Return a JSON-safe dict the synthesizer process rebuilds with `from_json`."""
        data = {name: getattr(self, name) for name in self.__slots__ if name != "params"}
        data["params"] = {
            key: list(value) if isinstance(value, tuple) else value
            for key, value in self.params.items()
        }
        return data

    @classmethod
    def from_json(cls, data: Mapping[str, Any]) -> Patch:
        """Rebuild and revalidate a patch sent by `to_json`."""
        row = dict(data)
        return _patch(row, row.get("name", "?"))


@dataclass(frozen=True, slots=True)
class BandInstruments:
    """A band's play-along instruments, in number-key order.

    Attributes:
        band: Band ID such as ``B-01``; empty for the generic set.
        name: Band name, used when a catalog entry has no band ID.
        instruments: Three to five patches; key 1 plays the first.
    """

    band: str
    name: str
    instruments: tuple[Patch, ...]

    @property
    def names(self) -> tuple[str, ...]:
        """Instrument names in key order."""
        return tuple(patch.name for patch in self.instruments)


def _number(value: Any, low: float, high: float, what: str) -> float:
    if type(value) not in (int, float) or not low <= value <= high:
        raise PatchError(f"{what} must be a number from {low:g} to {high:g}")
    return float(value)


def _params(engine: str, raw: Any, name: str) -> dict[str, Any]:
    if not isinstance(raw, dict):
        raise PatchError(f"{name}: params must be a table")
    schema = ENGINES[engine]
    if unknown := sorted(raw.keys() - schema.keys()):
        raise PatchError(f"{name}: {engine} has no control {', '.join(unknown)}")
    params: dict[str, Any] = {}
    for key, (default, low, high) in schema.items():
        value = raw.get(key, default)
        if isinstance(default, tuple):
            least, most = _LIST_LENGTHS[key]
            if not isinstance(value, (list, tuple)) or not least <= len(value) <= most:
                raise PatchError(f"{name}: {key} needs {least} to {most} numbers")
            params[key] = tuple(_number(v, low, high, f"{name}: {key}") for v in value)
        else:
            params[key] = _number(value, low, high, f"{name}: {key}")
    return params


def _patch(row: dict[str, Any], name: str) -> Patch:
    row = dict(row)
    try:
        name = row.pop("name")
        engine = row.pop("engine")
        summary = row.pop("summary")
        if isinstance(row.get("range"), (list, tuple)):
            low, high = row.pop("range")
        else:
            low, high = row.pop("low"), row.pop("high")
        octave = row.pop("octave")
    except (KeyError, ValueError) as error:
        raise PatchError(f"{name}: needs name, engine, summary, range and octave") from error
    if not isinstance(name, str) or not name.strip() or len(name) > 24:
        raise PatchError("instrument names are 1 to 24 characters")
    if engine not in ENGINES:
        raise PatchError(f"{name}: engine must be one of {', '.join(ENGINES)}")
    if not isinstance(summary, str) or not summary.strip():
        raise PatchError(f"{name}: summary must be a sentence")
    if not all(type(v) is int for v in (low, high, octave)):
        raise PatchError(f"{name}: range and octave are whole numbers")
    if not _LOWEST <= low < high <= _HIGHEST or high - low < 24:
        raise PatchError(f"{name}: range must span two octaves inside MIDI {_LOWEST}-{_HIGHEST}")
    base = 12 * (octave + 1)
    if not low <= base <= high:
        raise PatchError(f"{name}: the a key's C{octave} must be inside the range")
    vibrato = row.pop("vibrato", "pitch")
    if vibrato not in VIBRATO_KINDS:
        raise PatchError(f"{name}: vibrato is 'pitch' or 'amplitude'")
    params = _params(engine, row.pop("params", {}), name)
    common: dict[str, Any] = {}
    for key, (default, low_bound, high_bound) in _COMMON.items():
        value = _number(row.pop(key, default), low_bound, high_bound, f"{name}: {key}")
        common[key] = int(value) if key == "voices" else value
    if row:
        raise PatchError(f"{name}: unknown fields {', '.join(sorted(row))}")
    return Patch(
        name.strip(),
        engine,
        summary.strip(),
        low,
        high,
        octave,
        vibrato=vibrato,
        params=params,
        **common,
    )


def parse_band(data: Mapping[str, Any], *, origin: str = "instruments") -> BandInstruments:
    """Validate one parsed instruments file.

    Args:
        data: The TOML document as a dict.
        origin: Name used in error messages.

    Returns:
        The band's instruments in key order.

    Raises:
        PatchError: A field is missing, unknown or out of bounds.
    """
    data = dict(data)
    try:
        if data.pop("version") != 1:
            raise PatchError(f"{origin}: unsupported version")
        band = data.pop("band")
        name = data.pop("name")
        rows = data.pop("instruments")
    except KeyError as error:
        raise PatchError(f"{origin}: missing {error.args[0]}") from error
    if not isinstance(band, str) or not isinstance(name, str) or not name.strip():
        raise PatchError(f"{origin}: band and name must be strings")
    if data:
        raise PatchError(f"{origin}: unknown fields {', '.join(sorted(data))}")
    if not isinstance(rows, list) or not MIN_INSTRUMENTS <= len(rows) <= MAX_INSTRUMENTS:
        raise PatchError(
            f"{origin}: a band offers {MIN_INSTRUMENTS} to {MAX_INSTRUMENTS} instruments"
        )
    patches = tuple(_patch(row, f"{origin} #{i + 1}") for i, row in enumerate(rows))
    names = [patch.name.casefold() for patch in patches]
    if len(set(names)) != len(names):
        raise PatchError(f"{origin}: instrument names must be distinct")
    return BandInstruments(band, name.strip(), patches)


def load_file(path: Path) -> BandInstruments:
    """Read and validate an instruments file from disk.

    Raises:
        PatchError: The file is unreadable, not TOML, or out of bounds.
    """
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as error:
        raise PatchError(f"{path}: {error}") from error
    return parse_band(data, origin=path.name)


def _bundled() -> dict[str, BandInstruments]:
    sets: dict[str, BandInstruments] = {}
    folder = resources.files(__package__).joinpath(_INSTRUMENT_DIR)
    for entry in sorted(folder.iterdir(), key=lambda item: item.name):
        if entry.name.endswith(".toml"):
            data = tomllib.loads(entry.read_text(encoding="utf-8"))
            band = parse_band(data, origin=entry.name)
            sets[entry.name.removesuffix(".toml")] = band
    return sets


_CACHE: dict[str, BandInstruments] | None = None


def bundled_sets() -> dict[str, BandInstruments]:
    """Return every bundled instrument set keyed by file stem (``B-01``, ``generic``)."""
    global _CACHE
    if _CACHE is None:
        _CACHE = _bundled()
    return _CACHE


def instruments_for(band_id: str = "", band_name: str = "") -> BandInstruments:
    """Choose a catalog album's instruments: by band ID, then band name, then generic.

    Args:
        band_id: Catalog band ID such as ``B-03``; may be empty.
        band_name: Album band credit, matched without case.

    Returns:
        The band's set, or the generic set for a band that has none.
    """
    sets = bundled_sets()
    if band_id in sets:
        return sets[band_id]
    folded = band_name.casefold().strip()
    for band in sets.values():
        if folded and band.name.casefold() == folded:
            return band
    return sets["generic"]
