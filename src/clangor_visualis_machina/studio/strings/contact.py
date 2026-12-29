"""Convert human-scale motion to finite impulses and bounded friction at the contact."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy import signal

from .playing import Event
from .setup import SpeakingLength

# Release time (ms), effective extra width (mm), relative kick.
_PICKS = {
    "pick": (0.58, 0.6, 1),
    "finger": (1.7, 6, 0.91),
    "nail": (0.43, 1, 1.06),
    "felt": (2.4, 9, 0.78),
    "metal": (0.28, 0.2, 1.09),
}


@dataclass(slots=True)
class Motion:
    """Local random variation is consumed only by this course."""

    event: Event
    speed: np.ndarray
    force: np.ndarray
    grain: np.ndarray
    offset: float
    release: np.ndarray

    def texture(self, start, count, rate):
        """Scale the mechanical scrape by bow travel or by pick and fret impacts."""
        e = self.event
        window = slice(start, start + count)
        t = np.arange(start, start + count) / rate
        if e.contact.gesture == "bow":
            contact = np.minimum(1, self.force[window] * 6)
            # A change of finger under one bow has no new hair attack.
            catch = 0 if e.linked else 0.084 * np.exp(-t / 0.056)
            level = abs(self.speed[window]) * contact * (0.016 + catch)
        else:
            sharpness = {"finger": 0.32, "felt": 0.19, "metal": 1.32}.get(e.contact.pick, 1)
            level = sharpness * e.note.velocity * 0.012 * np.exp(-t / 0.006)
            if e.gesture.technique in ("hammer", "pull", "slide", "slap"):
                level += e.note.velocity * 0.004 * np.exp(-t / 0.023)
        return self.grain[window] * level

    @classmethod
    def make(cls, e: Event, rate: int, rng: np.random.Generator) -> Motion:
        """Prepare the stroke envelope and the short pick travel independent of pitch."""
        c, n = e.contact, e.note
        count = e.stop - e.start
        t = np.arange(count) / rate
        gate = count / rate
        u = t / gate
        tech = e.gesture.technique
        grain = (
            signal.sosfilt(
                signal.butter(2, [550, 6100], fs=rate, btype="bandpass", output="sos"),
                rng.standard_normal(count),
            )
            * c.noise
        )
        knots = np.arange(0, gate + 0.026, 0.026)
        wander = np.interp(t, knots, rng.standard_normal(len(knots))) * c.noise
        offset = rng.uniform(-0.015, 0.015) * c.noise
        if c.gesture == "pluck":
            ms = c.attack_ms or _PICKS[c.pick][0]
            length = min(
                count,
                max(
                    2,
                    round(
                        ms
                        * rate
                        * 0.001
                        * (1 + 0.22 * math.sin(math.radians(c.angle_deg)) + offset * 10)
                    ),
                ),
            )
            release = np.hanning(length + 2)[1:-1]
            release *= np.maximum(0.1, 1 + grain[:length] * 0.47)
            release /= release.sum()
            return cls(e, np.empty(0), np.empty(0), grain, offset, release)

        length = e.string.at(n.midi)
        impedance = math.sqrt(length.kg_per_m * length.tension_n)
        speed = c.speed_m_s if c.speed_m_s is not None else 0.29 * n.velocity**1.12
        velocity = e.value("speed_m_s", u, c.direction * speed) * (1 + 0.082 * wander)
        attack = min(gate * 0.4, (c.attack_ms or 50) * 0.001)
        envelope = np.ones(count)
        if not e.linked:
            envelope *= np.sin(np.pi / 2 * np.minimum(1, t / attack)) ** 2
        if not e.connects:
            lift = min(0.138, gate * 0.41)
            if e.gesture.release_ms is not None:
                lift = min(e.gesture.release_ms / 1000, gate)
            envelope *= np.minimum(1, (gate - t) / lift)
        if tech == "tremolo":
            velocity *= np.tanh(4 * np.sin(2 * np.pi * 6.5 * t))
        if tech == "spiccato":
            envelope *= np.maximum(0, 1 - u / 0.44) ** 0.6
        # Relative strokes follow each player's velocity and direction,
        # even in a section where the score is shared.
        if e.gesture.bow_speed:
            velocity *= e.value("bow_speed", u, 1)
        elif not e.gesture.speed_m_s:
            velocity *= 0.52 + 0.56 * np.sin(np.pi * u**0.72)
            velocity *= 1 + 0.13 * wander
        if c.noise and c.speed_m_s is None and not e.gesture.speed_m_s:
            # Reuse sparse samples of the seeded wander so this motion never
            # shifts the next note's random stream. Taper at both ends to
            # preserve the authored speeds across changes of finger.
            anchors = np.arange(0, count, max(1, round(0.18 * rate)))
            drift = np.interp(t, t[anchors], np.tanh(wander[anchors] / c.noise))
            taper = np.minimum(1, np.minimum(t, gate - t) / 0.115)
            velocity *= 1 + 0.24 * c.noise * drift * taper
        normal = (
            c.force_n
            if c.force_n is not None
            else np.minimum(8, impedance * abs(velocity) * (1.85 + 1.25 * n.pressure))
        )
        if e.gesture.bow_weight:
            normal = np.minimum(8, normal * e.value("bow_weight", u, 1))
        force = e.value("force_n", u, normal) * envelope * np.maximum(0, 1 + 0.105 * wander)
        velocity *= envelope
        return cls(e, velocity, force, grain, offset, np.empty(0))


def spatial(length: SpeakingLength, modes: np.ndarray, motion: Motion, u: float):
    """Project the finite width of hair or pick on mass-normalized modes."""
    e = motion.event
    c = e.contact
    point = e.value("position", u, c.position)
    width = c.width_mm * 0.001 / length.length_m
    if width > 2 * min(point, 1 - point):
        raise ValueError(f"{e.string.name}: narrow contact width or move away from the end")
    if c.gesture == "pluck":
        width += _PICKS[c.pick][1] * 0.001 / length.length_m
    point += motion.offset
    if c.gesture == "bow" and not e.gesture.position:
        # Let the bow travel a little toward the bridge as it takes the
        # string. Keep the whole ribbon of hair on the speaking length.
        drift = c.noise * (0.064 * np.cos(2 * np.pi * u) + 0.022 * u)
        point = min(1 - width / 2, max(width / 2, point + drift))
    shape = np.sin(np.pi * modes * point) * np.sinc(modes * width / 2)
    if e.note.articulation == "harmonic":
        shape[::2] = 0
    return shape, point


def pick(length, modes, motion, shape, point, action):
    """Triangular initial displacement and a much smaller noisy slip velocity."""
    e = motion.event
    c, n = e.contact, e.note
    strength = 0.009 * n.velocity**1.22 * math.sqrt(0.00085 / (length.kg_per_m * length.length_m))
    strength *= _PICKS[c.pick][2] / math.sqrt(1 + (1.4 * n.velocity / action) ** 2)
    strength *= math.cos(math.radians(c.angle_deg) * 0.7)
    strength *= {"hammer": 0.28, "pull": 0.42, "slap": 1.55, "pizzicato": 1.55}.get(
        e.gesture.technique, 1
    )
    if e.linked and e.gesture.technique not in ("hammer", "pull"):
        strength = 0
    return (
        strength
        * shape
        / (math.sin(math.pi * point) * modes * np.sqrt(1 + length.inharmonicity * modes**2))
    )


def friction(motion, shape, length, u, rate, start, end):
    """Resolve a stuck contact if feasible, otherwise use velocity-weakening sliding."""
    e = motion.event
    c = e.contact
    weights = shape * math.sqrt(2 / (length.kg_per_m * length.length_m))
    inverse_mass = float(weights @ weights)
    static = 0.55 + 0.65 * e.value("rosin", u, c.rosin)
    hair = e.value("hair", u, c.hair)
    speed = motion.speed[start:end] * (1 + 0.145 * motion.grain[start:end])
    limit = motion.force[start:end] * static / rate
    slip_speed = 0.018 + 0.04 * hair

    def step(velocity, i):
        relative = speed[i] - weights @ velocity
        impulse = relative / max(1e-9, inverse_mass)
        if abs(impulse) > limit[i]:
            impulse = math.copysign(
                limit[i] * (0.23 + 0.77 / (1 + abs(relative) / slip_speed)), relative
            )
        velocity += weights * impulse

    return step
