"""The Carbon Parade's folded heron, drawn in hundredths of its standing height."""

from math import pi, sin

import numpy as np
from PIL import Image, ImageDraw


def heron(d, point, track, t, gesture, colors, ghost=False):
    """Fold the long leg back at the hock while keeping the planted foot level."""
    ink, _shadow, primary, secondary, accent, paper = colors

    def poly(c, *pts):
        d.polygon([point(a, b) for a, b in pts], fill=secondary if ghost else c)

    def wire(c, *pts):
        d.line(
            [point(a, b) for a, b in pts],
            fill=secondary if ghost else c,
            width=max(1, abs(point(0, 3)[1] - point(0, 0)[1])),
        )

    bpm = (128, 152, 96, 112, 144, 136)[track - 1]
    phase = t * bpm * pi / 120
    step = sin(phase)
    bob = abs(step) * (7 if track == 2 else 2) + gesture * 2
    for side, c in ((-1, accent), (1, paper)):
        reach = side * step * (31 if track == 2 else 18)
        rise = max(0, side * sin(phase + pi / 2)) ** 2 * 11
        if track == 5:
            reach = side * 11
            rise = (1 + sin(phase * 2)) * 4 if side > 0 else 0
        if track == 3:
            reach *= 0.36
        foot = reach - 7
        sole = 47 - rise
        wire(
            c,
            (-5, 5 - bob),
            (foot * 0.42 - 12, 25 - rise * 0.6),
            (foot, sole),
            (foot + 11, sole + 1),
        )

    def fold(c, *pts):
        poly(c, *[(a, b - bob) for a, b in pts])

    fold(paper, (-46, -8), (-16, -12), (13, -6), (11, 5), (-4, 11), (-21, 6))
    fold(primary, (-46, -8), (-22, -6), (-30, 3))
    flip = -1 if track == 4 else 1
    head = 9 + flip * (10 + gesture * 5)
    h = -38 + sin(phase) * 3
    fold(paper, (2, 4), (14, -19), (head - 5 * flip, h), (head + 3 * flip, h), (23, -18), (11, 5))
    fold(accent, (14, -19), (23, -18), (11, 5))

    def face(c, *p):
        fold(c, *[(head + flip * x, h + y) for x, y in p])

    face(paper, (-17, 1), (-2, -6), (7, -4), (10, 4), (-4, 5), (-7, 1))
    face(primary, (7, -3), (34, 1), (8, 4))
    face(ink, (-1, -2), (3, -2), (3, 2), (-1, 2))
    lift = (11, 20, 4, 8, 13, 30)[track - 1] + gesture * 8
    tip = -44 if track == 3 else -34 + sin(phase) * 4
    fold(accent, (9, -6), (-9, -lift * 0.82), (tip, -lift), (-19, 3), (-4, 7))
    fold(paper, (9, -6), (tip, -lift), (-14, -2))
    fold(primary, (-14, -2), (tip, -lift), (-21, 2))


def draw(rgb, track, x, y, size, t, gesture, colors, ghost=False):
    """Rasterize just the figure's bounding box at the current mosaic resolution."""
    h, w = rgb.shape[:2]
    sx, sy = w * size / 172, h * size / 100
    left, top = int(x * w - 62 * sx), int(y * h - 58 * sy)
    right, bottom = int(x * w + 66 * sx) + 2, int(y * h + 52 * sy) + 2
    left, top, right, bottom = max(0, left), max(0, top), min(w, right), min(h, bottom)
    if left >= right or top >= bottom:
        return
    image = Image.new("RGBA", (right - left, bottom - top))

    def point(a, b):
        return round(x * w + a * sx) - left, round(y * h + b * sy) - top

    heron(ImageDraw.Draw(image), point, track, t, gesture, colors, ghost)
    layer = np.asarray(image)
    np.copyto(rgb[top:bottom, left:right], layer[:, :, :3], where=layer[:, :, 3:4] != 0)
