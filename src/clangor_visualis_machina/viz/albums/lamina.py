"""Lamina: four slow studies of pressure held between translucent surfaces."""

import numpy as np

from ..color import linear
from ..scene import Scene

PALETTE = ("#111e27", "#304b50", "#b77d59", "#688a82", "#d2b28a", "#efdfc2")
SCENES = ("lamina-1", "lamina-2", "lamina-3", "lamina-4")


class LaminaScene(Scene):
    """A field of overlapping membranes whose edges move slowly in time."""

    def __init__(self, movement):
        super().__init__(movement)
        self.colors = tuple(map(linear, PALETTE))
        self.index = SCENES.index(movement.scene)

    def resize(self, surface):
        """Prepare normalized coordinates that scale with the display."""
        self.x = (surface.u / surface.half_w + 1) * 0.5
        self.y = (surface.v + 1) * 0.5

    def render(self, surface, frame):
        """Drift contours rather than flashing; silence retains the composition."""
        x, y = self.x, self.y
        t = frame.tau
        ink, slate, clay, sea, sand, paper = self.colors
        rgb = surface.rgb
        rgb[:] = ink
        i = self.index
        drift = 0.025 * frame.energy * np.sin(t * 0.045 + i)
        slow = 0.018 * frame.energy * np.sin(t * 0.071 + i * 0.8)
        # Each movement changes the axis, while preserving a shared material.
        if i == 0:
            field = y + 0.37 * x + 0.12 * np.abs(x - 0.43)
        elif i == 1:
            field = x + 0.24 * y + 0.08 * np.sin(y * 5)
        elif i == 2:
            field = np.hypot((x - 0.56) * 0.85, (y - 0.48)) + 0.12 * x
        else:
            field = y - 0.25 * x + 0.07 * np.sin(x * 4)
        edge = 0.46 + drift + slow * np.sin(x * 3 + y * 2)
        shade = np.clip(0.4 + 0.45 * field, 0, 1)
        rgb[:] = ink + slate * shade[..., None] * 0.52
        face = field > edge
        rgb[face] += sea * 0.25
        face2 = field > edge + 0.22
        rgb[face2] += clay * 0.15
        # Close-spaced, subdued isobars give scale without rapid luminance changes.
        line = np.abs(np.sin((field - edge) * 54))
        rgb[(line < 0.095) & (field > edge - 0.20)] += sea * 0.28
        seam = np.abs(field - edge)
        rgb[seam < 0.021] = slate * 0.55
        rgb[seam < 0.006] = sand * 0.66
        # A restrained gauge moves continuously, with no transient-driven flashes.
        gx, gy = (0.22, 0.28) if i % 2 == 0 else (0.75, 0.28)
        ring = np.hypot((x - gx) * 1.2, y - gy)
        rgb[np.abs(ring - 0.105) < 0.004] = sand * 0.55
        needle = np.abs((y - gy) - (0.35 + slow) * (x - gx))
        rgb[(needle < 0.004) & (x > gx) & (x < gx + 0.075)] = paper * 0.62


def build_scene(movement):
    """Construct one of the four pressure studies."""
    if movement.scene not in SCENES:
        raise ValueError(f"Unknown lamina scene: {movement.scene}")
    return LaminaScene(movement)
