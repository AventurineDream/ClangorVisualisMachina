"""Salt Lens · Orra. Lacquer fish studies for a three-part performance."""

from functools import lru_cache
from math import cos, exp, pi, sin, tau

import numpy as np
from PIL import Image, ImageDraw

from ..scene import Scene


def _mix(a, b, v):
    return tuple(int(x + (y - x) * v) for x, y in zip(a, b, strict=False))


def _step(a, b, x):
    v = min(1, max(0, (x - a) / (b - a)))
    return v * v * (3 - 2 * v)


ink = (5, 12, 29)
gold = (255, 193, 96)
ivory = (255, 245, 194)
coral = (255, 79, 55)
jade = (65, 232, 208)
blue = (15, 94, 120)
plum = (73, 23, 57)
pink = (247, 128, 182)
palettes = [
    (ink, ink, ink),
    ((1, 7, 25), (4, 75, 92), (93, 223, 191)),
    ((45, 10, 42), (178, 42, 46), (255, 154, 75)),
    ((4, 5, 23), (63, 32, 97), (193, 80, 136)),
]


@lru_cache(None)
def _water(i):
    rng = np.random.default_rng(896 + i)
    y, x = np.mgrid[:540, :960]
    a, b, c = map(np.array, palettes[i])
    if i == 1:
        v = np.exp(-((x - 460) ** 2 / 280000 + (y - 40) ** 2 / 94000))
        slope = (x - 340) / (550 + y)
        for _k in range(50):
            v += 0.06 * np.exp(
                -y / 240 - ((slope - rng.normal(0, 0.44)) / rng.uniform(0.005, 0.06)) ** 2
            )
    else:
        v = 1.45 * np.exp(-((x - 480) ** 2 / 150000 + (y - 270) ** 2 / 66000))
    v = v[:, :, None]
    rgb = a + (b - a) * np.minimum(1, v) + (c - b) * np.maximum(v - 1, 0)
    rgb += rng.normal(0, 3, v.shape)
    img = Image.fromarray(rgb.clip(0, 255).astype("uint8"))
    d = ImageDraw.Draw(img)
    for _ in range(2200):
        x, y = rng.uniform(0, 960), rng.uniform(0, 540)
        d.point((x, y), _mix(tuple(a), tuple(c), rng.uniform(0.08, 0.62)))
    return img


def _swimmer(d, x, y, s, r, p, wing, drive, scheme, small=False):
    """Joint coordinates in body lengths from the nose. The tail lags the head."""
    dark, light, accent = scheme
    cosine, sine = cos(r), sin(r)

    def pt(q, z=0):
        w = sin(p - 6 * q)
        z += w * q * q * (0.095 + 0.048 * drive)
        q -= 0.035 * w * q
        return x - s * (cosine * q + sine * z), y + abs(s) * (cosine * z - sine * q)

    def width(q):
        return 0.235 * (max(0, sin(pi * q)) ** 0.63) * (1.08 - q) + 0.019 * q

    def dot(a, rad, c):
        px, py = a
        radius = abs(s) * rad
        d.ellipse((px - radius, py - radius, px + radius, py + radius), c)

    # Split tail and the two trailing sensory threads.
    for side in (-1, 1):
        a = pt(0.91)
        for j in range(11):
            v = j / 10
            b = pt(
                1.13 + 0.48 * v + 0.13 * sin(pi * v),
                side * (0.02 + 0.30 * v**2 + 0.055 * sin(p + v * 3)),
            )
            d.polygon([pt(0.84), a, b], _mix(dark, light, 0.16 + 0.55 * v))
            d.line([pt(0.84), b], accent if j == 10 else dark)
            a = b
        for k in range(1 if small else 4):
            pts = [
                pt(1.27 + q, side * (0.16 + 0.031 * k + 0.1 * sin(q * 6 + p + k * 0.3)))
                for q in [j * (0.70 + k * 0.10) / 23 for j in range(24)]
            ]
            d.line(pts, [light, dark, accent, dark][k])
            dot(pts[-1], 0.007, accent)
    # A comb of dorsal rays.
    prev = None
    for j in range(31):
        q = 0.22 + 0.018 * j
        v = sin(pi * j / 31)
        a = pt(q, -0.68 * width(q))
        b = pt(q + 0.27 * v, -width(q) - (0.13 + 0.045 * sin(p + j / 7)) * v)
        if j:
            d.polygon([a, prev, b], _mix(dark, accent, 0.43))
        d.line([a, b], light if j % 4 == 0 else dark)
        prev = b
    line = [j / 65 for j in range(66)]
    body = [pt(q, -width(q)) for q in line] + [pt(q, width(q)) for q in reversed(line)]
    d.polygon(body, dark, light)
    for j in range(9):
        z = -0.88 + 0.21 * j
        d.line(
            [pt(q, z * width(q)) for q in line],
            _mix(dark, light, 0.24 + 0.19 * cos(j)),
            max(1, int(0.012 * abs(s))),
        )
    belly = [pt(q, 0.51 * width(q)) for q in line] + [pt(q, width(q)) for q in reversed(line)]
    d.polygon(belly, light)
    for j in range(0, 7, 2 if small else 1):
        for k in range(0, 23, 2 if small else 1):
            q = 0.24 + 0.031 * k + 0.015 * (j % 2)
            z = (-0.78 + j * 0.245) * width(q)
            d.line(
                [pt(q, z - 0.12 * width(q)), pt(q + 0.019, z), pt(q, z + 0.12 * width(q))],
                light if (k + 2 * j) % 6 == 0 else accent,
            )
    for off in (0.015, 0.035, 0.079):
        d.line(
            [
                pt(0.105 + off + 0.10 * sin(pi * v), (0.31 * v - 0.143))
                for v in [j / 16 for j in range(17)]
            ],
            light,
            1,
        )
    # Feathered pectoral sail, unfolding in triplets.
    last = None
    for j in range(33):
        v = j / 32
        h = 0.13 + (0.38 + 0.13 * drive) * wing
        b = pt(0.55 + 0.51 * v, 0.13 + 0.055 * sin(7 * v + p) + h * sin(pi * v) ** 0.72 - 0.14 * v)
        a = pt(0.25 + 0.18 * v, 0.032 + 0.081 * v)
        if j:
            d.polygon([a, last, b], _mix(dark, accent, 0.32 + 0.46 * v))
        d.line([a, b], light if j % 4 == 0 else dark)
        if j:
            d.line([last, b], accent, 2)
        if j % 3 == 0:
            dot(b, 0.008, light)
        last = b
    eye = pt(0.104, -0.031)
    for radius, color in [(0.045, ink), (0.036, light), (0.022, ink)]:
        dot(eye, radius, color)
    dot(pt(0.096, -0.04), 0.007, ivory)
    d.line([pt(0.002), pt(0.049, 0.026), pt(0.068, 0.021)], ink, 2)


embers = np.random.default_rng(3634).random((275, 4)).tolist()
sunset = (plum, ivory, coral)
cobalt = (ink, jade, blue)
amber = ((96, 22, 43), ivory, gold)


def _rings(d, x, y, r, n, t, light, shade):
    for j in range(n):
        radius_px = r + j * (3 + 0.55 * j)
        d.arc(
            (x - radius_px, y - radius_px, x + radius_px, y + radius_px),
            t * (j % 3 - 1) * 14 + j**2 * 15,
            t * (j % 3 - 1) * 14 + j**2 * 15 + 280,
            _mix(light, shade, j / n),
            1,
        )
    for j in range(60):
        a = tau * j / 60 + t * 0.07
        q = r + 4 + 6 * (j % 5 == 0)
        d.line([(x + cos(a) * k, y + sin(a) * k) for k in (r - 3, q)], light)


def frame(i, t, u, beat, low, mid, high, hit):
    """Draw Salt Lens at a supplied audio position."""
    t, u, beat, low, mid, high, hit = map(float, (t, u, beat, low, mid, high, hit))
    img = _water(i).copy()
    d = ImageDraw.Draw(img)
    phase = t * 2 + 1.3 * sin(t * 0.47)
    if i == 1:
        slide = _step(24, 40, t) - _step(49, 56, t)
        jump = _step(67, 74, t) - _step(101, 111, t)
        line = int(
            129
            + 61 * _step(24, 56, t)
            - 174 * (_step(70, 78, t) - _step(101, 111, t))
            - 83 * _step(111, 124, t)
            + 8 * sin(t * 0.62)
        )
        for j in range(30):
            y = 420 + j * 7 - 17 * cos(j / 3 + t * 0.66)
            d.line(
                [
                    (
                        x,
                        y
                        + (13 + mid * 9) * sin(x * 0.011 + phase * 0.35 + j * 0.27)
                        + 16 * cos(x * 0.021 - t * 0.53 + j * 0.036),
                    )
                    for x in range(-10, 981, 10)
                ],
                _mix(ink, blue, 0.16 + 0.12 * cos(j)),
            )
        x = 640 + 63 * sin(t * 0.46) + 123 * sin(t * 0.158) + 415 * _step(116, 125, t)
        y = (
            294
            + 48 * sin(t * 0.76)
            + 22 * cos(t * 1.31)
            + 54 * slide
            - 102 * jump
            - 75 * (_step(52, 57, t) - _step(67, 71, t))
        )
        turn = 0.17 * sin(t * 0.70) - 0.57 * (_step(65, 69, t) - _step(70, 75, t))
        s = 254 + 51 * cos(t * 0.36) + 77 * _step(72, 88, t) + 16 * low
        y += (1 - _step(65, 70, t)) * max(0, line + 55 - y)
        _swimmer(
            d, x, y, s, turn, phase, 0.47 + 0.27 * cos(t * tau) + 0.12 * sin(phase), mid, amber
        )
        if line > 0:
            refl = img.crop((0, line, 960, 2 * line)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            refl = refl.point(
                [min(255, int(q * 0.62) + delta) for delta in (0, 23, 26) for q in range(256)]
            )
            img.paste(refl, (0, 0))
            for j in range(32):
                h = int((j / 32) ** 2 * line)
                off = int((12 + 15 * high) * sin(j * 5 + t * 3))
                img.paste(refl.crop((0, line - h - 3, 960, line - h)), (off, line - h - 3))
            for a, b, c, e in embers[:130]:
                px = (a * 960 + t * 21) % 1040 - 80
                py = line + (b**3) * 52 * sin(t * 1.7 + c * 34)
                d.line((px, py, px + e * 93, py), _mix(blue, ivory, e * e * 0.83))
    elif i == 2:
        # The two colors enter on separate calls. Their spacing changes with
        # the seven eighths moving from 3+2+2 to 2+2+3.
        clock = t - 0.032 * max(0, t - 98) ** 2
        reverse = _step(53, 58, t)
        bar = t % 1.75
        notes = (0, 0.5, 1) if t >= 56 else (0, 0.75, 1.25)
        strokes = sum(exp(-(((bar - note) / 0.12) ** 2)) for note in (*notes, 1.75))
        a = clock * 0.22 + 0.19 * sin(clock * 0.48) + 0.035 * strokes
        radius_px = 130 + 40 * sin(pi * u) + low * 14 - 105 * _step(107, 116, t)
        d.ellipse((480 - radius_px, 270 - radius_px, 480 + radius_px, 270 + radius_px), gold)
        _rings(d, 480, 270, radius_px + 9, 10, t, gold, plum)
        for k in range(44):
            theta = k * tau / 44 + a * 0.51
            r = radius_px + 32 + 23 * sin(t + 3 * k)
            q = r + 25 + 64 * (1 + cos(k * 7 + phase * 0.35)) * (0.61 + mid)
            d.polygon(
                [
                    (480 + slope * cos(th), 270 + slope * sin(th))
                    for th, slope in [(theta, r), (theta + 0.045, q), (theta + 0.083, r + 11)]
                ],
                _mix(plum, coral, 0.45 + 0.29 * sin(k)),
                gold,
            )
        for j in range(4):
            answer = j // 2
            angle = a + pi * (j % 2) + (0.66 + 1.28 * cos(clock * 0.23) + reverse * pi) * answer
            z = sin(angle)
            entry = (1 - _step(12, 17, t) + _step(54, 58, t) - _step(68, 73, t)) * answer
            leave = _step(109, 117, t)
            x = 480 + (319 + entry * 670 + leave * 530) * cos(angle)
            y = (
                270
                + (145 + entry * 410 + leave * 370) * z
                + 38 * (1 - 2 * (j // 2)) * sin(t * 0.51)
            )
            _swimmer(
                d,
                x,
                y,
                (130 + 42 * z + 13 * low) * (1 if j % 2 == 0 else -1),
                0.44 * cos(angle),
                phase + j * 1.73,
                0.34 + 0.18 * cos(beat * pi + j * pi) + 0.27 * strokes,
                mid,
                cobalt if j < 2 else sunset,
                True,
            )
    else:
        change = _step(12, 36, t)
        bloom = _step(56, 69, t)
        px = 480 + 51 * sin(t * 0.28)
        py = 270 + 25 * sin(t * 0.54) - 185 * _step(108, 127, t)
        radius_px = 96 + 59 * change + 27 * low
        _rings(d, px, py, radius_px + 22, 11, t, pink, plum)
        for j in range(56):
            a = j * tau / 56 + t * 0.123
            ext = radius_px + (42 + 82 * bloom) * (1 + 0.44 * sin(7 * a + phase * 0.5)) * (
                0.69 + mid * 0.54
            )
            pts = []
            for k in range(25):
                v = k / 24
                theta = a + 0.26 * sin(3 * v + phase * 0.46) + v * 0.16 * sin(a * 7 + v * 6 + t)
                r = ext * v
                pts.append((px + r * cos(theta), py + r * sin(theta)))
            d.line(
                pts,
                _mix(plum, pink, 0.46 + 0.39 * sin(j * 4 + phase * 0.6)),
                2 if j % 4 == 0 else 1,
            )
            xx, yy = pts[-1]
            radius = 1 + (j % 4 == 0) * (2 + 3 * high)
            d.ellipse((xx - radius, yy - radius, xx + radius, yy + radius), ivory)
        d.ellipse(
            (
                px - radius_px * 0.59,
                py - radius_px * 0.59,
                px + radius_px * 0.59,
                py + radius_px * 0.59,
            ),
            ink,
            pink,
        )
        for j in range(5):
            a = tau * j / 5 + t * 0.379
            r = radius_px * (0.70 + 0.14 * sin(t * 0.89))
            if j:
                r += (1 - change) * 570
            _swimmer(
                d,
                px + r * cos(a),
                py + r * sin(a),
                92 + 24 * sin(a) + 97 * (1 - change) if j else 122 + 116 * (1 - change),
                a + pi / 2,
                phase + a,
                0.47 + 0.22 * sin(beat * pi + j),
                mid,
                (plum, ivory, pink) if j % 2 == 0 else cobalt,
                True,
            )
        radius = 8 + 39 * bloom + 5 * low
        d.ellipse((px - radius, py - radius, px + radius, py + radius), ivory)
    for j, (a, b, c, e) in enumerate(embers):
        x = (a * 990 - t * 33 * c + 28 * cos(b * 30 + phase * 0.34)) % 990 - 15
        y = (b * 560 - t * 14 * e) % 560 - 10
        r = 0.5 + e**6 * (1.3 + high * 2 + hit)
        color = _mix(palettes[i][1], ivory, c * (0.51 + 0.34 * sin(phase + a * 52)))
        if j % 12 == 0:
            d.ellipse((x - r * 2, y - r * 2, x + r * 2, y + r * 2), outline=color)
        else:
            d.line((x - r, y, x + r, y), color, int(1 + r * 0.78))
    return img


_LUT = np.asarray(
    [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in np.arange(256) / 255],
    dtype=np.float32,
)


class StudioScene(Scene):
    """Sample the artist's original composition at the terminal mosaic resolution."""

    def render(self, surface, moment):
        """Follow the native transport clock and its motion-scaled audio envelopes."""
        t = moment.tau
        levels = moment.levels
        image = frame(
            self.movement.index + 1,
            t,
            min(1, t / max(self.movement.duration_s, 0.001)),
            t * (self.movement.bpm or 120) / 60,
            levels.bass,
            levels.mid,
            levels.treble,
            max(levels.kick, levels.snare, levels.flux),
        )
        small = image.resize((surface.w, surface.h), Image.Resampling.LANCZOS)
        surface.rgb[:] = _LUT[np.asarray(small)]


def build_scene(movement):
    """Create a seekable performance for the selected track."""
    return StudioScene(movement)
