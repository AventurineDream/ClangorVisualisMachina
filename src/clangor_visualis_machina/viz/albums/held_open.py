"""Instrument Apron's four moving impressions of a threshold."""

from math import cos, pi, sin, tanh

import numpy as np
from PIL import Image, ImageDraw

from ..color import linear
from ..scene import Frame, Movement, Scene
from ..surface import Surface

_KEYS = ("latch", "vestibule", "pressure", "weatherstrip")
# Positions are shared ink roles: paper, ruled marks, block, shadow, copper, bone, pale marks.
_INKS = (
    ("#102a29", "#315150", "#478375", "#366257", "#c67d51", "#bdb690", "#92ac93"),
    ("#102a29", "#345450", "#577a65", "#353f3a", "#b98c56", "#c8b394", "#9db491"),
    ("#102a29", "#335350", "#39776c", "#30605c", "#b77e53", "#c1b48b", "#90b6a6"),
    ("#102a29", "#354f45", "#568577", "#39594a", "#c38257", "#c4b38e", "#a3b18a"),
)


class _Plate:
    """Draw full ink impressions at two or more samples per terminal subpixel."""

    def __init__(self, surface: Surface, paper: Image.Image | None = None):
        self.sx = surface.w / (2 * surface.half_w)
        self.sy = surface.h / 2
        self.fit = min(1.0, surface.half_w / 1.59)
        self.scale = max(2, 2 * round(76 / min(surface.w, surface.h)))
        self.cx = surface.w * self.scale / 2
        self.cy = surface.h * self.scale / 2
        if paper is None:
            self.image = Image.new("L", (surface.w * self.scale, surface.h * self.scale))
        else:
            self.image = paper.copy()
        self.pen = ImageDraw.Draw(self.image)

    def points(self, points):
        """Transform centered plate coordinates (usually within ±1.5 and ±0.9)."""
        return [
            (
                self.cx + x * self.sx * self.fit * self.scale,
                self.cy + y * self.sy * self.fit * self.scale,
            )
            for x, y in points
        ]

    def line(self, ink, width, *points):
        """Engrave a continuous stroke."""
        width_px = round(width * self.sy * self.fit * self.scale)
        self.pen.line(self.points(points), fill=ink, width=max(1, width_px), joint="curve")

    def block(self, ink, *points):
        """Print a solid color region."""
        self.pen.polygon(self.points(points), fill=ink)

    def box(self, ink, x0, y0, x1, y1):
        """Print a rectangle with horizontal and vertical edges."""
        self.pen.rectangle(self.points(((x0, y0), (x1, y1))), fill=ink)

    def dot(self, ink, x, y, rx, ry=None):
        """Print an oval mark."""
        ry = rx if ry is None else ry
        self.pen.ellipse(self.points(((x - rx, y - ry), (x + rx, y + ry))), fill=ink)

    def rules(self, index):
        """Etch the untouched paper around the four diagrams."""
        self.line(1, 0.018, (-1.47, -0.79), (-0.52, -0.79))
        self.line(1, 0.018, (0.54, 0.79), (1.47, 0.79))
        for i in range(13):
            x = -1.47 + 0.073 * i
            self.line(1, 0.014, (x, -0.79), (x, -0.83 - (0.025 if i % 4 == 0 else 0)))
        for i in range(index + 1):
            x = 1.44 - 0.076 * i
            self.box(2, x - 0.022, -0.83, x + 0.022, -0.76)
        for x, y in ((-1.47, 0.79), (1.47, -0.79)):
            self.line(1, 0.019, (x - 0.04, y), (x + 0.04, y))
            self.line(1, 0.019, (x, y - 0.045), (x, y + 0.045))


def _latch(plate, strike, air, phase, _progress):
    """A sideways throw travels between scoring marks and a separate strike plate."""
    shear = 0.035 * sin(phase)
    plate.block(3, (-1.40, -0.48), (-0.33, -0.64), (-0.33, 0.48), (-1.40, 0.62))
    plate.block(2, (-1.24, -0.43), (-0.40, -0.55), (-0.40, 0.44), (-1.24, 0.56))
    plate.block(3, (0.49, -0.56), (1.37, -0.42), (1.37, 0.55), (0.49, 0.45))
    plate.block(2, (0.57, -0.48), (1.26, -0.36), (1.26, 0.46), (0.57, 0.37))
    for i in range(8):
        x = -1.24 + i * 0.095
        plate.line(1, 0.014, (x, 0.46 - i * 0.014), (x + 0.08, 0.35 - i * 0.014))
        x = 0.59 + i * 0.092
        plate.line(1, 0.014, (x, -0.39 + i * 0.014), (x + 0.08, -0.27 + i * 0.014))
    plate.box(5, 0.52, -0.20, 0.83, 0.21)
    plate.box(0, 0.49, -0.126, 0.73, 0.126)
    plate.box(3, -1.05, -0.23, -0.42, 0.22)
    for x in (-0.96, -0.84, -0.72):
        plate.dot(6, x, -0.31, 0.029)
    tip = 0.19 + 0.35 * strike + 0.13 * sin(phase)
    plate.block(4, (-0.82, -0.125), (tip, -0.125), (tip + 0.105, 0), (tip, 0.126), (-0.82, 0.126))
    plate.line(5, 0.026, (-0.76, -0.077), (tip - 0.03, -0.077))
    for side in (-1, 1):
        y = side * (0.24 + 0.12 * air)
        plate.line(6, 0.024, (-0.29, y + shear), (-0.06, y), (0.34, y - shear))


def _vestibule(plate, strike, air, phase, progress):
    """Nested frames slide apart to leave a passage through their foreshortened bays."""
    offset = 0.11 * sin(phase) + 0.11 * air
    throat = 0.38 + 0.12 * cos(2 * pi * (progress - 0.63))
    for i in range(7):
        y = 0.15 + i * 0.088
        plate.line(1, 0.02, (-1.37 + i * 0.065, y), (1.46 - i * 0.03, y))
    for i in range(5, -1, -1):
        x = -0.50 + 0.213 * i + 0.08 * strike * sin(1.35 * i + phase)
        w = 0.82 - 0.101 * i + 0.15 * throat
        top = -0.63 + 0.075 * i + i * offset * 0.12
        bottom = 0.55 - 0.041 * i - i * offset * 0.10
        lean = 0.12 + 0.045 * i * air
        face = (2, 4, 5, 2, 4, 6)[i]
        outer = ((x - w, top), (x + w, top + lean), (x + w, bottom), (x - w, bottom - lean))
        inner = (
            (x - w + 0.14, top + 0.11),
            (x + w - 0.09, top + lean + 0.10),
            (x + w - 0.09, bottom - 0.08),
            (x - w + 0.14, bottom - lean - 0.07),
        )
        for edge in range(4):
            next_edge = (edge + 1) % 4
            plate.block(3, outer[edge], outer[next_edge], inner[next_edge], inner[edge])
        plate.line(face, 0.065, (x - w, bottom - lean), (x - w, top), (x + w, top + lean))
        plate.line(face, 0.04, (x + w, top + lean), (x + w, bottom), (x - w, bottom - lean))
    for i in range(5):
        x = 0.13 + i * 0.21
        y = 0.67 - i * 0.043 + 0.023 * sin(phase + i)
        plate.line(6, 0.025, (x, y), (x + 0.11, y - 0.047))


def _pressure(plate, strike, air, phase, progress):
    """Unequal contour intervals drift around a center just off the ruled crosshair."""
    plate.line(1, 0.02, (-1.38, 0.04), (1.39, 0.04))
    plate.line(1, 0.02, (0.10, -0.70), (0.10, 0.71))
    wide = 1.0 + 0.12 * air + 0.09 * sin(2 * pi * progress)
    tilt = 0.12 * sin(phase)
    for i in range(12):
        radius = 0.14 + 0.095 * i
        center = -0.19 + 0.035 * i + 0.15 * air
        points = []
        for j in range(65):
            theta = j * 2 * pi / 64
            ripple = 1 + 0.10 * cos(3 * theta + phase + i * 0.18) + 0.035 * strike * sin(2 * theta)
            x = center + radius * wide * ripple * cos(theta)
            y = radius * 0.49 * ripple * sin(theta) + x * tilt
            points.append((x, y))
        ink = (6, 2, 2, 4)[i % 4]
        plate.line(ink, 0.022 if ink != 4 else 0.044, *points)
    x = 0.16 + 0.07 * sin(phase) + 0.2 * air
    plate.dot(5, x, -0.016, 0.036)
    for x in (-1.39, 1.38):
        for j in range(-7, 8):
            y = j * 0.093
            plate.line(1, 0.018, (x - 0.03, y), (x + 0.03, y))


def _weatherstrip(plate, strike, air, phase, progress):
    """A pair of cut seals compress toward a narrow horizontal opening."""
    approach = 0.15 * strike + 0.09 * cos(phase) + 0.10 * (progress - 0.5)
    lift = 0.19 * air + 0.10 * sin(2 * pi * (progress - 0.45))
    for side in (-1, 1):
        # Mirror the seam lips but shift their joints along the sill.
        x = 0.145 * side
        y = 0.35 - approach + lift * side
        plate.block(
            3,
            (-1.41, side * 0.69),
            (1.41, side * 0.69),
            (1.41, side * 0.44),
            (0.62 + x, side * 0.39),
            (0.04 + x, side * y),
            (-0.73 + x, side * 0.46),
            (-1.41, side * 0.43),
        )
        plate.line(
            2,
            0.108,
            (-1.40, side * 0.47),
            (-0.73 + x, side * 0.50),
            (0.04 + x, side * (y + 0.025)),
            (0.62 + x, side * 0.44),
            (1.39, side * 0.49),
        )
        for i in range(24):
            hatch_x = -1.35 + i * 0.115
            plate.line(1, 0.026, (hatch_x, side * 0.65), (hatch_x + 0.078, side * 0.55))
        plate.block(
            4 if side == -1 else 6,
            (-0.87 + x, side * 0.43),
            (-0.36 + x, side * 0.24),
            (0.13 + x, side * (y - 0.07)),
            (0.71 + x, side * 0.38),
            (0.16 + x, side * y),
            (-0.44 + x, side * 0.33),
        )
    for i in range(11):
        x = -1.23 + i * 0.245 + (0.25 * air + 0.12 * sin(phase)) * (1 - i / 14)
        plate.line(5 if i % 3 == 1 else 1, 0.023, (x, 0.0), (x + 0.11, 0.0))


_PAINTERS = (_latch, _vestibule, _pressure, _weatherstrip)
_STRIKES = (
    (("Cairn", ("keyway", "spring", "slide")),),
    (("Cairn", ("frame",)), ("Mica", ("glass", "tile"))),
    (("Cairn", ("seal",)), ("Mica", ("plate",))),
    (("Cairn", ("frame",)), ("Mica", ("glass", "tile"))),
)
_BREATHS = (
    (("Mica", ("weight", "plate")),),
    (("Cairn", ("air",)), ("Mica", ("thumb",))),
    (("Cairn", ("inlet", "outlet", "light")), ("Mica", ("floor",))),
    (("Cairn", ("air",)), ("Mica", ("thumb",))),
)


def _envelope(frame, triggers, window):
    """Lift and release a shape with zero displacement at both ends of each event."""
    if frame.score is None:
        return 0.0
    total = 0.0
    for owner, voices in triggers:
        indices = [
            frame.score.voices.index(voice) for voice in voices if voice in frame.score.voices
        ]
        for hit in frame.score.recent(owner, frame.t, window):
            if hit["voice"] in indices:
                age = (frame.t - float(hit["onset"])) / window
                total += float(hit["vel"]) * sin(pi * age) ** 2
    return tanh(total)


class ThresholdScene(Scene):
    """Print a ruled moving diagram directly into CVM's linear-light canvas."""

    def __init__(self, movement: Movement):
        super().__init__(movement)
        self.index = _KEYS.index(movement.scene)
        self.inks = np.array([linear(color) for color in _INKS[self.index]], dtype=np.float32)
        self.paper = None

    def resize(self, surface: Surface):
        """Cache the engraved markings that remain fixed during playback."""
        plate = _Plate(surface)
        plate.rules(self.index)
        self.paper = plate.image

    def render(self, surface: Surface, frame: Frame):
        """Map score envelopes to geometry while keeping paper and ink colors fixed."""
        if self.paper is None:
            self.resize(surface)
        plate = _Plate(surface, self.paper)
        strike = _envelope(frame, _STRIKES[self.index], (0.55, 0.72, 1.65, 0.85)[self.index])
        air = _envelope(frame, _BREATHS[self.index], 2.3)
        phase = frame.tau * (0.39 + 0.06 * self.index)
        _PAINTERS[self.index](plate, strike, air, phase, frame.progress * frame.energy)
        ink = self.inks[np.asarray(plate.image)]
        if plate.scale == 2:
            surface.rgb[:] = (
                ink[::2, ::2] + ink[1::2, ::2] + ink[::2, 1::2] + ink[1::2, 1::2]
            ) * 0.25
        else:
            samples = (surface.h, plate.scale, surface.w, plate.scale, 3)
            surface.rgb[:] = ink.reshape(samples).mean(axis=(1, 3))


def build_scene(movement: Movement) -> ThresholdScene:
    """Build the specified threshold impression."""
    return ThresholdScene(movement)
