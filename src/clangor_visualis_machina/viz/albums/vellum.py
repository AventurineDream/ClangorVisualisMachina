"""Paint Coupon Seance A-04 as a soft-color rave lightshow on worn paper.

V-02 (Silt Index and Nerve Current) meets the commission's visual direction: thick
contorting stain pressure bodies and unpainted paper voids from Silt, separate
score-driven currents and fractures per voice from Nerve, repainted in pastel prism
cones, orbital ribbons, radial fans, and a depth corridor over rag paper. Colors cycle
between palette roles and geometry travels at score speed in full motion; reduced
motion travels less far, and still holds the deterministic frame at the captured
instant. Bold block-letter stamps name the structural hinges. Audio and score move
geometry and hue, never luminance in beat-synchronized flashes.
"""

from __future__ import annotations

import math

import numpy as np

from ..color import linear, mix, shade
from ..draw import lines, points, segments, smoothstep
from ..scene import Frame, Movement, Scene
from ..surface import Surface

_DEFAULT_PALETTE = ("#e8dec8", "#b89f82", "#e07a68", "#64b6a4", "#9e7cc8", "#e8b856")
_BASS, _KEYS, _ETHER, _VIOLIN, _BOWED = range(5)
_PARTS = ("bass", "keys", "ether", "violin", "bowed")
_SMOOTH_S = 0.45
_QUIET = {"Chant", "Reliquary", "Ison", "Bell", "Hemiola", "GongOut", "Kotekan", "Intro"}

# 5x7 block-letter glyphs for the stamped phrases (rows top to bottom).
_GLYPHS = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "10101", "01010"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    " ": ("00000",) * 7,
}

# scene -> (section, delay s, duration s, phrase, center x, center y)
_STAMPS = {
    "vellum-pan-yard": (
        ("Lift", 0.0, 6.0, "GENUFLECT ON THE AND OF TWO", 0.55, -0.55),
        ("Solo1", 0.0, 6.0, "THE ABBOT BOUGHT A BASS AMP", 0.55, -0.55),
    ),
    "kopanitsa-parchment-wheel": (
        ("B1", 0.0, 7.5, "ELEVEN EIGHTHS NO BRAKES", -1.05, -0.5),
        ("Ison", 0.0, 8.0, "HOLD THE DRONE UNTIL IT BENDS", -1.05, -0.5),
    ),
    "radial-subfloor-papyrus": (
        ("Bell", 8.0, 8.0, "SUBWOOFER PAPYRUS", 0.75, 0.62),
        ("TranceBembe", 0.0, 8.0, "THREE AGAINST FOUR WINS", 0.75, 0.62),
    ),
    "manila-gong-corridor": (
        ("Batucada", 0.0, 8.0, "FIVE LEGS ON THE DANCEFLOOR", 0.0, -0.68),
        ("GongOut", 0.0, 12.0, "RETURN ALL GONGS BEFORE DAWN", 0.0, -0.68),
    ),
}


class _Vellum(Scene):
    """Own one movement's paper, stain material, smoothed voices, and held pixels."""

    CENTER = (0.0, 0.0)

    def __init__(self, movement: Movement):
        super().__init__(movement)
        palette = tuple(movement.palette) if len(movement.palette) >= 6 else _DEFAULT_PALETTE
        self.paper, self.stain = linear(palette[0]), linear(palette[1])
        self.roles = [linear(c) for c in palette[2:6]]
        self.ink = shade(self.stain, lightness=0.52, chroma=1.1)
        rng = np.random.default_rng(movement.seed)
        self.phase = rng.uniform(-math.pi, math.pi, 12).astype(np.float32)
        self.q = np.linspace(-1, 1, 110, dtype=np.float32)
        self.theta = np.linspace(0, 2 * math.pi, 140, dtype=np.float32)
        self._mod = np.zeros(5, dtype=np.float32)
        self._target = np.zeros_like(self._mod)
        self._shape = None
        self._held = None

    def resize(self, surface: Surface) -> None:
        """Rebuild paper grain and center-relative fields for a canvas.

        Args:
            surface: Target with dimensions in terminal sub-pixels.
        Side effects: Invalidates held pixels; retains musical smoothing state.
        """
        self._shape = surface.rgb.shape
        self._held = None
        self._layer = surface.layer()
        self._detail = surface.layer()
        u, v = surface.u, surface.v
        grain = (
            0.96
            + 0.025 * np.sin(u * 71 + np.sin(v * 29) + self.phase[0])
            + 0.02 * np.sin(v * 113 - u * 23 + self.phase[1])
            + 0.015 * np.sin((u + v) * 47 + self.phase[2])
        ).astype(np.float32)
        self._background = (self.paper[None, None, :] * grain[..., None]).astype(np.float32)
        cx, cy = self.CENTER
        self._dx, self._dy = u - cx, v - cy
        self._r = np.hypot(self._dx, self._dy).astype(np.float32)
        self._ang = np.arctan2(self._dy, self._dx).astype(np.float32)

    def seek(self) -> None:
        """Discard held pixels and musical deformation after a discontinuous seek."""
        self._held = None
        self._mod.fill(0)

    def _signals(self, frame: Frame) -> None:
        target = self._target
        target.fill(0)
        if frame.energy:
            level = frame.levels
            target[:] = (
                level.slow_bass,
                level.mid,
                level.treble,
                level.mid * 0.7,
                level.slow_bass * 0.6,
            )
            if frame.score is not None:
                for index, part in enumerate(_PARTS):
                    target[index] = max(
                        target[index], frame.score.level(part, frame.t, decay_s=0.55)
                    )
        self._mod += (target - self._mod) * -math.expm1(-max(frame.dt, 0) / _SMOOTH_S)
        if frame.energy == 0:
            self._mod.fill(0)

    def _color(self, index: int, phase: float):
        """Cycle a palette role toward the next role as picture time travels."""
        blend = 0.5 + 0.5 * math.sin(phase * 0.32 + index * 1.7 + self.phase[index])
        mixed = mix(self.roles[index % 4], self.roles[(index + 1) % 4], blend * 0.45)
        return shade(mixed, lightness=0.9, chroma=1.45)

    def _cover(self, surface: Surface, alpha, color, strength: float = 1.0) -> None:
        surface.cover(np.clip(alpha, 0, 1) * strength, color)

    def _stroke(self, surface, x, y, color, weight=1.1, strength=0.92, closed=False) -> None:
        self._layer.fill(0)
        lines(surface, self._layer, x, y, weight, closed=closed)
        self._cover(surface, self._layer * 1.6, color, strength)

    def _segments(self, surface, x0, y0, x1, y1, color, weight=1.0, strength=0.92) -> None:
        self._layer.fill(0)
        segments(surface, self._layer, x0, y0, x1, y1, weight)
        self._cover(surface, self._layer * 1.6, color, strength)

    def _stain_body(self, surface, phase, openness, squash=0.82, radius=0.78) -> None:
        """Paint Silt's contorting stain pressure body around the scene center."""
        bass = float(self._mod[_BASS])
        wobble = (
            1
            + 0.17 * np.sin(3 * self._ang + phase * 0.45 + self.phase[3])
            + 0.1 * np.sin(7 * self._ang - phase * 0.7)
            + 0.14 * bass * np.sin(2 * self._ang + phase * 0.9)
        )
        metric = np.hypot(self._dx, self._dy / squash) / (radius * (0.72 + 0.34 * openness))
        body = smoothstep(0.06, -0.06, metric - wobble)
        self._cover(surface, body, self.stain, 0.5 + 0.2 * bass)
        rim = np.exp(-(((metric - wobble) / 0.045) ** 2))
        self._cover(surface, rim, self._color(0, phase), 0.78)

    def _cone(self, surface, apex, angle, width, color, strength) -> None:
        """Paint one rave light-cone wedge from an apex along a direction."""
        dx, dy = surface.u - apex[0], surface.v - apex[1]
        ca, sa = math.cos(angle), math.sin(angle)
        along = dx * ca + dy * sa
        perp = -dx * sa + dy * ca
        half = np.maximum(along, 0) * math.tan(max(width, 0.01)) + 0.015
        wedge = smoothstep(0.05, -0.05, np.abs(perp) - half) * smoothstep(-0.04, 0.1, along)
        falloff = np.clip(1.15 - np.hypot(dx, dy) / 3.1, 0, 1)
        self._cover(surface, wedge * falloff, color, strength)

    def _fractures(self, surface, frame, part, color, radius=1.15) -> None:
        """Notch Nerve's fracture ticks where a voice recently sounded."""
        if not frame.energy or frame.score is None:
            return
        notes = frame.score.recent(part, frame.t, 1.6)
        if not len(notes):
            return
        notes = notes[-26:]
        age = (frame.t - notes["onset"]) / 1.6
        ang = notes["midi"] * 0.61 + notes["onset"] * 0.83
        cx, cy = self.CENTER
        x = cx + radius * np.cos(ang) * (0.55 + 0.45 * age)
        y = cy + radius * 0.72 * np.sin(ang) * (0.55 + 0.45 * age)
        self._detail.fill(0)
        points(surface, self._detail, x, y, 0.9 * (1 - age) * notes["vel"])
        self._cover(surface, self._detail * 2.2, color, 0.95)

    def _stamp(self, surface: Surface, frame: Frame) -> None:
        """Stamp the hinge phrase in bold block letters for its written window."""
        if frame.section is None:
            return
        for section, delay, duration, phrase, cx, cy in _STAMPS.get(self.movement.scene, ()):
            local = frame.t - frame.section.start_s
            if frame.section.name != section or not delay <= local < delay + duration:
                continue
            fade = min(1.0, (local - delay) / 0.4, (delay + duration - local) / 0.4)
            words, lines_out, current = phrase.split(), [], ""
            for word in words:
                if len(current) + len(word) + 1 > 17 and current:
                    lines_out.append(current)
                    current = word
                else:
                    current = f"{current} {word}".strip()
            if current:
                lines_out.append(current)
            alpha = np.zeros(surface.rgb.shape[:2], dtype=np.float32)
            char_w, char_h = 0.105, 0.17
            px_x = surface.w / (2 * surface.half_w)
            px_y = surface.h / 2
            for row_i, text in enumerate(lines_out):
                width = len(text) * char_w
                x0 = cx - width / 2
                y0 = cy + (row_i - (len(lines_out) - 1) / 2) * char_h * 1.25
                for col_i, char in enumerate(text):
                    glyph = _GLYPHS.get(char, _GLYPHS[" "])
                    for gy, bits in enumerate(glyph):
                        for gx, bit in enumerate(bits):
                            if bit != "1":
                                continue
                            sx = x0 + col_i * char_w + gx * char_w / 6
                            sy = y0 - char_h / 2 + gy * char_h / 7
                            ix0 = int((sx + surface.half_w) * px_x)
                            iy0 = int((sy + 1) * px_y)
                            ix1 = max(ix0 + 1, int((sx + char_w / 7 + surface.half_w) * px_x))
                            iy1 = max(iy0 + 1, int((sy + char_h / 8 + 1) * px_y))
                            alpha[
                                max(0, iy0) : min(surface.h, iy1),
                                max(0, ix0) : min(surface.w, ix1),
                            ] = 1
            self._cover(surface, alpha, self.ink, 0.88 * max(fade, 0.0))
            return

    def _paint(self, surface, frame, phase, openness) -> None:
        raise NotImplementedError

    def render(self, surface: Surface, frame: Frame) -> None:
        """Paint a complete paper picture or replay exact held pixels.

        Args:
            surface: Mutable output canvas, rebuilt if its sub-pixel shape changed.
            frame: Audio time/score and picture tau/dt in seconds. Zero energy holds
                the deterministic frame at the captured instant; zero dt replays the
                previous complete picture exactly.
        Side effects: Updates smoothing and the private held-image cache only.
        """
        if self._shape != surface.rgb.shape:
            self.resize(surface)
        if frame.dt == 0 and self._held is not None:
            surface.rgb[:] = self._held
            return
        surface.rgb[:] = self._background
        self._signals(frame)
        phase = frame.tau if frame.energy else frame.t
        if frame.section is None:
            openness = 0.75
        elif frame.energy:
            raw = frame.section.intensity / frame.energy
            openness = float(np.clip(0.22 + raw, 0.3, 1.05))
        else:
            openness = 0.38 if frame.section.name in _QUIET else 0.95
        self._paint(surface, frame, phase, openness)
        self._stamp(surface, frame)
        if self._held is None:
            self._held = np.empty_like(surface.rgb)
        self._held[:] = surface.rgb


class _PanYard(_Vellum):
    """Diagonal prism-beams and chant filaments over a lower-left stain body."""

    CENTER = (-0.85, 0.42)

    def _paint(self, surface, frame, phase, openness):
        self._stain_body(surface, phase, openness, radius=0.92)
        apex = (-1.55, 0.78)
        sweep = -0.72 + 0.34 * math.sin(phase * 0.42) + 0.22 * float(self._mod[_KEYS])
        for i in range(4):
            angle = sweep + (i - 1.5) * 0.21 * openness
            width = (0.05 + 0.1 * openness) * (1 + 0.35 * float(self._mod[_VIOLIN]))
            self._cone(surface, apex, angle, width, self._color(i, phase), 0.68)
        # Twin bowed filaments: seafoam violin arc, umber bowed shadow.
        for offset, color, weight in (
            (0.0, self._color(1, phase), 1.25),
            (0.09, self.ink, 1.0),
        ):
            x = self.q * surface.half_w * 0.92
            y = (
                -0.28
                + offset
                + 0.34 * self.q
                + (0.05 + 0.1 * float(self._mod[_VIOLIN])) * np.sin(self.q * 5 + phase * 0.8)
            )
            self._stroke(surface, x, y, color, weight)
        self._fractures(surface, frame, "ether", self._color(2, phase), radius=1.35)


class _ParchmentWheel(_Vellum):
    """Orbital ribbons and spokes around a notched mulberry stain wheel."""

    CENTER = (0.72, 0.02)

    def _paint(self, surface, frame, phase, openness):
        cx, cy = self.CENTER
        notches = 11 if frame.section and frame.section.name.startswith("B") else 7
        bass = float(self._mod[_BASS])
        # Wheel steps one notch per bass pulse of picture time; petals contort.
        step = math.floor(phase * 2.2) * (2 * math.pi / notches)
        petal = 1 + 0.13 * np.sin(notches * (self._ang - step) + phase * 0.3)
        metric = np.hypot(self._dx, self._dy / 0.88) / (0.62 * petal * (0.8 + 0.25 * openness))
        wheel = smoothstep(0.05, -0.05, metric - 1) * smoothstep(-0.05, 0.05, metric - 0.42)
        self._cover(surface, wheel, self.stain, 0.58 + 0.18 * bass)
        rim = np.exp(-(((metric - 1) / 0.05) ** 2))
        self._cover(surface, rim, self._color(1, phase), 0.6)
        # Orbital ribbons sweeping at different radii and speeds.
        for i, (radius, speed) in enumerate(((0.78, 0.55), (0.98, -0.4), (1.18, 0.3))):
            arc = 0.5 + 0.5 * np.cos(self._ang - phase * speed - i * 2.1)
            band = np.exp(-(((self._r - radius * (0.85 + 0.2 * openness)) / 0.055) ** 2))
            self._cover(surface, band * arc**2, self._color(i, phase), 0.92)
        # Mordent spokes from the unpainted eye.
        angles = step + np.arange(notches) * 2 * math.pi / notches
        reach = 0.95 * openness + 0.2
        self._segments(
            surface,
            cx + 0.16 * np.cos(angles),
            cy + 0.14 * np.sin(angles),
            cx + reach * np.cos(angles),
            cy + reach * 0.88 * np.sin(angles),
            self._color(3, phase),
            weight=0.95,
        )
        self._fractures(surface, frame, "ether", self._color(3, phase), radius=1.05)


class _SubfloorPapyrus(_Vellum):
    """Twelve radial rave cones over a scalloped ochre stain shockwave."""

    CENTER = (-0.35, 0.05)

    def _paint(self, surface, frame, phase, openness):
        self._stain_body(surface, phase, openness, squash=0.92, radius=0.66)
        cx, cy = self.CENTER
        hemiola = frame.section is not None and frame.section.name == "Hemiola"
        spin = phase * (0.16 if hemiola else 0.3)
        # Twelve cones; in Hemiola four sky cones counter-fan against the rest.
        sector = (self._ang - spin) % (2 * math.pi / 12)
        cone = smoothstep(0.16, 0.02, np.abs(sector - math.pi / 12)) * smoothstep(
            0.12, 0.3, self._r
        )
        cone *= np.clip(1.25 - self._r / 2.4, 0, 1)
        self._cover(surface, cone, self._color(0, phase), 0.64 * openness)
        sector2 = (self._ang + spin * 0.75 + 0.26) % (2 * math.pi / 6)
        cone2 = smoothstep(0.13, 0.02, np.abs(sector2 - math.pi / 6)) * smoothstep(
            0.2, 0.42, self._r
        )
        cone2 *= np.clip(1.2 - self._r / 2.6, 0, 1)
        self._cover(surface, cone2, self._color(2, phase), 0.58 * openness)
        # Unpainted concentric rings inside the stain, magenta violin flares.
        for radius in (0.2, 0.34, 0.48):
            ring = np.exp(
                -(((self._r - radius * (0.85 + 0.3 * float(self._mod[_BASS]))) / 0.03) ** 2)
            )
            self._cover(surface, ring, self.paper, 0.65)
        flare_ang = -0.7 + 0.3 * math.sin(phase * 0.5) + 0.3 * float(self._mod[_VIOLIN])
        self._cone(surface, (cx, cy), flare_ang, 0.16 * openness, self._color(0, phase + 2), 0.55)
        self._cone(
            surface, (cx, cy), flare_ang + math.pi, 0.2 * openness, self._color(1, phase), 0.45
        )
        self._fractures(surface, frame, "ether", self._color(3, phase), radius=1.25)


class _GongCorridor(_Vellum):
    """Depth corridor of indigo gong rings and interlocking kotekan lattices."""

    CENTER = (0.28, -0.08)

    def _paint(self, surface, frame, phase, openness):
        cx, cy = self.CENTER
        metric = np.hypot((surface.u - cx) / 1.45, surface.v - cy)
        # Rings rush forward: radii cycle through the corridor at score speed.
        travel = (phase * 0.14) % 0.22
        for i in range(6):
            radius = 0.14 + i * 0.22 + travel
            ring = np.exp(-(((metric - radius) / 0.035) ** 2))
            fade = np.clip(1.15 - radius, 0.15, 1)
            self._cover(surface, ring * fade, self.stain, 0.62 * openness)
            rim = np.exp(-(((metric - radius - 0.045) / 0.02) ** 2))
            self._cover(surface, rim * fade, self._color(i, phase), 0.5)
        # Kotekan lattices: coral polos and mint sangsih teeth plunging in depth.
        for lane, color_i in ((-1, 0), (1, 1)):
            teeth = 9
            depths = (np.arange(teeth) + (phase * 0.9) % 1.0) / teeth
            scale = 0.18 + depths * 1.5
            x0 = cx + lane * scale * 0.55
            y0 = cy - scale * 0.62
            x1 = cx + lane * scale * 0.95
            y1 = cy + scale * 0.62
            self._segments(
                surface, x0, y0, x1, y1, self._color(color_i, phase), weight=1.05, strength=0.8
            )
            self._segments(
                surface, x0, y1, x1, y0, self._color(color_i + 2, phase), weight=0.8, strength=0.6
            )
        # Orchid parade ribbon threading the corridor.
        x = self.q * surface.half_w * 0.9
        y = cy + 0.3 * np.sin(self.q * 4.2 + phase * 0.85) * openness
        self._stroke(surface, x, y, self._color(2, phase), weight=1.2)
        self._fractures(surface, frame, "violin", self._color(3, phase), radius=1.2)


_SCENES = {
    "vellum-pan-yard": _PanYard,
    "kopanitsa-parchment-wheel": _ParchmentWheel,
    "radial-subfloor-papyrus": _SubfloorPapyrus,
    "manila-gong-corridor": _GongCorridor,
}


def build_scene(movement: Movement) -> Scene:
    """Construct the seeded painter for one Antiphons for Heavy Shoes movement.

    Args:
        movement: Vellum metadata, including the scene key, palette and stable seed.

    Returns:
        A scene owning its paper, smoothing and exact held-image cache.

    Raises:
        ValueError: The movement does not name a known vellum scene.
    """
    try:
        painter = _SCENES[movement.scene]
    except KeyError as error:
        raise ValueError(f"unknown vellum scene: {movement.scene}") from error
    return painter(movement)
