"""Run Softtrail Cartography's rounded Joshua Tree trails through a muted cosmos.

All travel, terrain and plant geometry is a closed-form function of picture time.
Long attack envelopes bend objects without driving their color or luminance, so a
seek and a sequential visit to the same musical instant paint the same world.
"""

from __future__ import annotations

import numpy as np

from ..color import linear
from ..draw import lines, segments, smoothstep
from ..scene import Frame, Movement, Scene

PALETTE = ("#151b23", "#34434a", "#8d9f92", "#9b8098", "#b0a17c", "#c8c7b3")
SCENES = (
    "resin-gate",
    "soft-shoulder",
    "rooted-orbit",
    "gum-stone-switchback",
    "pollen-handhold",
    "walk-me-to-the-edge",
    # A-02, The Second Breath: depth, horizontal sway, diagonal switchback.
    "breath-before-the-gate",
    "low-water-full-lungs",
    "switchback-air",
)


class VelvetAcaciaScene(Scene):
    """Project a continuous trail, bulbous boulders and branching Joshua trees.

    Each movement changes the corridor's principal camera drift. The planted
    world always has forward parallax, including during rests and quiet intros.
    """

    def __init__(self, movement: Movement, *, colors=None):
        super().__init__(movement)
        self.chapter = SCENES.index(movement.scene)
        palette = movement.palette if len(movement.palette) == 6 else PALETTE
        self.colors = tuple(linear(color) for color in palette) if colors is None else colors
        rng = np.random.default_rng(movement.seed)
        self.plants = rng.random((22, 5))
        self.stones = rng.random((12, 4))
        self._shape = None

    def resize(self, surface) -> None:
        """Cache strokes and the unchanging sky for a new terminal canvas."""
        self._shape = surface.rgb.shape
        self._layer = surface.layer()
        self._sky = np.empty_like(surface.rgb)
        surface.gradient(self.colors[0], self.colors[1] * 0.65)
        self._sky[:] = surface.rgb

    @staticmethod
    def _signal(frame: Frame, part: str) -> float:
        """Return a seekable, slow-attack phrase envelope rather than a beat trigger."""
        if not frame.energy or frame.score is None:
            return 0.0
        notes = frame.score.recent(part, frame.t, 12)
        age = frame.t - notes["onset"]
        shape = (1 - np.exp(-age / 0.65)) * np.exp(-age / 2.3)
        return float(np.tanh(np.sum(notes["vel"] * shape) * 0.35))

    def _camera(self, tau: float, bass: float) -> tuple[float, float, float]:
        """Return lateral lean, horizon height and roll for this trail chapter."""
        phase = tau * 0.055
        amplitudes = (0.025, 0.21, 0.11, 0.17, 0.035, 0.055, 0.04, 0.19, 0.17)
        lateral = amplitudes[self.chapter] * np.sin(phase + self.chapter)
        lateral += bass * 0.035
        horizon = -0.23 + (0.085 if self.chapter in (4, 7) else 0.018) * np.sin(phase * 1.2)
        roll = (0.12 if self.chapter in (2, 8) else 0.025) * np.sin(phase * 0.8)
        return lateral, horizon, roll

    def _bend(self, z, distance: float, bass: float):
        """Curve the distant trail while keeping its near end under the camera."""
        phase = distance * 0.055 + self.chapter * 0.8
        return (0.7 + bass * 0.4) * (np.sin(phase + z * 0.1) - np.sin(phase))

    def _ground(self, surface, frame, distance, camera, bass, drums):
        lateral, horizon, roll = camera
        y = surface.v - horizon - surface.u * roll
        depth = 2.3 / np.maximum(y, 0.025) - 2
        center = lateral + 1.2 * self._bend(depth, distance, bass) / (depth + 2)
        half_width = 1.45 / (depth + 2)
        ground = smoothstep(0, 0.05, y)
        surface.cover(ground * 0.86, self.colors[1] * 0.53)
        road = 1 - smoothstep(0.82, 1.1, np.abs(surface.u - center) / half_width)
        surface.cover(ground * road * 0.44, self.colors[4] * 0.36)
        # Contours slide underfoot; their fixed material contrast never follows audio.
        world = depth + distance
        contours = np.exp(-(((np.sin(world * 0.7 + drums * 0.12)) / 0.12) ** 2))
        contours *= ground * (0.035 + 0.09 * np.clip(y, 0, 1))
        surface.cover(contours, self.colors[2])
        edge = np.exp(-(((np.abs(surface.u - center) - half_width) / 0.012) ** 2))
        surface.cover(edge * ground * 0.26, self.colors[3])

    def _project(self, z, side, distance, camera, bass):
        lateral, horizon, roll = camera
        scale = 1.2 / (z + 2)
        x = lateral + scale * (side + self._bend(z, distance, bass))
        y = horizon + 2.3 / (z + 2) + x * roll
        return x, y, scale

    def _trees(self, surface, frame, distance, camera, bass, guitar, clarinet):
        values = self.plants
        z = 0.5 + np.remainder(values[:, 0] * 48 - distance, 48)
        side = np.where(np.arange(len(z)) % 2, 1, -1) * (2.0 + values[:, 1] * 4)
        x, y, scale = self._project(z, side, distance, camera, bass)
        height = scale * (2.0 + values[:, 2] * 1.5)
        sway = (0.09 + 0.1 * clarinet) * np.sin(frame.tau * 0.25 + values[:, 3] * 6)
        top_x = x + height * sway
        top_y = y - height
        # A forked trunk and two upward arms keep the silhouettes legible in monochrome.
        x0 = np.stack((x, x, x, top_x - height * 0.42, top_x + height * 0.42))
        y0 = np.stack(
            (y, y - height * 0.55, y - height * 0.64, y - height * 0.66, y - height * 0.73)
        )
        x1 = np.stack(
            (
                top_x,
                top_x - height * 0.42,
                top_x + height * 0.42,
                top_x - height * 0.5,
                top_x + height * 0.5,
            )
        )
        y1 = np.stack(
            (top_y, y - height * 0.66, y - height * 0.73, y - height * 0.94, y - height * 1.03)
        )
        visibility = smoothstep(0.5, 2.0, z) * (1 - smoothstep(42, 48.5, z))
        self._layer.fill(0)
        segments(surface, self._layer, x0, y0, x1, y1, visibility[None, :] * 1.7)
        surface.cover(np.clip(self._layer, 0, 1) * 0.85, self.colors[2] * 0.7)
        # Small rounded leaf fans lean with guitar phrases, while their color stays fixed.
        self._layer.fill(0)
        tips_x = np.stack((top_x, x1[3], x1[4]))
        tips_y = np.stack((top_y, y1[3], y1[4]))
        spread = np.linspace(-0.5, 0.5, 5)
        angle = -np.pi / 2 + spread + guitar * 0.16
        length = height[None, :, None] * 0.22
        xx = np.stack(
            (
                np.broadcast_to(tips_x[..., None], (3, len(z), 5)),
                tips_x[..., None] + length * np.cos(angle),
            ),
            axis=-1,
        )
        yy = np.stack(
            (
                np.broadcast_to(tips_y[..., None], (3, len(z), 5)),
                tips_y[..., None] + length * np.sin(angle),
            ),
            axis=-1,
        )
        lines(surface, self._layer, xx, yy, visibility[None, :, None, None] * 0.8)
        surface.cover(self._layer * 0.5, self.colors[4] * 0.75)

    def _rocks(self, surface, distance, camera, bass):
        values = self.stones
        z = 0.5 + np.remainder(values[:, 0] * 48 - distance, 48)
        side = np.where(np.arange(len(z)) % 2, -1, 1) * (2.6 + values[:, 1] * 4.0)
        x, y, scale = self._project(z, side, distance, camera, bass)
        for index in np.argsort(-z):
            radius = scale[index] * (0.45 + values[index, 2] * 0.65)
            shape = ((surface.u - x[index]) / radius) ** 2
            shape += ((surface.v - y[index] + radius * 0.3) / (radius * 0.65)) ** 2
            alpha = 1 - smoothstep(0.78, 1.1, shape)
            alpha *= smoothstep(0.5, 2.0, z[index]) * (1 - smoothstep(42, 48.5, z[index]))
            surface.cover(alpha * 0.92, self.colors[3] * 0.42)
            rim = np.exp(-(((shape - 0.72) / 0.12) ** 2))
            surface.cover(rim * alpha * 0.16, self.colors[5])

    def render(self, surface, frame: Frame) -> None:
        """Paint a complete deterministic walk with score-driven geometry only."""
        if self._shape != surface.rgb.shape:
            self.resize(surface)
        surface.rgb[:] = self._sky
        bass = self._signal(frame, "Tavi Root")
        guitar = self._signal(frame, "Neri Coil")
        clarinet = self._signal(frame, "Olin Reed")
        theremin = self._signal(frame, "Suri Halo")
        drums = self._signal(frame, "drums")
        camera = self._camera(frame.tau, bass)
        distance = frame.tau * (0.32, 0.36, 0.28, 0.43, 0.25, 0.3, 0.3, 0.27, 0.38)[self.chapter]
        self._ground(surface, frame, distance, camera, bass, drums)
        self._rocks(surface, distance, camera, bass)
        self._trees(surface, frame, distance, camera, bass, guitar, clarinet)
        q = np.linspace(-1, 1, 72)
        self._layer.fill(0)
        x = q * surface.half_w
        y = camera[1] - 0.25 - (0.05 + theremin * 0.035) * (1 - q * q)
        y += 0.015 * np.sin(q * 6 + frame.tau * 0.035)
        lines(surface, self._layer, x, y, 0.45)
        surface.cover(self._layer * 0.25, self.colors[5])
        if self.chapter >= 6:
            # The breath-ring the A-02 school asked to keep: a pale ring over
            # the trail that opens with the clarinet and settles in the rests.
            # Geometry only; its color and luminance never follow the audio.
            breathe = 0.5 + 0.5 * np.sin(frame.tau * 0.45 + self.chapter)
            radius = 0.16 + 0.05 * breathe + 0.09 * clarinet
            ring_x = camera[0] * 0.6
            ring_y = camera[1] - 0.34
            ellipse = ((surface.u - ring_x) / radius) ** 2 + ((surface.v - ring_y) / radius) ** 2
            ring = 1 - smoothstep(0.82, 1.0, np.abs(ellipse - 1.0) / 0.18)
            surface.cover(np.clip(ring, 0, 1) * 0.55, self.colors[5])


def build_scene(movement: Movement) -> Scene:
    """Build one known trail, failing visibly for an unknown scene identifier."""
    if movement.scene not in SCENES:
        raise ValueError(f"unknown Velvet Acacia scene: {movement.scene}")
    return VelvetAcaciaScene(movement)
