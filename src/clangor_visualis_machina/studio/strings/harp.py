"""Concert harp audition with independently ringing courses and a common soundboard."""

from dataclasses import dataclass

import numpy as np
from scipy import signal

from ..score import Note
from .body import Body, Instrument, Mode
from .section import humanize
from .setup import Contact, Setup


def concert_harp():
    """Provide estimated board modes. Courses are selected by pitch at each attack."""
    board = Body(
        tuple(
            Mode(*mode)
            for mode in (
                (69, 8, 0.58),
                (112, 11, 0.86),
                (178, 14, 1.16),
                (267, 11, 0.95),
                (384, 8, 0.87),
                (514, 10, 0.65),
                (810, 6, 0.72),
                (1290, 7, 0.61),
                (2240, 6, 0.47),
                (3570, 4, 0.41),
            )
        ),
        direct=0.42,
    )
    return Instrument(Setup(), board, Contact("pluck", 0.32, 4, 0.9, pick="finger"))


@dataclass(frozen=True)
class _Pluck:
    start: int
    stop: int
    note: Note
    touch: Contact


def pluck_harp(take, notes, rate, frames, timing_ms, seed):
    """Render sounding C1 to G7 without fingering or a pedal-change simulation."""
    from .engine import radiation

    strokes = []
    for note, g in zip(notes, take.gestures, strict=True):
        touch = g.contact or take.contact
        if touch.gesture != "pluck" or g.technique not in ("normal", "pizzicato", "harmonic"):
            raise ValueError("harp accepts only plucked notes or harmonics")
        if note.voice or not 24 <= note.sounding_midi <= 103:
            raise ValueError("use harp midi at sounding pitch C1 through G7, without a voice")
        if (
            note.glide_from is not None
            or note.vibrato_depth
            or g.pitch
            or g.position
            or g.mute
            or g.hair
            or g.rosin
            or g.speed_m_s
            or g.force_n
            or g.bow_speed
            or g.bow_weight
            or g.vibrato_scale
            or g.release_ms is not None
        ):
            raise ValueError("use fixed harp pitch and contact settings per note")
        strokes.append(
            _Pluck(round(rate * note.onset), round(rate * (note.onset + note.gate)), note, touch)
        )
    strokes = humanize(strokes, rate, frames, timing_ms, seed)
    force = np.zeros(frames)
    noise = np.zeros(frames)
    next_touch = {}
    rng = np.random.default_rng(take.score.seed)
    for stroke in sorted(strokes, key=lambda e: e.start, reverse=True):
        n, c, start = stroke.note, stroke.touch, stroke.start
        frequency = 440 * 2 ** ((n.sounding_midi - 69 + take.setup.tuning_cents / 100) / 12)
        end = next_touch.get(n.midi, frames)
        if end == start:
            raise ValueError("a harp course cannot be struck twice at the same time")
        next_touch[n.midi] = start
        if n.articulation in ("muted", "staccato"):
            end = min(end, stroke.stop)
        count = min(end - start, round(8 * rate))
        t = np.arange(count) / rate
        strike = (c.attack_ms or 0.9) / 1000
        point = c.position + c.noise * rng.uniform(-0.018, 0.018)
        # Two planes of vibration share frequency-dependent losses. A slight
        # split gives a slower second decay and gentle beating in the sustain.
        stretch = 0.000025 * (frequency / 260) ** 0.22
        sound = np.zeros(count)
        for k in range(1, 33):
            hz = frequency * k * np.sqrt((1 + stretch * k * k) / (1 + stretch))
            if hz > rate * 0.41:
                break
            damping = (0.88 + 0.00185 * hz + 0.069 * k * k) * (1 + 5 * c.mute)
            size = np.sin(np.pi * k * point) / k**1.23 * np.sinc(k * c.width_mm / 420)
            size /= 1 + (0.44 * hz * strike) ** 2
            phase = 2 * np.pi * hz * t
            sound += size * (
                np.sin(phase) * np.exp(-damping * t)
                + 0.28 * np.sin(phase * 1.00094) * np.exp(-0.64 * damping * t)
            )
        envelope = np.minimum(1, t / strike) * np.minimum(1, (count / rate - t) / 0.018)
        force[start : start + count] += 0.105 * n.velocity**1.32 * sound * envelope
        count = min(count, round(rate * 0.024))
        noise[start : start + count] += (
            0.014 * n.velocity * c.noise * rng.standard_normal(count) * np.exp(-220 * t[:count])
        )
    sound = radiation(take.body, take.body.direct * force, noise, rate)
    return signal.sosfilt(
        signal.butter(2, [25, min(9000, 0.41 * rate)], "bandpass", fs=rate, output="sos"), sound
    )
