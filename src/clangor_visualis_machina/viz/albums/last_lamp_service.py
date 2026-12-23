"""Last Lamp Service projects a distant broken sash onto four folded surfaces."""

from math import cos, exp, sin

import numpy as np

from ..color import linear
from ..scene import Scene

HOUSE = ("#0b1022", "#293952", "#e59b50", "#597e99", "#60c4bb", "#ffedb7")


class ApertureScene(Scene):
    """Hold the tiny lamp fixed while the projected copy slips against the architecture."""

    def __init__(self, movement, colors=None):
        super().__init__(movement)
        self.colors = colors or tuple(map(linear, HOUSE))

    def resize(self, surface):
        """Cut static silhouettes once per canvas, in fractions of the terminal."""
        self.x = x = (surface.u / surface.half_w + 1) * 0.5
        self.y = y = (surface.v + 1) * 0.5
        ink, slate, _brass, glass, _sea, cream = self.colors
        wall = self.wall = np.empty_like(surface.rgb)
        wall[:] = ink
        wall += np.maximum(0, y * (0.87 - y) * 3)[..., None] * slate
        if self.movement.scene == "deep-fold":
            wall[(y > 0.32) & (y < 0.47) & (x < 0.61 - (y - 0.32) * 0.55)] = ink
            wall[(y > 0.12) & (y < 0.33) & (x > 0.14) & (x < 0.44)] = slate
            wall[(abs(y - 0.12) < 0.009) & (x > 0.115) & (x < 0.475)] = glass
            wall[(y > 0.05) & (y < 0.32) & (abs(x - 0.085) < 0.007)] = ink
            wall[(y > 0.45)] = slate * 0.36
            wall[(abs(y - 0.35) < 0.009) & (x < 0.58)] = glass
            self._lamp(0.29, 0.225, 0.105, 0.17)
            return
        if self.movement.scene == "cut-glass":
            u, v = x - 0.5, y - 0.50
            self.depth = np.maximum(abs(u), abs(v))
            wall[(abs(u) > abs(v))] = slate
            wall[abs(abs(u) - abs(v)) < 0.005] = glass
            wall[self.depth < 0.106] = ink
            self._lamp(0.5, 0.5, 0.119, 0.15)
            return
        if self.movement.scene == "hand-span":
            wall[y > 0.33 + 0.2 * x] = slate
            wall[abs(y - 0.33 - 0.2 * x) < 0.009] = glass
            wall[y > 0.74 + 0.18 * x] = ink
            self._lamp(0.174, 0.20, 0.106, 0.176)
            self.cup = np.hypot((x - 0.612) * 1.65, y - 0.5)
            wall[abs(np.hypot((x - 0.852) * 1.65, y - 0.51) - 0.117) < 0.035] = glass
            wall[self.cup < 0.386] = glass
            wall[self.cup < 0.356] = ink
            wall[abs(self.cup - 0.363) < 0.009] = cream
            return
        wall[y > 0.44] = ink
        wall[(x > 0.60) & (x < 0.89) & (y > 0.18) & (y < 0.44)] = slate
        wall[(x > 0.89) & (y > 0.18 + 0.46 * (x - 0.89))] = ink
        wall[(x > 0.59) & (x < 0.9) & (abs(y - 0.18) < 0.008)] = glass
        wall[(x < 0.5) & (y > 0.44 - 0.38 * (0.5 - x))] = slate
        wall[(x < 0.50) & (abs(y - 0.44 + 0.38 * (0.50 - x)) < 0.009)] = glass
        wall[(x < 0.46) & (y > 0.44 - 0.28 * (0.46 - x))] = ink
        wall[y > 0.46] = slate * 0.54
        self._lamp(0.75, 0.335, 0.09, 0.21)

    def _lamp(self, cx, cy, w, h):
        """Preserve an off-centre dark mullion and broken rail at the far end."""
        ink, _slate, brass, _glass, _sea, cream = self.colors
        u = (self.x - cx) / w
        v = (self.y - cy) / h
        self.wall += np.exp(-0.8 * (u * u + v * v))[..., None] * brass * 0.12
        self.wall[(abs(u) < 0.60) & (abs(v) < 0.56)] = ink
        pane = (
            (abs(u) < 0.5)
            & (abs(v) < 0.5)
            & (abs(u + 0.16) > 0.06)
            & ((abs(v) < 0.065) & (abs(u - 0.16) < 0.12) | (abs(v) >= 0.065))
        )
        self.wall[pane] = cream
        self.wall[pane & (u < -0.16)] = brass

    def render(self, surface, frame):
        """Use score voices separately even where keys and theremin share a player."""
        t = frame.tau
        bass = keys = signal = kit = 0.0
        if score := frame.score:
            bass = score.level("Neri Low", frame.t, decay_s=0.55)
            keys = score.level("Osa Fen", frame.t, kind="tine-keys")
            signal = score.level("Osa Fen", frame.t, kind="theremin", decay_s=1.2)
            kit = score.level("drums", frame.t, decay_s=0.16)
        ink, _slate, brass, glass, sea, cream = self.colors
        rgb = surface.rgb
        rgb[:] = self.wall
        x, y = self.x, self.y
        if self.movement.scene == "deep-fold":
            v = (y - 0.45) / 0.55
            sea_level = v > 0
            drift = min(1, max(0, (frame.t - 8.89) / 4)) * frame.energy
            swell = 0.035 * np.sin(47 * v - 0.7 * t) + 0.023 * kit
            offset = (
                0.29
                + (0.29 + 0.085 * sin(0.092 * t) + 0.055 * bass + 0.015 * frame.levels.bass)
                * drift
                * v
            )
            u = (x - offset - swell * v) / (0.115 + 0.38 * np.maximum(0, v) + 0.066 * signal)
            phase = np.sin(31 * v**2 + 26 * v + kit + 0.12 * t)
            ribbon = sea_level & (phase > -0.62)
            rgb[ribbon & (abs(u) < 0.87) & (abs(u) > 0.58)] = glass * 0.54
            pane = (
                ribbon
                & (abs(u) < 0.5)
                & (abs(u + 0.16) > 0.05)
                & ((abs(v - 0.54) > 0.07) | (abs(u - 0.16) < 0.075))
            )
            rgb[pane] = brass * (0.92 - 0.59 * v[pane, None])
            rgb[pane & (abs(u - 0.33 - 0.12 * keys) < 0.055)] = cream
            rgb[sea_level & (abs(u - 0.97) < 0.09) & (phase > 0.55)] = sea
            return
        if self.movement.scene == "cut-glass":
            depth = self.depth
            landing = 0.256 + 0.035 * sin(0.105 * t) + 0.026 * bass + 0.01 * frame.levels.bass
            landing += 0.068 * frame.energy * exp(-(((frame.t - 80) / 3) ** 2))
            rgb[(abs(depth - landing) < 0.015) | (abs(depth - 0.154) < 0.01)] = glass
            rgb[(abs(depth - 0.375) < 0.009)] = sea * 0.55
            frame_edge = abs(depth - 0.43) < 0.032 + 0.014 * signal
            rgb[frame_edge] = brass
            rgb[frame_edge & (abs(x - 0.64 - 0.08 * keys) < 0.055)] = ink
            rgb[frame_edge & (abs(x - 0.352) < 0.035)] = ink
            rgb[
                (abs(abs(x - 0.5) - 0.425) < 0.02) & (abs(abs(y - 0.5) - 0.19 - 0.05 * kit) < 0.025)
            ] = cream
            return
        if self.movement.scene == "hand-span":
            cup = self.cup
            rgb[abs(cup - 0.423 - 0.022 * bass - 0.009 * frame.levels.bass) < 0.009] = glass
            rgb[(abs(cup - 0.376) < 0.012) & (abs(abs(x - 0.61) - 0.10 - 0.04 * kit) < 0.016)] = sea
            angle = 0.25 * sin(0.058 * t)
            dx, dy = (x - 0.612) * 1.65, y - 0.5
            u = (dx * cos(angle) + dy * sin(angle)) / 0.46
            v = (dy * cos(angle) - dx * sin(angle)) / 0.54
            bend = 0.28 + 0.36 * signal + 0.39 * frame.energy * exp(-(((frame.t - 712) / 12) ** 2))
            reflection = (
                (cup < 0.335)
                & (abs(u) < 0.5)
                & (abs(v) < 0.49)
                & (abs(u + 0.16 - 0.079 * keys) > 0.052)
                & ((abs(v - bend * u * u) > 0.06) | (abs(u - 0.16) < 0.089))
            )
            rgb[reflection] = brass
            rgb[reflection & (u < -0.16)] = cream * 0.70
            rgb[(abs(cup - 0.316) < 0.009) & (y > 0.6) & (x > 0.65)] = cream
            return
        v = (y - 0.44) / 0.56
        sway = 0.09 * sin(0.071 * t) + 0.025 * bass + 0.012 * frame.levels.bass
        u = (x - 0.75 + (0.47 + sway) * v) / (0.09 + 0.43 * np.maximum(v, 0))
        floor = v > 0
        rgb[floor & (abs(u - 0.74) < 0.025)] = glass
        rgb[floor & (abs(u + 0.72) < 0.016)] = glass
        gap = 0.16 + 0.20 * sin(0.14 * t) * (1 - exp(-(((frame.t - 640) / 6) ** 2)))
        rail = 0.58 + 0.05 * sin(0.11 * t) + 0.022 * signal
        spill = (
            floor
            & (abs(u) < 0.50)
            & (abs(u + 0.16) > 0.05)
            & ((abs(v - rail) > 0.045) | (abs(u - gap) < 0.09))
        )
        rgb[spill] = brass * (1 - 0.72 * v[spill, None])
        rgb[spill & (abs(u - 0.47) < 0.022)] = brass
        rgb[spill & (abs(v - 0.25 - 0.04 * keys) < 0.015)] = cream * 0.65
        rgb[(abs(u - 0.88) < 0.09) & (abs(abs(v - 0.72 - 0.044 * kit) - 0.045) < 0.017)] = sea


def build_scene(movement):
    """Select the aperture painter for concert playback."""
    if movement.scene not in ("roof-sill", "deep-fold", "cut-glass", "hand-span"):
        raise ValueError(f"Unknown last lamp service scene: {movement.scene}")
    return ApertureScene(movement)
