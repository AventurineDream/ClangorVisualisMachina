"""Screen-space light drawings for Tidal. All geometry is a function of the playhead."""

from functools import lru_cache
from math import cos, pi, radians, sin, tau

import numpy as np
from canvas import channel
from PIL import Image, ImageChops, ImageDraw, ImageFilter
from scorelight import Curve, number
from shelf import BANK, inks

from clangor_visualis_machina.viz.fractals import escape_contours

SIZE = (640, 360)
CONTROL = {
    "x": (320, 4096),
    "y": (180, 4096),
    "turn": (0, 7200),
    "scale": (1, 5),
    "spread": (0.5, 1),
}


def tint(rgb, strength):
    """Scale a beam's ink at fixed exposure."""
    return tuple(min(255, round(c * strength)) for c in rgb)


def point(x, y, r, a):
    """Locate a point on a radial drawing."""
    return x + r * cos(a), y + r * sin(a)


def dot(d, x, y, r, c):
    """Mark a lens, tracer or vertex."""
    d.ellipse((x - r, y - r, x + r, y + r), fill=c)


@lru_cache(maxsize=4)
def field(style, detail, colors):
    """Bake one smooth escape-distance print from the native CVM fractal engine."""
    h, w = 640, 960
    x = np.linspace(-2.06, 2.06, w, dtype=np.float32)[None, :]
    y = np.linspace(-1.37, 1.37, h, dtype=np.float32)[:, None]
    if style == "mandelbrot":
        x = x - 0.54
    distance = escape_contours(
        x, y, julia=complex(-0.743, 0.119) if style == "julia" else None, iterations=detail
    )
    a, b, c, hot = colors
    stops = [
        (0, 0, 0),
        tint(b, 0.20),
        tint(c, 0.36),
        tint(a, 0.62),
        tint(hot, 0.83),
        tint(b, 0.65),
        tint(b, 0.21),
        tint(c, 0.50),
        tint(a, 0.53),
        tint(b, 0.24),
        (0, 0, 0),
    ]
    index = np.clip(-np.log2(distance + 0.000035), 0, 15)
    v = np.interp(index, [0, 0.65, 1.4, 2.4, 3.3, 4.4, 5.8, 7, 9.5, 12, 15], range(len(stops)))
    rgb = np.stack(
        [np.interp(v, range(len(row)), row) for row in zip(*stops, strict=True)], axis=-1
    )
    edge = np.minimum(
        1,
        np.minimum(2.06 - np.abs(x + (0.54 if style == "mandelbrot" else 0)), 1.37 - np.abs(y)) * 6,
    )
    return Image.fromarray((rgb * np.clip(edge, 0, 1)[:, :, None]).astype("uint8"))


class Light:
    """A named optical layer with local overrides and an independent cue envelope."""

    def __init__(self, row, ink, where):
        name = row["light"]
        if not isinstance(name, str) or name not in BANK["look"]:
            raise ValueError(f"{where} unknown light {name!r}, see --presets")
        props = BANK["look"][name]
        extra = (
            set(row)
            - CONTROL.keys()
            - {
                "light",
                "palette",
                "colors",
                "detail",
                "depth",
                "rate",
                "glow",
                "gain",
                "pulse",
                "drive",
                "amount",
                "width",
                "offset",
            }
        )
        if extra:
            raise ValueError(f"{where} unknown light property {sorted(extra)[0]}")
        self.style = props["style"]
        self.family = props["family"]
        self.channels = [
            channel(row.get(k, props.get(k, default)), limit, where + "." + k)
            for k, (default, limit) in CONTROL.items()
        ]
        self.gain = Curve.read(where + ".gain", row.get("gain", 1), (0, 1))
        self.drive = row.get("drive", "low")
        if not isinstance(self.drive, str) or not self.drive:
            raise ValueError(f"{where} drive needs low, mid, air or a score member")
        for key, default, lo, hi in [
            ("rate", props["rate"], -3, 3),
            ("glow", 0.83, 0, 1),
            ("amount", 0.32, 0, 1),
            ("pulse", 0, -1, 1),
            ("width", 1, 0.35, 3),
            ("offset", 0, -3600, 3600),
        ]:
            value = row.get(key, default)
            if not number(value, lo, hi):
                raise ValueError(f"{where}.{key} must be in {lo} to {hi}")
            setattr(self, key, value)
        self.n = row.get("detail", props["detail"])
        self.depth = row.get("depth", props["depth"])
        lo, hi = (
            (10, 56)
            if self.style in ("julia", "mandelbrot")
            else (3, 12 if self.style == "tree" else 24)
        )
        if type(self.n) is not int or not lo <= self.n <= hi:
            raise ValueError(f"{where}.detail must be an integer in {lo} to {hi}")
        if type(self.depth) is not int or not 1 <= self.depth <= 6:
            raise ValueError(f"{where}.depth must be an integer in 1 to 6")
        if "palette" in row:
            ink = inks({"palette": row["palette"]})
        ids = row.get("colors", [2, 3, 4, 5])
        if (
            not isinstance(ids, list)
            or len(ids) != 4
            or not all(type(i) is int and 0 <= i < len(ink) for i in ids)
        ):
            raise ValueError(f"{where}.colors needs four ink indices")
        self.colors = tuple(ink[i] for i in ids)
        if self.style in ("julia", "mandelbrot") and ("depth" in row or "width" in row):
            raise ValueError(f"{where} use detail and scale for field lights, omit width and depth")
        self.print = (
            field(self.style, self.n, self.colors)
            if self.style in ("julia", "mandelbrot")
            else None
        )

    def render(self, image, t, levels):
        """Modulate the written gain without relighting a faded-out layer."""
        signal = levels.get(self.drive, 0)
        gain = min(1.0, max(0.0, self.gain(t) * (1 + self.pulse * signal)))
        if gain < 0.002:
            return
        x, y, turn, z, spread = (k(t, levels) if callable(k) else k for k in self.channels)
        z = min(5, z)
        if z < 0.01:
            return
        spread = max(0, min(1, spread))
        pulse = signal * self.amount
        phase = (t + self.offset) * self.rate
        a = radians(turn)
        if self.print:
            angle = a + 0.21 * phase
            unit = 1.62 / (z * (1 + 0.07 * pulse) * (1 + spread * (0.6 + 0.53 * sin(phase * 0.57))))
            c = cos(angle) * unit
            s = sin(angle) * unit
            mx = 480 + 78 * spread * sin(phase * 0.31)
            my = 320 + 48 * spread * cos(phase * 0.37)
            light = self.print.transform(
                SIZE,
                Image.Transform.AFFINE,
                (c, s, mx - x * c - y * s, -s, c, my + x * s - y * c),
                Image.Resampling.BILINEAR,
            )
        else:
            light = Image.new("RGB", SIZE)
            d = ImageDraw.Draw(light)
            if self.family == "mandala":
                self.mandala(d, x, y, a, z, phase, spread, pulse)
            elif self.style == "tree":
                self.tree(d, x, y, a, z, phase, spread, pulse)
            else:
                self.beams(d, x, y, a, z, phase, spread, pulse)
        # Broad haze is computed at quarter size. The narrow core stays sharp.
        if self.glow:
            small = light.resize((160, 90), Image.Resampling.BOX)
            bloom = ImageChops.add(
                small.filter(ImageFilter.BoxBlur(1.4)),
                small.filter(ImageFilter.BoxBlur(5.7)),
                scale=(5 if self.print else 0.65) / max(self.glow, 1e-6),
            )
            light = ImageChops.add(light, bloom.resize(SIZE, Image.Resampling.BILINEAR))
        image.paste(ImageChops.add(image, light if gain == 1 else light.point(lambda i: i * gain)))

    def mandala(self, d, x, y, a, z, t, spread, pulse):
        """Interleave mirrored lobes, nesting facets, orbit pearls and tracer rings."""
        ca, cb, cc, hot = self.colors
        delta = tau / self.n
        r = z * 155 * (1 + 0.075 * pulse)
        for i in range(self.depth):
            u = i / max(1, self.depth - 1)
            size = r * (0.72**i)
            spin = a + (-1) ** i * (t * 0.105 + spread * 0.26 * sin(t * 0.73 + i)) + delta * i / 2
            hue = (ca, cb, cc, ca, cc, cb)[i]
            width = max(1, round(self.width * (1.5 - 0.6 * u)))
            flex = 0.38 + spread * 0.31 + 0.16 * cos(t * 1.1 - i) + pulse * 0.21
            for j in range(self.n):
                tip = spin + j * delta
                for side in (-1, 1):
                    sign = delta * side
                    if self.style == "petal":
                        pts = []
                        for k in range(17):
                            v = k / 16
                            sweep = flex * sin(pi * v) * (0.4 + 0.6 * v)
                            pts.append(point(x, y, size * (1 - 0.58 * v), tip + sign * sweep))
                    else:
                        pts = [
                            point(x, y, size * f, tip + sign * s)
                            for f, s in [(1, 0), (0.71, flex), (0.55, -0.17), (0.32, 0.25)]
                        ]
                    d.line(pts, tint(hue, 0.78), width)
                    d.line(
                        [(x + (px - x) * 0.93, y + (py - y) * 0.93) for px, py in pts],
                        tint(hue, 0.32),
                        1,
                    )
                px, py = point(x, y, size, tip)
                dot(d, px, py, max(1, size * 0.014), hot)
                if i == 0:
                    for k in range(1, 6):
                        px, py = point(x, y, size * (1 + 0.021 * k), tip)
                        dot(d, px, py, 1, tint(hue, 1 - k * 0.14))
                    d.line(
                        [point(x, y, size * f, tip + delta * 0.5) for f in (0.84, 1.035)],
                        tint(cb, 0.72),
                        1,
                    )
            radius = size * 0.83
            d.ellipse((x - radius, y - radius, x + radius, y + radius), outline=tint(hue, 0.40))
        for j in range(3 * self.n):
            fx, fy = point(x, y, 1.045 * r, a + t * 0.082 + j * delta / 3)
            dot(d, fx, fy, 1.2, cc)
        for i in range(4):
            rr = r * (0.035 + 0.028 * i)
            d.ellipse((x - rr, y - rr, x + rr, y + rr), outline=(hot, ca, cb, cc)[i], width=2)
        dot(d, x, y, 0.023 * r, hot)

    def tree(self, d, x, y, a, z, t, spread, pulse):
        """Recursively branch a rotating canopy with in-phase mirrored arms."""

        def grow(px, py, angle, length, k):
            qx, qy = point(px, py, length, angle)
            color = self.colors[(k // 2) % 3]
            d.line((px, py, qx, qy), color, max(1, round(self.width * (2.6 - k * 0.37))))
            dot(d, qx, qy, max(0.85, 2.5 - 0.32 * k), self.colors[3])
            if k + 1 < self.depth:
                fork = 0.21 + spread * 0.84 + 0.21 * sin(t * 1.6 + k * 0.65) + pulse * 0.18
                for side in (-1, 1):
                    grow(qx, qy, angle + side * fork, length * 0.69, k + 1)

        for j in range(self.n):
            grow(x, y, a + t * 0.17 + tau * j / self.n, 68 * z, 0)

    def beams(self, d, x, y, a, z, t, spread, pulse):
        """Project paired fans, scanning silk sheets or a perspective beam tunnel."""
        ca, cb, cc, hot = self.colors

        def scene(u, v):
            return x + z * (u * cos(a) - v * sin(a)), y + z * (u * sin(a) + v * cos(a))

        if self.style == "tunnel":
            base = a + 0.35 * t
            n = self.n
            px = x + z * 66 * sin(t * 0.72) * spread
            py = y + z * 35 * sin(t * 0.93)
            for j in range(n):
                angle = base + tau * j / n
                far = point(x, y, z * 420, angle)
                close = point(px, py, z * (25 + pulse * 12), angle)
                d.line([close, far], tint(self.colors[j % 3], 0.78), max(1, round(self.width)))
            for i in range(self.depth):
                u = ((i + t * 0.51) % self.depth) / self.depth
                r = z * (25 + 390 * u**2.4)
                spin = base + spread * 0.46 * sin(t + 4 * u)
                pts = [
                    point(px + (x - px) * u, py + (y - py) * u, r, spin + tau * j / n)
                    for j in range(n)
                ]
                pts.append(pts[0])
                c = tint((ca, cb, cc)[i % 3], min(1, u * 6, (1 - u) * 9))
                d.line(pts, c, max(1, round(2 * self.width)))
            return
        rigs = []
        for i in range(self.depth):
            h = (i / (self.depth - 1) - 0.5) * 2 if self.depth > 1 else 0
            side = (-1) ** i
            ox = 229 * h
            oy = 116 - 44 * (1 - abs(h))
            pivot = scene(ox, oy)
            direction = (
                -pi / 2
                - 0.61 * h
                + side * (0.48 * sin(1.31 * t + i * 0.18) + 0.32 * sin(t * 0.55) + 0.22 * pulse)
            )
            arc = spread * (0.71 + 0.43 * cos(t * 1.56 + 0.41 * i) + 0.26 * pulse)
            rays = []
            for j in range(self.n):
                w = 2 * j / (self.n - 1) - 1
                theta = direction + w * arc
                far = scene(ox + 805 * cos(theta), oy + 805 * sin(theta))
                rays.append(far)
            color = (ca, cc, cb, ca, cc, cb)[i]
            rigs.append((pivot, rays, color))
            for k in range(8):
                v = 1 - k * 0.116
                ends = [
                    (pivot[0] + v * (p[0] - pivot[0]), pivot[1] + v * (p[1] - pivot[1]))
                    for p in (rays[0], rays[-1])
                ]
                d.polygon(
                    [pivot, *ends],
                    tint(color, (0.02 + 0.0028 * k * k) * (1.6 if self.style == "sheet" else 0.7)),
                )
        for pivot, rays, color in rigs:
            for j, far in enumerate(rays):
                edge = j in (0, self.n - 1)
                power = 1 if edge else 0.26 if self.style == "sheet" else 0.72
                d.line([pivot, far], tint(color, 0.14 * power), max(3, round(5 * self.width)))
                d.line(
                    [pivot, far], tint(color, power), max(1, round((2 if edge else 1) * self.width))
                )
                if edge:
                    d.line([pivot, far], tuple(min(255, int(k * 0.77 + 72)) for k in color), 1)
            for radius, c in [(8, tint(color, 0.48)), (4, color), (2, hot)]:
                dot(d, *pivot, radius, c)
            d.line([(pivot[0] - 21, pivot[1]), (pivot[0] + 21, pivot[1])], hot, 1)
