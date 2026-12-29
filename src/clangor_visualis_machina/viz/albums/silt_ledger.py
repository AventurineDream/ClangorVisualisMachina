"""Paint Silt Ledger's four moving intaglio plates.

The plate is a deterministic coordinate field. Reed breath bends its contours
and mallet contacts cut short, local grooves which continue to spread after
the attack. Geometry moves while the ink values remain fixed.
"""

from __future__ import annotations

import numpy as np

from ..color import linear
from ..scene import Frame, Movement, Scene

PALETTE = ("#101e27", "#29434a", "#547e79", "#9d5943", "#d28c50", "#f1d7a3")
SCENES = ("offset-sill", "shear-face", "ring-basin", "return-fan")


def _reed(frame: Frame) -> tuple[float, float]:
    """Measure a slow attack and release from the actual reed gates."""
    if frame.score is None or not frame.energy:
        return 0.0, 0.0
    score = frame.score
    held = score.sounding("Ada Quill", frame.t)
    recent = score.recent("Ada Quill", frame.t, 5)
    released = recent[recent["onset"] + recent["gate"] <= frame.t]
    notes = np.concatenate((held, released))
    if not len(notes):
        return 0.0, 0.0
    age = np.maximum(0, frame.t - notes["onset"])
    after = np.maximum(0, age - notes["gate"])
    weight = notes["vel"] * (1 - np.exp(-age / 0.48)) * np.exp(-after / 1.35)
    total = float(weight.sum())
    if total < 1e-5:
        return 0.0, 0.0
    pitch = float(np.sum(weight * np.clip((notes["midi"] - 50) / 19, -1, 1)) / total)
    return float(np.tanh(total)), pitch


def _stroke_fields(x, y, frame: Frame):
    """Return local plate displacement and two engraved traces from mallet notes."""
    displacement = np.zeros_like(x)
    cuts = np.zeros_like(x)
    echoes = np.zeros_like(x)
    if frame.score is None or not frame.energy:
        return displacement, cuts, echoes
    notes = frame.score.recent("Neri Vell", frame.t, 4.8)
    # At high density the oldest scratches have already faded into the plate.
    for note in notes[-12:]:
        age = max(0.0, frame.t - float(note["onset"]))
        vel = float(note["vel"])
        pitch = float(note["midi"])
        cx = 0.79 * np.sin((pitch - 47) * 0.53)
        cy = 0.62 * np.cos((pitch - 48) * 0.36 + 0.6)
        # The strike is a narrow, diagonal ellipsoid. The same position is
        # reused when a pitch returns, like a repeated mark on a printing plate.
        dx = x - cx
        dy = y - cy + 0.40 * dx
        attack = 1 - np.exp(-age / 0.105)
        strength = vel * attack * np.exp(-age / 1.65)
        local = np.exp(-((dx / 0.22) ** 2 + (dy / 0.11) ** 2))
        displacement += 0.075 * strength * local
        line = np.exp(-((dy / 0.021) ** 2)) * np.exp(-((dx / 0.17) ** 4))
        cuts = np.maximum(cuts, vel * attack * np.exp(-age / 0.70) * line)
        radius = np.hypot(dx / 1.35, dy)
        ring = np.exp(-(((radius - (0.052 + age * 0.092)) / 0.012) ** 2))
        arc = np.clip(0.72 + 0.46 * dx / np.maximum(radius, 0.025), 0, 1)
        echo = vel * attack * np.exp(-age / 2.0) * ring * arc
        echoes = np.maximum(echoes, echo)
    return np.minimum(displacement, 0.12), cuts, echoes


class SiltLedgerScene(Scene):
    """Render four folded plates with score-driven incisions and slow curvature."""

    def __init__(self, movement: Movement, *, colors=None):
        super().__init__(movement)
        self.chapter = SCENES.index(movement.scene)
        palette = movement.palette if len(movement.palette) == 6 else PALETTE
        self.colors = tuple(map(linear, palette)) if colors is None else colors
        self._shape = None

    def resize(self, surface) -> None:
        """Cache normalized page coordinates and sample-width estimates."""
        self._shape = surface.rgb.shape
        self.x = surface.u / surface.half_w
        self.y = surface.v
        self.line_width = max(0.014, surface.dy * 0.68)

    def _plate(self, x, y, tau, reed, pitch):
        """Return the engraving coordinate, main fracture, and plate face."""
        bend = reed * (0.078 * np.sin(2.5 * x + 0.20 * tau) + 0.032 * pitch * x)
        y = y + bend
        drift = 0.018 * np.sin(0.12 * tau + 0.8 * x)
        if self.chapter == 0:
            seam = y + 0.61 * x - 0.02 + drift
            field = y + 0.52 * x + 0.23 * np.abs(x + 0.31) + drift
            face = seam
        elif self.chapter == 1:
            seam = x - 0.34 * y - 0.15 * np.sin(3 * y) + drift
            face = seam
            field = y - 0.31 * x + 0.38 * np.tanh(seam * 28) + drift
        elif self.chapter == 2:
            dx = (x + 0.09) * 0.82
            dy = y - 0.04
            radius = np.hypot(dx, dy)
            seam = y + 0.35 * x - 0.12 + drift
            ripple = np.sin(3 * np.arctan2(dy, dx) + 0.1 * tau)
            field = radius + 0.035 * np.minimum(radius / 0.25, 1) * ripple + drift
            face = radius - 0.40
        else:
            dx, dy = x + 0.83, y - 0.77
            angle = np.arctan2(dy, dx)
            seam = y + 0.49 * x - 0.13 + drift
            field = 0.52 * angle + 0.15 * np.hypot(dx, dy) + drift
            face = seam
        return field, seam, face

    def render(self, surface, frame: Frame) -> None:
        """Paint the whole sheet without temporal state or audio-driven light."""
        if self._shape != surface.rgb.shape:
            self.resize(surface)
        ink, slate, teal, rust, brass, paper = self.colors
        x, y = self.x, self.y
        reed, pitch = _reed(frame)
        displacement, cuts, echoes = _stroke_fields(x, y, frame)
        field, seam, face = self._plate(x, y + displacement, frame.tau, reed, pitch)
        width = self.line_width
        surface.fill(ink)
        # A sample-width transition keeps moving folds smooth at every tier.
        mix = np.clip(0.5 + face / (2 * width), 0, 1)
        mix = mix * mix * (3 - 2 * mix)
        surface.cover(mix, slate)
        surface.cover(0.18 + 0.10 * np.cos(2.2 * field), teal * 0.68)
        # Engraved lines alternate broad and fine intervals. Width is kept
        # above a sample to remain legible at smaller terminal tiers.
        broad = np.abs(np.sin(8.1 * field + 0.13 * np.sin(0.07 * frame.tau)))
        fine = np.abs(np.sin(38 * field + 0.7 * np.sin(3.4 * x)))
        broad_line = np.exp(-((broad / 0.105) ** 2))
        fine_line = np.exp(-((fine / min(0.82, 38 * width)) ** 2))
        hatch = np.abs(np.sin(24 * x - 13 * y + 1.8 * np.sin(3 * field)))
        hatch_line = np.exp(-((hatch / 0.19) ** 2))
        hatch_line *= (0.5 + 0.5 * np.cos(9 * field)) ** 4
        surface.cover(0.64 * broad_line, teal)
        fine_line *= 0.45 + 0.55 * (0.5 + 0.5 * np.cos(7 * x + 3 * field)) ** 2
        surface.cover(0.17 * fine_line, paper * 0.64)
        surface.cover(0.22 * hatch_line, ink)
        # A dark lip and a narrow rust cut cross the plate. Fine brass appears
        # only on one edge, like the ink pushed aside by the engraving tool.
        if self.chapter == 2:
            seam = np.where(x > -0.25, seam, seam + 3)
        lip = np.exp(-((seam / 0.095) ** 4))
        slash = np.exp(-((seam / 0.044) ** 4))
        rim = np.exp(-(((seam - 0.056) / max(width, 0.015)) ** 2))
        surface.cover(0.92 * lip, ink)
        surface.cover(0.90 * slash, rust)
        hairline = np.exp(-((np.sin(145 * seam) / 0.22) ** 2)) * slash
        surface.cover(0.44 * hairline, ink)
        surface.cover(0.62 * rim, brass)
        surface.cover(np.minimum(0.90, 0.85 * cuts), paper)
        surface.cover(np.minimum(0.75, 0.44 * echoes), brass)


def build_scene(movement: Movement) -> Scene:
    """Create the requested plate, rejecting unknown scene identifiers."""
    if movement.scene not in SCENES:
        raise ValueError(f"unknown Silt Ledger scene: {movement.scene}")
    return SiltLedgerScene(movement)
