"""Optional note cues and small, seekable drawing controls shared by Tidal scenes."""

import json
from dataclasses import dataclass
from math import cos, pi, sin
from pathlib import Path

from PIL import ImageDraw
from plates import mix, oval, star
from scipy.interpolate import PchipInterpolator

PARAMS = {
    "tram": {
        "car": (-800, 1400),
        "height": (-200, 650),
        "zoom": (0.25, 4),
        "lamp": (0, 1),
        "fly_x": (-700, 700),
        "fly_y": (-500, 500),
        "flutter": (0, 1),
        "rain": (0, 1),
    },
    "loom": {
        "fold": (0, 1),
        "twist": (-6, 6),
        "tilt": (-2, 2),
        "scale": (0.1, 2.2),
        "turn": (-20, 20),
        "lobe": (2, 10),
    },
}
SHAPES = {"star", "disc", "ring", "leaf", "line", "polygon"}


def number(x, low, high):
    """Accept only bounded numbers from a card or event file."""
    return type(x) in (int, float) and low <= x <= high


@dataclass(frozen=True)
class Curve:
    """A held scalar or an eased path on the local clock."""

    sample: object
    start: float
    end: float

    @classmethod
    def read(cls, label, points, bounds):
        """Validate and compile a single editable path."""
        if number(points, *bounds):
            return cls(lambda _t: points, 0, 0)
        if not isinstance(points, list) or not 2 <= len(points) <= 96:
            raise ValueError(f"{label} needs a number or 2 to 96 [second, value] pairs")
        last = -1
        for row in points:
            if (
                not isinstance(row, list)
                or len(row) != 2
                or not number(row[0], 0, 3600)
                or row[0] - last < 0.00099
                or not number(row[1], *bounds)
            ):
                raise ValueError(f"{label} needs rising seconds and values in {bounds}")
            last = row[0]
        x, y = zip(*points, strict=True)
        return cls(PchipInterpolator(x, y), x[0], x[-1])

    def __call__(self, t):
        """Hold either endpoint beyond the last written sample."""
        return float(self.sample(max(self.start, min(self.end, t))))


def controls(scene, curves, marks):
    """Validate reusable, ordered overlays before taking the terminal."""
    allowed = PARAMS.get(scene, {})
    if not isinstance(curves, dict) or set(curves) - allowed.keys():
        raise ValueError(f"curves for {scene} can use {', '.join(allowed)}")
    paths = {k: Curve.read(k, v, allowed[k]) for k, v in curves.items()}
    if not isinstance(marks, list) or len(marks) > 24:
        raise ValueError("use up to 24 [[mark]] layers")
    layers = []
    for i, m in enumerate(marks):
        label = f"mark[{i}]"
        if not isinstance(m, dict) or set(m) - {
            "shape",
            "ink",
            "x",
            "y",
            "size",
            "angle",
            "drive",
            "trail",
            "points",
        }:
            raise ValueError(
                f"{label} needs shape, ink, x, y and optional size, angle, drive, trail or points"
            )
        if (
            not isinstance(m.get("shape"), str)
            or m["shape"] not in SHAPES
            or type(m.get("ink")) is not int
            or not 0 <= m["ink"] <= 5
            or type(m.get("trail", 0)) is not int
            or not 0 <= m.get("trail", 0) <= 16
            or not isinstance(m.get("drive", ""), str)
        ):
            raise ValueError(f"{label} needs a shape, ink 0-5, optional drive name and trail 0-16")
        pts = m.get("points", [])
        custom = m["shape"] in ("line", "polygon")
        if (
            not isinstance(pts, list)
            or len(pts) > 48
            or (custom and len(pts) < (3 if m["shape"] == "polygon" else 2))
            or (not custom and pts)
            or any(
                not isinstance(pt, list) or len(pt) != 2 or not all(number(c, -3, 3) for c in pt)
                for pt in pts
            )
        ):
            raise ValueError(f"{label} expects local [x,y] points only for line or polygon")
        layers.append(
            {
                **m,
                **{
                    k: Curve.read(f"{label}.{k}", m.get(k, default), limits)
                    for k, default, limits in [
                        ("x", 320, (-1000, 1600)),
                        ("y", 180, (-1000, 1400)),
                        ("size", 8, (0, 520)),
                        ("angle", 0, (-3600, 3600)),
                    ]
                },
            }
        )
    return paths, layers


def overlay(image, t, ink, layers, drive):
    """Draw ordered marks. Historical positions are sampled without simulation state."""
    d = ImageDraw.Draw(image)
    for layer in layers:
        count = layer.get("trail", 0)
        value = drive.get(layer.get("drive"), 0)
        for j in reversed(range(count + 1)):
            u = t - 0.046 * j
            if u < 0:
                continue
            w = 1 - j / (count + 1)
            x, y = (layer[k](u) for k in ("x", "y"))
            r = layer["size"](u) * w * (1 + value)
            if r < 0.5:
                continue
            a = layer["angle"](u) * pi / 180
            c = mix(ink[0], ink[layer["ink"]], w)
            shape = layer["shape"]
            if shape == "star":
                star(d, x, y, r, c)
            elif shape == "disc":
                oval(d, x, y, r, r, c)
            elif shape == "ring":
                oval(d, x, y, r, r, None, c, max(1, round(r * 0.05)))
            else:
                points = layer.get("points") or [
                    (-1, 0),
                    (-0.3, -0.34),
                    (0.55, -0.19),
                    (1, 0),
                    (-0.17, 0.27),
                ]
                scaled = [
                    (x + r * (i * cos(a) - k * sin(a)), y + r * (i * sin(a) + k * cos(a)))
                    for i, k in points
                ]
                if shape == "line":
                    d.line(scaled, c, max(1, round(r * 0.06)), joint="curve")
                else:
                    d.polygon(scaled, c)


def read_events(path):
    """Read absolute seconds, gate seconds, sounding MIDI and velocity per member."""
    if not path:
        return {}
    data = json.loads(Path(path).read_text())
    if not isinstance(data, dict) or len(data) > 64:
        raise ValueError("events needs a member table")
    for name, rows in data.items():
        if not isinstance(rows, list) or len(rows) > 4096 or name in ("low", "mid", "air"):
            raise ValueError(f"check member {name} and its event count")
        for row in rows:
            if (
                not isinstance(row, list)
                or len(row) != 4
                or not all(
                    number(v, 0, hi) for v, hi in zip(row, [3600, 3600, 127, 1], strict=True)
                )
            ):
                raise ValueError(f"{name} needs [seconds, length, MIDI, velocity]")
    return data


def playhead(events, at):
    """Follow a member's strongest current note with an attack and a short decay."""
    active = {}
    for name, rows in events.items():
        strongest = (0, 60)
        for start, gate, key, vel in rows:
            age = at - start
            if not 0 <= age <= gate + 0.28:
                continue
            pressure = vel * min(1, (age + 0.018) / 0.075) * (1 - 0.26 * min(1, age / 0.18))
            pressure *= max(0, 1 - max(0, age - gate) / 0.28) ** 2
            strongest = max(strongest, (pressure, key))
        active[name] = strongest
    return active
