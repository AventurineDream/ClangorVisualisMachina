"""Voicebank folders: the manifest, ``oto.ini`` labels, content hashing and sample lookup.

A voicebank folder holds::

    voicebank.toml     id, name, phoneme inventory, guide timing, pitch layers
    reclist.txt        the lines that were sung (``cvm voice init`` writes it)
    guide/NNN.wav      the guide track for each line
    <pitch>/NNN.wav    one take per line, per pitch layer, such as A3/001.wav
    <pitch>/oto.ini    labels per layer, in the UTAU format other editors read

``oto.ini`` lines are ``file.wav=alias,offset,consonant,cutoff,preutterance,overlap`` in
milliseconds: the sample starts at ``offset``; the first ``consonant`` ms are never stretched; a
negative ``cutoff`` is the sample's length and a positive one is trimmed from the end of the file;
the note's onset lines up ``preutterance`` ms into the sample; and the first ``overlap`` ms
crossfade with the previous sample. Aliases are ``- k aa`` (attack), ``k aa`` (CV), ``aa k`` (VC)
and ``aa -`` (release).

Voicebank folders live outside the repository. ``VoicebankLibrary`` finds them by ID under
``$CVM_VOICEBANKS`` or ``$XDG_DATA_HOME/clangor-visualis-machina/voicebanks``.
"""

from __future__ import annotations

import hashlib
import os
import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from ..studio.instruments import RATE
from .audio import Marks, parse_pitch, pitch_marks, read_wav
from .phonemes import INVENTORIES, Inventory
from .reclist import Timing

MANIFEST = "voicebank.toml"
OTO = "oto.ini"
VOICEBANK_ID = re.compile(r"^VB-\d{2,3}$")


@dataclass(frozen=True, slots=True)
class OtoEntry:
    """One labelled sample, in seconds. See the module docstring for each field's meaning."""

    file: str
    alias: str
    offset: float
    consonant: float
    cutoff: float
    preutterance: float
    overlap: float

    def line(self) -> str:
        """Format as an ``oto.ini`` line in whole milliseconds."""
        values = (self.offset, self.consonant, self.cutoff, self.preutterance, self.overlap)
        return f"{self.file}={self.alias}," + ",".join(f"{round(v * 1000)}" for v in values)


def parse_oto(text: str) -> list[OtoEntry]:
    """Read ``oto.ini`` text; blank lines and lines starting with ``#`` are skipped."""
    entries = []
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        file, _, rest = line.partition("=")
        parts = rest.split(",")
        if not file or len(parts) != 6:
            raise ValueError(f"oto.ini line {number}: expected file=alias,five numbers")
        try:
            numbers = [float(part) / 1000 for part in parts[1:]]
        except ValueError as error:
            raise ValueError(f"oto.ini line {number}: {error}") from error
        entries.append(OtoEntry(file.strip(), parts[0].strip(), *numbers))
    return entries


def format_oto(entries: list[OtoEntry]) -> str:
    """Write ``oto.ini`` text, one entry per line."""
    return "".join(entry.line() + "\n" for entry in entries)


@dataclass(frozen=True, slots=True)
class Sample:
    """A labelled sample cut from its recording, with pitch marks for resynthesis.

    Times are seconds from the start of ``audio``, which starts at the entry's offset.
    """

    alias: str
    audio: np.ndarray
    consonant: float
    preutterance: float
    overlap: float
    marks: Marks
    layer_midi: int

    @property
    def length(self) -> float:
        """The sample's length in seconds."""
        return len(self.audio) / RATE


@dataclass
class Layer:
    """One pitch layer: recordings sung at one pitch, and their labels."""

    midi: int
    directory: Path
    entries: dict[str, OtoEntry]


@dataclass
class Voicebank:
    """A loaded voicebank. Samples are cut and analysed on first use, then cached."""

    root: Path
    id: str
    name: str
    inventory: Inventory
    timing: Timing
    layers: list[Layer]
    _cache: dict[tuple[int, str], Sample] = field(default_factory=dict, repr=False)

    @classmethod
    def load(cls, root: Path, *, require_labels: bool = True) -> Voicebank:
        """Read ``voicebank.toml`` and each layer's ``oto.ini``.

        Args:
            root: The voicebank folder.
            require_labels: When False, layers without an ``oto.ini`` load with no entries
                (used while recording, before labelling).

        Raises:
            ValueError: If the manifest or labels are invalid.
        """
        path = root / MANIFEST
        try:
            data = tomllib.loads(path.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError) as error:
            raise ValueError(f"{path}: {error}") from error
        try:
            if data.get("format") != 1:
                raise ValueError("format must be 1")
            ident, name = str(data["id"]), str(data["name"])
            if not VOICEBANK_ID.match(ident):
                raise ValueError(f"id {ident!r} must look like VB-01")
            if "phonemes" in data:
                inventory = Inventory.from_table(data["phonemes"])
            elif data["inventory"] in INVENTORIES:
                inventory = INVENTORIES[data["inventory"]]
            else:
                raise ValueError(f"unknown inventory {data['inventory']!r}; add a [phonemes] table")
            timing = Timing(float(data.get("bpm", 100)), int(data.get("count_in", 4)))
            if not 40 <= timing.bpm <= 200 or not 1 <= timing.count_in <= 8:
                raise ValueError("bpm must be 40 to 200 and count_in 1 to 8")
            layers = []
            for row in data["layers"]:
                directory = root / str(row["directory"])
                if directory.resolve().parent != root.resolve():
                    raise ValueError(f"layer directory {row['directory']!r} must be a subfolder")
                oto = directory / OTO
                if oto.is_file():
                    entries = parse_oto(oto.read_text(encoding="utf-8"))
                elif require_labels:
                    raise ValueError(f"{oto} is missing; run `cvm voice label`")
                else:
                    entries = []
                layers.append(Layer(parse_pitch(str(row["pitch"])), directory, {}))
                for entry in entries:
                    layers[-1].entries.setdefault(entry.alias, entry)
            if not layers:
                raise ValueError("a voicebank needs at least one [[layers]] entry")
        except (KeyError, TypeError) as error:
            raise ValueError(f"{path}: missing or invalid field {error}") from error
        except ValueError as error:
            raise ValueError(f"{path}: {error}") from error
        return cls(root, ident, name, inventory, timing, layers)

    def aliases(self) -> set[str]:
        """Every alias labelled in any layer."""
        return {alias for layer in self.layers for alias in layer.entries}

    def has(self, alias: str) -> bool:
        """Whether any layer labels this alias."""
        return any(alias in layer.entries for layer in self.layers)

    def sample(self, alias: str, midi: float) -> Sample:
        """Cut and analyse an alias from the layer recorded nearest to ``midi``.

        Raises:
            KeyError: If no layer labels the alias.
        """
        layers = [layer for layer in self.layers if alias in layer.entries]
        if not layers:
            raise KeyError(alias)
        layer = min(layers, key=lambda item: (abs(item.midi - midi), item.midi))
        key = (layer.midi, alias)
        if key not in self._cache:
            entry = layer.entries[alias]
            audio = read_wav(layer.directory / entry.file).mono
            start = round(entry.offset * RATE)
            if entry.cutoff < 0:
                stop = start + round(-entry.cutoff * RATE)
            else:
                stop = len(audio) - round(entry.cutoff * RATE)
            clip = audio[max(0, start) : min(len(audio), stop)]
            if len(clip) < RATE // 50:
                raise ValueError(f"{self.id}: sample {alias!r} is shorter than 20 ms")
            self._cache[key] = Sample(
                alias,
                clip,
                min(entry.consonant, len(clip) / RATE),
                min(entry.preutterance, len(clip) / RATE),
                min(entry.overlap, len(clip) / RATE),
                pitch_marks(clip),
                layer.midi,
            )
        return self._cache[key]

    def files(self) -> list[Path]:
        """Every file that determines how the voicebank sounds, in hashing order."""
        paths = {self.root / MANIFEST}
        for layer in self.layers:
            oto = layer.directory / OTO
            if oto.is_file():
                paths.add(oto)
            paths.update(layer.directory / entry.file for entry in layer.entries.values())
        return sorted(paths, key=lambda path: path.relative_to(self.root).as_posix())

    def sha256(self) -> str:
        """Hash of every file that shapes the sound, with its relative path.

        A voicebank card pins this value, so a render can show which recordings it used.
        """
        digest = hashlib.sha256()
        for path in self.files():
            relative = path.relative_to(self.root).as_posix().encode()
            data = path.read_bytes()
            digest.update(len(relative).to_bytes(8, "big") + relative)
            digest.update(len(data).to_bytes(8, "big") + data)
        return digest.hexdigest()


def voicebank_root() -> Path:
    """Where voicebank folders are found by default."""
    if override := os.environ.get("CVM_VOICEBANKS"):
        return Path(override)
    base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return base / "clangor-visualis-machina" / "voicebanks"


class VoicebankLibrary:
    """Finds and caches voicebanks by ID among the folders under a root."""

    def __init__(self, root: Path | None = None) -> None:
        self.root = voicebank_root() if root is None else root
        self._loaded: dict[str, Voicebank] = {}

    def get(self, ident: str) -> Voicebank:
        """Load the voicebank whose manifest has this ID.

        Raises:
            ValueError: If no folder under the root holds it, or two do.
        """
        if ident not in self._loaded:
            found = []
            for manifest in sorted(self.root.glob(f"*/{MANIFEST}")):
                try:
                    data = tomllib.loads(manifest.read_text(encoding="utf-8"))
                except (OSError, tomllib.TOMLDecodeError):
                    continue
                if data.get("id") == ident:
                    found.append(manifest.parent)
            if len(found) != 1:
                where = "no folder" if not found else f"{len(found)} folders"
                raise ValueError(
                    f"voicebank {ident}: {where} under {self.root} has it "
                    "(set CVM_VOICEBANKS or pass --voicebanks)"
                )
            self._loaded[ident] = Voicebank.load(found[0])
        return self._loaded[ident]
