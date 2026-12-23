"""Float Clasp the wire cat across Hourglass Bloom's dreaming desktop lake.

Every window, ripple, creature and tiling is a closed-form function of picture
time, so a seek and a sequential visit to the same instant paint one picture.
Members bend geometry through slow phrase envelopes; light levels never follow
the score, and the wallpaper travels in hue while its lightness holds.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from ..color import hue_rotate_oklch, linear, mix
from ..draw import lines, points, segments, smoothstep
from ..scene import Frame, Movement, Scene

PALETTE = ("#0f3b3f", "#2f5d62", "#c9bfa5", "#1d2a6b", "#8a63c9", "#c3d94e")
PIANO, BANJO, GUITAR = "Juniper Pell", "Rook Halliday", "Marlo Fennick"
WASHBOARD, BOX, BASS = "Tansy Burl", "Ossie Crane", "Dorrie Mudd"


@dataclass(frozen=True, slots=True)
class Chapter:
    """One cue's palette, window flow, tiling and the props around Clasp."""

    slug: str
    palette: tuple[str, ...]
    axis: str
    flow: int
    windows: int
    symmetry: int
    bloom: float
    horizon: float
    clasp: tuple[float, int]
    props: frozenset[str]


def _chapter(slug, palette, axis, flow, windows, symmetry, bloom, horizon, clasp, props):
    return Chapter(
        slug, palette, axis, flow, windows, symmetry, bloom, horizon, clasp, frozenset(props)
    )


CHAPTERS = (
    _chapter(
        "cast-off-at-first-light",
        ("#123c45", "#3f6f73", "#d2c3a1", "#22306e", "#a070c8", "#e0c870"),
        "horizontal",
        1,
        4,
        6,
        0.16,
        0.12,
        (-0.45, 1),
        ("sun", "trotline", "fish"),
    ),
    _chapter(
        "clear-sky-slack-line",
        ("#1d5a6a", "#5d8f96", "#d8cfb4", "#1f3a80", "#7a6ad6", "#c8e05a"),
        "vertical",
        -1,
        5,
        8,
        0.14,
        0.22,
        (0.05, -1),
        ("sun", "trotline", "fish"),
    ),
    _chapter(
        "the-bait-shop-waltz",
        ("#2a3a3c", "#566a5e", "#cdb894", "#2b2f66", "#9a5fb8", "#d6cf5a"),
        "orbital",
        1,
        5,
        3,
        0.18,
        0.42,
        (0.4, -1),
        ("shop",),
    ),
    _chapter(
        "drizzle-on-the-tackle-box",
        ("#1c3134", "#45605f", "#b9b3a0", "#26345e", "#7d6aa8", "#a9c46a"),
        "vertical",
        1,
        4,
        5,
        0.12,
        0.06,
        (-0.2, 1),
        ("rain", "toads"),
    ),
    _chapter(
        "thunder-under-the-rain-fly",
        ("#0c1a24", "#24404a", "#a9a38e", "#1a2150", "#6b54a8", "#b8cf62"),
        "depth",
        1,
        3,
        4,
        0.1,
        0.24,
        (0.4, -1),
        ("rain", "storm", "tent"),
    ),
    _chapter(
        "dont-lick-the-toad",
        ("#123a3a", "#3a6a55", "#cfc29e", "#2a2178", "#b05cc8", "#c6e04a"),
        "radial",
        1,
        6,
        10,
        0.36,
        0.18,
        (-0.55, 1),
        ("bigtoad", "toads"),
    ),
    _chapter(
        "fog-on-the-far-shore",
        ("#334a4c", "#6b8080", "#c4c0b0", "#3a4470", "#8c7aa8", "#b9c98a"),
        "depth",
        1,
        3,
        7,
        0.1,
        0.02,
        (0.1, 1),
        ("fog", "trotline"),
    ),
    _chapter(
        "the-heron-wants-your-spot",
        ("#17484f", "#4c7c76", "#d4c8a8", "#203472", "#8f68c4", "#cbe060"),
        "horizontal",
        -1,
        4,
        6,
        0.15,
        0.16,
        (-0.35, 1),
        ("heron", "trotline"),
    ),
    _chapter(
        "old-whiskerjaw",
        ("#0e2a2c", "#2e4c46", "#bfb08c", "#1c2a5c", "#7c5aa0", "#a8c050"),
        "diagonal",
        1,
        3,
        9,
        0.16,
        -0.22,
        (0.0, 1),
        ("catfish", "trotline"),
    ),
    _chapter(
        "gusts-across-the-cove",
        ("#1a4a5a", "#55858c", "#d0c7ad", "#233a78", "#8466cc", "#c2dc56"),
        "diagonal",
        -1,
        6,
        7,
        0.15,
        0.1,
        (0.3, -1),
        ("wind",),
    ),
    _chapter(
        "sardines-by-the-campfire",
        ("#1c2630", "#4a4a44", "#d3bd92", "#28305e", "#a2629e", "#e0b45a"),
        "radial",
        1,
        5,
        12,
        0.2,
        0.06,
        (0.5, -1),
        ("fire",),
    ),
    _chapter(
        "lantern-low-line-out",
        ("#0a1a22", "#1f3a40", "#b8ad90", "#18204a", "#6a52a0", "#d8c46a"),
        "orbital",
        -1,
        4,
        8,
        0.12,
        0.2,
        (-0.25, 1),
        ("lantern", "stars", "trotline"),
    ),
)
# The Quiet Buoy follows the same wire cat through three longer, distinct crossings.
CHAPTERS += (
    _chapter(
        "pin-on-the-water",
        ("#123c45", "#3f6f73", "#d2c3a1", "#22306e", "#a070c8", "#c3d94e"),
        "horizontal",
        1,
        4,
        6,
        0.19,
        0.18,
        (-0.48, 1),
        ("trotline", "fish"),
    ),
    _chapter(
        "folded-shore-waltz",
        ("#183b43", "#486a68", "#d0c09e", "#273568", "#9972b9", "#c7d45d"),
        "orbital",
        1,
        5,
        8,
        0.24,
        0.31,
        (0.22, -1),
        ("heron", "shop"),
    ),
    _chapter(
        "seven-steps-to-the-bank",
        ("#143b42", "#42675d", "#cbbb99", "#293471", "#946bb5", "#c2d75d"),
        "vertical",
        1,
        7,
        7,
        0.23,
        0.24,
        (-0.35, 1),
        ("bigtoad", "toads"),
    ),
)

SCENES = tuple(chapter.slug for chapter in CHAPTERS)


def _superellipse(cx, cy, a, b, start, turns, count, power=5.0):
    angle = start + np.linspace(0, 2 * np.pi * turns, count)
    c, s = np.cos(angle), np.sin(angle)
    x = cx + a * np.sign(c) * np.abs(c) ** (2 / power)
    y = cy + b * np.sign(s) * np.abs(s) ** (2 / power)
    return x, y


def _clasp_path() -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return Clasp's single wire, tip to chin, and each vertex's tail share.

    Units: body length one, facing +x, y downward. Two paperclip loops make the
    body, one hook makes the tail and one sharp fold makes each ear.
    """
    t = np.linspace(0, 1, 14)
    tail_x, tail_y = -0.5 - 0.2 * t, -0.04 - 0.34 * t**0.8
    hook = np.linspace(np.pi, 2.3 * np.pi, 14)
    hook_x, hook_y = -0.64 + 0.06 * np.cos(hook), -0.38 + 0.06 * np.sin(hook)
    tail = (
        np.concatenate((hook_x[::-1], tail_x[::-1])),
        np.concatenate((hook_y[::-1], tail_y[::-1])),
    )
    share = np.concatenate((np.ones(14), t[::-1]))
    outer = _superellipse(0, 0, 0.5, 0.17, np.pi, 1.0, 64)
    inner = _superellipse(0.05, 0, 0.36, 0.095, np.pi, -0.75, 40)
    neck = np.array([0.05, 0.22, 0.36, 0.41]), np.array([-0.095, -0.13, -0.22, -0.33])
    phi = 0.75 * np.pi + np.linspace(0, 2 * np.pi, 110)
    ears = sum(
        np.clip(1 - np.abs(np.angle(np.exp(1j * (phi - centre)))) / 0.24, 0, None)
        for centre in (1.5 * np.pi - 0.55, 1.5 * np.pi + 0.55)
    )
    radius = 0.13 + 0.12 * ears
    head = 0.5 + radius * np.cos(phi), -0.42 + radius * np.sin(phi)
    parts = (tail, outer, inner, neck, head)
    x = np.concatenate([part[0] for part in parts])
    y = np.concatenate([part[1] for part in parts])
    shares = np.concatenate((share, np.zeros(len(x) - len(share))))
    return x.astype(np.float32), y.astype(np.float32), shares.astype(np.float32)


CLASP = _clasp_path()


class HourglassBloomScene(Scene):
    """Paint a beveled desktop, a breathing tiling and Clasp on a leaking lake.

    Layers, back to front: Lumen Teasel's mirrored wallpaper and the lake, Bevel
    Marsh's drifting windows and icons, then Pip Ferrule's single-line figures.
    """

    def __init__(self, movement: Movement, *, colors=None):
        super().__init__(movement)
        own = movement.scene in SCENES
        self.index = SCENES.index(movement.scene) if own else movement.index % len(CHAPTERS)
        self.chapter = CHAPTERS[self.index]
        if colors is None or own:
            colors = tuple(linear(color) for color in self.chapter.palette)
        self.colors = tuple(np.asarray(color, dtype=np.float32) for color in colors)
        bg, mid, primary, secondary = self.colors[:4]
        self.light = np.minimum(primary * 1.5 + 0.04, 1).astype(np.float32)
        self.dark = (primary * 0.22).astype(np.float32)
        self.idle = mix(secondary, mid, 0.65)
        self.idle_end = mix(mid, primary, 0.35)
        self.glass = mix(bg, mid, 0.3) * 0.85
        self.water = mix(bg, mid, 0.45) * 0.8
        # Layout constants are fixed per chapter so every player paints the same world.
        rng = np.random.default_rng(6000 + self.index)
        self.layout = rng.random((self.chapter.windows, 6))
        self.stars = rng.random((48, 3))
        self.reeds = rng.random((14, 3))
        bpm = movement.bpm or 120
        self.phrase = 16 * 60 / bpm
        self._shape = None

    # Canvas -----------------------------------------------------------------------
    def resize(self, surface) -> None:
        """Cache the sky, water, far shore and drawing layers for a canvas size."""
        self._shape = surface.rgb.shape
        self._layer = surface.layer()
        self._halo = surface.layer()
        bg, mid = self.colors[:2]
        horizon = self.chapter.horizon
        surface.gradient(bg, mix(bg, mid, 0.8), mid=mix(bg, mid, 0.4), mid_at=0.45)
        water = smoothstep(horizon - 0.004, horizon + 0.02, surface.v)
        depth = np.clip((surface.v - horizon) / max(0.2, 1 - horizon), 0, 1)
        surface.cover(water * (0.72 + 0.2 * depth), self.water)
        self._base = surface.rgb.copy()
        self._above = (1 - water).astype(np.float32)
        u = surface.u
        hills = horizon - 0.035 - 0.03 * np.sin(2.6 * u + self.index) - 0.018 * np.sin(7.3 * u)
        self._hills = (smoothstep(hills - 0.006, hills + 0.006, surface.v) * self._above).astype(
            np.float32
        )

    def _box(self, surface, x0, x1, y0, y1):
        j0 = max(0, int((x0 + surface.half_w) / surface.dx))
        j1 = min(surface.w, math.ceil((x1 + surface.half_w) / surface.dx) + 1)
        i0 = max(0, int((y0 + 1) / surface.dy))
        i1 = min(surface.h, math.ceil((y1 + 1) / surface.dy) + 1)
        if j0 >= j1 or i0 >= i1:
            return None
        return slice(i0, i1), slice(j0, j1)

    @staticmethod
    def _over(view, alpha, color) -> None:
        view += (np.asarray(color, np.float32) - view) * np.clip(alpha, 0, 1)[..., None]

    def _blob(self, surface, cx, cy, rx, ry, alpha, color, *, soft=None) -> None:
        """Cover a soft ellipse inside its own bounding box only."""
        edge = (soft or surface.dx) / min(rx, ry)
        wx, wy = rx * (1 + edge) + surface.dx, ry * (1 + edge) + surface.dy
        box = self._box(surface, cx - wx, cx + wx, cy - wy, cy + wy)
        if box is None or alpha <= 0:
            return
        x = (surface.u[box] - cx) / rx
        y = (surface.v[box] - cy) / ry
        coverage = smoothstep(1 + edge, 1 - edge, np.hypot(x, y))
        self._over(surface.rgb[box], coverage * alpha, color)

    def _stroke(
        self, surface, x, y, color, *, alpha=1.0, weight=1.0, closed=False, halo=0.0, thick=True
    ):
        """Draw a wire one or two sub-pixels thick, optionally over a dark halo.

        Offset copies share one lines call, so a halo costs a single splat pass.
        """
        x, y = np.asarray(x, np.float32), np.asarray(y, np.float32)
        if halo:
            ox = np.array([-1, 1, 0, 0, 1], np.float32)[:, None] * surface.dx * 1.4
            oy = np.array([0, 0, -1, 1, 1], np.float32)[:, None] * surface.dy * 1.4
            self._halo.fill(0)
            lines(surface, self._halo, x + ox, y + oy, weight, closed=closed)
            surface.cover(np.minimum(self._halo, 1) * halo * alpha, self.dark)
        ox = np.array([0, 0.7, 0] if thick else [0], np.float32)[:, None] * surface.dx
        oy = np.array([0, 0, 0.7] if thick else [0], np.float32)[:, None] * surface.dy
        self._layer.fill(0)
        lines(surface, self._layer, x + ox, y + oy, weight, closed=closed)
        surface.cover(np.minimum(self._layer, 1) * alpha, color)

    @staticmethod
    def _signal(frame: Frame, part: str, gain: float = 0.12) -> float:
        """Return a seekable slow-attack phrase envelope, zero when motion is still."""
        if not frame.energy or frame.score is None:
            return 0.0
        notes = frame.score.recent(part, frame.t, 12)
        if not len(notes):
            return 0.0
        age = frame.t - notes["onset"]
        shape = (1 - np.exp(-age / 0.65)) * np.exp(-age / 2.3)
        return float(np.tanh(np.sum(notes["vel"] * shape) * gain))

    # Lumen Teasel ------------------------------------------------------------------
    def _centre(self, surface, tau):
        chapter = self.chapter
        if "sun" in chapter.props:
            return self._sun(surface, tau)[:2]
        if "bigtoad" in chapter.props:
            return 0.25 * surface.half_w, chapter.horizon - 0.02
        if "fire" in chapter.props:
            return -0.35 * surface.half_w, chapter.horizon + 0.32
        return 0.0, chapter.horizon - 0.5

    def _wallpaper(self, surface, tau, piano, banjo):
        chapter = self.chapter
        cx, cy = self._centre(surface, tau)
        x, y = surface.coarse(3)
        dx, dy = x - cx, y - cy
        radius = np.hypot(dx, dy)
        angle = np.arctan2(dy, dx)
        wedge = 2 * np.pi / chapter.symmetry
        # A new phrase from the piano turns the tiling a few degrees, never its light.
        turn = 0.011 * tau + 0.22 * piano + self.index
        folded = np.abs(np.mod(angle + turn, wedge) - wedge / 2)
        px, py = radius * np.cos(folded), radius * np.sin(folded)
        petals = np.cos(8 * px - 0.21 * tau) * np.cos(11 * py + 0.13 * tau)
        petals += 0.6 * np.cos((13 + 2 * banjo) * radius - 0.33 * tau)
        field = surface.upsample((0.5 + 0.5 * np.tanh(1.6 * petals)).astype(np.float32))
        ridges = surface.upsample(np.exp(-((petals / 0.2) ** 2)).astype(np.float32))
        return field, ridges

    def _paint_wallpaper(self, surface, field, ridges, tint):
        bloom = self.chapter.bloom
        reach = self._above + 0.3 * (1 - self._above)
        surface.cover(bloom * field * reach, tint)
        surface.cover(bloom * 0.55 * ridges * reach, self.colors[5] * 0.7)

    def _sun(self, surface, tau):
        chapter = self.chapter
        if self.index == 0:
            return -0.55 * surface.half_w, chapter.horizon - 0.12 - 0.0011 * tau, 0.17
        return 0.55 * surface.half_w, -0.62, 0.13

    # Bevel Marsh -------------------------------------------------------------------
    def _window(self, surface, field, cx, cy, w, h, angle, alpha, focus, *, chrome=True):
        """Paint one beveled window: shadow, frame, bevel, title bar and glass."""
        reach = math.hypot(w, h) + 0.06
        box = self._box(surface, cx - reach, cx + reach + 0.05, cy - reach, cy + reach + 0.05)
        if box is None or alpha <= 0.004:
            return
        view = surface.rgb[box]
        u, v = surface.u[box] - cx, surface.v[box] - cy
        c, s = math.cos(angle), math.sin(angle)
        x, y = u * c + v * s, v * c - u * s
        soft = surface.dx * 0.75
        bevel = max(0.016, surface.dx * 1.3)
        sx, sy = np.abs(x - 0.03), np.abs(y - 0.035)
        shadow = smoothstep(w, w - 0.03, sx) * smoothstep(h, h - 0.03, sy)
        self._over(view, shadow * 0.4 * alpha, self.dark * 0.5)
        ax, ay = np.abs(x), np.abs(y)
        inside = smoothstep(w, w - soft, ax) * smoothstep(h, h - soft, ay) * alpha
        self._over(view, inside, self.colors[2])
        light = np.maximum(
            smoothstep(-w + bevel, -w + bevel - soft, x),
            smoothstep(-h + bevel, -h + bevel - soft, y),
        )
        dark = np.maximum(
            smoothstep(w - bevel, w - bevel + soft, x), smoothstep(h - bevel, h - bevel + soft, y)
        )
        self._over(view, inside * light, self.light)
        self._over(view, inside * dark, self.dark)
        if not chrome:
            return
        inset = w - 1.6 * bevel
        top = -h + 1.6 * bevel
        bar_h = max(0.05, 0.22 * h)
        bar = smoothstep(top - soft, top, y) * smoothstep(top + bar_h, top + bar_h - soft, y)
        bar *= smoothstep(inset, inset - soft, ax) * inside
        ramp = np.clip((x + w) / (2 * w), 0, 1)[..., None]
        left = mix(self.idle, self.colors[3], focus)
        right = mix(self.idle_end, self.colors[4], focus)
        self._over(view, bar, left * (1 - ramp) + right * ramp)
        button_x = inset - bar_h * 0.6
        button = np.maximum(np.abs(x - button_x), np.abs(y - top - bar_h / 2))
        self._over(view, smoothstep(bar_h * 0.34, bar_h * 0.34 - soft, button) * inside, self.light)
        pane_top = top + bar_h + bevel
        pane = smoothstep(pane_top - soft, pane_top, y)
        pane *= smoothstep(h - 2 * bevel, h - 2 * bevel - soft, y)
        pane *= smoothstep(w - 2 * bevel, w - 2 * bevel - soft, ax) * inside
        self._over(view, pane * 0.86, self.glass)
        self._over(view, pane * field[box] * 0.62, self.tint)
        # The glass is sunken: shadow on its top and left, light on its bottom right.
        rim_top = smoothstep(pane_top + bevel, pane_top, y)
        rim_left = smoothstep(-w + 3 * bevel, -w + 2 * bevel, x)
        self._over(view, pane * np.maximum(rim_top, rim_left) * 0.8, self.dark)

    def _window_states(self, surface, tau, piano):
        """Return (depth, cx, cy, w, h, angle, alpha) for each drifting window."""
        chapter = self.chapter
        half = surface.half_w
        horizon = chapter.horizon
        cycle = 150.0
        states = []
        centre = self._centre(surface, tau)
        for k, (phase, lane, size_w, size_h, speed, tilt) in enumerate(self.layout):
            q = (phase + tau / cycle * (0.8 + 0.4 * speed)) % 1
            scale, alpha = 1.0, 1.0
            if chapter.axis == "horizontal":
                cx = chapter.flow * (-half - 0.6 + q * (2 * half + 1.2))
                cy = -0.8 + (horizon - 0.32 + 0.8) * lane
            elif chapter.axis == "vertical":
                travel = -1.45 + q * 2.95
                cy = travel if chapter.flow > 0 else -travel
                cx = (-0.85 + 1.7 * lane) * half
            elif chapter.axis == "diagonal":
                cx = chapter.flow * (-half - 0.6 + q * (2 * half + 1.2))
                cy = -1.4 + q * 2.1 + 0.5 * (lane - 0.5)
            elif chapter.axis == "orbital":
                theta = 2 * np.pi * (phase + chapter.flow * tau / (cycle * 0.8))
                radius = 0.5 + 0.35 * lane
                cx = radius * 1.35 * math.cos(theta)
                cy = horizon - 0.62 + radius * 0.42 * math.sin(theta)
                scale = 0.82 + 0.18 * math.sin(theta)
            elif chapter.axis == "radial":
                theta = 2 * np.pi * (k + 0.4 * phase) / len(self.layout)
                cx = centre[0] + 1.5 * half * q * math.cos(theta)
                cy = centre[1] + 1.25 * q * math.sin(theta) - 0.2 * q
                scale = 0.3 + 0.85 * q
                alpha = float(smoothstep(0, 0.15, q) * (1 - smoothstep(0.72, 0.98, q)))
            else:
                scale = 0.25 + 1.5 * q * q
                cx = (lane - 0.5) * half * (0.4 + 1.5 * q)
                cy = horizon - 0.42 + (speed - 0.5) * 0.5 * q - 0.15 * q
                alpha = float(smoothstep(0, 0.2, q) * (1 - smoothstep(0.7, 0.95, q)))
            angle = 0.03 * math.sin(tau * 0.09 + k) + 0.05 * piano * (tilt - 0.5)
            cy -= 0.025 * piano * (0.5 + 0.5 * math.sin(k * 1.7))
            w = (0.2 + 0.14 * size_w) * scale
            h = (0.13 + 0.09 * size_h) * scale
            states.append((scale, cx, cy, w, h, angle, alpha))
        return sorted(states, key=lambda state: state[0])

    def _focus(self, tau, count) -> np.ndarray:
        """Move focus to the next window each four-bar phrase, over a quarter phrase."""
        position = tau / self.phrase
        current = int(position) % count
        ramp = float(smoothstep(0, 0.25, position % 1))
        weights = np.zeros(count, dtype=np.float32)
        weights[current] += ramp
        weights[(current - 1) % count] += 1 - ramp
        return weights

    def _icons(self, surface, tau, washboard, field):
        half = surface.half_w
        for k in range(3):
            hop = 0.035 * washboard * (0.5 + 0.5 * math.sin(k * 2.1 + tau * 0.6))
            cx = -half + 0.14
            cy = -0.78 + 0.22 * k - hop
            self._window(surface, field, cx, cy, 0.05, 0.05, 0.0, 1.0, 0.0, chrome=False)
            self._blob(
                surface, cx, cy, 0.022, 0.022, 0.9, (self.colors[4], self.colors[5], self.tint)[k]
            )

    def _hourglass(self, surface, tau, box_signal):
        half = surface.half_w
        horizon = self.chapter.horizon
        cx = 0.62 * half * math.sin(tau * 0.031 + self.index)
        cy = -0.5 + (horizon + 0.2) * 0.35 * math.sin(tau * 0.047 + 1.3 * self.index)
        turn = math.pi * (math.floor(tau / 14) + float(smoothstep(0, 1.6, tau % 14)))
        turn += 0.35 * box_signal
        a, b = 0.05, 0.075
        shape_x = np.array([-a, a, 0.006, a, -a, -0.006])
        shape_y = np.array([-b, -b, 0, b, b, 0])
        c, s = math.cos(turn), math.sin(turn)
        x = cx + shape_x * c - shape_y * s
        y = cy + shape_x * s + shape_y * c
        self._stroke(surface, x, y, self.light, weight=1.2, closed=True, halo=0.7)
        fill = (tau % 14) / 14
        sand_y = b * (0.62 - 0.25 * fill)
        self._blob(
            surface,
            cx - sand_y * s,
            cy + sand_y * c,
            0.018,
            0.012 + 0.008 * fill,
            0.85,
            self.colors[5],
        )

    # Pip Ferrule -------------------------------------------------------------------
    def _swell(self, x, tau, bass):
        return (0.008 + 0.014 * bass) * np.sin(tau * 0.9 + np.asarray(x) * 3.1)

    def _ripples(self, surface, tau, bass):
        horizon = self.chapter.horizon
        count = 9
        s = (np.arange(count) / count + tau / 45) % 1
        line_y = horizon + (1.03 - horizon) * s**1.7
        x = np.linspace(-surface.half_w, surface.half_w, 72)
        amplitude = (0.004 + 0.02 * s) * (1 + 1.4 * bass)
        y = line_y[:, None] + amplitude[:, None] * np.sin(
            x[None, :] * (9 - 5 * s[:, None]) + tau * 0.4 + np.arange(count)[:, None] * 1.7
        )
        fade = smoothstep(0, 0.12, s) * (1 - smoothstep(0.8, 1, s))
        dashes = smoothstep(
            0.25,
            0.6,
            0.5 + 0.5 * np.cos(x[None, :] * 3.3 + np.arange(count)[:, None] * 2.1 - tau * 0.05),
        )
        self._layer.fill(0)
        lines(surface, self._layer, np.broadcast_to(x, y.shape), y, 0.55 * fade[:, None] * dashes)
        surface.cover(np.minimum(self._layer, 1) * 0.55, mix(self.colors[1], self.colors[2], 0.4))

    def _clasp(self, surface, tau, bass, banjo, guitar):
        """Float Clasp on a slab of window, rocked by the bass and tail-swayed by guitar."""
        chapter = self.chapter
        home, facing = chapter.clasp
        half = surface.half_w
        cx = home * half + 0.12 * math.sin(tau * 0.013 + self.index)
        water = chapter.horizon + 0.3 + 0.18 * (1 - chapter.horizon)
        if "shop" in chapter.props:
            water = chapter.horizon + 0.22
        cy = water + float(self._swell(cx, tau, bass))
        rock = 0.06 * math.sin(tau * 0.7 + self.index) + 0.12 * bass * math.sin(tau * 0.5)
        size = 0.5
        # The raft is a dark slab of title bar with one lit edge, so the wire reads on it.
        raft_x = cx + np.array([-0.3, 0.3]) * size
        self._blob(surface, cx, cy + 0.03, 0.34 * size, 0.035, 0.95, self.colors[3])
        self._stroke(surface, raft_x, np.full(2, cy + 0.005), self.colors[2], weight=1.0)
        x, y, share = CLASP
        sway = (0.08 + 0.12 * guitar) * math.sin(tau * 0.8)
        x = x + share * sway * (1 + 0.3 * math.sin(tau * 1.1))
        y = y - share * 0.04 * guitar
        x, y = x * facing * size, y * size
        c, s = math.cos(rock), math.sin(rock)
        px = cx + x * c - (y - 0.06) * s
        py = cy - 0.04 + x * s + (y - 0.06) * c
        self._stroke(surface, px, py, self.light, weight=1.2, halo=0.85, thick=False)
        # Whiskers fan with the banjo; an eye dot keeps the head readable at small sizes.
        head_x, head_y = cx + facing * 0.5 * size, cy - 0.04 + (-0.42 - 0.06) * size
        spread = 0.18 + 0.25 * banjo
        angles = np.array([-spread, 0, spread]) + 0.04 * math.sin(tau * 1.3)
        wx0 = np.full(3, head_x + facing * 0.09 * size)
        wy0 = np.full(3, head_y + 0.04 * size)
        wx1 = wx0 + facing * 0.12 * np.cos(angles)
        wy1 = wy0 + 0.12 * np.sin(angles)
        self._layer.fill(0)
        segments(surface, self._layer, wx0, wy0, wx1, wy1, 1.0)
        surface.cover(np.minimum(self._layer, 1) * 0.85, self.light)
        self._blob(
            surface,
            head_x + facing * 0.03 * size,
            head_y - 0.02 * size,
            0.012,
            0.012,
            1.0,
            self.colors[5],
        )
        return cx, cy

    def _trotline(self, surface, tau, start, bass, guitar, banjo):
        """Stretch the trotline from Clasp's raft to a far stake, with bobbers riding it."""
        half = surface.half_w
        x0, y0 = start
        x1 = half + 0.05 if x0 < 0.3 * half else -half - 0.05
        y1 = self.chapter.horizon + 0.12
        q = np.linspace(0, 1, 80)
        x = x0 + (x1 - x0) * q
        sag = (0.05 + 0.04 * guitar) * np.sin(np.pi * q)
        y = y0 + (y1 - y0) * q + sag + self._swell(x, tau, bass) * q
        self._stroke(
            surface, x, y, mix(self.colors[2], self.colors[1], 0.3), alpha=0.75, weight=0.8
        )
        for k, at in enumerate((0.22, 0.42, 0.62, 0.82)):
            bob = 0.01 * math.sin(tau * 1.2 + k * 1.9) * (1 + 1.5 * banjo)
            bx = float(np.interp(at, q, x))
            by = float(np.interp(at, q, y)) + bob
            self._blob(surface, bx, by - 0.012, 0.022, 0.017, 1.0, self.colors[5])
            self._blob(surface, bx, by + 0.006, 0.022, 0.01, 1.0, self.light)

    def _fish(self, surface, tau):
        horizon = self.chapter.horizon
        for k in range(2):
            period, duration = 17.0 + 4 * k, 2.8
            phase = (tau / period + 0.37 * k) % 1
            s = phase * period / duration
            if s >= 1:
                continue
            x0 = (0.1 + 0.4 * k) * surface.half_w * (-1 if k else 1)
            fx = x0 + 0.3 * s
            fy = horizon + 0.18 - 0.2 * math.sin(math.pi * s)
            tangent = math.atan2(-0.2 * math.pi * math.cos(math.pi * s), 0.3)
            body = np.linspace(0, 2 * np.pi, 24)
            local_x = np.concatenate((0.06 * np.cos(body), [-0.06, -0.1, -0.1, -0.06]))
            local_y = np.concatenate((0.022 * np.sin(body), [0, -0.03, 0.03, 0]))
            c, sn = math.cos(tangent), math.sin(tangent)
            x = fx + local_x * c - local_y * sn
            y = fy + local_x * sn + local_y * c
            alpha = float(math.sin(math.pi * s) ** 0.6)
            self._stroke(surface, x, y, self.colors[4], alpha=alpha, weight=1.0, halo=0.5)

    def _toad(self, surface, cx, cy, size, throat, tau):
        """Draw a toad on a lily pad: one dome line, two eye loops, a breathing throat."""
        self._blob(
            surface,
            cx,
            cy + 0.02 * size / 0.1,
            1.6 * size,
            0.45 * size,
            0.85,
            mix(self.colors[1], self.colors[5], 0.35),
        )
        arc = np.linspace(np.pi, 2 * np.pi, 30)
        dome_x = cx + size * np.cos(arc)
        dome_y = cy + 0.7 * size * np.sin(arc)
        belly = np.linspace(0, np.pi, 18)
        belly_x = cx + size * np.cos(belly)
        belly_y = cy + (0.18 + 0.22 * throat) * size * np.sin(belly)
        x = np.concatenate((dome_x, belly_x))
        y = np.concatenate((dome_y, belly_y))
        self._stroke(surface, x, y, self.colors[5], weight=1.1, closed=True, halo=0.6)
        loop = np.linspace(0, 2 * np.pi, 12)
        for side in (-1, 1):
            ex = cx + side * 0.45 * size + 0.17 * size * np.cos(loop)
            ey = cy - 0.62 * size + 0.17 * size * np.sin(loop)
            self._stroke(surface, ex, ey, self.colors[5], weight=1.0, closed=True)

    def _heron(self, surface, tau, guitar):
        """Stalk a one-line heron from the right shore toward Clasp's spot."""
        horizon = self.chapter.horizon
        half = surface.half_w
        fx = 0.9 * half - 0.0042 * tau
        ground = horizon + 0.36
        step = math.sin(tau * 0.9)
        legs_x = np.array([fx - 0.05 + 0.03 * step, fx, fx + 0.04 - 0.03 * step])
        legs_y = np.array([ground, ground - 0.2, ground])
        body = np.linspace(0, 2 * np.pi, 26)
        body_x = fx + 0.02 + 0.11 * np.cos(body)
        body_y = ground - 0.26 + 0.05 * np.sin(body)
        neck = np.linspace(0, 1, 16)
        lean = 0.04 * math.sin(tau * 0.25) + 0.05 * guitar
        neck_x = fx - 0.08 - 0.05 * np.sin(neck * np.pi * 1.5) - lean * neck
        neck_y = ground - 0.28 - 0.26 * neck
        beak_x = np.array([neck_x[-1], neck_x[-1] - 0.13, neck_x[-1]])
        beak_y = np.array([neck_y[-1], neck_y[-1] + 0.03, neck_y[-1] + 0.02])
        color = mix(self.colors[2], self.colors[3], 0.25)
        self._stroke(surface, legs_x, legs_y, color, weight=1.0, halo=0.6)
        self._stroke(surface, body_x, body_y, color, weight=1.0, closed=True, halo=0.6)
        self._stroke(surface, neck_x, neck_y, color, weight=1.0, halo=0.6)
        self._stroke(surface, beak_x, beak_y, self.colors[5], weight=1.0)

    def _catfish(self, surface, tau, bass):
        """Circle Old Whiskerjaw below the surface, barbels swaying with the bass."""
        horizon = self.chapter.horizon
        theta = tau * 0.035
        cx = 0.45 * surface.half_w * math.cos(theta)
        cy = horizon + 0.62 + 0.1 * math.sin(theta)
        facing = -1 if math.sin(theta) > 0 else 1
        facing_blend = float(np.clip(-math.sin(theta) * 4, -1, 1))
        body = np.linspace(0, 2 * np.pi, 40)
        x = cx + 0.32 * np.cos(body) * facing_blend
        y = cy + 0.08 * np.sin(body) * (1 + 0.3 * np.cos(body))
        tail_x = cx - facing_blend * np.array([0.3, 0.44, 0.44, 0.3])
        tail_y = cy + np.array([0, -0.07, 0.07, 0])
        color = mix(self.colors[4], self.colors[0], 0.45)
        self._stroke(surface, x, y, color, alpha=0.8, weight=1.0, closed=True)
        self._stroke(surface, tail_x, tail_y, color, alpha=0.8, weight=1.0)
        q = np.linspace(0, 1, 14)
        for side in (-1, 1):
            bx = cx + facing_blend * (0.3 + 0.2 * q)
            by = (
                cy
                + side * (0.02 + 0.06 * q)
                + (0.02 + 0.04 * bass) * np.sin(q * 5 + tau * 0.7 + side)
            )
            self._stroke(surface, bx, by, self.colors[5], alpha=0.8, weight=0.9)
        del facing

    def _rain(self, surface, tau, heavy):
        count = 90 if heavy else 55
        k = np.arange(count)
        seed_x = (k * 0.6180339) % 1
        seed_y = (k * 0.7548777) % 1
        speed = 0.45 + 0.25 * ((k * 0.3247) % 1)
        x = -surface.half_w + 2 * surface.half_w * ((seed_x + tau * 0.004) % 1)
        y = -1.15 + 2.3 * ((seed_y + tau * speed / 2.3) % 1)
        length = 0.07 if heavy else 0.05
        self._layer.fill(0)
        segments(surface, self._layer, x, y, x - 0.012, y + length, 0.7)
        surface.cover(
            np.minimum(self._layer, 1) * (0.32 if heavy else 0.24),
            mix(self.colors[2], self.colors[1], 0.3),
        )

    def _storm(self, surface, tau):
        """Light a forked bolt with a slow two-second rise; it never flashes."""
        cycle = tau % 23
        glow = float(smoothstep(0, 2.5, cycle) * (1 - smoothstep(2.5, 7.5, cycle)))
        if glow <= 0.002:
            return
        base = math.floor(tau / 23)
        offset = ((base * 0.6180339) % 1 - 0.5) * surface.half_w
        q = np.linspace(0, 1, 9)
        x = offset + 0.06 * np.sin(q * 17 + base) + 0.12 * q
        y = -1 + (self.chapter.horizon + 0.9) * q
        self._stroke(surface, x, y, self.colors[5] * 0.85, alpha=0.45 * glow, weight=1.0)
        self._stroke(
            surface,
            x[4:7] + np.array([0, 0.08, 0.15]),
            y[4:7],
            self.colors[5] * 0.85,
            alpha=0.3 * glow,
            weight=0.8,
        )

    def _tent(self, surface):
        horizon = self.chapter.horizon
        cx, ground = -0.45 * surface.half_w, horizon + 0.42
        x = cx + np.array([-0.26, 0, 0.26, -0.26])
        y = ground - np.array([0, 0.28, 0, 0])
        self._blob(surface, cx, ground - 0.07, 0.07, 0.06, 0.55, self.colors[5] * 0.75, soft=0.05)
        self._stroke(surface, x, y, self.light, weight=1.1, halo=0.7)
        self._stroke(
            surface,
            cx + np.array([0, -0.06, 0]),
            ground - np.array([0.28, 0, 0]),
            self.light,
            weight=0.9,
        )
        fly_x = cx + np.array([-0.34, 0, 0.34])
        fly_y = ground - np.array([0.05, 0.34, 0.05])
        self._stroke(surface, fly_x, fly_y, self.colors[4], weight=1.0)

    def _fog(self, surface, tau):
        x, y = surface.coarse(3)
        horizon = self.chapter.horizon
        band = np.exp(-(((y - horizon + 0.05) / 0.42) ** 2))
        drift = 0.5 + 0.5 * np.sin(2.7 * x - 0.035 * tau + 2 * np.sin(1.3 * y + 0.02 * tau))
        drift *= 0.5 + 0.5 * np.sin(1.1 * x + 0.021 * tau + 1.7)
        surface.cover(
            surface.upsample((band * (0.25 + 0.35 * drift)).astype(np.float32)),
            mix(self.colors[1], self.colors[2], 0.45),
        )

    def _wind(self, surface, tau, guitar):
        q = np.linspace(0, 1, 40)
        self._layer.fill(0)
        for k in range(5):
            phase = (tau / 9 + k * 0.23) % 1
            x0 = surface.half_w * (1.2 - 2.6 * phase)
            y0 = -0.9 + 0.22 * k
            x = x0 - 0.7 * q
            y = y0 + 0.25 * q + 0.03 * np.sin(q * 8 + tau * 0.5 + k)
            weight = 0.5 * np.sin(np.pi * q) * math.sin(math.pi * phase)
            lines(surface, self._layer, x, y, weight)
        surface.cover(np.minimum(self._layer, 1) * 0.45, self.light)
        self._reeds(surface, tau, guitar, gust=0.3)

    def _reeds(self, surface, tau, guitar, gust=0.0):
        half = surface.half_w
        k = self.reeds
        side = np.where(np.arange(len(k)) % 2, 1, -1)
        base_x = side * (half - 0.05 - 0.35 * k[:, 0])
        base_y = np.full(len(k), 1.02)
        height = 0.22 + 0.25 * k[:, 1]
        bend = (0.05 + gust) * np.sin(tau * 0.5 + k[:, 2] * 6) + 0.04 * guitar - gust * 0.6
        tip_x = base_x + bend * height
        tip_y = base_y - height
        self._layer.fill(0)
        segments(surface, self._layer, base_x, base_y, tip_x, tip_y, 1.3)
        surface.cover(
            np.minimum(self._layer, 1) * 0.85, mix(self.colors[1], self.colors[5], 0.3) * 0.7
        )
        heads = k[:, 1] > 0.45
        for x, y in zip(tip_x[heads], tip_y[heads], strict=True):
            self._blob(surface, float(x), float(y) + 0.03, 0.012, 0.035, 0.9, self.colors[2] * 0.55)

    def _fire(self, surface, tau, washboard):
        horizon = self.chapter.horizon
        cx, ground = -0.35 * surface.half_w, horizon + 0.42
        self._blob(surface, cx, ground - 0.08, 0.3, 0.22, 0.16, self.colors[5], soft=0.18)
        sway = 0.012 * math.sin(tau * 0.7) + 0.01 * washboard
        self._blob(surface, cx + sway, ground - 0.09, 0.07, 0.12, 0.9, self.colors[5])
        self._blob(surface, cx + 1.6 * sway, ground - 0.07, 0.035, 0.07, 0.9, self.light)
        logs_x0 = cx + np.array([-0.13, 0.13])
        logs_x1 = cx + np.array([0.11, -0.11])
        self._layer.fill(0)
        segments(
            surface,
            self._layer,
            logs_x0,
            np.full(2, ground),
            logs_x1,
            np.full(2, ground - 0.05),
            2.2,
        )
        surface.cover(np.minimum(self._layer, 1), self.dark * 2)
        k = np.arange(16)
        life = (tau / 6 + k / 16) % 1
        sx = cx + 0.05 * np.sin(k * 2.4 + life * 6) + 0.1 * life * np.sin(k)
        sy = ground - 0.15 - 0.6 * life
        self._layer.fill(0)
        points(surface, self._layer, sx, sy, 1.3 * np.sin(np.pi * life))
        surface.cover(np.minimum(self._layer, 1) * 0.8, self.colors[5])

    def _lantern(self, surface, tau, washboard):
        horizon = self.chapter.horizon
        cx = -0.62 * surface.half_w
        top = horizon - 0.25
        self._blob(surface, cx + 0.12, top + 0.12, 0.26, 0.24, 0.18, self.colors[5], soft=0.2)
        self._stroke(
            surface,
            np.array([cx, cx, cx + 0.12]),
            np.array([horizon + 0.5, top, top]),
            self.light,
            weight=1.2,
            halo=0.6,
        )
        swing = 0.04 * math.sin(tau * 0.6) + 0.02 * washboard
        self._window(
            surface,
            None,
            cx + 0.12 + swing * 0.2,
            top + 0.09,
            0.04,
            0.055,
            swing,
            1.0,
            0.0,
            chrome=False,
        )
        self._blob(surface, cx + 0.12 + swing * 0.2, top + 0.09, 0.02, 0.03, 0.95, self.colors[5])

    def _stars(self, surface, tau):
        theta = 2 * np.pi * self.stars[:, 0] + 0.004 * tau
        radius = 0.25 + 1.3 * self.stars[:, 1]
        pole_x, pole_y = 0.4 * surface.half_w, -1.0
        x = pole_x + radius * np.cos(theta) * 1.2
        y = pole_y + radius * np.sin(theta) * 0.7
        visible = (y < self.chapter.horizon - 0.05).astype(np.float32)
        self._layer.fill(0)
        points(surface, self._layer, x, y, visible * (0.6 + 0.6 * self.stars[:, 2]))
        surface.cover(np.minimum(self._layer, 1) * 0.85, self.light)

    def _shop(self, surface, field):
        half = surface.half_w
        self._window(surface, field, 0.0, -0.42, 0.88 * half, 0.5, 0.0, 1.0, 1.0)
        shelf_y = np.array([-0.2, 0.0])
        self._layer.fill(0)
        segments(
            surface,
            self._layer,
            np.full(2, -0.8 * half),
            shelf_y,
            np.full(2, 0.8 * half),
            shelf_y,
            1.4,
        )
        surface.cover(np.minimum(self._layer, 1) * 0.8, self.light)
        for k in range(7):
            x = (-0.7 + 0.23 * k) * half
            for row, y in enumerate(shelf_y):
                if (k + row) % 3 == 2:
                    continue
                self._blob(
                    surface,
                    x,
                    y - 0.045,
                    0.03,
                    0.04,
                    0.9,
                    (self.colors[4], self.colors[5], self.light)[(k + row) % 3],
                )

    # Frame ---------------------------------------------------------------------------
    def render(self, surface, frame: Frame) -> None:
        """Paint the whole deterministic picture with score-driven geometry only."""
        if self._shape != surface.rgb.shape:
            self.resize(surface)
        chapter, tau = self.chapter, frame.tau
        piano = self._signal(frame, PIANO)
        banjo = self._signal(frame, BANJO)
        guitar = self._signal(frame, GUITAR)
        washboard = self._signal(frame, WASHBOARD)
        box = self._signal(frame, BOX)
        bass = self._signal(frame, BASS)
        surface.rgb[:] = self._base
        self.tint = hue_rotate_oklch(self.colors[4], 0.55 * math.sin(tau * 0.021 + self.index))
        if "sun" in chapter.props:
            sx, sy, radius = self._sun(surface, tau)
            self._blob(
                surface, sx, sy, radius * 1.9, radius * 1.9, 0.18, self.colors[5], soft=radius
            )
            self._blob(surface, sx, sy, radius, radius, 0.75, self.colors[5])
        field, ridges = self._wallpaper(surface, tau, piano, banjo)
        self._paint_wallpaper(surface, field, ridges, self.tint)
        if "stars" in chapter.props:
            self._stars(surface, tau)
        surface.cover(self._hills * 0.92, self.colors[1] * 0.5)
        self._ripples(surface, tau, bass)
        if "catfish" in chapter.props:
            self._catfish(surface, tau, bass)
        if "shop" in chapter.props:
            self._shop(surface, field)
        states = self._window_states(surface, tau, piano)
        focus = self._focus(tau, len(states))
        for index, (_, cx, cy, w, h, angle, alpha) in enumerate(states):
            self._window(surface, field, cx, cy, w, h, angle, alpha, float(focus[index]))
        if "tent" in chapter.props:
            self._tent(surface)
        if "fire" in chapter.props:
            self._fire(surface, tau, washboard)
        if "lantern" in chapter.props:
            self._lantern(surface, tau, washboard)
        if "storm" in chapter.props:
            self._storm(surface, tau)
        if "fish" in chapter.props:
            self._fish(surface, tau)
        if "toads" in chapter.props:
            for k, (at, size) in enumerate(((0.55, 0.05), (0.78, 0.04), (-0.8, 0.045))):
                cy = chapter.horizon + 0.2 + 0.1 * k
                cx = at * surface.half_w
                throat = washboard * (0.5 + 0.5 * math.sin(tau * 0.8 + k))
                self._toad(surface, cx, cy + float(self._swell(cx, tau, bass)), size, throat, tau)
        if "bigtoad" in chapter.props:
            cx, cy = self._centre(surface, tau)
            self._toad(surface, cx, cy + 0.14, 0.2, washboard, tau)
        if "heron" in chapter.props:
            self._heron(surface, tau, guitar)
        raft = self._clasp(surface, tau, bass, banjo, guitar)
        if "trotline" in chapter.props:
            self._trotline(
                surface, tau, (raft[0] + 0.2 * chapter.clasp[1], raft[1]), bass, guitar, banjo
            )
        if "rain" in chapter.props:
            self._rain(surface, tau, "storm" in chapter.props)
        if "fog" in chapter.props:
            self._fog(surface, tau)
        if "wind" in chapter.props:
            self._wind(surface, tau, guitar)
        elif "shop" not in chapter.props:
            self._reeds(surface, tau, guitar)
        self._icons(surface, tau, washboard, field)
        self._hourglass(surface, tau, box)


def build_scene(movement: Movement) -> Scene:
    """Build one known cue, failing visibly for an unknown scene identifier."""
    if movement.scene not in SCENES:
        raise ValueError(f"unknown Tin Pail Hepcats scene: {movement.scene}")
    return HourglassBloomScene(movement)
