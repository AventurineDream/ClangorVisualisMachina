"""Paint Nurse Log's groove-locked worlds and Drowning Collective A-04's festival.

A-02 (*The Forest Has a Pocket*) draws a root lattice, hinged rain, a bent spiral, elbowed
canopy, five fern spaces and a braided river. A-03 (*Sunlight in the Rot*) adds a dedicated
botanical-clockwork engine (`_RotMachine`) for six teeming forest mechanisms: twelve interlocking
canopy root-gears with hinged fern shutters, a forty-eight-relay mycelium switchboard around a
central clearing, an elevated 12/8 rain-corridor viaduct with vine semaphores and waterwheels,
eight spoked taproot disco turbines under mirror-dew pendulums, a seven-ring 2+2+3 notched bark
carousel with dangling seed-pod counterweights, and a three-channel braided river clockwork
clearing with six arched footbridges and distinct solo vessels. Geometry follows picture time and
smoothed six-instrument envelopes (`bass`, `guitar`, `drums`, `harp`, `tenor`, `baritone`) plus
section architecture; only a zero picture step holds exact pixels, and zero energy clears all
audio, score, section and progress terms. No state is global. Drowning Collective
A-04 (*Lanterns Under Load*, V-03 visuals) adds
eight festival scenes (`_Festival`): orange barrel-link monkeys and green toy soldiers
sharing lanterns across dock, ramp, lift, canopy, rootwell, river, crown and ferry.
"""

from __future__ import annotations

import math

import numpy as np

from ..color import linear, mix
from ..draw import Noise, ease_in_out, lines, points, segments, smoothstep
from ..scene import Frame, Movement, Scene
from ..score import NOTE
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


_EMPTY_NOTES = np.empty(0, dtype=NOTE)
_EMPTY_NOTES.flags.writeable = False
_TAU = 2.0 * math.pi
_ATTACK_S = 0.12
_CURVE_T = np.linspace(0.0, 1.0, 29, dtype=np.float32)
_PROFILE_R = np.linspace(0.0, 0.85, 256, dtype=np.float32)

(
    _RM_BASS,
    _RM_BASS_JUMP,
    _RM_GUITAR,
    _RM_HARP,
    _RM_TENOR,
    _RM_BARI,
    _RM_KICK,
    _RM_SNARE,
    _RM_HAT,
    _RM_RAIN,
    _RM_BRIDGE,
    _RM_CLEARING,
) = range(12)
_RM_CHANNELS = 12
_GL_BASS, _GL_GUITAR, _GL_HARP, _GL_TENOR, _GL_BARI = range(5)
_OPEN_SECTIONS = frozenset(("Open", "Break", "Pocket", "Drop", "Counter", "Kit", "Out", "Coda"))


def _rise(t: float, onset: np.ndarray) -> np.ndarray:
    """Return a 0..1 cubic attack over `_ATTACK_S` seconds after note onset."""
    return smoothstep(0.0, _ATTACK_S, t - onset)


def _fade(age_frac: np.ndarray) -> np.ndarray:
    """Return a smooth 1..0 squared decay tail that meets zero with zero slope."""
    return (np.clip(1.0 - age_frac, 0.0, 1.0) ** 2).astype(np.float32)


def _bezier(p0: np.ndarray, ctrl: np.ndarray, p1: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Evaluate quadratic Bezier polylines `(n, 29)` from `(n, 2)` control points."""
    s = _CURVE_T[None, :]
    a, b, c = (1.0 - s) ** 2, 2.0 * (1.0 - s) * s, s**2
    x = a * p0[:, :1] + b * ctrl[:, :1] + c * p1[:, :1]
    y = a * p0[:, 1:] + b * ctrl[:, 1:] + c * p1[:, 1:]
    return x.astype(np.float32), y.astype(np.float32)


def _radial_rings(
    metric: np.ndarray,
    radii: np.ndarray,
    widths: np.ndarray,
    gains: np.ndarray,
    soft: float = 0.01,
) -> np.ndarray:
    """Tabulate concentric ring coverage on `_PROFILE_R` and interpolate across `metric`."""
    radii = np.asarray(radii, dtype=np.float32).reshape(-1)
    if not len(radii):
        return np.zeros(np.shape(metric), dtype=np.float32)
    widths = np.broadcast_to(np.asarray(widths, dtype=np.float32), radii.shape)[:, None]
    gains = np.broadcast_to(np.asarray(gains, dtype=np.float32), radii.shape)[:, None]
    cov = smoothstep(-soft, soft, widths * 0.5 - np.abs(_PROFILE_R - radii[:, None]))
    profile = (gains * cov).sum(axis=0)
    return np.interp(metric, _PROFILE_R, profile).astype(np.float32)


class _RotMachine(Scene):
    """Own the A-03 botanical-clockwork forest engine for Nurse Log's Sunlight in the Rot.

    Each scene sets a multi-part kinetic forest mechanism inside a high-contrast nurse-log
    chamber with angled sunlight shafts, background cedar trunks, falling rain and rising spores.
    Shaded 2D wood/brass bodies and dark hollow cutouts pair with batched vector polylines,
    segments and score-driven marks across all six band instruments (`bass`, `guitar`, `drums`,
    `harp`, `tenor`, `baritone`). Zero dt repeats the held picture; zero energy clears all audio,
    score, section and progress terms while picture-time escapements continue smoothly.
    """

    MARKS: tuple[str, ...] = ("harp", "guitar", "bass", "tenor", "baritone")

    def __init__(self, movement: Movement):
        super().__init__(movement)
        palette = movement.palette or _DEFAULT_PALETTE
        self.deep, self.mid, self.lit = (linear(c) for c in palette[:3])
        # High-contrast material hierarchy: near-black forest loam background (kept below the
        # lowest 64-step Bayer dither threshold in sRGB so --color none stays free of background
        # speckle) while carved wood, moss, machined brass and sunlit amber pop with full depth.
        self.floor = mix(_FLOOR, self.deep, 0.25) * 0.04
        self.bark = mix(self.deep, self.mid, 0.52)
        self.moss = self.mid * 1.08
        self.brass = mix(self.mid, self.lit, 0.58)
        self.sun = self.lit * 1.12
        self.bpm = movement.bpm or 120.0
        self.noise = Noise(movement.seed)
        rng = np.random.default_rng(movement.seed)
        self.trunks = rng.uniform(0.0, 1.0, (2, 8, 3)).astype(np.float32)
        self.drops = rng.uniform(0.0, 1.0, (108, 3)).astype(np.float32)
        self.spores = rng.uniform(0.0, 1.0, (84, 4)).astype(np.float32)
        self.phase = rng.uniform(0.0, _TAU, 24).astype(np.float32)
        self.q = np.linspace(0.0, 1.0, 72, dtype=np.float32)
        self.gear_theta = np.linspace(0.0, _TAU, 72, endpoint=False, dtype=np.float32)
        self._shape = None
        self._held = None
        self._mod = np.zeros(_RM_CHANNELS, dtype=np.float32)
        self._target = np.zeros(_RM_CHANNELS, dtype=np.float32)
        self._glides = np.zeros(5, dtype=np.float32)

    def resize(self, surface: Surface) -> None:
        """Rebuild the dark forest-chamber backdrop, fBm grain, and batched color layers."""
        self._shape = surface.rgb.shape
        self._half_w = surface.half_w
        self._held = None
        # Three shared stroke layers and two dot layers batch vector primitives per material.
        self._stroke_moss = surface.layer()
        self._stroke_brass = surface.layer()
        self._stroke_sun = surface.layer()
        self._dots_moss = surface.layer()
        self._dots_sun = surface.layer()
        self._scratch_layer = surface.layer()
        u = surface.u / surface.half_w
        v = surface.v
        fbm = self.noise.fbm(u * 0.85 + 0.13, v * 0.85 + 0.29, octaves=3)
        grain = (
            0.82
            + 0.28 * fbm
            + 0.05 * np.sin(u * 47.0 + v * 19.0 + self.phase[0])
            + 0.04 * np.sin(v * 67.0 - u * 23.0 + self.phase[1])
        ).astype(np.float32)
        self._grain = grain
        y = ((v + 1.0) * 0.5).astype(np.float32)
        self._background = np.empty_like(surface.rgb)
        top_c = self.deep * 0.045
        mid_c = mix(self.deep, self.mid, 0.14) * 0.032
        bot_c = self.floor
        for ch in range(3):
            self._background[..., ch] = (
                np.interp(y, (0.0, 0.58, 1.0), (top_c[ch], mid_c[ch], bot_c[ch])) * grain
            )
        self._vignette = np.clip(1.06 - 0.30 * (v**2 + u**2), 0.22, 1.0).astype(np.float32)

    def seek(self) -> None:
        """Discard held pixels, smoothed musical channels, and pitch glides on seek."""
        self._held = None
        self._mod.fill(0.0)
        self._glides.fill(0.0)

    def _progress(self, frame: Frame) -> float:
        """Return eased movement progress in picture time, clamped to 0..1."""
        return float(ease_in_out(np.clip(frame.tau / max(self.movement.duration_s, 1.0), 0.0, 1.0)))

    def _recent(self, frame: Frame, part: str, window_s: float) -> np.ndarray:
        """Return recent score notes of `part` within `window_s`, or empty at zero energy."""
        if not frame.energy or frame.score is None:
            return _EMPTY_NOTES
        return frame.score.recent(part, frame.t, window_s)

    def _update_glide(
        self, slot: int, notes: np.ndarray, frame: Frame, center: float, span: float
    ) -> float:
        """Ease a note-driven pitch/position glide toward the newest note, holding across rests."""
        if not frame.energy:
            self._glides[slot] = 0.0
            return 0.0
        if len(notes):
            target = float(np.clip((float(notes[-1]["midi"]) - center) / span, -1.0, 1.0))
            blend = -math.expm1(-max(frame.dt, 0.0) / _SMOOTH_S)
            self._glides[slot] += (target - self._glides[slot]) * blend
        return float(self._glides[slot])

    def _signals(self, frame: Frame) -> None:
        """Integrate all six instruments, drum voices, rain, and section roles in picture time."""
        target = self._target
        target.fill(0.0)
        if frame.energy:
            lv, score, t = frame.levels, frame.score, frame.t
            target[_RM_BASS] = lv.slow_bass
            target[_RM_GUITAR] = lv.mid * 0.45
            target[_RM_HARP] = lv.treble * 0.45
            target[_RM_TENOR] = lv.mid * 0.25
            target[_RM_BARI] = lv.bass * 0.25
            target[_RM_KICK] = lv.kick
            target[_RM_SNARE] = lv.snare
            target[_RM_HAT] = lv.hat
            if score is not None:
                target[_RM_BASS] = max(target[_RM_BASS], score.level("bass", t, decay_s=0.75))
                target[_RM_GUITAR] = max(target[_RM_GUITAR], score.level("guitar", t, decay_s=0.45))
                target[_RM_HARP] = max(target[_RM_HARP], score.level("harp", t, decay_s=1.15))
                target[_RM_TENOR] = score.level("tenor", t, decay_s=0.75)
                target[_RM_BARI] = score.level("baritone", t, decay_s=0.75)
                target[_RM_KICK] = max(
                    target[_RM_KICK], score.level("drums", t, decay_s=0.18, kind="kick")
                )
                sn = max(
                    score.level("drums", t, decay_s=0.18, kind="snare"),
                    0.7 * score.level("drums", t, decay_s=0.16, kind="rim"),
                )
                target[_RM_SNARE] = max(target[_RM_SNARE], sn)
                target[_RM_HAT] = max(
                    target[_RM_HAT], score.level("drums", t, decay_s=0.14, kind="hat")
                )
                target[_RM_RAIN] = score.level("rain", t, decay_s=2.4)
                bass_recent = score.recent("bass", t, 1.4)
                if len(bass_recent):
                    high_mask = bass_recent["midi"] >= 43.0
                    if np.any(high_mask):
                        ages = t - bass_recent["onset"][high_mask]
                        vels = bass_recent["vel"][high_mask]
                        target[_RM_BASS_JUMP] = math.tanh(
                            float(np.sum(vels * np.exp(-ages / 0.45)))
                        )
                self._update_glide(_GL_BASS, bass_recent, frame, 40.0, 12.0)
                self._update_glide(_GL_GUITAR, score.recent("guitar", t, 3.0), frame, 55.0, 14.0)
                self._update_glide(_GL_HARP, score.recent("harp", t, 3.0), frame, 66.0, 18.0)
                self._update_glide(_GL_TENOR, score.recent("tenor", t, 4.0), frame, 66.0, 14.0)
                self._update_glide(_GL_BARI, score.recent("baritone", t, 4.0), frame, 52.0, 12.0)
            if frame.section is not None:
                sec_name = frame.section.name
                if sec_name.startswith("B"):
                    target[_RM_BRIDGE] = 1.0
                if sec_name in _OPEN_SECTIONS:
                    target[_RM_CLEARING] = 1.0
        blend = -math.expm1(-max(frame.dt, 0.0) / _SMOOTH_S)
        self._mod += (target - self._mod) * blend
        if frame.energy == 0:
            self._mod.fill(0.0)
            self._glides.fill(0.0)

    def _ratchet(self, tau: float, subdiv: float = 1.0) -> float:
        """Return a clockwork escapement step counter in picture time with smooth dwell."""
        beats = tau * (self.bpm / 60.0) * subdiv
        step = math.floor(beats)
        return step + float(smoothstep(0.10, 0.78, beats - step))

    def _line(self, surface: Surface, x, y, tier: str = "moss", weight=0.75, *, closed=False):
        """Accumulate polylines into one of the batched material layers (`moss`, `brass`, `sun`)."""
        target = (
            self._stroke_sun
            if tier == "sun"
            else (self._stroke_brass if tier == "brass" else self._stroke_moss)
        )
        lines(surface, target, x, y, weight, closed=closed)

    def _seg(self, surface: Surface, x0, y0, x1, y1, tier: str = "moss", weight=0.65):
        """Accumulate independent segments into one of the batched material layers."""
        target = (
            self._stroke_sun
            if tier == "sun"
            else (self._stroke_brass if tier == "brass" else self._stroke_moss)
        )
        segments(surface, target, x0, y0, x1, y1, weight)

    def _dot(self, surface: Surface, x, y, tier: str = "sun", weight=0.12):
        """Accumulate points into the sun or moss dot layer."""
        target = self._dots_sun if tier == "sun" else self._dots_moss
        points(surface, target, x, y, weight)

    def _box_slice(
        self, surface: Surface, x0: float, y0: float, x1: float, y1: float
    ) -> tuple[int, int, int, int] | None:
        """Return clamped sub-pixel bounds `(px0, px1, py0, py1)` for a scene rectangle."""
        ix, iy = surface.px(
            np.array([x0, x1], dtype=np.float32), np.array([y0, y1], dtype=np.float32)
        )
        px0, px1 = max(0, int(min(ix[0], ix[1])) - 1), min(surface.w, int(max(ix[0], ix[1])) + 2)
        py0, py1 = max(0, int(min(iy[0], iy[1])) - 1), min(surface.h, int(max(iy[0], iy[1])) + 2)
        if px1 <= px0 or py1 <= py0:
            return None
        return px0, px1, py0, py1

    def _cut_chamber(
        self,
        surface: Surface,
        x0: float,
        y0: float,
        x1: float,
        y1: float,
        *,
        darkness: float = 0.78,
        rim_color=None,
        rim_gain: float = 0.22,
    ) -> None:
        """Carve a dark recessed wooden or stone chamber box with an optional bevel rim."""
        bounds = self._box_slice(surface, x0 - 0.04, y0 - 0.04, x1 + 0.04, y1 + 0.04)
        if bounds is None:
            return
        px0, px1, py0, py1 = bounds
        u = surface.u[py0:py1, px0:px1]
        v = surface.v[py0:py1, px0:px1]
        dx = np.maximum(x0 - u, u - x1)
        dy = np.maximum(y0 - v, v - y1)
        dist = np.maximum(dx, dy)
        inside = smoothstep(0.014, -0.014, dist)
        surface.rgb[py0:py1, px0:px1] *= (1.0 - darkness * inside)[..., None]
        if rim_color is not None:
            rim = np.exp(-((dist / 0.011) ** 2)) * (0.65 + 0.35 * self._grain[py0:py1, px0:px1])
            for ch in range(3):
                surface.rgb[py0:py1, px0:px1, ch] += rim * rim_color[ch] * rim_gain

    def _paint_wooden_gear(
        self,
        surface: Surface,
        cx: float,
        cy: float,
        radius: float,
        teeth: int,
        angle: float,
        *,
        spokes: int = 4,
        tier: str = "moss",
        hub_tier: str = "brass",
        squash: float = 0.92,
        hollow: float = 0.40,
        body_gain: float = 0.34,
    ) -> None:
        """Paint a shaded 2D wooden root-gear with dark hollow core, involute teeth and spokes."""
        pad = radius * 1.24
        bounds = self._box_slice(surface, cx - pad, cy - pad, cx + pad, cy + pad)
        if bounds is not None:
            px0, px1, py0, py1 = bounds
            u = surface.u[py0:py1, px0:px1] - cx
            v = (surface.v[py0:py1, px0:px1] - cy) / squash
            r = np.hypot(u, v)
            theta = np.arctan2(v, u) - angle
            tooth_r = radius * (1.0 + 0.11 * np.tanh(2.4 * np.sin(theta * teeth)))
            inner_r = radius * hollow
            # Darken behind and inside the hollow center so the gear reads in monochrome too.
            hole = smoothstep(inner_r + 0.012, inner_r - 0.012, r)
            outer_shadow = smoothstep(tooth_r + 0.025, tooth_r - 0.01, r)
            surface.rgb[py0:py1, px0:px1] *= (1.0 - 0.55 * outer_shadow - 0.30 * hole)[..., None]
            annulus = smoothstep(tooth_r + 0.01, tooth_r - 0.012, r) * smoothstep(
                inner_r - 0.01, inner_r + 0.012, r
            )
            bevel = 0.55 + 0.45 * np.clip((-u * 0.55 - v * 0.65) / max(radius, 0.05), -0.8, 1.0)
            rings = 0.78 + 0.22 * np.sin((r / max(radius, 0.05)) * 22.0)
            shade = annulus * bevel * rings * self._grain[py0:py1, px0:px1] * body_gain
            body_col = self.bark if tier == "moss" else self.brass * 0.7
            for ch in range(3):
                surface.rgb[py0:py1, px0:px1, ch] += shade * body_col[ch]
        # Vector involute teeth outline, hollow hub ring, and radial spokes
        ang = self.gear_theta + angle
        tr = radius * (1.0 + 0.115 * np.tanh(2.6 * np.sin(self.gear_theta * teeth)))
        gx = (cx + tr * np.cos(ang)).astype(np.float32)
        gy = (cy + squash * tr * np.sin(ang)).astype(np.float32)
        self._line(surface, gx, gy, tier=tier, weight=0.68, closed=True)
        hr = radius * hollow
        hx = (cx + hr * np.cos(ang[::2])).astype(np.float32)
        hy = (cy + squash * hr * np.sin(ang[::2])).astype(np.float32)
        self._line(surface, hx, hy, tier=hub_tier, weight=0.62, closed=True)
        if spokes > 0:
            s_ang = angle + np.arange(spokes, dtype=np.float32) * (_TAU / spokes)
            c_a, s_a = np.cos(s_ang), np.sin(s_ang)
            r0, r1 = hr * 0.35, radius * 0.88
            self._seg(
                surface,
                cx + r0 * c_a,
                cy + squash * r0 * s_a,
                cx + r1 * c_a,
                cy + squash * r1 * s_a,
                tier=hub_tier,
                weight=0.58,
            )
        self._dot(
            surface,
            np.array([cx], np.float32),
            np.array([cy], np.float32),
            tier="sun",
            weight=0.14,
        )

    def _paint_fern_shutter(
        self,
        surface: Surface,
        x0: float,
        y0: float,
        span_x: float,
        tilt_y: float,
        *,
        open_frac: float,
        tier: str = "moss",
    ) -> None:
        """Draw a hinged multi-leaflet fern shutter that folds outward as `open_frac` grows."""
        # When open_frac -> 1, the shutter folds back toward its hinge post and tilts upward.
        reach = span_x * (1.0 - 0.52 * open_frac)
        lift = tilt_y - 0.075 * open_frac
        q = np.linspace(0.18, 0.92, 4, dtype=np.float32)
        x1 = x0 + reach
        y1 = y0 + lift
        self._seg(
            surface,
            np.array([x0], np.float32),
            np.array([y0], np.float32),
            np.array([x1], np.float32),
            np.array([y1], np.float32),
            tier=tier,
            weight=0.65,
        )
        px = x0 + reach * q
        py = y0 + lift * q
        sign = 1.0 if span_x >= 0 else -1.0
        leaf_dx = sign * 0.025 * (1.1 - 0.5 * q)
        leaf_dy = 0.032 * (1.1 - 0.4 * q)
        self._seg(
            surface,
            np.concatenate((px, px)),
            np.concatenate((py, py)),
            np.concatenate((px + leaf_dx, px + leaf_dx * 0.7)),
            np.concatenate((py - leaf_dy, py + leaf_dy)),
            tier="brass" if open_frac > 0.45 else tier,
            weight=0.42,
        )

    def _forest_backdrop(
        self,
        surface: Surface,
        frame: Frame,
        arc: float,
        *,
        shafts: int = 4,
        trunks: bool = True,
        rain_layers: int = 2,
        slant_base: float = 0.22,
    ) -> None:
        """Paint volumetric sunlight shafts, parallax cedar trunks, falling rain and spores."""
        tau = frame.tau
        u, v = surface.u, surface.v
        if shafts > 0:
            # Sunlight shafts break through canopy gaps and widen gently on harmonic bridges.
            shaft_field = self._scratch_layer
            shaft_field.fill(0.0)
            widen = 0.068 + 0.032 * self._mod[_RM_BRIDGE] + 0.024 * self._mod[_RM_CLEARING]
            for idx in range(shafts):
                cx = (-0.72 + idx * (1.44 / max(1, shafts - 1))) * self._half_w
                cx += 0.05 * math.sin(tau * 0.04 + idx * 1.3)
                ray = (u - cx + (v + 0.8) * 0.26) / widen
                shaft_field += np.exp(-(ray * ray))
            shaft_field *= np.clip((0.88 - v) * 0.55, 0.0, 1.0)
            gain = 0.026 + 0.022 * self._mod[_RM_BRIDGE] + 0.016 * self._mod[_RM_HARP]
            surface.add(shaft_field, self.sun, gain)
        if trunks:
            # Distant background cedar trunks and bark ridges frame the mechanical chamber.
            q = np.linspace(-1.0, 1.0, 18, dtype=np.float32)[None, :]
            for depth in range(2):
                tr = self.trunks[depth]
                x0 = ((tr[:, 0:1] * 2.0 - 1.0) * 1.08) * self._half_w
                # Keep central arena clear so foreground machinery dominates
                x0 = np.where(
                    np.abs(x0) < 0.45 * self._half_w,
                    np.sign(x0 + 0.01) * (0.58 + 0.35 * tr[:, 0:1]) * self._half_w,
                    x0,
                )
                sway = (0.012 + 0.008 * depth) * np.sin(tau * 0.07 + tr[:, 1:2] * _TAU)
                tx = (x0 + (1.0 - q) * 0.5 * sway).astype(np.float32)
                ty = np.broadcast_to(q, tx.shape).astype(np.float32)
                self._line(surface, tx, ty, tier="moss", weight=0.22 + 0.12 * depth)
        if rain_layers > 0:
            slant = slant_base + 0.16 * self._mod[_RM_RAIN]
            for depth in range(rain_layers):
                dr = self.drops[depth::rain_layers]
                speed = 0.14 + depth * 0.07
                length = (0.042 + depth * 0.028) * (0.85 + 0.25 * arc)
                dx = (dr[:, 0] * 2.0 - 1.0) * self._half_w * 1.15
                phase = (dr[:, 1] + tau * speed / 2.2) % 1.0
                dy = phase * 2.2 - 1.1
                fade = (np.sin(np.pi * phase) ** 2).astype(np.float32)
                self._seg(
                    surface,
                    dx,
                    dy,
                    dx + slant * length,
                    dy + length,
                    tier="brass" if depth == rain_layers - 1 else "moss",
                    weight=(0.14 + 0.10 * depth) * fade,
                )
        # Rising bioluminescent spores with smooth wrap fade
        sp = self.spores
        s_phase = (sp[:, 1] + tau * (0.016 + 0.008 * sp[:, 0])) % 1.0
        s_fade = (np.sin(np.pi * s_phase) ** 2).astype(np.float32)
        sx = (sp[:, 0] * 2.0 - 1.0) * self._half_w * 0.94 + 0.02 * np.sin(
            tau * 0.05 + sp[:, 2] * _TAU
        )
        sy = 1.04 - 2.08 * s_phase
        self._dot(surface, sx, sy, tier="sun", weight=s_fade * (0.022 + 0.042 * sp[:, 2]))

    def _marks(self, surface: Surface, frame: Frame) -> None:
        """Place pitch-indexed note marks with cubic attack and smooth fade across `MARKS`."""
        if not frame.energy or frame.score is None:
            return
        for part in self.MARKS:
            notes = frame.score.recent(part, frame.t, _MARK_WINDOW_S)[-28:]
            if not len(notes):
                continue
            age = (frame.t - notes["onset"]).astype(np.float32)
            age_frac = np.clip(age / _MARK_WINDOW_S, 0.0, 1.0)
            x, y = self._place(part, notes, age, frame)
            weight = notes["vel"] * _rise(frame.t, notes["onset"]) * _fade(age_frac) * 0.55
            tier = "sun" if part in ("harp", "tenor") else "moss"
            self._dot(surface, x, y, tier=tier, weight=weight)
            # Small halo ring around strong harp/horn note marks
            if part in ("harp", "tenor", "baritone"):
                ang = np.linspace(0.0, _TAU, 12, endpoint=False, dtype=np.float32)[None, :]
                rad = (0.018 + 0.028 * age_frac)[:, None]
                rx = x[:, None] + rad * np.cos(ang)
                ry = y[:, None] + 0.9 * rad * np.sin(ang)
                self._line(
                    surface,
                    rx,
                    ry,
                    tier="sun" if part == "harp" else "brass",
                    weight=weight * 0.45,
                    closed=True,
                )

    def _flush_layers(self, surface: Surface) -> None:
        """Composite the five batched vector and point layers onto `surface.rgb` in place."""
        surface.add(self._stroke_moss, self.moss, 0.88)
        surface.add(self._stroke_brass, self.brass, 0.92)
        surface.add(self._stroke_sun, self.sun, 0.96)
        surface.add(self._dots_moss, self.moss, 0.90)
        surface.add(self._dots_sun, self.sun, 0.98)

    def _paint(self, surface: Surface, frame: Frame, arc: float) -> None:
        """Paint this scene's botanical-clockwork geometry; implemented by subclasses."""
        raise NotImplementedError

    def _place(self, part: str, notes: np.ndarray, age: np.ndarray, frame: Frame):
        """Return `(x, y)` scene coordinates for recent note marks of `part`."""
        raise NotImplementedError

    def render(self, surface: Surface, frame: Frame) -> None:
        """Render one complete botanical-clockwork scene or replay exact held pixels."""
        if self._shape != surface.rgb.shape:
            self.resize(surface)
        if frame.dt == 0 and self._held is not None:
            surface.rgb[:] = self._held
            return
        surface.rgb[:] = self._background
        self._stroke_moss.fill(0.0)
        self._stroke_brass.fill(0.0)
        self._stroke_sun.fill(0.0)
        self._dots_moss.fill(0.0)
        self._dots_sun.fill(0.0)
        self._signals(frame)
        arc = self._progress(frame)
        self._paint(surface, frame, arc)
        self._marks(surface, frame)
        self._flush_layers(surface)
        surface.rgb *= self._vignette[..., None]
        if self._held is None:
            self._held = np.empty_like(surface.rgb)
        self._held[:] = surface.rgb


class _CanopyGears(_RotMachine):
    """Track 1 (*Dew on the Downbeat*): 12 wooden root-gears, 6 rain chutes and 24 fern shutters.

    Kick and snare steps ratchet the twelve interlocking gears across upper canopy and lower
    root strata, sub-bass octaves pump six vertical taproot pistons with crank rods, clipped fuzz
    stabs flip top rain-chute diverter gates and bow dual root-bridge arches on B1/B2, harp plucks
    drop glowing dew beads down the six chutes, and tenor/baritone phrases glide opposed horizontal
    reed shuttles while 24 hinged fern shutters fold open during breath gaps and Open harmonics.
    """

    def __init__(self, movement: Movement):
        super().__init__(movement)
        self.cols_x = np.linspace(-0.78, 0.78, 6, dtype=np.float32)
        self.shutter_y = np.array((-0.24, -0.09, 0.06, 0.21), dtype=np.float32)
        self.bridge_q = np.linspace(-1.0, 1.0, 56, dtype=np.float32)

    def _column_bass_lift(self, frame: Frame) -> np.ndarray:
        """Return per-column piston lift `(6,)` from smoothed bass plus pitch-indexed notes."""
        lift = np.full(6, 0.04 * self._mod[_RM_BASS] + 0.03 * self._mod[_RM_BASS_JUMP], np.float32)
        notes = self._recent(frame, "bass", 0.9)
        if len(notes):
            age = (frame.t - notes["onset"]).astype(np.float32)
            env = notes["vel"] * _rise(frame.t, notes["onset"]) * _fade(age / 0.9)
            cols = notes["midi"].astype(int) % 6
            for c in range(6):
                mask = cols == c
                if np.any(mask):
                    lift[c] += min(0.09, float(np.max(env[mask])) * 0.085)
        return lift

    def _paint(self, surface: Surface, frame: Frame, arc: float) -> None:
        tau = frame.tau
        hw = self._half_w
        self._forest_backdrop(surface, frame, arc, shafts=6, trunks=True, rain_layers=2)
        # Dual arched root-bridge rails that bow apart on B1/B2 harmonic lifts
        bridge_open = 0.04 + 0.07 * self._mod[_RM_BRIDGE] + 0.03 * self._mod[_RM_GUITAR]
        bx = (self.bridge_q * hw * 0.94).astype(np.float32)
        for sign, base_y, tier in ((-1.0, -0.33, "brass"), (1.0, 0.29, "moss")):
            arch = base_y + sign * bridge_open * (1.0 - self.bridge_q**2)
            self._line(surface, bx, arch.astype(np.float32), tier=tier, weight=0.72)
            self._line(
                surface,
                bx,
                (arch + sign * 0.024).astype(np.float32),
                tier="sun" if sign < 0 else "brass",
                weight=0.38,
            )

        # Six vertical rain chutes, top diverter gates, and 24 hinged fern shutters
        chute_half = 0.028 * hw
        shutter_open = np.clip(
            0.25
            + 0.45 * self._mod[_RM_CLEARING]
            + 0.35 * self._mod[_RM_HARP]
            + 0.25 * self._mod[_RM_BRIDGE]
            - 0.20 * self._mod[_RM_GUITAR],
            0.0,
            1.0,
        )
        ten_x = (0.62 * math.sin(tau * 0.14) + 0.28 * self._glides[_GL_TENOR]) * hw
        bar_x = (-0.62 * math.sin(tau * 0.11 + 1.1) + 0.28 * self._glides[_GL_BARI]) * hw

        for col_i, gx in enumerate(self.cols_x):
            cx = float(gx * hw)
            self._cut_chamber(surface, cx - chute_half, -0.34, cx + chute_half, 0.30, darkness=0.62)
            # Twin vertical chute guide rails
            self._seg(
                surface,
                np.array([cx - chute_half, cx + chute_half], np.float32),
                np.array([-0.34, -0.34], np.float32),
                np.array([cx - chute_half, cx + chute_half], np.float32),
                np.array([0.30, 0.30], np.float32),
                tier="moss",
                weight=0.52,
            )
            # Rain-chute diverter gate at top of chute, flipped by fuzz guitar stabs
            gate_tilt = (0.28 + 0.45 * self._mod[_RM_GUITAR]) * (1.0 if col_i % 2 == 0 else -1.0)
            gx0, gy0 = cx, -0.34
            gx1 = cx + math.sin(gate_tilt) * 0.065 * hw
            gy1 = -0.34 + math.cos(gate_tilt) * 0.055
            self._seg(
                surface,
                np.array([gx0], np.float32),
                np.array([gy0], np.float32),
                np.array([gx1], np.float32),
                np.array([gy1], np.float32),
                tier="sun" if self._mod[_RM_GUITAR] > 0.25 else "brass",
                weight=0.78,
            )
            # Four pairs of hinged fern shutters per chute (24 total across 6 chutes)
            near_shuttle = math.exp(-(((cx - ten_x) / (0.24 * hw)) ** 2))
            local_open = float(np.clip(shutter_open + 0.35 * near_shuttle, 0.0, 1.0))
            for sy in self.shutter_y:
                for side in (-1.0, 1.0):
                    hx = cx + side * chute_half
                    self._paint_fern_shutter(
                        surface,
                        hx,
                        float(sy),
                        side * 0.088 * hw,
                        0.025,
                        open_frac=local_open,
                        tier="moss",
                    )
            # Ambient poised dew beads drifting down each rain chute
            for b_i in range(2):
                b_phase = (tau * (0.09 + 0.02 * (col_i % 3)) + col_i * 0.17 + b_i * 0.5) % 1.0
                by = -0.32 + 0.60 * b_phase
                b_fade = math.sin(math.pi * b_phase)
                self._dot(
                    surface,
                    np.array([cx], np.float32),
                    np.array([by], np.float32),
                    tier="sun",
                    weight=0.07 * b_fade,
                )

        # Scored harp dew droplets travelling down pitch-mapped chutes with glowing wakes
        harp_notes = self._recent(frame, "harp", 1.8)[-24:]
        if len(harp_notes):
            h_age = (frame.t - harp_notes["onset"]).astype(np.float32)
            h_frac = np.clip(h_age / 1.8, 0.0, 1.0)
            h_cols = harp_notes["midi"].astype(int) % 6
            hx = self.cols_x[h_cols] * hw
            hy = -0.32 + 0.62 * h_frac
            hw_gain = harp_notes["vel"] * _rise(frame.t, harp_notes["onset"]) * _fade(h_frac)
            self._dot(surface, hx, hy, tier="sun", weight=hw_gain * 0.35)
            self._seg(
                surface,
                hx,
                np.maximum(-0.32, hy - 0.065),
                hx,
                hy,
                tier="sun",
                weight=hw_gain * 0.55,
            )

        # Twelve interlocking wooden root-gears (6 upper canopy, 6 lower root floor)
        # Plus 6 vertical taproot pistons and connecting rods under the bottom gears
        ratch = self._ratchet(tau, 0.5)
        upper_step = (
            ratch * (_TAU / 12.0) + 0.25 * self._mod[_RM_KICK] + 0.20 * self._mod[_RM_SNARE]
        )
        # Lower gears pause smoothly during Open harmonics / Coda clearing
        lower_clutch = 1.0 - 0.55 * self._mod[_RM_CLEARING]
        lower_step = (
            ratch * (_TAU / 14.0) * lower_clutch
            + 0.30 * self._mod[_RM_KICK]
            + 0.18 * self._mod[_RM_BARI]
        )
        piston_lifts = self._column_bass_lift(frame)

        # Ten meshing brass idler pinions (five upper, five lower) bridge the six gear columns.
        for col_i in range(5):
            mid_cx = float(0.5 * (self.cols_x[col_i] + self.cols_x[col_i + 1]) * hw)
            idler_sign = -1.0 if col_i % 2 == 0 else 1.0
            self._paint_wooden_gear(
                surface,
                mid_cx,
                -0.54,
                0.088,
                8,
                idler_sign * upper_step * 1.5,
                spokes=3,
                tier="brass",
                hub_tier="sun",
                hollow=0.35,
            )
            self._paint_wooden_gear(
                surface,
                mid_cx,
                0.50,
                0.092,
                8,
                -idler_sign * lower_step * 1.5,
                spokes=3,
                tier="brass",
                hub_tier="sun",
                hollow=0.35,
            )

        for col_i, gx in enumerate(self.cols_x):
            cx = float(gx * hw)
            sign_u = 1.0 if col_i % 2 == 0 else -1.0
            rad_u = 0.172 if col_i % 2 == 0 else 0.152
            teeth_u = 12 if col_i % 2 == 0 else 10
            ang_u = sign_u * upper_step + (math.pi / teeth_u if sign_u < 0 else 0.0)
            self._paint_wooden_gear(
                surface,
                cx,
                -0.54,
                rad_u,
                teeth_u,
                ang_u,
                spokes=4,
                tier="moss",
                hub_tier="brass",
                hollow=0.38,
            )

            # Lower gear and vertical taproot piston assembly
            sign_l = -sign_u
            rad_l = 0.192 if col_i % 2 == 0 else 0.168
            teeth_l = 14 if col_i % 2 == 0 else 12
            lift = float(piston_lifts[col_i])
            cy_l = 0.52 - lift * 0.45
            ang_l = sign_l * lower_step + (math.pi / teeth_l if sign_l > 0 else 0.0)

            # Taproot piston cylinder sleeve at bottom of frame
            cyl_w = 0.038 * hw
            piston_y = 0.84 - lift * 1.15
            self._cut_chamber(surface, cx - cyl_w, 0.72, cx + cyl_w, 0.96, darkness=0.75)
            self._seg(
                surface,
                np.array([cx - cyl_w, cx + cyl_w, cx - cyl_w], np.float32),
                np.array([0.72, 0.72, piston_y], np.float32),
                np.array([cx - cyl_w, cx + cyl_w, cx + cyl_w], np.float32),
                np.array([0.96, 0.96, piston_y], np.float32),
                tier="brass",
                weight=0.72,
            )
            # Connecting rod from piston head to eccentric crank pin on the lower gear
            crank_x = cx + 0.068 * math.cos(ang_l)
            crank_y = cy_l + 0.062 * math.sin(ang_l)
            self._seg(
                surface,
                np.array([cx], np.float32),
                np.array([piston_y], np.float32),
                np.array([crank_x], np.float32),
                np.array([crank_y], np.float32),
                tier="sun",
                weight=0.82,
            )
            self._paint_wooden_gear(
                surface,
                cx,
                cy_l,
                rad_l,
                teeth_l,
                ang_l,
                spokes=5,
                tier="moss",
                hub_tier="sun" if lift > 0.06 else "brass",
                hollow=0.42,
            )

        # Opposed horizontal reed shuttles across the middle strata (Tavi tenor & Quinn baritone)
        for is_tenor, sx, sy, w_shut, tier, mod_v in (
            (True, ten_x, -0.16, 0.072 * hw, "sun", self._mod[_RM_TENOR]),
            (False, bar_x, 0.13, 0.082 * hw, "brass", self._mod[_RM_BARI]),
        ):
            # Double guide track rails
            self._seg(
                surface,
                np.array([-0.92 * hw, -0.92 * hw], np.float32),
                np.array([sy - 0.022, sy + 0.022], np.float32),
                np.array([0.92 * hw, 0.92 * hw], np.float32),
                np.array([sy - 0.022, sy + 0.022], np.float32),
                tier="moss",
                weight=0.34,
            )
            self._cut_chamber(
                surface, sx - w_shut, sy - 0.055, sx + w_shut, sy + 0.055, darkness=0.75
            )
            # Articulated horn carriage chassis with flared reed bell cone and guide wheels
            dir_cone = 1.0 if is_tenor else -1.0
            hx = np.array(
                [
                    sx - w_shut,
                    sx + w_shut * 0.4 * dir_cone,
                    sx + w_shut * dir_cone,
                    sx + w_shut * dir_cone,
                    sx + w_shut * 0.4 * dir_cone,
                    sx - w_shut,
                ],
                np.float32,
            )
            hy = np.array(
                [sy - 0.032, sy - 0.032, sy - 0.062, sy + 0.062, sy + 0.032, sy + 0.032],
                np.float32,
            )
            self._line(surface, hx, hy, tier=tier, weight=0.82 + 0.45 * mod_v, closed=True)
            # Vertical coupling pawl reaching into the gear teeth
            pawl_y = sy - 0.14 if is_tenor else sy + 0.14
            self._seg(
                surface,
                np.array([sx, sx - w_shut * 0.55, sx + w_shut * 0.55], np.float32),
                np.array([sy, sy - 0.045, sy - 0.045], np.float32),
                np.array([sx, sx - w_shut * 0.55, sx + w_shut * 0.55], np.float32),
                np.array([pawl_y, sy + 0.045, sy + 0.045], np.float32),
                tier="sun",
                weight=0.68,
            )
            self._dot(
                surface,
                np.array([sx], np.float32),
                np.array([sy], np.float32),
                tier="sun",
                weight=0.18 + 0.20 * mod_v,
            )

    def _place(self, part: str, notes: np.ndarray, age: np.ndarray, frame: Frame):
        midi = notes["midi"].astype(int)
        col = midi % 6
        x = self.cols_x[col] * self._half_w
        if part == "bass":
            y = np.full(len(notes), 0.78, dtype=np.float32) - 0.06 * (midi % 4)
        elif part == "tenor":
            y = np.full(len(notes), -0.16, dtype=np.float32)
        elif part == "baritone":
            y = np.full(len(notes), 0.13, dtype=np.float32)
        else:
            y = -0.32 + ((age * 0.38 + (midi % 7) * 0.09) % 0.62)
        return x.astype(np.float32), y.astype(np.float32)


class _MyceliumSwitchboard(_RotMachine):
    """Track 2 (*Spores in the Pocket*): 48 spore relays, 7-node ratchet and twin valve banks.

    Forty-eight rectangular spore relays flank a hollow central clearing wired by braided
    three-strand mycelium buses, twin six-piston saxophone valve banks, vertical conduit hatches
    and a seven-node top bark ratchet that counts the seven-bar funk phrase turn; Break N.C.
    bars unlatch relays while harp cascades shoot Bezier spore arcs across the central void.
    """

    def __init__(self, movement: Movement):
        super().__init__(movement)
        self.ratchet_x = np.linspace(-0.68, 0.68, 7, dtype=np.float32)
        self.valve_x = np.linspace(-0.28, 0.28, 6, dtype=np.float32)
        # Build exactly 48 relay coordinates (24 on left bank: 4x6, 24 on right bank: 4x6)
        # so the central clearing (|x| < 0.34 * half_w) stays completely open and unobstructed.
        left_cols = np.linspace(-0.88, -0.42, 4, dtype=np.float32)
        right_cols = np.linspace(0.42, 0.88, 4, dtype=np.float32)
        cols = np.concatenate((left_cols, right_cols))
        rows = np.linspace(-0.56, 0.64, 6, dtype=np.float32)
        gx, gy = np.meshgrid(cols, rows)
        self.relay_nx = gx.ravel().astype(np.float32)
        self.relay_ny = gy.ravel().astype(np.float32)
        self.relay_rows = rows

    def _paint(self, surface: Surface, frame: Frame, arc: float) -> None:
        tau = frame.tau
        hw = self._half_w
        self._forest_backdrop(surface, frame, arc, shafts=3, trunks=True, rain_layers=1)

        # Hollow central clearing with a carved copper-bark border and vertical conduit hatches.
        clear_w = 0.35 * hw
        self._cut_chamber(
            surface,
            -clear_w,
            -0.34,
            clear_w,
            0.36,
            darkness=0.84,
            rim_color=self.brass,
            rim_gain=0.26,
        )
        # Vertical conduit guillotine hatches on left and right portals of the clearing
        in_break = (
            frame.energy > 0
            and frame.section is not None
            and frame.section.name in ("Break", "Out")
            and self._mod[_RM_KICK] < 0.08
        )
        hatch_open = (0.15 if in_break else 0.55) + 0.40 * self._mod[_RM_GUITAR]
        for side in (-1.0, 1.0):
            px = side * clear_w
            gap = 0.26 * min(1.0, hatch_open)
            self._seg(
                surface,
                np.array([px, px], np.float32),
                np.array([-0.34, 0.36], np.float32),
                np.array([px, px], np.float32),
                np.array([-gap, gap], np.float32),
                tier="sun" if hatch_open > 0.6 else "brass",
                weight=0.88,
            )

        # Braided three-strand horizontal mycelium buses connecting relay rows into the clearing
        bus_q = np.linspace(0.0, 1.0, 44, dtype=np.float32)
        spread = 0.012 + 0.018 * self._mod[_RM_BASS]
        for r_i, ry in enumerate(self.relay_rows):
            for side in (-1.0, 1.0):
                x0 = side * 0.92 * hw
                x1 = side * (clear_w if abs(ry) < 0.34 else 0.0)
                bx = x0 + (x1 - x0) * bus_q
                for strand in (-1.0, 0.0, 1.0):
                    phase = bus_q * 11.0 - side * tau * 0.5 + r_i * 0.9 + strand * 2.1
                    by = ry + strand * spread * np.sin(phase)
                    tier = "brass" if strand == 0.0 else "moss"
                    self._line(
                        surface,
                        bx.astype(np.float32),
                        by.astype(np.float32),
                        tier=tier,
                        weight=0.45 + 0.35 * self._mod[_RM_BASS],
                    )

        # 48 rectangular spore relays (24 left bank, 24 right bank) with mechanical latches
        rx = self.relay_nx * hw
        ry = self.relay_ny
        rw, rh = 0.038 * hw, 0.052
        # Rectangular relay outlines (48, 4)
        box_x = np.stack((rx - rw, rx + rw, rx + rw, rx - rw), axis=-1).astype(np.float32)
        box_y = np.stack((ry - rh, ry - rh, ry + rh, ry + rh), axis=-1).astype(np.float32)
        self._line(surface, box_x, box_y, tier="moss", weight=0.52, closed=True)

        # Determine active latched relays from beat step + recent guitar/harp/drum notes
        idx48 = np.arange(48, dtype=np.float32)
        step_wave = np.sin(idx48 * 0.85 - self._ratchet(tau, 1.0) * 0.9)
        latched = step_wave > (0.65 if in_break else 0.05 - 0.35 * self._mod[_RM_SNARE])
        for part in ("guitar", "harp", "bass"):
            notes = self._recent(frame, part, 0.65)
            if len(notes):
                hit_ids = notes["midi"].astype(int) % 48
                latched[hit_ids] = True
        # Latched relays close a diagonal brass contact bar; unlatched sit horizontal and open
        lx0 = rx - rw * 0.68
        lx1 = rx + rw * 0.68
        ly0 = np.where(latched, ry + rh * 0.55, ry)
        ly1 = np.where(latched, ry - rh * 0.55, ry)
        if np.any(latched):
            self._seg(
                surface,
                lx0[latched],
                ly0[latched],
                lx1[latched],
                ly1[latched],
                tier="sun",
                weight=0.78,
            )
            # Second cross-diagonal on latched relays for dense ASCII/monochrome contrast
            self._seg(
                surface,
                lx0[latched],
                ry[latched] - rh * 0.55,
                lx1[latched],
                ry[latched] + rh * 0.55,
                tier="brass",
                weight=0.55,
            )
        if np.any(~latched):
            self._seg(
                surface,
                lx0[~latched],
                ly0[~latched],
                lx1[~latched],
                ly1[~latched],
                tier="moss",
                weight=0.36,
            )
        # Vertical sub-bass relay pins popping above each relay
        pin_h = 0.022 + (0.032 * self._mod[_RM_BASS] + 0.038 * self._mod[_RM_BASS_JUMP]) * latched
        self._seg(surface, rx, ry - rh, rx, ry - rh - pin_h, tier="brass", weight=0.58)

        # Seven-node top bark ratchet counting the 7-bar funk phrase turn
        bar_s = 4.0 * 60.0 / self.bpm
        bar_pos = (tau / bar_s) % 7.0
        active_node = int(bar_pos) % 7
        node_frac = float(smoothstep(0.0, 0.45, bar_pos - math.floor(bar_pos)))
        tx = self.ratchet_x * hw
        self._seg(
            surface,
            np.array([-0.74 * hw], np.float32),
            np.array([-0.82], np.float32),
            np.array([0.74 * hw], np.float32),
            np.array([-0.82], np.float32),
            tier="moss",
            weight=0.65,
        )
        for n_i in range(7):
            is_cur = n_i == active_node
            rad_n = 0.046 if is_cur else 0.034
            self._paint_wooden_gear(
                surface,
                float(tx[n_i]),
                -0.82,
                rad_n,
                7,
                tau * 0.15 + n_i * 0.4,
                spokes=3 if is_cur else 0,
                tier="sun" if is_cur else "moss",
                hub_tier="sun" if is_cur else "brass",
                hollow=0.35,
            )
        # Escapement pawl arm travelling across the 7 ratchet nodes
        pawl_x = float(
            tx[active_node]
            + (tx[(active_node + 1) % 7] - tx[active_node])
            * node_frac
            * (1 if active_node < 6 else 0)
        )
        self._seg(
            surface,
            np.array([0.0], np.float32),
            np.array([-0.96], np.float32),
            np.array([pawl_x], np.float32),
            np.array([-0.82], np.float32),
            tier="sun",
            weight=0.82,
        )

        # Twin Saxophone Valve Banks above (Tavi tenor) and below (Quinn baritone) the clearing
        vx = self.valve_x * hw
        vw_box = 0.022 * hw
        for is_top, base_y, mod_val, glide_val, tier in (
            (True, -0.42, self._mod[_RM_TENOR], self._glides[_GL_TENOR], "sun"),
            (False, 0.44, self._mod[_RM_BARI], self._glides[_GL_BARI], "brass"),
        ):
            sign = -1.0 if is_top else 1.0
            stroke = 0.055 + 0.075 * mod_val * (
                0.5
                + 0.5 * np.sin(np.arange(6, dtype=np.float32) * 1.2 + tau * 2.2 + glide_val * 2.0)
            )
            vy1 = (base_y + sign * stroke).astype(np.float32)
            # Cylindrical brass valve casings
            vc_x = np.stack((vx - vw_box, vx + vw_box, vx + vw_box, vx - vw_box), axis=-1)
            vc_y = np.stack(
                (
                    np.full(6, base_y, np.float32),
                    np.full(6, base_y, np.float32),
                    np.full(6, base_y + sign * 0.048, np.float32),
                    np.full(6, base_y + sign * 0.048, np.float32),
                ),
                axis=-1,
            )
            self._line(surface, vc_x, vc_y, tier="moss", weight=0.52, closed=True)
            self._seg(
                surface,
                vx,
                np.full(6, base_y, np.float32),
                vx,
                vy1,
                tier=tier,
                weight=0.82,
            )
            # Valve finger-button caps
            self._seg(
                surface,
                vx - vw_box * 0.85,
                vy1,
                vx + vw_box * 0.85,
                vy1,
                tier="sun",
                weight=0.85,
            )
            # Valve manifold thread filament
            fx = np.linspace(-clear_w * 0.94, clear_w * 0.94, 36, dtype=np.float32)
            fy = (
                base_y
                - sign * 0.036
                + 0.024 * (0.3 + mod_val) * np.sin(fx * 9.0 - (1 if is_top else -1) * tau * 0.8)
            )
            self._line(surface, fx, fy.astype(np.float32), tier=tier, weight=0.60 + 0.45 * mod_val)

        # Central clearing Solo compass dial, inner root frame & harp/baritone spore cascades
        dial_ang = np.linspace(0.0, _TAU, 40, endpoint=False, dtype=np.float32)
        dial_r = 0.22
        self._line(
            surface,
            (dial_r * np.cos(dial_ang)).astype(np.float32),
            (0.01 + 0.88 * dial_r * np.sin(dial_ang)).astype(np.float32),
            tier="moss",
            weight=0.45,
            closed=True,
        )
        # Seven-point compass rose ticks inside the central clearing
        rose_ang = np.arange(7, dtype=np.float32) * (_TAU / 7.0) + tau * 0.08
        self._seg(
            surface,
            (0.17 * np.cos(rose_ang)).astype(np.float32),
            (0.01 + 0.88 * 0.17 * np.sin(rose_ang)).astype(np.float32),
            (0.25 * np.cos(rose_ang)).astype(np.float32),
            (0.01 + 0.88 * 0.25 * np.sin(rose_ang)).astype(np.float32),
            tier="brass",
            weight=0.58,
        )
        # Guitar Solo arc pointer sweeping across the upper clearing
        ptr_ang = -math.pi * 0.5 + 0.85 * math.sin(tau * 0.28) + 0.65 * self._glides[_GL_GUITAR]
        self._seg(
            surface,
            np.array([0.0], np.float32),
            np.array([0.01], np.float32),
            np.array([0.24 * math.cos(ptr_ang)], np.float32),
            np.array([0.01 + 0.88 * 0.24 * math.sin(ptr_ang)], np.float32),
            tier="sun",
            weight=0.82,
        )
        # Multi-strand spore cascade arcs across the central clearing
        for k_arc in range(3):
            y_l = -0.20 + k_arc * 0.20 + 0.04 * math.sin(tau * 0.4 + k_arc)
            y_r = 0.20 - k_arc * 0.20 + 0.04 * math.cos(tau * 0.4 - k_arc)
            p0 = np.array([[-clear_w * 0.90, y_l]], np.float32)
            p1 = np.array([[clear_w * 0.90, y_r]], np.float32)
            ctrl = np.array(
                [[0.08 * hw * math.sin(tau * 0.3 + k_arc), -0.18 + 0.16 * k_arc]], np.float32
            )
            ax, ay = _bezier(p0, ctrl, p1)
            self._line(
                surface,
                ax,
                ay,
                tier="sun" if k_arc == 1 else "brass",
                weight=0.46 + 0.35 * self._mod[_RM_HARP],
            )

        harp_notes = self._recent(frame, "harp", 2.4)[-14:]
        if len(harp_notes):
            age = (frame.t - harp_notes["onset"]).astype(np.float32)
            frac = np.clip(age / 2.4, 0.0, 1.0)
            midi = harp_notes["midi"].astype(int)
            y_left = -0.26 + 0.52 * ((midi % 7) / 6.0)
            y_right = -0.26 + 0.52 * (((midi * 3) % 7) / 6.0)
            p0 = np.column_stack((np.full(len(midi), -clear_w * 0.92), y_left)).astype(np.float32)
            p1 = np.column_stack((np.full(len(midi), clear_w * 0.92), y_right)).astype(np.float32)
            ctrl = np.column_stack(
                (
                    (frac - 0.5) * clear_w * 0.5,
                    -0.28 + 0.18 * np.sin(midi),
                )
            ).astype(np.float32)
            arc_x, arc_y = _bezier(p0, ctrl, p1)
            w_arc = harp_notes["vel"] * _rise(frame.t, harp_notes["onset"]) * _fade(frac) * 0.75
            self._line(surface, arc_x, arc_y, tier="sun", weight=w_arc)
            head_idx = np.clip((frac * 28).astype(int), 0, 28)
            row_ids = np.arange(len(midi))
            self._dot(
                surface,
                arc_x[row_ids, head_idx],
                arc_y[row_ids, head_idx],
                tier="sun",
                weight=w_arc * 0.48,
            )

    def _place(self, part: str, notes: np.ndarray, age: np.ndarray, frame: Frame):
        midi = notes["midi"].astype(int)
        idx = midi % 48
        return (self.relay_nx[idx] * self._half_w).astype(np.float32), self.relay_ny[idx].astype(
            np.float32
        )


class _RainCorridorShuttle(_RotMachine):
    """Track 3 (*Fern Line Express*): 6-rail viaduct, vine semaphores, waterwheels and Db louvers.

    A multi-level elevated forest viaduct carries six cross-hatched monorail tracks with sixteen
    milepost blocks across three arched rain-corridor portals. Acoustic 12/8 bell pulses step six
    articulated express shuttles, sub-bass pickups turn four under-deck waterwheels above a braided
    stream, fuzz skanks snap diagonal track-switch arms and open arched rain louvers on Db major
    bridges, and opposed left/right vine semaphore towers swing on tenor and baritone phrases.
    """

    def __init__(self, movement: Movement):
        super().__init__(movement)
        self.rails_y = np.linspace(-0.36, 0.14, 6, dtype=np.float32)
        self.wheels_x = np.linspace(-0.62, 0.62, 4, dtype=np.float32)
        self.portals_x = np.array((-0.56, 0.0, 0.56), dtype=np.float32)
        self.ties_x = np.linspace(-0.80, 0.80, 33, dtype=np.float32)
        self.mileposts_x = np.linspace(-0.76, 0.76, 16, dtype=np.float32)
        self.arch_theta = np.linspace(0.0, math.pi, 36, dtype=np.float32)

    def _paint(self, surface: Surface, frame: Frame, arc: float) -> None:
        tau = frame.tau
        hw = self._half_w
        self._forest_backdrop(
            surface, frame, arc, shafts=4, trunks=False, rain_layers=3, slant_base=0.25
        )

        # Three grand arched bridge portals with double-hinged rain louvers for Db major bridges
        louver_open = 0.20 + 0.65 * self._mod[_RM_BRIDGE] + 0.25 * self._mod[_RM_GUITAR]
        for px_n in self.portals_x:
            pcx = float(px_n * hw)
            prx = 0.22 * hw
            pry = 0.34
            self._cut_chamber(surface, pcx - prx, -0.78, pcx + prx, -0.40, darkness=0.58)
            ax = (pcx + prx * np.cos(self.arch_theta)).astype(np.float32)
            ay = (-0.42 - pry * np.sin(self.arch_theta)).astype(np.float32)
            self._line(surface, ax, ay, tier="brass", weight=0.72)
            self._line(
                surface,
                (pcx + prx * 0.86 * np.cos(self.arch_theta)).astype(np.float32),
                (-0.42 - pry * 0.86 * np.sin(self.arch_theta)).astype(np.float32),
                tier="moss",
                weight=0.48,
            )
            # Double-hinged rain louvers inside the upper portal arch
            louver_y = np.linspace(-0.70, -0.46, 4, dtype=np.float32)
            span = prx * 0.72 * (1.0 - 0.55 * min(1.0, louver_open))
            tilt = 0.035 * louver_open
            for ly in louver_y:
                self._seg(
                    surface,
                    np.array([pcx - prx * 0.76, pcx + prx * 0.76], np.float32),
                    np.array([ly, ly], np.float32),
                    np.array([pcx - prx * 0.76 + span, pcx + prx * 0.76 - span], np.float32),
                    np.array([ly + tilt, ly + tilt], np.float32),
                    tier="sun" if self._mod[_RM_BRIDGE] > 0.3 else "moss",
                    weight=0.52,
                )
            # Lower viaduct masonry piers framing the waterwheels
            for side in (-1.0, 1.0):
                pier_x = pcx + side * prx * 0.92
                self._seg(
                    surface,
                    np.array([pier_x], np.float32),
                    np.array([0.20], np.float32),
                    np.array([pier_x], np.float32),
                    np.array([0.86], np.float32),
                    tier="moss",
                    weight=0.68,
                )

        # Six parallel viaduct rail tracks, cross-hatched ties, and 16 milepost blocks
        rail_span = 0.82 * hw
        self._cut_chamber(surface, -rail_span, -0.40, rail_span, 0.22, darkness=0.68)
        tx_ties = self.ties_x * hw
        for r_i, ry in enumerate(self.rails_y):
            self._seg(
                surface,
                np.array([-rail_span], np.float32),
                np.array([ry], np.float32),
                np.array([rail_span], np.float32),
                np.array([ry], np.float32),
                tier="brass" if r_i % 2 == 0 else "moss",
                weight=0.62,
            )
            # Cross-hatched railroad ties along each track
            self._seg(
                surface,
                tx_ties,
                np.full_like(tx_ties, ry - 0.018),
                tx_ties,
                np.full_like(tx_ties, ry + 0.018),
                tier="moss",
                weight=0.32,
            )

        # Sixteen numbered milepost blocks along the viaduct parapet counting 16-bar cycles
        bar_12_8_s = 2.0  # 12/8 at 3/8=120 -> 4 dotted quarters per bar = 2.0 s per bar
        mile_idx = int((tau / bar_12_8_s) % 16)
        mpx = self.mileposts_x * hw
        mpy = np.full(16, 0.22, dtype=np.float32)
        self._seg(surface, mpx, mpy - 0.025, mpx, mpy + 0.025, tier="brass", weight=0.62)
        self._dot(
            surface,
            np.array([mpx[mile_idx]], np.float32),
            np.array([0.22], np.float32),
            tier="sun",
            weight=0.26,
        )

        # Diagonal track-switch arms between adjacent rails, snapped by fuzz guitar skanks
        sw_x = np.linspace(-0.55, 0.55, 5, dtype=np.float32) * hw
        sw_flip = self._mod[_RM_GUITAR] > 0.22
        for s_i in range(5):
            y0 = float(self.rails_y[s_i])
            y1 = float(self.rails_y[s_i + 1]) if (sw_flip ^ (s_i % 2 == 0)) else y0
            self._seg(
                surface,
                np.array([sw_x[s_i] - 0.045 * hw], np.float32),
                np.array([y0], np.float32),
                np.array([sw_x[s_i] + 0.045 * hw], np.float32),
                np.array([y1], np.float32),
                tier="sun" if sw_flip else "brass",
                weight=0.68,
            )

        # Six articulated express rail shuttles driven by the 12/8 ride-bell timeline
        shuttle_step = self._ratchet(tau, 0.5) * (1.0 - 0.35 * self._mod[_RM_CLEARING])
        cw = 0.058 * hw
        ch_h = 0.024
        for r_i, ry in enumerate(self.rails_y):
            dir_s = 1.0 if r_i % 2 == 0 else -1.0
            pos_n = ((shuttle_step * (0.032 + 0.005 * r_i) * dir_s + r_i * 0.19) % 1.0) * 2.0 - 1.0
            sx = float(pos_n * 0.72 * hw)
            prow = sx + dir_s * cw * 1.35
            hull_x = np.array([sx - cw, sx + cw, prow, sx + cw, sx - cw], np.float32)
            hull_y = np.array([ry - ch_h, ry - ch_h, ry, ry + ch_h, ry + ch_h], np.float32)
            self._line(surface, hull_x, hull_y, tier="sun", weight=0.78, closed=True)
            self._dot(
                surface,
                np.array([sx], np.float32),
                np.array([ry], np.float32),
                tier="sun",
                weight=0.15 + 0.12 * self._mod[_RM_HAT],
            )

        # Twin vine semaphore towers on left (Tavi tenor) and right (Quinn baritone)
        for side, mod_v, glide_v, tier in (
            (-1.0, self._mod[_RM_TENOR], self._glides[_GL_TENOR], "sun"),
            (1.0, self._mod[_RM_BARI], self._glides[_GL_BARI], "brass"),
        ):
            tx = side * 0.89 * hw
            self._seg(
                surface,
                np.array([tx - 0.025 * hw, tx + 0.025 * hw], np.float32),
                np.array([0.42, 0.42], np.float32),
                np.array([tx - 0.012 * hw, tx + 0.012 * hw], np.float32),
                np.array([-0.78, -0.78], np.float32),
                tier="moss",
                weight=0.68,
            )
            # Warren-truss diagonal bracing rungs up the semaphore tower
            rung_y = np.linspace(-0.74, 0.36, 7, dtype=np.float32)
            self._seg(
                surface,
                np.full(6, tx - 0.018 * hw, np.float32),
                rung_y[:-1],
                np.full(6, tx + 0.018 * hw, np.float32),
                rung_y[1:],
                tier="moss",
                weight=0.45,
            )
            # Three pivoted semaphore signal blades per tower
            for b_i, by in enumerate((-0.66, -0.44, -0.22)):
                arm_ang = -side * (
                    0.35 + 0.65 * mod_v + 0.25 * glide_v + 0.18 * math.sin(tau * 0.5 + b_i)
                )
                ax1 = tx - side * math.cos(arm_ang) * 0.11 * hw
                ay1 = by - math.sin(arm_ang) * 0.095
                self._seg(
                    surface,
                    np.array([tx], np.float32),
                    np.array([by], np.float32),
                    np.array([ax1], np.float32),
                    np.array([ay1], np.float32),
                    tier=tier,
                    weight=0.86,
                )
                self._dot(
                    surface,
                    np.array([tx, ax1], np.float32),
                    np.array([by, ay1], np.float32),
                    tier="sun",
                    weight=0.14 + 0.15 * mod_v,
                )

        # Four under-deck rotating waterwheels with deck flumes driven by 12/8 sub-bass pickups
        wheel_clutch = 1.0 - 0.50 * self._mod[_RM_CLEARING]
        wheel_ang = (
            self._ratchet(tau, 0.5) * (_TAU / 16.0) * wheel_clutch
            + 0.45 * self._mod[_RM_BASS]
            + 0.25 * self._mod[_RM_BASS_JUMP]
        )
        for w_i, wx_n in enumerate(self.wheels_x):
            wcx = float(wx_n * hw)
            # Vertical water-chute flume pouring from viaduct deck onto wheel paddles
            self._seg(
                surface,
                np.array([wcx - 0.05 * hw, wcx + 0.05 * hw], np.float32),
                np.array([0.22, 0.22], np.float32),
                np.array([wcx - 0.07 * hw, wcx + 0.07 * hw], np.float32),
                np.array([0.40, 0.40], np.float32),
                tier="brass",
                weight=0.46,
            )
            self._paint_wooden_gear(
                surface,
                wcx,
                0.56,
                0.205,
                16,
                wheel_ang * (1.0 if w_i % 2 == 0 else -1.0) + w_i * 0.4,
                spokes=6,
                tier="moss",
                hub_tier="brass",
                hollow=0.45,
            )
        # Braided lower river stream under the waterwheels
        stream_x = (self.q * 2.0 - 1.0) * hw * 0.94
        for s_i, sy0 in enumerate((0.77, 0.84)):
            sy = sy0 + 0.024 * np.sin(self.q * 14.0 - tau * 0.45 + s_i * 1.6) * (
                1.0 + 0.5 * self._mod[_RM_BASS]
            )
            self._line(surface, stream_x, sy.astype(np.float32), tier="moss", weight=0.60)

        # Parabolic harp dew arcs leaping between vertical rain columns above the viaduct
        harp_notes = self._recent(frame, "harp", 1.8)[-12:]
        if len(harp_notes):
            age = (frame.t - harp_notes["onset"]).astype(np.float32)
            frac = np.clip(age / 1.8, 0.0, 1.0)
            midi = harp_notes["midi"].astype(int)
            c0 = (midi % 5) - 2
            x0 = c0 * 0.32 * hw
            x1 = x0 + np.where(midi % 2 == 0, 0.28 * hw, -0.28 * hw)
            y0 = self.rails_y[midi % 6]
            p0 = np.column_stack((x0, y0)).astype(np.float32)
            p1 = np.column_stack((x1, y0)).astype(np.float32)
            ctrl = np.column_stack(((x0 + x1) * 0.5, y0 - 0.24 - 0.08 * (midi % 3))).astype(
                np.float32
            )
            ax, ay = _bezier(p0, ctrl, p1)
            w_h = harp_notes["vel"] * _rise(frame.t, harp_notes["onset"]) * _fade(frac) * 0.68
            self._line(surface, ax, ay, tier="sun", weight=w_h)

    def _place(self, part: str, notes: np.ndarray, age: np.ndarray, frame: Frame):
        midi = notes["midi"].astype(int)
        if part == "bass":
            col = midi % 4
            return (self.wheels_x[col] * self._half_w).astype(np.float32), np.full(
                len(notes), 0.56, np.float32
            )
        rail = midi % 6
        x = (((midi * 0.17 + frame.tau * 0.06) % 1.0) * 2.0 - 1.0) * self._half_w * 0.74
        return x.astype(np.float32), self.rails_y[rail].astype(np.float32)


class _TaprootTurbines(_RotMachine):
    """Track 4 (*Root System Disco*): 8 spoked taproot turbines, sap columns and dew pendulums.

    Eight spoked taproot turbines fill an underground pump chamber beneath four sliding skylight
    grates, twin crystalline mirror-dew pendulums, four vertical sap columns, opposing horizontal
    baritone/fuzz pressure pistons, and graduated side sap gauges. Four-on-the-floor disco kicks
    ratchet turbine spokes while Drop N.C. bars park turbines as the mirror-dew pendulums swing.
    """

    def __init__(self, movement: Movement):
        super().__init__(movement)
        self.turb_x = np.linspace(-0.64, 0.64, 4, dtype=np.float32)
        self.turb_y = np.array((0.12, 0.52), dtype=np.float32)
        self.gauge_ticks = np.linspace(-0.62, 0.68, 13, dtype=np.float32)
        self.ring_q = np.linspace(0.0, _TAU, 36, endpoint=False, dtype=np.float32)

    def _pendulum_angles(self, frame: Frame) -> tuple[float, float]:
        """Compute damped harmonic pendulum angles for the twin mirror-dew bobs."""
        tau = frame.tau
        base0 = 0.16 * math.sin(tau * 0.55)
        base1 = -0.16 * math.sin(tau * 0.55 + 0.4)
        notes = self._recent(frame, "harp", 4.5)
        if len(notes):
            age = (frame.t - notes["onset"]).astype(np.float32)
            # Damped second-order impulse response excited by harp replies
            imp = notes["vel"] * np.exp(-0.45 * age) * np.sin(2.4 * age)
            even = (notes["midi"].astype(int) % 2) == 0
            if np.any(even):
                base0 += float(np.sum(imp[even])) * 0.14
            if np.any(~even):
                base1 -= float(np.sum(imp[~even])) * 0.14
        return float(np.clip(base0, -0.46, 0.46)), float(np.clip(base1, -0.46, 0.46))

    def _paint(self, surface: Surface, frame: Frame, arc: float) -> None:
        tau = frame.tau
        hw = self._half_w
        # Retractable upper skylight grates open on tenor hooks and B1/B2 bridges
        grate_open = float(
            np.clip(
                0.22 + 0.48 * self._mod[_RM_BRIDGE] + 0.35 * self._mod[_RM_TENOR] + 0.15 * arc,
                0.15,
                1.0,
            )
        )
        self._forest_backdrop(
            surface, frame, arc, shafts=4, trunks=False, rain_layers=1, slant_base=0.14
        )

        # Four sliding skylight grates carry louvers and twin brass-and-wire harmonic shutters.
        for gx_n in self.turb_x:
            gcx = float(gx_n * hw)
            gw = 0.135 * hw
            open_w = gw * grate_open
            self._cut_chamber(surface, gcx - gw, -0.92, gcx + gw, -0.72, darkness=0.65)
            for side in (-1.0, 1.0):
                leaf_x0 = gcx + side * open_w * 0.42
                leaf_x1 = gcx + side * gw
                box_x = np.array([leaf_x0, leaf_x1, leaf_x1, leaf_x0], np.float32)
                box_y = np.array([-0.90, -0.90, -0.74, -0.74], np.float32)
                self._line(
                    surface,
                    box_x,
                    box_y,
                    tier="sun" if grate_open > 0.55 else "brass",
                    weight=0.68,
                    closed=True,
                )
                # Internal skylight louver slats
                slat_y = np.array([-0.85, -0.79], np.float32)
                self._seg(
                    surface,
                    np.full(2, leaf_x0, np.float32),
                    slat_y,
                    np.full(2, leaf_x1, np.float32),
                    slat_y,
                    tier="moss",
                    weight=0.45,
                )
        # Twin brass-and-wire harmonic shutters at upper mid-height (-0.58)
        sh_spread = (0.14 + 0.24 * self._mod[_RM_BRIDGE] + 0.15 * self._mod[_RM_HARP]) * hw
        for side in (-1.0, 1.0):
            sx0 = side * sh_spread
            sx1 = side * (sh_spread + 0.24 * hw)
            self._seg(
                surface,
                np.array([sx0, sx0], np.float32),
                np.array([-0.63, -0.55], np.float32),
                np.array([sx1, sx1], np.float32),
                np.array([-0.63, -0.55], np.float32),
                tier="brass",
                weight=0.60,
            )
            wires_x = np.linspace(sx0, sx1, 6, dtype=np.float32)
            self._seg(
                surface,
                wires_x,
                np.full(6, -0.63, np.float32),
                wires_x,
                np.full(6, -0.55, np.float32),
                tier="sun",
                weight=0.42,
            )

        # Horizontal root-manifold drive pipes linking the four turbine columns
        for cy_pipe in (0.12, 0.52):
            self._seg(
                surface,
                np.array([-0.74 * hw, -0.74 * hw], np.float32),
                np.array([cy_pipe - 0.025, cy_pipe + 0.025], np.float32),
                np.array([0.74 * hw, 0.74 * hw], np.float32),
                np.array([cy_pipe - 0.025, cy_pipe + 0.025], np.float32),
                tier="moss",
                weight=0.45,
            )

        # Four vertical pulsing sap columns behind the turbine columns
        sap_level = 0.25 + 0.45 * self._mod[_RM_SNARE] + 0.30 * self._mod[_RM_GUITAR]
        for c_i, gx_n in enumerate(self.turb_x):
            cx = float(gx_n * hw)
            cw = 0.032 * hw
            self._cut_chamber(surface, cx - cw, -0.66, cx + cw, 0.72, darkness=0.68)
            self._seg(
                surface,
                np.array([cx - cw, cx + cw], np.float32),
                np.array([-0.66, -0.66], np.float32),
                np.array([cx - cw, cx + cw], np.float32),
                np.array([0.72, 0.72], np.float32),
                tier="moss",
                weight=0.52,
            )
            # Rising internal sap meniscus and bubbles
            meniscus_y = 0.68 - min(1.25, sap_level + 0.08 * math.sin(tau * 0.6 + c_i))
            self._seg(
                surface,
                np.array([cx - cw], np.float32),
                np.array([meniscus_y], np.float32),
                np.array([cx + cw], np.float32),
                np.array([meniscus_y], np.float32),
                tier="sun",
                weight=0.82,
            )
            for b_i in range(3):
                by = 0.68 - ((tau * 0.22 + c_i * 0.23 + b_i * 0.33) % 1.0) * (0.68 - meniscus_y)
                self._dot(
                    surface,
                    np.array([cx], np.float32),
                    np.array([by], np.float32),
                    tier="sun",
                    weight=0.09,
                )

        # Eight spoked taproot turbines (4 columns x 2 tiers), halting on Drop N.C. dropouts
        in_drop_rest = (
            frame.energy > 0
            and frame.section is not None
            and frame.section.name in ("Drop", "Open", "Out")
            and self._mod[_RM_KICK] < 0.06
            and self._mod[_RM_BASS] < 0.08
        )
        clutch = 0.12 if in_drop_rest else (1.0 - 0.35 * self._mod[_RM_CLEARING])
        turb_step = (
            self._ratchet(tau, 1.0) * (_TAU / 16.0) * clutch
            + 0.38 * self._mod[_RM_KICK]
            + 0.22 * self._mod[_RM_BASS]
        )
        for r_i, cy in enumerate(self.turb_y):
            for c_i, tx_n in enumerate(self.turb_x):
                cx = float(tx_n * hw)
                sign = 1.0 if (r_i + c_i) % 2 == 0 else -1.0
                rad = (0.165 if r_i == 0 else 0.185) + 0.015 * self._mod[_RM_BASS]
                self._paint_wooden_gear(
                    surface,
                    cx,
                    float(cy),
                    rad,
                    12,
                    sign * turb_step + c_i * 0.4,
                    spokes=8,
                    tier="moss",
                    hub_tier="sun" if r_i == 1 else "brass",
                    hollow=0.44,
                )

        # Twin overhead crystalline mirror-dew pendulums swinging on harp replies
        ang0, ang1 = self._pendulum_angles(frame)
        for p_i, (ax_n, p_ang) in enumerate(((-0.30, ang0), (0.30, ang1))):
            anchor_x = float(ax_n * hw)
            anchor_y = -0.74
            rod_len = 0.48
            bob_x = anchor_x + math.sin(p_ang) * rod_len * hw * 0.75
            bob_y = anchor_y + math.cos(p_ang) * rod_len
            self._seg(
                surface,
                np.array([anchor_x], np.float32),
                np.array([anchor_y], np.float32),
                np.array([bob_x], np.float32),
                np.array([bob_y], np.float32),
                tier="brass",
                weight=0.72,
            )
            # Multi-ringed mirror-dew sphere bob (outer ring, inner ring, 6 facet spokes)
            for b_rad, tier, w_r in ((0.082, "sun", 0.78), (0.044, "brass", 0.62)):
                rx = (bob_x + b_rad * np.cos(self.ring_q)).astype(np.float32)
                ry = (bob_y + 0.92 * b_rad * np.sin(self.ring_q)).astype(np.float32)
                self._line(surface, rx, ry, tier=tier, weight=w_r, closed=True)
            f_ang = np.arange(6, dtype=np.float32) * (_TAU / 6.0) + tau * 0.25 + p_i
            self._seg(
                surface,
                np.full(6, bob_x, np.float32),
                np.full(6, bob_y, np.float32),
                (bob_x + 0.082 * np.cos(f_ang)).astype(np.float32),
                (bob_y + 0.92 * 0.082 * np.sin(f_ang)).astype(np.float32),
                tier="sun",
                weight=0.48,
            )

        # Opposed horizontal pressure pistons beneath the turbines (Quinn baritone vs Hollis fuzz)
        piston_y = 0.84
        self._cut_chamber(surface, -0.78 * hw, 0.77, 0.78 * hw, 0.91, darkness=0.76)
        left_reach = (0.18 + 0.46 * self._mod[_RM_BARI]) * hw
        right_reach = (0.18 + 0.46 * self._mod[_RM_GUITAR]) * hw
        # Left baritone piston rod & head
        lx_head = -0.76 * hw + left_reach
        rx_head = 0.76 * hw - right_reach
        self._seg(
            surface,
            np.array([-0.76 * hw, 0.76 * hw], np.float32),
            np.array([piston_y, piston_y], np.float32),
            np.array([lx_head, rx_head], np.float32),
            np.array([piston_y, piston_y], np.float32),
            tier="brass",
            weight=0.92,
        )
        self._seg(
            surface,
            np.array([lx_head, rx_head], np.float32),
            np.array([piston_y - 0.055, piston_y - 0.055], np.float32),
            np.array([lx_head, rx_head], np.float32),
            np.array([piston_y + 0.055, piston_y + 0.055], np.float32),
            tier="sun",
            weight=0.95,
        )

        # Graduated side sap pressure gauges pumped by Briar Root's sub-bass octaves
        gauge_fill = float(
            np.clip(0.18 + 0.55 * self._mod[_RM_BASS] + 0.35 * self._mod[_RM_BASS_JUMP], 0.08, 1.0)
        )
        fill_top_y = 0.68 - 1.30 * gauge_fill
        for side in (-1.0, 1.0):
            gx = side * 0.90 * hw
            self._cut_chamber(surface, gx - 0.035 * hw, -0.66, gx + 0.035 * hw, 0.72, darkness=0.75)
            # 13 graduated tick marks
            self._seg(
                surface,
                np.full(13, gx - side * 0.032 * hw, np.float32),
                self.gauge_ticks,
                np.full(13, gx + side * 0.018 * hw, np.float32),
                self.gauge_ticks,
                tier="moss",
                weight=0.52,
            )
            # Illuminated sap column bar up to fill_top_y
            self._seg(
                surface,
                np.array([gx], np.float32),
                np.array([0.68], np.float32),
                np.array([gx], np.float32),
                np.array([fill_top_y], np.float32),
                tier="sun",
                weight=1.05,
            )
            # Upper pressure needle flicked by guitar mute scratches
            needle_ang = side * (0.35 + 0.85 * self._mod[_RM_GUITAR])
            self._seg(
                surface,
                np.array([gx], np.float32),
                np.array([-0.74], np.float32),
                np.array([gx - side * math.cos(needle_ang) * 0.07 * hw], np.float32),
                np.array([-0.74 + math.sin(needle_ang) * 0.06], np.float32),
                tier="sun",
                weight=0.78,
            )

    def _place(self, part: str, notes: np.ndarray, age: np.ndarray, frame: Frame):
        midi = notes["midi"].astype(int)
        if part == "harp":
            side = np.where(midi % 2 == 0, -0.30, 0.30) * self._half_w
            return side.astype(np.float32), np.full(len(notes), -0.26, np.float32)
        col = midi % 4
        row = (midi // 4) % 2
        return (self.turb_x[col] * self._half_w).astype(np.float32), self.turb_y[row].astype(
            np.float32
        )


class _RingLatticeCarousel(_RotMachine):
    """Track 5 (*Crooked Bark Step*): 7 concentric 2+2+3 notched bark rings and seed counterweights.

    Seven concentric bark rings carved with asymmetric 2+2+3 notch spacings counter-rotate inside
    twelve articulated perimeter branch levers, fourteen 2+2+3 radial spoke tracks, seven dangling
    seed-pod counterweights, and twin overhead reed shuttle rails. Counter's bassless duet parks
    the outer four rings while inner spiral filaments braid around Quinn Reed's central
    baritone hub.
    """

    def __init__(self, movement: Movement):
        super().__init__(movement)
        self.radii = np.linspace(0.14, 0.76, 7, dtype=np.float32)
        self.theta = np.linspace(0.0, _TAU, 112, endpoint=False, dtype=np.float32)
        # 14 radial spokes spaced in two 2+2+3 half-wheel groupings
        self.spoke_base = np.array((0, 2, 4, 5.5, 7, 9, 11, 12.5), dtype=np.float32) * (_TAU / 14.0)
        self.lever_angles = np.linspace(0.0, _TAU, 12, endpoint=False, dtype=np.float32)
        self.spiral_q = np.linspace(0.0, 1.0, 64, dtype=np.float32)[None, :]
        # Seven dangling seed-pod counterweights (4 left in 2+2, 3 right = 2+2+3)
        self.pods_x = np.array((-0.91, -0.81, -0.71, -0.61, 0.65, 0.78, 0.91), dtype=np.float32)

    def _notch_profile(self, ang: np.ndarray) -> np.ndarray:
        """Return an asymmetric 2+2+3 carved bark tooth wave around `ang`."""
        # Fold angle into 7/8 bar phase in 0..7 so notches sit at counts 0, 2, 4 of each half
        phase7 = ((ang % math.pi) / math.pi) * 7.0
        pulse223 = (
            np.exp(-(((phase7 - 0.5) / 0.32) ** 2))
            + np.exp(-(((phase7 - 2.5) / 0.32) ** 2))
            + 1.25 * np.exp(-(((phase7 - 5.0) / 0.45) ** 2))
        )
        return (pulse223 - 0.45).astype(np.float32)

    def _paint(self, surface: Surface, frame: Frame, arc: float) -> None:
        tau = frame.tau
        hw = self._half_w
        self._forest_backdrop(surface, frame, arc, shafts=3, trunks=False, rain_layers=1)

        cx, cy = 0.0, 0.07
        squash = 0.90
        # Shaded circular carousel floor and concentric dark bark grooves
        bounds = self._box_slice(surface, -0.92, -0.82, 0.92, 0.94)
        if bounds is not None:
            px0, px1, py0, py1 = bounds
            u = surface.u[py0:py1, px0:px1] - cx
            v = (surface.v[py0:py1, px0:px1] - cy) / squash
            r = np.hypot(u, v)
            disc_cov = smoothstep(0.84, 0.78, r)
            grooves = 0.55 + 0.45 * np.cos((r / 0.76) * 7.0 * _TAU)
            surface.rgb[py0:py1, px0:px1] *= (1.0 - 0.52 * disc_cov * (1.0 - 0.35 * grooves))[
                ..., None
            ]
            wood_shade = (
                disc_cov
                * grooves
                * (0.18 + 0.10 * self._mod[_RM_BASS])
                * self._grain[py0:py1, px0:px1]
            )
            for ch in range(3):
                surface.rgb[py0:py1, px0:px1, ch] += wood_shade * self.bark[ch]

        # 7/8 (2+2+3) clockwork ratchet step; outer 4 rings pause during Counter bassless duet
        in_counter_quiet = (
            frame.energy > 0
            and frame.section is not None
            and frame.section.name == "Counter"
            and self._mod[_RM_BASS] < 0.08
        )
        step7 = self._ratchet(tau, 1.0) * (_TAU / 28.0)

        for idx, r in enumerate(self.radii):
            sign = 1.0 if idx % 2 == 0 else -1.0
            outer_clutch = 0.08 if (in_counter_quiet and idx >= 3) else 1.0
            rot = (
                step7 * (1.15 - 0.10 * idx) * sign * outer_clutch
                + 0.24 * self._mod[_RM_KICK] * sign
                + 0.16 * self._mod[_RM_BARI] * (1.0 if idx < 3 else 0.3)
            )
            ang = self.theta + rot
            notch = r * (1.0 + 0.042 * self._notch_profile(ang))
            rx = (cx + notch * np.cos(ang)).astype(np.float32)
            ry = (cy + squash * notch * np.sin(ang)).astype(np.float32)
            if idx % 2 == 0:
                # Even rings: solid double-rimmed sunlit/brass bark ring
                self._line(
                    surface,
                    rx,
                    ry,
                    tier="sun" if idx in (0, 6) else "brass",
                    weight=0.72 + 0.30 * self._mod[_RM_BASS],
                    closed=True,
                )
            else:
                # Odd rings: dashed/notched segments so solid vs dotted rims pop in monochrome
                self._seg(
                    surface,
                    rx[0::2],
                    ry[0::2],
                    rx[1::2],
                    ry[1::2],
                    tier="moss",
                    weight=0.78 + 0.30 * self._mod[_RM_BASS],
                )

        # Central baritone lead hub gear (Quinn Reed) & inner 3-strand Counter spiral braids (Mira)
        self._paint_wooden_gear(
            surface,
            cx,
            cy,
            0.115,
            7,
            step7 * 2.0 + 0.4 * self._mod[_RM_BARI],
            spokes=3,
            tier="sun",
            hub_tier="brass",
            hollow=0.36,
        )
        arms = np.arange(3, dtype=np.float32)[:, None] * (_TAU / 3.0)
        sp_theta = (
            self.spiral_q * (2.6 * math.pi)
            + arms
            + tau * 0.22
            + 0.55 * self._mod[_RM_HARP]
            + 0.45 * self._mod[_RM_BARI]
        )
        sp_r = 0.09 + 0.28 * self.spiral_q
        spx = (cx + sp_r * np.cos(sp_theta)).astype(np.float32)
        spy = (cy + squash * sp_r * np.sin(sp_theta)).astype(np.float32)
        self._line(
            surface,
            spx,
            spy,
            tier="sun",
            weight=0.52 + 0.45 * max(self._mod[_RM_HARP], self._mod[_RM_BARI]),
        )

        # Radial 2+2+3 spoke tracks and sliding guitar-bend spoke pins
        sp_ang = self.spoke_base + step7 * 0.35
        reach = 0.76 + 0.08 * self._mod[_RM_GUITAR]
        sx1 = (cx + reach * np.cos(sp_ang)).astype(np.float32)
        sy1 = (cy + squash * reach * np.sin(sp_ang)).astype(np.float32)
        self._seg(
            surface,
            (cx + 0.14 * np.cos(sp_ang)).astype(np.float32),
            (cy + squash * 0.14 * np.sin(sp_ang)).astype(np.float32),
            sx1,
            sy1,
            tier="brass",
            weight=0.52,
        )
        pin_r = 0.32 + 0.42 * (
            0.5 + 0.5 * np.sin(tau * 0.4 + np.arange(8) + self._glides[_GL_GUITAR] * 2.0)
        )
        self._dot(
            surface,
            (cx + pin_r * np.cos(sp_ang)).astype(np.float32),
            (cy + squash * pin_r * np.sin(sp_ang)).astype(np.float32),
            tier="sun",
            weight=0.14 + 0.16 * self._mod[_RM_GUITAR],
        )

        # Twelve perimeter branch levers respond to odd-bar guitar chops and count-seven hats.
        lever_trip = 0.25 * self._mod[_RM_GUITAR] + 0.25 * self._mod[_RM_HAT]
        l_ang = self.lever_angles
        lx0 = (cx + 0.88 * np.cos(l_ang)).astype(np.float32)
        ly0 = (cy + squash * 0.88 * np.sin(l_ang)).astype(np.float32)
        elbow_ang = l_ang + 0.16 * (1.0 - 2.0 * (np.arange(12) % 2)) * (1.0 + 1.8 * lever_trip)
        lx1 = (cx + 0.77 * np.cos(elbow_ang)).astype(np.float32)
        ly1 = (cy + squash * 0.77 * np.sin(elbow_ang)).astype(np.float32)
        self._seg(surface, lx0, ly0, lx1, ly1, tier="brass", weight=0.68)
        self._dot(surface, lx0, ly0, tier="moss", weight=0.12)

        # Seven dangling seed-pod counterweights with timber crane davits & pulley sheaves
        for p_i, px_n in enumerate(self.pods_x):
            px = float(px_n * hw)
            # Timber crane davit bracket and pulley wheel at y = -0.66
            side_d = -1.0 if px_n < 0 else 1.0
            self._seg(
                surface,
                np.array([px, px + side_d * 0.04 * hw], np.float32),
                np.array([-0.68, -0.62], np.float32),
                np.array([px, px], np.float32),
                np.array([-0.74, -0.68], np.float32),
                tier="brass",
                weight=0.58,
            )
            drop = (
                0.08
                + 0.26 * self._mod[_RM_BASS_JUMP]
                + 0.18 * self._mod[_RM_BASS] * (0.5 + 0.5 * math.sin(tau * 1.4 + p_i * 1.1))
            )
            py = -0.30 + drop + (p_i % 3) * 0.13
            self._seg(
                surface,
                np.array([px], np.float32),
                np.array([-0.66], np.float32),
                np.array([px], np.float32),
                np.array([py - 0.062], np.float32),
                tier="moss",
                weight=0.56,
            )
            # Graduated vertical scale ticks beside the counterweight drop path
            tick_y = np.array([-0.42, -0.24, -0.06, 0.12], np.float32)
            self._seg(
                surface,
                np.full(4, px - 0.018 * hw, np.float32),
                tick_y,
                np.full(4, px - 0.008 * hw, np.float32),
                tick_y,
                tier="moss",
                weight=0.36,
            )
            # Carved seed-pod capsule with inner nucleus and plumb tip
            pod_x = np.array([px, px - 0.028 * hw, px, px + 0.028 * hw], np.float32)
            pod_y = np.array([py - 0.062, py, py + 0.062, py], np.float32)
            self._line(
                surface,
                pod_x,
                pod_y,
                tier="sun" if p_i >= 4 else "brass",
                weight=0.78,
                closed=True,
            )
            self._dot(
                surface,
                np.array([px], np.float32),
                np.array([py], np.float32),
                tier="sun",
                weight=0.14 + 0.14 * self._mod[_RM_BASS],
            )

        # Twin overhead reed shuttle rails (Quinn baritone & Tavi tenor)
        for ry_rail, glide_v, tier in (
            (-0.88, self._glides[_GL_TENOR], "sun"),
            (-0.78, self._glides[_GL_BARI], "brass"),
        ):
            self._seg(
                surface,
                np.array([-0.86 * hw], np.float32),
                np.array([ry_rail], np.float32),
                np.array([0.86 * hw], np.float32),
                np.array([ry_rail], np.float32),
                tier="moss",
                weight=0.45,
            )
            sx = float((0.45 * math.sin(tau * 0.18 + ry_rail * 5.0) + 0.32 * glide_v) * hw)
            self._seg(
                surface,
                np.array([sx - 0.06 * hw], np.float32),
                np.array([ry_rail], np.float32),
                np.array([sx + 0.06 * hw], np.float32),
                np.array([ry_rail], np.float32),
                tier=tier,
                weight=0.95,
            )

    def _place(self, part: str, notes: np.ndarray, age: np.ndarray, frame: Frame):
        midi = notes["midi"].astype(int)
        if part == "bass":
            pod = midi % 7
            px = self.pods_x[pod] * self._half_w
            py = -0.22 + (pod % 3) * 0.12
            return px.astype(np.float32), np.broadcast_to(np.asarray(py, np.float32), px.shape)
        ring = midi % 7
        r = self.radii[ring]
        ang = (midi * 0.45 + frame.tau * 0.08) % _TAU
        return (r * np.cos(ang)).astype(np.float32), (0.07 + 0.90 * r * np.sin(ang)).astype(
            np.float32
        )


class _RiverClockworkCanopy(_RotMachine):
    """Track 6 (*Clearings After Rain*): braided rivers, footbridges, wind-vanes and solo boats.

    Three five-strand braided river channels flow beneath six arched timber footbridges, five
    eight-blade canopy wind-vanes, six stepped bank sluice gates, and retractable central diamond
    lattice panels. Ghost notes ripple the river channels, sub-bass pickups spin the wind-vanes,
    harp chords expand concentric central clearing ripples, and six distinct soloist hull vessels
    navigate across the six bridges before anchoring in Out.
    """

    def __init__(self, movement: Movement):
        super().__init__(movement)
        self.bridges_x = np.linspace(-0.74, 0.74, 6, dtype=np.float32)
        self.vanes_x = np.linspace(-0.72, 0.72, 5, dtype=np.float32)
        self.channels_y = np.array((0.36, 0.58, 0.80), dtype=np.float32)
        self.arch_q = np.linspace(-1.0, 1.0, 28, dtype=np.float32)
        self.ring_q = np.linspace(0.0, _TAU, 56, endpoint=False, dtype=np.float32)

    def resize(self, surface: Surface) -> None:
        """Rebuild shared layers and the radial metric for the central clearing dew pond."""
        super().resize(surface)
        self._pond_metric = np.hypot(surface.u, (surface.v + 0.22) / 0.60).astype(np.float32)

    def _paint_solo_vessel(
        self,
        surface: Surface,
        vessel_id: int,
        bx: float,
        by: float,
        hw: float,
        active: float,
    ) -> None:
        """Draw one of the six distinct soloist boats with dark wake cutout and hull glyph."""
        w = (0.052 + 0.015 * active) * hw
        h = 0.036 + 0.010 * active
        self._cut_chamber(
            surface, bx - w * 1.3, by - h * 1.2, bx + w * 1.3, by + h * 1.2, darkness=0.80
        )
        tier = "sun" if active > 0.20 else "brass"
        if vessel_id == 0:
            # Briar Root: heavy diamond sub-bass barge
            vx = np.array([bx - w, bx, bx + w, bx], np.float32)
            vy = np.array([by, by - h, by, by + h], np.float32)
            self._line(surface, vx, vy, tier=tier, weight=0.92, closed=True)
        elif vessel_id == 1:
            # Hollis Chord: twin-hull fuzz catamaran
            self._seg(
                surface,
                np.array([bx - w, bx - w, bx - w * 0.5], np.float32),
                np.array([by - h * 0.75, by + h * 0.75, by - h * 0.75], np.float32),
                np.array([bx + w, bx + w, bx + w * 0.5], np.float32),
                np.array([by - h * 0.75, by + h * 0.75, by + h * 0.75], np.float32),
                tier=tier,
                weight=0.88,
            )
        elif vessel_id == 2:
            # Oren Floor: hexagonal drum-kit punt
            vx = np.array(
                [bx - w, bx - w * 0.5, bx + w * 0.5, bx + w, bx + w * 0.5, bx - w * 0.5],
                np.float32,
            )
            vy = np.array([by, by - h, by - h, by, by + h, by + h], np.float32)
            self._line(surface, vx, vy, tier=tier, weight=0.90, closed=True)
        elif vessel_id == 3:
            # Mira Fern: crescent harp skiff with vertical mast
            vx = np.array([bx - w, bx - w * 0.4, bx + w * 0.4, bx + w], np.float32)
            vy = np.array([by - h * 0.4, by + h, by + h, by - h * 0.4], np.float32)
            self._line(surface, vx, vy, tier="sun", weight=0.95, closed=True)
            self._seg(
                surface,
                np.array([bx], np.float32),
                np.array([by + h * 0.5], np.float32),
                np.array([bx], np.float32),
                np.array([by - h * 1.6], np.float32),
                tier="sun",
                weight=0.80,
            )
        elif vessel_id == 4:
            # Tavi Reed: winged tenor sloop with triangular sail
            vx = np.array([bx - w, bx + w, bx - w * 0.2], np.float32)
            vy = np.array([by + h * 0.65, by + h * 0.65, by - h * 1.45], np.float32)
            self._line(surface, vx, vy, tier=tier, weight=0.92, closed=True)
        else:
            # Quinn Reed: long baritone keelboat with twin lanterns
            vx = np.array([bx - w * 1.15, bx + w * 1.15, bx + w * 0.75, bx - w * 0.75], np.float32)
            vy = np.array([by - h * 0.35, by - h * 0.35, by + h * 0.95, by + h * 0.95], np.float32)
            self._line(surface, vx, vy, tier=tier, weight=0.92, closed=True)
        self._dot(
            surface,
            np.array([bx], np.float32),
            np.array([by], np.float32),
            tier="sun",
            weight=0.18 + 0.18 * active,
        )

    def _paint(self, surface: Surface, frame: Frame, arc: float) -> None:
        tau = frame.tau
        hw = self._half_w
        self._forest_backdrop(surface, frame, arc, shafts=5, trunks=True, rain_layers=2)

        # Five multi-blade canopy wind-vanes across the upper frame spun by sub-bass pickups
        vane_spin = (
            tau * 0.32 * (1.0 - 0.35 * self._mod[_RM_CLEARING])
            + 0.65 * self._mod[_RM_BASS]
            + 0.35 * self._mod[_RM_BASS_JUMP]
        )
        for v_i, vx_n in enumerate(self.vanes_x):
            vcx = float(vx_n * hw)
            vcy = -0.74
            self._paint_wooden_gear(
                surface,
                vcx,
                vcy,
                0.115,
                8,
                vane_spin * (1.0 if v_i % 2 == 0 else -1.0) + v_i * 0.6,
                spokes=8,
                tier="brass",
                hub_tier="sun",
                hollow=0.32,
            )

        # Central clearing dew pond & retractable diamond-trellis sunlit lattice panels
        self._cut_chamber(surface, -0.56 * hw, -0.46, 0.56 * hw, 0.04, darkness=0.65)
        lattice_open = float(
            np.clip(
                0.24
                + 0.42 * self._mod[_RM_BRIDGE]
                + 0.35 * self._mod[_RM_CLEARING]
                + 0.28 * self._mod[_RM_GUITAR]
                + 0.20 * self._mod[_RM_TENOR],
                0.18,
                0.95,
            )
        )
        inner_edge = 0.52 * hw * lattice_open
        outer_edge = 0.56 * hw
        for side in (-1.0, 1.0):
            x_in = side * inner_edge
            x_out = side * outer_edge
            if abs(x_out - x_in) > 0.03 * hw:
                # Sliding lattice frame and diagonal trellis cross-bars
                box_x = np.array([x_in, x_out, x_out, x_in], np.float32)
                box_y = np.array([-0.44, -0.44, 0.02, 0.02], np.float32)
                self._line(surface, box_x, box_y, tier="brass", weight=0.65, closed=True)
                t_y = np.linspace(-0.42, 0.0, 5, dtype=np.float32)
                self._seg(
                    surface,
                    np.full(4, x_in, np.float32),
                    t_y[:-1],
                    np.full(4, x_out, np.float32),
                    t_y[1:],
                    tier="moss",
                    weight=0.45,
                )
                self._seg(
                    surface,
                    np.full(4, x_out, np.float32),
                    t_y[:-1],
                    np.full(4, x_in, np.float32),
                    t_y[1:],
                    tier="moss",
                    weight=0.45,
                )

        # Expanding concentric central dew ripples (scored harp chords + gentle picture-time breath)
        harp_notes = self._recent(frame, "harp", 3.6)
        if len(harp_notes):
            h_age = ((frame.t - harp_notes["onset"]) / 3.6).astype(np.float32)
            r_radii = 0.06 + 0.52 * h_age
            r_widths = 0.012 + 0.010 * (1.0 - h_age)
            r_gains = _fade(h_age) * harp_notes["vel"] * 0.42 * _rise(frame.t, harp_notes["onset"])
            surface.add(
                _radial_rings(self._pond_metric, r_radii, r_widths, r_gains),
                self.sun,
                0.95,
            )
        for r_i in range(1, 4):
            phase_r = (tau * 0.11 + r_i * 0.33) % 1.0
            rad = 0.07 + 0.36 * phase_r
            fade_r = math.sin(math.pi * phase_r)
            rx = (rad * np.cos(self.ring_q)).astype(np.float32)
            ry = (-0.18 + 0.62 * rad * np.sin(self.ring_q)).astype(np.float32)
            self._line(
                surface,
                rx,
                ry,
                tier="sun" if r_i == 1 else "brass",
                weight=(0.35 + 0.35 * self._mod[_RM_HARP]) * fade_r,
                closed=True,
            )

        # Three five-strand braided river channels and six stepped bank sluice gates
        xs = (self.q * 2.0 - 1.0) * hw * 0.88
        for ch_i, base_y in enumerate(self.channels_y):
            self._cut_chamber(
                surface,
                -0.88 * hw,
                float(base_y - 0.065),
                0.88 * hw,
                float(base_y + 0.065),
                darkness=0.58,
            )
            for strand in range(-2, 3):
                s_off = strand * 0.016
                wave = (
                    0.028
                    * np.sin(self.q * 11.0 - tau * 0.38 + ch_i * 1.5 + strand * 0.9)
                    * (1.0 + 0.55 * self._mod[_RM_SNARE] + 0.35 * self._mod[_RM_HAT])
                )
                y = np.full_like(xs, base_y + s_off) + wave
                tier = "sun" if strand == 0 else ("brass" if abs(strand) == 1 else "moss")
                self._line(
                    surface,
                    xs,
                    y.astype(np.float32),
                    tier=tier,
                    weight=(0.55 if strand == 0 else 0.36) + 0.25 * self._mod[_RM_BASS],
                )
            # Stepped bank sluice gates on left and right ends of each channel
            gate_shut = (
                frame.energy > 0
                and frame.section is not None
                and frame.section.name == "Kit"
                and self._mod[_RM_HARP] < 0.12
            )
            gate_gap = 0.012 if gate_shut else (0.045 + 0.025 * self._mod[_RM_KICK])
            for side in (-1.0, 1.0):
                gx = side * 0.88 * hw
                self._seg(
                    surface,
                    np.array([gx, gx], np.float32),
                    np.array([base_y - 0.075, base_y + 0.075], np.float32),
                    np.array([gx, gx], np.float32),
                    np.array([base_y - gate_gap, base_y + gate_gap], np.float32),
                    tier="sun" if not gate_shut else "brass",
                    weight=0.88,
                )

        # Six arched timber footbridges span the upper riverbank promenade (y = 0.06..0.25).
        for bx_n in self.bridges_x:
            bcx = float(bx_n * hw)
            span_w = 0.115 * hw
            ax = (bcx + self.arch_q * span_w).astype(np.float32)
            crown = 0.16 + 0.03 * self._mod[_RM_GUITAR]
            ay_low = (0.26 - crown * (1.0 - self.arch_q**2)).astype(np.float32)
            ay_high = (ay_low - 0.048).astype(np.float32)
            self._line(surface, ax, ay_low, tier="brass", weight=0.74)
            self._line(surface, ax, ay_high, tier="sun", weight=0.52)
            # Vertical bridge balusters and pier posts extending down to the banks
            self._seg(
                surface,
                ax[::4],
                ay_high[::4],
                ax[::4],
                ay_low[::4],
                tier="moss",
                weight=0.45,
            )
            self._seg(
                surface,
                np.array([bcx - span_w, bcx + span_w], np.float32),
                np.array([0.26, 0.26], np.float32),
                np.array([bcx - span_w, bcx + span_w], np.float32),
                np.array([0.86, 0.86], np.float32),
                tier="moss",
                weight=0.38,
            )

        # Six distinct soloist vessels (boats) navigating beneath the six footbridges
        member_mods = (
            self._mod[_RM_BASS],
            self._mod[_RM_GUITAR],
            self._mod[_RM_SNARE],
            self._mod[_RM_HARP],
            self._mod[_RM_TENOR],
            self._mod[_RM_BARI],
        )
        in_huddle = (
            frame.energy > 0
            and frame.section is not None
            and frame.section.name == "Open"
            and frame.t >= frame.section.end_s - 10.0
        )
        for v_i in range(6):
            act = float(member_mods[v_i])
            home_x = float(self.bridges_x[v_i] * hw)
            ch_y = float(self.channels_y[v_i % 3])
            drift_x = 0.14 * hw * math.sin(tau * (0.20 + 0.03 * v_i) + v_i * 1.1) * (0.35 + act)
            bx = home_x * (0.35 if in_huddle else 1.0) + drift_x
            by = ch_y + 0.025 * math.cos(tau * 0.35 + v_i)
            self._paint_solo_vessel(surface, v_i, bx, by, hw, act)

    def _place(self, part: str, notes: np.ndarray, age: np.ndarray, frame: Frame):
        midi = notes["midi"].astype(int)
        if part == "harp":
            ang = (midi % 12) * (_TAU / 12.0) + frame.tau * 0.1
            rad = 0.12 + 0.18 * np.clip(age / _MARK_WINDOW_S, 0.0, 1.0)
            return (rad * np.cos(ang)).astype(np.float32), (
                -0.18 + 0.62 * rad * np.sin(ang)
            ).astype(np.float32)
        bridge = midi % 6
        ch = midi % 3
        x = self.bridges_x[bridge] * self._half_w
        y = self.channels_y[ch]
        return x.astype(np.float32), y.astype(np.float32)


class _Festival(Scene):
    """Paint Drowning Collective A-04's intergalactic toy-festival scenes (V-03 visuals).

    Cedar Loom's rooted festival places (dock, ramp, lift, canopy, rootwell, river,
    crown bench, ferry banks) hold two unmistakable toy crowds: orange barrel-link
    monkeys drawn as open rings with hook arms and curled tails, and green army
    figures drawn as squared bodies under helmet arcs on flat bases. Spore Atlas's
    score routes move lanterns, garlands and wakes by piano/bass/drum events at
    constant luminance; picture time only sways geometry within fixed bounds, so
    reduced and still frames keep the same legible composition. Each subclass
    picks one scene axis (orbital, diagonal, vertical, horizontal, depth, river,
    radial, transverse) from its track doc.
    """

    MODE = 0
    # Festival inks beyond the six authored palette roles: monkey orange, soldier
    # green and garland brights keep the crowds distinguishable in every scene.
    _MONKEY = linear("#ff8a3c")
    _SOLDIER = linear("#58c96b")
    _GARLAND = tuple(
        linear(c) for c in ("#ffd166", "#ff6b9d", "#4dd8e6", "#b388ff", "#8be26b", "#ff9e57")
    )

    def __init__(self, movement: Movement):
        super().__init__(movement)
        palette = movement.palette or _DEFAULT_PALETTE
        roles = list(palette) + list(_DEFAULT_PALETTE)
        self.deep, self.mid, self.lit = (linear(c) for c in roles[:3])
        self.secondary = linear(roles[3]) if len(palette) > 3 else self._SOLDIER
        self.accent = linear(roles[4]) if len(palette) > 4 else self._GARLAND[1]
        self.highlight = linear(roles[5]) if len(palette) > 5 else self._GARLAND[0]
        rng = np.random.default_rng(movement.seed)
        self.stars = rng.uniform(0, 1, (150, 3)).astype(np.float32)
        self.q = np.linspace(0, 1, 97, dtype=np.float32)
        self._shape = None
        self._held = None
        self._mod = np.zeros(4, dtype=np.float32)

    def resize(self, surface: Surface) -> None:
        """Rebuild backdrop and scratch layers; no musical time advances."""
        self._shape = surface.rgb.shape
        self._half_w = surface.half_w
        self._layer = surface.layer()
        self._detail = surface.layer()
        self._held = None
        y = (surface.v + 1) * 0.5
        self._background = np.empty_like(surface.rgb)
        for channel in range(3):
            self._background[..., channel] = np.interp(
                y,
                (0, 0.55, 1),
                (self.deep[channel] * 0.8, self.mid[channel] * 0.32, self.deep[channel] * 0.35),
            )

    def seek(self) -> None:
        """Drop held pixels and smoothed score levels after a clock jump."""
        self._held = None
        self._mod.fill(0)

    def _signals(self, frame: Frame) -> None:
        target = np.zeros(4, dtype=np.float32)
        if frame.energy:
            target[0] = frame.levels.slow_bass
            target[1] = frame.levels.mid
            target[2] = max(frame.levels.kick, frame.levels.snare, frame.levels.hat)
            if frame.score is not None:
                target[0] = max(target[0], frame.score.level("bass", frame.t, decay_s=0.9))
                target[1] = max(target[1], frame.score.level("piano", frame.t, decay_s=0.7))
                target[2] = max(target[2], frame.score.level("drums", frame.t, decay_s=0.25))
            if frame.section is not None:
                target[3] = frame.section.intensity
        blend = -math.expm1(-max(frame.dt, 0) / 0.65)
        self._mod += (target - self._mod) * blend
        if frame.energy == 0:
            self._mod.fill(0)

    def _stroke(self, surface, x, y, color, weight=1.0, closed=False):
        self._layer.fill(0)
        lines(surface, self._layer, x, y, weight, closed=closed)
        surface.add(self._layer, color)

    def _segs(self, surface, x0, y0, x1, y1, color, weight=1.0):
        self._layer.fill(0)
        segments(surface, self._layer, x0, y0, x1, y1, weight)
        surface.add(self._layer, color)

    def _crowd(self, surface, xs, ys, size, phase):
        """Draw the alternating crowd batched: monkey rings/hooks, soldier squares."""
        xs = np.asarray(xs, dtype=np.float32)
        ys = np.asarray(ys, dtype=np.float32)
        bob = 0.02 * np.sin(phase * 1.6 + np.arange(len(xs)) * 1.7)
        monkeys = np.arange(len(xs)) % 2 == 0
        if monkeys.any():
            cx, cy = xs[monkeys], ys[monkeys] + bob[monkeys]
            a = np.linspace(0, 2 * np.pi, 25, dtype=np.float32)
            rows_x, rows_y = [], []
            for scale, dy in ((0.42, 0.0), (0.20, -0.62)):
                rows_x.append(cx[:, None] + size * scale * np.cos(a)[None, :])
                rows_y.append(cy[:, None] + size * (dy + scale * np.sin(a))[None, :])
            hook = np.linspace(-0.4, 2.4, 13, dtype=np.float32)
            for side in (-1, 1):
                rows_x.append(cx[:, None] + side * size * (0.42 + 0.34 * np.cos(hook))[None, :])
                rows_y.append(cy[:, None] + size * (-0.25 + 0.34 * np.sin(hook))[None, :])
            tail = np.linspace(0, 4.2, 17, dtype=np.float32)
            # Pad the tail row to the ring length with its final point.
            tx = cx[:, None] - size * (0.42 + 0.16 * tail / 4.2 + 0.10 * np.cos(tail))[None, :]
            ty = cy[:, None] + size * (0.35 + 0.10 * np.sin(tail))[None, :]
            rows_x.append(np.pad(tx, ((0, 0), (0, 8)), mode="edge"))
            rows_y.append(np.pad(ty, ((0, 0), (0, 8)), mode="edge"))
            # Hook rows are shorter; pad them the same way before stacking.
            rows_x[2] = np.pad(rows_x[2], ((0, 0), (0, 12)), mode="edge")
            rows_y[2] = np.pad(rows_y[2], ((0, 0), (0, 12)), mode="edge")
            rows_x[3] = np.pad(rows_x[3], ((0, 0), (0, 12)), mode="edge")
            rows_y[3] = np.pad(rows_y[3], ((0, 0), (0, 12)), mode="edge")
            self._layer.fill(0)
            lines(surface, self._layer, np.vstack(rows_x), np.vstack(rows_y), 1.5, closed=True)
            surface.add(self._layer, self._MONKEY)
        if (~monkeys).any():
            cx, cy = xs[~monkeys], ys[~monkeys] - bob[~monkeys]
            a = np.linspace(np.pi, 2 * np.pi, 13, dtype=np.float32)
            self._layer.fill(0)
            lines(
                surface,
                self._layer,
                cx[:, None] + size * 0.30 * np.cos(a)[None, :],
                cy[:, None] + size * (-0.52 + 0.30 * np.sin(a))[None, :],
                1.7,
            )
            surface.add(self._layer, self._SOLDIER)
            # Square body, legs and flat base as one batched segment set.
            rel = np.array(
                [
                    (-0.44, -0.50, 0.44, -0.50),
                    (-0.27, -0.50, -0.27, 0.28),
                    (0.27, -0.50, 0.27, 0.28),
                    (-0.27, 0.28, 0.27, 0.28),
                    (-0.16, 0.28, -0.16, 0.62),
                    (0.16, 0.28, 0.16, 0.62),
                    (-0.48, 0.68, 0.48, 0.68),
                ],
                dtype=np.float32,
            )
            x0 = (cx[:, None] + size * rel[None, :, 0]).ravel()
            y0 = (cy[:, None] + size * rel[None, :, 1]).ravel()
            x1 = (cx[:, None] + size * rel[None, :, 2]).ravel()
            y1 = (cy[:, None] + size * rel[None, :, 3]).ravel()
            self._segs(surface, x0, y0, x1, y1, self._SOLDIER, 1.9)

    def _lanterns(self, surface, xs, ys, radius=0.035):
        """Hang garland lanterns as batched colored points with a bright core."""
        xs = np.asarray(xs, dtype=np.float32)
        ys = np.asarray(ys, dtype=np.float32)
        weight = 260.0 * radius * radius / max(surface.pixel_area, 1e-9) * 0.001
        for i, color in enumerate(self._GARLAND):
            pick = np.arange(len(xs)) % len(self._GARLAND) == i
            if not pick.any():
                continue
            self._detail.fill(0)
            points(surface, self._detail, xs[pick], ys[pick], weight)
            surface.add(self._detail, color, 0.95)

    def _paint(self, surface: Surface, frame: Frame) -> None:
        tau = frame.tau
        bass, piano, kit, section = (float(v) for v in self._mod)
        hw = self._half_w
        q = self.q
        sway = 0.06 * math.sin(tau * 0.35) + 0.08 * piano
        # Star canopy: seeded points drifting slowly, never gated by onsets.
        sx = (self.stars[:, 0] * 2 - 1) * hw * 0.97
        sy = self.stars[:, 1] * 1.7 - 0.95 + 0.01 * np.sin(tau * 0.2 + self.stars[:, 2] * 6.28)
        self._detail.fill(0)
        points(surface, self._detail, sx, sy, 0.02 + 0.05 * self.stars[:, 2])
        surface.add(self._detail, self.highlight, 0.7)
        # Colored root/canopy arcs frame every festival place.
        arc_x = (q * 2 - 1) * hw * 0.98
        for base, color in ((-0.92, self.accent), (0.95, self.secondary)):
            self._stroke(
                surface, arc_x, base + 0.10 * np.sin(q * 6.28 + tau * 0.3 + base), color, 1.3
            )
        mode = self.MODE
        if mode == 0:  # Orbital berth: ring dock, open center, joined lantern rail.
            a = np.linspace(0, 2 * np.pi, 129, dtype=np.float32)
            rot = tau * 0.03 + 0.10 * bass
            for radius, color, weight in (
                (0.72, self.mid, 2.4),
                (0.58, self.lit, 1.4),
                (0.86, self.accent, 1.0),
            ):
                self._stroke(
                    surface,
                    radius * hw * 0.72 * np.cos(a + rot),
                    0.08 + radius * 0.72 * np.sin(a + rot),
                    color,
                    weight,
                    closed=True,
                )
            ang = np.linspace(0.15, 2 * np.pi - 0.15, 12) + rot
            self._crowd(surface, 0.52 * hw * np.cos(ang), 0.08 + 0.52 * np.sin(ang), 0.11, tau)
            la = np.linspace(0, 2 * np.pi, 13)[:-1] + rot * 1.6
            self._lanterns(surface, 0.40 * hw * np.cos(la), 0.08 + 0.40 * np.sin(la))
        elif mode == 1:  # Diagonal ramp with a fifth-step branch and two platforms.
            x = (q * 2 - 1) * hw * 0.9
            y = 0.62 - q * 1.05 + 0.03 * np.sin(q * 9 - tau * 0.5)
            self._stroke(surface, x, y, self.lit, 2.6)
            self._stroke(surface, x, y + 0.16, self.mid, 1.6)
            step = 0.10 + 0.12 * section
            bx = np.array([hw * 0.18, hw * 0.18 + step, hw * 0.55], dtype=np.float32)
            by = np.array([0.05, 0.05 - step, -0.28], dtype=np.float32)
            self._stroke(surface, bx, by, self.accent, 1.8)
            xs = np.linspace(-0.78, 0.78, 9) * hw
            self._crowd(surface, xs, 0.48 - (xs / hw + 0.78) * 0.62, 0.115, tau)
            self._lanterns(surface, xs + 0.05 * hw, 0.30 - (xs / hw + 0.78) * 0.62)
        elif mode == 2:  # Vertical lift shaft: gantry, wheel, stepped treads.
            lift = 0.22 * math.sin(tau * 0.3) + 0.18 * bass
            for side in (-1, 1):
                x = side * hw * 0.42 + 0.02 * np.sin(q * 7 + side)
                self._stroke(surface, x, q * 1.8 - 0.9, self.mid, 2.2)
            self._stroke(
                surface, (q * 2 - 1) * hw * 0.62, -0.78 + 0.05 * np.sin(q * 12), self.accent, 1.6
            )
            a = np.linspace(0, 2 * np.pi, 65, dtype=np.float32)
            self._stroke(
                surface,
                0.20 * hw * np.cos(a + tau * 0.25),
                lift + 0.20 * np.sin(a + tau * 0.25),
                self.lit,
                2.0,
                closed=True,
            )
            for i in range(6):
                y = 0.72 - i * 0.24 + 0.03 * kit * (1 if i % 2 else -1)
                self._segs(
                    surface,
                    np.array([-hw * 0.30], dtype=np.float32),
                    np.array([y], dtype=np.float32),
                    np.array([hw * 0.30], dtype=np.float32),
                    np.array([y], dtype=np.float32),
                    self.highlight,
                    1.5,
                )
            xs = np.array([-0.62, -0.30, 0.30, 0.62]) * hw
            self._crowd(surface, xs, np.array([lift - 0.35, 0.55, 0.55, lift - 0.35]), 0.12, tau)
            self._lanterns(
                surface,
                np.linspace(-0.5, 0.5, 7) * hw,
                np.full(7, -0.62) + 0.03 * np.sin(tau + np.arange(7)),
            )
        elif mode == 3:  # Horizontal canopy tether over a root ledge.
            x = (q * 2 - 1) * hw * 0.94
            arch = -0.55 + 0.38 * (2 * q - 1) ** 2 + sway * np.sin(q * 6.28)
            self._stroke(surface, x, arch, self.lit, 2.8)
            self._stroke(
                surface, x, arch + 0.18 + 0.04 * np.sin(q * 9 - tau * 0.4), self.accent, 1.5
            )
            self._stroke(surface, x, 0.68 + 0.03 * np.sin(q * 5 + tau * 0.3), self.mid, 2.4)
            xs = np.linspace(-0.8, 0.8, 10) * hw
            self._crowd(surface, xs, np.full(10, 0.50), 0.115, tau)
            self._lanterns(surface, xs, -0.28 + 0.10 * (xs / hw) ** 2 + sway)
            pods = np.linspace(-0.6, 0.6, 7) * hw + 0.08 * hw * bass
            self._lanterns(surface, pods, np.full(7, 0.18), radius=0.028)
        elif mode == 4:  # Depth rootwell: spectator tiers and widening depth rings.
            for i in range(5):
                y = -0.62 + i * 0.30
                width = hw * (0.45 + i * 0.11)
                x = (q * 2 - 1) * width
                self._stroke(
                    surface,
                    x,
                    y + 0.04 * np.sin(q * 8 + i + tau * 0.25),
                    self.mid if i % 2 else self.lit,
                    1.8,
                )
                if i % 2 == 0:
                    xs = np.linspace(-0.8, 0.8, 6) * width
                    self._crowd(surface, xs, np.full(6, y - 0.13), 0.085, tau + i)
            a = np.linspace(0, 2 * np.pi, 97, dtype=np.float32)
            for i, radius in enumerate((0.30, 0.48, 0.66)):
                r = radius * (1 + 0.10 * bass * (i + 1) / 3)
                self._stroke(
                    surface,
                    r * hw * 0.8 * np.cos(a),
                    0.62 + r * 0.34 * np.sin(a),
                    self.accent if i == 1 else self.highlight,
                    1.4,
                    closed=True,
                )
            self._lanterns(surface, np.linspace(-0.7, 0.7, 9) * hw, np.full(9, -0.82))
        elif mode == 5:  # Seven-step river: ferry rows, wakes, rim dashes.
            x = (q * 2 - 1) * hw * 0.94
            for i, base in enumerate((0.30, 0.52, 0.74)):
                self._stroke(
                    surface,
                    x,
                    base + 0.05 * np.sin(q * 11 - tau * (0.5 + i * 0.2)),
                    self.accent if i == 1 else self.mid,
                    1.7,
                )
            ferry_x = hw * (0.45 * math.sin(tau * 0.16) + 0.15 * bass)
            hull = np.array([-0.55, -0.42, 0.42, 0.55, -0.55], dtype=np.float32) * hw + ferry_x
            self._stroke(
                surface,
                hull,
                np.array([0.08, 0.24, 0.24, 0.08, 0.08], dtype=np.float32),
                self.highlight,
                2.2,
                closed=True,
            )
            xs = np.linspace(-0.36, 0.36, 7) * hw + ferry_x
            self._crowd(surface, xs, np.full(7, -0.08), 0.11, tau)
            self._lanterns(surface, xs, np.full(7, -0.34))
            dashes = np.linspace(-0.85, 0.85, 14) * hw
            self._segs(
                surface,
                dashes,
                np.full(14, 0.88),
                dashes + hw * 0.05,
                np.full(14, 0.88),
                self.lit,
                1.6,
            )
        elif mode == 6:  # Radial crown garland over a spiral root bench.
            a = np.linspace(0, 2 * np.pi, 129, dtype=np.float32)
            for radius, color in ((0.78, self.accent), (0.62, self.lit), (0.46, self.mid)):
                wobble = 1 + 0.05 * np.sin(a * 7 + tau * 0.4) + 0.05 * kit
                self._stroke(
                    surface,
                    radius * hw * 0.78 * wobble * np.cos(a),
                    -0.05 + radius * 0.78 * wobble * np.sin(a),
                    color,
                    1.7,
                    closed=True,
                )
            spiral = np.linspace(0, 4.5 * np.pi, 129, dtype=np.float32)
            sr = 0.08 + 0.045 * spiral
            self._stroke(
                surface,
                sr * hw * 0.8 * np.cos(spiral + 0.1 * math.sin(tau * 0.3)),
                0.25 + sr * 0.55 * np.sin(spiral),
                self.highlight,
                1.8,
            )
            ang = np.linspace(0.2, 2 * np.pi - 0.2, 12)
            self._crowd(surface, 0.55 * hw * np.cos(ang), -0.05 + 0.55 * np.sin(ang), 0.105, tau)
            la = np.linspace(0, 2 * np.pi, 15)[:-1] + 0.08 * math.sin(tau * 0.3)
            self._lanterns(surface, 0.70 * hw * np.cos(la), -0.05 + 0.70 * np.sin(la))
        else:  # Two banks, one ferry: comb-root quays and a transverse channel.
            for side in (-1, 1):
                for i in range(6):
                    x0 = side * hw * (0.62 + 0.05 * i)
                    self._segs(
                        surface,
                        np.array([x0], dtype=np.float32),
                        np.array([-0.75 + i * 0.28], dtype=np.float32),
                        np.array([side * hw * 0.98], dtype=np.float32),
                        np.array([-0.75 + i * 0.28], dtype=np.float32),
                        self.mid,
                        2.0,
                    )
            progress = float(np.clip(frame.progress, 0, 1)) if frame.energy else 0.5
            ferry_x = hw * (-0.42 + 0.84 * progress + 0.03 * math.sin(tau * 0.4))
            hull = np.array([-0.34, -0.24, 0.24, 0.34, -0.34], dtype=np.float32) * hw + ferry_x
            self._stroke(
                surface,
                hull,
                np.array([0.22, 0.38, 0.38, 0.22, 0.22], dtype=np.float32),
                self.highlight,
                2.2,
                closed=True,
            )
            xs = np.linspace(-0.22, 0.22, 6) * hw + ferry_x
            self._crowd(surface, xs, np.full(6, 0.02), 0.11, tau)
            self._lanterns(
                surface,
                np.linspace(-0.8, 0.8, 11) * hw,
                np.full(11, -0.55) + 0.05 * np.sin(np.arange(11) + tau * 0.5),
            )
            x = (q * 2 - 1) * hw * 0.6
            self._stroke(surface, x, 0.62 + 0.04 * np.sin(q * 13 - tau * 0.6), self.accent, 1.6)
            self._stroke(surface, x, 0.80 + 0.04 * np.cos(q * 11 - tau * 0.5), self.lit, 1.4)
        # Score marks: recent piano notes ride the upper lane, bass the lower.
        if frame.energy and frame.score is not None:
            for part, lane, color in (
                ("piano", -0.88, self.highlight),
                ("bass", 0.92, self.accent),
            ):
                notes = frame.score.recent(part, frame.t, 2.2)[-28:]
                if not len(notes):
                    continue
                age = frame.t - notes["onset"]
                mx = (notes["midi"] - 60) / 36 * hw * 0.8
                my = lane + 0.05 * np.sin(age * 3)
                self._detail.fill(0)
                points(
                    surface, self._detail, mx, my, notes["vel"] * np.sin(np.pi * age / 2.2) * 0.5
                )
                surface.add(self._detail, color, 0.9)

    def render(self, surface: Surface, frame: Frame) -> None:
        """Paint one festival scene, holding exactly when picture dt is zero."""
        if self._shape != surface.rgb.shape:
            self.resize(surface)
        if frame.dt == 0 and self._held is not None:
            surface.rgb[:] = self._held
            return
        surface.rgb[:] = self._background
        self._signals(frame)
        self._paint(surface, frame)
        if self._held is None:
            self._held = np.empty_like(surface.rgb)
        self._held[:] = surface.rgb


class _BerthOfLowLanterns(_Festival):
    """Orbital dock where monkeys and soldiers pass one lantern around open water."""

    MODE = 0


class _FifthStepApproach(_Festival):
    """Diagonal root ramp whose Tilt grouping adds a bounded fifth-step branch."""

    MODE = 1


class _StepLiftCanopy(_Festival):
    """Vertical lift shaft with a bass-driven wheel and kit-raised treads."""

    MODE = 2


class _CanopyTetherDrift(_Festival):
    """Horizontal canopy ties and seed pods drifting over a root ledge."""

    MODE = 3


class _RootwellSoundcheck(_Festival):
    """Depth-tiered rootwell amphitheater with bass-widened floor rings."""

    MODE = 4


class _SevenStepRiver(_Festival):
    """Paper-lantern ferry crossing violet banks on horizontal piano lanes."""

    MODE = 5


class _CrownGarland(_Festival):
    """Radial crown garland and spiral bench under an angular canopy."""

    MODE = 6


class _TwoBanksOneFerry(_Festival):
    """Transverse ferry between comb-root quays, tied at either bank."""

    MODE = 7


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
    "berth-of-low-lanterns": _BerthOfLowLanterns,
    "fifth-step-approach": _FifthStepApproach,
    "step-lift-canopy": _StepLiftCanopy,
    "canopy-tether-drift": _CanopyTetherDrift,
    "rootwell-soundcheck": _RootwellSoundcheck,
    "seven-step-river": _SevenStepRiver,
    "crown-garland": _CrownGarland,
    "two-banks-one-ferry": _TwoBanksOneFerry,
}


def build_scene(movement: Movement) -> Scene:
    """Construct the seeded painter for a pocket, rot or festival chapter.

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
