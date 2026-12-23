"""Reusable visual group palettes, depth layers and motion recipes."""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .color import hue_rotate_oklch, linear
from .fractals import elastic_travel, escape_contours, superformula, voronoi_faults, warped_fbm
from .scene import Scene

ROLES = ("background", "midground", "primary", "secondary", "accent", "highlight")


@dataclass(frozen=True, slots=True)
class Style:
    """One visual group's material, expanded palette, and motion defaults."""

    ident: str
    material: str
    colors: tuple[np.ndarray, ...]
    rotation: float
    period: float
    density: int
    symmetry: int

    @classmethod
    def load(cls, path: Path) -> Style:
        """Load one style TOML and reject fields that cannot produce a useful preview."""
        with path.open("rb") as stream:
            data = tomllib.load(stream)
        try:
            ident, material = data["group"], data["material"]
            if not isinstance(ident, str) or not re.fullmatch(r"V-[0-9]{2,3}", ident):
                raise ValueError("expected a visual group ID such as V-01")
            if material not in {
                "etch",
                "current",
                "grain",
                "mineral",
                "resin",
                "bloom",
                "paper",
                "aperture",
            }:
                raise ValueError("unknown material")
            if (ident == "V-05") != (material == "resin"):
                raise ValueError("V-05 uses its resin trail painter")
            if (ident == "V-06") != (material == "bloom"):
                raise ValueError("V-06 uses its hourglass bloom painter")
            if (ident == "V-09") != (material == "paper"):
                raise ValueError("V-09 uses its paper painter")
            if (ident == "V-10") != (material == "aperture"):
                raise ValueError("V-10 uses its aperture painter")
            colors = tuple(linear(data["palette"][role]) for role in ROLES)
            period, rotation = data["period"], data["rotation"]
            density, symmetry = data["density"], data["symmetry"]
            if not 3 <= period <= 80 or not 0 <= rotation <= 2:
                raise ValueError("period or rotation is outside the style limits")
            if type(density) is not int or type(symmetry) is not int:
                raise ValueError("density and symmetry must be integers")
            if not 4 <= density <= 12 or not 2 <= symmetry <= 16:
                raise ValueError("density or symmetry is outside the style limits")
            return cls(ident, material, colors, rotation, period, density, symmetry)
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(f"{path}: {error}") from error


class StyleScene(Scene):
    """Three depth layers with material grain and independent moving voice groups."""

    def __init__(self, movement, style: Style):
        super().__init__(movement)
        self.style = style
        self._trail = None
        if style.ident == "V-05":
            from .albums.velvet_acacia import VelvetAcaciaScene

            self._trail = VelvetAcaciaScene(movement, colors=style.colors)
        elif style.ident == "V-06":
            from .albums.tin_pail_hepcats import HourglassBloomScene

            # Own cues keep their scene palettes; other albums borrow the house palette.
            self._trail = HourglassBloomScene(movement, colors=style.colors)
        elif style.ident == "V-09":
            from .albums.spare_leaf import PaperScene

            self._trail = PaperScene(movement, colors=style.colors)
        elif style.ident == "V-10":
            from .albums.last_lamp_service import ApertureScene

            self._trail = ApertureScene(movement, colors=style.colors)

    def resize(self, surface) -> None:
        """Resize a native painter when a style preview changes canvas size."""
        if self._trail is not None:
            self._trail.resize(surface)

    def _material(self, x, y, t):
        material = self.style.material
        if material == "etch":
            field = escape_contours(x * 1.3, y * 1.3, julia=0.29 + 0.49j + 0.035 * np.sin(t))
            return (1 - np.exp(-12 * field)) * (0.7 + 0.3 * np.cos(80 * field))
        if material == "current":
            return warped_fbm(x * 1.6, y * 2.8, t, octaves=4)
        if material == "grain":
            return np.exp(-8 * voronoi_faults(x * 2, y * 2, t))
        field = escape_contours(x * 1.2 - 0.42 + 0.04 * np.sin(t), y * 1.5)
        return np.exp(-11 * field) * (0.6 + 0.4 * np.cos(40 * field))

    def render(self, surface, frame) -> None:
        """Paint a fractal field, contrasting orbits, and per-voice foreground bodies."""
        if self._trail is not None:
            self._trail.render(surface, frame)
            return
        style = self.style
        t = frame.tau / style.period
        base, mid, primary, secondary, accent, highlight = style.colors
        surface.fill(base)
        x, y = surface.coarse(3)
        field = surface.upsample(self._material(x, y, t))
        surface.cover(0.26 + 0.42 * field, mid)
        strata = 0.5 + 0.5 * np.cos(46 * field + 2 * surface.v)
        surface.cover(0.24 * strata**9, secondary)
        stretch, skew = {
            "etch": (0.76, 0.16),
            "current": (0.52, -0.34),
            "grain": (0.65, 0.03),
            "mineral": (0.87, 0.26),
        }[style.material]
        u = (surface.u + skew * surface.v) * stretch
        radius = np.hypot(u, surface.v)
        angle = np.arctan2(surface.v, u)
        drift = style.rotation * np.sin(t + self.movement.index * 0.7)
        orbit = superformula(angle + drift, symmetry=style.symmetry, n1=0.8, n2=1.4, n3=1.4)
        rail = np.exp(-75 * np.abs(radius - 0.7 * orbit))
        surface.cover(0.62 * rail, secondary)
        ribs = np.exp(-48 * np.abs(radius - 1.07 * orbit))
        ribs *= 0.3 + 0.7 * np.sin(angle * style.symmetry + drift) ** 8
        surface.cover(0.46 * ribs, accent)

        parts = tuple(frame.score.notes) if frame.score else ()
        groups = max(style.density, len(parts))
        for index in range(groups):
            phase = 2 * np.pi * index / groups
            active = frame.score.level(parts[index], frame.t) if index < len(parts) else 0
            hue = 0.16 * np.sin(t + phase) + 0.24 * active
            color = hue_rotate_oklch((primary, secondary, accent)[index % 3], hue)
            travel = elastic_travel(frame.tau + index * 0.31, period=style.period)
            theta = phase + (1 if index % 2 else -1) * drift
            cx = (0.4 + 0.33 * travel) * np.cos(theta)
            cy = (0.38 + 0.17 * travel) * np.sin(theta + self.movement.index * 0.2)
            dx, dy = u - cx, surface.v - cy
            body = np.hypot(dx, dy * (1.4 + 0.5 * np.cos(phase)))
            edge = np.exp(-60 * np.abs(body - 0.14 - 0.02 * active))
            body_fill = np.clip(1 - body / 0.15, 0, 1)
            surface.cover(np.minimum(1, 0.70 * body_fill + 0.70 * edge), color)
            seam = np.exp(-85 * np.abs(body - 0.08)) * np.exp(-11 * np.abs(dx + dy))
            surface.cover(0.43 * seam, highlight)
