#!/usr/bin/env python3
"""Deterministic cover generator for Velvet Acacia A-02 'The Second Breath' (private EP).

Direction A: first-person footpath between rounded, forked Joshua trees leaning
toward each other, resin seams on squat boulders, and one pale breath-ring /
pearl of air hovering over the path where it bends. Charcoal cosmic sky,
desaturated neons. No text, logos, or people.

Palette (Softtrail Cartography V-05):
  background #151b23, midground #34434a, sage #8d9f92,
  mauve #9b8098, ochre #b0a17c, pale stone #c8c7b3.
Derived shades are darkened/desaturated mixes of those six.

Drawn with PIL/numpy only, seeded, at 2x and downscaled to 1600x1600.
Run:  python3 cover.py   (writes cover.jpg beside this script)
"""

from __future__ import annotations

import itertools
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SEED = 20261220
OUT = 1600  # final square size
SS = 2  # supersample factor
S = OUT * SS  # working canvas
U = S / 1600.0  # unit: coordinates below are in 1600-space


def hx(c: str) -> tuple[int, int, int]:
    """Parse a hex color into an RGB tuple."""
    return tuple(int(c[i : i + 2], 16) for i in (1, 3, 5))


BG = hx("#151b23")
MID = hx("#34434a")
SAGE = hx("#8d9f92")
MAUVE = hx("#9b8098")
OCHRE = hx("#b0a17c")
PALE = hx("#c8c7b3")


def mix(a, b, t):
    """Blend two RGB colors by fraction t."""
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def shade(c, t):
    """t>0 lighten toward pale, t<0 darken toward background."""
    return mix(c, PALE, t) if t > 0 else mix(c, BG, -t)


RNG = random.Random(SEED)


def pt(x, y):
    """Scale a cover-space point to supersampled pixels."""
    return (x * U, y * U)


def vgrad(size, top, bottom):
    """Vertical gradient RGB image."""
    h = size[1]
    ramp = np.linspace(0.0, 1.0, h)[:, None, None]
    top_a = np.array(top, dtype=float)[None, None, :]
    bot_a = np.array(bottom, dtype=float)[None, None, :]
    arr = (top_a + (bot_a - top_a) * ramp).astype(np.uint8)
    return Image.fromarray(np.repeat(arr, size[0], axis=1))


def radial_glow(img, cx, cy, r, color, peak=110):
    """Soft additive-feeling halo via a blurred alpha disc."""
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    steps = 26
    for i in range(steps, 0, -1):
        rr = r * i / steps
        a = int(peak * (1 - i / steps) ** 2)
        d.ellipse([pt(cx - rr, cy - rr), pt(cx + rr, cy + rr)], fill=(*color, a))
    layer = layer.filter(ImageFilter.GaussianBlur(18 * U))
    img.alpha_composite(layer)


# ---------------------------------------------------------------- sky
def draw_sky(img):
    """Paint the sky, nebula and stars."""
    horizon = 668
    sky = vgrad((S, int(horizon * U) + 2), mix(BG, (0, 0, 0), 0.35), mix(MAUVE, BG, 0.60))
    img.paste(sky, (0, 0))
    # warm breath of light sitting on the horizon, behind the bend
    radial_glow(img, 850, horizon - 30, 560, mix(OCHRE, MAUVE, 0.45), peak=120)
    radial_glow(img, 850, horizon - 10, 300, OCHRE, peak=105)

    # nebula band, diagonal, desaturated mauve/sage clouds
    neb = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(neb)
    for i in range(90):
        t = i / 89
        cx = 180 + 980 * t + RNG.gauss(0, 60)
        cy = 300 - 210 * t + RNG.gauss(0, 42)
        r = RNG.uniform(45, 150)
        col = MAUVE if RNG.random() < 0.62 else SAGE
        a = RNG.randint(14, 44)
        d.ellipse([pt(cx - r, cy - r * 0.42), pt(cx + r, cy + r * 0.42)], fill=(*col, a))
    neb = neb.filter(ImageFilter.GaussianBlur(26 * U))
    img.alpha_composite(neb)

    # stars: denser and brighter up top, thinning toward the horizon glow
    d = ImageDraw.Draw(img, "RGBA")
    for _ in range(950):
        x = RNG.uniform(0, 1600)
        y = 640 * RNG.random() ** 1.35
        b = RNG.random()
        r = 0.7 + 1.9 * b**3
        a = int(46 + 200 * b * (1 - y / 760))
        col = PALE if RNG.random() < 0.8 else SAGE
        d.ellipse([pt(x - r, y - r), pt(x + r, y + r)], fill=(*col, a))
    for _ in range(10):  # a few with cross sparkle
        x, y = RNG.uniform(40, 1560), RNG.uniform(20, 430)
        r = RNG.uniform(5, 11)
        d.line([pt(x - r, y), pt(x + r, y)], fill=(*PALE, 52), width=max(1, int(1.2 * U)))
        d.line([pt(x, y - r), pt(x, y + r)], fill=(*PALE, 52), width=max(1, int(1.2 * U)))


# ---------------------------------------------------------------- land
def ridge(d, base_y, amp, color, seed, alpha=255):
    """Draw one seeded ridge silhouette."""
    r = random.Random(seed)
    ph = [r.uniform(0, 6.28) for _ in range(4)]
    pts = []
    for x in range(-40, 1641, 20):
        y = (
            base_y
            - amp * (0.55 + 0.45 * math.sin(x / 310 + ph[0]))
            - amp * 0.5 * abs(math.sin(x / 137 + ph[1]))
            - amp * 0.22 * math.sin(x / 61 + ph[2])
        )
        pts.append(pt(x, y))
    pts += [pt(1640, 1700), pt(-40, 1700)]
    d.polygon(pts, fill=(*color, alpha))


def path_center(y):
    """S-curve centreline: bend right at the ring, swing left, return."""
    ctrl = [(668, 845), (735, 882), (850, 800), (1020, 688), (1220, 706), (1420, 770), (1600, 800)]
    for (y0, x0), (y1, x1) in itertools.pairwise(ctrl):
        if y0 <= y <= y1:
            t = (y - y0) / (y1 - y0)
            t = t * t * (3 - 2 * t)
            return x0 + (x1 - x0) * t
    return ctrl[-1][1]


def path_half(y):
    """Half-width of the trail at height y."""
    t = max(0.0, (y - 668) / 932)
    return 9 + 300 * t**1.9


def draw_ground(img):
    """Paint the ground plane and its bands."""
    horizon = 668
    gnd = vgrad((S, S - int(horizon * U)), mix(MID, MAUVE, 0.22), mix(BG, (24, 18, 16), 0.55))
    img.paste(gnd, (0, int(horizon * U)))

    d = ImageDraw.Draw(img, "RGBA")
    # far / mid / near ridge silhouettes (rounded desert ranges)
    ridge(d, 672, 64, mix(MAUVE, BG, 0.50), seed=11)
    ridge(d, 694, 44, mix(MID, MAUVE, 0.18), seed=23)
    ridge(d, 716, 26, mix(MID, BG, 0.28), seed=37)

    # mauve / sage mineral patches on the plain, blurred into the ground
    patch = Image.new("RGBA", img.size, (0, 0, 0, 0))
    pd = ImageDraw.Draw(patch)
    for _ in range(130):
        y = RNG.uniform(700, 1600)
        t = (y - 668) / 932
        x = RNG.uniform(-60, 1660)
        if abs(x - path_center(y)) < path_half(y) * 1.25:
            continue
        r = RNG.uniform(30, 130) * (0.35 + t)
        col = MAUVE if RNG.random() < 0.55 else SAGE
        pd.ellipse(
            [pt(x - r, y - r * 0.30), pt(x + r, y + r * 0.30)], fill=(*col, RNG.randint(10, 34))
        )
    patch = patch.filter(ImageFilter.GaussianBlur(16 * U))
    img.alpha_composite(patch)
    d = ImageDraw.Draw(img, "RGBA")


def ground_texture(img):
    """Scatter texture over the ground."""
    bands = Image.new("RGBA", img.size, (0, 0, 0, 0))
    bd = ImageDraw.Draw(bands)
    # low dune bands so the plain undulates instead of reading as a flat sheet
    for i, y0 in enumerate((800, 930, 1100, 1330)):
        pts = []
        for x in range(-20, 1621, 40):
            pts.append(pt(x, y0 + 30 * math.sin(x / 380 + i * 1.7)))
        pts += [pt(1620, y0 + 90), pt(-20, y0 + 90)]
        bd.polygon(pts, fill=(SAGE if i % 2 else MAUVE) + (30,))
    img.alpha_composite(bands.filter(ImageFilter.GaussianBlur(22 * U)))
    d = ImageDraw.Draw(img, "RGBA")
    for _ in range(5200):
        y = RNG.uniform(690, 1600)
        t = (y - 668) / 932
        x = RNG.uniform(0, 1600)
        if abs(x - path_center(y)) < path_half(y) * 1.05:
            continue
        r = RNG.uniform(0.8, 2.8) * (0.35 + t)
        col = [SAGE, MAUVE, OCHRE, MID][RNG.randrange(4)]
        d.ellipse(
            [pt(x - r, y - r * 0.55), pt(x + r, y + r * 0.55)],
            fill=(*shade(col, -0.1), RNG.randint(36, 110)),
        )


def draw_path(img):
    """Draw the winding trail toward the gate."""
    ys = list(range(664, 1601, 12))
    left = [pt(path_center(y) - path_half(y), y) for y in ys]
    right = [pt(path_center(y) + path_half(y), y) for y in reversed(ys)]
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.polygon(left + right, fill=(*mix(OCHRE, BG, 0.44), 255))
    # lighter worn centre strip
    left2 = [pt(path_center(y) - path_half(y) * 0.58, y) for y in ys]
    right2 = [pt(path_center(y) + path_half(y) * 0.58, y) for y in reversed(ys)]
    d.polygon(left2 + right2, fill=(*mix(OCHRE, BG, 0.16), 235))
    layer = layer.filter(ImageFilter.GaussianBlur(6.5 * U))
    img.alpha_composite(layer)

    d = ImageDraw.Draw(img, "RGBA")
    # footprints alternating down the centre, growing with perspective
    side = 1
    y = 712
    while y < 1580:
        t = (y - 668) / 932
        cx = path_center(y) + side * path_half(y) * 0.20
        rx, ry = 3 + 17 * t, 2 + 11 * t
        d.ellipse([pt(cx - rx, y - ry), pt(cx + rx, y + ry)], fill=(*shade(OCHRE, -0.42), 58))
        side = -side
        y += 26 + 74 * t
    # grit on the path
    for _ in range(900):
        y = RNG.uniform(680, 1600)
        x = path_center(y) + RNG.gauss(0, path_half(y) * 0.55)
        r = RNG.uniform(0.8, 3.4) * (0.4 + (y - 668) / 932)
        col = PALE if RNG.random() < 0.5 else shade(OCHRE, -0.35)
        d.ellipse(
            [pt(x - r, y - r * 0.6), pt(x + r, y + r * 0.6)], fill=(*col, RNG.randint(50, 150))
        )


# ---------------------------------------------------------------- plants & rocks
def crown(d, cx, cy, r, dark=0.0, seed=0):
    """Joshua-tree pom: dense radiating spikes, sage with pale tips."""
    r_ = random.Random(seed)
    base = shade(mix(SAGE, MID, 0.45), -0.30 - dark)
    d.ellipse(
        [pt(cx - r * 0.40, cy - r * 0.40), pt(cx + r * 0.40, cy + r * 0.40)], fill=(*base, 255)
    )
    for _ in range(int(r * 2.6)):
        ang = r_.uniform(0, 6.283)
        ln = r * r_.uniform(0.58, 1.12)
        x0 = cx + math.cos(ang) * r * 0.16
        y0 = cy + math.sin(ang) * r * 0.16
        x1 = cx + math.cos(ang) * ln
        y1 = cy + math.sin(ang) * ln * 0.94
        t = r_.random()
        col = mix(shade(mix(SAGE, MID, 0.5), -0.34 - dark), mix(SAGE, MID, 0.30), t)
        w = max(1, int((1.6 + r / 30) * U))
        d.line([pt(x0, y0), pt(x1, y1)], fill=(*col, 255), width=w)
        if r_.random() < 0.22:  # pale tip
            d.ellipse(
                [pt(x1 - 1.6, y1 - 1.6), pt(x1 + 1.6, y1 + 1.6)], fill=(*mix(PALE, SAGE, 0.35), 200)
            )


def branch(d, x, y, ang, length, width, depth, lean, dark, seed):
    """Recursive forked limb; ends in crowns. ang: radians, -pi/2 = up."""
    r_ = random.Random(seed)
    x1 = x + math.cos(ang) * length
    y1 = y + math.sin(ang) * length
    # slight sag/curve via a midpoint pushed toward the lean
    mx = (x + x1) / 2 + lean * length * 0.10
    my = (y + y1) / 2 + length * 0.03
    bark = mix(hx("#4a3a30"), BG, dark * 0.55)
    pts = []
    for i in range(13):
        t = i / 12
        qx = (1 - t) ** 2 * x + 2 * (1 - t) * t * mx + t * t * x1
        qy = (1 - t) ** 2 * y + 2 * (1 - t) * t * my + t * t * y1
        pts.append((qx, qy))
    for (ax, ay), (bx, by) in itertools.pairwise(pts):
        d.line([pt(ax, ay), pt(bx, by)], fill=(*bark, 255), width=max(1, int(width * U)))
        d.ellipse(
            [pt(bx - width / 2, by - width / 2), pt(bx + width / 2, by + width / 2)],
            fill=(*bark, 255),
        )
    # bark striations + a desaturated neon rim on the lean side
    for off, col, a in (
        (-0.22, shade(bark, -0.35), 150),
        (0.16, mix(bark, OCHRE, 0.35), 120),
        (0.46, mix(MAUVE, SAGE, 0.4), 95),
    ):
        ox = math.cos(ang + math.pi / 2) * width * off
        oy = math.sin(ang + math.pi / 2) * width * off
        d.line(
            [pt(px + ox, py + oy) for px, py in pts],
            fill=(*col, a),
            width=max(1, int(width * 0.14 * U)),
        )
    if depth == 0:
        crown(d, x1, y1, max(30, width * 4.4), dark=dark, seed=seed * 7 + 1)
        return
    if depth == 1 and r_.random() < 0.75:  # pom at the fork, Joshua-style
        crown(d, x1, y1, max(24, width * 2.5), dark=dark, seed=seed * 11 + 3)
    n = 2 if r_.random() < 0.82 else 3
    for i in range(n):
        spread = r_.uniform(0.30, 0.58) * (1 if i % 2 == 0 else -1)
        if n == 3 and i == 2:
            spread = r_.uniform(-0.14, 0.14)
        branch(
            d,
            x1,
            y1,
            ang + spread + lean * 0.07,
            length * r_.uniform(0.58, 0.70),
            width * 0.66,
            depth - 1,
            lean,
            dark,
            seed * 3 + i + 1,
        )


def tree(img, x, y, height, lean, dark=0.0, seed=1, depth=3):
    """Draw one leaning Joshua tree."""
    d = ImageDraw.Draw(img, "RGBA")
    # soft shadow pooling at the base, cast away from the path glow
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.ellipse(
        [pt(x - height * 0.34, y - height * 0.045), pt(x + height * 0.40, y + height * 0.075)],
        fill=(0, 0, 0, 72),
    )
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10 * U)))
    d = ImageDraw.Draw(img, "RGBA")
    rw = height * 0.055
    d.ellipse(
        [pt(x - rw, y - rw * 0.32), pt(x + rw, y + rw * 0.42)],
        fill=(*mix(hx("#4a3a30"), BG, dark * 0.55), 255),
    )
    branch(
        d, x, y, -math.pi / 2 + lean * 0.22, height * 0.40, height * 0.058, depth, lean, dark, seed
    )


def boulder(img, cx, cy, rx, ry, seed=0, seam=True):
    """Draw one resin-seamed boulder."""
    r_ = random.Random(seed)
    # contact shadow so the dome sits on the ground instead of floating
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse(
        [pt(cx - rx * 1.08, cy + ry * 0.30), pt(cx + rx * 1.14, cy + ry * 0.86)], fill=(0, 0, 0, 82)
    )
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(9 * U)))

    # dome silhouette: rounded top, flattened buried base
    pts = []
    for i in range(49):
        a = math.pi + i / 48 * math.pi  # top half, left -> right
        wob = 1 + 0.045 * math.sin(a * 3 + seed)
        pts.append((cx + math.cos(a) * rx * wob, cy + math.sin(a) * ry))
    pts += [
        (cx + rx * 1.0, cy + ry * 0.14),
        (cx + rx * 0.92, cy + ry * 0.42),
        (cx + rx * 0.62, cy + ry * 0.62),
        (cx, cy + ry * 0.72),
        (cx - rx * 0.62, cy + ry * 0.62),
        (cx - rx * 0.92, cy + ry * 0.42),
        (cx - rx * 1.0, cy + ry * 0.14),
    ]
    x0, y0 = int((cx - rx - 6) * U), int((cy - ry - 6) * U)
    x1, y1 = int((cx + rx + 6) * U), int((cy + ry + 6) * U)
    mask = Image.new("L", (x1 - x0, y1 - y0), 0)
    ImageDraw.Draw(mask).polygon([(x * U - x0, y * U - y0) for x, y in pts], fill=255)
    rock = mix(MAUVE, MID, 0.42)
    grad = vgrad((x1 - x0, y1 - y0), mix(rock, PALE, 0.14), shade(rock, -0.62))
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    layer.paste(grad, (x0, y0), mask)
    d = ImageDraw.Draw(layer, "RGBA")
    # lit shoulder, upper left, clipped by redrawing only inside via mask paste
    hi = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(hi).ellipse(
        [pt(cx - rx * 0.78, cy - ry * 0.92), pt(cx + rx * 0.30, cy + ry * 0.05)],
        fill=(*mix(PALE, MAUVE, 0.45), 40),
    )
    hi = hi.filter(ImageFilter.GaussianBlur(14 * U))
    hi.putalpha(
        Image.composite(hi.getchannel("A"), Image.new("L", img.size, 0), _full_mask(img, pts))
    )
    layer.alpha_composite(hi)
    d = ImageDraw.Draw(layer, "RGBA")
    for _ in range(int(rx * 0.55)):  # mineral speckle
        a, rr = r_.uniform(math.pi, 2 * math.pi), math.sqrt(r_.random())
        x, y = cx + math.cos(a) * rx * rr * 0.94, cy + math.sin(a) * ry * rr
        s_ = r_.uniform(1, 4.2)
        col = PALE if r_.random() < 0.4 else shade(rock, -0.45)
        d.ellipse(
            [pt(x - s_, y - s_ * 0.6), pt(x + s_, y + s_ * 0.6)], fill=(*col, r_.randint(16, 48))
        )
    d.arc(
        [pt(cx - rx * 0.98, cy - ry * 0.98), pt(cx + rx * 0.98, cy + ry * 0.98)],
        start=198,
        end=342,
        fill=(*mix(PALE, MAUVE, 0.3), 165),
        width=max(1, int(3.0 * U)),
    )
    img.alpha_composite(layer)

    if seam:  # resin seam: a wavy vein running down the dome, small droplets
        d = ImageDraw.Draw(img, "RGBA")
        sx = cx + rx * r_.uniform(-0.45, 0.1)
        pts = []
        for i in range(25):
            t = i / 24
            x = sx + math.sin(t * 5.2 + seed) * rx * 0.16 + t * rx * 0.42
            y = cy - ry * 0.94 + t * ry * 1.5
            pts.append((x, y))
        for w, col, a in ((6.0, OCHRE, 52), (2.8, mix(OCHRE, PALE, 0.45), 185), (1.2, PALE, 220)):
            d.line(
                [pt(x, y) for x, y in pts], fill=(*col, a), width=max(1, int(w * U)), joint="curve"
            )
        for t in (0.3, 0.62, 0.88):
            x, y = pts[int(t * 24)]
            rr = rx * 0.028 + 2.2
            d.ellipse(
                [pt(x - rr, y - rr * 1.25), pt(x + rr, y + rr * 1.25)],
                fill=(*mix(OCHRE, PALE, 0.55), 215),
            )
            d.ellipse(
                [pt(x - rr * 0.4, y - rr * 0.7), pt(x + rr * 0.05, y - rr * 0.25)],
                fill=(*PALE, 240),
            )


def _full_mask(img, pts):
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).polygon([pt(x, y) for x, y in pts], fill=255)
    return m


def scrub(img, count, y_lo, y_hi, seed=5):
    """Sagebrush mounds: dark base hump, many fine blades, muted flower flecks."""
    r_ = random.Random(seed)
    d = ImageDraw.Draw(img, "RGBA")
    placed = []
    for _ in range(count):
        y = r_.uniform(y_lo, y_hi)
        t = max(0.0, (y - 668) / 932)
        if r_.random() < 0.42:  # cluster along the trail edges
            x = path_center(y) + r_.choice([-1, 1]) * path_half(y) * r_.uniform(1.2, 2.7)
        else:
            x = r_.uniform(-20, 1620)
        if abs(x - path_center(y)) < path_half(y) * 1.14 or not -30 < x < 1630:
            continue
        placed.append((x, y, t))
    for x, y, t in sorted(placed, key=lambda p: p[1]):
        w = (16 + 74 * t) * r_.uniform(0.6, 1.2)
        h = w * r_.uniform(0.34, 0.5)
        tone = r_.random()
        base = shade(mix(SAGE, MAUVE, tone * 0.55), -0.62)
        d.ellipse(
            [pt(x - w * 0.30, y - h * 0.22), pt(x + w * 0.30, y + h * 0.10)], fill=(*base, 255)
        )
        for _ in range(int(40 + 90 * t)):
            bx = x + r_.gauss(0, w * 0.24)
            dome = max(0.22, 1 - ((bx - x) / (w * 0.52)) ** 2)
            bh = h * r_.uniform(0.55, 1.35) * dome
            lean = r_.uniform(-0.4, 0.4)
            col = shade(mix(SAGE, MAUVE, r_.random() * 0.6), -0.30 + 0.34 * r_.random())
            d.line(
                [pt(bx, y - h * 0.18), pt(bx + lean * bh, y - h * 0.18 - bh)],
                fill=(*col, 215),
                width=max(1, int((0.9 + 1.6 * t) * U)),
            )
        for _ in range(int(3 + 9 * t)):  # ochre flower flecks
            fx = x + r_.gauss(0, w * 0.32)
            fy = y - h * r_.uniform(0.5, 1.25)
            s_ = 1.2 + 2.6 * t
            d.ellipse(
                [pt(fx - s_, fy - s_), pt(fx + s_, fy + s_)], fill=(*shade(OCHRE, -0.05), 200)
            )


def pebbles(img):
    """Scatter pebbles along the trail."""
    d = ImageDraw.Draw(img, "RGBA")
    for _ in range(140):
        y = RNG.uniform(700, 1600)
        t = (y - 668) / 932
        edge = path_center(y) + RNG.choice([-1, 1]) * path_half(y) * RNG.uniform(0.95, 1.5)
        x = edge if RNG.random() < 0.72 else RNG.uniform(0, 1600)
        rx = (2 + 15 * t) * RNG.uniform(0.5, 1.3)
        col = mix(MAUVE, PALE, RNG.random() * 0.4)
        col = shade(col, -0.42)
        d.ellipse([pt(x - rx, y - rx * 0.55), pt(x + rx, y + rx * 0.55)], fill=(*col, 235))
        d.arc(
            [pt(x - rx, y - rx * 0.55), pt(x + rx, y + rx * 0.55)],
            200,
            340,
            fill=(*PALE, 70),
            width=max(1, int(1.4 * U)),
        )


# ---------------------------------------------------------------- breath ring
def breath_ring(img, cx, cy):
    """Draw the breath ring over the gate."""
    # glow pool spilled on the path below
    pool = Image.new("RGBA", img.size, (0, 0, 0, 0))
    pd = ImageDraw.Draw(pool)
    pd.ellipse([pt(cx - 150, cy + 52), pt(cx + 150, cy + 128)], fill=(*mix(PALE, OCHRE, 0.4), 64))
    img.alpha_composite(pool.filter(ImageFilter.GaussianBlur(20 * U)))
    radial_glow(img, cx, cy, 300, PALE, peak=64)
    radial_glow(img, cx, cy, 165, mix(PALE, SAGE, 0.3), peak=80)

    d = ImageDraw.Draw(img, "RGBA")
    # the ring itself: a held breath, slightly elliptical, double-walled
    for rx, ry, w, a in ((118, 106, 13, 60), (112, 100, 5.5, 235), (88, 78, 3.0, 150)):
        d.ellipse(
            [pt(cx - rx, cy - ry), pt(cx + rx, cy + ry)],
            outline=(*PALE, a),
            width=max(1, int(w * U)),
        )
    # pearl of air at its centre
    r = 40
    pearl = Image.new("RGBA", img.size, (0, 0, 0, 0))
    bx0, by0 = int((cx - r - 2) * U), int((cy - r - 2) * U)
    bx1, by1 = int((cx + r + 2) * U), int((cy + r + 2) * U)
    mask = Image.new("L", (bx1 - bx0, by1 - by0), 0)
    ImageDraw.Draw(mask).ellipse(
        [(cx - r) * U - bx0, (cy - r) * U - by0, (cx + r) * U - bx0, (cy + r) * U - by0], fill=255
    )
    grad = vgrad((bx1 - bx0, by1 - by0), mix(PALE, (255, 255, 255), 0.6), mix(MAUVE, SAGE, 0.4))
    pearl.paste(grad, (bx0, by0), mask)
    img.alpha_composite(pearl)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([pt(cx - 15, cy - 24), pt(cx + 6, cy - 6)], fill=(255, 255, 255, 215))
    d.arc(
        [pt(cx - r, cy - r), pt(cx + r, cy + r)],
        300,
        80,
        fill=(*mix(SAGE, PALE, 0.4), 160),
        width=max(1, int(3 * U)),
    )
    # the second breath: a smaller ring taken early, up and to the right
    sx, sy, sr = cx + 168, cy - 118, 34
    radial_glow(img, sx, sy, 95, PALE, peak=46)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse(
        [pt(sx - sr, sy - sr * 0.9), pt(sx + sr, sy + sr * 0.9)],
        outline=(*PALE, 205),
        width=max(1, int(3.4 * U)),
    )
    d.ellipse([pt(sx - 7, sy - 7), pt(sx + 7, sy + 7)], fill=(*PALE, 230))
    # drifting motes of air around both rings
    for _ in range(70):
        a, rr = RNG.uniform(0, 6.283), RNG.uniform(70, 230)
        x, y = cx + math.cos(a) * rr, cy + math.sin(a) * rr * 0.82
        s = RNG.uniform(1.2, 3.6)
        d.ellipse([pt(x - s, y - s), pt(x + s, y + s)], fill=(*PALE, RNG.randint(60, 190)))


# ---------------------------------------------------------------- compose
def main():
    """Render the cover and write cover.jpg beside this script."""
    img = Image.new("RGBA", (S, S), (*BG, 255))
    draw_sky(img)
    draw_ground(img)

    # distant tree silhouettes on the plain (depth cue, kept small/dark)
    for i, (x, y, h) in enumerate(
        [
            (300, 742, 92),
            (470, 724, 66),
            (610, 712, 48),
            (1010, 716, 54),
            (1150, 730, 74),
            (1320, 748, 96),
            (196, 772, 128),
            (1428, 780, 132),
        ]
    ):
        tree(img, x, y, h, lean=0.25 if x < 800 else -0.25, dark=0.55, seed=100 + i, depth=2)

    ground_texture(img)
    draw_path(img)
    scrub(img, 80, 700, 1080, seed=6)

    # midground boulders flanking the bend
    boulder(img, 468, 856, 168, 92, seed=21)
    boulder(img, 1186, 872, 190, 104, seed=22)
    boulder(img, 640, 788, 92, 50, seed=23)
    boulder(img, 1052, 782, 84, 46, seed=24)
    # midground trees leaning in over the trail
    tree(img, 356, 952, 410, lean=0.7, dark=0.22, seed=31)
    tree(img, 1286, 966, 430, lean=-0.7, dark=0.22, seed=32)

    pebbles(img)
    scrub(img, 95, 980, 1600, seed=7)

    # hero trees: the pair leaning toward each other over the path
    tree(img, 176, 1346, 1060, lean=0.9, dark=0.0, seed=51)
    tree(img, 1446, 1330, 1080, lean=-0.9, dark=0.0, seed=52)

    # foreground boulder clusters, cropped by the frame corners
    boulder(img, 84, 1396, 330, 215, seed=41)
    boulder(img, 330, 1486, 300, 190, seed=42)
    boulder(img, 1532, 1378, 340, 222, seed=43)
    boulder(img, 1290, 1500, 310, 196, seed=44)
    boulder(img, 60, 1620, 380, 230, seed=45)
    boulder(img, 1560, 1630, 390, 235, seed=46)

    breath_ring(img, 882, 742)

    # foreground scrub silhouettes along the bottom edge
    scrub(img, 60, 1460, 1610, seed=8)

    # vignette
    yy, xx = np.mgrid[0:S, 0:S]
    dist = np.sqrt(((xx - S / 2) / (S * 0.72)) ** 2 + ((yy - S / 2) / (S * 0.72)) ** 2)
    vig = np.clip(1 - 0.42 * np.clip(dist - 0.55, 0, None) ** 1.6, 0.45, 1)
    arr = np.asarray(img.convert("RGB")).astype(float) * vig[:, :, None]

    # film grain, seeded
    noise = np.random.default_rng(SEED).normal(0, 5.2, (S, S, 1))
    arr = np.clip(arr + noise, 0, 255).astype(np.uint8)

    out = Image.fromarray(arr).resize((OUT, OUT), Image.LANCZOS)
    dest = Path(__file__).with_name("cover.jpg")
    out.save(dest, quality=92)
    print(f"wrote {dest} {out.size[0]}x{out.size[1]}")


if __name__ == "__main__":
    main()
