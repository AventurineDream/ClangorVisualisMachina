"""Halation Loom · Ione Vale. Deterministic, audio-driven film frames."""

import math
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from ..scene import Scene

W, H = 960, 540
TAU = math.tau


def _smooth(a, b, x):
    s = max(0.0, min(1.0, (x - a) / (b - a)))
    return s * s * (3.0 - 2.0 * s)


def _rgba(rgb, a):
    return (*rgb, max(0, min(255, int(a))))


def _line(d, xy, color, width=1):
    points = [(int(x), int(y)) for x, y in xy]
    if len(points) > 1:
        d.line(points, fill=color, width=width, joint="curve")


def _ellipse(d, x, y, rx, ry, color, width=1):
    if rx > 0 and ry > 0:
        d.ellipse((int(x - rx), int(y - ry), int(x + rx), int(y + ry)), outline=color, width=width)


@lru_cache(maxsize=3)
def _background(scene):
    """Baked pigment, grain and fine engraved marks."""
    y, x = np.mgrid[0:H, 0:W]
    rng = np.random.default_rng(761 + scene * 19)
    palettes = {
        1: ((5, 24, 34), (17, 58, 67), (10, 31, 44)),
        2: ((22, 15, 40), (62, 31, 65), (22, 28, 55)),
        3: ((9, 16, 39), (27, 45, 79), (18, 24, 53)),
    }
    dark, lit, edge = (np.array(v, dtype=float) for v in palettes[scene])
    radial = np.exp(
        -(((x - W * 0.48) / (W * 0.64)) ** 2 + ((y - H * 0.49) / (H * 0.72)) ** 2) * 2.0
    )
    wave = 0.035 * np.sin(x / 65 + y / 91) + 0.025 * np.sin(x / 31 - y / 70)
    field = np.clip(radial * 0.83 + wave, 0, 1)[..., None]
    base = dark + (lit - dark) * field
    border = (
        np.clip(((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2, 0, 1)[..., None] * 0.32
    )
    base = base * (1 - border) + edge * border
    grain = rng.normal(0, 2.4, (H, W, 1))
    im = Image.fromarray(np.clip(base + grain, 0, 255).astype("uint8"), "RGB")
    d = ImageDraw.Draw(im, "RGBA")
    if scene == 1:
        # Tide contours are deliberately much quieter than the travelling thread.
        xx = np.linspace(-10, W + 10, 145)
        for k in range(24):
            yy = 12 + k * 23 + 15 * np.sin(xx / 105 + k * 0.43) + 8 * np.sin(xx / 49 - k * 0.25)
            _line(d, zip(xx, yy, strict=False), (89, 141, 145, 29 if k % 4 else 43))
        for px in range(18, W, 24):
            for py in range(18, H, 24):
                if rng.random() < 0.63:
                    d.point((px, py), fill=(106, 161, 158, 45))
    elif scene == 2:
        # Very fine, slanted registration lines behind the suspended cloth.
        for k in range(-14, 44):
            x0 = k * 35
            _line(d, ((x0, 0), (x0 + 150, H)), (137, 92, 145, 27))
        for k in range(12):
            yy = k * 49 + 4
            _line(d, ((0, yy), (W, yy - 11)), (137, 92, 145, 25))
    else:
        for _ in range(1450):
            px, py = int(rng.integers(0, W)), int(rng.integers(0, H))
            a = int(rng.integers(25, 115))
            d.point((px, py), fill=(166, 185, 222, a))
        for _ in range(65):
            px, py = int(rng.integers(0, W)), int(rng.integers(0, H))
            d.line((px - 2, py, px + 2, py), fill=(173, 196, 233, 75))
            d.line((px, py - 2, px, py + 2), fill=(173, 196, 233, 75))
    return im


# The first scene's catches remain fixed as their tails move.
NODES = np.array(
    [
        (-70.0, 287.0),
        (153.0, 327.0),
        (362.0, 177.0),
        (585.0, 337.0),
        (808.0, 190.0),
        (1030.0, 280.0),
    ]
)
NODE_X, NODE_Y = NODES[:, 0], NODES[:, 1]


def _thread_at(q, beat, t, low):
    """Point on a continuous, shallow cubic thread. q runs from 0 to 5."""
    q = np.clip(np.asarray(q), 0.0, 4.99999)
    j = np.minimum(q.astype(int), 4)
    s = q - j
    s2, s3 = s * s, s * s * s
    a = NODES[np.maximum(j - 1, 0)]
    b = NODES[j]
    c = NODES[j + 1]
    e = NODES[np.minimum(j + 2, 5)]
    v = 0.5 * (
        (2 * b)
        + (-a + c) * s[..., None]
        + (2 * a - 5 * b + 4 * c - e) * s2[..., None]
        + (-a + 3 * b - 3 * c + e) * s3[..., None]
    )
    v[..., 1] += np.sin(np.pi * s) * (7 * np.sin(2 * np.pi * s + t * 0.65) + 5 * low)
    return v


def _catch_scene(t, u, beat, low, mid, high, hit):
    im = _background(1).copy()
    d = ImageDraw.Draw(im, "RGBA")
    warm = (255, 183, 89)
    ivory = (255, 227, 164)
    teal = (91, 205, 200)
    q = np.linspace(0, 5, 210)
    path = _thread_at(q, beat, t, low)
    _line(d, path, (106, 197, 193, 57))
    # Fixed anchors and etched concentric registration marks.
    for x, y in NODES[1:-1]:
        _ellipse(d, x, y, 11, 11, (94, 184, 180, 89))
        _ellipse(d, x, y, 18, 18, (94, 184, 180, 49))
        for k in range(8):
            a = k * TAU / 8
            d.line(
                (
                    int(x + 20 * math.cos(a)),
                    int(y + 20 * math.sin(a)),
                    int(x + 24 * math.cos(a)),
                    int(y + 24 * math.sin(a)),
                ),
                fill=(115, 184, 174, 84),
            )
        d.ellipse((x - 2, y - 2, x + 2, y + 2), fill=(177, 211, 181, 190))
    # Each catch opens a fan. Last ribs curl back toward the next catch.
    for j, (x, y) in enumerate(NODES[1:-1]):
        age = (beat - (4 * (j + 1) - 0.65)) % 20
        if age > 8.5:
            continue
        env = math.sin(math.pi * age / 8.5) ** 0.65
        strength = env * (0.76 + 0.24 * low)
        fan = []
        v = np.linspace(0, 1, 23)
        for k in range(29):
            r = k / 28
            ang = -0.32 + r * 1.88
            length = (124 + 80 * math.sin(math.pi * r)) * (0.33 + 0.67 * env)
            length *= 0.78 + 0.25 * math.sin(math.pi * u)
            length *= 0.94 + 0.09 * mid
            ex = x + length * math.cos(ang)
            ey = y + length * math.sin(ang)
            bend = (22 + 17 * low) * math.sin(math.pi * r)
            cx = x + length * 0.57 * math.cos(ang - 0.55)
            cy = y + length * 0.57 * math.sin(ang - 0.55)
            tailx = ex - 15 * r * r * env
            taily = ey - 13 * r * r * env
            xx = (1 - v) ** 2 * x + 2 * (1 - v) * v * cx + v * v * tailx
            yy = (1 - v) ** 2 * y + 2 * (1 - v) * v * cy + v * v * taily
            yy += bend * np.sin(np.pi * v) * v
            fan.append(list(zip(xx, yy, strict=False)))
        for k in range(28):
            if k % 2 == 0:
                d.polygon(
                    fan[k] + fan[k + 1][::-1], fill=_rgba(warm if k < 17 else teal, 24 * strength)
                )
        for k, rib in enumerate(fan):
            col = warm if k < 19 else teal
            _line(d, rib, _rgba(col, (88 + 65 * high) * strength))
        _line(d, [p[-1] for p in fan], _rgba(ivory, 110 * strength))
        _ellipse(d, x, y, 5 + 9 * env, 5 + 9 * env, _rgba(ivory, 185 * strength))
    # A luminous shuttle sweeps through each held catch, leaving a tapered wake.
    raw_phase = (beat % 20) / 4
    cell = math.floor(raw_phase)
    fraction = raw_phase - cell
    phase = cell + _smooth(0.07, 0.78, fraction)
    wake = _smooth(0.07, 0.19, fraction) * (1 - _smooth(0.80, 0.99, fraction))
    for k in range(18):
        qa = phase - 0.85 + 0.85 * k / 18
        qb = phase - 0.85 + 0.85 * (k + 1) / 18
        if qb <= 0:
            continue
        pts = _thread_at(np.linspace(max(0, qa), max(0, qb), 8), beat, t, low)
        alpha = (k + 1) / 18 * wake
        _line(d, pts, _rgba(warm, 32 * alpha), 5)
        _line(d, pts, _rgba(warm, 230 * alpha), 2)
    # Two short, uneven guitar attacks precede each fixed catch.
    for offset, side in ((0.21, -1), (0.52, 1)):
        age = fraction - offset
        if 0 <= age < 0.17:
            q = min(4.9999, cell + offset * 0.90)
            px, py = _thread_at(np.array([q]), beat, t, low)[0]
            py += side * 15
            a = (1 - age / 0.17) * (145 + 65 * high)
            d.line((px - 3, py, px + 3, py), fill=_rgba(ivory, a))
            d.line((px, py - 3, px, py + 3), fill=_rgba(ivory, a))
    p = _thread_at(np.array([phase]), beat, t, low)[0]
    if -5 < p[0] < W + 5:
        x, y = p
        _ellipse(d, x, y, 8 + 4 * hit, 8 + 4 * hit, _rgba(warm, 105))
        d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=_rgba(ivory, 250))
    return im


def _tri(x):
    return np.arcsin(np.sin(x)) * (2 / math.pi)


def _fold_scene(t, u, beat, low, mid, high, hit):
    im = _background(2).copy()
    d = ImageDraw.Draw(im, "RGBA")
    x = np.linspace(-28, W + 28, 76)
    palettes = [
        ((147, 73, 162), (232, 128, 173), (255, 193, 192)),
        ((74, 129, 157), (86, 208, 206), (172, 241, 224)),
        ((156, 69, 144), (237, 107, 153), (255, 188, 153)),
    ]
    # Three layered pleated surfaces, each a continuous folded sheet.
    for layer in range(3):
        dark, color, light = palettes[layer]
        phase = beat * (0.24 + 0.055 * layer) + layer * 2.1
        slope = (u - 0.5) * 0.42 * (1 if layer != 1 else -1)
        center = (145 + layer * 124) + slope * (x - W / 2)
        center += (34 + 15 * low) * np.sin(x / (142 + layer * 24) - phase)
        center += (13 + 7 * mid) * np.sin(x / 61 + phase * 1.5)
        width = (53 + layer * 9 + 13 * low) * (0.79 + 0.21 * np.cos(x / 130 + phase))
        twist = np.cos(x / 108 - phase * 0.7)
        paths = []
        for j in range(17):
            v = -1 + 2 * j / 16
            xx = x + 16 * v * np.sin(x / 95 + phase)
            yy = center + v * width * (0.76 + 0.24 * twist)
            yy += width * 0.32 * _tri(x * 0.045 + v * 3.4 - phase * 1.3)
            paths.append(np.column_stack((xx, yy)).astype(int).tolist())
        for j in range(16):
            v = (j + 0.5) / 16
            f = 0.5 + 0.5 * math.sin(v * TAU * 2.5 + phase * 0.45)
            col = tuple(int(dark[c] * (1 - f) + color[c] * f) for c in range(3))
            d.polygon(paths[j] + paths[j + 1][::-1], fill=_rgba(col, 172 + 30 * mid))
        for j in range(0, 17, 2):
            d.line(paths[j], fill=_rgba(light, 58 + 65 * high), width=1)
        d.line(paths[0], fill=_rgba(light, 174), width=2)
        d.line(paths[-1], fill=_rgba(light, 150), width=2)
        # Tiny sewn highlights track the folds, with staggered spacing.
        for j in (3, 8, 13):
            for k in range(3 + layer, len(x) - 2, 6):
                px, py = paths[j][k]
                a = int(95 + 90 * high)
                d.line((int(px) - 1, int(py) + 2, int(px) + 2, int(py) - 2), fill=_rgba(light, a))
    return im


def _rotate_project(xx, yy, angle, cx, cy):
    ca, sa = math.cos(angle), math.sin(angle)
    return cx + ca * xx - sa * yy, cy + sa * xx + ca * yy


def _release_scene(t, u, beat, low, mid, high, hit):
    im = _background(3).copy()
    d = ImageDraw.Draw(im, "RGBA")
    cx = W * 0.5 + 63 * math.sin(t * 0.075)
    cy = H * 0.5 + 20 * math.sin(t * 0.11)
    swell = 0.72 + 0.28 * math.sin(math.pi * u)
    radius = (114 + 20 * low) * swell
    # Halo with translucent nested bands, then a textured, shadowed aperture.
    for r in np.linspace(radius * 1.66, radius * 0.84, 19):
        _ellipse(d, cx, cy, r, r * 0.79, (125, 171, 219, 28), 2)
    for r in range(int(radius * 0.78), 0, -3):
        f = 1 - r / (radius * 0.78)
        col = (int(52 + 63 * f), int(78 + 71 * f), int(118 + 73 * f), 235)
        d.ellipse((cx - r, cy - r * 0.8, cx + r, cy + r * 0.8), fill=col)
    for k in range(13):
        r = radius * (0.16 + 0.048 * k)
        _ellipse(d, cx, cy, r, r * 0.8, (181, 207, 225, 60))
    # Four slanted families of orbital strands, with a different depth in each.
    a = np.linspace(0, TAU, 145)
    for family in range(4):
        angle = -0.52 + family * 0.36 + 0.17 * math.sin(t * 0.13 + family)
        col = [(125, 225, 224), (206, 169, 255), (255, 191, 139), (130, 198, 250)][family]
        for k in range(6):
            rr = radius * (1.1 + family * 0.26 + k * 0.043)
            aa = a + t * (0.07 + family * 0.015) * (1 if family % 2 else -1) + k * 0.026
            xx = rr * np.cos(aa)
            yy = rr * (0.34 + 0.07 * family) * np.sin(aa)
            yy += 7 * math.sin(t * 0.5 + k * 0.3) * np.sin(aa * 3 + family)
            px, py = _rotate_project(xx, yy, angle, cx, cy)
            _line(d, zip(px, py, strict=False), _rgba(col, 65 + 34 * high + (24 if k == 0 else 0)))
            if k in (1, 4):
                # A bright moving point follows each orbit.
                idx = ((beat / 8 + family * 0.23 + k * 0.07) % 1) * (len(a) - 1)
                left = int(idx)
                mix = idx - left
                gx = px[left] * (1 - mix) + px[left + 1] * mix
                gy = py[left] * (1 - mix) + py[left + 1] * mix
                r = 2 + 1.5 * hit
                _ellipse(d, gx, gy, r + 3, r + 3, _rgba(col, 105))
                d.ellipse((gx - r, gy - r, gx + r, gy + r), fill=_rgba(col, 235))
    # An expanding spiral of separate motes carries the release toward the edge.
    for k in range(118):
        f = (k / 118 + t * 0.035) % 1
        ang = k * 2.3999632297 + t * 0.19 + f * 2.8
        r = radius * (1.15 + f * 2.2)
        px = cx + r * math.cos(ang)
        py = cy + r * 0.66 * math.sin(ang)
        if 1 < px < W - 1 and 1 < py < H - 1:
            a0 = math.sin(math.pi * f) ** 0.65 * (75 + 100 * high)
            size = 1 + (1 - f) * 0.9
            d.ellipse((px - size, py - size, px + size, py + size), fill=_rgba((220, 211, 245), a0))
    return im


def frame(i, t, u, beat, low, mid, high, hit):
    """Return a 960x540 RGB frame for track i, at the supplied audio time."""
    if i not in (1, 2, 3):
        raise ValueError("scene must be 1, 2 or 3")
    low, mid, high, hit = (max(0.0, min(1.0, float(v))) for v in (low, mid, high, hit))
    u = max(0.0, min(1.0, float(u)))
    return (_catch_scene, _fold_scene, _release_scene)[i - 1](
        float(t), u, float(beat), low, mid, high, hit
    )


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
