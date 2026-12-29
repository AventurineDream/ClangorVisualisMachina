"""Small versioned TOML body bank. Only anatomy and response parameters cross horns."""

import json
import re
import tomllib
from dataclasses import asdict
from pathlib import Path

from .player import Player, profile

BODIES = Path(__file__).resolve().parent / "bodies"


def location(name, folder):
    """Use short safe names, independent of the instrument or score."""
    if not isinstance(name, str) or not re.fullmatch("[a-z][a-z0-9_-]{0,39}", name):
        raise ValueError("use a lowercase player name, e.g. rowan")
    return Path(folder) / f"{name}.toml"


def read_body(name, folder=BODIES):
    """Resolve a versioned file with no silent substitution on missing profiles."""
    path = location(name, folder)
    if not path.is_file():
        raise ValueError(f"unknown body {name}, available: {', '.join(names(folder))}")
    data = tomllib.loads(path.read_text())
    if (
        set(data) != {"version", "name", "body"}
        or type(data["version"]) is not int
        or data["version"] != 1
        or data["name"] != name
    ):
        raise ValueError(f"expected version 1, name={name!r} and [body] in {path}")
    return profile(data["body"])


def names(folder=BODIES):
    """List saved player names, without loading horn code."""
    return sorted(p.stem for p in Path(folder).glob("*.toml"))


def save_body(name, body: Player, folder=BODIES):
    """Save all resolved fields in a fresh file. Never overwrite an artist's work."""
    path = location(name, folder)
    fields = asdict(body)
    profile(fields)
    lines = ["version = 1", f'name = "{name}"', "[body]"]
    lines.extend(f"{k} = {json.dumps(v, allow_nan=False)}" for k, v in fields.items())
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as f:
        f.write("\n".join(lines) + "\n")
    return path
