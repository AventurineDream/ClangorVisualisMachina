"""Leave a Light On • a hinged moth and a lantern on a summer porch."""

from math import cos, pi, sin

import numpy as np
from PIL import Image, ImageDraw
from plates import mix, oval, star
from scipy.interpolate import PchipInterpolator

# Snapshot of the sound study's fraction, lateral position, height, depth,
# wing rate and effort. Keep the visual worktree runnable without Studio.
FLIGHT = [
    [0, -1, 0.5, 1.1, 15, 0],
    [0.032, -0.8, 0.72, 0.77, 29, 0.44],
    [0.093, 0.1, 0.93, 0.78, 34, 0.94],
    [0.15, 1.02, 1, 1.31, 23, 0.7],
    [0.21, 1, 1.1, 2.1, 25, 0.28],
    [0.27, 0.82, 0.76, 1.23, 32, 0.49],
    [0.302, 0.16, 0.88, 0.60, 35, 0.97],
    [0.345, -0.24, 0.79, 0.9, 28, 0.74],
    [0.4, -1.3, 1.2, 1.58, 34, 0.17],
    [0.48, 0.87, 1, 1.52, 29, 0.31],
    [0.53, 0.57, 1.1, 0.9, 31, 0.85],
    [0.58, -0.08, 0.87, 0.61, 25, 0.84],
    [0.65, -1.3, 1.5, 1.6, 26, 0.4],
    [0.74, 0.72, 1.1, 1.89, 31, 0.23],
    [0.83, 1.13, 1.3, 1.28, 32, 0.58],
    [0.89, -0.36, 0.67, 0.81, 27, 0.98],
    [0.94, -0.33, 0.15, 0.97, 18, 0.48],
    [0.96, -0.32, 0.0, 0.98, 13, 0],
    [1, -0.32, 0.0, 0.98, 12, 0],
]
path = PchipInterpolator([row[0] * 22 for row in FLIGHT], [row[1:] for row in FLIGHT])
cycles = path.antiderivative()


def point(x, y, a, r):
    """Step from a center in the screen plane."""
    return x + r * cos(a), y + r * sin(a)


def petal(d, x, y, a, r, w, c):
    """A pointed petal or leaf around a midrib."""
    d.polygon(
        [(x, y), point(x, y, a - w, 0.59 * r), point(x, y, a, r), point(x, y, a + w, 0.55 * r)], c
    )


class Garden:
    """Frame the flight with a light, distant ridges and meadow flowers."""

    def __init__(self, ink, stars):
        self.ink = ink
        self.stars = stars
        night, plum, gold, silk, _jade, red = ink
        self.base = Image.new("RGB", (640, 360), night)
        d = ImageDraw.Draw(self.base)
        for y in range(360):
            v = min(1, y / 247)
            c = mix(night, plum, min(1, 1.38 * v))
            d.line((0, y, 640, y), mix(c, red, v**4 * 0.59))
        for x, y, r, _ in stars:
            oval(d, x * 640, y * 245, r, r, mix(plum, silk, 0.35 + 0.5 * r))
        # Slender moon and painted hills above the river.
        x, y = np.meshgrid(np.arange(640), np.arange(360))
        halo = (np.exp(-((x - 483) ** 2 + (y - 69) ** 2) / 2200) * 51).astype("uint8")
        self.base.paste(Image.new("RGB", self.base.size, silk), mask=Image.fromarray(halo))
        moon = Image.new("L", self.base.size)
        cut = ImageDraw.Draw(moon)
        oval(cut, 483, 69, 26, 26, 255)
        oval(cut, 492, 60, 26, 26, 0)
        self.base.paste(Image.new("RGB", self.base.size, silk), mask=moon)
        d = ImageDraw.Draw(self.base)
        for layer in range(3):
            shade = mix(plum, night, 0.25 + 0.3 * layer)
            for x in range(640):
                y = (
                    210
                    + layer * 20
                    + 16 * sin(x * 0.018 + layer * 3.2)
                    + 9 * sin(x * 0.034 + layer)
                )
                d.line((x, y, x, 302), shade)
                if x % 6 == 0:
                    d.polygon(
                        [(x - 6, y + 3), (x, y - 20 * stars[x % 249][2]), (x + 6, y + 6)], shade
                    )
        for y in range(268, 360):
            d.line((0, y, 640, y), mix(plum, night, (y - 265) / 95))
        for x, y, r, u in stars:
            yy = 269 + 60 * y
            xx = 483 + 175 * (x - 0.5) * (y + 0.24)
            d.line((xx, yy, xx + 26 * r, yy), mix(plum, gold, 0.1 + 0.45 * u * (1 - y)))
        # Halo falls off radially from the suspended lamp.
        x, y = np.meshgrid(np.arange(640), np.arange(360))
        glow = (np.exp(-((x - 96) ** 2 + (y - 127) ** 2) / 6500) * 179).astype("uint8")
        self.base.paste(Image.new("RGB", self.base.size, red), mask=Image.fromarray(glow))
        d = ImageDraw.Draw(self.base)
        for side in (1, -1):
            for i in range(4):
                xx = side * (i * 9 + 2) + (0 if side == 1 else 639)
                d.line([(xx, 0), (xx, 180), (xx + side * 13, 360)], night, 9)
            for i in range(13):
                x = i * 14
                y = 74 * (1 - x / 188) ** 2
                w = x if side == 1 else 640 - x
                d.line((w, 0, w, y), night, 19)
        for i in range(20):
            x = 636 - 4 * i
            y = i * 6 + 10 * sin(i * 0.53)
            d.line((x, y, x + 6, y - 11), night, 4)
            for side in (1, -1):
                petal(d, x, y, 1.45 + side * 0.95 + i * 0.06, 20 + 9 * sin(i), 0.48, night)
        for x, y, r, u in stars[:60]:
            xx = 640 * x
            yy = 295 + y * 89
            petal(
                d,
                xx,
                yy,
                -pi * 0.5 + (r - 0.5) * 1.3,
                (25 + u * 90) * (abs(x - 0.5) + 0.2),
                0.32,
                mix(night, plum, u * 0.5),
            )
        d.rectangle((0, 300, 640, 311), night)
        d.line((0, 300, 640, 300), mix(gold, night, 0.5), 2)
        for x in range(0, 640, 59):
            d.line((x, 309, x, 360), night, 11)
            oval(d, x, 319, 11, 7, night)

    def draw(self, t, low, mid, air):
        """Light the glass, pollen, flowers and moth from three frequency bands."""
        night, _plum, gold, silk, jade, red = self.ink
        img = self.base.copy()
        d = ImageDraw.Draw(img)
        # The lantern sways slowly. The sound changes the glass and sparks.
        x = 96 + 4 * sin(0.92 * t)
        d.line((99, 0, x, 77), night, 5)
        oval(d, x, 66, 9, 11, None, gold, 2)
        d.polygon([(x - 30, 101), (x - 17, 163), (x, 176), (x + 17, 163), (x + 30, 101)], night)
        d.polygon(
            [(x - 25, 103), (x - 14, 160), (x, 168), (x + 14, 160), (x + 25, 103)],
            mix(red, gold, 0.42 + low * 0.58),
        )
        oval(d, x, 134, 13, 25, mix(gold, silk, 0.68 + low * 0.3))
        star(d, x, 133, 11 + 10 * mid, silk)
        for s in (-1, 1):
            d.line((x + s * 14, 99, x + s * 7, 166), night, 3)
        d.polygon([(x - 39, 103), (x - 21, 88), (x, 73), (x + 21, 88), (x + 39, 103)], night)
        d.line((x - 32, 99, x, 81, x + 32, 99), gold, 2)
        d.line((x - 18, 164, x, 173, x + 18, 164), night, 6)
        oval(d, x, 180, 4, 6, night)
        for i, (u, v, _r, q) in enumerate(self.stars[:45]):
            xx = u * 640 + 16 * sin(t * 0.6 + q * 16)
            yy = v * 287 + 9 * sin(t * 0.77 + i)
            w = (0.5 + 0.5 * sin(t * 2.2 + i)) ** 2
            if i % 5 == 0:
                star(d, xx, yy, 2 + (3 + 5 * air) * w, silk)
            else:
                oval(d, xx, yy, 1 + 2 * w, 1 + 2 * w, mix(gold, silk, w))
        for side in (-1, 1):
            for j in range(11):
                u, v, _r, q = self.stars[j + (side + 1) * 12]
                xx = (0 if side < 0 else 640) - side * (12 + u * 167)
                yy = 215 + v * 121 + u * 32
                xx += 4 * cos(0.88 * t + v * 14)
                stem = mix(night, jade, 0.38)
                d.line((xx, yy, xx + side * 17, 365), stem, 2)
                for k in range(3):
                    petal(
                        d,
                        xx + side * (3 + 3 * k),
                        yy + 25 + k * 14,
                        -1.58 + (-1) ** k,
                        24,
                        0.32,
                        mix(night, jade, 0.23 + 0.19 * k),
                    )
                radius = 8 + 9 * q + low * 2
                color = (red, gold, jade)[j % 3]
                for k in range(8):
                    petal(d, xx, yy, 0.25 * k * pi + u + t * 0.065, radius, 0.40, color)
                oval(d, xx, yy, radius * 0.37, radius * 0.37, night)
                oval(d, xx, yy, 2, 2, silk)
        self.moth(d, t, mid)
        return img

    def moth(self, d, t, mid):
        """Project paired wings about the thorax with a slower trailing hindwing."""
        sec = min(t, 22)
        dx, y, z, _, effort = path(sec)
        x = 320 + 118 * dx
        y = 272 - 121 * y + effort * 6 * sin(5 * t)
        size = 0.83 / (z + 0.25)
        bank = 0.21 * path(sec, 1)[0] + 0.08 * sin(t * 3) * effort
        beat = 2 * pi * cycles(sec)[3] / 16

        self.hinges(self.ink, d, t, mid, x, y, size, bank, effort, beat)

    @staticmethod
    def hinges(ink, d, t, mid, x, y, size, bank, effort, beat):
        """Draw Lantern at a supplied hinge phase, bank angle and world position."""
        night, plum, gold, silk, jade, red = ink

        # Wrapped wing angle is slowed for readable 24 fps projection.
        def body(u, v):
            return x + size * (u * cos(bank) - v * sin(bank)), y + size * (
                u * sin(bank) + v * cos(bank)
            )

        for side in (-1, 1):
            for j in range(3):
                d.line(
                    [
                        body(side * 7, j * 9),
                        body(side * (20 + 5 * j), 3 + 12 * j),
                        body(side * 21, 9 + 16 * j),
                    ],
                    night,
                    max(2, round(3 * size)),
                )
            for back in (True, False):
                hinge = (
                    0.31
                    + effort * (0.35 + 0.61 * sin(beat - (0.59 if back else 0)))
                    + 0.12 * side * sin(2 * t) * effort
                )

                def wing(u, v, side=side, hinge=hinge):
                    # Foreshortening, modest twist and a view from above.
                    a = min(1.41, hinge + 0.0008 * u * effort)
                    return body(side * (u * cos(a) + 6), v + 0.28 * u * sin(a))

                if back:
                    pts = [
                        (0, -5),
                        (90, -17),
                        (108, 31),
                        (94, 52),
                        (80, 61),
                        (70, 60),
                        (65, 86),
                        (80, 115),
                        (58, 100),
                        (48, 76),
                        (33, 65),
                        (17, 55),
                    ]
                    veining = pts[2:9]
                    ox, oy, rr = 56, 33, 17
                else:
                    pts = [
                        (0, -17),
                        (46, -57),
                        (105, -84),
                        (158, -87),
                        (147, -58),
                        (141, -37),
                        (132, -12),
                        (115, 8),
                        (92, 15),
                        (60, 12),
                        (29, 3),
                        (0, 13),
                    ]
                    veining = pts[3:10]
                    ox, oy, rr = 88, -32, 23
                for scale, c in (
                    (1, night),
                    (0.968, silk),
                    (0.929, plum),
                    (0.88, red),
                    (0.75, gold),
                    (0.56, silk),
                ):
                    d.polygon([wing(u * scale, v * scale) for u, v in pts], c)
                for u, v in veining:
                    d.line(
                        [wing(0, 0), wing(0.55 * u, 0.73 * v), wing(0.94 * u, 0.94 * v)],
                        mix(night, red, 0.35),
                        max(1, round(2 * size)),
                    )
                    oval(d, *wing(0.86 * u, 0.85 * v), size * 3, size * 3, silk)
                for scale, c in [
                    (1.12, night),
                    (1, silk),
                    (0.8, night),
                    (0.58, jade),
                    (0.38, plum),
                ]:
                    d.polygon([wing(*point(ox, oy, j * pi / 16, rr * scale)) for j in range(32)], c)
                star(d, *wing(ox, oy), size * (4 + 4 * mid), silk)
            # Pectinate antennae.
            for j in range(15):
                a = side * (7 + j * 2.7)
                b = -21 - 5.7 * j + 0.18 * j * j
                d.line(
                    [body(a, b), body(a + side * 2.7, b - 5.7 + 0.18 * (2 * j + 1))],
                    night,
                    max(2, round(size * 4)),
                )
                d.line(
                    [body(a, b), body(a + side * 2, b - 14 * sin(pi * j / 15))],
                    gold,
                    max(2, round(size * 3)),
                )
            star(d, *body(side * 47, -66), 5 * size, silk)
        for j in reversed(range(7)):
            r = (11 - j * 0.85) * size
            oval(d, *body(0, j * 7), r, r + 3, night)
            oval(d, *body(0, j * 7), r * 0.63, r * 0.55, red if j % 2 else gold)
        oval(d, *body(0, -5), size * 17, size * 18, silk)
        oval(d, *body(0, -17), size * 16, size * 14, night)
        for s in (-1, 1):
            oval(d, *body(8 * s, -19), size * 5, size * 6, jade)
            oval(d, *body(8 * s + 1, -21), size * 1.5, size * 1.5, silk)
