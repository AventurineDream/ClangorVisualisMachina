"""Paint The Forest Has a Pocket's six groove-locked worlds for the mosaic Stage.

Each chapter draws its own picture of the album's pocket: a root lattice, hinged rain,
a bent spiral, elbowed canopy, five fern spaces and a braided river. Geometry follows
picture time and smoothed musical envelopes; score notes place only small marks.
The painter is independent of the A-01 forest visuals, which keep their own family.
Only a zero picture step, from still motion or a held clock, freezes the picture; zero
energy and silence clear audio-driven terms while geometry continues with picture time.
No state is global.
"""

from __future__ import annotations

import math

import numpy as np

from ..color import linear
from ..draw import ease_in_out, lines, points, segments
from ..scene import Frame, Movement, Scene
from ..surface import Surface

_FLOOR = linear("#060d0b")
_DEFAULT_PALETTE = ("#091c18", "#497453", "#d0b575")
# Envelopes follow a first-order 0.65 s time constant in picture time;
# light is never gated on each beat.
_SMOOTH_S = 0.65
_MARK_WINDOW_S = 2.2
_BASS, _GUITAR, _HARP, _KICK, _SNARE, _HAT, _SECTION, _GUST = range(8)
_CHANNELS = 8


class _Pocket(Scene):
    """Share groove-locked smoothing, held pictures and note marks across chapters.

    Subclasses paint geometry in `_paint` and place note marks in `_place`. `MARKS`
    lists the score parts whose recent notes receive a small point each frame.
    """

    MARKS: tuple[str, ...] = ("harp", "guitar")

    def __init__(self, movement: Movement):
        super().__init__(movement)
        palette = movement.palette or _DEFAULT_PALETTE
        self.deep, self.mid, self.lit = (linear(c) for c in palette[:3])
        self.bpm = movement.bpm or 96.0
        rng = np.random.default_rng(movement.seed)
        self.jitter = rng.uniform(-1, 1, (6, 17, 2)).astype(np.float32)
        self.drops = rng.uniform(0, 1, (120, 3)).astype(np.float32)
        self.spores = rng.uniform(0, 1, (80, 3)).astype(np.float32)
        self.bend = rng.uniform(0, 1, (13, 5)).astype(np.float32)
        self.q = np.linspace(0, 1, 64, dtype=np.float32)
        self._shape = None
        self._held = None
        self._mod = np.zeros(_CHANNELS, dtype=np.float32)
        self._target = np.zeros_like(self._mod)

    def resize(self, surface: Surface) -> None:
        """Rebuild the soil-to-sky backdrop, vignette and scratch layers for a canvas.

        Args:
            surface: Target canvas; musical and picture clocks are not advanced.
        """
        self._shape = surface.rgb.shape
        self._half_w = surface.half_w
        self._layer = surface.layer()
        self._detail = surface.layer()
        self._held = None
        u = surface.u / surface.half_w
        v = surface.v
        self._texture = (
            1
            + 0.06 * np.sin(u * 45 + v * 17 + self.jitter[0, 0, 0])
            + 0.04 * np.sin(v * 63 - u * 19 + self.jitter[0, 0, 1])
        ).astype(np.float32)
        y = (v + 1) * 0.5
        self._background = np.empty_like(surface.rgb)
        for channel in range(3):
            self._background[..., channel] = (
                np.interp(
                    y,
                    (0, 0.6, 1),
                    (self.deep[channel] * 0.5, self.mid[channel] * 0.25, _FLOOR[channel]),
                )
                * self._texture
            )
        self._vignette = np.clip(1.06 - 0.3 * (v**2 + u**2), 0.2, 1).astype(np.float32)

    def seek(self) -> None:
        """Drop held pixels and smoothed deformation after a discontinuous clock jump."""
        self._held = None
        self._mod.fill(0)

    def _progress(self, frame: Frame) -> float:
        """Return the movement's eased picture progress, clamped to 0..1."""
        return float(ease_in_out(frame.tau / max(self.movement.duration_s, 1)))

    def _signals(self, frame: Frame) -> None:
        """Smooth this picture's musical targets into `self._mod`; zero energy clears them.

        Levels and score velocities arrive already scaled by energy from Stage, so this
        method only selects the channels and integrates them over picture time.
        """
        target = self._target
        target.fill(0)
        if frame.energy:
            level, score, t = frame.levels, frame.score, frame.t
            target[_BASS] = level.slow_bass
            target[_GUITAR] = level.mid
            target[_HARP] = level.treble
            target[_KICK] = level.kick
            target[_SNARE] = level.snare
            target[_HAT] = level.hat
            if score is not None:
                target[_BASS] = max(target[_BASS], score.level("bass", t, decay_s=0.8))
                target[_GUITAR] = max(target[_GUITAR], score.level("guitar", t, decay_s=0.5))
                target[_HARP] = max(target[_HARP], score.level("harp", t, decay_s=1.2))
                target[_KICK] = max(
                    target[_KICK], score.level("drums", t, decay_s=0.15, kind="kick")
                )
                target[_SNARE] = max(
                    target[_SNARE], score.level("drums", t, decay_s=0.15, kind="snare")
                )
                target[_HAT] = max(target[_HAT], score.level("drums", t, decay_s=0.1, kind="hat"))
                # Rain noise gives a short gust cue; moving rain continues with picture time.
                target[_GUST] = score.level("rain", t, decay_s=2.5)
            if frame.section is not None:
                target[_SECTION] = frame.section.intensity
        blend = -math.expm1(-max(frame.dt, 0) / _SMOOTH_S)
        self._mod += (target - self._mod) * blend
        if frame.energy == 0:
            self._mod.fill(0)

    def _stroke(self, surface, x, y, color, weight=1.0):
        """Add one scalar polyline layer tinted with `color`; weights follow `lines`."""
        self._layer.fill(0)
        lines(surface, self._layer, x, y, weight)
        surface.add(self._layer, color)

    def _marks(self, surface: Surface, frame: Frame) -> None:
        """Place a point for each recent note of `MARKS`; silent or zero-energy frames skip."""
        if not frame.energy or frame.score is None:
            return
        for part in self.MARKS:
            notes = frame.score.recent(part, frame.t, _MARK_WINDOW_S)[-24:]
            if not len(notes):
                continue
            age = frame.t - notes["onset"]
            x, y = self._place(part, notes, age, frame)
            self._detail.fill(0)
            points(
                surface,
                self._detail,
                x,
                y,
                notes["vel"] * np.sin(np.pi * age / _MARK_WINDOW_S) * 0.6,
            )
            surface.add(self._detail, self.lit, 0.8)

    def _atmosphere(self, surface: Surface, frame: Frame) -> None:
        """Drift dim, seeded spores through the scene with a smooth fade at each wrap.

        Args:
            surface: Canvas to accumulate into.
            frame: Picture clock drives the drift; no audio signal changes its light.
        """
        seed = self.spores
        phase = (seed[:, 1] + frame.tau * (0.018 + 0.006 * seed[:, 0])) % 1.0
        fade = np.sin(np.pi * phase) ** 2
        x = (seed[:, 0] * 2 - 1) * self._half_w * 0.92
        x += 0.015 * np.sin(frame.tau * 0.04 + seed[:, 2] * (2 * np.pi))
        y = 1.05 - 2.1 * phase
        self._detail.fill(0)
        points(surface, self._detail, x, y, fade * (0.025 + 0.045 * seed[:, 2]))
        surface.add(self._detail, self.lit, 0.25)

    def _paint(self, surface: Surface, frame: Frame, arc: float) -> None:
        """Paint this chapter's geometry; implemented by each painter."""
        raise NotImplementedError

    def _place(self, part, notes, age, frame: Frame):
        """Return scene coordinates of the marks for `notes`; implemented by each painter."""
        raise NotImplementedError

    def render(self, surface: Surface, frame: Frame) -> None:
        """Paint one complete chapter, holding exactly when picture dt is zero.

        Args:
            surface: Linear-light output mutated in place.
            frame: Musical instant; tau and dt are picture seconds. Zero energy
                suppresses score, section, integrator and audio-clock influence.
        """
        if self._shape != surface.rgb.shape:
            self.resize(surface)
        if frame.dt == 0 and self._held is not None:
            surface.rgb[:] = self._held
            return
        surface.rgb[:] = self._background
        self._signals(frame)
        self._paint(surface, frame, self._progress(frame))
        self._atmosphere(surface, frame)
        self._marks(surface, frame)
        surface.rgb *= self._vignette[..., None]
        if self._held is None:
            self._held = np.empty_like(surface.rgb)
        self._held[:] = surface.rgb


class _Root(_Pocket):
    """Grow a rectilinear root lattice whose nodes are where the bass takes root."""

    MARKS = ("bass", "harp")

    def __init__(self, movement: Movement):
        super().__init__(movement)
        self.cols = np.linspace(-0.95, 0.95, 17, dtype=np.float32)
        self.rows = np.linspace(-0.5, 0.95, 6, dtype=np.float32)

    def _lattice(self, frame: Frame):
        x = self.cols[None, :] * self._half_w + 0.012 * self.jitter[..., 0]
        y = self.rows[:, None] + 0.012 * self.jitter[..., 1]
        # The kick pushes the lattice in a slow wave; the quarter-note breath is geometry only.
        breath = math.sin(2 * math.pi * frame.tau * self.bpm / 60)
        push = self._mod[_KICK] * 0.03 + 0.004 * breath
        return x, y + push * np.sin(x * 3 - frame.tau * 0.4)

    def _paint(self, surface, frame, arc):
        x, y = self._lattice(frame)
        rows = np.arange(6, dtype=np.float32)
        reveal = ease_in_out(np.clip(arc * 1.4 - (5 - rows) * 0.12, 0, 1)).astype(np.float32)
        self._stroke(surface, x, y, self.mid, (0.4 + 0.9 * self._mod[_BASS]) * reveal)
        columns = np.arange(17, dtype=np.float32)
        falloff = np.abs(columns - 8) * 0.04
        center = ease_in_out(np.clip(arc * 1.5 - falloff, 0, 1)).astype(np.float32)
        weight = (0.3 + 0.7 * self._mod[_GUITAR]) * center
        self._stroke(surface, x.T, y.T, self.mid * 0.7, weight)
        self._detail.fill(0)
        points(surface, self._detail, x, y, (0.02 + 0.1 * self._mod[_BASS]) * reveal[:, None])
        surface.add(self._detail, self.lit, 0.6)

    def _place(self, part, notes, age, frame: Frame):
        x, y = self._lattice(frame)
        node = notes["midi"].astype(int) % 102
        rows, cols = node // 17, node % 17
        return x[rows, cols], y[rows, cols]


class _Rain(_Pocket):
    """Pass slanted rain through seven hinges whose knuckles flex with the snare."""

    MARKS = ("guitar", "harp")

    def __init__(self, movement: Movement):
        super().__init__(movement)
        self.hinges = np.linspace(-0.8, 0.8, 7, dtype=np.float32)
        self.knuckles = np.linspace(-1.05, 1.05, 22, dtype=np.float32)
        self.ripple = np.linspace(-1, 1, 256, dtype=np.float32)

    def _hinge_x(self, tau: float):
        sway = np.sin(tau * 0.9 + np.arange(7, dtype=np.float32) * 1.3)
        return (self.hinges * self._half_w + 0.03 * self._mod[_SNARE] * sway).astype(np.float32)

    def _paint(self, surface, frame, arc):
        tau = frame.tau
        hx = self._hinge_x(tau)
        index = np.arange(7, dtype=np.float32)
        bow = 0.012 * np.sin(self.knuckles[None, :] * 5 + tau * 0.4 + index[:, None])
        x = (hx[:, None] + bow).astype(np.float32)
        y = np.broadcast_to(self.knuckles, x.shape)
        reveal = ease_in_out(np.clip(arc * 1.3 - index * 0.06, 0, 1)).astype(np.float32)
        self._stroke(surface, x, y, self.mid * 0.9, (0.6 + 0.6 * self._mod[_GUITAR]) * reveal)
        self._detail.fill(0)
        points(
            surface,
            self._detail,
            x[:, ::3],
            y[:, ::3],
            (0.05 + 0.1 * self._mod[_SNARE]) * reveal[:, None],
        )
        surface.add(self._detail, self.lit, 0.5)
        slant = 0.22 + 0.25 * self._mod[_GUST]
        for depth in range(3):
            drops = self.drops[depth::3]
            speed = 0.12 + depth * 0.08
            length = (0.04 + depth * 0.035) * (0.8 + arc * 0.4)
            dx = (drops[:, 0] * 2 - 1) * self._half_w * 1.2
            phase = (drops[:, 1] + tau * speed / 2.2) % 1
            dy = phase * 2.2 - 1.1
            fade = np.sin(np.pi * phase) ** 2
            self._layer.fill(0)
            segments(
                surface,
                self._layer,
                dx,
                dy,
                dx + slant * length,
                dy + length,
                (0.2 + depth * 0.15) * fade,
            )
            surface.add(self._layer, self.lit if depth == 2 else self.mid, 0.5)
        xs = self.ripple * self._half_w
        for offset in (0.0, 0.07):
            ys = 0.7 + offset + 0.02 * self._mod[_HAT] * np.sin(xs * 16 - tau)
            self._stroke(surface, xs, ys, self.mid * 0.4, 0.6)

    def _place(self, part, notes, age, frame: Frame):
        midi = notes["midi"].astype(int)
        return self._hinge_x(frame.tau)[midi % 7], self.knuckles[(midi * 3) % 22]


class _Spiral(_Pocket):
    """Unwind a three-arm bark spiral whose arms bend with the guitar's weight."""

    MARKS = ("guitar", "harp")

    def __init__(self, movement: Movement):
        super().__init__(movement)
        self.path = np.linspace(0, 1, 160, dtype=np.float32)[None, :]
        self.arms = (np.arange(3, dtype=np.float32) * (2 * np.pi / 3))[:, None]

    def _arms_xy(self, frame: Frame, arc: float):
        theta = self.path * (4 * np.pi) * (0.35 + 0.65 * arc)
        r = 0.03 * np.exp(0.28 * theta)
        angle = theta + self.arms + frame.tau * 0.05
        angle = angle + 0.35 * self._mod[_GUITAR] * np.sin(r * 5 - frame.tau * 0.25)
        cx, cy = 0.25 * self._half_w, -0.05
        return cx + r * np.cos(angle), cy + 0.9 * r * np.sin(angle), r

    def _paint(self, surface, frame, arc):
        x, y, r = self._arms_xy(frame, arc)
        # Bark reaches about 1.01 scene units on the last turn, so width clamps it at one.
        width = np.broadcast_to(0.5 + np.minimum(r, 1.0), x.shape)
        self._stroke(surface, x, y, self.mid * 0.8, width)
        self._stroke(surface, x + 0.012, y, self.lit * 0.25, 0.6)
        glow = np.exp(-((surface.u - 0.25 * self._half_w) ** 2 + (surface.v + 0.05) ** 2) / 0.05)
        surface.add(glow, self.lit, 0.06 + 0.05 * self._mod[_SECTION])

    def _place(self, part, notes, age, frame: Frame):
        x, y, _ = self._arms_xy(frame, self._progress(frame))
        midi = notes["midi"].astype(int)
        arm, step = midi % 3, (midi * 7) % 160
        return x[arm, step], y[arm, step]


class _Canopy(_Pocket):
    """Hang branches from the top edge; each turns at right angles on a shared grid."""

    MARKS = ("harp", "bass")

    def __init__(self, movement: Movement):
        super().__init__(movement)
        self.hang = np.linspace(-0.95, 0.95, 13, dtype=np.float32)

    def _branches(self, frame: Frame, arc: float):
        """Return polyline vertices (13, 9) and elbow points (13, 4) for every branch."""
        reach = (self.bend[:, :4] * 2 - 1) * 0.2
        xk = np.concatenate((np.zeros((13, 1), np.float32), np.cumsum(reach, axis=1)), axis=1)
        xk = self.hang[:, None] * self._half_w + xk
        stagger = np.arange(13, dtype=np.float32)[:, None] * 0.04
        grow = ease_in_out(np.clip(arc * 1.5 - stagger, 0, 1))
        segment = 0.3 + 0.2 * self.bend[:, 4:5]
        yk = -1.1 + np.arange(5, dtype=np.float32)[None, :] * segment * grow
        x = xk[:, [0, 0, 1, 1, 2, 2, 3, 3, 4]]
        y = yk[:, [0, 1, 1, 2, 2, 3, 3, 4, 4]]
        return x.astype(np.float32), y.astype(np.float32), xk[:, 1:], yk[:, 1:]

    def _paint(self, surface, frame, arc):
        x, y, ex, ey = self._branches(frame, arc)
        weight = (0.8 + 0.6 * self._mod[_HARP]) * (1 - 0.3 * np.abs(self.hang))
        self._stroke(surface, x, y, self.mid * 0.7, weight)
        self._stroke(surface, x + 0.01, y, self.lit * 0.3, weight * 0.5)
        self._detail.fill(0)
        points(surface, self._detail, ex, ey, 0.04 + 0.12 * self._mod[_HARP])
        surface.add(self._detail, self.lit, 0.7)
        cx, cy = -0.3 * self._half_w, -0.25 - 0.1 * arc
        radius = np.hypot(surface.u - cx, surface.v - cy)
        breath = 0.02 * math.sin(2 * math.pi * frame.tau * self.bpm / 120)
        gap = np.exp(-(((radius - 0.42 - breath) / 0.1) ** 2))
        surface.add(gap, self.lit, 0.07)

    def _place(self, part, notes, age, frame: Frame):
        _, _, ex, ey = self._branches(frame, self._progress(frame))
        midi = notes["midi"].astype(int)
        branch, elbow = midi % 13, (midi // 13) % 4
        return ex[branch, elbow], ey[branch, elbow]


class _Spores(_Pocket):
    """Grow five fern spaces that take turns swaying; spores climb from every space."""

    MARKS = ("harp", "guitar")

    def _space_xy(self, tau: float):
        sx = np.linspace(-0.8, 0.8, 5, dtype=np.float32) * self._half_w
        base = (0.62 + 0.04 * np.sin(sx * 1.5 + tau * 0.1)).astype(np.float32)
        return sx, base

    def _paint(self, surface, frame, arc):
        tau = frame.tau
        sx, base = self._space_xy(tau)
        # Each space sways on its own beat of a five-beat cycle; this is geometry, not light.
        turn = np.sin(2 * np.pi * (tau * self.bpm / 60 - np.arange(5)) / 5).astype(np.float32)
        height = (0.14 + 0.32 * arc) * (1 + 0.08 * turn) + 0.04 * self._mod[_HARP]
        q = np.linspace(0.15, 1.0, 7, dtype=np.float32)[None, :]
        stem_x = np.broadcast_to(sx[:, None], (5, 7))
        stem_y = base[:, None] - height[:, None] * q
        self._stroke(surface, stem_x, stem_y, self.mid * 0.9, 0.9)
        for side in (-1, 1):
            reach = 0.12 * np.sin(q * np.pi) * (0.6 + 0.4 * arc)
            self._layer.fill(0)
            segments(
                surface,
                self._layer,
                stem_x,
                stem_y,
                stem_x + side * reach,
                stem_y - reach * 0.6,
                0.6,
            )
            surface.add(self._layer, self.mid, 0.7)
        space = np.minimum((self.spores[:, 2] * 5).astype(int), 4)
        rise = (self.spores[:, 1] * 1.6 + tau * (0.03 + 0.02 * self.spores[:, 0])) % 1.6
        x = sx[space] + np.sin(tau * 0.1 + self.spores[:, 0] * 6) * 0.12
        y = base[space] - 0.15 - rise
        self._detail.fill(0)
        points(surface, self._detail, x, y, 0.12 + 0.2 * self.spores[:, 0])
        surface.add(self._detail, self.lit, 0.6)

    def _place(self, part, notes, age, frame: Frame):
        sx, base = self._space_xy(frame.tau)
        space = notes["midi"].astype(int) % 5
        return sx[space], base[space] - 0.1 - 0.05 * age


class _River(_Pocket):
    """Braid nine strands toward one horizon, locked to a four-beat pocket."""

    MARKS = ("bass", "harp")

    def __init__(self, movement: Movement):
        super().__init__(movement)
        self.lanes = np.linspace(-1, 1, 9, dtype=np.float32)[:, None]

    def _spread(self, depth, arc: float):
        return (0.08 + depth * (0.55 + 0.35 * arc)) * self._half_w

    def _strands(self, frame: Frame, arc: float):
        depth = self.q[None, :] ** 1.5
        spread = self._spread(depth, arc)
        pocket = math.sin(2 * math.pi * frame.tau * self.bpm / 240)
        cx = 0.1 * self._half_w
        x = (
            cx
            + self.lanes * spread
            + 0.12 * depth * np.sin(depth * 9 - frame.tau * 0.2 + self.lanes * 2)
            + 0.03 * pocket * depth
        )
        y = np.broadcast_to(1.0 - 1.1 * depth, x.shape)
        return x.astype(np.float32), y.astype(np.float32)

    def _paint(self, surface, frame, arc):
        x, y = self._strands(frame, arc)
        outer = 0.6 + 0.8 * np.abs(self.lanes[:, 0]) ** 2
        weight = outer * (0.5 + 0.5 * self._mod[_BASS])
        self._stroke(surface, x, y, self.mid * (0.5 + 0.2 * self._mod[_GUITAR]), weight)
        self._stroke(surface, x[::2], y[::2], self.lit * 0.4, weight[::2] * 0.6)
        distance_sq = (surface.u - 0.1 * self._half_w) ** 2 + (surface.v + 0.1) ** 2
        surface.add(
            np.exp(-distance_sq / (0.05 + 0.05 * arc)),
            self.lit,
            0.08 + 0.06 * self._mod[_SECTION],
        )

    def _place(self, part, notes, age, frame: Frame):
        midi = notes["midi"].astype(int)
        depth = np.clip(age / _MARK_WINDOW_S, 0, 1).astype(np.float32)
        lane = self.lanes[midi % 9, 0]
        x = 0.1 * self._half_w + lane * self._spread(depth, self._progress(frame))
        return x, 1.0 - 1.1 * depth


class _CanopyGears(_Pocket):
    """Interlock twelve wooden root-gears around six rain chutes and hinged fern shutters."""

    MARKS = ("harp", "guitar")

    def __init__(self, movement: Movement):
        super().__init__(movement)
        self.gear_x = np.linspace(-0.78, 0.78, 6, dtype=np.float32)
        self.ring = np.linspace(0, 2 * np.pi, 36, dtype=np.float32)

    def _paint(self, surface, frame, arc):
        tau = frame.tau
        turn = tau * 0.18 + 0.35 * self._mod[_KICK] + 0.25 * self._mod[_SNARE]
        for row_i, (cy, rad) in enumerate(((-0.42, 0.19), (0.48, 0.22))):
            piston = 0.04 * self._mod[_BASS] if row_i == 1 else -0.03 * self._mod[_HARP]
            for col_i, gx in enumerate(self.gear_x):
                cx = gx * self._half_w
                sign = 1.0 if (row_i + col_i) % 2 == 0 else -1.0
                ang = self.ring + sign * turn + col_i * 0.5
                tooth = rad * (1.0 + 0.12 * np.sin(ang * 8))
                x = (cx + tooth * np.cos(ang)).astype(np.float32)
                y = (cy + piston + 0.9 * tooth * np.sin(ang)).astype(np.float32)
                self._stroke(surface, x, y, self.mid * 0.85, 0.65 + 0.35 * self._mod[_BASS])
                hub_x = (cx + rad * 0.42 * np.cos(ang)).astype(np.float32)
                hub_y = (cy + piston + 0.9 * rad * 0.42 * np.sin(ang)).astype(np.float32)
                self._stroke(surface, hub_x, hub_y, self.lit * 0.45, 0.55)
        # Six vertical rain chutes and hinged fern shutters
        chute_x = self.gear_x * self._half_w
        y_line = np.linspace(-0.88, 0.88, 24, dtype=np.float32)
        x_grid = np.broadcast_to(chute_x[:, None], (6, 24)).astype(np.float32)
        y_grid = np.broadcast_to(y_line[None, :], (6, 24)).astype(np.float32)
        self._stroke(surface, x_grid, y_grid, self.mid * 0.55, 0.5 + 0.4 * self._mod[_GUITAR])
        open_span = (0.08 + 0.06 * arc + 0.05 * self._mod[_HARP]) * self._half_w
        shutter_y = np.linspace(-0.24, 0.24, 4, dtype=np.float32)
        for sy in shutter_y:
            self._layer.fill(0)
            segments(
                surface,
                self._layer,
                chute_x - open_span,
                np.full(6, sy, np.float32),
                chute_x + open_span,
                np.full(6, sy + 0.03 * math.sin(tau * 0.3 + sy * 4), np.float32),
                0.55,
            )
            surface.add(self._layer, self.lit, 0.45)

    def _place(self, part, notes, age, frame: Frame):
        midi = notes["midi"].astype(int)
        col = midi % 6
        x = self.gear_x[col] * self._half_w
        y = -0.75 + ((age * 0.55 + (midi % 11) * 0.13) % 1.5)
        return x.astype(np.float32), y.astype(np.float32)


class _MyceliumSwitchboard(_Pocket):
    """Wire forty-eight spore relays around a central clearing and a seven-node bark ratchet."""

    MARKS = ("harp", "guitar")

    def __init__(self, movement: Movement):
        super().__init__(movement)
        self.relays_x = np.linspace(-0.86, 0.86, 8, dtype=np.float32)
        self.relays_y = np.linspace(-0.68, 0.72, 6, dtype=np.float32)
        self.ratchet_x = np.linspace(-0.72, 0.72, 7, dtype=np.float32)

    def _paint(self, surface, frame, arc):
        tau = frame.tau
        # Braided horizontal mycelium buses
        bus_x = (self.q * 2 - 1) * self._half_w * 0.92
        for r_i, ry in enumerate(self.relays_y):
            if r_i in (2, 3):
                continue
            wave = 0.025 * np.sin(self.q * 12 + tau * 0.25 + r_i)
            y = np.full_like(bus_x, ry) + wave * (1 + 0.8 * self._mod[_BASS])
            self._stroke(surface, bus_x, y, self.mid * 0.75, 0.6 + 0.4 * self._mod[_BASS])
        # Forty-eight relay nodes around the central clearing
        gx, gy = np.meshgrid(self.relays_x * self._half_w, self.relays_y)
        mask = (np.abs(self.relays_x)[None, :] > 0.32) | (np.abs(self.relays_y)[:, None] > 0.30)
        rx = gx[mask]
        ry = gy[mask] + 0.015 * np.sin(tau * 0.4 + rx * 3)
        self._detail.fill(0)
        points(surface, self._detail, rx, ry, 0.045 + 0.07 * self._mod[_SNARE])
        surface.add(self._detail, self.mid * 1.1, 0.75)
        # Central clearing spore arcs and seven-node top ratchet
        angle = np.linspace(0, np.pi, 48, dtype=np.float32)
        for k in (-1, 1):
            ax = 0.34 * self._half_w * np.cos(angle + tau * 0.08 * k)
            ay = k * (0.12 + 0.14 * (0.4 + 0.6 * arc) * np.sin(angle))
            self._stroke(surface, ax, ay, self.lit * 0.55, 0.6 + 0.4 * self._mod[_HARP])
        top_x = self.ratchet_x * self._half_w
        top_y = np.full(7, -0.86, dtype=np.float32)
        self._detail.fill(0)
        points(surface, self._detail, top_x, top_y, 0.055 + 0.06 * self._mod[_KICK])
        surface.add(self._detail, self.lit, 0.65)

    def _place(self, part, notes, age, frame: Frame):
        midi = notes["midi"].astype(int)
        col = midi % 8
        row = (midi // 8) % 6
        x = self.relays_x[col] * self._half_w
        y = self.relays_y[row]
        return x.astype(np.float32), y.astype(np.float32)


class _RainCorridorShuttle(_Pocket):
    """Run six elevated viaduct rails above rotating under-deck waterwheels and rain arches."""

    MARKS = ("harp", "bass")

    def __init__(self, movement: Movement):
        super().__init__(movement)
        self.rails_y = np.linspace(-0.48, 0.12, 6, dtype=np.float32)
        self.wheels_x = np.linspace(-0.68, 0.68, 4, dtype=np.float32)
        self.wheel_theta = np.linspace(0, 2 * np.pi, 32, dtype=np.float32)

    def _paint(self, surface, frame, arc):
        tau = frame.tau
        xs = (self.q * 2 - 1) * self._half_w * 0.95
        # Six horizontal viaduct rails and travelling shuttle markers
        for r_i, ry in enumerate(self.rails_y):
            y = np.full_like(xs, ry) + 0.008 * np.sin(xs * 6 + tau * 0.3 + r_i)
            self._stroke(surface, xs, y, self.mid * 0.8, 0.55 + 0.3 * self._mod[_GUITAR])
        shuttle_phase = ((tau * 0.08 + np.arange(6, dtype=np.float32) * 0.17) % 1.0) * 2 - 1
        sx = shuttle_phase * self._half_w * 0.88
        self._detail.fill(0)
        points(surface, self._detail, sx, self.rails_y, 0.06 + 0.08 * self._mod[_HAT])
        surface.add(self._detail, self.lit, 0.75)
        # Under-deck rotating waterwheels
        spin = tau * 0.24 + 0.4 * self._mod[_BASS]
        for w_i, wx in enumerate(self.wheels_x):
            cx, cy, rad = wx * self._half_w, 0.56, 0.21
            ang = self.wheel_theta + spin + w_i * 0.4
            rx = (cx + rad * np.cos(ang)).astype(np.float32)
            ry = (cy + 0.9 * rad * np.sin(ang)).astype(np.float32)
            self._stroke(surface, rx, ry, self.mid * 0.9, 0.7 + 0.3 * self._mod[_BASS])
            for spoke in range(4):
                sa = spin + w_i * 0.4 + spoke * (math.pi / 2)
                self._layer.fill(0)
                segments(
                    surface,
                    self._layer,
                    np.array([cx - rad * math.cos(sa)], np.float32),
                    np.array([cy - 0.9 * rad * math.sin(sa)], np.float32),
                    np.array([cx + rad * math.cos(sa)], np.float32),
                    np.array([cy + 0.9 * rad * math.sin(sa)], np.float32),
                    0.5,
                )
                surface.add(self._layer, self.lit * 0.45, 0.55)

    def _place(self, part, notes, age, frame: Frame):
        midi = notes["midi"].astype(int)
        rail = midi % 6
        x = (((midi * 0.13 + frame.tau * 0.07) % 1.0) * 2 - 1) * self._half_w * 0.85
        y = self.rails_y[rail]
        return x.astype(np.float32), y.astype(np.float32)


class _TaprootTurbines(_Pocket):
    """Turn eight spoked taproot turbines beneath sliding skylight grates and dew pendulums."""

    MARKS = ("bass", "harp")

    def __init__(self, movement: Movement):
        super().__init__(movement)
        self.turb_x = np.linspace(-0.76, 0.76, 4, dtype=np.float32)
        self.turb_y = np.array((0.18, 0.62), dtype=np.float32)
        self.circle = np.linspace(0, 2 * np.pi, 32, dtype=np.float32)

    def _paint(self, surface, frame, arc):
        tau = frame.tau
        spin = tau * 0.28 + 0.35 * self._mod[_KICK]
        for r_i, cy in enumerate(self.turb_y):
            for c_i, tx in enumerate(self.turb_x):
                cx = tx * self._half_w
                rad = 0.16 + 0.02 * self._mod[_BASS]
                ang = self.circle + spin * (1 if (r_i + c_i) % 2 == 0 else -1)
                x = (cx + rad * np.cos(ang)).astype(np.float32)
                y = (cy + 0.9 * rad * np.sin(ang)).astype(np.float32)
                self._stroke(surface, x, y, self.mid * 0.85, 0.65)
        # Twin overhead mirror-dew pendulums and skylight grates
        for p_i, px in enumerate((-0.36, 0.36)):
            anchor_x = px * self._half_w
            sway = (0.18 + 0.08 * self._mod[_HARP]) * math.sin(tau * 0.35 + p_i * math.pi)
            bob_x = anchor_x + sway * self._half_w
            bob_y = -0.25 + 0.05 * math.cos(tau * 0.35)
            self._layer.fill(0)
            segments(
                surface,
                self._layer,
                np.array([anchor_x], np.float32),
                np.array([-0.88], np.float32),
                np.array([bob_x], np.float32),
                np.array([bob_y], np.float32),
                0.7,
            )
            surface.add(self._layer, self.lit, 0.55)
            self._detail.fill(0)
            points(
                surface,
                self._detail,
                np.array([bob_x], np.float32),
                np.array([bob_y], np.float32),
                0.08 + 0.06 * self._mod[_HARP],
            )
            surface.add(self._detail, self.lit, 0.8)
        # Graduated side sap gauges
        gauge_y = np.linspace(-0.75, 0.75, 10, dtype=np.float32)
        for side in (-0.92, 0.92):
            gx = np.full(10, side * self._half_w, dtype=np.float32)
            self._detail.fill(0)
            points(surface, self._detail, gx, gauge_y, 0.04 + 0.05 * self._mod[_BASS])
            surface.add(self._detail, self.mid * 1.2, 0.65)

    def _place(self, part, notes, age, frame: Frame):
        midi = notes["midi"].astype(int)
        col = midi % 4
        row = (midi // 4) % 2
        x = self.turb_x[col] * self._half_w
        y = self.turb_y[row]
        return x.astype(np.float32), y.astype(np.float32)


class _RingLatticeCarousel(_Pocket):
    """Rotate seven concentric 2+2+3 notched bark rings inside radial spoke levers."""

    MARKS = ("harp", "guitar")

    def __init__(self, movement: Movement):
        super().__init__(movement)
        self.radii = np.linspace(0.14, 0.82, 7, dtype=np.float32)
        self.theta = np.linspace(0, 2 * np.pi, 64, dtype=np.float32)

    def _paint(self, surface, frame, arc):
        tau = frame.tau
        cx, cy = 0.0, 0.05
        for idx, r in enumerate(self.radii):
            sign = 1.0 if idx % 2 == 0 else -1.0
            rot = tau * (0.06 + 0.015 * idx) * sign + 0.2 * self._mod[_KICK] * sign
            ang = self.theta + rot
            notch = r * (1.0 + 0.035 * np.sin(ang * 7))
            x = (cx + notch * np.cos(ang)).astype(np.float32)
            y = (cy + 0.88 * notch * np.sin(ang)).astype(np.float32)
            color = self.lit * 0.48 if idx % 2 == 0 else self.mid * 0.9
            self._stroke(surface, x, y, color, 0.6 + 0.35 * self._mod[_BASS])
        # Seven radial 2+2+3 spokes and seed-pod counterweights
        spoke_angles = (
            np.array((0, 2, 4, 7, 9, 11, 14), dtype=np.float32) * (2 * np.pi / 14) + tau * 0.04
        )
        reach = 0.78 + 0.08 * self._mod[_GUITAR]
        sx = (cx + reach * np.cos(spoke_angles)).astype(np.float32)
        sy = (cy + 0.88 * reach * np.sin(spoke_angles)).astype(np.float32)
        self._layer.fill(0)
        segments(
            surface,
            self._layer,
            np.full(7, cx, np.float32),
            np.full(7, cy, np.float32),
            sx,
            sy,
            0.55,
        )
        surface.add(self._layer, self.mid * 0.75, 0.6)
        self._detail.fill(0)
        points(surface, self._detail, sx, sy, 0.055 + 0.07 * self._mod[_HARP])
        surface.add(self._detail, self.lit, 0.75)

    def _place(self, part, notes, age, frame: Frame):
        midi = notes["midi"].astype(int)
        ring = midi % 7
        r = self.radii[ring]
        ang = (midi * 0.45 + frame.tau * 0.08) % (2 * math.pi)
        return (r * np.cos(ang)).astype(np.float32), (0.05 + 0.88 * r * np.sin(ang)).astype(
            np.float32
        )


class _RiverClockworkCanopy(_Pocket):
    """Pass three braided river channels under six arched footbridges and canopy wind-vanes."""

    MARKS = ("harp", "bass")

    def __init__(self, movement: Movement):
        super().__init__(movement)
        self.bridges_x = np.linspace(-0.75, 0.75, 6, dtype=np.float32)
        self.arch_q = np.linspace(-1, 1, 32, dtype=np.float32)
        self.ring_q = np.linspace(0, 2 * np.pi, 48, dtype=np.float32)

    def _paint(self, surface, frame, arc):
        tau = frame.tau
        xs = (self.q * 2 - 1) * self._half_w * 0.96
        # Three braided river channels across the lower half
        for ch_i, base_y in enumerate((0.28, 0.48, 0.68)):
            wave = 0.045 * np.sin(self.q * 8 - tau * 0.25 + ch_i * 1.4)
            y = np.full_like(xs, base_y) + wave * (1 + 0.5 * self._mod[_SNARE])
            self._stroke(
                surface, xs, y, self.mid * (0.75 + 0.1 * ch_i), 0.7 + 0.35 * self._mod[_BASS]
            )
        # Six arched footbridges and travelling solo boats
        for bx in self.bridges_x:
            cx = bx * self._half_w
            ax = cx + self.arch_q * 0.13 * self._half_w
            ay = 0.52 - (0.28 + 0.04 * self._mod[_GUITAR]) * (1 - self.arch_q**2)
            self._stroke(
                surface, ax.astype(np.float32), ay.astype(np.float32), self.lit * 0.42, 0.6
            )
        boat_y = 0.48 + 0.14 * np.sin(tau * 0.3 + np.arange(6, dtype=np.float32))
        self._detail.fill(0)
        points(
            surface,
            self._detail,
            self.bridges_x * self._half_w,
            boat_y.astype(np.float32),
            0.055 + 0.06 * self._mod[_KICK],
        )
        surface.add(self._detail, self.lit, 0.75)
        # Expanding central dew rings and canopy wind-vanes above
        for r_i in range(1, 4):
            rad = 0.10 * r_i + 0.06 * arc + 0.03 * self._mod[_HARP]
            rx = (rad * np.cos(self.ring_q)).astype(np.float32)
            ry = (-0.28 + 0.85 * rad * np.sin(self.ring_q)).astype(np.float32)
            self._stroke(surface, rx, ry, self.lit * 0.45, 0.55)

    def _place(self, part, notes, age, frame: Frame):
        midi = notes["midi"].astype(int)
        bridge = midi % 6
        x = self.bridges_x[bridge] * self._half_w
        y = 0.24 + 0.42 * ((midi % 7) / 6.0)
        return x.astype(np.float32), y.astype(np.float32)


_SCENES = {
    "root": _Root,
    "rain": _Rain,
    "spiral": _Spiral,
    "canopy": _Canopy,
    "spores": _Spores,
    "river": _River,
    "canopy-gears": _CanopyGears,
    "mycelium-switchboard": _MyceliumSwitchboard,
    "rain-corridor-shuttle": _RainCorridorShuttle,
    "taproot-turbines": _TaprootTurbines,
    "ring-lattice-carousel": _RingLatticeCarousel,
    "river-clockwork-canopy": _RiverClockworkCanopy,
}


def build_scene(movement: Movement) -> Scene:
    """Construct the seeded painter for one of The Forest Has a Pocket's six chapters.

    Args:
        movement: Pocket metadata, including the scene key, palette, BPM and stable seed.

    Returns:
        A scene owning its geometry, signal smoothing and held image.

    Raises:
        ValueError: The movement does not name a known pocket scene.
    """
    try:
        painter = _SCENES[movement.scene]
    except KeyError as error:
        raise ValueError(f"unknown pocket scene: {movement.scene}") from error
    return painter(movement)
