"""Compose a 640 by 360 picture from a bounded tree of card-defined shapes."""

import math
import re
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageChops, ImageDraw
from scorelight import Curve, number

TOKEN = re.compile(r"[MLQCZ]|[-+]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")
LIMITS = {"x": 4096, "y": 4096, "scale": 8, "sx": 8, "sy": 8, "turn": 7200}
KINDS = {"path", "box", "oval", "use"}


def outline(source, label):
    """Sample one absolute contour once, before playback."""
    if not isinstance(source, str) or len(source) > 4096:
        raise ValueError(f"{label} needs a path of at most 4096 characters")
    tokens = TOKEN.findall(source)
    if TOKEN.sub("", source).replace(",", "").strip() or tokens[:1] != ["M"]:
        raise ValueError(f"{label} must begin with M and use absolute L, Q, C and optional final Z")
    points = []
    i = 0
    while i < len(tokens):
        op = tokens[i]
        if op == "Z" and i == len(tokens) - 1:
            points.append(points[0])
            break
        count = {"M": 1, "L": 1, "Q": 2, "C": 3}.get(op)
        if (op == "M" and i) or not count or i + 2 * count >= len(tokens):
            raise ValueError(f"{label} check command {op} and its coordinates")
        try:
            nums = [float(n) for n in tokens[i + 1 : i + 1 + 2 * count]]
        except ValueError as exc:
            raise ValueError(f"{label} missing coordinate after {op}") from exc
        if any(abs(v) > 4096 for v in nums):
            raise ValueError(f"{label} coordinates must be within ±4096")
        controls = [complex(x, y) for x, y in zip(nums[::2], nums[1::2], strict=True)]
        if count == 1:
            points.extend(controls)
        else:
            a = points[-1]
            for j in range(1, 17):
                u = j / 16
                v = 1 - u
                if count == 2:
                    points.append(v * v * a + 2 * u * v * controls[0] + u * u * controls[1])
                else:
                    b, c, d = controls
                    points.append(v**3 * a + 3 * u * v * v * b + 3 * u * u * v * c + u**3 * d)
        i += 1 + count * 2
    if not 2 <= len(points) <= 1024:
        raise ValueError(f"{label} needs 2 to 1024 sampled points")
    return tuple(points)


def channel(spec, limit, label):
    """Compose keyframes, a periodic offset and optional band or member displacement."""
    if number(spec, -limit, limit):
        return spec
    p = spec if isinstance(spec, dict) else {"base": spec}
    if not p or set(p) - {"base", "amp", "period", "phase", "drive", "amount"}:
        raise ValueError(f"{label} accepts base, amp, period, phase, drive and amount")
    base = Curve.read(label, p.get("base", 0), (-limit, limit))
    amp, period, phase = p.get("amp", 0), p.get("period", 1), p.get("phase", 0)
    drive, amount = p.get("drive", ""), p.get("amount", 0)
    if not (
        number(amp, -limit, limit)
        and number(period, 0.2, 3600)
        and number(phase, -360, 360)
        and isinstance(drive, str)
        and number(amount, -limit, limit)
        and bool(drive) == ("amount" in p)
    ):
        raise ValueError(f"{label} check period (0.2-3600 s), phase, amplitude or drive and amount")

    def evaluate(t, levels):
        return (
            base(t)
            + amp * math.sin(math.tau * (t / period + phase))
            + amount * levels.get(drive, 0)
        )

    return evaluate


@dataclass
class Layer:
    """A drawable or group in local coordinates with optional regular copies."""

    channels: tuple
    repeat: tuple
    children: tuple
    points: tuple
    fill: tuple | None
    edge: tuple | None
    width: float

    def paint(self, d, t, levels, origin, right, down):
        """Apply local transforms in order. No state survives between samples."""
        count, dx, dy, step, delay, offset = self.repeat
        for j in range(count):
            time = t + offset - delay * j
            x, y, scale, sx, sy, turn = (
                k(time, levels) if callable(k) else k for k in self.channels
            )
            if abs(scale * sx * sy) < 1e-7:
                continue
            center = origin + (x + j * dx) * right + (y + j * dy) * down
            angle = math.radians(turn + j * step)
            c, s = math.cos(angle) * scale, math.sin(angle) * scale
            u = (c * right + s * down) * sx
            v = (c * down - s * right) * sy
            if self.children:
                for child in self.children:
                    child.paint(d, time, levels, center, u, v)
                continue
            if abs(center) > 1e7 or max(abs(u), abs(v)) > 1e4:
                continue
            pts = [center + p.real * u + p.imag * v for p in self.points]
            pairs = [(z.real, z.imag) for z in pts]
            if self.fill is not None:
                d.polygon(pairs, self.fill)
            if self.edge is not None:
                w = min(128, max(1, round(self.width * math.sqrt(abs(u) * abs(v)))))
                d.line(pairs, self.edge, w, joint="curve")


def compile_scene(p, ink, imported=None):
    """Resolve named symbols with cycle, field, color and expanded workload checks."""
    symbols = p.get("symbols", {})
    if not isinstance(symbols, dict) or len(symbols) > 96:
        raise ValueError("symbols needs a table with up to 96 entries")

    def color(i, label, palette=ink):
        if type(i) is not int or not 0 <= i < len(palette):
            raise ValueError(f"{label} needs an ink index from 0 to {len(palette) - 1}")
        return palette[i]

    paper = p.get("paper", [0])
    if not isinstance(paper, list) or not 1 <= len(paper) <= 16:
        raise ValueError("paper needs 1 to 16 ink indices")
    grain = p.get("grain", 0)
    if not number(grain, 0, 32):
        raise ValueError("grain needs a number from 0 to 32")
    palette = tuple(color(i, "paper") for i in paper)
    built = {}

    def group(rows, label, chain):
        if not isinstance(rows, list) or not 1 <= len(rows) <= 256:
            raise ValueError(f"{label} needs 1 to 256 drawing tables")
        layers = []
        lights = 0
        colors = (imported or {}).get(chain[-1], ink) if chain else ink
        nodes = samples = highest = 0
        for i, row in enumerate(rows):
            where = f"{label}[{i}]"
            if isinstance(row, dict) and "light" in row:
                from lights import Light

                lights += 1
                if chain or lights > 16:
                    raise ValueError(f"{where} use lights in the top-level layers list, up to 16")
                layers.append(Light(row, ink, where))
                continue
            if not isinstance(row, dict) or len(row.keys() & KINDS) != 1:
                raise ValueError(f"{where} needs one path, box, oval or use")
            kind = next(iter(row.keys() & KINDS))
            extras = (
                set(row) - {kind, "count", "dx", "dy", "step", "delay", "offset"} - LIMITS.keys()
            )
            if kind != "use":
                extras -= {"ink", "edge", "width"}
            if extras:
                raise ValueError(f"{where} unknown field {sorted(extras)[0]}")
            count = row.get("count", 1)
            offsets = tuple(row.get(k, 0) for k in ("dx", "dy", "step", "delay", "offset"))
            if (
                type(count) is not int
                or not 1 <= count <= 128
                or not all(number(x, -4096, 4096) for x in offsets)
            ):
                raise ValueError(f"{where} check count (1-128), dx, dy, step, delay or offset")
            channels = tuple(
                channel(row.get(k, int(k in ("scale", "sx", "sy"))), limit, f"{where}.{k}")
                for k, limit in LIMITS.items()
            )
            children = pts = ()
            fill = edge = None
            width = row.get("width", 1)
            val = row[kind]
            if kind == "use":
                if not isinstance(val, str) or val not in symbols:
                    raise ValueError(f"{where} unknown symbol {val!r}")
                if val in chain:
                    raise ValueError(f"{where} circular symbol {val}")
                if val not in built:
                    built[val] = group(symbols[val], f"symbols.{val}", (*chain, val))
                children, n, m, depth = built[val]
                nodes += n * count
                samples += m * count
                if depth > 7:
                    raise ValueError(f"{where} group nesting exceeds eight levels")
            else:
                depth = 0
                if "ink" in row:
                    fill = color(row["ink"], where, colors)
                if "edge" in row:
                    edge = color(row["edge"], where, colors)
                if (fill is None and edge is None) or not number(width, 0.05, 128):
                    raise ValueError(f"{where} needs ink or edge and a positive width up to 128")
                if kind == "path":
                    pts = outline(val, where)
                    if fill and len(pts) < 3:
                        raise ValueError(f"{where} a filled path needs at least three points")
                else:
                    if (
                        not isinstance(val, list)
                        or len(val) != 2
                        or not all(number(v, 0.05, 4096) for v in val)
                    ):
                        raise ValueError(f"{where} needs positive [width, height]")
                    w, h = val[0] / 2, val[1] / 2
                    if kind == "box":
                        pts = tuple(
                            complex(a * w, b * h)
                            for a, b in [(-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)]
                        )
                    else:
                        steps = min(128, max(16, round(6 * math.sqrt(max(w, h)))))
                        pts = tuple(
                            complex(
                                w * math.cos(j * math.tau / steps),
                                h * math.sin(j * math.tau / steps),
                            )
                            for j in range(steps)
                        )
                        pts += pts[:1]
                samples += len(pts) * count
            nodes += count
            if nodes > 2500 or samples > 60000:
                raise ValueError(f"{where} reduce copies or path detail (2500 nodes, 60000 points)")
            layers.append(Layer(channels, (count, *offsets), children, pts, fill, edge, width))
            highest = max(highest, depth + 1)
        return tuple(layers), nodes, samples, highest

    layers = group(p.get("layers", []), "layers", ())[0]
    for name, rows in symbols.items():
        if name not in built:
            built[name] = group(rows, f"symbols.{name}", (name,))
    return palette, grain, layers


class Canvas:
    """A gradient sheet with optional fixed paper grain and an ordered drawing list."""

    def __init__(self, card):
        palette, grain, self.layers = card.drawing
        colors = np.array(palette)
        rows = np.linspace(0, len(colors) - 1, 360)
        strip = np.stack([np.interp(rows, np.arange(len(colors)), c) for c in colors.T], axis=1)
        self.paper = Image.fromarray(strip[:, None, :].astype("uint8")).resize((640, 360))
        self.texture = None
        if grain:
            rng = np.random.default_rng(card.seed)
            noise = np.clip(rng.normal(128, grain, (360, 640)), 0, 255).astype("uint8")
            self.texture = Image.fromarray(noise).convert("RGB")

    def draw(self, t, levels):
        """Return the frame at a local time with normalized response signals."""
        image = self.paper.copy()
        d = ImageDraw.Draw(image)
        for layer in self.layers:
            if isinstance(layer, Layer):
                layer.paint(d, t, levels, 0j, 1 + 0j, 1j)
            else:
                layer.render(image, t, levels)
        if self.texture:
            return ImageChops.add(image, self.texture, offset=-128)
        return image
