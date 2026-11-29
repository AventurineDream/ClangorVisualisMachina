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
    """Shared Buoyant geometry: section-eased values, bar phase and the two hand currents.

    Section-driven values are stateless functions of the score position, so a seek rebuilds
    the same picture; zero energy (still motion) ignores sections and uses the defaults.
    """

    def __init__(self, movement: Movement):
        super().__init__(movement)
        self.teal = linear(_TEAL)
        numerator, denominator = movement.meter or (4, 4)
        self.bar_s = numerator * 4 / denominator * 60 / (movement.bpm or 120)

    def _marks(self, surface, frame):
        """Buoyant draws its own score marks inside each composition."""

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

    def _level(self, frame, part, decay_s=0.5, **query) -> float:
        if not frame.energy or frame.score is None:
            return 0.0
        return frame.score.level(part, frame.t, decay_s=decay_s, **query)

    def _hands(self, surface, frame, right_y, left_y, *, spread=1.0, only_playing=False, amp=0.06):
        """Two fine currents: the right hand teal, the left hand a mineral grey."""
        for hand, row, color in ((_RIGHT, right_y, self.teal), (_LEFT, left_y, self.mid * 1.7)):
            weight = 0.8
            if only_playing:
                weight = 0.85 * min(1.0, 2.5 * float(self._mod[hand]))
                if weight < 0.02:
                    continue
            y = row + (amp + 0.09 * self._mod[hand]) * np.sin(
                self.q * 3.2 * spread + frame.tau * 0.04 + self.phase[hand]
            )
            self._stroke(surface, self._x, y, color, weight)
            self._stroke(surface, self._x, y + 0.03, color * 0.3, weight * 0.35)

    def _blob(self, cx, cy, rx, ry, surface, rough=0.03, seed=0, angle=0.0):
        """Return soft coverage of a rough ellipse in normalized coordinates."""
        u, v = self._u - cx, surface.v - cy
        if angle:
            c, s = math.cos(angle), math.sin(angle)
            u, v = u * c + v * s, v * c - u * s
        r = np.hypot(u / rx, v / ry)
        r = r + rough * np.sin(np.arctan2(v, u) * 3 + self.phase[seed % 12])
        return np.clip((1 - r) * 14, 0, 1)

    def _fractures(self, surface, frame, kind, xs, y, length=0.05, window=None):
        """Draw one short crack per recent hit of `kind`, at x positions given by bar phase."""
        if not frame.energy or frame.score is None:
            return
        notes = frame.score.recent("drums", frame.t, window or self.bar_s)
        if kind is not None:
            if kind not in frame.score.kinds:
                return
            notes = notes[notes["kind"] == frame.score.kinds.index(kind)]
        if not len(notes):
            return
        sections, index = self._place(frame)
        origin = sections[index].start_s if index >= 0 else 0.0
        phase = ((notes["onset"] - origin) / self.bar_s) % 1
        age = np.clip((frame.t - notes["onset"]) / (window or self.bar_s), 0, 1)
        x = (xs[0] + (xs[1] - xs[0]) * phase) * surface.half_w
        reach = length * (1 - age)
        self._detail.fill(0)
        segments(
            surface, self._detail, x, y - reach, x + 0.3 * reach, y + reach, 0.7 * notes["vel"]
        )
        surface.add(self._detail, self.chalk if self.chalk[2] > self.chalk[0] else self.mid * 2)


class _BorrowedLight(_Buoyant):
    """A surface line bends toward a tilted body in the hooks; amber lines it in the last two."""

    def _paint(self, surface, frame, arc):
        u, v = self._u, surface.v
        center = 0.56 - 0.11 * u + 0.015 * math.sin(frame.tau * 0.03)
        thick = 0.2 + 0.025 * self._mod[_BASS] + 0.02 * np.sin(u * 11 + self.phase[2])
        body = np.clip((thick - np.abs(v - center)) * 18, 0, 1) * np.clip(
            (0.96 - np.abs(u + 0.06)) * 6, 0, 1
        )
        self._paint_body(surface, body)
        hooks = {f"Hook{n}": 1.0 for n in range(1, 5)}
        bend = self._eased(frame, hooks, 0.0, 1.6)
        y = (
            -0.74
            + 0.008 * np.sin(self.q * 9 + frame.tau * 0.02)
            + 0.3 * bend * np.exp(-((self.q * 1.25) ** 2))
        )
        self._stroke(surface, self._x, y, self.mid * 1.4, 0.75)
        amber = bend * self._eased(frame, {"Hook3": 1.0, "Hook4": 1.0}, 0.0, 3.0)
        if amber > 0.01:
            self._stroke(surface, self._x, y + 0.014, self.chalk * 0.8, 0.9 * amber)
        self._hands(surface, frame, -0.36 + 0.12 * bend, -0.18 + 0.06 * bend)
        if self._level(frame, "bass", 0.3, voice="pedal") > 0.05:
            self._stroke(surface, self._x * 0.8, np.full_like(self.q, 0.3), self.mid * 1.2, 0.7)
        # Three kick cracks per verse bar; the empty fourth slot draws nothing.
        self._fractures(surface, frame, "kick", (-0.62, 0.62), 0.1)


class _ShoalInSevens(_Buoyant):
    """Seven small bodies in groups of two, two and three, turned by the bass's riff."""

    _OFFSETS = (
        (0.0, 0.0),
        (0.13, 0.03),
        (0.35, -0.03),
        (0.48, 0.02),
        (0.7, 0.0),
        (0.83, -0.04),
        (0.96, 0.03),
    )

    def _heading(self, frame) -> float:
        if not frame.energy or frame.score is None:
            return 0.2 * math.sin(frame.tau * 0.05)
        notes = frame.score.recent("bass", frame.t, 6.0)
        turns = ((notes["midi"] % 7) - 3) * 0.09 * np.exp((notes["onset"] - frame.t) / 2.0)
        return float(np.clip(np.sum(turns), -0.6, 0.6))

    def _paint(self, surface, frame, arc):
        heading = self._heading(frame)
        count = 7
        name = self._name(frame)
        if name == "Air":
            count = 1
        elif name == "Outro":
            count = max(1, 7 - self._bar(frame)[0])
        cx = -0.5 + 0.2 * math.sin(frame.tau * 0.022 + self.phase[3])
        cy = 0.52 + 0.04 * math.sin(frame.tau * 0.031)
        for i, (dx, dy) in enumerate(self._OFFSETS[:count]):
            x = cx + dx * math.cos(heading) - dy * math.sin(heading)
            y = cy + dx * math.sin(heading) + dy * math.cos(heading)
            self._paint_body(
                surface, self._blob(x, y, 0.075, 0.085, surface, 0.06, i, heading), 0.95
            )
        # Cracks in the black between the bodies, one per scored hit.
        self._fractures(surface, frame, None, (cx - 0.1, cx + 1.06), cy - 0.2, 0.05, 0.6)
        self._hands(surface, frame, -0.46, -0.3, only_playing=True)


class _SlackWater(_Buoyant):
    """A heavy body rocks 3+2 and freezes in the Stops, where teal points build a row."""

    def _lean(self, frame) -> float:
        if self._name(frame) == "Stops":
            return 0.07
        phase = self._bar(frame)[1] * 5
        return 0.07 * (phase / 3 if phase < 3 else (5 - phase) / 2) - 0.02

    def _paint(self, surface, frame, arc):
        name = self._name(frame)
        thin = 1.0
        if name == "Solo":
            thin = 0.7 + 0.3 * min(1.0, 3 * float(self._mod[_BASS]))
        lean = self._lean(frame)
        body = self._blob(-0.34, 0.56, 0.5, 0.27 * thin, surface, 0.04, 2, lean)
        self._paint_body(surface, body)
        base = np.full_like(self.q, 0.86)
        self._stroke(
            surface,
            self._x * 0.75 - 0.25 * surface.half_w,
            base,
            self.mid * 1.3,
            0.5 + 0.6 * float(self._mod[_BASS]),
        )
        self._hands(surface, frame, -0.42, -0.26, amp=0.04)
        points_drawn = self._stop_points(surface, frame)
        if points_drawn and name in ("Hook3", "Hook4", "Outro"):
            x, y = points_drawn[-1]
            ring = np.clip((0.02 - np.abs(np.hypot(self._u - x, surface.v - y) - 0.045)) * 60, 0, 1)
            surface.add(ring, self.chalk, 0.7)
        self._fractures(surface, frame, None, (-0.7, 0.3), 0.3, 0.05)

    def _stop_points(self, surface, frame):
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
        chosen = [(-0.62 + 0.16 * k, -0.62) for k in range(int(mask.sum()))]
        if chosen:
            self._detail.fill(0)
            xs = np.array([c[0] for c in chosen], np.float32) * surface.half_w
            ys = np.array([c[1] for c in chosen], np.float32)
            points(surface, self._detail, xs, ys, 1.6)
            surface.add(self._detail, self.teal)
        return chosen


class _UpForAir(_Buoyant):
    """A large body rises one step per note in the Space and stays a fixed step higher."""

    _RISE = 0.2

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
        lift = self._height(frame)
        cy = 0.97 - lift
        body = self._blob(0.16, cy, 0.72, 0.34, surface, 0.03, 4)
        self._paint_body(surface, body)
        if self._name(frame) == "Coda":
            # The rim spans only the body's own width, never the whole frame.
            x = 0.16 + 0.7 * self.q
            top = cy - 0.34 * np.sqrt(np.clip(1 - ((x - 0.16) / 0.72) ** 2, 0, 1))
            self._stroke(surface, x * surface.half_w, top - 0.01, self.chalk * 0.75, 0.7)
        self._hands(surface, frame, -0.5 - lift * 0.5, -0.3 - lift * 0.5, spread=0.6)
        glide = self._level(frame, "bass", 0.4, voice="glide")
        if glide > 0.02:
            sections, index = self._place(frame)
            frac = float(np.clip((frame.t - (sections[index].end_s - 2.0)) / 2.0, 0, 1))
            x = np.linspace(-0.9, -0.9 + 1.5 * frac, 40, dtype=np.float32)
            self._stroke(
                surface, x * surface.half_w, 0.8 - 0.45 * (x + 0.9) / 1.5, self.mid * 1.6, 0.8
            )
        self._fractures(surface, frame, "snare", (-0.5, 0.5), 0.2, 0.06)


class _LopsidedSwim(_Buoyant):
    """A long swimmer strokes three short and one long; its path dips on each D flat."""

    def _stroke_phase(self, frame) -> float:
        eighth = self._bar(frame)[1] * 9
        if eighth < 6:
            return (eighth % 2) / 2
        return (eighth - 6) / 3

    def _paint(self, surface, frame, arc):
        tilt = 0.07 * self._eased(frame, {"Bridge": 1.0}, 0.0, 1.5)
        u = self._u * math.cos(tilt) + surface.v * math.sin(tilt)
        v = surface.v * math.cos(tilt) - self._u * math.sin(tilt)
        dip = 0.0
        if frame.energy and frame.score is not None:
            notes = frame.score.recent("bass", frame.t, 3.0)
            flats = notes[notes["midi"].astype(int) % 12 == 1]
            dip = 0.08 * float(
                np.tanh(np.sum(flats["vel"] * np.exp((flats["onset"] - frame.t) / 0.8)))
            )
        cx = -0.1 + 0.35 * math.sin(frame.tau * 0.018 + self.phase[5])
        stroke = self._stroke_phase(frame)
        spine = 0.36 + 0.04 * np.sin((u - cx) * 7 - stroke * 2 * math.pi)
        profile = np.clip(1 - ((u - cx) / 0.62) ** 2, 0, 1) ** 0.6
        body = np.clip((0.085 * profile - np.abs(v - spine)) * 40, 0, 1)
        self._paint_body(surface, body)
        path = 0.56 + dip + 0.012 * np.sin(self.q * 5 + frame.tau * 0.03)
        self._stroke(surface, self._x, path, self.mid * 1.3, 0.6)
        join = self._eased(frame, {"Bridge": 1.0}, 0.0, 1.5)
        step = 0.035 * self._bar(frame)[0] * join if self._name(frame) == "Bridge" else 0.0
        right = -0.42 + 0.08 * join + step
        left = -0.26 - 0.08 * join + step
        self._hands(surface, frame, right, left)
        if self._name(frame) != "Bridge":
            self._fractures(surface, frame, "kick", (-0.6, 0.6), 0.16, 0.04)


class _HoleInTheReef(_Buoyant):
    """A reef with a central opening that widens up the Ladder and holds in the Hole."""

    _BLOBS = (
        (-0.85, 0.78, 0.22, 0.2),
        (-0.6, 0.86, 0.2, 0.16),
        (-0.38, 0.8, 0.18, 0.19),
        (-0.15, 0.9, 0.2, 0.14),
        (0.12, 0.88, 0.2, 0.15),
        (0.34, 0.8, 0.19, 0.2),
        (0.58, 0.85, 0.2, 0.17),
        (0.82, 0.78, 0.22, 0.21),
    )

    def _opening(self, frame) -> float:
        name = self._name(frame)
        if name == "Ladder":
            bar, phase = self._bar(frame)
            return 0.1 + 0.035 * (bar + phase)
        return self._eased(frame, {"Hole": 0.5, "Drop": 0.16, "A3": 0.12}, 0.1, 0.3)

    def _paint(self, surface, frame, arc):
        hole = self._name(frame) == "Hole"
        drift = 0.0 if hole else 0.02 * math.sin(frame.tau * 0.03)
        reef = np.zeros_like(surface.v)
        for i, (cx, cy, rx, ry) in enumerate(self._BLOBS):
            reef = np.maximum(
                reef, self._blob(cx + drift, cy, rx, ry + 0.02 * self._mod[_BASS], surface, 0.08, i)
            )
        width = self._opening(frame)
        reef *= np.clip((np.abs(self._u) - width) * 12, 0, 1)
        self._paint_body(surface, reef)
        self._cut(
            surface,
            np.clip((width - np.abs(self._u)) * 12, 0, 1) * np.clip((surface.v - 0.4) * 6, 0, 1),
        )
        if not hole:
            ladder = self._name(frame) == "Ladder"
            meet = (self._bar(frame)[0] + self._bar(frame)[1]) / 6 if ladder else 0.0
            meet = min(meet, 1.0)
            self._hands(surface, frame, -0.55 + 0.25 * meet, -0.1 - 0.2 * meet)
            self._fractures(surface, frame, "kick", (-0.7, 0.7), 0.6, 0.045)


# Three Moons, One Tide: key-centre pitch class (F, D flat, A) -> its body's centre.
_MOON_BODIES = {5: (-0.52, 0.42), 1: (0.06, -0.34), 9: (0.62, 0.5)}


class _ThreeMoons(_Buoyant):
    """Three pale bodies in a lopsided triangle; the key's body carries the looping current."""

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
        key = self._key(frame)
        for pc, (cx, cy) in _MOON_BODIES.items():
            radius = 0.2 if pc == key else 0.15
            self._paint_body(
                surface, self._blob(cx, cy, radius, radius * 0.9, surface, 0.04, pc), 0.9
            )
        cx, cy = _MOON_BODIES[key]
        angle = self.theta + frame.tau * 0.25
        wobble = 1 + 0.12 * self._mod[_LEFT] * np.sin(self.theta * 3)
        self._stroke(
            surface,
            (cx + 0.3 * wobble * np.cos(angle)) * surface.half_w,
            cy + 0.25 * wobble * np.sin(angle),
            self.mid * 1.8,
            0.75,
        )
        fx, fy = _MOON_BODIES[5]
        right_x = (fx + 0.45 * self.q) * surface.half_w if self._name(frame) == "Outro" else self._x
        right_y = (fy - 0.42 if self._name(frame) == "Outro" else -0.72) + (
            0.05 + 0.08 * self._mod[_RIGHT]
        ) * np.sin(self.q * 3 + frame.tau * 0.04)
        self._stroke(surface, right_x, right_y, self.teal, 0.8)
        sections, index = self._place(frame)
        if (
            index >= 0
            and sections[index].name == "Outro"
            and frame.t >= sections[index].end_s - self.bar_s
        ):
            rim = np.clip(
                (0.018 - np.abs(np.hypot(self._u - fx, (surface.v - fy) / 0.9) - 0.205)) * 60, 0, 1
            )
            surface.add(rim, self.chalk, 0.75)
        self._fractures(surface, frame, "kick", (-0.6, 0.6), 0.9, 0.04)


class _EverybodyFloat(_Buoyant):
    """A cluster rests on the floor, lifts in the hooks and floats clear in the Coda."""

    _CLUSTER = (
        (0.0, 0.0, 0.169, 0.13),
        (0.208, 0.039, 0.143, 0.117),
        (-0.195, 0.052, 0.13, 0.104),
        (0.065, -0.156, 0.13, 0.104),
        (0.312, -0.104, 0.091, 0.078),
        (-0.104, 0.169, 0.117, 0.078),
        (-0.325, -0.078, 0.091, 0.078),
    )

    def _paint(self, surface, frame, arc):
        targets = {f"Hook{n}": 0.1 for n in range(1, 5)}
        targets.update({"Breakdown": 0.05, "Outro": lambda f: 0.1 + 0.18 * f, "Coda": 0.36})
        lift = self._eased(frame, targets, 0.0, 1.8) + 0.03 * float(self._mod[_BASS])
        floor = 0.86
        self._cut(surface, np.clip((surface.v - floor) * 30, 0, 1))
        self._stroke(surface, self._x, np.full_like(self.q, floor), self.mid * 0.6, 0.5)
        base_y = floor - 0.15 - lift
        cover = np.zeros_like(surface.v)
        for i, (dx, dy, rx, ry) in enumerate(self._CLUSTER):
            cover = np.maximum(cover, self._blob(-0.12 + dx, base_y + dy, rx, ry, surface, 0.04, i))
        self._paint_body(surface, cover)
        coda = self._eased(frame, {"Coda": 1.0}, 0.0, 3.0)
        if coda > 0.01:
            under = base_y + 0.15 + 0.02 * np.sin(self.q * 4)
            self._stroke(
                surface,
                (self.q * 0.32 - 0.12) * surface.half_w,
                under,
                self.chalk * 0.8,
                0.8 * coda,
            )
        swap = self._eased(frame, {"A2": 1.0}, 0.0, 1.0)
        melody, other = (_LEFT, _RIGHT) if swap > 0.5 else (_RIGHT, _LEFT)
        for hand, row, color in (
            (melody, -0.62 + 0.2 * swap, self.teal),
            (other, -0.42 - 0.2 * swap, self.mid * 1.7),
        ):
            y = row + (0.05 + 0.09 * self._mod[hand]) * np.sin(
                self.q * 3 + frame.tau * 0.04 + self.phase[hand]
            )
            self._stroke(surface, self._x, y, color, 0.8)
        self._fractures(surface, frame, None, (-0.6, 0.6), floor - 0.04, 0.035)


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
