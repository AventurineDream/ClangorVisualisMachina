"""Wrong Foot stages Thumbprint Relay as a cut-paper jackrabbit routine.

Flat ink plates are supersampled together so that the black seams survive a
small terminal. Joint positions are pure functions of the clocks, even on seek.
"""

from math import cos, sin, tau

import numpy as np
from PIL import Image, ImageDraw

from ..scene import Scene

INK, BG, PURPLE, RED, MINT, GOLD, CREAM, SHADOW, ROSE, TEAL = range(10)
_COLORS = (
    "100923",
    "201330",
    "55417c",
    "fa6450",
    "51dcc4",
    "ffbe38",
    "fff1d1",
    "362453",
    "b53754",
    "268490",
)
_LINEAR = ((np.arange(256, dtype=np.float32) / 255 + 0.055) / 1.055) ** 2.4


class _Paper:
    """Lay out local polygons in a 200 by 120 proscenium, mirrored about the feet."""

    def __init__(self, s):
        self.size = s.w, s.h
        self.base = Image.new("P", (s.w * 2, s.h * 2), BG)
        self.base.putpalette(bytes.fromhex("".join(_COLORS)))
        self.sx = s.w / 100
        self.sy = s.h / 60
        self.pose(0, 0)
        self.draw = ImageDraw.Draw(self.base)

    def pose(self, x, y, k=1, flip=1):
        self.x, self.y = x, y
        self.k, self.f = k, flip

    def pt(self, x, y):
        return ((self.x + self.k * self.f * x) * self.sx, (self.y + self.k * y) * self.sy)

    def poly(self, c, *pts):
        self.draw.polygon([self.pt(*p) for p in pts], c)

    def line(self, c, w, *pts):
        self.draw.line(
            [self.pt(*p) for p in pts], c, max(1, round(w * self.k * self.sy)), joint="curve"
        )

    def oval(self, c, x, y, r, h=None):
        a, b = self.pt(x, y)
        u, v = r * self.sx * self.k, (h or r) * self.sy * self.k
        self.draw.ellipse((a - u, b - v, a + u, b + v), c)

    def start(self):
        self.image = self.base.copy()
        self.draw = ImageDraw.Draw(self.image)
        self.pose(0, 0)


def _mitt(p, x, y):
    p.oval(INK, x, y, 12, 10)
    p.oval(MINT, x, y, 10, 8)
    p.oval(TEAL, x - 5, y + 4, 5, 4)
    p.oval(CREAM, x + 3, y - 4, 4, 1.5)
    p.oval(INK, x - 7, y - 6, 5)
    p.oval(MINT, x - 7, y - 6, 3.6)


def _hare(p, hand, ear, bob, trail, skid=0, look=0):
    """Hang a checked scarf and a pair of separately hinged ears off the head."""
    x, y = hand
    p.oval(CREAM, -23, 24, 7)
    for i in [-1, 1]:
        a = 12 * i + skid
        p.line(INK, 12, (0, 24), (a, 38))
        p.oval(INK, a + 4, 39, 14, 6)
        p.oval(GOLD if i > 0 else ROSE, a + 4, 38, 12, 4)
    p.poly(INK, (-25, 32), (-10, 5), (11, 3), (17, 31), (5, 36))
    p.poly(RED, (-22, 30), (-8, 7), (9, 6), (14, 30), (4, 33))
    p.oval(CREAM, 5, 22, 7, 10)
    for i in range(7):
        a = -10 - i * 6
        b = 9 + trail * i / 7 + 3 * sin(i * 0.9 + ear * 0.1)
        p.line(INK, 10, (a, b), (a - 7, b))
        for j in range(2):
            p.line(GOLD if (i + j) % 2 else INK, 4, (a, b - 2 + j * 4), (a - 6, b - 2 + j * 4))
    p.line(GOLD, 6, (-12, 10), (10, 10))
    for i in range(2):
        a = -11 + i * 12
        b = -41 + i * 19 - ear * (1 + i * 0.6)
        h = -43 - i * 12 + bob + abs(ear) * 0.44
        for c, w in [(INK, 16), (ROSE if not i else RED, 12), (GOLD if not i else CREAM, 5)]:
            p.line(c, w, (a, -14 + bob), (b, h))
            p.oval(c, b, h, w * 0.5)
    p.oval(INK, 0, -6 + bob, 22, 20)
    p.oval(RED, 0, -6 + bob, 20, 18)
    p.oval(INK, 9, -10 + bob, 10, 12)
    p.oval(CREAM, 9, -10 + bob, 8, 10)
    p.oval(INK, 12, -10 + bob + look, 4, 6)
    p.oval(CREAM, 13, -13 + bob + look, 1.5)
    p.oval(CREAM, 15, 2 + bob, 13, 8)
    p.oval(INK, 26, -2 + bob, 4, 3)
    p.line(INK, 2, (17, 4 + bob), (20, 6 + bob), (23, 4 + bob))
    p.oval(ROSE, -7, -3 + bob, 5, 3)
    p.line(INK, 11, (-9, 17), (x, y))
    p.line(RED, 7, (-9, 17), (x, y))
    p.oval(INK, -10, 18, 5)
    p.oval(GOLD, -10, 18, 3)
    _mitt(p, x, y)


def _ease(t):
    t = min(1, max(0, t))
    return t * t * (3 - 2 * t)


def _ratchet(bar):
    t = bar % 1
    return (
        0.32 * sum(_ease((t - a) * 9) for a in (0.09, 0.465, 0.75))
        - _ease((t - 0.84) * 6.25) * 0.96
    )


def _set(p, i):
    """Print the backcloth once, leaving a dark gap around each contact point."""
    for j in range(24):
        p.oval(SHADOW, (j * 43) % 200, (j * 17) % 110, 1.2)
    if i == 0:
        for r, c in [(62, SHADOW), (53, BG), (49, PURPLE), (47, BG)]:
            p.oval(c, 54, 63, r)
        for y in (45, 53, 91, 99):
            p.line(PURPLE, 2, (150, y), (200, y))
        p.line(SHADOW, 28, (195, 0), (195, 120))
        p.line(PURPLE, 5, (182, 0), (182, 120))
    if i == 1:
        for j in range(11):
            p.poly(SHADOW, (17 * j - 10, 95), (17 * j + 12, 45 - 24 * sin(j)), (17 * j + 12, 95))
        p.line(PURPLE, 5, (0, 97), (200, 97))
    if i == 2:
        for x in [25, 175]:
            p.line(SHADOW, 17, (x, 0), (x, 120))
            p.line(PURPLE, 2, (x, 0), (x, 120))
            for y in range(8, 120, 20):
                p.oval(BG, x, y, 4)
        for r, c in [(70, SHADOW), (66, BG)]:
            p.oval(c, 100, 89, r)
    if i == 3:
        for x in (4, 196):
            p.oval(SHADOW, x, 62, 79, 77)
            p.oval(BG, x, 62, 73, 72)
        for y in (31, 62, 93):
            p.line(PURPLE, 1, (0, y), (200, y))
        p.line(GOLD, 1, (100, 0), (100, 30))
        for r, c in [(10, INK), (8, GOLD), (5, ROSE)]:
            p.oval(c, 100, 28, r)
    if i != 2:
        p.line(SHADOW, 10, (0, 112), (200, 112))
        p.line(PURPLE, 2, (0, 107), (200, 107))


def _switch(p, b, bar, e, joints):
    withdraw = _ease(bar - 88) - _ease(bar - 103)
    latch = _ease((bar - 178.65) * 3)
    x = 150 + e * (11 * withdraw + 4 * sin(b * tau / 16)) + 7 * latch
    p.line(INK, 27, (x, 73), (187, 73))
    pts = [(x + 5 + (181 - x) * i / 8, 73 + 9 * (-1) ** i) for i in range(9)]
    p.line(GOLD, 3, *pts)
    p.line(INK, 19, (x, 57), (x, 89))
    p.line(ROSE, 14, (x, 58), (x, 88))
    p.line(RED, 8, (x - 4, 58), (x - 4, 88))
    p.line(CREAM, 2, (x - 6, 59), (x - 6, 68))
    reach = _ratchet(b / 4)
    fist = 50 + e * (10 - 32 * reach)
    fist += (x - 82 - fist) * latch
    p.pose(64, 63)
    _hare(p, (fist, 10), *joints)


def _brake(p, b, bar, e, joints):
    stop = _ease(bar - 143) - _ease(bar - 151)
    skid = (1 - stop) * (0.5 + 0.5 * cos(tau * (b - 3) / 4)) + stop
    for j in range(8):
        x = 200 - (j * 25 + b * 9) % 200
        p.line(PURPLE, 3, (x, 112), (x + 10, 112))
        p.line(SHADOW, 1, (x, 12 + j * 4), (x + 16, 12 + j * 4))
    angle = -0.08 + 1.02 * e * (1 - (0.5 + 0.5 * cos(tau * (b - 3) / 4)) ** 2)
    u, v = cos(angle), sin(angle)
    p.line(INK, 17, (180, 57), (180, 105))
    p.line(GOLD, 10, (180, 57), (180, 105))
    p.line(INK, 15, (180, 57), (180 - 65 * u, 57 - 65 * v))
    for j in range(6):
        p.line(
            RED if j % 2 else CREAM,
            10,
            (180 - 11 * j * u, 57 - 11 * j * v),
            (180 - 11 * (j + 1) * u, 57 - 11 * (j + 1) * v),
        )
    p.oval(INK, 180, 57, 10)
    p.oval(MINT, 180, 57, 6)
    p.pose(68 + e * 10 * skid, 63)
    ear, bob, trail = joints
    _hare(
        p, (27, 12), ear - 14 * e * (1 - stop) * sin(tau * (b - 3) / 4), bob, trail, 23 * e * skid
    )


def _pond(p, b, bar, e, joints):
    end = _ease((bar - 192) / 2)
    phase = b / 6 % 1
    d = -cos(phase * tau) * e * (1 - end)
    p.pose(85, 65 + 7 * d, 0.83)
    _hare(p, (34, 17), *joints, look=-2)
    p.pose(0, 0)
    for j in range(3):
        y = (109 - ((b / 6 + j / 3) * 119) % 119) * (1 - end) + (59 - j * 18) * end
        x = 133 + 7 * sin(y * 0.09 + j) * (1 - end) - 13 * end
        r = 10 - j * 2
        p.oval(MINT, x, y, r)
        p.oval(SHADOW, x, y, r - 1.6)
        p.oval(CREAM, x - r * 0.32, y - r * 0.42, 2)
    for j in range(4):
        x = (22, 60, 139, 188)[j]
        y = 98 + j % 2 * 12 + 3 * d
        p.oval(TEAL, x, y, 29, 8)
        p.oval(MINT, x, y - 2, 25, 5)
        p.poly(BG, (x, y), (x + 20, y + 6), (x + 10, y + 8))
        if j % 2 == 0:
            for a in (-1, 1, 0):
                p.poly(
                    RED if a else CREAM,
                    (x, y),
                    (x + 10 * a - 5, y - 10),
                    (x + 14 * a, y - 18 + 6 * abs(a)),
                    (x + 10 * a + 5, y - 10),
                )


def _relay(p, b, bar, e, joints):
    recall = _ease(bar - 200) - _ease(bar - 215)
    end = _ease((bar - 230.4) * 2)
    for j in (1, -1):
        p.pose(100 - j * 49, 68, 0.86, j)
        push = (0.5 + 0.5 * cos(tau * b / (2 if j == 1 else 2.5))) ** 2
        push += (1 - _ratchet(b / 4) - push) * recall
        reach = 33 + e * (10 * push - 3)
        _hare(p, (reach + (47 - reach) * end, 12), *joints)


class _Relay(Scene):
    def resize(self, surface):
        self.paper = _Paper(surface)
        _set(self.paper, self.movement.index)

    def render(self, surface, frame):
        i = self.movement.index
        p = self.paper
        p.start()
        rate = (144, 160, 120, 180)[i] / 60
        meter = 3 if i == 2 else 4
        bar = frame.t * rate / meter
        b = frame.tau * rate

        def part(name):
            if not frame.score:
                return 0.0
            if i in (0, 3):
                # A dense roll made the bright scarf and ear jump between cells.
                # Give the paper hinges a finite rise even when seeking into a roll.
                notes = frame.score.recent(name, frame.t, 2.0)
                age = frame.t - notes["onset"]
                weight = np.exp(-age / 0.32) - 0.78 * np.exp(-age / 0.10)
                return 0.56 * np.tanh(np.sum(notes["vel"] * weight))
            return frame.score.level(name, frame.t, decay_s=0.19)

        joints = (
            8 * part("Lumi Vale") + 2 * frame.levels.slow_centroid,
            3 * part("drums"),
            -11 * part("Nico Rill"),
        )
        (_switch, _brake, _pond, _relay)[i](p, b, bar, frame.energy, joints)
        rgb = np.asarray(p.image.convert("RGB").resize(p.size, Image.Resampling.BOX))
        surface.rgb[:] = _LINEAR[rgb]


def build_scene(movement):
    """Build the four-act puppet theatre for a Kite Socket movement."""
    return _Relay(movement)
