"""Shuttle • a depth-sorted three-dimensional braid with score-driven accents."""

from math import cos, pi, sin

import numpy as np
from PIL import Image, ImageDraw
from plates import mix, oval, star


class Loom:
    """Sweep elliptical sections around closed curves and shade the woven surface."""

    def __init__(self, card, stars):
        self.ink = card.ink
        self.paths = card.curves
        self.stars = stars
        night, violet, _, _, _, _ = self.ink
        y, x = np.ogrid[-180:180, -320:320]
        alpha = np.exp(-(x * x + 1.8 * y * y) / 31000)
        self.base = Image.fromarray(
            (np.array(night) + 0.56 * alpha[:, :, None] * (np.array(violet) - night)).astype(
                "uint8"
            )
        )
        self.a = np.arange(216) * (2 * pi / 216)
        self.palette = np.array([self.ink[j] for j in (2, 4, 5)])[:, None, :]

    def at(self, name, t, default):
        """Evaluate a parameter without stepping a simulation."""
        return self.paths[name](t) if name in self.paths else default

    def draw(self, t, low, mid, air, parts):
        """Use perspective and depth to pass bright threads through each other."""
        night, violet, coral, lemon, mint, _petal = self.ink
        im = self.base.copy()
        d = ImageDraw.Draw(im)
        foot, root = parts.get("bass", (0, 44))
        song, key = parts.get("lead", (0, 67))
        hit = parts.get("kit", (0, 60))[0]
        bell = parts.get("chord", (0, 60))[0]
        size = self.at("scale", t, 0.88) * (1 + 0.064 * low + 0.06 * foot)
        fold = self.at("fold", t, 0.5)
        spin = self.at("turn", t, t * 0.44)
        roll = self.at("tilt", t, 0.54) + 0.044 * mid
        twist = self.at("twist", t, 1)
        lobes = self.at("lobe", t, 4)
        for i, (u, v, w, q) in enumerate(self.stars):
            a = v * 2 * pi + 0.078 * t * (1 + w)
            r = 85 + u * 304
            x = 320 + r * cos(a)
            y = 180 + 0.71 * r * sin(a)
            shade = mix(violet, lemon, (0.1 + 0.58 * air) * q)
            if i % 13 == 0:
                star(d, x, y, 2 + 4 * w * bell, shade)
            else:
                oval(d, x, y, w, w, shade)
        # Two banks of fine strings part around the woven object.
        for side, c in ((1, mint), (-1, coral)):
            for j in range(18):
                v = (j - 8.5) / 8.5
                h = (38 + 22 * song + 19 * low) * v
                pts = []
                for step in range(52):
                    u = step / 51
                    phase = 5 * u + 2 * t + v * 1.14
                    pts.append(
                        (
                            320 + side * (318 - 230 * u),
                            180
                            + h
                            + v * (1 - u) ** 2 * 116
                            + (19 + 15 * air + 11 * foot) * sin(phase) * cos(u * 3 + v)
                            + 14 * sin(9 * u + v + side * t),
                        )
                    )
                d.line(pts, mix(night, c, 0.14 + 0.14 * cos(v * 2) + 0.12 * song), 1)
        for r in (162, 167):
            oval(d, 320, 180, r, r, None, mix(night, violet, 0.45 + 0.34 * hit), 1)
        for j in range(48):
            a = j * pi / 24 - 0.08 * t
            dot = 2.3 if j % 4 == 0 else 0.74
            oval(
                d,
                320 + 164 * cos(a),
                180 + 164 * sin(a),
                dot,
                dot,
                mix(violet, lemon, 0.65 if j % 4 == 0 else 0.15),
            )
        # Blending integer spatial frequencies keeps the seam closed while
        # morphing from three to eight lobes. The moving strands stay distinct.
        theta = self.a[None, :]
        phase = np.arange(3)[:, None] * 2 * pi / 3
        m = int(lobes)
        values = []
        for k in [m, m + 1]:
            a = k * theta + phase + t * 1.29 + 0.33 * twist
            values.append(np.exp(1j * a))
        wave = values[0] * (1 - (lobes - m)) + values[1] * (lobes - m)
        length = 18 + 43 * fold + 6 * low
        radius = 99 + length * wave.real
        bearing = theta + spin + 0.31 * twist * wave.imag
        zed = (43 + 20 * fold) * wave.imag + 24 * np.cos(theta * 2 + phase - 1.3 * t)
        x = radius * np.cos(bearing)
        y0 = radius * np.sin(bearing)
        y = y0 * cos(roll) - zed * sin(roll)
        z = y0 * sin(roll) + zed * cos(roll)
        # Roll each cross section about its tangent. Normals are defined in
        # space, so a nearly edge-on strand still has a thin visible edge.
        pos = np.stack([x, y, z], axis=2)

        def unit(a):
            return a / np.maximum(1e-6, np.linalg.norm(a, axis=2, keepdims=True))

        tangent = unit(np.roll(pos, -1, axis=1) - np.roll(pos, 1, axis=1))
        normal = unit(np.cross(tangent, [0, 0, 1]))
        bitangent = np.cross(tangent, normal)
        bank = (
            theta * 3
            + phase
            + twist
            + 0.63 * t
            + 0.05 * song * (key - 67)
            + 0.022 * foot * (root - 43)
        )
        width = 13 + 5 * mid + 3.5 * song + 3 * hit
        across = (np.cos(bank)[:, :, None] * normal + np.sin(bank)[:, :, None] * bitangent) * width
        # Copper rim, silk center, specular seam and dark selvage.
        offsets = np.array([-1, -0.89, -0.70, 0.32, 0.84, 1.0])
        surface = pos[:, :, None, :] + offsets[None, None, :, None] * across[:, :, None, :]
        screen = surface[:, :, :, :2] * (size * 660 / (720 - surface[:, :, :, 2:])) + [320, 180]
        screen[:, :, :, 0] = 320 + (screen[:, :, :, 0] - 320) * 1.27
        points = np.rint(screen).astype(int).reshape(-1, len(offsets), 2).tolist()
        light = 0.54 + 0.38 * np.cos(bank + 0.87) + 0.16 * z / 170
        glint = (0.5 + 0.5 * np.cos(4 * theta - 5 * t + phase)) ** 9 * (0.32 + 0.51 * air)
        tone = self.palette * light[:, :, None] + np.array(violet) * (1 - light[:, :, None]) * 0.46
        tone = tone + (255 - tone) * glint[:, :, None]
        shade = np.clip(tone * 0.56, 0, 255).astype(int).reshape(-1, 3).tolist()
        gleam = np.clip(tone + (255 - tone) * 0.58, 0, 255).astype(int).reshape(-1, 3).tolist()
        colors = np.clip(tone, 0, 255).astype(int).reshape(-1, 3).tolist()
        n = len(self.a)
        for i in np.argsort((z + np.roll(z, -1, axis=1)).ravel()).tolist():
            a = points[i]
            b = points[i + 1 if i % n != n - 1 else i - n + 1]
            for j, c in enumerate((gleam[i], shade[i], colors[i], shade[i], gleam[i])):
                d.polygon([a[j], b[j], b[j + 1], a[j + 1]], tuple(c))
            if i % 9 == 0:
                d.line([a[1], a[-2]], tuple(shade[i]), 1)
        for j in range(3):
            p = points[j * n + int((t * 0.17 + j * 0.28) % 1 * n)][2]
            star(d, *p, 4 + 8 * bell + 5 * hit, lemon)
        return im
