"""Schedule playable contact paths without changing Studio's global score."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..score import Note
from .performance import Gesture
from .setup import Contact, Setup, String


@dataclass(frozen=True, slots=True)
class Event:
    """One allocated course, including its finger and bow trajectories."""

    string: String
    note: Note
    gesture: Gesture
    contact: Contact
    start: int
    stop: int
    linked: bool
    connects: bool = False

    def value(self, name: str, fraction, default):
        """Sample a piecewise linear control in gate time."""
        curve = getattr(self.gesture, name)
        if curve:
            return np.interp(fraction, *zip(*curve, strict=True))
        return default

    def pitch(self, fraction: float) -> float:
        """Use sounding MIDI for the stop, before a light harmonic touch."""
        n = self.note
        elapsed = fraction * n.gate
        pitch = self.value("pitch", fraction, n.midi)
        if n.glide_from is not None:
            pitch += (n.glide_from - pitch) * max(0, 1 - elapsed / n.glide_seconds)
        if elapsed > n.vibrato_delay and n.vibrato_depth:
            t = elapsed - n.vibrato_delay
            cycles = n.vibrato_rate * t
            ramp = min(t / 0.08, 1)
            if self.contact.gesture == "bow":
                cycles -= 0.022 * n.vibrato_rate * (1 - np.exp(-6 * t))
                ramp *= self.value("vibrato_scale", fraction, 0.92 + 0.08 * np.cos(5.6 * t))
            pitch += n.vibrato_depth * ramp * np.sin(2 * np.pi * cycles)
        # The stopping finger settles during the catch. Preserve explicit
        # slides and pitch curves, and keep unmodulated notes straight.
        if (
            self.contact.gesture == "bow"
            and n.vibrato_depth
            and not self.linked
            and not self.gesture.pitch
            and n.glide_from is None
        ):
            pitch -= 0.105 * np.exp(-elapsed / 0.064)
        return float(max(self.string.tuning_midi, pitch))


def allocate(
    pairs: list[tuple[Note, Gesture]], setup: Setup, contact: Contact, rate: int
) -> list[Event]:
    """Prefer an available high open course and never steal an active voice."""
    from dataclasses import replace

    previous = {}
    events = []
    ordered = sorted(pairs, key=lambda pair: pair[0].onset)
    for index, (note, g) in enumerate(ordered):
        start = round(rate * note.onset)
        stop = round(rate * (note.onset + note.gate))
        pitches = [note.midi, *(y for _, y in g.pitch)]
        if note.glide_from is not None:
            if g.pitch:
                raise ValueError("use glide_from or a pitch curve, not both")
            pitches.append(note.glide_from)
        choices = [s for s in setup.strings if not note.voice or note.voice == s.name]
        if not choices:
            raise ValueError(f"unknown voice {note.voice!r}")
        choices.sort(key=lambda s: s.tuning_midi, reverse=True)
        # Give left-hand vibrato room on both sides of the pitch. Keep an
        # explicit course or an open string if there is no playable alternative.
        touch = g.contact or contact
        if (
            touch.gesture == "bow"
            and note.vibrato_depth
            and not note.voice
            and g.technique in ("normal", "arco", "detache")
            and (index + 1 == len(ordered) or round(rate * ordered[index + 1][0].onset) > stop)
        ):
            choices.sort(key=lambda s: s.tuning_midi > min(pitches) - note.vibrato_depth)
        for s in choices:
            last = previous.get(s.name)
            if last is not None and events[last].stop > start:
                continue
            if (
                s.tuning_midi <= min(pitches)
                and max(pitches) + note.vibrato_depth <= s.tuning_midi + 24
            ):
                break
        else:
            raise ValueError(
                f"at {note.onset:g}s: overlapping or out of reach; change voice or retune"
            )
        s.at(max(pitches) + note.vibrato_depth)
        linked = (
            g.technique in ("legato", "hammer", "pull", "slide", "bar", "bend")
            and last is not None
            and events[last].stop == start
        )
        if linked:
            events[last] = replace(events[last], connects=True)
        if g.technique in ("hammer", "pull", "legato") and not linked and touch.gesture == "pluck":
            raise ValueError(f"{g.technique} needs a preceding note ending here on {s.name}")
        previous[s.name] = len(events)
        events.append(Event(s, note, g, touch, start, stop, linked))
    return events
