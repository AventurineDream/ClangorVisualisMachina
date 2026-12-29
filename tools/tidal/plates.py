"""Tidal, a terminal study driven by audio seconds and seeded ink."""

import math
import tomllib
from dataclasses import dataclass, field
from math import cos, pi, sin

import numpy as np
from PIL import Image, ImageChops, ImageColor, ImageDraw, ImageFilter


@dataclass(frozen=True)
class Card:
    """One palette, one scene and independent motion and response amounts."""

    scene: str
    ink: tuple
    seed: int
    motion: float
    response: float
    curves: dict = field(default_factory=dict)
    mark: tuple = ()
    roles: dict = field(default_factory=dict)
    drawing: tuple = ()
    credits: tuple = ()

    @classmethod
    def load(cls, path):
        """Read one short card before the player starts."""
        with path.open("rb") as f:
            p = tomllib.load(f)
        from scorelight import controls

        if p.get("scene") not in ("water", "till", "porch", "tram", "loom", "canvas"):
            raise ValueError("scene needs water, till, porch, tram, loom or canvas")
        is_canvas = p["scene"] == "canvas"
        sheet = {}
        if is_canvas:
            from shelf import inks, resolve

            p.setdefault("seed", 0)
            p.setdefault("motion", 1)
            p.setdefault("response", 1)
            credits = p.pop("credits", [])
            if not isinstance(credits, list) or not all(isinstance(c, str) for c in credits):
                raise ValueError("credits needs a list of strings")
            p["ink"] = ["#{:02x}{:02x}{:02x}".format(*c) for c in inks(p)]
            p.pop("palette", None)
            imported = resolve(p, path)
            sheet = {k: p.pop(k) for k in ("symbols", "layers", "paper", "grain") if k in p}
        if set(p) - {"scene", "ink", "seed", "response", "motion", "curves", "mark", "roles"}:
            raise ValueError("unknown scene field, check your card")
        roles = p.get("roles", {})
        if (
            not isinstance(roles, dict)
            or set(roles) - {"bass", "lead", "kit", "chord"}
            or not all(isinstance(v, str) and v for v in roles.values())
        ):
            raise ValueError("roles needs member names for bass, lead, kit or chord")
        p["curves"], marks = controls(p["scene"], p.get("curves", {}), p.get("mark", []))
        p["mark"] = tuple(marks)
        for name in ("motion", "response"):
            if type(p.get(name)) not in (float, int) or not 0 <= p[name] <= 1:
                raise ValueError(f"{name} needs a number from 0 to 1")
        if type(p.get("seed")) is not int or p["seed"] < 0:
            raise ValueError("choose a nonnegative integer seed")
        if (
            not isinstance(p.get("ink"), list)
            or not (6 <= len(p["ink"]) <= (16 if is_canvas else 6))
            or not all(isinstance(i, str) for i in p["ink"])
        ):
            raise ValueError("choose 6 to 16 RGB inks" if is_canvas else "choose six RGB inks")
        p["ink"] = tuple(ImageColor.getrgb(i) for i in p["ink"])
        if any(len(i) != 3 or any(not 0 <= n <= 255 for n in i) for i in p["ink"]):
            raise ValueError("use RGB without opacity")
        if is_canvas:
            from canvas import compile_scene

            p["credits"] = tuple(credits)
            p["drawing"] = compile_scene(sheet, p["ink"], imported)
        return cls(**p)


def mix(a, b, v):
    """Interpolate between two inks."""
    return tuple(round(x + (y - x) * v) for x, y in zip(a, b, strict=True))


def oval(d, x, y, w, h, fill=None, line=None, weight=1):
    """Draw around a center point."""
    d.ellipse((x - w, y - h, x + w, y + h), fill, outline=line, width=weight)


def star(d, x, y, r, c):
    """Cut an eight-point sparkle into a plate."""
    d.polygon(
        [
            (
                x + r * (1 if i % 2 == 0 else 0.24) * cos(i * pi / 4),
                y + r * (1 if i % 2 == 0 else 0.24) * sin(i * pi / 4),
            )
            for i in range(8)
        ],
        c,
    )


class Plates:
    """Render from absolute time so a seek needs no history or preroll."""

    def __init__(self, card):
        self.card = card
        self.ink = card.ink
        if card.scene == "canvas":
            from canvas import Canvas

            self.stage = Canvas(card)
            return
        rng = np.random.default_rng(card.seed)
        self.stars = rng.random((249, 4)).tolist()
        self.bars = rng.integers(1, 5, 90).tolist()
        self.base = Image.new("RGB", (640, 360), self.ink[0])
        d = ImageDraw.Draw(self.base)
        for y in range(360):
            v = (1 - y / 360) ** 2 if card.scene == "water" else 0.16 + 0.53 * y / 360
            d.line((0, y, 640, y), mix(self.ink[0], self.ink[1], v))

        if card.scene == "porch":
            from porch import Garden

            self.garden = Garden(self.ink, self.stars)

        if card.scene in ("tram", "loom"):
            if card.scene == "tram":
                from tram import Night

                self.stage = Night(card, self.stars)
            else:
                from loom import Loom

                self.stage = Loom(card, self.stars)

    def paint(self, seconds, levels, columns, rows, motion="full", notes=None):
        """Return one RGB sample per half cell with aspect-preserving framing."""
        img = self.base.copy() if self.card.scene != "canvas" else None
        speed = {"full": 1, "reduced": 0.24, "still": 0}[motion]
        t = seconds * self.card.motion * speed
        low, mid, air = [float(x) * self.card.response * speed for x in levels]
        cues = {
            k: (float(v) * self.card.response * speed, key)
            for k, (v, key) in (notes or {}).items()
            if speed
        }
        signals = {"low": low, "mid": mid, "air": air, **{k: v for k, (v, _) in cues.items()}}
        if self.card.scene == "canvas":
            img = self.stage.draw(t, signals)
        elif self.card.scene in ("tram", "loom"):
            parts = {k: cues.get(name, (0, 60)) for k, name in self.card.roles.items()}
            img = self.stage.draw(t, low, mid, air, parts)
        elif self.card.scene == "porch":
            img = self.garden.draw(t, low, mid, air)
        elif self.card.scene == "water":
            self.water(img, t, low, mid, air)
        else:
            self.till(img, t, low, mid, air)
        if self.card.mark:
            from scorelight import overlay

            overlay(
                img,
                t,
                self.ink,
                self.card.mark,
                signals,
            )
        # Preserve proportions with edge extension on unusually wide terminals.
        target = max(1, columns), max(2, 2 * rows)
        ratio = target[0] / target[1]
        if ratio > 640 / 360:
            w = min(1280, round(360 * ratio))
            canvas = Image.new("RGB", (w, 360), self.ink[0])
            canvas.paste(img, ((w - 640) // 2, 0))
            img = canvas
        elif ratio < 640 / 360:
            w = max(430, round(360 * ratio))
            img = img.crop(((640 - w) // 2, 0, (640 - w) // 2 + w, 360))
        return img.resize(target, Image.Resampling.LANCZOS)

    def water(self, img, t, low, mid, air):
        """Backlight translucent bells over a field of suspended motes."""
        deep, blue, jade, pearl, _, _ = self.ink
        beams = Image.new("RGB", img.size)
        d = ImageDraw.Draw(beams)
        for j in range(13):
            x = 50 * j + 23 * sin(t * 0.22 + j)
            w = 4 + 13 * (1 + cos(j * 32.4 + t * 0.3))
            d.polygon([(x, 0), (x + w, 0), (x - 75, 279), (x - 95 - w, 279)], mix(deep, blue, 0.43))
        rays = beams.reduce(4).filter(ImageFilter.GaussianBlur(3)).resize(img.size)
        img.paste(ImageChops.add(img, rays))
        d = ImageDraw.Draw(img)
        for x, y, z, a in self.stars:
            xx = (650 * x + 12 * sin(y * 18 + t * 0.52) + t * 6 * z) % 650
            yy = (380 * y - t * (2 + 5 * z)) % 380
            r = 0.55 + 1.6 * z**5
            oval(d, xx, yy, r, r, mix(blue, pearl, (0.18 + 0.4 * air) * a))
        for j in range(3):
            pts = [
                (
                    x,
                    319
                    + j * 17
                    + 18 * sin(x * 0.016 + t * 0.39 + j)
                    + 6 * cos(0.032 * x - t * 0.7),
                )
                for x in range(-3, 650, 4)
            ]
            d.polygon([*pts, (650, 365), (-3, 365)], mix(deep, blue, 0.38 - 0.15 * j))
            d.line(pts, mix(blue, jade, 0.23), 1)
        for x, y, r, q in [
            (87, 154, 41, 1.2),
            (515, 161, 57, 2.2),
            (576, 59, 27, 0.1),
            (177, 45, 21, 0.8),
        ]:
            self.bell(
                d,
                x + 24 * sin(t * 0.36 + q),
                y + 19 * cos(t * 0.65 + q),
                r,
                t + 4 * q,
                low,
                mid,
                True,
            )
        x = 300 + 57 * sin(0.41 * t - 0.6)
        y = 124 + 20 * cos(t * 0.77) + 13 * sin(t * 1.42)
        self.bell(d, x, y, 112, t, low, mid, False)
        for j in range(23):
            u = (j * 29 - t * 23) % 720 - 40
            v = 250 + 44 * sin(0.012 * u + 0.43 * t) + 15 * sin(j * 2.4 + t * 0.5)
            size = 4 + 3 * (1 + cos(j))
            if abs(u - x) < 100:
                continue
            c = mix(jade, pearl, 0.18 + 0.43 * air)
            d.polygon(
                [
                    (u - size, v),
                    (u, v - size * 0.3),
                    (u + size * 0.6, v),
                    (u + size, v - 3),
                    (u + size, v + 3),
                    (u + size * 0.6, v),
                    (u, v + size * 0.3),
                ],
                c,
            )
        # Glow never feeds back, so repeats and held frames agree.
        glow = img.reduce(4).filter(ImageFilter.GaussianBlur(2))
        bloom = glow.point([round(x**1.27 * 0.077) for x in range(256)] * 3)
        img.paste(ImageChops.add(img, bloom.resize(img.size)))

    def bell(self, d, x, y, r, t, low, mid, far):
        """Contraction, a traveling fringe, and delayed trailing oral arms."""
        deep, blue, jade, pearl, coral, iris = self.ink
        if far:
            jade, pearl, coral, iris = mix(blue, jade, 0.55), jade, mix(blue, coral, 0.45), blue
        pulse = sin(t * 2.66) * 0.75 + low * 0.45
        w = r * (1 - 0.135 * pulse)
        h = r * (0.74 + 0.13 * pulse)
        for i in range(-8, 9):
            length = r * (1.44 + 0.4 * sin(i * 3.9) + 0.39 * cos(i * 0.35))
            points = []
            for k in range(57):
                a = k / 56
                dx = (
                    i * w * 0.089 * (1 - 0.56 * a)
                    + a * r * (0.27 * sin(4 * a - t * 1.5) + 0.21 * cos(8 * a - t + i))
                    + r * 0.052 * sin(19 * a - 2 * t + i)
                )
                points.append((x + dx, y + length * a))
            d.line(points, mix(blue, jade, 0.4) if i % 3 else coral, max(1, round(r * 0.014)))
            if abs(i) < 3:
                d.line(points, iris, round(r * 0.055) + 1)
                d.line(points, mix(coral, pearl, 0.35), max(1, round(r * 0.021)))
            if not far:
                for j in range(4):
                    u, v = points[int((t * 8 + 13 * j + i * 7) % 55)]
                    oval(d, u, v, 1.65, 2.2, pearl)
        oval(d, x, y, w, 0.21 * r, iris, pearl, 2)
        oval(d, x, y, w * 0.83, 0.16 * r, deep, coral, 2)
        for j in range(17):
            a = 2 * pi * j / 17
            oval(
                d,
                x + w * 0.74 * cos(a),
                y + 0.13 * r * sin(a),
                0.074 * r,
                0.087 * r,
                coral if j % 3 else iris,
            )
        for k in range(50):
            a = k / 50
            width = w * math.sqrt(1 - a * a)
            d.line(
                (x - width, y - a * h, x + width, y - a * h),
                mix(blue, jade, 0.24 + 0.71 * a * a),
                max(2, round(h / 44)),
            )
        for j in range(-7, 8):
            s = j / 7
            path = []
            for k in range(31):
                a = k * pi / 60
                path.append(
                    (
                        x + w * s * cos(a) + r * 0.1 * sin(2 * a) * sin(3 * s + t),
                        y - h * sin(a) + r * 0.17 * (1 - s * s) * cos(a),
                    )
                )
            d.line(
                path,
                mix(jade, pearl, 0.28 + mid * 0.55) if j % 2 else mix(blue, iris, 0.43),
                max(1, round(0.026 * r)),
            )
        for j in range(31):
            s = (j - 15) / 15
            xx = x + s * w
            yy = y + r * 0.18 * (1 - s * s) + 0.033 * r * cos(j * pi + t * 2)
            oval(d, xx, yy, r * 0.042, r * 0.045, pearl if j % 2 else jade)
        for j in range(5):
            oval(
                d,
                x + r * 0.13 * (j - 2),
                y - r * (0.19 + 0.09 * cos(j * 2 + t)),
                r * 0.072,
                r * 0.064,
                iris,
                coral,
                2,
            )
        d.arc((x - w, y - h, x + w, y + h), 182, 356, pearl, max(1, round(0.029 * r)))

    def till(self, img, t, low, mid, air):
        """A lunar vending machine, a living price tag and a tiled floor."""
        night, violet, orange, paper, foil, red = self.ink
        d = ImageDraw.Draw(img)
        for x, y, z, a in self.stars[:141]:
            u = (x * 640 + 6 * t * z) % 640
            v = y * 279
            if z > 0.91:
                star(d, u, v, 3 + 6 * a + 2 * sin(t * 2 + a * 11), foil if a > 0.5 else paper)
            else:
                oval(d, u, v, 1, 1, mix(violet, paper, z))
        # Orbiting coin and torn strips pass behind the moth.
        x = 320 + 18 * sin(0.61 * t)
        y = 157 + 14 * cos(t * 0.87)
        for j in range(4):
            r = 121 + j * 7 + 4 * low
            oval(d, x, y, r, r, orange if j == 0 else None, paper if j % 2 else red, 2)
        for j in range(12):
            v = j * 10
            half = math.sqrt(121**2 - v * v)
            d.line((x - half, y + v, x + half, y + v), red, 2 + j // 3)
        for side in (-1, 1):
            for j in range(3):
                u = 320 + side * (212 + j * 57 + 14 * cos(t + j))
                v = ((t * (26 + 7 * j) + 144 * j + side * 70) % 530) - 145
                d.polygon(
                    [(u - 16, v), (u + 22, v + 6), (u + 16, v + 121), (u - 22, v + 116)], paper
                )
                for i in range(15):
                    b = self.bars[i + 20 * j]
                    d.line(
                        (
                            u - 12 - i * 0.3,
                            v + 7 + i * 7,
                            u + 16 - i * 0.3 - 3 * (i % 3),
                            v + 11 + i * 7,
                        ),
                        night,
                        b,
                    )
        for j in range(10):
            z = (j + t * 0.92) % 10
            y0 = 276 + z * z
            y1 = 276 + (z + 1) ** 2
            for i in range(-13, 13):
                if (i + j) % 2:
                    continue
                a = 25 + z * 5
                d.polygon(
                    [
                        (320 + i * a, y0),
                        (320 + (i + 1) * a, y0),
                        (320 + (i + 1) * (a + 5), y1),
                        (320 + i * (a + 5), y1),
                    ],
                    red,
                )
        oval(d, x, 306, 100, 11, night)
        for side in (-1, 1):
            # A hinged wing foreshortens around the thorax.
            extent = 0.77 + 0.22 * cos(t * 3.1) + 0.08 * low

            def point(u, v, side=side, extent=extent):
                return (x + side * (u * extent), y + v - 0.1 * u * sin(3.1 * t))

            for scale, c in [(1, night), (0.965, foil), (0.885, night), (0.79, red)]:
                wing = [
                    (5, 2),
                    (34, -52),
                    (96, -94),
                    (158, -102),
                    (224, -92),
                    (238, -68),
                    (213, -18),
                    (172, 7),
                    (127, 15),
                    (159, 32),
                    (151, 76),
                    (108, 94),
                    (88, 137),
                    (65, 122),
                    (68, 88),
                    (32, 62),
                ]
                d.polygon([point(a * scale, b * scale) for a, b in wing], c)
            for j in range(7):
                d.line([point(12, 10), point(54 + j * 16, -53 - 22 * sin(j * 0.51))], night, 3)
            for u, v, r in [(119, -33, 39), (81, 44, 24)]:
                xx, yy = point(u, v)
                for scale, c in [(1, night), (0.89, orange), (0.68, paper), (0.45, night)]:
                    oval(d, xx, yy, r * extent * scale, r * scale, c)
                xx, yy = point(u + 4 * sin(t * 1.4), v - 4)
                star(d, xx, yy, r * (0.18 + 0.15 * air), foil)
            for j in range(10):
                u, v = point(48 + 15 * j, -52 - 27 * sin(j * 0.29))
                oval(d, u, v, 3, 4, paper)
            d.line([point(4, -33), point(28, -68), point(71, -98), point(82, -87)], night, 6)
            d.line([point(4, -33), point(28, -68), point(71, -98), point(82, -87)], paper, 2)
            star(d, *point(82, -87), 8, foil)
        oval(d, x, y - 27, 24, 28, night, paper, 3)
        for side in (-1, 1):
            oval(d, x + side * 11, y - 31, 6, 8, foil)
        d.rounded_rectangle((x - 27, y - 16, x + 27, y + 83), 7, paper, night, 4)
        for j in range(13):
            d.line((x - 19, y - 5 + j * 5, x + 19, y - 5 + j * 5), night, self.bars[j])
        for side in (-1, 1):
            xx = x + side * 10
            oval(d, xx, y + 64, 6, 6, None, night, 4)
            d.line((xx + 5, y + 65, xx + 2, y + 75, xx - 5, y + 75), night, 3)
        for j in range(7):
            star(
                d,
                320 + 257 * cos(t * 0.28 + j * 0.9),
                160 + 124 * sin(t * 0.28 + j * 0.9),
                6 + 4 * mid,
                foil,
            )
