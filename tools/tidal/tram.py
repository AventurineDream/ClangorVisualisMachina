"""Last Tram • a parallax city, a cable car and one very small passenger."""

from math import cos, pi, sin

import numpy as np
from PIL import Image, ImageDraw
from plates import mix, oval, star
from porch import Garden


def glow(img, x, y, r, color, strength):
    """Place a feathered pool of light, clipped by the viewport."""
    r = max(1, round(r))
    if x + r < 0 or x - r > 640 or y + r < 0 or y - r > 360:
        return
    u = np.arange(-r, r + 1) / r
    alpha = np.maximum(0, 1 - u[:, None] ** 2 - u**2) ** 3
    mask = Image.fromarray((alpha * (255 * min(strength, 1))).astype("uint8"))
    img.paste(color, (round(x) - r, round(y) - r, round(x) + r + 1, round(y) + r + 1), mask)


class Night:
    """The skyline and its reflection are painted once. Live lamps cross the rails."""

    def __init__(self, card, stars):
        self.ink = card.ink
        self.paths = card.curves
        self.drops = stars
        night, violet, red, ivory, blue, amber = self.ink
        self.rider = (night, violet, amber, ivory, blue, red)
        self.sky = Image.new("RGB", (640, 360), night)
        d = ImageDraw.Draw(self.sky)
        for y in range(236):
            c = mix(night, violet, min(1, y / 168))
            d.line((0, y, 640, y), mix(c, red, 0.82 * (y / 236) ** 3))
        for x, y, r, _ in stars:
            oval(d, x * 640, y * 160, r, r, mix(violet, ivory, r * 0.6))
        glow(self.sky, 477, 69, 104, amber, 0.39)
        glow(self.sky, 477, 69, 61, ivory, 0.34)
        oval(d, 477, 69, 36, 36, ivory)
        for j in range(6):
            y = 72 + j * 6
            d.line((431, y, 521, y), mix(amber, red, 0.12 * j), 1 + j // 3)
        for layer in range(3):
            hills = [
                (
                    x,
                    166
                    + layer * 16
                    + 13 * cos(x * 0.035 + layer)
                    + 9 * sin(x * 0.051)
                    + 13 * sin(x * 0.017 + layer),
                )
                for x in range(0, 646, 5)
            ]
            d.polygon([*hills, (645, 238), (0, 238)], mix(violet, night, 0.18 + 0.19 * layer))
        rng = np.random.default_rng(card.seed)
        self.city = Image.new("RGBA", (1536, 240))
        pen = ImageDraw.Draw(self.city)
        for layer in range(3):
            x = -5
            while x < 1536:
                width = int(rng.integers(18, 53))
                top = int(rng.integers(65 + 41 * layer, 177 + 22 * layer))
                if x % 4 == 0:
                    top -= 35
                color = mix(night, violet, 0.44 - 0.18 * layer)
                pen.rectangle((x, top, x + width, 240), color)
                pen.rectangle((x + 3, top - 6, x + width - 7, top), color)
                pen.rectangle((x + width - 8, top, x + width, 240), mix(night, color, 0.51))
                neon = blue if rng.random() < 0.55 else amber
                if rng.random() < 0.38:
                    pen.line((x + 6, top - 3, x + 6, top - 29), color, 2)
                    oval(pen, x + 6, top - 29, 1.45, 1.45, red)
                    pen.line((x + 1, top, x + width - 1, top), neon, 2)
                for row in range(top + 7, 236, 9):
                    for col in range(x + 4, x + width - 8, 7):
                        if rng.random() < 0.43:
                            pen.rectangle(
                                (col, row, col + 3, row + 4),
                                mix(color, neon, float(rng.uniform(0.22, 0.91))),
                            )
                x += width + int(rng.integers(1, 12))
        self.deck = Image.new("RGBA", (960, 360))
        pen = ImageDraw.Draw(self.deck)
        for x in range(0, 960, 192):
            pen.polygon([(x, 234), (x, 87), (x + 5, 68), (x + 10, 87), (x + 10, 234)], night)
            oval(pen, x + 5, 71, 2, 2, red)
            for j in range(0, 193, 8):
                y = 90 + 65 * (1 - ((j - 96) / 96) ** 2)
                pen.line((x + 5 + j, y, x + 5 + j, 187), mix(night, violet, 0.4), 1)
                oval(pen, x + 5 + j, y, 1.7, 1.7, ivory)
        pen.rectangle((0, 185, 960, 190), night)
        pen.line((0, 186, 960, 186), amber, 1)

    def at(self, key, t, default):
        """Read a local curve with a useful default for short cards."""
        return self.paths[key](t) if key in self.paths else default

    def draw(self, t, low, mid, air, parts):
        """Track the tram, pass behind lamps and meet Lantern at the glass."""
        night, violet, red, ivory, blue, amber = self.ink
        car = self.at("car", t, 320)
        z = self.at("zoom", t, 1.1)
        rail = self.at("height", t, 264)
        rain = self.at("rain", t, 0.6)
        lamp = self.at("lamp", t, 0.7)
        bass = parts.get("bass", (0, 60))[0]
        lead, key = parts.get("lead", (0, 60))
        spark = parts.get("kit", (0, 60))[0]
        chord = parts.get("chord", (0, 60))[0]
        img = self.sky.copy()
        d = ImageDraw.Draw(img)
        for u, v, r, w in self.drops[:25]:
            x = (u * 884 - t * 7) % 884 - 122
            y = v * 120 + 10
            d.line((x, y, x + 104 * r, y), mix(violet, night, 0.37 + w * 0.36), int(1 + 4 * r))
        img.paste(self.city, (-(int(t * 8) % 1536), 0), self.city)
        offset = int(t * 8) % 1536
        if offset > 896:
            img.paste(self.city, (1536 - offset, 0), self.city)
        img.paste(self.deck, (-(int(t * 23) % 192), 0), self.deck)
        water = np.asarray(img)[116:240][::-1]
        u = np.arange(120)
        jitter = (
            3 * np.sin(u * 0.37 + t * 2) + 5 * np.cos(2.71 * u + t * 4) + 1.9 * np.sin(t * 7 + u)
        )
        reflect = water[u[:, None], (np.arange(640) + jitter.astype(int)[:, None]) % 640]
        img.paste(
            Image.blend(Image.fromarray(reflect), Image.new("RGB", (640, 120), night), 0.45),
            (0, 240),
        )
        for u, v, r, w in self.drops[:92]:
            x = (u * 705 - t * 27) % 705 - 35
            y = 237 + v * 125
            d.line(
                (x, y, x + r * (5 + 27 * low), y),
                mix(night, blue if w < 0.5 else amber, 0.26 + 0.41 * r),
                1,
            )
        # A near viaduct and the rails slide past the distant suspension bridge.
        y = rail + 5 * z
        for j in range(-1, 6):
            x = j * 176 - (t * 118) % 176
            d.polygon(
                [
                    (x, y),
                    (x + 91, y),
                    (x + 58, y + 29),
                    (x + 52, 395),
                    (x + 33, 395),
                    (x + 30, y + 29),
                ],
                night,
            )
            d.line((x + 6, y, x + 33, y + 27, x + 40, 390), violet, 3)
        d.rectangle((0, y, 640, y + 18), night)
        for i in range(0, 700, 24):
            x = i - int(t * 118) % 24
            d.line((x, y + 9, x + 15, y + 9), mix(red, night, 0.36), 4)
        d.line((0, y - 2, 640, y - 2), mix(blue, ivory, 0.28), 3)
        d.line((0, y + 3, 640, y + 3), violet, 2)
        wire = rail - 157 * z
        for j in range(-1, 5):
            x = j * 267 - int(t * 118) % 267
            d.line((x, wire - 30, x, y), night, 6)
            d.line((x, wire - 20, x + 43, wire, x - 22, wire), night, 3)
            d.line((x + 2, wire + 4, x + 2, y), violet, 1)
        d.line((0, wire, 640, wire), night, 2)
        d.line((0, wire - 7, 640, wire - 25), night, 2)
        cy = rail + z * (0.45 * sin(t * 21) + 0.56 * sin(t * 9)) + 0.82 * bass
        self.carriage(img, d, t, car, cy, z, wire, lamp, low, mid, spark, chord)
        # Airborne flight is relative to the tram even through the push-in.
        fx = car + z * self.at("fly_x", t, 89)
        fy = cy + z * self.at("fly_y", t, -65)
        flap = self.at("flutter", t, 0.5)
        fy += flap * z * (sin(6 * t) * 3 + lead * (60 - key) * 0.53)
        size = z * (0.25 + 0.034 * cos(2.24 * t) * flap + 0.026 * lead)
        glow(img, fx, fy, 30 * z, amber, 0.36)
        Garden.hinges(
            self.rider,
            d,
            t,
            lead + 0.24 * mid,
            fx,
            fy,
            size,
            flap * 0.19 * sin(4 * t),
            flap,
            t * 14,
        )
        # A blink at the stop, two cheeks and a small smile.
        if z > 1.88:
            strength = min(1, (z - 1.88) / 0.5)
            for side in (-1, 1):
                eye = fx + size * 8 * side
                if 15.27 < t < 15.41:
                    oval(d, eye, fy - size * 19, 6 * size, 7 * size, night)
                    d.line(
                        (eye - size * 3, fy - size * 19, eye + size * 3, fy - size * 19), blue, 2
                    )
                oval(
                    d,
                    fx + size * side * 11,
                    fy - size * 11,
                    2 * size * strength,
                    1.75 * size * strength,
                    red,
                )
            d.line(
                [
                    (fx - size * 4, fy - size * 11),
                    (fx, fy - size * 9),
                    (fx + size * 4, fy - size * 11),
                ],
                ivory,
                1,
            )
        # Rain beyond the car turns to distinct beads on the near glass.
        for j, (u, v, r, w) in enumerate(self.drops):
            x = (u * 714 - (55 + 94 * r) * t) % 714 - 28
            y = (v * 423 + (160 + 226 * w) * t) % 423 - 44
            if w < rain:
                d.line(
                    (x, y, x - 3 - 5 * r, y + 6 + r * 13),
                    mix(night, blue, 0.24 + 0.21 * r + 0.15 * air),
                    1,
                )
            if z > 1.6 and j < 60 and abs(u * 640 - fx) > size * 53:
                x = u * 640
                y = (v * 390 + 9 * t * (1.2 + sin(19 * u))) % 390 - 14
                rad = (z - 1.6) * (0.85 + r * 1.42)
                oval(d, x, y, rad, rad * 1.3, mix(night, violet, 0.49))
                oval(d, x - 0.3 * rad, y - 0.4 * rad, 0.37 * rad, 0.37 * rad, ivory)
        for i in range(2):
            x = 758 - ((t * 199 + 131 + i * 452) % 904)
            if z < 2.15:
                self.streetlamp(img, d, x, rail + 5 * z + 245 * max(0, z - 1.3), air, lamp)
        return img

    def streetlamp(self, img, d, x, y, air, lamp):
        """A foreground lamp with a deep green enamel shade."""
        night, violet, _red, ivory, blue, amber = self.ink
        d.line((x, y + 127, x, y - 137), night, 11)
        d.line((x - 3, y + 112, x - 3, y - 134), mix(blue, night, 0.65), 2)
        d.line((x, y - 94, x - 29, y - 125), night, 5)
        d.line((x, y - 126, x - 41, y - 126), night, 7)
        glow(img, x - 40, y - 106, 65, amber, 0.29 + 0.35 * lamp)
        oval(d, x - 40, y - 110, 13, 15, ivory)
        d.polygon(
            [(x - 62, y - 112), (x - 47, y - 126), (x - 33, y - 126), (x - 18, y - 112)], night
        )
        d.line((x - 61, y - 112, x - 19, y - 112), amber, 3)
        oval(d, x, y - 138, 7, 7, night, violet, 2)
        star(d, x - 40, y - 101, 5 + air * 5, ivory)

    def carriage(self, img, d, t, x, y, z, wire, lamp, low, mid, spark, chord):
        """A riveted electric streetcar with working wheels, pantograph and lamps."""
        night, violet, red, ivory, blue, amber = self.ink
        wine = mix(red, night, 0.54)
        teal = mix(blue, night, 0.68)
        brass = mix(amber, red, 0.32)

        def pos(a, b):
            return x + z * a, y + z * b

        def box(a, b, c, e, color, r=0):
            d.rounded_rectangle((*pos(a, b), *pos(c, e)), r * z, color)

        def poly(pts, color):
            d.polygon([pos(*p) for p in pts], color)

        def stroke(pts, color, w=1):
            d.line([pos(*p) for p in pts], color, max(1, round(w * z)), joint="curve")

        def dot(a, b, r, c):
            oval(d, *pos(a, b), r * z, r * z, c)

        # The pickup shoe follows the wire while the suspension moves.
        top = (wire - y) / z
        for shift in (-5, 5):
            stroke([(shift - 5, -112), (shift - 42, -132), (shift - 12, top)], night, 3)
            stroke([(shift - 32, -111), (shift - 4, -132), (shift - 27, top)], night, 2)
        stroke([(-41, top), (-2, top)], night, 4)
        if spark > 0.22:
            star(d, *pos(-12, top), 12 * spark, blue)
        box(-116, -26, 124, -3, night, 4)
        for a in (-93, -65, 59, 87):
            dot(a, -9, 13, night)
            dot(a, -9, 10, violet)
            dot(a, -9, 7, night)
            for j in range(4):
                theta = pi * j / 2 + t * 11
                stroke([(a, -9), (a + 8 * cos(theta), -9 + 8 * sin(theta))], violet, 2)
            dot(a, -9, 3, amber)
        box(-142, -112, 140, -13, night, 12)
        box(-138, -110, 138, -19, wine, 11)
        box(-139, -100, 137, -47, ivory, 5)
        box(-138, -59, 137, -20, red, 5)
        box(-136, -30, 134, -22, wine, 2)
        box(-141, -106, 140, -95, night, 3)
        box(-145, -110, 143, -102, teal, 4)
        box(-140, -111, 140, -109, blue, 2)
        box(-93, -118, -35, -111, night, 3)
        box(17, -116, 62, -111, night, 3)
        for j in range(10):
            a = -127 + j * 23
            if j in (0, 1, 9):
                box(a - 2, -96, a + 20, -21, night, 1)
                box(a, -94, a + 18, -24, wine)
                box(a + 1, -49, a + 17, -26, red)
            box(a, -93, a + 18, -55, night, 2)
            pane = mix(brass, ivory, min(1, 0.24 + 0.35 * mid + 0.18 * cos(j * 1.8) + 0.25 * chord))
            box(a + 2, -91, a + 16, -58, pane, 2)
            box(a + 2, -91, a + 16, -87, amber)
            stroke([(a + 1, -82), (a + 17, -82)], wine, 2)
            if j in (2, 3, 5, 7, 8):
                k = a + 8 + 1.3 * sin(3 * t + j)
                bob = 1.35 * sin(3 * t + 2 * j) - low * 1.8
                dot(k, -71 + bob, 5, teal)
                poly([(a + 1, -56), (k - 5, -65 + bob), (k + 3, -67 + bob), (a + 17, -56)], teal)
                if j in (3, 7):
                    stroke([(k - 6, -74 + bob), (k + 7, -74 + bob)], night, 2)
                    box(k - 4, -78 + bob, k + 3, -74 + bob, night, 1)
            stroke([(a + 4, -81), (a + 3, -73)], ivory)
        stroke([(-80, -51), (77, -51)], amber, 2)
        stroke([(-80, -33), (77, -33)], ivory, 1.5)
        for a in range(-76, 77, 11):
            dot(a, -27, 1, brass)
        dot(0, -42, 11, wine)
        dot(0, -42, 8, amber)
        star(d, *pos(0, -42), 8 * z, night)
        # Rounded cream cab and dark curved windshield.
        box(101, -99, 140, -17, wine, 8)
        box(103, -96, 138, -51, ivory, 5)
        box(105, -92, 137, -55, night, 5)
        box(108, -88, 134, -59, teal, 4)
        poly([(109, -87), (126, -87), (114, -60), (109, -60)], mix(blue, teal, 0.3))
        stroke([(120, -89), (120, -57)], night, 2)
        stroke([(123, -60), (123 + 9 * sin(t * 3), -78)], night, 2)
        box(102, -54, 140, -26, red, 5)
        stroke([(103, -34), (120, -30), (140, -34)], ivory, 2)
        box(100, -23, 144, -16, night, 3)
        box(103, -20, 142, -18, teal)
        dot(126, -44, 10, night)
        dot(126, -44, 7, amber)
        dot(126, -44, 5, ivory)
        glow(img, *pos(126, -44), 34 * z, amber, 0.36 * lamp + 0.21 * low)
        star(d, *pos(126, -44), z * (6 + 5 * low), ivory)
        dot(-135, -40, 4, red)
        glow(img, *pos(-135, -40), 16 * z, red, 0.6)
        box(108, -106, 135, -91, night, 3)
        # Route number 7, hand drawn for the half-cell view.
        stroke([(117, -102), (127, -102), (120, -94)], ivory, 2)
        for j in range(7):
            dot(-74 + j * 23, -99, 1.55, ivory)
