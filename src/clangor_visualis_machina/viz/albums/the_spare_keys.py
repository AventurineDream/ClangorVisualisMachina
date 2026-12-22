"""The Carbon Parade. Six cut-paper theatres for a passing melody."""

from math import pi, sin

import numpy as np

from ..scene import Scene
from .spare_figures import draw

PALETTES = {
    1: (
        (25, 18, 42),
        (73, 44, 80),
        (237, 101, 89),
        (153, 117, 170),
        (95, 206, 189),
        (255, 228, 160),
    ),
    2: (
        (10, 23, 50),
        (29, 60, 92),
        (56, 187, 194),
        (95, 118, 197),
        (247, 94, 102),
        (255, 222, 153),
    ),
    3: (
        (17, 29, 45),
        (42, 64, 81),
        (242, 162, 74),
        (91, 161, 173),
        (243, 107, 128),
        (255, 235, 189),
    ),
    4: (
        (28, 17, 38),
        (71, 41, 77),
        (221, 83, 107),
        (110, 119, 185),
        (86, 200, 198),
        (255, 221, 171),
    ),
    5: (
        (21, 28, 41),
        (42, 65, 72),
        (239, 163, 62),
        (84, 165, 147),
        (245, 110, 83),
        (254, 235, 173),
    ),
    6: (
        (29, 20, 49),
        (72, 43, 93),
        (240, 103, 97),
        (149, 113, 191),
        (102, 215, 185),
        (255, 230, 163),
    ),
}

# Bars, head rotation, and Open duet from the performance charts.
CHARTS = (
    (128, 4, "IVORMC", "OM", "S8 A32 B24 C16 D24 O32 E24 F24"),
    (152, 4, "RCVMIO", "RC", "A32 C24 B32 O48 D32 E32 F24"),
    (96, 3, "MOIVCR", "VI", "S16 A24 B24 D24 C16 O32 E24 F24"),
    (112, 4, "CRMIVO", "CV", "S8 B24 A24 O32 C16 D24 E16 F24"),
    (144, 3, "OVCMRI", "MR", "S16 A40 B32 C32 O48 D40 E40 F40"),
    (136, 4, "VIROCM", "IO", "S8 A32 B24 D32 C24 O32 E24 F24"),
)
NAMES = {
    s[0]: s
    for s in (
        "Iris Current",
        "Vera Rosin",
        "Olin Reed",
        "Rook Halliday",
        "Mira Fern",
        "Calder Mallet",
    )
}
LINEAR = np.where(
    (v := np.arange(256) / 255.0) <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4
).astype("f")


def speaker(track, t):
    """Identify the featured player at a score time, including both Open solos."""
    bpm, meter, rotation, duet, chart = CHARTS[track - 1]
    bar = t * bpm / (60 * meter)
    for token in chart.split():
        length = int(token[1:])
        if bar < length:
            section = token[0]
            if section == "O":
                return NAMES[duet[int(bar >= length / 2)]]
            if section in "ADBEF":
                return NAMES[rotation[("ADBEF".index(section) + int(bar // 4)) % 6]]
            break
        bar -= length
    return None


def pressure(track, frame):
    """Blend scored gestures across the handoff for one second."""
    if not frame.score or not frame.energy:
        return 0.0
    # A soft attack, fading through the exchange even after a rest.
    result = 0.0
    seen = set()
    for t in (frame.t, frame.t - 0.95):
        name = speaker(track, max(0, t))
        if not name or name in seen:
            continue
        seen.add(name)
        for note in frame.score.recent(name, frame.t, 1.0):
            onset = float(note["onset"])
            if speaker(track, onset + 0.00001) == name:
                age = frame.t - onset
                result = max(result, float(note["vel"]) * sin(pi * age) ** 2)
    return result


class Theatre(Scene):
    """Layer printed scenery, a score trace and two impressions of the heron."""

    def resize(self, surface):
        """Cache paper, palette indices and six stationary bow profiles."""
        self.x = (surface.u[:1] / surface.half_w + 1) * 0.5
        self.y = (surface.v[:, :1] + 1) * 0.5
        self.page = np.empty(surface.rgb.shape, np.uint8)
        self.index = np.empty(surface.rgb.shape[:2], np.uint8)
        self.track = self.movement.index + 1
        self.colors = PALETTES[self.track]
        self.palette = np.asarray(self.colors, np.uint8)
        self.bows = np.exp(
            -(((self.x - np.linspace(0.12, 0.88, 6, dtype=np.float32)[:, None]) / 0.056) ** 2)
        )

    def render(self, surface, frame):
        """Rebuild the paper theatre at this picture and score time."""
        n = self.track
        x, y = self.x, self.y
        t = frame.tau
        p = pressure(n, frame)
        a = self.index
        a.fill(0)
        pen = max(0.009, 0.64 / surface.h)
        if n == 1:
            # Perforated ticket with an upturned dog-ear.
            h = y + 0.21 * x - 0.13 + 0.09 * p * x**4
            edge = 0.74 + 0.014 * np.sin(100 * h)
            card = (h > 0.26) & (h < 0.78) & (x > 0.06) & (x < edge + 0.18)
            a[card] = 1
            a[card & ((h < 0.31) | (h > 0.73))] = 2
            a[card & (abs(x - edge) < 0.008)] = 0
            a[
                card & (x > 0.80) & (x < 0.875) & (h > 0.37) & (h < 0.67) & ((x * 139 % 1) < 0.52)
            ] = 3
            a[card & (h - x < -0.48)] = 4
            line = 0.78 - 0.21 * x + 0.018 * np.sin(53 * x)
            cx, cy = 0.39, 0.46
        elif n == 2:
            step = np.floor(8 * x)
            h = y + 0.096 * step + 0.07 * p * x
            a[(h > 0.98) & (h < 1.22)] = 1
            a[(h > 0.98) & (h < 1.02)] = 2
            a[(h > 1.02) & (h < 1.22) & (8 * x % 1 > 0.87)] = 3
            line = 0.90 - 0.76 * x + 0.055 * abs((8 * x % 1) - 0.5)
            cx, cy = 0.48, 0.39
        elif n == 3:
            dx = (x - 0.52) * 2.22
            roof = 0.46 - 0.40 * np.sqrt(np.maximum(0, 1 - dx**2)) - 0.07 * p * (1 - dx**2)
            rim = 0.42 - 0.07 * abs(np.cos(2.5 * pi * dx))
            canopy = (y > roof) & (y < rim)
            a[canopy] = 2
            a[canopy & (np.sin(5 * pi * dx / (0.65 + y)) > 0)] = 3
            a[(abs(x - 0.52) < 0.008) & (y > 0.34) & (y < 0.83)] = 4
            a[(abs(np.hypot((x - 0.47) * 1.7, y - 0.83) - 0.085) < pen) & (y > 0.82)] = 4
            line = roof + 0.055
            cx, cy = 0.68, 0.63
        elif n == 4:
            gap = abs(x - 0.43)
            h = y + 0.53 * gap - 0.08 * p * gap
            a[(h > 0.81) & (gap > 0.09)] = 1
            a[(h > 0.81) & (h < 0.86) & (gap > 0.09)] = 2
            a[(h > 0.89) & (h < 0.92) & (gap > 0.09) & ((gap * 19 % 1) < 0.7)] = 3
            a[(abs(y - 0.16 - 0.53 * gap) < pen) & (gap > 0.09)] = 3
            line = 0.78 - 0.53 * gap
            cx, cy = 0.71, 0.365
        elif n == 5:
            for u, v, r in ((0.08, 0.22, 0.26), (0.81, 0.72, 0.42), (0.34, 0.91, 0.22)):
                dx = (x - u) * 1.72
                dy = y - v
                angle = np.arctan2(dy, dx)
                d = np.hypot(dx, dy) / r + 0.05 * p * np.cos(6 * angle)
                a[d < 1] = 1
                a[(d < 1) & (d > 0.94)] = 2
                a[(d < 0.89) & (d > 0.77) & (np.cos(28 * angle) > 0)] = 3
                a[d < 0.42 + 0.16 * np.cos(6 * angle)] = 2
                a[d < 0.17] = 0
            line = 0.65 + 0.11 * np.sin(4 * pi * x)
            cx, cy = 0.425, 0.37
        else:
            dx = (x - 0.53) * 1.72
            r = np.hypot(dx, y - 0.39)
            hole = (r < 0.33) | ((y > 0.44) & (abs(dx) < 0.29 * y))
            a[(r < 0.54) & ~hole] = 1
            a[(abs(r - 0.47) < 0.021) & ~hole] = 2
            a[(abs(r - 0.41) < 0.027) & ~hole & (np.cos(24 * np.arctan2(y - 0.39, dx)) > 0.1)] = 3
            a[(abs(abs(dx) - 0.29 * y - 0.025 - 0.04 * p * y) < 0.02) & (y > 0.69)] = 2
            line = 0.65 + 0.13 * np.sin(2 * pi * x)
            a[abs(r - 0.35) < pen] = 4
            cx, cy = 0.53, 0.415
        if frame.score and frame.energy:
            for name, bow in zip(sorted(NAMES.values()), self.bows, strict=True):
                recent = frame.score.recent(name, frame.t, 0.8)
                weight = max(
                    (
                        note["vel"] * sin(pi * (frame.t - note["onset"]) / 0.8) ** 2
                        for note in recent
                    ),
                    default=0.0,
                )
                line = line - 0.11 * weight * bow
        line = line + 0.06 * p * np.sin(2 * pi * x)
        a[(abs(y - line) < pen) & (x > 0.045) & (x < 0.955)] = 4
        np.take(self.palette, a, axis=0, out=self.page)
        bpm, meter, *_ = CHARTS[n - 1]
        span = 240 * meter / bpm
        phase = t / span
        drift = 0.042 * sin(pi * phase)
        draw(
            self.page,
            n,
            cx - 0.13 + drift,
            cy + 0.03,
            0.53,
            (int(phase) * span - (0.25 + 0.25 * (int(phase) % 6)) * 60 / bpm)
            if phase >= 1
            else 0.0,
            0.0,
            self.colors,
            ghost=True,
        )
        draw(self.page, n, cx + drift, cy - 0.038 * p, 0.53, t, p, self.colors)
        surface.rgb[:] = LINEAR[self.page]


def build_scene(movement):
    """Create a paper theatre for a Spare Keys track."""
    return Theatre(movement)
