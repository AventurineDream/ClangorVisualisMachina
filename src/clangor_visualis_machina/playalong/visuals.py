"""Draw the listener's play-along notes over an album's scene, in its visual group's idiom.

Each visual group answers a played note in its own grammar (`LOOKS`): Coupon
Seance's house visuals (V-01) throw orbital rings and bowed ribbons, Drowning
Collective's (V-02) raise pressure bodies with ripples, Nurse Log's (V-03) release
spores and grow stems, Quiet Machinery's (V-04) open apertures on measuring traces,
Softtrail Cartography (V-05) draws map trails at constant light, and Hourglass
Bloom (V-06) opens wordless windows whose mirrored petals unfold. The
Carbon Parade (V-07) lifts folded wings off their carbon prints. Wrong Foot
(V-08) launches spring-loaded boxing gloves.
Loose Rivet (V-09) slides a pin inside a punched washer.
Last Lamp Service (V-10) projects a broken rail from a small window. A note's
pitch class sets its column, so the screen reads like the keyboard, and its
register sets its height. Colors come from the movement's palette, one per
instrument.

Geometry moves at once; light does not. The layer is composited after the scene's
tone map and never enters the scene's held picture, so pausing still holds the
exact frame beneath it. Moving lines and dots add at most `_FAST_CAP` linear
luminance to any pixel, below the 0.10 change that counts toward a flash. Soft
glows add at most `_GLOW_CAP`, and each pixel's glow may rise no faster than over
`_GLOW_RISE_S` and fall no faster than over `_GLOW_FALL_S`, so a pixel cannot
complete three flashes in a second however fast the keys are struck. The whole
layer adds at most `_MEAN_CAP` to the mean luminance. Reduced motion slows and
dims the layer; still motion draws nothing.

Units: scene coordinates as in `viz.surface` (vertical extent two, y down),
seconds, MIDI notes and velocities from 0 to 1.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field

import numpy as np

from clangor_visualis_machina.viz import PLAYBACK_FPS
from clangor_visualis_machina.viz import color as colors
from clangor_visualis_machina.viz.draw import points, segments
from clangor_visualis_machina.viz.fx import blur
from clangor_visualis_machina.viz.surface import Surface

from .performer import Activity

# Visual group each scene family belongs to (album docs name the group; the
# families map onto them one to one in the bundled catalog).
FAMILY_GROUPS: dict[str, str] = {
    "coupon": "V-01",
    "haunt": "V-01",
    "vellum": "V-02",
    "aquatic": "V-02",
    "undertow": "V-02",
    "forest": "V-03",
    "pocket": "V-03",
    "rooms": "V-04",
    "dusk": "V-04",
    "velvet_acacia": "V-05",
    "tin_pail_hepcats": "V-06",
    "the_spare_keys": "V-07",
    "kite_socket": "V-08",
    "spare_leaf": "V-09",
    "last_lamp_service": "V-10",
    "coin_birds": "V-14",
    "halation_loom": "V-15",
    "salt_lens": "V-16",
    "held_open": "V-13",
    "lamina": "V-12",
    "silt_ledger": "V-11",
}
LOOKS: dict[str, str] = {
    "V-01": "orbit",
    "V-02": "pressure",
    "V-03": "growth",
    "V-04": "trace",
    "V-05": "trail",
    "V-06": "bloom",
    "V-07": "carbon",
    "V-08": "spring",
    "V-09": "washer",
    "V-10": "sash",
    "V-11": "ledger",
    "V-12": "gust",
    "V-13": "sill",
    "V-14": "crane",
    "V-15": "pleat",
    "V-16": "fin",
}
_LUMA = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
_FAST_CAP = 0.06
_GLOW_CAP = 0.12
_GLOW_RISE_S = 0.25
_GLOW_FALL_S = 1.0
_MEAN_CAP = 0.03
# The overlay is drawn on a grid no finer than this and then enlarged.
_GRID_W, _GRID_H = 240, 120
_REDUCED_SPEED, _REDUCED_LIGHT = 0.35, 0.6
_MAX_ELEMENTS = 48
_MAX_SPORES = 600
_WHITE = np.ones(3, dtype=np.float32)


def group_for(family: str) -> str:
    """Return the visual group whose look answers play-along in a scene family."""
    return FAMILY_GROUPS.get(family, "")


def look_for(group: str) -> str:
    """Return the look a visual group uses; unknown groups get ``halo``."""
    return LOOKS.get(group, "halo")


def _unit_colors(palette: Sequence[str]) -> list[np.ndarray]:
    """Turn palette hex colors into overlay tints of unit luminance.

    Each tint is mixed a third of the way to white so no tint is a saturated red,
    which the flash meter treats more strictly, and so dark palette entries still
    read as light.
    """
    tints: list[np.ndarray] = []
    for value in palette:
        try:
            base = colors.linear(value)
        except ValueError:
            continue
        tint = base * 0.66 + _WHITE * 0.34
        luminance = float(tint @ _LUMA)
        if luminance > 1e-4:
            tints.append((tint / luminance).astype(np.float32))
    if not tints:
        tints = [(_WHITE / float(_WHITE @ _LUMA)).astype(np.float32)]
    # Brightest palette entries first: scenes put their highlights last.
    return tints[::-1]


def _composite(picture: np.ndarray, overlay: np.ndarray) -> None:
    """Lay the overlay on the picture in place: light on dark, color on bright.

    On dark pixels the overlay is screened, adding at most its own luminance.
    Added light barely shows on a bright picture, so there the overlay instead
    recolors the pixel toward its tint at the pixel's own luminance: visible as
    hue, and no luminance change for the flash meter to count. Pixels between
    blend the two.
    """
    shade = picture @ _LUMA
    light = overlay @ _LUMA
    bright = np.clip((shade - 0.25) / 0.25, 0, 1)
    bright = bright * bright * (3 - 2 * bright)
    # Tint at the picture's luminance with its chroma boosted (the tints are pale);
    # out-of-gamut tints move back toward gray at the same luminance.
    tint = overlay / np.maximum(light, 1e-6)[..., None] * shade[..., None]
    tint = shade[..., None] + (tint - shade[..., None]) * 2.5
    np.maximum(tint, 0, out=tint)
    peak = tint.max(axis=-1)
    squeeze = np.where(peak > 1, (1 - shade) / np.maximum(peak - shade, 1e-6), 1.0)
    tint = shade[..., None] + (tint - shade[..., None]) * squeeze[..., None]
    alpha = np.clip(light / 0.08, 0, 0.85) * bright
    screened = picture + overlay * (1 - picture)
    picture += (screened - picture) * (1 - bright)[..., None]
    picture += (tint - picture) * alpha[..., None]


@dataclass
class _Note:
    """One played note's visual state; `env` follows held/released smoothly."""

    note: int
    midi: int
    velocity: float
    slot: int
    born: float
    x: float
    y: float
    held: bool = True
    age: float = 0.0
    released_age: float | None = None
    env: float = 0.0
    seed: float = 0.0
    extra: dict[str, float] = field(default_factory=dict)


class LiveVisuals:
    """The play-along layer for one stage; call `paint` once per displayed frame.

    Args:
        family: Scene family of the playing movement.
        palette: The movement's palette, ``#rrggbb`` strings.
        seed: Stable movement seed; the only source of randomness.
    """

    def __init__(self, family: str = "", palette: Sequence[str] = (), seed: int = 0) -> None:
        self._rng = np.random.default_rng(seed)
        self.group = ""
        self.look = "halo"
        self._tints: list[np.ndarray] = []
        self._notes: dict[int, _Note] = {}
        self._order: list[int] = []
        self._spores = np.zeros((0, 7), dtype=np.float32)  # x y vx vy age life slot
        self._trail: list[tuple[float, float, float, int]] = []  # x y age slot
        self._last: float | None = None
        self._grid: Surface | None = None
        self._grid_key: tuple[int, int, float] | None = None
        self._glow_l: np.ndarray | None = None
        self._glow_tint: np.ndarray | None = None
        # Per-frame drawing: one ink layer and one batch of line segments per instrument.
        self._ink: dict[int, np.ndarray] = {}
        self._segments: dict[int, list[tuple[np.ndarray, ...]]] = {}
        self._drawn = False
        self.set_scene(family, palette)

    def set_scene(self, family: str, palette: Sequence[str]) -> None:
        """Follow a new movement: its group's look and its palette.

        Notes still sounding keep their shapes; only new notes take the new look.
        """
        self.group = group_for(family)
        self.look = look_for(self.group)
        self._tints = _unit_colors(palette)

    @property
    def active(self) -> bool:
        """Whether a frame drawn now would differ from the plain scene."""
        return bool(self._notes or len(self._spores) or self._trail or self._drawn)

    def clear(self) -> None:
        """Forget every shape at once (seek, movement change, leaving play-along)."""
        self._notes.clear()
        self._order.clear()
        self._spores = self._spores[:0]
        self._trail.clear()
        if self._glow_l is not None:
            self._glow_l.fill(0)

    # -- notes ------------------------------------------------------------------

    def feed(self, activity: Iterable[Activity]) -> None:
        """Take note-on and note-off events from `Performer.drain`."""
        for item in activity:
            if item.kind == "on":
                self._note_on(item)
            elif item.kind == "off":
                note = self._notes.get(item.note)
                if note is not None and note.held:
                    note.held = False
                    note.released_age = note.age

    def _note_on(self, item: Activity) -> None:
        pitch_class = item.midi % 12
        register = min(1.0, max(0.0, (item.midi - 30) / 66))
        x_frac = (pitch_class + 0.5) / 12
        note = _Note(
            note=item.note,
            midi=item.midi,
            velocity=max(0.05, min(1.0, item.velocity)),
            slot=item.slot,
            born=item.at,
            x=x_frac,
            y=register,
            seed=float(self._rng.random()),
        )
        self._notes[item.note] = note
        self._order.append(item.note)
        while len(self._order) > _MAX_ELEMENTS:
            self._notes.pop(self._order.pop(0), None)
        if self.look == "growth":
            self._emit_spores(note)
        elif self.look == "trail":
            self._trail.append((x_frac, register, 0.0, item.slot))
            del self._trail[:-24]

    def _emit_spores(self, note: _Note) -> None:
        count = int(10 + 22 * note.velocity)
        rng = self._rng
        burst = np.empty((count, 7), dtype=np.float32)
        burst[:, 0] = note.x
        burst[:, 1] = 0.0
        burst[:, 2] = rng.normal(0, 0.05, count)
        burst[:, 3] = rng.uniform(0.25, 0.55, count) * (0.6 + 0.6 * note.y)
        burst[:, 4] = 0.0
        burst[:, 5] = rng.uniform(1.6, 2.8, count)
        burst[:, 6] = note.slot
        self._spores = np.concatenate([self._spores, burst])[-_MAX_SPORES:]

    # -- painting ---------------------------------------------------------------

    def _tint(self, slot: int) -> np.ndarray:
        return self._tints[slot % len(self._tints)]

    def _layout(self, surface: Surface) -> Surface:
        factor = max(1, math.ceil(max(surface.w / _GRID_W, surface.h / _GRID_H)))
        width = max(1, math.ceil(surface.w / factor))
        height = max(1, math.ceil(surface.h / factor))
        key = (width, height, surface.half_w)
        if self._grid is None or self._grid_key != key:
            self._grid = Surface(width, height, 1, 1, cell_aspect=width / (height * surface.half_w))
            self._grid_key = key
            self._glow_l = np.zeros((height, width), dtype=np.float32)
            self._glow_tint = np.zeros((height, width, 3), dtype=np.float32)
        return self._grid

    def paint(self, surface: Surface, now: float, motion: str) -> None:
        """Advance the layer to `now` and screen it over `surface` in place.

        Args:
            surface: The stage's tone-mapped picture, linear RGB in 0..1.
            now: Monotonic seconds; the layer keeps its own clock, so it moves
                while the music is paused.
            motion: ``full``, ``reduced`` or ``still``. Still draws nothing.
        """
        if motion == "still":
            self.clear()
            self._drawn = False
            self._last = now
            return
        speed = 1.0 if motion == "full" else _REDUCED_SPEED
        light = 1.0 if motion == "full" else _REDUCED_LIGHT
        # The first frame ever counts as one frame long, so a first note shows at once.
        raw_dt = 1 / PLAYBACK_FPS if self._last is None else min(0.1, max(0.0, now - self._last))
        self._last = now
        dt = raw_dt * speed
        grid = self._layout(surface)
        self._advance(dt, raw_dt)
        self._ink = {}
        self._segments = {}
        glow = np.zeros((grid.h, grid.w, 3), dtype=np.float32)
        getattr(self, f"_draw_{self.look}")(grid, glow)
        fast = self._compose(grid)
        self._finish(fast, glow, raw_dt, light)
        assert self._glow_l is not None and self._glow_tint is not None
        overlay = fast + self._glow_tint * self._glow_l[..., None]
        self._drawn = bool(overlay.any())
        if not self._drawn:
            return
        mean = float((overlay @ _LUMA).mean())
        if mean > _MEAN_CAP * light:
            overlay *= _MEAN_CAP * light / mean
        if overlay.shape[:2] != surface.rgb.shape[:2]:
            overlay = np.stack([surface.upsample(overlay[..., c]) for c in range(3)], axis=-1)
        np.clip(overlay, 0, 1, out=overlay)
        _composite(surface.rgb, overlay)

    def _advance(self, dt: float, raw_dt: float) -> None:
        """Age notes, ease envelopes, and drop notes that have faded out."""
        fade = {
            "orbit": 1.4,
            "pressure": 1.6,
            "growth": 1.5,
            "trace": 1.2,
            "trail": 2.4,
            "bloom": 1.5,
        }
        fall = fade.get(self.look, 1.3)
        for key in list(self._notes):
            note = self._notes[key]
            note.age += dt
            target = note.velocity if note.held or note.age < 0.3 else 0.0
            if target > note.env:
                note.env = min(target, note.env + raw_dt / 0.08)
            else:
                note.env = max(target, note.env - dt / fall)
            if not note.held and note.env <= 0.0 and note.age > 0.3:
                del self._notes[key]
                self._order.remove(key)
        if len(self._spores):
            spores = self._spores
            spores[:, 4] += dt
            wobble = np.sin(spores[:, 4] * 2.3 + spores[:, 0] * 17.0) * 0.06
            spores[:, 0] += (spores[:, 2] + wobble) * dt
            spores[:, 1] += spores[:, 3] * dt
            spores[:, 3] *= 1 - 0.25 * dt
            self._spores = spores[spores[:, 4] < spores[:, 5]]
        if self._trail:
            self._trail = [(x, y, age + dt, slot) for x, y, age, slot in self._trail if age < 6.0]

    def _finish(self, fast: np.ndarray, glow: np.ndarray, dt: float, light: float) -> None:
        """Apply the per-pixel light caps and the glow's rise and fall limits."""
        fast_cap, glow_cap = _FAST_CAP * light, _GLOW_CAP * light
        if light != 1.0:
            fast *= light
        luminance = fast @ _LUMA
        over = luminance > fast_cap
        if over.any():
            fast[over] *= (fast_cap / luminance[over])[:, None]
        assert self._glow_l is not None and self._glow_tint is not None
        target = glow @ _LUMA
        lit = target > 1e-5
        if lit.any():
            self._glow_tint[lit] = glow[lit] / target[lit][:, None]
        np.minimum(target, glow_cap, out=target)
        step = target - self._glow_l
        np.clip(step, -glow_cap * dt / _GLOW_FALL_S, glow_cap * dt / _GLOW_RISE_S, out=step)
        self._glow_l += step

    # -- drawing primitives ----------------------------------------------------
    # Moving shapes are drawn as "ink": coverage from 0 to 1 per instrument,
    # tinted and scaled to `_FAST_CAP` once per frame in `_compose`.

    def _ink_for(self, grid: Surface, slot: int) -> np.ndarray:
        layer = self._ink.get(slot)
        if layer is None:
            layer = self._ink[slot] = grid.layer()
        return layer

    def _compose(self, grid: Surface) -> np.ndarray:
        """Turn each instrument's ink and line segments into one tinted layer."""
        fast = np.zeros((grid.h, grid.w, 3), dtype=np.float32)
        for slot in set(self._ink) | set(self._segments):
            ink = self._ink_for(grid, slot)
            batch = self._segments.get(slot)
            if batch:
                x0, y0, x1, y1, weight = (np.concatenate(part) for part in zip(*batch, strict=True))
                stroke = grid.layer()
                segments(grid, stroke, x0, y0, x1, y1, weight)
                # Widen one-sample lines to about two so mosaic fitting keeps them.
                stroke = blur(stroke, 1) * 2.6
                np.minimum(stroke, 1.0, out=stroke)
                np.maximum(ink, stroke, out=ink)
            fast += ink[..., None] * (self._tint(slot) * _FAST_CAP)
        return fast

    def _line(self, slot: int, xs, ys, amount: float, *, joined: bool = True) -> None:
        """Queue a polyline (or, unjoined, pairs of points) at `amount` of full ink."""
        if amount <= 0:
            return
        xs = np.asarray(xs, dtype=np.float32)
        ys = np.asarray(ys, dtype=np.float32)
        if joined:
            if len(xs) < 2:
                return
            parts = (xs[:-1], ys[:-1], xs[1:], ys[1:])
        else:
            parts = (xs[0::2], ys[0::2], xs[1::2], ys[1::2])
        weight = np.full(len(parts[0]), amount, dtype=np.float32)
        self._segments.setdefault(slot, []).append((*parts, weight))

    @staticmethod
    def _place(grid: Surface, note: _Note) -> tuple[float, float]:
        """Scene position of a note: pitch class across, register up the screen."""
        return (-0.88 + 1.76 * note.x) * grid.half_w, 0.72 - 1.44 * note.y

    @staticmethod
    def _box(
        grid: Surface, cx: float, cy: float, rx: float, ry: float
    ) -> tuple[slice, slice] | None:
        col0 = int((cx - rx + grid.half_w) / grid.dx)
        col1 = int((cx + rx + grid.half_w) / grid.dx) + 2
        row0 = int((cy - ry + 1) / grid.dy)
        row1 = int((cy + ry + 1) / grid.dy) + 2
        col0, row0 = max(0, col0), max(0, row0)
        col1, row1 = min(grid.w, col1), min(grid.h, row1)
        if col0 >= col1 or row0 >= row1:
            return None
        return slice(row0, row1), slice(col0, col1)

    def _ring(
        self,
        grid: Surface,
        slot: int,
        cx: float,
        cy: float,
        radius: float,
        width: float,
        amount: float,
        *,
        squash: float = 1.0,
        angle: float = 0.0,
    ) -> None:
        """Ink a soft annulus (an ellipse when squashed); radius 0 makes a dot."""
        reach = radius + width + 0.02
        box = self._box(grid, cx, cy, reach, reach * squash + 0.02)
        if box is None or amount <= 0:
            return
        rows, cols = box
        x, y = grid.u[rows, cols] - cx, grid.v[rows, cols] - cy
        c, s = math.cos(angle), math.sin(angle)
        r = np.hypot(x * c + y * s, (y * c - x * s) / squash)
        edge = max(width * 0.5, 0.6 * grid.dx)
        coverage = np.clip(1 - np.abs(r - radius) / edge, 0, 1)
        coverage *= min(1.0, amount)
        view = self._ink_for(grid, slot)[rows, cols]
        np.maximum(view, coverage, out=view)

    def _soft(
        self,
        grid: Surface,
        glow: np.ndarray,
        cx: float,
        cy: float,
        rx: float,
        ry: float,
        tint: np.ndarray,
        amount: float,
    ) -> None:
        """Add a soft elliptical glow that falls to zero at its radii."""
        box = self._box(grid, cx, cy, rx, ry)
        if box is None or amount <= 0:
            return
        rows, cols = box
        d2 = ((grid.u[rows, cols] - cx) / rx) ** 2 + ((grid.v[rows, cols] - cy) / ry) ** 2
        falloff = np.clip(1 - d2, 0, 1) ** 2
        glow[rows, cols] += falloff[..., None] * (tint * (amount * _GLOW_CAP))

    # -- looks ------------------------------------------------------------------

    def _draw_orbit(self, grid: Surface, glow: np.ndarray) -> None:
        """V-01: tilted orbital rings with a travelling satellite; held notes bow a ribbon."""
        span = np.linspace(-grid.half_w, grid.half_w, 64, dtype=np.float32)
        for note in self._notes.values():
            cx, cy = self._place(grid, note)
            cy *= 0.7
            slot = note.slot
            grown = 0.0 if note.released_age is None else note.age - note.released_age
            radius = (0.09 + 0.2 * note.velocity) * (1 + 0.15 * min(note.age, 2.0)) + 0.12 * grown
            tilt = -0.35 + 0.7 * note.x
            self._ring(grid, slot, cx, cy, radius, 0.022, note.env, squash=0.36, angle=tilt)
            phase = note.seed * 6.283 + note.age * (2.0 + 2.5 * note.y)
            sx, sy = radius * math.cos(phase), radius * 0.36 * math.sin(phase)
            dx = cx + sx * math.cos(tilt) - sy * math.sin(tilt)
            dy = cy + sx * math.sin(tilt) + sy * math.cos(tilt)
            self._ring(grid, slot, dx, dy, 0.0, 0.05, note.env * 1.6)
            tint = self._tint(slot)
            self._soft(grid, glow, cx, cy, radius * 0.9, radius * 0.45, tint, note.env * 0.5)
            if note.held and note.age > 0.35:
                bow = min(1.0, (note.age - 0.35) / 0.8) * note.env
                wave = 0.04 * np.sin(span * (5 + 9 * note.y) + note.age * 1.7 + note.seed * 6)
                self._line(slot, span, cy + wave, bow * 0.8)

    def _draw_pressure(self, grid: Surface, glow: np.ndarray) -> None:
        """V-02: buoyant pressure bodies rising from the floor, with surface ripples."""
        for note in self._notes.values():
            cx, _ = self._place(grid, note)
            slot = note.slot
            rise = note.age * (0.16 + 0.22 * note.y)
            cy = 0.9 - rise
            cx += 0.05 * math.sin(note.age * 1.3 + note.seed * 6.283)
            swell = 1 + 0.5 * min(1.0, note.age / 1.5) if note.held else 1.5
            body = (0.05 + 0.09 * note.velocity) * swell
            tint = self._tint(slot)
            self._soft(grid, glow, cx, cy, body * 1.4, body * 1.2, tint, note.env * 0.9)
            self._ring(grid, slot, cx, cy, body, 0.018, note.env * 0.7)
            for lag in (0.0, 0.35):
                age = note.age - lag
                if 0 < age < 1.6:
                    ripple = 0.04 + 0.42 * age
                    amount = (1 - age / 1.6) * note.velocity
                    self._ring(grid, slot, cx, 0.9, ripple, 0.022, amount, squash=0.3)

    def _draw_growth(self, grid: Surface, glow: np.ndarray) -> None:
        """V-03: spores drift up from the floor; a held note grows a swaying stem."""
        steps = np.linspace(0, 1, 16, dtype=np.float32)
        for note in self._notes.values():
            cx, _ = self._place(grid, note)
            stop = note.age if note.released_age is None else note.released_age
            height = min(0.45 + 1.05 * note.y, 0.55 * stop)
            if height > 0.02:
                sway = 0.03 * np.sin(note.age * 1.1 + note.seed * 6.283) * steps**2
                xs = cx + sway + 0.02 * np.sin(steps * 7 + note.seed * 9) * steps
                ys = 1.0 - height * steps
                self._line(note.slot, xs, ys, note.env)
                canopy = 0.05 + 0.08 * note.velocity
                tint = self._tint(note.slot)
                self._soft(
                    grid, glow, float(xs[-1]), float(ys[-1]), canopy * 1.6, canopy, tint, note.env
                )
        if len(self._spores):
            spores = self._spores
            life = np.clip(1 - spores[:, 4] / spores[:, 5], 0, 1)
            fade_in = np.clip(spores[:, 4] / 0.15, 0, 1)
            xs = (-0.88 + 1.76 * spores[:, 0]) * grid.half_w
            ys = 0.95 - spores[:, 1]
            for slot in np.unique(spores[:, 6]).astype(int):
                pick = spores[:, 6] == slot
                layer = grid.layer()
                points(grid, layer, xs[pick], ys[pick], (life * fade_in)[pick] * 4.0)
                layer = blur(layer, 1)
                np.minimum(layer, 1.0, out=layer)
                ink = self._ink_for(grid, int(slot))
                np.maximum(ink, layer, out=ink)

    def _draw_trace(self, grid: Surface, glow: np.ndarray) -> None:
        """V-04: measuring traces with ticks, apertures that open while held, a scope line."""
        held: list[_Note] = []
        ticks = np.arange(-0.9, 0.95, 0.15, dtype=np.float32)
        box_x = np.array([-1, 1, 1, -1, -1], np.float32) * 1.4
        box_y = np.array([-1, -1, 1, 1, -1], np.float32)
        for note in self._notes.values():
            cx, cy = self._place(grid, note)
            slot = note.slot
            self._line(slot, [cx, cx], [-0.95, 0.95], note.env * 0.7)
            scan = (note.age * 0.6 + note.seed) % 1.0
            # The tick nearest the scanning height reaches further, like a gauge needle.
            reach = 0.02 + 0.03 * (np.abs((ticks + 1) / 2 - scan) < 0.08)
            pairs_x = np.stack([cx - reach, cx + reach], axis=1).ravel()
            pairs_y = np.repeat(ticks, 2)
            self._line(slot, pairs_x, pairs_y, note.env * 0.6, joined=False)
            opening = min(1.0, note.age / 0.6)
            if note.released_age is not None:
                opening *= max(0.0, 1 - (note.age - note.released_age) / 1.2)
            half = 0.02 + (0.06 + 0.08 * note.velocity) * opening
            self._line(slot, box_x * half + cx, box_y * half + cy, note.env)
            self._soft(grid, glow, cx, cy, 0.05, 0.9, self._tint(slot), note.env * 0.35)
            if note.held:
                held.append(note)
        if held:
            span = np.linspace(-grid.half_w, grid.half_w, 96, dtype=np.float32)
            wave = np.zeros_like(span)
            for note in held:
                cycles = 2 + (note.midi % 24) * 0.5
                wave += note.env * np.sin(span * cycles + note.age * 3.0 + note.seed * 6.283)
            wave *= 0.07 / math.sqrt(len(held))
            self._line(held[-1].slot, span, 0.8 + wave, 1.0)

    def _draw_trail(self, grid: Surface, glow: np.ndarray) -> None:
        """V-05: arcs between successive notes, a traveller on each, at constant light."""
        placed = [
            ((-0.88 + 1.76 * x) * grid.half_w, 0.72 - 1.44 * y, age, slot)
            for x, y, age, slot in self._trail
        ]
        steps = np.linspace(0, 1, 24, dtype=np.float32)
        for (x0, y0, _, _), (x1, y1, age, slot) in itertools.pairwise(placed):
            fade = max(0.0, 1 - age / 6.0) * min(1.0, age / 0.4)
            if fade <= 0:
                continue
            lift = 0.25 + 0.15 * abs(x1 - x0)
            mx, my = (x0 + x1) / 2, min(y0, y1) - lift
            xs = (1 - steps) ** 2 * x0 + 2 * (1 - steps) * steps * mx + steps**2 * x1
            ys = (1 - steps) ** 2 * y0 + 2 * (1 - steps) * steps * my + steps**2 * y1
            drawn = max(2, int(len(steps) * min(1.0, age / 0.6)))
            self._line(slot, xs[:drawn], ys[:drawn], fade * 0.8)
            if age < 0.6:
                head_x, head_y = float(xs[drawn - 1]), float(ys[drawn - 1])
                self._ring(grid, slot, head_x, head_y, 0.0, 0.045, 1.0)
        for note in self._notes.values():
            cx, cy = self._place(grid, note)
            self._ring(grid, note.slot, cx, cy, 0.04, 0.02, note.env)
            self._soft(grid, glow, cx, cy, 0.12, 0.12, self._tint(note.slot), note.env * 0.25)

    def _draw_bloom(self, grid: Surface, glow: np.ndarray) -> None:
        """V-06: a wordless window opens; six mirrored petals unfold inside while held.

        Letting go folds the petals back and an hourglass tips over as the window fades.
        """
        turn = np.linspace(0, 2 * math.pi, 25, dtype=np.float32)
        frame_x = np.array([-1, 1, 1, -1, -1], np.float32)
        frame_y = np.array([-1, -1, 1, 1, -1], np.float32)
        glass_x = np.array([-1, 1, -1, 1, -1], np.float32)
        glass_y = np.array([-1, -1, 1, 1, -1], np.float32)
        for note in self._notes.values():
            cx, cy = self._place(grid, note)
            slot = note.slot
            opening = min(1.0, note.age / 0.5)
            folded = 0.0
            if note.released_age is not None:
                folded = min(1.0, (note.age - note.released_age) / 0.9)
            half = 0.05 + (0.05 + 0.07 * note.velocity) * opening
            self._line(slot, frame_x * half * 1.3 + cx, frame_y * half + cy, note.env * 0.8)
            bar = cy - half * 0.62
            self._line(slot, [cx - half * 1.3, cx + half * 1.3], [bar, bar], note.env * 0.6)
            # Petals: a six-fold rose whose radius unfolds with the note and folds on release.
            petal = half * 0.8 * opening * (1 - 0.8 * folded)
            if petal > 0.01:
                spin = note.seed * 6.283 + note.age * (0.3 + 0.5 * note.y)
                radius = petal * np.abs(np.cos(3 * (turn - spin)))
                xs = cx + radius * np.cos(turn) * 1.3
                ys = cy + 0.1 * half + radius * np.sin(turn) * 0.8
                self._line(slot, xs, ys, note.env)
            if folded > 0:
                tip = folded * math.pi / 2
                c, s = math.cos(tip), math.sin(tip)
                gx = (glass_x * c - glass_y * s) * half * 0.5 + cx
                gy = (glass_x * s + glass_y * c) * half * 0.5 + cy
                self._line(slot, gx, gy, note.env * folded)
            tint = self._tint(slot)
            self._soft(grid, glow, cx, cy, half * 1.6, half * 1.2, tint, note.env * 0.4)

    def _draw_carbon(self, grid: Surface, glow: np.ndarray) -> None:
        """Lift a pleated paper wing from its offset carbon impression."""
        for note in self._notes.values():
            x, y = self._place(grid, note)
            size = 0.09 + 0.11 * note.velocity
            opening = 1 - math.exp(-4 * note.age)
            lift = 0.0
            if note.released_age is not None:
                lift = 1 - math.exp(-2 * (note.age - note.released_age))
            # The print stays pinned while the original peels up at release.
            for copy in (True, False):
                dx = -0.055 if copy else 0.14 * lift
                dy = 0.045 if copy else -0.22 * lift
                tip = 0.35 if copy else 0.45 + 0.55 * opening
                xs = x + dx + size * np.array([-1, -0.18, 1, 0.22, -1, 1])
                ys = y + dy + size * np.array([0, -0.4, -tip, 0.48, 0, -tip])
                self._line(note.slot, xs, ys, note.env * (0.54 if copy else 1.0))
            self._soft(grid, glow, x, y, size, size * 0.7, self._tint(note.slot), note.env * 0.4)

    def _draw_spring(self, grid: Surface, glow: np.ndarray) -> None:
        """V-08: punch towards centre, overshoot, then fold the spring on release."""
        coil = np.linspace(0, 1, 9, dtype=np.float32)
        zig = np.array([0, 1, -1, 1, -1, 1, -1, 1, 0], np.float32)
        mitt_x = np.array([0, 0, 1, 1.7, 2, 2, 1.5, 0, 0], np.float32)
        mitt_y = np.array([0.8, -0.6, -1.2, -1, -0.6, 0.4, 0.8, 0.8, -0.6], np.float32)
        for note in self._notes.values():
            cx, cy = self._place(grid, note)
            side = 1 if cx <= 0 else -1
            travel = 1 - math.exp(-9 * note.age) * math.cos(15 * note.age)
            if note.released_age is not None:
                travel *= math.exp(-6 * (note.age - note.released_age))
            reach = side * (0.04 + (0.1 + 0.12 * note.velocity) * travel)
            wrist = cx + reach
            size = 0.047 + 0.029 * note.velocity
            self._line(note.slot, cx + coil * reach, cy + zig * size * 0.55, note.env * 0.8)
            self._line(note.slot, wrist + side * size * mitt_x, cy + size * mitt_y, note.env)
            self._soft(
                grid,
                glow,
                wrist + side * size,
                cy,
                0.13,
                0.1,
                self._tint(note.slot),
                note.env * 0.55,
            )

    def _draw_washer(self, grid: Surface, glow: np.ndarray) -> None:
        """V-09 lets the player pull a pin across a washer and spring it back on release."""
        for note in self._notes.values():
            cx, cy = self._place(grid, note)
            radius = 0.1 + 0.07 * note.velocity
            stop = note.age if note.released_age is None else note.released_age
            pull = min(1.0, stop / 0.45) * max(0.0, 1 - (note.age - stop) / 0.32)
            # The two halves of the keyboard pull their pins toward each other.
            side = 1 if note.x < 0.5 else -1
            pin = cx + side * radius * 0.48 * pull
            self._ring(grid, note.slot, cx, cy, radius, 0.056, note.env)
            self._ring(grid, note.slot, pin, cy, 0, radius * 0.8, note.env)
            for angle in (-1.3, -1.0, -0.7):
                dx, dy = side * math.cos(angle) * radius, math.sin(angle) * radius
                end = 1.6 + 0.5 * pull
                self._line(
                    note.slot,
                    [cx + 1.3 * dx, cx + end * dx],
                    [cy + 1.3 * dy, cy + end * dy],
                    note.env,
                )

    def _draw_sash(self, grid: Surface, glow: np.ndarray) -> None:
        """Keep a split window on the key while its broken rail reaches the foreground."""
        for note in self._notes.values():
            x, y = self._place(grid, note)
            half = 0.055 + 0.035 * note.velocity
            reach = min(1.0, note.age / 0.8)
            if note.released_age is not None:
                reach *= max(0.0, 1 - (note.age - note.released_age) / 0.55)
            left, right = x - half, x + half
            top, sill = y - half, y + half
            self._line(
                note.slot, [left, left, right, right, left], [sill, top, top, sill, sill], note.env
            )
            width = half * (1 + 1.7 * reach)
            floor = sill + 0.04 + 0.14 * reach
            self._line(
                note.slot,
                [left, x, x + half * 0.4, right, x - width, x, x + width * 0.4, x + width],
                [y] * 4 + [floor] * 4,
                note.env,
                joined=False,
            )
            self._soft(grid, glow, x, y, half, half, self._tint(note.slot), note.env * 0.5)

    def _draw_motif(self, grid, glow, points):
        """Expand a group's line drawing with the note envelope at its pitch position."""
        for note in self._notes.values():
            x, y = self._place(grid, note)
            size = 0.065 + 0.05 * note.velocity + 0.045 * min(note.age, 1)
            self._line(
                note.slot,
                [x + size * a for a, b in points],
                [y + size * b for a, b in points],
                note.env,
            )
            self._soft(grid, glow, x, y, size, size, self._tint(note.slot), note.env * 0.45)

    def _draw_ledger(self, grid, glow):
        """Trace the ledger motif for each active key."""
        self._draw_motif(
            grid,
            glow,
            ((0, -1), (0, 1), (-1, 0.6), (1, 0.6), (0, 0.6), (0, -0.5), (-0.7, -0.5), (0.7, -0.5)),
        )

    def _draw_gust(self, grid, glow):
        """Trace the gust motif for each active key."""
        self._draw_motif(
            grid, glow, ((-1, 0), (-0.6, -0.4), (0, 0), (0.5, 0.4), (1, 0), (0.6, -0.35), (0.3, 0))
        )

    def _draw_sill(self, grid, glow):
        """Trace the sill motif for each active key."""
        self._draw_motif(
            grid,
            glow,
            ((-1, 1), (-1, -1), (1, -1), (1, 1), (-1, 1), (0.6, 0.3), (0.6, -0.5), (-1, -1)),
        )

    def _draw_crane(self, grid, glow):
        """Trace the crane motif for each active key."""
        self._draw_motif(
            grid, glow, ((-1, -0.8), (0, 0.7), (1, -0.8), (0, 0), (-0.65, 0.2), (-0.85, -0.3))
        )

    def _draw_pleat(self, grid, glow):
        """Trace the pleat motif for each active key."""
        self._draw_motif(
            grid,
            glow,
            (
                (-1, 0.6),
                (-0.55, -1),
                (-0.35, 0.45),
                (0, -1),
                (0.32, 0.45),
                (0.6, -1),
                (1, 0.6),
                (-1, 0.6),
            ),
        )

    def _draw_fin(self, grid, glow):
        """Trace the fin motif for each active key."""
        self._draw_motif(
            grid, glow, ((-1, 0.7), (0.4, -0.5), (1, 0), (0.4, 0.5), (-1, -0.7), (-1, 0.7))
        )

    def _draw_halo(self, grid: Surface, glow: np.ndarray) -> None:
        """Any other scene: a widening ring and a soft halo per note."""
        for note in self._notes.values():
            cx, cy = self._place(grid, note)
            radius = 0.05 + 0.25 * min(note.age, 1.5)
            self._ring(grid, note.slot, cx, cy, radius, 0.022, note.env)
            self._soft(grid, glow, cx, cy, 0.12, 0.12, self._tint(note.slot), note.env * 0.6)
