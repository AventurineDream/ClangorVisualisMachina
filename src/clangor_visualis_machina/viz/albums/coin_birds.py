"""Sedge • Open All Night. Folded cranes in a coin laundry."""

from math import cos, pi, sin

import numpy as np

from ..color import linear
from ..scene import Scene

INK, BATH, MINT, PINK, COIN, MILK = map(
    linear, ("#111632", "#274377", "#51d0ba", "#f65462", "#ffc34c", "#fff1ce")
)


def crane(x, y, r, a, lift, paper):
    """Return triangular paper facets in back-to-front order."""

    def p(u, v):
        return x + r * (u * cos(a) - v * sin(a)), y + r * (u * sin(a) + v * cos(a))

    tail = p(-0.48, 0)
    b = p(-0.03, 0.34)
    n = p(0.38, 0.04)
    h = p(0.73, -0.5)
    t = p(0.74, -0.34)
    f = p(0.02, -0.12)
    tip = p(-0.32, -0.45 - lift * 0.62)
    yield paper * 0.56, (tail, n, p(0.25, -0.24 - lift * 0.66))
    yield paper * 0.8, (p(-1, -0.29), tail, b)
    yield paper * 0.6, (b, h, n)
    yield paper, (n, h, t)
    yield COIN, (t, h, p(1, -0.25))
    yield paper, (tail, b, n)
    yield paper * 0.6, (tail, n, f)
    yield paper * 0.77, (b, n, f)
    yield paper, (tail, f, tip)
    yield paper * 0.77, (f, n, tip)
    yield paper * 0.49, (p(-0.37, 0.03), p(0.27, 0.095), p(-0.6, 0.35 + lift * 0.34))


def draw(surface, facets):
    """Restrict each tiny triangle to a tight view of the mosaic."""
    for color, pts in facets:
        xx, yy = zip(*pts, strict=True)
        j = slice(
            max(0, int((min(xx) + surface.half_w) / surface.dx)),
            max(0, int((max(xx) + surface.half_w) / surface.dx) + 1),
        )
        i = slice(
            max(0, int((min(yy) + 1) / surface.dy)), max(0, int((max(yy) + 1) / surface.dy) + 1)
        )
        x, y = surface.u[i, j], surface.v[i, j]
        (a, b), (c, d), (e, f) = pts
        u = (x - a) * (d - b) - (y - b) * (c - a)
        v = (x - c) * (f - d) - (y - d) * (e - c)
        w = (x - e) * (b - f) - (y - f) * (a - e)
        surface.rgb[i, j][((u >= 0) & (v >= 0) & (w >= 0)) | ((u <= 0) & (v <= 0) & (w <= 0))] = (
            color
        )


class Laundry(Scene):
    """Keep the machine fixed. Give the flock four ways out."""

    def resize(self, s):
        """Set the porthole, brass coin and striped enamel."""
        self.scale = k = min(1, s.half_w)
        self.mode = m = ("coin_soak", "coin_spin", "coin_tumble", "coin_fold").index(
            self.movement.scene
        )
        self.cx = dx = (-0.22, 0.0, 0.24, -0.32)[m] * max(0, s.half_w - 0.8)
        x = (s.u - dx) / k
        y = s.v / k
        rr = self.radius = np.hypot(x, y)
        self.angle = np.arctan2(y, x)
        self.wall = z = np.empty_like(s.rgb)
        z[:] = [BATH * 0.5, PINK * 0.26, MINT * 0.27, BATH * 0.39][m]
        z[abs(y) > 0.92] = INK
        for b, c in ((0.53, INK), (0.61, COIN), (0.69, PINK)):
            z[abs(y - b) < 0.027] = c
        side = -1 if m == 2 else 1
        xp = x * side - 1.21
        z[(abs(xp) < 0.195) & (abs(y + 0.45) < 0.32)] = INK
        z[(abs(xp) < 0.128) & (abs(y + 0.32) < 0.035)] = MINT
        z[np.hypot(xp, y + 0.595) < 0.1] = COIN
        z[(abs(xp) < 0.018) & (abs(y + 0.595) < 0.079)] = INK
        for r, c in (
            (0.915, INK),
            (0.861, MINT),
            (0.815, INK),
            (0.799, BATH),
            (0.749, INK),
            (0.667, BATH * 0.5),
        ):
            z[rr < r] = c
        z[(rr > 0.767) & (rr < 0.787) & (x * y > 0.16)] = MILK
        self.inside = rr < 0.665

    def render(self, s, frame):
        """Let each player's envelope open a different side of the paper."""
        t = frame.tau
        k = self.scale
        m = self.mode
        kit = kett = 0
        if score := frame.score:
            kit = score.level("Kit", frame.t, decay_s=0.33)
            kett = score.level("Kett", frame.t, decay_s=0.42)
        s.rgb[:] = self.wall
        phase = 0.21 * t + 0.06 * frame.levels.drive * frame.energy
        if m == 1:
            phase = 0.21 * t + 0.00037 * t * t - 0.0022 * max(0, t - 251) ** 2
        radius = self.radius
        theta = self.angle
        inside = self.inside
        if m == 0:
            h = s.v / k + 0.074 * np.sin(7 * s.u / k + t) + 0.23 * sin(t * 0.23)
            s.rgb[inside & (h > 0)] = BATH
            s.rgb[inside & (abs(h) < 0.023)] = MINT
        else:
            stripes = np.sin(3 * theta - 3 * phase + radius * 10)
            s.rgb[inside & (stripes > 0.2)] = BATH
            s.rgb[inside & (stripes > 0.88) & (radius > 0.4)] = MINT * 0.47

        def fly(x, y, r, a, i, c):
            flap = 0.5 + 0.36 * sin(1.9 * t + i) + 0.16 * (kit if i % 2 else kett)
            draw(s, crane(x * k + self.cx, y * k, r * k, a, flap, c))

        if m == 0:
            fly(
                0.064 * sin(0.42 * t),
                0.23 * sin(0.23 * t) - 0.11,
                0.49 + 0.024 * kit,
                0.12 * cos(0.42 * t),
                0,
                MILK,
            )
            for i in range(3):
                fly(
                    0.35 * (i - 1),
                    0.32 + 0.11 * sin(i + 0.55 * t),
                    0.116,
                    0.1,
                    i + 1,
                    [MINT, COIN, PINK][i],
                )
        elif m == 1:
            for i in range(7):
                a = phase + 2 * pi * i / 7
                r = 0.493 + 0.069 * sin(0.45 * t + i)
                fly(r * cos(a), r * sin(a), 0.193, a + pi / 2, i, (MILK, MINT, COIN)[i % 3])
            fly(0, 0, 0.21, -phase, 1, PINK)
        elif m == 2:
            for i in range(5):
                a = 0.56 * t + 2 * pi * i / 5
                fly(
                    0.35 * sin(2 * a),
                    0.42 * cos(a),
                    0.19 + 0.085 * sin(a),
                    0.64 * cos(a) + 0.35 * sin(t),
                    i,
                    (PINK, MILK, MINT, COIN, MILK)[i],
                )
        else:
            fold = min(1, max(0, (t - 156) / 16))
            escape = min(1, max(0, (t - 267) / 39))
            for i in (2, 1, 0, -1, -2):
                x = i * (0.05 + 0.19 * fold) * sin(0.23 * t)
                y = i * (0.21 - 0.12 * fold) + 0.085 * sin(t * 0.5 + i)
                if i == -2:
                    x += escape * (s.half_w - self.cx) / k
                    y -= escape * 0.29
                fly(
                    x,
                    y,
                    0.32 + 0.044 * cos(0.51 * t + i),
                    0.13 * sin(0.7 * t + i),
                    i,
                    (PINK, MINT, COIN, MILK, BATH)[i],
                )


def build_scene(movement):
    """Construct the coin laundry for CVM."""
    return Laundry(movement)
