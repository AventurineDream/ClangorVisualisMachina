"""Paint Drowning Collective's A-02 and A-03 as pressure, currents and black gaps.

The native Stage supplies audio time for score queries and independently scaled picture
seconds for drift and the opening's arc, including reduced-motion pacing. Six seeded
compositions for The Shape That Stays and eight for Buoyant share smoothing and exact held
pictures, not an A-01 painter or raster cover. Signal envelopes and score sections deform
geometry, never gate illumination; Buoyant's restrained amber appears only as a drawn line or
rim in the sections its track documents name.
"""

from __future__ import annotations

import math

import numpy as np

from ..color import linear
from ..draw import ease_in_out, lines, points, segments, smoothstep
from ..scene import Frame, Movement, Scene
from ..surface import Surface

_DEFAULT_PALETTE = ("#07151b", "#337778", "#d4ccb0")
_RIGHT, _LEFT, _BASS, _KICK, _SNARE, _HAT, _MEMORY = range(7)
_SMOOTH_S = 0.8
# Buoyant's piano currents are teal whatever a track's highlight; amber is the highlight.
_TEAL = "#3a9c93"


class _Undertow(Scene):
    """Own one movement's stable material, smoothed deformations and held pixels."""

    def __init__(self, movement: Movement):
        super().__init__(movement)
        palette = movement.palette or _DEFAULT_PALETTE
        self.deep, self.mid, self.chalk = (linear(c) for c in palette[:3])
        rng = np.random.default_rng(movement.seed)
        self.phase = rng.uniform(-math.pi, math.pi, 12).astype(np.float32)
        self.q = np.linspace(-1, 1, 96, dtype=np.float32)
        self.theta = np.linspace(0, 2 * math.pi, 112, dtype=np.float32)
        self._mod = np.zeros(7, dtype=np.float32)
        self._target = np.zeros_like(self._mod)
        self._shape = None
        self._held = None

    def resize(self, surface: Surface) -> None:
        """Rebuild material and scratch buffers for a canvas without advancing time.

        Args:
            surface: Target with dimensions in terminal sub-pixels.
        Side effects: Invalidates held pixels; retains the musical smoothing state.
        """
        self._shape = surface.rgb.shape
        self._held = None
        self._layer = surface.layer()
        self._detail = surface.layer()
        self._x = self.q * surface.half_w
        self._u = surface.u / surface.half_w
        self._grain = (
            0.85
            + 0.07 * np.sin(self._u * 63 + np.sin(surface.v * 21) + self.phase[0])
            + 0.045 * np.sin(surface.v * 91 - self._u * 17 + self.phase[1])
        ).astype(np.float32)
        self._background = np.empty_like(surface.rgb)
        depth = (surface.v + 1) * 0.5
        for channel in range(3):
            self._background[..., channel] = self.deep[channel] * (1.1 - 0.55 * depth) * self._grain
        self._vignette = np.clip(1.08 - 0.20 * (self._u**2 + surface.v**2), 0.45, 1)

    def seek(self) -> None:
        """Discard held pixels and musical deformation after a discontinuous seek."""
        self._held = None
        self._mod.fill(0)

    def _signals(self, frame: Frame) -> None:
        target = self._target
        target.fill(0)
        if frame.energy:
            level, score, t = frame.levels, frame.score, frame.t
            target[:] = (
                level.treble * 0.25,
                level.mid * 0.25,
                level.slow_bass,
                level.kick,
                level.snare,
                level.hat,
                0,
            )
            if score is not None:
                # Scored hands stay independent even when cymbals dominate the mix.
                # Broad audio bands are only a score-less fallback for these two routes.
                target[_RIGHT] = score.level("piano", t, voice="right")
                target[_LEFT] = score.level("piano", t, voice="left")
                target[_BASS] = max(target[_BASS], score.level("bass", t, decay_s=0.8))
                target[_KICK] = max(target[_KICK], score.level("drums", t, kind="kick"))
                target[_SNARE] = max(target[_SNARE], score.level("drums", t, kind="snare"))
                target[_HAT] = max(target[_HAT], score.level("drums", t, kind="hat"))
                target[_MEMORY] = score.level("memory", t, decay_s=2.5)
        self._mod += (target - self._mod) * -math.expm1(-max(frame.dt, 0) / _SMOOTH_S)
        if frame.energy == 0:
            self._mod.fill(0)

    def _stroke(self, surface, x, y, color, weight=0.8):
        self._layer.fill(0)
        lines(surface, self._layer, x, y, weight)
        surface.add(self._layer, color)

    def _paint_body(self, surface, coverage, gain=0.85):
        surface.add(coverage * self._grain, self.mid, gain)

    def _cut(self, surface, coverage):
        # A void removes existing pigment rather than drawing an additive dark color.
        surface.rgb *= (1 - 0.985 * np.clip(coverage, 0, 1))[..., None]

    def _currents(self, surface, frame, *, vertical=False):
        """Paint the two independently scored currents with faint mineral echoes."""
        for hand, offset, color in (
            (_RIGHT, -0.22, self.chalk * 0.65),
            (_LEFT, 0.23, self.mid * 1.7),
        ):
            curve = offset + (0.035 + 0.11 * self._mod[hand]) * np.sin(
                self.q * 3.5 + frame.tau * 0.035 + self.phase[hand]
            )
            self._layer.fill(0)
            for echo, weight in ((0.0, 0.85), (0.034, 0.24)):
                if vertical:
                    x, y = (curve + echo) * surface.half_w, self.q
                else:
                    x, y = self._x, curve + echo
                lines(surface, self._layer, x, y, weight)
            surface.add(self._layer, color)

    def _marks(self, surface, frame):
        if not frame.energy or frame.score is None:
            return
        notes = frame.score.recent("piano", frame.t, 2.2)
        for voice, row, color in (("right", -0.22, self.chalk), ("left", 0.23, self.mid * 1.8)):
            if voice not in frame.score.voices:
                continue
            selected = notes[notes["voice"] == frame.score.voices.index(voice)][-20:]
            if not len(selected):
                continue
            age = frame.t - selected["onset"]
            x = (selected["midi"] * 0.137 + selected["onset"] * 0.071) % 1 * 2 - 1
            x *= surface.half_w * 0.8
            y = row + 0.045 * np.sin(selected["midi"] * 0.3 + age)
            self._detail.fill(0)
            # Small score annotations, not a canvas-wide energy or brightness control.
            points(surface, self._detail, x, y, 0.055 * np.sin(np.pi * age / 2.2))
            surface.add(self._detail, color)

    def _paint(self, surface, frame, arc):
        raise NotImplementedError

    def render(self, surface: Surface, frame: Frame) -> None:
        """Paint a complete linear-light picture or replay exact held pixels.

        Args:
            surface: Mutable output canvas, rebuilt if its sub-pixel shape changed.
            frame: Audio time/score and picture tau/dt in seconds. Zero energy ignores
                audio, score and section; zero dt holds the previous complete picture.
        Side effects: Updates smoothing and the private held-image cache only.
        """
        if self._shape != surface.rgb.shape:
            self.resize(surface)
        if frame.dt == 0 and self._held is not None:
            surface.rgb[:] = self._held
            return
        surface.rgb[:] = self._background
        self._signals(frame)
        arc = float(ease_in_out(np.clip(frame.tau / max(self.movement.duration_s, 1), 0, 1)))
        self._paint(surface, frame, arc)
        self._marks(surface, frame)
        surface.rgb *= self._vignette[..., None]
        if self._held is None:
            self._held = np.empty_like(surface.rgb)
        self._held[:] = surface.rgb


class _Seam(_Undertow):
    """Let two lyrical routes pass a heavy, irregular split pressure body."""

    def _paint(self, surface, frame, arc):
        u, v = self._u, surface.v
        drift = 0.035 * math.sin(frame.tau * 0.04 + self.phase[2])
        for side, height in ((-1, 0.84), (1, 0.69)):
            radius = np.hypot((u - side * (0.48 + drift)) / 0.64, (v + 0.05) / height)
            rough = 0.035 * np.sin(v * 17 + self.phase[3]) + 0.02 * np.sin(u * 23 + v * 9)
            body = np.clip((1 + 0.08 * self._mod[_BASS] + rough - radius) * 18, 0, 1)
            self._paint_body(surface, body)
        seam = 0.045 * np.sin(v * 5 + frame.tau * 0.035)
        width = 0.025 + 0.018 * self._mod[_KICK]
        self._cut(surface, np.clip((width - np.abs(u - seam)) * 90, 0, 1))
        self._currents(surface, frame)
        fracture_width = 0.012 + 0.006 * self._mod[_SNARE]
        fracture = np.exp(-(((v - 0.48 - 0.06 * np.sin(u * 7)) / fracture_width) ** 2))
        self._cut(surface, fracture * np.clip(u + 0.9, 0, 1) * 0.9)


class _Shoal(_Undertow):
    """Give the bass off-center hollow chambers and the hands separate tendrils."""

    def _paint(self, surface, frame, arc):
        for i, (cx, cy, rx, ry) in enumerate(
            (
                (-0.55, -0.4, 0.37, 0.28),
                (0.38, -0.18, 0.4, 0.36),
                (-0.3, 0.4, 0.31, 0.25),
                (0.63, 0.58, 0.24, 0.22),
            )
        ):
            pressure = 0.035 * self._mod[_BASS] * math.sin(i + self.phase[2])
            cx += 0.018 * math.sin(frame.tau * 0.04 + i)
            r = np.hypot((self._u - cx) / (rx + pressure), (surface.v - cy) / ry)
            r += 0.025 * np.sin(surface.v * 21 + self._u * 13 + self.phase[i])
            wall = np.clip((1 - np.abs(r - 0.88)) * 7 - 5.6, 0, 1)
            self._paint_body(surface, wall, 0.8)
            inner = 0.86 - 0.10 * self._mod[_BASS]
            angle = self.theta
            self._stroke(
                surface,
                (cx + rx * inner * np.cos(angle)) * surface.half_w,
                cy + ry * inner * np.sin(angle),
                self.chalk * 0.24,
                0.6,
            )
        for hand, sign in ((_RIGHT, -1), (_LEFT, 1)):
            x = self._x * 0.65
            y = sign * 0.16 + 0.3 * np.sin(self.q * 2.4 + self.phase[hand])
            y += 0.10 * self._mod[hand] * np.cos(self.q * 5 - frame.tau * 0.04)
            self._stroke(surface, x, y, self.chalk * 0.45 if sign < 0 else self.mid * 1.6, 0.7)


class _Shelf(_Undertow):
    """Carry five long lateral strata through gaps rather than a repeating staff."""

    def _paint(self, surface, frame, arc):
        u, v = self._u, surface.v
        for i, level in enumerate((-0.78, -0.41, -0.03, 0.34, 0.76)):
            wave = 0.055 * np.sin(u * 2.4 + i * 0.8 - frame.tau * 0.025)
            wave += 0.015 * np.sin(u * 15 + self.phase[i])
            width = 0.035 + 0.025 * self._mod[_BASS] + 0.009 * i
            coverage = np.clip((width - np.abs(v - level - wave)) * 65, 0, 1)
            self._paint_body(surface, coverage, 0.55 + i * 0.07)
        for i, position in enumerate((-0.82, -0.42, 0.02, 0.4, 0.79)):
            x = position + 0.025 * math.sin(frame.tau * 0.035 + i)
            gap = np.clip((0.018 - np.abs(u - x - 0.025 * np.sin(v * 3 + i))) * 100, 0, 1)
            self._cut(surface, gap)
        self._currents(surface, frame)


class _Fault(_Undertow):
    """Run opposed vertical currents through one dark, displaced shear."""

    def _paint(self, surface, frame, arc):
        u, v = self._u, surface.v
        drift = 0.025 * math.sin(frame.tau * 0.03 + self.phase[4])
        for side in (-1, 1):
            r = np.hypot((u - side * 0.69 - drift) / 0.47, (v + side * 0.16) / 1.15)
            edge = 0.045 * np.sin(v * 11 + self.phase[side + 1])
            self._paint_body(surface, np.clip((1 + edge + 0.08 * self._mod[_BASS] - r) * 18, 0, 1))
        self._currents(surface, frame, vertical=True)
        shear = 0.08 * np.sin(u * 3.5 + frame.tau * 0.025)
        width = 0.025 + 0.025 * self._mod[_KICK] + 0.012 * self._mod[_SNARE]
        self._cut(surface, np.clip((width - np.abs(v - shear)) * 80, 0, 1))
        # Echo a fault with one fixed-palette mineral edge, not an onset flash.
        self._stroke(
            surface,
            self._x,
            0.08 * np.sin(self.q * 3.5 + frame.tau * 0.025) + width,
            self.mid * 0.7,
            0.6,
        )


class _Hollow(_Undertow):
    """Protect a large empty center inside an incomplete, low curled basin."""

    def _paint(self, surface, frame, arc):
        u, v = self._u, surface.v
        cx = 0.24 + 0.025 * math.sin(frame.tau * 0.025)
        radius = np.hypot((u - cx) * 0.8, (v - 0.20) * 0.9)
        rim = 0.50 + 0.035 * self._mod[_BASS]
        wall = np.clip((0.055 - np.abs(radius - rim)) * 55, 0, 1)
        opening = np.clip((v + 0.02 + 0.05 * np.sin(u * 5)) * 12, 0, 1)
        self._paint_body(surface, wall * opening, 0.85)
        angle = np.linspace(0.05, math.pi - 0.08, 80, dtype=np.float32)
        self._stroke(
            surface,
            (cx + 0.54 * np.cos(angle)) * surface.half_w,
            0.2 + 0.44 * np.sin(angle),
            self.chalk * 0.25,
            0.65,
        )
        for hand, sign in ((_RIGHT, -1), (_LEFT, 1)):
            x = self._x * 0.55
            y = -0.18 + sign * 0.08 + 0.14 * np.sin(self.q * 1.7 + self.phase[hand])
            y += 0.1 * self._mod[hand] * np.sin(self.q * 3 - frame.tau * 0.025)
            self._stroke(surface, x, y, self.chalk * 0.55 if sign < 0 else self.mid * 1.8, 0.75)


class _Estuary(_Undertow):
    """Braid remembered routes around a gradually opening amber negative space."""

    def _paint(self, surface, frame, arc):
        u, v = self._u, surface.v
        boundary = 0.36 + 0.09 * np.sin(u * 3 + frame.tau * 0.025 + self.phase[1])
        self._paint_body(surface, np.clip((v - boundary) * 16, 0, 1), 0.6)
        radius = np.hypot((u - 0.46) * 1.2, v + 0.47)
        opening = np.clip((0.13 + 0.23 * arc - radius) * 14, 0, 1)
        surface.add(opening * self._grain, self.chalk, 0.16)
        for i, hand in enumerate((_RIGHT, _LEFT, _BASS, _MEMORY, _HAT)):
            y = -0.55 + i * 0.24 + 0.085 * np.sin(self.q * 4 + i * 0.9 - frame.tau * 0.035)
            y += 0.055 * self._mod[hand] * np.sin(self.q * 8 + self.phase[i])
            self._stroke(
                surface, self._x, y, self.chalk * 0.48 if i in (0, 3) else self.mid * 1.6, 0.85
            )
        seam = 0.04 * np.sin(v * 6 + frame.tau * 0.02)
        self._cut(surface, np.clip((0.014 - np.abs(u - seam)) * 100, 0, 1) * np.clip(v + 0.2, 0, 1))


class _Buoyant(_Undertow):
    """Buoyant's shared grammar: engraved bodies, note ribbons, carved bass, beat slots.

    Every scene reads the same way so a viewer learns who plays once: Iris Current's hands are
    two note ribbons (each note a capsule whose length is its duration and whose offset is its
    pitch; right hand teal, left hand grey), Mica Low's bass notes are grooves carved into Silt
    Index's main body, and Pax Lilt's kit fills a row of beat slots grouped by the meter, so a
    missing hit leaves its ring visibly empty. Piano-derived memory trails as a faint echo.
    Geometry comes from score position and picture time only: a seek rebuilds the same frame,
    zero energy (still motion) draws the composed scene without notes, and new marks ease in
    over a tenth of a second, so nothing flashes on a beat.
    """

    def __init__(self, movement: Movement):
        super().__init__(movement)
        self.teal = linear(_TEAL)
        self.pale = np.minimum(self.mid * 2.3, 1.0).astype(np.float32)
        numerator, denominator = movement.meter or (4, 4)
        self.bar_s = numerator * 4 / denominator * 60 / (movement.bpm or 120)
        rng = np.random.default_rng(movement.seed + 4242)
        self._silt = rng.random((110, 3)).astype(np.float32)
        self._bubbles = rng.random((28, 3)).astype(np.float32)

    def resize(self, surface: Surface) -> None:
        """Rebuild material, adding slow water strata to the static background."""
        super().resize(surface)
        self.hw = surface.half_w
        u, v = surface.u, surface.v
        strata = 0.5 + 0.5 * np.sin(v * 13 + 2.2 * np.sin(u * 0.8 + self.phase[6]))
        caustic = 0.5 + 0.5 * np.sin(u * 5.1 + v * 2.3 + self.phase[7]) * np.sin(v * 7 - u)
        self._background *= (0.9 + 0.1 * strata + 0.06 * caustic * (1 - (v + 1) / 2))[..., None]

    def _marks(self, surface, frame):
        """Buoyant draws its own score marks inside each composition."""

    # -- score position ---------------------------------------------------------------------

    def _place(self, frame):
        """Return (sections, index of the section at t) or (None, -1) without live music."""
        score = frame.score
        if not frame.energy or score is None or not score.sections:
            return None, -1
        index = -1
        for i, section in enumerate(score.sections):
            if section.start_s <= frame.t:
                index = i
        return score.sections, index

    def _name(self, frame) -> str:
        sections, index = self._place(frame)
        return sections[index].name if index >= 0 else ""

    def _eased(self, frame, targets, default=0.0, ease_s=2.0) -> float:
        """Ease from the previous section's target to this section's over `ease_s` seconds.

        A target may be a number or a function of the fraction of the section elapsed.
        """
        sections, index = self._place(frame)
        if index < 0:
            return default

        def value(i):
            if i < 0:
                return default
            target = targets.get(sections[i].name, default)
            if callable(target):
                span = max(sections[i].end_s - sections[i].start_s, 1e-6)
                return target(float(np.clip((frame.t - sections[i].start_s) / span, 0, 1)))
            return target

        k = float(smoothstep(0, 1, (frame.t - sections[index].start_s) / ease_s))
        return value(index - 1) + (value(index) - value(index - 1)) * k

    def _bar(self, frame) -> tuple[int, float]:
        """Return (bar number inside the current section, phase 0..1 in the bar)."""
        sections, index = self._place(frame)
        if index < 0:
            return 0, (frame.tau / self.bar_s) % 1
        elapsed = max(frame.t - sections[index].start_s, 0) / self.bar_s
        return int(elapsed), elapsed % 1

    def _origin(self, frame) -> float:
        sections, index = self._place(frame)
        return sections[index].start_s if index >= 0 else 0.0

    def _notes(self, frame, part, window, *, voice=None, kind=None):
        """Return notes of one part in the last `window` seconds, or an empty array."""
        score = frame.score
        if not frame.energy or score is None:
            return None
        notes = score.recent(part, frame.t, window)
        if voice is not None:
            if voice not in score.voices:
                return None
            notes = notes[notes["voice"] == score.voices.index(voice)]
        if kind is not None:
            if kind not in score.kinds:
                return None
            notes = notes[notes["kind"] == score.kinds.index(kind)]
        return notes if len(notes) else None

    def _level(self, frame, part, decay_s=0.5, **query) -> float:
        if not frame.energy or frame.score is None:
            return 0.0
        return frame.score.level(part, frame.t, decay_s=decay_s, **query)

    # -- material ---------------------------------------------------------------------------

    def _water(self, surface, frame, rise=0.0):
        """Drifting silt: slow points that sink, or rise when `rise` is set."""
        s = self._silt
        x = ((s[:, 0] + frame.tau * 0.004 * (0.3 + s[:, 2])) % 1.0) * 2 - 1
        drift = (0.0015 - 0.006 * rise) * (0.25 + s[:, 2])
        y = ((s[:, 1] + frame.tau * drift) % 1.0) * 2 - 1
        self._detail.fill(0)
        points(surface, self._detail, x * self.hw, y, 0.8 + 0.9 * s[:, 2])
        surface.add(self._detail, self.mid, 0.9)

    def _r(self, surface, cx, cy, rx, ry, *, angle=0.0, rough=0.0, seed=0):
        """Return (normalized radius, normalized height) of a rough ellipse in scene units."""
        x, y = surface.u - cx, surface.v - cy
        if angle:
            c, s = math.cos(angle), math.sin(angle)
            x, y = x * c + y * s, y * c - x * s
        r = np.hypot(x / rx, y / ry)
        if rough:
            theta = np.arctan2(y, x)
            r = r + rough * (
                np.sin(theta * 3 + self.phase[seed % 12])
                + 0.6 * np.sin(theta * 7 + self.phase[(seed + 5) % 12])
            )
        return r, y / ry

    @staticmethod
    def _merge(fields):
        """Merge (radius, height) fields into one: each pixel keeps its nearest body's values."""
        r, ny = fields[0]
        r, ny = r.copy(), ny.copy()
        for other_r, other_ny in fields[1:]:
            nearer = other_r < r
            r[nearer] = other_r[nearer]
            ny[nearer] = other_ny[nearer]
        return r, ny

    def _shadow(self, surface, r, depth=0.6):
        surface.rgb *= (1 - depth * np.clip((1 - r) * 5, 0, 1))[..., None]

    def _body(self, surface, r, ny, *, gain=1.0, rings=24.0, rim=True):
        """Paint an engraved body: lit from above, ring-engraved, with a pale rim."""
        coverage = np.clip((1 - r) * 18, 0, 1)
        light = np.clip(0.55 + 0.45 * (1 - r) - 0.3 * ny, 0.2, 1.25)
        engraving = 0.82 + 0.18 * np.cos(r * rings + self.phase[8])
        grain = getattr(surface, "grain", self._grain)
        surface.add(coverage * light * engraving * grain, self.mid, gain)
        if rim:
            edge = np.clip(1 - np.abs(r - 0.95) * 24, 0, 1)
            surface.add(edge, self.pale, 0.32 * gain)
        return coverage

    # -- the players ------------------------------------------------------------------------

    def _window(self, surface, x_lo, x_hi, y_lo, y_hi):
        """Return the row and column slices of the canvas covering a scene-unit box."""
        (c0, c1), (r0, r1) = surface.px((x_lo, x_hi), (y_lo, y_hi))
        h, w = surface.v.shape
        rows = slice(max(0, int(r0) - 1), min(h, int(r1) + 2))
        cols = slice(max(0, int(c0) - 1), min(w, int(c1) + 2))
        return rows, cols

    def _capsules(self, surface, x0, y0, x1, y1, radius, alpha):
        """Return the union coverage of soft capsules (one per note), weighted by alpha.

        Each capsule is evaluated only inside its own bounding box, so cost follows the
        notes' area rather than the canvas size.
        """
        cover = np.zeros_like(surface.v)
        for i in range(len(x0)):
            if alpha[i] <= 0.002:
                continue
            r = float(radius[i])
            rows, cols = self._window(
                surface,
                min(x0[i], x1[i]) - r,
                max(x0[i], x1[i]) + r,
                min(y0[i], y1[i]) - r,
                max(y0[i], y1[i]) + r,
            )
            u = surface.u[rows, cols]
            v = surface.v[rows, cols]
            if not u.size:
                continue
            dx, dy = x1[i] - x0[i], y1[i] - y0[i]
            t = np.clip(((u - x0[i]) * dx + (v - y0[i]) * dy) / (dx * dx + dy * dy + 1e-9), 0, 1)
            d = np.hypot(u - x0[i] - t * dx, v - y0[i] - t * dy)
            local = np.clip((r - d) / (0.35 * r), 0, 1) * alpha[i]
            np.maximum(cover[rows, cols], local, out=cover[rows, cols])
        return cover

    def _disc(self, surface, layer, x, y, radius, *, ring=False, value=1.0):
        """Splat a soft disc (or a ring of that radius) into `layer` inside its bounding box."""
        reach = radius * 1.3
        rows, cols = self._window(surface, x - reach, x + reach, y - reach, y + reach)
        d = np.hypot(surface.u[rows, cols] - x, surface.v[rows, cols] - y)
        if ring:
            local = np.clip(1 - np.abs(d - radius) / (0.22 * radius), 0, 1)
        else:
            local = np.clip((radius - d) / (0.3 * radius), 0, 1)
        np.maximum(layer[rows, cols], local * value, out=layer[rows, cols])

    def _path_at(self, px, py, s):
        """Interpolate a polyline at fractions `s`, returning points and unit normals."""
        n = len(px)
        pos = np.clip(s, 0, 1) * (n - 1)
        i = np.minimum(pos.astype(int), n - 2)
        f = pos - i
        x = px[i] + (px[i + 1] - px[i]) * f
        y = py[i] + (py[i + 1] - py[i]) * f
        tx, ty = px[i + 1] - px[i], py[i + 1] - py[i]
        norm = np.hypot(tx, ty) + 1e-9
        return x, y, -ty / norm, tx / norm

    def _ribbon(
        self,
        surface,
        frame,
        part,
        px,
        py,
        color,
        *,
        voice=None,
        kind=None,
        window=6.0,
        span=0.32,
        lo=36,
        hi=88,
        width=0.042,
        guide=0.6,
        carve=False,
    ):
        """Draw a player's notes along a path, oldest at its start and now at its end.

        Each note is a capsule from its onset to its release along the path, offset across it
        by pitch and thickened by velocity; a fine line threads the onsets in order. With
        `carve`, notes are cut into the picture as dark grooves instead of painted.
        """
        # The guide channel, the notes and the thread through their onsets share one layer, so
        # each ribbon blends into the picture once (the guide at 0.35, the thread at 0.6 and
        # the notes at 0.95 of `color`).
        layer = self._layer
        layer.fill(0)
        if guide:
            lines(surface, layer, px, py, guide * 0.35 / 0.95)
        notes = self._notes(frame, part, window, voice=voice, kind=kind)
        if notes is None:
            if guide:
                surface.add(layer, color, 0.95)
            return
        age0 = frame.t - notes["onset"]
        age1 = np.maximum(age0 - notes["gate"], 0)
        offset = (np.clip((notes["midi"] - lo) / (hi - lo), 0, 1) - 0.5) * span
        x0, y0, nx0, ny0 = self._path_at(px, py, 1 - age0 / window)
        x1, y1, nx1, ny1 = self._path_at(px, py, 1 - age1 / window)
        x0, y0 = x0 + nx0 * offset, y0 + ny0 * offset
        x1, y1 = x1 + nx1 * offset, y1 + ny1 * offset
        radius = width * (0.6 + 0.8 * notes["vel"])
        alpha = np.clip(age0 / 0.12, 0, 1) * np.clip((window - age0) / (0.2 * window), 0, 1)
        cover = self._capsules(surface, x0, y0, x1, y1, radius, alpha)
        if carve:
            if guide:
                surface.add(layer, color, 0.95)
            surface.rgb *= (1 - 0.7 * cover)[..., None]
            edge = np.clip(cover * (1 - cover) * 4, 0, 1)
            surface.add(edge, self.pale, 0.25)
            return
        if len(x0) > 1:
            lines(surface, layer, x0, y0, 0.45 * 0.6 / 0.95)
        np.maximum(layer, cover, out=layer)
        surface.add(layer, color, 0.95)

    def _current(self, frame, xs, row, *, amp=0.07, freq=2.3, seed=0):
        """Return a gently winding current through `row`, drifting with picture time."""
        q = xs / self.hw
        return (
            row
            + amp * np.sin(q * freq + frame.tau * 0.03 + self.phase[seed % 12])
            + 0.3 * amp * np.sin(q * freq * 2.7 - frame.tau * 0.02 + self.phase[(seed + 3) % 12])
        ).astype(np.float32)

    def _hands(self, surface, frame, right, left, *, span=0.32, window=6.0, memory=True):
        """Both piano ribbons on (x, y) paths, with the memory echo trailing the right hand.

        Flat rows are bent into winding currents, the two hands winding differently.
        """
        right = (right[0], self._current(frame, right[0], right[1], seed=1))
        left = (left[0], self._current(frame, left[0], left[1], seed=2))
        if memory:
            self._ribbon(
                surface,
                frame,
                "memory",
                right[0],
                right[1] + 0.07,
                self.mid * 1.4,
                window=window,
                span=span,
                lo=48,
                hi=92,
                width=0.018,
                guide=0,
            )
        self._ribbon(
            surface,
            frame,
            "piano",
            left[0],
            left[1],
            self.mid * 2.0,
            voice="left",
            window=window,
            span=span,
            lo=28,
            hi=72,
        )
        self._ribbon(
            surface,
            frame,
            "piano",
            right[0],
            right[1],
            self.teal,
            voice="right",
            window=window,
            span=span,
            lo=55,
            hi=96,
        )

    def _slots(self, surface, frame, xs, y, radius, *, kinds=None, color=None):
        """Beat slots across one bar: hollow rings, filled by the hits that landed this bar."""
        rings = np.zeros_like(surface.v)
        fills = np.zeros_like(surface.v)
        amount = np.zeros(len(xs), np.float32)
        notes = self._notes(frame, "drums", self.bar_s)
        if notes is not None:
            if kinds is not None:
                wanted = [frame.score.kinds.index(k) for k in kinds if k in frame.score.kinds]
                notes = notes[np.isin(notes["kind"], wanted)]
            # Only this bar's hits; one a few milliseconds early still fills its downbeat.
            origin = self._origin(frame)
            bar_start = origin + math.floor((frame.t - origin) / self.bar_s) * self.bar_s
            notes = notes[notes["onset"] >= bar_start - 0.5 * self.bar_s / len(xs)]
            phase = ((notes["onset"] - origin) / self.bar_s) % 1
            cells = np.round(phase * len(xs)).astype(int) % len(xs)
            age = frame.t - notes["onset"]
            weight = notes["vel"] * np.clip(age / 0.1, 0, 1) * np.clip(1 - age / self.bar_s, 0, 1)
            np.maximum.at(amount, cells, weight.astype(np.float32))
        for i, x in enumerate(xs):
            self._disc(surface, rings, x, y, radius, ring=True)
            if amount[i] > 0.01:
                fill_r = radius * 0.7 * min(1.0, 0.4 + float(amount[i]))
                self._disc(surface, fills, x, y, fill_r)
        surface.add(rings, self.pale, 0.45)
        surface.add(fills, color if color is not None else self.pale, 0.7)

    def _cracks(self, surface, frame, anchor, *, kind=None, window=0.6, reach=0.16):
        """A short jagged fracture from `anchor(phase)` for each recent kit hit."""
        notes = self._notes(frame, "drums", window, kind=kind)
        if notes is None:
            return
        phase = ((notes["onset"] - self._origin(frame)) / self.bar_s) % 1
        age = np.clip((frame.t - notes["onset"]) / window, 0, 1)
        length = reach * notes["vel"] * np.sqrt(1 - age) * np.clip(age * window / 0.08, 0, 1)
        ax, ay = anchor(phase)
        seed = (notes["onset"] * 997).astype(np.int64) % 97
        angles = np.stack([seed * 0.31, seed * 0.67 + 1.2, seed * 1.13 + 2.1], axis=1)
        steps = np.cumsum(np.stack([np.sin(angles[:, k]) for k in range(3)], 1) * 0.45, axis=1)
        x = np.concatenate([ax[:, None], ax[:, None] + steps * length[:, None]], axis=1)
        y = np.concatenate(
            [
                ay[:, None],
                ay[:, None] - np.cumsum(np.full((len(ax), 3), 1 / 3), 1) * length[:, None],
            ],
            axis=1,
        )
        self._layer.fill(0)
        lines(surface, self._layer, x, y, 0.8)
        surface.add(self._layer, self.pale, 0.7)


def _span(hw, a, b, n=64):
    """Return n x positions from a*hw to b*hw."""
    return np.linspace(a * hw, b * hw, n, dtype=np.float32)


class _BorrowedLight(_Buoyant):
    """A surface bends toward a tilted, engraved body in the hooks; amber lines the last two."""

    def _paint(self, surface, frame, arc):
        hw = self.hw
        self._water(surface, frame)
        bend = self._eased(frame, {f"Hook{n}": 1.0 for n in range(1, 5)}, 0.0, 1.6)
        amber = bend * self._eased(frame, {"Hook3": 1.0, "Hook4": 1.0}, 0.0, 3.0)
        xs = _span(hw, -1.02, 1.02, 96)
        q = xs / hw
        sag = 0.34 * bend * np.exp(-((q * 1.2) ** 2))
        top = -0.8 + 0.012 * np.sin(q * 9 + frame.tau * 0.02) + sag
        self._stroke(surface, xs, top, self.pale * 0.9, 1.2)
        self._stroke(surface, xs, top + 0.025, self.mid * 1.2, 0.5)
        if amber > 0.01:
            self._stroke(surface, xs, top + 0.05, self.chalk, 1.1 * amber)
            ticks = xs[::6]
            tick_top = top[::6] + 0.05
            self._detail.fill(0)
            segments(
                surface,
                self._detail,
                ticks,
                tick_top,
                ticks,
                tick_top + 0.05 * sag[::6] / 0.34,
                0.6 * amber,
            )
            surface.add(self._detail, self.chalk, 0.8)
        tilt = -0.09 + 0.02 * math.sin(frame.tau * 0.03)
        r, ny = self._r(
            surface, 0.05 * hw, 0.64, 1.0 * hw, 0.3, angle=tilt + 0.02, rough=0.025, seed=2
        )
        self._shadow(surface, self._r(surface, 0.09 * hw, 0.71, 1.0 * hw, 0.3, angle=tilt)[0], 0.5)
        self._body(surface, r, ny, rings=30)
        # Mica's bass carved into the body; the E pedal under Hook4 cuts one still seam.
        self._ribbon(
            surface,
            frame,
            "bass",
            xs * 0.92,
            0.66 + 0.1 * q * math.sin(tilt) * hw,
            self.mid,
            window=5.0,
            span=0.18,
            lo=26,
            hi=58,
            width=0.03,
            guide=0,
            carve=True,
        )
        if self._level(frame, "bass", 0.4, voice="pedal") > 0.05:
            self._cut(
                surface,
                np.clip((0.022 - np.abs(surface.v - 0.52)) * 60, 0, 1)
                * np.clip((0.85 * hw - np.abs(surface.u)) * 4, 0, 1),
            )
        self._hands(surface, frame, (xs, top + 0.24), (xs, top + 0.48))
        # Four kick slots per bar on the body's shoulder; the verses leave the fourth empty.
        self._slots(
            surface,
            frame,
            [x * hw for x in (-0.42, -0.14, 0.14, 0.42)],
            0.25,
            0.055,
            kinds=("kick",),
            color=self.pale,
        )


class _View:
    """A box of the canvas that the body helpers paint as if it were the whole surface.

    The slices are numpy views, so painting the box paints the canvas; cost follows the box.
    """

    def __init__(self, surface, grain, rows, cols):
        self.u, self.v = surface.u[rows, cols], surface.v[rows, cols]
        self.rgb, self.grain = surface.rgb[rows, cols], grain[rows, cols]

    def add(self, layer, color, gain=1.0):
        self.rgb += np.asarray(layer, dtype=np.float32)[..., None] * (
            np.asarray(color, dtype=np.float32) * np.float32(gain)
        )


class _ShoalInSevens(_Buoyant):
    """Seven fish in groups of two, two and three, turned by the riff and trailing its wake."""

    _OFFSETS = (0.0, 0.36, 0.86, 1.22, 1.72, 2.08, 2.44)

    def _heading(self, frame) -> float:
        notes = self._notes(frame, "bass", 6.0)
        if notes is None:
            return 0.16 * math.sin(frame.tau * 0.05)
        turns = ((notes["midi"] % 7) - 3) * 0.06 * np.exp((notes["onset"] - frame.t) / 2.0)
        return float(np.clip(np.sum(turns), -0.4, 0.4))

    def _paint(self, surface, frame, arc):
        hw = self.hw
        self._water(surface, frame)
        heading = self._heading(frame)
        name = self._name(frame)
        count = 1 if name == "Air" else max(1, 7 - self._bar(frame)[0]) if name == "Outro" else 7
        cx = -0.72 * hw + 0.1 * hw * math.sin(frame.tau * 0.022 + self.phase[3])
        cy = 0.3 + 0.05 * math.sin(frame.tau * 0.031)
        c, s = math.cos(heading), math.sin(heading)
        # The riff's wake: bass notes trailing behind the shoal, oldest furthest back.
        wake_x = np.linspace(cx - 0.9 * hw, cx - 0.06, 64, dtype=np.float32)
        wake_y = cy + (wake_x - cx) * s + 0.04 * np.sin(wake_x * 3 + frame.tau * 0.05)
        self._ribbon(
            surface,
            frame,
            "bass",
            wake_x,
            wake_y,
            self.mid * 1.6,
            window=5.0,
            span=0.3,
            lo=26,
            hi=56,
            width=0.034,
            guide=0.5,
        )
        # On a narrow stage the formation shrinks so the seventh fish still fits by the edge.
        k = max(0.3, min(1.0, (1.62 * hw - 0.19) / self._OFFSETS[-1]))
        offsets = [dx * k for dx in self._OFFSETS]
        positions = []
        for i, dx in enumerate(offsets[:count]):
            dy = 0.035 * k * math.sin(i * 1.7 + self.phase[i % 12])
            positions.append((cx + dx * c - dy * s, cy + dx * s + dy * c))
        xs_, ys_ = [x for x, _ in positions], [y for _, y in positions]
        box = self._window(
            surface, min(xs_) - 0.36, max(xs_) + 0.26, min(ys_) - 0.26, max(ys_) + 0.3
        )
        view = _View(surface, self._grain, *box)
        shadows, fish, tails = [], [], []
        for i, (x, y) in enumerate(positions):
            rx, ry = 0.17 * k, 0.11 * k
            shadows.append(self._r(view, x + 0.03 * k, y + 0.07 * k, rx, ry, angle=heading))
            fish.append(self._r(view, x, y, rx, ry, angle=heading, rough=0.04, seed=i))
            tail_x, tail_y = x - 0.21 * k * c, y - 0.21 * k * s
            tails.append(self._r(view, tail_x, tail_y, 0.07 * k, 0.09 * k, angle=heading))
        self._shadow(view, self._merge(shadows)[0], 0.35)
        tail_r = self._merge(tails)[0]
        self._body(view, tail_r, 0 * tail_r, gain=0.7, rim=False)
        self._body(view, *self._merge(fish), rings=18)
        # Brackets under the 2+2+3 groups, and the seven beat slots of the 7/8 bar.
        for first, last in ((0, 1), (2, 3), (4, 6)):
            if last < len(positions):
                (xa, ya), (xb, yb) = positions[first], positions[last]
                arc_x = np.linspace(xa - 0.06 * k, xb + 0.06 * k, 24, dtype=np.float32)
                arc_y = (ya + yb) / 2 + 0.19 * k + 0.03 * np.sin(np.linspace(0, math.pi, 24))
                self._stroke(surface, arc_x, arc_y.astype(np.float32), self.pale * 0.8, 0.7)
        self._slots(
            surface, frame, [cx + dx for dx in offsets], cy + 0.36 * k, 0.05, color=self.teal
        )
        xs = _span(hw, -1.02, 1.02, 96)
        self._hands(surface, frame, (xs, np.full_like(xs, -0.62)), (xs, np.full_like(xs, -0.36)))


class _SlackWater(_Buoyant):
    """A heavy body rocks 3+2 on its fulcrum and freezes in the Stops, where teal stones gather."""

    def _lean(self, frame) -> float:
        if self._name(frame) == "Stops":
            return 0.08
        phase = self._bar(frame)[1] * 5
        return 0.09 * (phase / 3 if phase < 3 else (5 - phase) / 2) - 0.03

    def _paint(self, surface, frame, arc):
        hw = self.hw
        self._water(surface, frame)
        name = self._name(frame)
        thin = 1.0
        if name == "Solo":
            thin = 0.72 + 0.28 * min(1.0, 3 * float(self._mod[_BASS]))
        lean = self._lean(frame)
        pivot_x, pivot_y = -0.3 * hw, 0.82
        cx = pivot_x + 0.32 * math.sin(lean)
        cy = pivot_y - 0.32 * math.cos(lean)
        self._shadow(
            surface,
            self._r(surface, cx + 0.05, cy + 0.07, 0.62 * hw, 0.3 * thin, angle=lean)[0],
            0.45,
        )
        r, ny = self._r(surface, cx, cy, 0.62 * hw, 0.3 * thin, angle=lean, rough=0.03, seed=2)
        self._body(surface, r, ny, rings=26)
        xs = np.linspace(cx - 0.55 * hw, cx + 0.55 * hw, 64, dtype=np.float32)
        ys = cy + (xs - cx) * math.tan(lean)
        self._ribbon(
            surface,
            frame,
            "bass",
            xs,
            ys.astype(np.float32),
            self.mid,
            window=6.0,
            span=0.16,
            lo=30,
            hi=56,
            width=0.03,
            guide=0,
            carve=True,
        )
        fulcrum_x = np.array([pivot_x - 0.12, pivot_x, pivot_x + 0.12], np.float32)
        self._stroke(
            surface, fulcrum_x, np.array([0.98, pivot_y, 0.98], np.float32), self.pale * 0.8, 1.0
        )
        # The 3+2 bar laid out under the body: five beat slots, a gap between the groups.
        self._slots(
            surface,
            frame,
            [x * hw for x in (-0.2, 0.0, 0.2, 0.5, 0.7)],
            0.9,
            0.045,
            color=self.pale,
        )
        xs = _span(hw, -1.02, 1.02, 96)
        self._hands(surface, frame, (xs, np.full_like(xs, -0.42)), (xs, np.full_like(xs, -0.2)))
        stones = self._stones(frame)
        if stones:
            self._detail.fill(0)
            for x, y in stones:
                self._disc(surface, self._detail, x, y, 0.045)
                self._stroke(
                    surface,
                    np.array([x, x], np.float32),
                    np.array([y - 0.04, -0.95], np.float32),
                    self.teal * 0.5,
                    0.5,
                )
            surface.add(self._detail, self.teal, 0.9)
            if name in ("Hook3", "Hook4", "Outro"):
                x, y = stones[-1]
                d = np.hypot(surface.u - x, surface.v - y)
                surface.add(np.clip(1 - np.abs(d - 0.075) * 50, 0, 1), self.chalk, 0.8)

    def _stones(self, frame):
        """One teal stone per gap note of the Stops, kept on screen once the Stops begin."""
        sections, index = self._place(frame)
        if index < 0:
            return []
        stops = next((s for s in sections if s.name == "Stops"), None)
        if stops is None or frame.t < stops.start_s or "right" not in frame.score.voices:
            return []
        notes = frame.score.notes.get("piano")
        if notes is None:
            return []
        right = frame.score.voices.index("right")
        mask = (
            (notes["voice"] == right)
            & (notes["onset"] >= stops.start_s)
            & (notes["onset"] < min(stops.end_s, frame.t + 1e-6))
        )
        heights = notes["midi"][mask]
        hw = self.hw
        return [
            (hw * (-0.66 + 0.17 * k), -0.6 - 0.012 * (float(m) - 72)) for k, m in enumerate(heights)
        ]


class _UpForAir(_Buoyant):
    """A dome rises one step per note of the Space's melody; bubbles climb from it."""

    _RISE = 0.24

    def _height(self, frame) -> float:
        sections, index = self._place(frame)
        if index < 0:
            return 0.0
        space = next((s for s in sections if s.name == "Space"), None)
        if space is None or frame.t < space.start_s:
            return 0.0
        if frame.t >= space.end_s:
            return self._RISE
        notes = frame.score.notes.get("piano")
        if notes is None or "right" not in frame.score.voices:
            return 0.0
        right = frame.score.voices.index("right")
        inside = notes[
            (notes["voice"] == right)
            & (notes["onset"] >= space.start_s)
            & (notes["onset"] < space.end_s)
        ]
        if not len(inside):
            return 0.0
        steps = smoothstep(0, 0.4, frame.t - inside["onset"])
        return self._RISE * float(np.sum(steps)) / len(inside)

    def _paint(self, surface, frame, arc):
        hw = self.hw
        self._water(surface, frame, rise=1.0)
        lift = self._height(frame)
        cx, cy = 0.1 * hw, 1.02 - lift
        self._shadow(surface, self._r(surface, cx + 0.06, cy + 0.06, 0.8 * hw, 0.44)[0], 0.4)
        r, ny = self._r(surface, cx, cy, 0.8 * hw, 0.44, rough=0.02, seed=4)
        self._body(surface, r, ny, rings=32)
        xs = np.linspace(cx - 0.7 * hw, cx + 0.7 * hw, 64, dtype=np.float32)
        self._ribbon(
            surface,
            frame,
            "bass",
            xs,
            np.full_like(xs, cy - 0.14),
            self.mid,
            window=6.0,
            span=0.16,
            lo=26,
            hi=56,
            width=0.032,
            guide=0,
            carve=True,
        )
        # Bubbles climb from the dome's crown, a column that leans with picture time.
        b = self._bubbles
        rise = (b[:, 0] + frame.tau * 0.018 * (0.5 + b[:, 2])) % 1.0
        bx = cx + (b[:, 1] - 0.5) * 0.5 * hw + 0.06 * np.sin(rise * 9 + b[:, 2] * 6)
        by = (cy - 0.44) - rise * (1.4 - lift)
        self._detail.fill(0)
        points(surface, self._detail, bx, by, 1.2 * (1 - rise))
        surface.add(self._detail, self.pale, 0.8)
        # A ladder at the right edge: the minor third the song climbs, three half steps high.
        for k in range(4):
            y = 0.62 - k * self._RISE / 3
            weight = (
                1.2 if abs((self._RISE - lift) - (self._RISE - k * self._RISE / 3)) < 0.03 else 0.5
            )
            self._stroke(
                surface,
                np.array([0.82 * hw, 0.96 * hw], np.float32),
                np.array([y, y], np.float32),
                self.pale * 0.8,
                weight,
            )
        if self._name(frame) == "Coda":
            x = cx + 0.78 * hw * self.q
            top = cy - 0.44 * np.sqrt(np.clip(1 - ((x - cx) / (0.8 * hw)) ** 2, 0, 1))
            self._stroke(surface, x, top - 0.012, self.chalk, 0.9)
        glide = self._level(frame, "bass", 0.4, voice="glide")
        if glide > 0.02:
            sections, index = self._place(frame)
            frac = float(np.clip((frame.t - (sections[index].end_s - 2.0)) / 2.0, 0, 1))
            gx = np.linspace(-0.95 * hw, (-0.95 + 1.7 * frac) * hw, 40, dtype=np.float32)
            self._stroke(surface, gx, 0.8 - 0.5 * (gx / hw + 0.95) / 1.7, self.pale, 1.1)
        xs = _span(hw, -1.02, 1.02, 96)
        self._hands(
            surface,
            frame,
            (xs, np.full_like(xs, -0.66 - lift * 0.4)),
            (xs, np.full_like(xs, -0.42 - lift * 0.4)),
        )
        self._cracks(
            surface,
            frame,
            lambda p: ((p - 0.5) * 1.2 * hw, np.full_like(p, cy - 0.44)),
            kind="snare",
        )


class _LopsidedSwim(_Buoyant):
    """A four-segment swimmer, three short strokes and one long; its path dips on D flat."""

    def _stroke_phase(self, frame) -> float:
        eighth = self._bar(frame)[1] * 9
        return (eighth % 2) / 2 if eighth < 6 else (eighth - 6) / 3

    def _paint(self, surface, frame, arc):
        hw = self.hw
        self._water(surface, frame)
        bridge = self._eased(frame, {"Bridge": 1.0}, 0.0, 1.5)
        tilt = 0.08 * bridge
        cx = -0.15 * hw + 0.3 * hw * math.sin(frame.tau * 0.018 + self.phase[5])
        stroke = self._stroke_phase(frame)
        # The swimmer: four segments, the last one long, rippling with the stroke.
        lengths = (0.24, 0.24, 0.24, 0.44)
        x = cx + 0.7
        for k, length in enumerate(lengths):
            y = 0.12 + 0.05 * math.sin(k * 1.3 - stroke * 2 * math.pi) + (x - cx) * math.tan(tilt)
            r, ny = self._r(
                surface,
                x - length,
                y,
                length + 0.03,
                0.13 - 0.014 * k,
                angle=tilt,
                rough=0.03,
                seed=k,
            )
            self._body(surface, r, ny, rings=16)
            x -= 2 * length + 0.02
        # The path beneath, notched where the rough D flats dipped it.
        xs = _span(hw, -1.02, 1.02, 128)
        path = 0.46 + (xs - cx) * math.tan(tilt) + 0.012 * np.sin(xs * 4 + frame.tau * 0.03)
        notes = self._notes(frame, "bass", 6.0)
        if notes is not None:
            flats = notes[notes["midi"].astype(int) % 12 == 1]
            for onset, vel in zip(flats["onset"], flats["vel"], strict=True):
                where = (1 - (frame.t - onset) / 6.0) * 2.04 * hw - 1.02 * hw
                path = path + 0.07 * vel * np.exp(-(((xs - where) / 0.06) ** 2))
        self._stroke(surface, xs, path.astype(np.float32), self.pale * 0.85, 1.0)
        self._ribbon(
            surface,
            frame,
            "bass",
            xs,
            path.astype(np.float32) + 0.12,
            self.mid * 1.6,
            window=6.0,
            span=0.14,
            lo=26,
            hi=56,
            width=0.03,
            guide=0,
        )
        # In the Bridge the currents join into one line and parallel planes slide down.
        if bridge > 0.01:
            bar, phase = self._bar(frame)
            for k in range(6):
                y = -0.2 + 0.07 * k + 0.035 * (bar + phase) * (self._name(frame) == "Bridge")
                self._stroke(
                    surface,
                    xs,
                    (y + (xs / hw) * 0.12).astype(np.float32),
                    self.mid * 1.4,
                    0.45 * bridge,
                )
        join = 0.12 * bridge
        self._hands(
            surface,
            frame,
            (xs, np.full_like(xs, -0.6 + join)),
            (xs, np.full_like(xs, -0.36 - join)),
        )
        self._slots(
            surface,
            frame,
            [x * hw for x in (-0.55, -0.3, -0.05, 0.2)],
            0.78,
            0.05,
            kinds=("kick",),
            color=self.teal,
        )


class _HoleInTheReef(_Buoyant):
    """An engraved reef with a central opening that widens up the Ladder and holds in the Hole."""

    _REEF = (
        (-0.88, 0.76, 0.2, 0.22),
        (-0.66, 0.86, 0.19, 0.17),
        (-0.44, 0.78, 0.17, 0.21),
        (-0.24, 0.9, 0.18, 0.15),
        (0.24, 0.9, 0.18, 0.16),
        (0.44, 0.78, 0.18, 0.21),
        (0.66, 0.86, 0.19, 0.18),
        (0.88, 0.76, 0.2, 0.22),
    )

    def _opening(self, frame) -> float:
        if self._name(frame) == "Ladder":
            bar, phase = self._bar(frame)
            return 0.1 + 0.035 * (bar + phase)
        return self._eased(frame, {"Hole": 0.48, "Drop": 0.16, "A3": 0.12}, 0.1, 0.3)

    def _paint(self, surface, frame, arc):
        hw = self.hw
        name = self._name(frame)
        hole = name == "Hole"
        if not hole:
            self._water(surface, frame)
        width = self._opening(frame)
        reef = []
        for i, (fx, cy, rx, ry) in enumerate(self._REEF):
            cx = fx * hw + (0.0 if hole else 0.02 * math.sin(frame.tau * 0.03 + i))
            reef.append(
                self._r(surface, cx, cy, rx * hw, ry + 0.02 * self._mod[_BASS], rough=0.09, seed=i)
            )
        self._body(surface, *self._merge(reef), rings=34, gain=0.95)
        opening = np.clip((width * hw - np.abs(surface.u)) * 10, 0, 1) * np.clip(
            (surface.v - 0.4) * 6, 0, 1
        )
        self._cut(surface, opening)
        edge = np.clip(1 - np.abs(np.abs(surface.u) - width * hw) * 40, 0, 1) * np.clip(
            (surface.v - 0.55) * 4, 0, 1
        )
        surface.add(edge, self.pale, 0.4)
        if hole:
            return
        # The Ladder: one rung per bar climbing over the opening, a whole tone apart.
        if name == "Ladder":
            bar, _ = self._bar(frame)
            for k in range(min(bar + 1, 8)):
                y = 0.5 - 0.09 * k
                reach = (0.15 + 0.03 * k) * hw
                self._stroke(
                    surface,
                    np.array([-reach, reach], np.float32),
                    np.array([y, y], np.float32),
                    self.pale * 0.85,
                    1.0,
                )
        xs = _span(hw, -1.02, 1.02, 96)
        meet = min(1.0, sum(self._bar(frame)) / 6) if name == "Ladder" else 0.0
        self._hands(
            surface,
            frame,
            (xs, np.full_like(xs, -0.62 + 0.3 * meet)),
            (xs, np.full_like(xs, -0.08 - 0.3 * meet)),
        )
        self._ribbon(
            surface,
            frame,
            "bass",
            xs,
            np.full_like(xs, 0.3),
            self.mid * 1.6,
            window=5.0,
            span=0.14,
            lo=26,
            hi=56,
            width=0.032,
            guide=0.3,
        )
        # Kick cracks along the reef's crest, grouped three by three as the kit plays them.
        self._cracks(
            surface,
            frame,
            lambda p: ((p * 2 - 1) * 0.9 * hw, np.full_like(p, 0.58)),
            kind="kick",
            reach=0.2,
        )


# Three Moons, One Tide: key-centre pitch class (F, D flat, A) -> its body's centre (x as a
# fraction of the half width, y in scene units).
_MOON_BODIES = {5: (-0.55, 0.38), 1: (0.05, -0.36), 9: (0.6, 0.44)}


class _ThreeMoons(_Buoyant):
    """Three engraved moons joined by tide lines; the ostinato's seven beads circle the key."""

    def _key(self, frame) -> int:
        """Return the key centre: the latest F, D flat or A bass root since the section began.

        The Cycle's roots each sound for two bars, so the key holds until the next root rather
        than for a fixed window; reading the score from the section start keeps seeks stateless.
        """
        sections, index = self._place(frame)
        if index < 0 or sections[index].name not in ("Cycle", "Outro"):
            return 5
        since = frame.t - sections[index].start_s + 1e-6
        notes = frame.score.recent("bass", frame.t, since)
        for midi in notes["midi"][::-1]:
            pc = int(midi) % 12
            if pc in _MOON_BODIES:
                return pc
        return 5

    def _paint(self, surface, frame, arc):
        hw = self.hw
        self._water(surface, frame)
        key = self._key(frame)
        centres = {pc: (fx * hw, y) for pc, (fx, y) in _MOON_BODIES.items()}
        # Tide lines between the moons; the two touching the key moon run double.
        order = list(centres)
        self._layer.fill(0)
        self._detail.fill(0)
        for i, a in enumerate(order):
            b = order[(i + 1) % 3]
            (xa, ya), (xb, yb) = centres[a], centres[b]
            sx = np.linspace(xa, xb, 40, dtype=np.float32)
            sy = np.linspace(ya, yb, 40, dtype=np.float32) + 0.06 * np.sin(
                np.linspace(0, math.pi, 40, dtype=np.float32)
            )
            strong = key in (a, b)
            lines(surface, self._layer, sx, sy, 1.0 if strong else 0.4)
            if strong:
                lines(surface, self._detail, sx, sy + 0.03, 0.5)
        surface.add(self._layer, self.pale * 0.7)
        surface.add(self._detail, self.mid * 1.3)
        for pc, (cx, cy) in centres.items():
            radius = 0.36 if pc == key else 0.25
            self._shadow(
                surface, self._r(surface, cx + 0.05, cy + 0.05, radius, radius * 0.9)[0], 0.4
            )
            r, ny = self._r(surface, cx, cy, radius, radius * 0.9, rough=0.03, seed=pc)
            self._body(surface, r, ny, rings=28)
        cx, cy = centres[key]
        theta = np.linspace(0, 2 * math.pi, 120, dtype=np.float32)
        self._ribbon(
            surface,
            frame,
            "bass",
            cx + 0.2 * np.cos(theta),
            cy + 0.18 * np.sin(theta),
            self.mid,
            window=6.0,
            span=0.06,
            lo=26,
            hi=56,
            width=0.026,
            guide=0,
            carve=True,
        )
        # The ostinato: seven beads around the key moon, a gap where the 4 meets the 3.
        _, phase = self._bar(frame)
        beat = int(phase * 7) % 7
        self._detail.fill(0)
        for k in range(7):
            angle = -math.pi / 2 + (k + (0.5 if k >= 4 else 0)) * 2 * math.pi / 7.5
            angle += frame.tau * 0.02
            bx, by = cx + 0.56 * math.cos(angle), cy + 0.5 * math.sin(angle)
            size = 0.05 if k == beat and frame.energy else 0.03
            self._disc(surface, self._detail, bx, by, size)
        surface.add(self._detail, self.mid * 2.0, 0.85)
        loop_x = cx + 0.56 * np.cos(theta)
        loop_y = cy + 0.5 * np.sin(theta)
        self._ribbon(
            surface,
            frame,
            "piano",
            loop_x,
            loop_y,
            self.mid * 2.0,
            voice="left",
            window=4.0,
            span=0.08,
            lo=28,
            hi=72,
            guide=0.35,
        )
        fx, fy = centres[5]
        outro = self._name(frame) == "Outro"
        rx = (
            np.linspace(fx - 0.5, fx + 0.5, 64, dtype=np.float32)
            if outro
            else _span(hw, -1.02, 1.02, 96)
        )
        ry = np.full_like(rx, fy - 0.48 if outro else -0.78)
        self._ribbon(
            surface,
            frame,
            "memory",
            rx,
            ry + 0.05,
            self.mid * 1.3,
            window=6.0,
            span=0.14,
            lo=48,
            hi=92,
            width=0.012,
            guide=0,
        )
        self._ribbon(
            surface,
            frame,
            "piano",
            rx,
            ry,
            self.teal,
            voice="right",
            window=6.0,
            span=0.14,
            lo=55,
            hi=96,
        )
        sections, index = self._place(frame)
        if index >= 0 and outro and frame.t >= sections[index].end_s - self.bar_s:
            d = np.hypot(surface.u - fx, (surface.v - fy) / 0.9)
            surface.add(np.clip(1 - np.abs(d - 0.27) * 45, 0, 1), self.chalk, 0.85)
        self._cracks(
            surface, frame, lambda p: ((p * 2 - 1) * 0.8 * hw, np.full_like(p, 0.92)), kind="kick"
        )


class _EverybodyFloat(_Buoyant):
    """A cluster rests on the floor, lifts in the hooks and floats clear in the Coda."""

    _CLUSTER = (
        (0.0, 0.0, 0.17, 0.13),
        (0.21, 0.04, 0.14, 0.12),
        (-0.2, 0.05, 0.13, 0.1),
        (0.06, -0.16, 0.13, 0.1),
        (0.31, -0.1, 0.09, 0.08),
        (-0.1, 0.17, 0.12, 0.08),
        (-0.32, -0.08, 0.09, 0.08),
    )

    def _paint(self, surface, frame, arc):
        hw = self.hw
        targets = {f"Hook{n}": 0.12 for n in range(1, 5)}
        targets.update({"Breakdown": 0.06, "Outro": lambda f: 0.12 + 0.22 * f, "Coda": 0.42})
        lift = self._eased(frame, targets, 0.0, 1.8) + 0.03 * float(self._mod[_BASS])
        self._water(surface, frame, rise=min(1.0, lift * 2.5))
        floor = 0.84
        self._cut(surface, np.clip((surface.v - floor) * 30, 0, 1))
        xs = _span(hw, -1.02, 1.02, 96)
        self._stroke(surface, xs, np.full_like(xs, floor), self.pale * 0.6, 0.8)
        # The cluster's shadow on the floor spreads and fades as the cluster leaves it.
        spread = 0.5 + 1.2 * lift
        shadow = self._r(surface, -0.12 * hw, floor - 0.02, 0.45 * hw * spread, 0.05)[0]
        self._shadow(surface, shadow, 0.55 / spread)
        base_y = floor - 0.3 - lift
        r, ny = self._merge(
            [
                self._r(
                    surface,
                    -0.12 * hw + dx * hw * 1.05,
                    base_y + dy * 1.4,
                    rx * 1.6,
                    ry * 1.5,
                    rough=0.04,
                    seed=i,
                )
                for i, (dx, dy, rx, ry) in enumerate(self._CLUSTER)
            ]
        )
        self._body(surface, r, ny, rings=20)
        self._ribbon(
            surface,
            frame,
            "bass",
            xs,
            np.full_like(xs, floor - 0.08),
            self.mid * 1.7,
            window=5.0,
            span=0.12,
            lo=26,
            hi=56,
            width=0.03,
            guide=0,
        )
        coda = self._eased(frame, {"Coda": 1.0}, 0.0, 3.0)
        if coda > 0.01:
            under = base_y + 0.28 + 0.02 * np.sin(self.q * 4)
            self._stroke(surface, (self.q * 0.4 - 0.12) * hw, under, self.chalk, 1.0 * coda)
        swap = self._eased(frame, {"A2": 1.0}, 0.0, 1.0)
        melody, other = ("left", "right") if swap > 0.5 else ("right", "left")
        rows = (-0.68 + 0.24 * swap, -0.44 - 0.24 * swap)
        for voice, row, color, lo, hi in (
            (melody, rows[0], self.teal, 40, 96),
            (other, rows[1], self.mid * 2.0, 28, 84),
        ):
            self._ribbon(
                surface,
                frame,
                "piano",
                xs,
                np.full_like(xs, row),
                color,
                voice=voice,
                window=6.0,
                span=0.16,
                lo=lo,
                hi=hi,
            )
        self._slots(
            surface,
            frame,
            [x * hw for x in (-0.6, -0.36, -0.12, 0.12)],
            -0.95 + 0.0,
            0.035,
            color=self.pale,
        )


_SCENES = {
    "seam": _Seam,
    "shoal": _Shoal,
    "shelf": _Shelf,
    "fault": _Fault,
    "hollow": _Hollow,
    "estuary": _Estuary,
    "borrowed-light": _BorrowedLight,
    "shoal-in-sevens": _ShoalInSevens,
    "slack-water": _SlackWater,
    "up-for-air": _UpForAir,
    "lopsided-swim": _LopsidedSwim,
    "hole-in-the-reef": _HoleInTheReef,
    "three-moons-one-tide": _ThreeMoons,
    "everybody-float": _EverybodyFloat,
}


def build_scene(movement: Movement) -> Scene:
    """Construct a seeded painter for a movement of The Shape That Stays or Buoyant.

    Args:
        movement: Immutable metadata with the scene key, palette and stable seed.

    Returns:
        A new scene owning its material, smoothing and exact held-image cache.

    Raises:
        ValueError: The movement names no known undertow scene.
    """
    try:
        painter = _SCENES[movement.scene]
    except KeyError as error:
        raise ValueError(f"unknown undertow scene: {movement.scene}") from error
    return painter(movement)
